"""Saca marcas de tiempo palabra por palabra (`audio/palabras.json`) para un episodio del canal.

Recorre `plan-montaje.json` (tramos `secuencia_off` y `camara`), transcribe cada pista con
`npx hyperframes@0.9.106 transcribe --model small --language es` (Whisper/Parakeet local) y
devuelve un único `audio/palabras.json` con tiempos globales del video entero:
  [{"i": 0, "texto": "Dos", "ini": 0.04, "fin": 0.22, "segmento": 1, "tipo": "secuencia_off"}, ...]

Todo en el compaginador (subtítulos, cortes, placas, golpes de cámara y SFX) se ata al índice `i`
(`"p12"`, `"p12f"`), nunca a segundos puestos a ojo.

Uso:
  python3 herramientas/transcribir.py videos/shorts/<carpeta>
  python3 herramientas/transcribir.py videos/shorts/<carpeta> --modelo small --idioma es
  python3 herramientas/transcribir.py videos/shorts/<carpeta> --estimado   # sin Whisper (pruebas rápidas)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import config

HYPERFRAMES_VER = "0.9.106"

# Correcciones rápidas: los nombres propios de tu canal que la transcripción suele escribir mal van en
# `marca.json` → `correcciones_transcripcion`. La última regla es general del español.
CORRECCIONES_MARCA: list[tuple[str, str]] = [
    *config.CORRECCIONES,
    (r"\bY(estos|estas|en|el|la|los|las|es|al)\b", r"Y \1"),
]


def _normalizar_token(texto: str) -> str:
    """Limpia espacios pegados a signos (ej. 'Hola¿Cómo') y normaliza nombres del elenco."""
    t = re.sub(r"([A-Za-zÁÉÍÓÚáéíóúÑñ0-9])([¿¡])", r"\1 \2", texto.strip())
    for patron, reemplazo in CORRECCIONES_MARCA:
        t = re.sub(patron, reemplazo, t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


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


def _leer_bloques_guion(carpeta: Path) -> list[str]:
    guion = carpeta / "guion-off.txt"
    if not guion.is_file():
        return []
    crudo = guion.read_text(encoding="utf-8")
    bloques = []
    for parte in crudo.split("\n---"):
        lineas = [
            l.strip() for l in parte.strip().splitlines()
            if l.strip() and not l.strip().startswith("#") and not l.strip().startswith("@")
        ]
        texto = re.sub(r"\[[^\]]+\]|<[^>]+>", " ", " ".join(lineas))
        texto = re.sub(r"\s+", " ", texto).strip()
        if texto:
            bloques.append(texto)
    return bloques


def _estimar_palabras(texto: str, duracion: float) -> list[dict]:
    """Reparte palabras proporcionalmente por largo de sílaba/caracter (solo para pruebas o fallback)."""
    tokens = [t for t in texto.split() if t.strip()]
    if not tokens or duracion <= 0.1:
        return []
    pesos = [max(2, len(re.sub(r"[^\wáéíóúñÁÉÍÓÚÑ]", "", t))) for t in tokens]
    suma = sum(pesos)
    cursor = 0.04
    util = max(0.1, duracion - 0.08)
    salida = []
    for tok, peso in zip(tokens, pesos):
        d = util * (peso / suma)
        ini = round(cursor, 3)
        fin = round(min(duracion, cursor + max(0.08, d - 0.02)), 3)
        salida.append({"texto": tok, "ini": ini, "fin": fin})
        cursor += d
    return salida


def _transcribir_hyperframes(audio_path: Path, modelo: str, idioma: str) -> list[dict]:
    """Llama a `npx hyperframes transcribe` sobre un WAV/MP4 y devuelve [{texto, ini, fin}]."""
    with tempfile.TemporaryDirectory(prefix="video-asr-") as td:
        tmp = Path(td)
        # HyperFrames escribe transcript.json dentro de `--dir`
        cmd = [
            "npx", "--yes", f"hyperframes@{HYPERFRAMES_VER}", "transcribe",
            str(audio_path.resolve()),
            "--dir", str(tmp),
            "--model", modelo,
            "--language", idioma,
            "--json",
        ]
        # El paquete de npm no necesita ninguna clave: corre sin las del usuario a la vista.
        entorno = {k: v for k, v in os.environ.items() if not re.search(r"(API_KEY|TOKEN|SECRET|OAUTH|PASSWORD)", k, re.I)}
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=entorno)
        if r.returncode != 0:
            detalle = (r.stderr or r.stdout or "").strip()[-400:]
            raise RuntimeError(f"hyperframes transcribe falló (exit {r.returncode}): {detalle}")

        candidatos = [
            tmp / "transcript.json",
            tmp / "assets" / "transcript.json",
            *sorted(tmp.rglob("*transcript*.json")),
        ]
        encontrado = next((c for c in candidatos if c.is_file()), None)
        if not encontrado:
            # Algunos builds devuelven el path en el JSON de stdout
            for linea in reversed((r.stdout or "").splitlines()):
                try:
                    info = json.loads(linea)
                    if isinstance(info, dict):
                        p = info.get("output") or info.get("transcriptPath") or info.get("path")
                        if p and Path(p).is_file():
                            encontrado = Path(p)
                            break
                except ValueError:
                    continue
        if not encontrado:
            raise RuntimeError("hyperframes transcribe terminó pero no generó transcript.json.")

        datos = json.loads(encontrado.read_text(encoding="utf-8"))
        lista = datos if isinstance(datos, list) else (datos.get("words") or datos.get("segments") or [])
        palabras = []
        for item in lista:
            txt = _normalizar_token(str(item.get("text") or item.get("word") or item.get("texto") or ""))
            if not txt:
                continue
            ini = float(item.get("start") if item.get("start") is not None else item.get("ini", 0.0))
            fin = float(item.get("end") if item.get("end") is not None else item.get("fin", ini + 0.1))
            partes = txt.split(" ")
            if len(partes) == 1:
                palabras.append({"texto": txt, "ini": round(ini, 3), "fin": round(max(fin, ini + 0.04), 3)})
            else:
                # Si una corrección separó en varias palabras (ej. el nombre del canal), reparte el tramo limpio
                paso = max(0.04, (fin - ini) / len(partes))
                for k, sub in enumerate(partes):
                    s_ini = round(ini + k * paso, 3)
                    s_fin = round(min(fin, ini + (k + 1) * paso), 3)
                    palabras.append({"texto": sub, "ini": s_ini, "fin": max(s_ini + 0.04, s_fin)})
        return palabras


def _extraer_recorte_audio(clip: Path, ini: float, fin: float | None, destino: Path) -> float:
    dur_total = _duracion(clip)
    dur = (float(fin) - ini) if fin is not None else (dur_total - ini)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-threads", "4",
         "-ss", f"{ini:.3f}", "-t", f"{max(0.1, dur):.3f}", "-i", str(clip),
         "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(destino)],
        check=True,
    )
    return round(max(0.1, dur), 3)


def _duracion_segmento(carpeta: Path, seg: dict) -> float:
    tipo = seg.get("tipo", "off")
    if tipo == "secuencia_off":
        audio = (carpeta / seg["audio"]).resolve()
        clips = seg.get("clips") or []
        dur_clips = 0.0
        for c in clips:
            if c.get("escena"):
                dur_clips += max(0.2, float(c.get("dur", 3.0)))
            elif c.get("fin") is not None:
                dur_clips += float(c["fin"]) - float(c.get("ini", 0.0))
            else:
                dur_clips += _duracion((carpeta / c["clip"]).resolve()) - float(c.get("ini", 0.0))
        if audio.is_file() and seg.get("ajustar_a_audio", True):
            return round(_duracion(audio), 3)
        return round(max(dur_clips, _duracion(audio) if audio.is_file() else 0.0), 3)

    if tipo == "grafica":
        if seg.get("audio"):
            return round(_duracion((carpeta / seg["audio"]).resolve()), 3)
        return round(max(0.2, float(seg.get("dur", 3.0))), 3)

    clip = (carpeta / seg["clip"]).resolve()
    dur_clip = _duracion(clip)
    ini = float(seg.get("ini", 0.0))
    fin = seg.get("fin")
    if tipo == "off":
        audio = (carpeta / seg["audio"]).resolve()
        return round(_duracion(audio), 3)
    return round((float(fin) - ini) if fin is not None else (dur_clip - ini), 3)


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera audio/palabras.json con timestamps globales del episodio.")
    ap.add_argument("carpeta", type=Path, help="Carpeta del episodio (con plan-montaje.json)")
    ap.add_argument("--modelo", default="small", help="Modelo Whisper (default: small — nunca .en para español)")
    ap.add_argument("--idioma", default="es", help="Código de idioma (default: es)")
    ap.add_argument("--estimado", action="store_true", help="Saltea Whisper y estima tiempos desde guion-off.txt (pruebas)")
    ap.add_argument("--incluir-camara", action="store_true", default=True, help="Transcribe también clips `camara` (default: sí)")
    args = ap.parse_args()

    if args.idioma != "en" and args.modelo.endswith(".en"):
        sys.exit(f"Nunca uses un modelo `.en` ({args.modelo}) para idioma `{args.idioma}`: traduce a inglés.")

    plan_path = args.carpeta / "plan-montaje.json"
    if not plan_path.is_file():
        sys.exit(f"Falta {plan_path}. Corré antes `medir_clips.py {args.carpeta} --crear-plan`.")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    segmentos = plan.get("segmentos") or []
    bloques_guion = _leer_bloques_guion(args.carpeta)

    palabras_globales: list[dict] = []
    resumen_segmentos: list[dict] = []
    offset = 0.0
    idx_off = 0

    with tempfile.TemporaryDirectory(prefix="video-tr-") as td:
        tmp = Path(td)
        for idx, seg in enumerate(segmentos, start=1):
            tipo = seg.get("tipo", "off")
            dur = _duracion_segmento(args.carpeta, seg)
            locales: list[dict] = []
            origen = "sin-voz"

            if tipo in ("secuencia_off", "off"):
                audio = (args.carpeta / seg["audio"]).resolve()
                if not audio.is_file():
                    sys.exit(f"Segmento {idx}: falta el audio {audio}. Corré antes `voz_gemini.py` o `voz_fish.py`.")
                texto_ref = bloques_guion[idx_off] if idx_off < len(bloques_guion) else ""
                idx_off += 1

                if args.estimado:
                    locales = _estimar_palabras(texto_ref, dur)
                    origen = "estimado"
                else:
                    try:
                        locales = _transcribir_hyperframes(audio, args.modelo, args.idioma)
                        origen = f"hyperframes-{args.modelo}"
                        if not locales and texto_ref:
                            print(f"  ⚠ Segmento {idx}: Whisper devolvió 0 palabras; uso alineación estimada desde guion-off.txt.")
                            locales = _estimar_palabras(texto_ref, dur)
                            origen = "fallback-estimado"
                    except RuntimeError as e:
                        if texto_ref:
                            print(f"  ⚠ Segmento {idx}: {e}\n    → Fallback temporal a alineación estimada.")
                            locales = _estimar_palabras(texto_ref, dur)
                            origen = "fallback-estimado"
                        else:
                            sys.exit(str(e))

            elif tipo == "camara" and args.incluir_camara:
                clip = (args.carpeta / seg["clip"]).resolve()
                if clip.is_file() and _tiene_audio(clip) and not args.estimado:
                    wav_cam = tmp / f"cam-{idx:02d}.wav"
                    _extraer_recorte_audio(clip, float(seg.get("ini", 0.0)), seg.get("fin"), wav_cam)
                    try:
                        locales = _transcribir_hyperframes(wav_cam, args.modelo, args.idioma)
                        origen = f"hyperframes-{args.modelo}"
                    except RuntimeError as e:
                        print(f"  ⚠ Segmento {idx} (camara): no se pudo transcribir ({e}); se deja sin subtítulos.")
                        origen = "camara-sin-sub"

            inicio_pal = len(palabras_globales)
            for p in locales:
                ini_g = round(offset + p["ini"], 3)
                fin_g = round(min(offset + dur, offset + p["fin"]), 3)
                palabras_globales.append({
                    "i": len(palabras_globales),
                    "texto": p["texto"],
                    "ini": ini_g,
                    "fin": max(ini_g + 0.04, fin_g),
                    "segmento": idx,
                    "tipo": tipo,
                })
            fin_pal = len(palabras_globales) - 1

            resumen_segmentos.append({
                "segmento": idx,
                "tipo": tipo,
                "ini_s": round(offset, 3),
                "fin_s": round(offset + dur, 3),
                "duracion_s": dur,
                "origen": origen,
                "palabras": len(locales),
                "rango_i": [inicio_pal, fin_pal] if locales else None,
            })
            print(f"  [{idx:02d}] {tipo:13s} · {offset:5.2f}–{offset + dur:5.2f} s · {len(locales):3d} palabras ({origen})")
            offset = round(offset + dur, 3)

    carpeta_audio = args.carpeta / "audio"
    carpeta_audio.mkdir(parents=True, exist_ok=True)
    destino = carpeta_audio / "palabras.json"
    destino.write_text(json.dumps(palabras_globales, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    meta = {
        "duracion_total_s": offset,
        "total_palabras": len(palabras_globales),
        "segmentos": resumen_segmentos,
    }
    (carpeta_audio / "linea-tiempo.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nListo: {destino} ({len(palabras_globales)} palabras · duración total {offset:.2f} s)")


if __name__ == "__main__":
    main()
