"""Mezcla profesional de audio y máster final del motor (voz natural · cerca de -16 LUFS · -1,5 dBTP).

Trae lo mejor de la ingeniería de mezcla (voz sin doble compresión con un solo limitador suave,
sidechain ducking real de música y efectos de sonido normalizados por sonoridad momentánea)
adaptado al flujo de HyperFrames.

Se puede volver a correr solo (`--solo-audio` o sobre `render/video-mudo.mp4` ya existente) para
ajustar volúmenes, cambiar música o sumar un efecto en 2 segundos sin re-renderizar video.

Uso:
  python3 herramientas/mezcla_pro.py videos/<carpeta>
  python3 herramientas/mezcla_pro.py videos/<carpeta> --solo-audio
  python3 herramientas/mezcla_pro.py videos/<carpeta> --video render/video-mudo.mp4
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_SONIDOS = RAIZ / "biblioteca/sonidos"
CARPETA_SONIDOS_ALT = RAIZ / "sonidos"
HILOS_FFMPEG = "4"

VOZ_LUFS = -16.0
MUSICA_LUFS = -27.0
EFECTO_M = -23.0
FINAL_LUFS = -15.0
# La voz no se comprime dos veces: solo igualamos el volumen y un limitador suave cuida los picos.
# Con FINAL_LUFS en -15 el resultado final queda cerca de -16 LUFS sin aplastar ni saturar la voz.
LIMITE = "aresample=192000,alimiter=limit=0.82:attack=5:release=150:level=disabled:latency=1,aresample=48000"

# Efectos reales de biblioteca Mixkit (sutiles y limpios; reemplazan los WAV sintéticos)
SFX_POR_TRANSICION = {
    "luz": ("mixkit/swipe--168.wav", -9.0),
    "foco": ("mixkit/swipe--3115.wav", -10.5),
    "deslizar3d": ("mixkit/panel-abre--1533.wav", -9.5),
    "haz": ("mixkit/brillo--3060.wav", -9.0),
    "portal": ("mixkit/whoosh-sube--2604.wav", -8.5),
    "barrido": ("mixkit/swipe--3115.wav", -8.5),
    "glitch": ("mixkit/chispa--2595.wav", -9.5),
    "destello": ("mixkit/pops--3005.wav", -9.5),
}


def _corre(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _duracion(ruta: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return round(float((r.stdout or "0").strip()), 3)


def _tiene_audio(ruta: Path) -> bool:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True,
    )
    return bool((r.stdout or "").strip())


def _lufs(ruta: Path) -> float:
    r = _corre(["ffmpeg", "-hide_banner", "-nostats", "-i", str(ruta), "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", r.stderr)
    return float(m[-1]) if m else -70.0


def _momento(ruta: Path) -> tuple[float, float]:
    """Sonoridad momentánea máxima (ventanas de 400 ms) y pico dBFS de un efecto."""
    r = _corre([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(ruta),
        "-af", "aformat=channel_layouts=stereo,apad=pad_dur=0.5,ebur128,volumedetect",
        "-f", "null", "-",
    ])
    ms = [float(x) for x in re.findall(r"\bM:\s*(-?\d+(?:\.\d+)?)", r.stderr)]
    pico = re.search(r"max_volume: (-?\d+(?:\.\d+)?) dB", r.stderr)
    return (max(ms) if ms else -70.0), (float(pico.group(1)) if pico else 0.0)


def _resolver_tiempo(ef: dict, palabras: list[dict]) -> float | None:
    antes = float(ef.get("antes", 0.0))
    if ef.get("palabra") is not None:
        if not palabras:
            return None
        idx = max(0, min(len(palabras) - 1, int(ef["palabra"])))
        return max(0.0, round(float(palabras[idx]["ini"]) - antes, 3))
    t = ef.get("t")
    if t is None:
        return None
    if isinstance(t, (int, float)):
        return max(0.0, round(float(t) - antes, 3))
    m = re.match(r"^p(\d+)(f)?([+-]\d+(?:\.\d+)?)?$", str(t).strip(), re.I)
    if m and palabras:
        idx = max(0, min(len(palabras) - 1, int(m.group(1))))
        ref = float(palabras[idx]["fin"] if m.group(2) else palabras[idx]["ini"])
        return max(0.0, round(ref + float(m.group(3) or 0.0) - antes, 3))
    return max(0.0, round(float(t) - antes, 3))


def _resolver_ruta_sonido(carpeta: Path, nombre_o_ruta: str) -> Path | None:
    if not nombre_o_ruta:
        return None
    candidatos = [
        (carpeta / nombre_o_ruta).resolve(),
        (CARPETA_SONIDOS / nombre_o_ruta).resolve(),
        (CARPETA_SONIDOS / f"{nombre_o_ruta}.wav").resolve(),
        (CARPETA_SONIDOS / f"{nombre_o_ruta}.mp3").resolve(),
        (CARPETA_SONIDOS_ALT / nombre_o_ruta).resolve(),
        (CARPETA_SONIDOS_ALT / f"{nombre_o_ruta}.wav").resolve(),
        (CARPETA_SONIDOS_ALT / f"{nombre_o_ruta}.mp3").resolve(),
    ]
    return next((c for c in candidatos if c.is_file()), None)


def _construir_pista_vocal(carpeta: Path, plan: dict, tmp: Path) -> tuple[Path, float, float]:
    """Construye la pista vocal/diálogo continua (48 kHz estéreo) y devuelve (wav, dur_total, dur_con_musica)."""
    partes: list[Path] = []
    dur_total = 0.0
    dur_con_musica = 0.0
    corto_musica = False

    for idx, seg in enumerate(plan.get("segmentos") or [], start=1):
        tipo = seg.get("tipo", "off")
        out_seg = tmp / f"vox-seg-{idx:02d}.wav"

        if tipo == "secuencia_off":
            audio = (carpeta / seg["audio"]).resolve()
            if not audio.is_file():
                sys.exit(f"Segmento {idx}: falta el audio {audio}")
            dur_audio = _duracion(audio)
            conservar_sfx = bool(seg.get("conservar_sfx", False))
            sfx_db = float(seg.get("sfx_db", -18.0))

            if conservar_sfx:
                # Extrae audio ambiente de los clips del tramo y lo mezcla bajito bajo la voz
                sfx_partes = []
                for j, item in enumerate(seg.get("clips") or [], start=1):
                    p_sfx = tmp / f"vox-{idx:02d}-sfx-{j:02d}.wav"
                    if item.get("escena"):
                        dur_c = max(0.2, float(item.get("dur", 3.0)))
                        subprocess.run(
                            ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                             "-f", "lavfi", "-t", f"{dur_c:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                             "-c:a", "pcm_s16le", str(p_sfx)],
                            check=True,
                        )
                        sfx_partes.append(p_sfx)
                        continue
                    clip = (carpeta / item["clip"]).resolve()
                    ini = float(item.get("ini", 0.0))
                    dur_src = _duracion(clip)
                    fin = float(item["fin"]) if item.get("fin") is not None else dur_src
                    dur_c = max(0.1, min(dur_src - ini, fin - ini))
                    if _tiene_audio(clip):
                        subprocess.run(
                            ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                             "-ss", f"{ini:.3f}", "-t", f"{dur_c:.3f}", "-i", str(clip),
                             "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(p_sfx)],
                            check=True,
                        )
                    else:
                        subprocess.run(
                            ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                             "-f", "lavfi", "-t", f"{dur_c:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                             "-c:a", "pcm_s16le", str(p_sfx)],
                            check=True,
                        )
                    sfx_partes.append(p_sfx)
                lista = tmp / f"vox-{idx:02d}-sfx.txt"
                lista.write_text("\n".join(f"file '{p.as_posix()}'" for p in sfx_partes) + "\n", encoding="utf-8")
                sfx_unido = tmp / f"vox-{idx:02d}-sfx-all.wav"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(sfx_unido)],
                    check=True,
                )
                fc = (
                    f"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                    f"apad=whole_dur={dur_audio:.3f}[v];"
                    f"[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                    f"apad=whole_dur={dur_audio:.3f},atrim=0:{dur_audio:.3f},volume={sfx_db}dB[s];"
                    f"[v][s]amix=inputs=2:duration=first:normalize=0[out]"
                )
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-i", str(audio), "-i", str(sfx_unido), "-filter_complex", fc,
                     "-map", "[out]", "-t", f"{dur_audio:.3f}", "-ar", "48000", "-ac", "2",
                     "-c:a", "pcm_s16le", str(out_seg)],
                    check=True,
                )
            else:
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-i", str(audio), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_seg)],
                    check=True,
                )
            dur_seg = _duracion(out_seg)

        elif tipo == "grafica":
            if seg.get("audio"):
                audio = (carpeta / seg["audio"]).resolve()
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-i", str(audio), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_seg)],
                    check=True,
                )
            else:
                dur_c = max(0.2, float(seg.get("dur", 3.0)))
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-f", "lavfi", "-t", f"{dur_c:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                     "-c:a", "pcm_s16le", str(out_seg)],
                    check=True,
                )
            dur_seg = _duracion(out_seg)

        elif tipo == "off":
            audio = (carpeta / seg["audio"]).resolve()
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                 "-i", str(audio), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_seg)],
                check=True,
            )
            dur_seg = _duracion(out_seg)

        elif tipo in ("camara", "cierre", "entrada"):
            clip = (carpeta / seg["clip"]).resolve()
            ini = float(seg.get("ini", 0.0))
            dur_src = _duracion(clip)
            fin = float(seg["fin"]) if seg.get("fin") is not None else dur_src
            dur_c = max(0.1, min(dur_src - ini, fin - ini))
            if _tiene_audio(clip):
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-ss", f"{ini:.3f}", "-t", f"{dur_c:.3f}", "-i", str(clip),
                     "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_seg)],
                    check=True,
                )
            else:
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                     "-f", "lavfi", "-t", f"{dur_c:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                     "-c:a", "pcm_s16le", str(out_seg)],
                    check=True,
                )
            dur_seg = _duracion(out_seg)
        else:
            sys.exit(f"Segmento {idx}: tipo desconocido '{tipo}'.")

        sin_mus = bool(seg.get("sin_musica", tipo == "cierre"))
        if sin_mus:
            corto_musica = True
        if not corto_musica:
            dur_con_musica = round(dur_con_musica + dur_seg, 3)

        dur_total = round(dur_total + dur_seg, 3)
        partes.append(out_seg)

    lista_vox = tmp / "vox-concat.txt"
    lista_vox.write_text("\n".join(f"file '{p.as_posix()}'" for p in partes) + "\n", encoding="utf-8")
    vox_crudo = tmp / "vox-crudo.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
         "-f", "concat", "-safe", "0", "-i", str(lista_vox), "-c", "copy", str(vox_crudo)],
        check=True,
    )
    return vox_crudo, dur_total, dur_con_musica


def main() -> None:
    ap = argparse.ArgumentParser(description="Mezcla profesional de voz limpia, música con ducking y SFX (~ -16 LUFS).")
    ap.add_argument("carpeta", type=Path, help="Carpeta del episodio")
    ap.add_argument("--video", default="render/video-mudo.mp4", help="Video renderizado (default: render/video-mudo.mp4)")
    ap.add_argument("--salida", default="render/short-final.mp4", help="Ruta relativa del máster final")
    ap.add_argument("--solo-audio", action="store_true", help="Solo genera render/mezcla.wav sin unir al video")
    args = ap.parse_args()

    plan_path = args.carpeta / "plan-montaje.json"
    if not plan_path.is_file():
        sys.exit(f"Falta {plan_path}.")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    palabras_path = args.carpeta / "audio" / "palabras.json"
    palabras = json.loads(palabras_path.read_text(encoding="utf-8")) if palabras_path.is_file() else []

    timeline_path = args.carpeta / "edicion" / "timeline-resuelto.json"
    timeline = json.loads(timeline_path.read_text(encoding="utf-8")) if timeline_path.is_file() else {}

    render_dir = args.carpeta / "render"
    render_dir.mkdir(parents=True, exist_ok=True)
    mezcla_wav = render_dir / "mezcla.wav"

    # Red de seguridad: avisa si algún bloque de voz se pega al siguiente sin aire.
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import aire_voz
        if aire_voz._bloques(args.carpeta):
            medido = aire_voz.aplicar(args.carpeta, seco=True, callado=True)
            minimo = min(0.25, medido["aire_s"] - 0.05)
            pegadas = [f for f in medido["bloques"][:-1] if f["pausa_antes_s"] < minimo]
            if pegadas:
                print("⚠️  Uniones de voz sin aire: " + ", ".join(f"{f['archivo']} ({f['pausa_antes_s']:.2f} s)" for f in pegadas)
                      + f" → corré `herramientas/aire_voz.py {args.carpeta}`, rehacé el plan y volvé a renderizar.")
    except (SystemExit, Exception) as e:  # nunca frena la mezcla
        print(f"(No se pudo medir el aire entre bloques: {e})")

    with tempfile.TemporaryDirectory(prefix="video-mix-") as td:
        tmp = Path(td)
        vox_crudo, dur_total, dur_con_musica = _construir_pista_vocal(args.carpeta, plan, tmp)

        # Si existe video-mudo.mp4, respetamos su duración exacta para cero desfase A/V
        video_path = args.carpeta / args.video
        if video_path.is_file() and not args.solo_audio:
            dur_video = _duracion(video_path)
            if abs(dur_video - dur_total) > 0.05:
                dur_total = dur_video

        l_voz = _lufs(vox_crudo)
        cadena_voz = f"volume={VOZ_LUFS - l_voz:.2f}dB" if l_voz > -55.0 else "anull"

        # Música con sidechain ducking real (verificamos antes de construir el grafo si hace falta `[llave]`)
        mus_cfg = plan.get("musica") or {}
        mus_rel = (mus_cfg.get("archivo") or "").strip()
        mus_path = (args.carpeta / mus_rel).resolve() if mus_rel else None
        usa_musica = bool(mus_path and mus_path.is_file() and dur_con_musica > 0.5)
        usa_ducking = usa_musica and bool(mus_cfg.get("ducking", True))

        entradas = ["-i", str(vox_crudo)]
        salida_voz = "asplit=2[voz][llave]" if usa_ducking else "anull[voz]"
        filtros = [
            f"[0:a]aresample=48000,{cadena_voz},"
            f"apad=whole_dur={dur_total:.3f},atrim=0:{dur_total:.3f},{salida_voz}"
        ]
        pistas = ["[voz]"]
        n = 1

        if usa_musica and mus_path is not None:
            desde = float(mus_cfg.get("desde", 0.0))
            db_retoque = float(mus_cfg.get("db", 0.0))
            l_mus = _lufs(mus_path)
            g_mus = (MUSICA_LUFS - l_mus + db_retoque) if l_mus > -55.0 else db_retoque
            fade_out_st = max(0.0, dur_con_musica - 0.6)

            entradas += ["-stream_loop", "-1", "-i", str(mus_path)]
            filtros.append(
                f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,"
                f"atrim=start={desde:.3f}:duration={dur_con_musica:.3f},asetpts=PTS-STARTPTS,"
                f"volume={g_mus:.2f}dB,"
                f"afade=t=in:st=0:d=0.25,afade=t=out:st={fade_out_st:.3f}:d=0.6,"
                f"apad=whole_dur={dur_total:.3f},atrim=0:{dur_total:.3f}[mus0]"
            )
            if usa_ducking:
                filtros.append(
                    "[mus0][llave]sidechaincompress=threshold=0.02:ratio=4.5:attack=15:release=220[mus]"
                )
                pistas.append("[mus]")
            else:
                pistas.append("[mus0]")
            n += 1

        # Recopila SFX: automáticos de transiciones + explícitos del plan
        efectos_finales: list[dict] = []
        if plan.get("sfx_transiciones", False) is True:
            for tr in timeline.get("transiciones") or []:
                info = SFX_POR_TRANSICION.get(tr.get("tipo", ""))
                if info:
                    efectos_finales.append({
                        "sonido": info[0],
                        "t": max(0.0, round(float(tr["t"]) - 0.08, 3)),
                        "db": info[1],
                    })
        for ef in plan.get("efectos") or []:
            efectos_finales.append(ef)

        medidos_sfx: dict[Path, tuple[float, float]] = {}
        sfx_agregados = 0
        for ef in efectos_finales:
            nombre = ef.get("sonido") or ef.get("archivo") or ""
            ruta_sfx = _resolver_ruta_sonido(args.carpeta, str(nombre))
            if not ruta_sfx:
                print(f"  ⚠ SFX no encontrado: '{nombre}' (se omite).")
                continue
            t_sfx = _resolver_tiempo(ef, palabras)
            if t_sfx is None or t_sfx >= dur_total:
                continue

            if ruta_sfx not in medidos_sfx:
                medidos_sfx[ruta_sfx] = _momento(ruta_sfx)
            m_sfx, pico_sfx = medidos_sfx[ruta_sfx]
            db_extra = float(ef.get("db", 0.0))
            ganancia = (EFECTO_M - m_sfx + db_extra) if m_sfx > -55.0 else db_extra
            # Protege picos por debajo de -1 dBFS antes de mezclar
            if pico_sfx + ganancia > -1.0:
                ganancia = -1.0 - pico_sfx

            delay_ms = int(round(t_sfx * 1000))
            entradas += ["-i", str(ruta_sfx)]
            recorta = ef.get("recorta")
            trim_str = f"atrim=0:{float(recorta):.3f}," if recorta else ""
            filtros.append(
                f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,{trim_str}"
                f"volume={ganancia:.2f}dB,adelay={delay_ms}|{delay_ms},"
                f"apad=whole_dur={dur_total:.3f},atrim=0:{dur_total:.3f}[sfx{n}]"
            )
            pistas.append(f"[sfx{n}]")
            n += 1
            sfx_agregados += 1

        # Suma las pistas sin aplastar la dinámica; luego iguala el volumen final con limitador suave.
        if len(pistas) == 1:
            filtros.append(f"{pistas[0]}anull[aout]")
        else:
            filtros.append(f"{''.join(pistas)}amix=inputs={len(pistas)}:duration=first:normalize=0[aout]")

        suma = tmp / "suma.wav"
        cmd_mix = [
            "ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
            *entradas,
            "-filter_complex", ";".join(filtros),
            "-map", "[aout]",
            "-t", f"{dur_total:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le",
            str(suma),
        ]
        subprocess.run(cmd_mix, check=True)
        l_suma = _lufs(suma)
        g_final = FINAL_LUFS - l_suma if l_suma > -55.0 else 0.0
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG, "-i", str(suma),
            "-af", f"volume={g_final:.2f}dB,{LIMITE}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(mezcla_wav),
        ], check=True)
        lufs_final = _lufs(mezcla_wav)
        print(f"Mezcla lista: {mezcla_wav} ({dur_total:.2f} s · {lufs_final:.1f} LUFS · {sfx_agregados} SFX)")

        if args.solo_audio:
            return

        if not video_path.is_file():
            sys.exit(f"No existe el video {video_path}. Corré antes `compaginar.py {args.carpeta}`.")

        salida_final = args.carpeta / args.salida
        salida_final.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-threads", HILOS_FFMPEG,
                "-i", str(video_path), "-i", str(mezcla_wav),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest",
                str(salida_final),
            ],
            check=True,
        )
        print(f"Máster final: {salida_final} ({_duracion(salida_final):.2f} s)")


if __name__ == "__main__":
    main()
