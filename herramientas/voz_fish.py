"""Genera voz en off actuada/dramatizada para un episodio usando Fish Audio (`drama-3` por defecto).

Lee `<carpeta>/guion-off.txt` (1 bloque continuo o múltiples bloques separados por `---`), soporta
etiquetas de actuación en línea (`[sarcastic]`, `[deadpan]`, `[excited]`, `[whisper]`, `[pause]`,
`[sighing]`, `[laughing]`, `[frustrated]`, `[angry]`, `[emphasis]`), limpia silencios muertos y
clava cada bloque a la duración real de sus clips con `--ajustar-a medicion`.

Fish Audio es un servicio de terceros: se usa con tu cuenta y tu clave (`python3 herramientas/claves.py guardar fish`
o FISH_API_KEY en `.env`) y lo pagás vos. La voz la elegís vos: una pública de su biblioteca (`--buscar`) o una
propia. Clonar una voz solo con permiso de su dueño. La clave nunca se guarda ni se imprime.

Uso:
  python3 herramientas/voz_fish.py --guia-tags
  python3 herramientas/voz_fish.py --buscar "narrador latino"
  python3 herramientas/voz_fish.py videos/<carpeta> --voz <id> --ajustar-a medicion              # cotiza sin gastar
  python3 herramientas/voz_fish.py videos/<carpeta> --voz <id> --ajustar-a medicion --confirmar  # gasta
La voz por defecto sale de `marca.json` → voz.fish_voz.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import claves
import config
import gasto

API = "https://api.fish.audio"
MODELO_DEFECTO = "drama-3"
USD_POR_MILLON_BYTES = 15.0
ATEMPO_MIN = 0.92
ATEMPO_MAX = 1.22

GUIA_TAGS_DRAMA3 = """Etiquetas de dramatización en línea para Fish Audio (`drama-3`):
  Tono / emoción : [sarcastic] [deadpan] [excited] [frustrated] [worried] [angry] [calm] [confident] [nervous]
  Actuación vocal: [whisper] [whispering] [sighing] [laughing] [chuckling] [giggles] [clear throat] [groaning]
  Ritmo y énfasis: [pause] [long pause] [emphasis] [pitch up] [angry outburst] [whisper in small voice]

Ejemplo en guion-off.txt:
  [deadpan] Todo empezó con un simple botón. [pause] [sarcastic] Claro, qué podía salir mal. [sighing] Cinco minutos después el servidor estaba en llamas."""


def _contar_palabras_habladas(texto: str) -> int:
    """Cuenta solo palabras habladas, ignorando acotaciones `[...]` o `<...>`."""
    limpio = re.sub(r"\[[^\]]+\]|<[^>]+>", " ", texto)
    return len(limpio.split())


def _clave_fish() -> str:
    return claves.leer("fish")


def _buscar_voces(texto: str, idioma: str = "es") -> None:
    k = _clave_fish()
    q = urllib.parse.urlencode({"page_size": 20, "title": texto, "language": idioma, "sort_by": "score"})
    req = urllib.request.Request(
        f"{API}/model?{q}",
        headers={"Authorization": f"Bearer {k}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", errors="replace")[:400].replace(k, "***")
        sys.exit(f"Fish Audio respondió {e.code}: {msg}")

    items = datos.get("items") or []
    if not items:
        print(f"No aparecieron voces en español para '{texto}'.")
        return
    for m in items:
        tags = ", ".join((m.get("tags") or [])[:5])
        print(f"{m['_id']}  ♥{m.get('like_count', 0):>5}  usos {m.get('task_count', 0):>7}  {m.get('title', '')[:55]}  · {tags}")


def _llamar_fish(texto: str, voz_id: str, modelo: str) -> bytes:
    k = _clave_fish()
    cuerpo = json.dumps({
        "text": texto,
        "reference_id": voz_id,
        "format": "mp3",
        "mp3_bitrate": 192,
        "normalize": True,
        "latency": "normal",
        "chunk_length": 300,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{API}/v1/tts",
        data=cuerpo,
        headers={
            "Authorization": f"Bearer {k}",
            "Content-Type": "application/json",
            "model": modelo,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", errors="replace")[:400].replace(k, "***")
        sys.exit(f"Fish Audio respondió {e.code}: {msg}")


def _duracion(ruta: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return round(float((r.stdout or "0").strip()), 3)


def _resolver_objetivos(especificacion: str | None, carpeta: Path, bloques: list[str]) -> list[float | None]:
    """Resuelve duración objetivo en segundos por cada bloque OFF (`medicion`, lista o total)."""
    n = len(bloques)
    if not especificacion:
        return [None] * n

    spec = especificacion.strip().lower()
    if spec == "medicion":
        med_path = carpeta / "clips" / "medicion.json"
        if not med_path.is_file():
            sys.exit(f"No existe {med_path}. Corré antes `medir_clips.py {carpeta}`.")
        med = json.loads(med_path.read_text(encoding="utf-8"))
        tramos = med.get("tramos_off") or []
        if tramos:
            if len(tramos) != n:
                sys.exit(
                    f"Descalce de bloques: `guion-off.txt` tiene {n} bloque(s), "
                    f"pero `medicion.json` midió {len(tramos)} tramo(s) OFF."
                )
            return [float(t["duracion_s"]) for t in tramos]
        dur_off = float(med.get("duracion_off_s") or 0)
        if dur_off <= 0:
            return [None] * n
        spec = str(dur_off)

    partes = [p.strip() for p in spec.split(",") if p.strip()]
    valores: list[float] = []
    for p in partes:
        try:
            v = float(p)
        except ValueError:
            sys.exit(f"`--ajustar-a` inválido: '{especificacion}'. Usá segundos (42.5), lista (28.5,9.0) o `medicion`.")
        if v <= 0.5:
            sys.exit(f"Objetivo demasiado corto en `--ajustar-a`: {v} s.")
        valores.append(v)

    if len(valores) == n:
        return valores
    if len(valores) == 1:
        total = valores[0]
        pals = [max(1, _contar_palabras_habladas(b)) for b in bloques]
        suma = sum(pals)
        return [round(total * (p / suma), 2) for p in pals]

    sys.exit(
        f"`--ajustar-a` trajo {len(valores)} valores, pero `guion-off.txt` tiene {n} bloques. "
        "Pasá un valor total, uno por bloque o `medicion`."
    )


def _limpiar_y_apretar(
    entrada_mp3: Path,
    salida_wav: Path,
    velocidad: float,
    pausa_max: float,
    objetivo_s: float | None = None,
) -> tuple[float, float]:
    """Convierte a WAV 48 kHz mono, recorta silencios largos (>pausa_max) y ajusta suavemente al objetivo."""
    tmp_limpio = salida_wav.with_name(salida_wav.stem + "-clean-tmp.wav")
    filtro_silencio = (
        f"silenceremove=start_periods=1:start_duration=0.05:start_threshold=-42dB:"
        f"stop_periods=-1:stop_duration={pausa_max:.2f}:stop_threshold=-42dB,aresample=48000"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-threads", "4", "-i", str(entrada_mp3),
            "-ac", "1", "-ar", "48000", "-af", filtro_silencio,
            "-c:a", "pcm_s16le", str(tmp_limpio),
        ],
        check=True,
    )
    dur_limpia = _duracion(tmp_limpio)
    factor = velocidad
    if objetivo_s and objetivo_s > 0.5 and dur_limpia > 0.1:
        factor_req = dur_limpia / objetivo_s
        factor = max(ATEMPO_MIN, min(ATEMPO_MAX, factor_req))
        if factor_req > ATEMPO_MAX:
            print(
                f"  ⚠ Texto largo para {objetivo_s:.2f} s (dura {dur_limpia:.2f} s limpio; "
                f"tope natural {ATEMPO_MAX}x). Conviene acortar ~{int((dur_limpia - objetivo_s * ATEMPO_MAX) * 3)} palabras."
            )
        elif factor_req < ATEMPO_MIN:
            print(
                f"  ⚠ Texto corto para {objetivo_s:.2f} s (dura {dur_limpia:.2f} s limpio; "
                f"piso natural {ATEMPO_MIN}x). Queda aire al final o conviene sumar palabras."
            )

    if abs(factor - 1.0) > 0.005:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-threads", "4", "-i", str(tmp_limpio),
                "-ac", "1", "-ar", "48000", "-af", f"atempo={factor:.3f}",
                "-c:a", "pcm_s16le", str(salida_wav),
            ],
            check=True,
        )
        tmp_limpio.unlink(missing_ok=True)
    else:
        tmp_limpio.replace(salida_wav)
    return _duracion(salida_wav), round(factor, 3)


def _leer_bloques(archivo: Path) -> list[str]:
    crudo = archivo.read_text(encoding="utf-8")
    bloques = []
    for parte in crudo.split("\n---"):
        lineas = [l.strip() for l in parte.strip().splitlines() if l.strip() and not l.strip().startswith("#")]
        texto = " ".join(lineas).strip()
        if texto:
            bloques.append(texto)
    return bloques


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera y mide voz en off dramatizada (Fish Audio drama-3).")
    ap.add_argument("carpeta", type=Path, nargs="?", help="Carpeta del episodio (ej. videos/shorts/2026-12-02-tema)")
    ap.add_argument("--voz", default=str(config.MARCA["voz"].get("fish_voz") or ""), help="ID de voz en Fish Audio (default: marca.json → voz.fish_voz)")
    ap.add_argument("--modelo", default=MODELO_DEFECTO, help="Modelo de Fish Audio (default: drama-3)")
    ap.add_argument("--velocidad", type=float, default=1.00, help="Aceleración suave sin cambiar tono (default: 1.00 natural)")
    ap.add_argument("--pausa-max", type=float, default=0.55, help="Pausa máxima permitida en segundos (default: 0.55 para conservar aire narrativo)")
    ap.add_argument(
        "--ajustar-a",
        type=str,
        default=None,
        help="Objetivo en segundos: un número (42.5), lista por bloque (28.5,9.0) o `medicion` (lee clips/medicion.json)",
    )
    ap.add_argument("--confirmar", action="store_true", help="Ejecuta el llamado pago a Fish Audio")
    ap.add_argument("--solo-medir", action="store_true", help="Re-procesa MP3 existentes sin volver a llamar a Fish")
    ap.add_argument("--guia-tags", action="store_true", help="Muestra las etiquetas de actuación soportadas por drama-3")
    ap.add_argument("--buscar", default="", help="Busca voces públicas en español en Fish Audio por palabra clave")
    ap.add_argument("--idioma", default="es", help="Idioma para `--buscar` (default: es)")
    args = ap.parse_args()

    if args.guia_tags:
        print(GUIA_TAGS_DRAMA3)
        return
    if args.buscar:
        _buscar_voces(args.buscar, args.idioma)
        return
    if not args.carpeta:
        ap.error("Pasá la carpeta del episodio, `--guia-tags` o `--buscar`.")

    if not args.voz:
        sys.exit("Falta la voz: pasá --voz <id> (buscala con --buscar) o guardala en marca.json → voz.fish_voz.")
    guion = args.carpeta / "guion-off.txt"
    if not guion.is_file():
        sys.exit(f"No existe {guion}. Separá los bloques [OFF] con líneas `---`.")

    bloques = _leer_bloques(guion)
    if not bloques:
        sys.exit(f"{guion} no tiene bloques de texto.")

    objetivos = _resolver_objetivos(args.ajustar_a, args.carpeta, bloques)
    total_bytes = sum(len(b.encode("utf-8")) for b in bloques)
    total_palabras = sum(_contar_palabras_habladas(b) for b in bloques)
    costo_est = (total_bytes / 1_000_000) * USD_POR_MILLON_BYTES

    print(f"Episodio: {args.carpeta.name}")
    print(f"Modelo: {args.modelo} · Voz: {args.voz} · Bloques [OFF]: {len(bloques)} · Palabras: {total_palabras}")
    for idx, (b, obj) in enumerate(zip(bloques, objetivos), start=1):
        pal = _contar_palabras_habladas(b)
        txt_obj = f" → objetivo {obj:.2f} s" if obj else ""
        print(f"  · Bloque {idx:02d}: {pal} palabras{txt_obj}")
    if not args.solo_medir:
        if not gasto.autorizar(args.carpeta, "fish", f"voz {args.modelo}, {total_palabras} palabras", costo_est,
                               args.confirmar, "voz final del guion aprobado"):
            return
        claves.leer("fish")
        gasto.anotar(args.carpeta, "fish", f"voz {args.modelo}", costo_est)

    carpeta_audio = args.carpeta / "audio"
    carpeta_audio.mkdir(parents=True, exist_ok=True)

    tiempos = []
    total_dur = 0.0
    for idx, (texto, objetivo_bloque) in enumerate(zip(bloques, objetivos), start=1):
        mp3 = carpeta_audio / f"off-{idx:02d}-raw.mp3"
        wav = carpeta_audio / f"off-{idx:02d}.wav"
        if args.solo_medir and not mp3.is_file():
            sys.exit(f"--solo-medir necesita {mp3}: no se vuelve a llamar a Fish sin cotizar.")
        if not args.solo_medir:
            datos = _llamar_fish(texto, args.voz, args.modelo)
            mp3.write_bytes(datos)
        pal = _contar_palabras_habladas(texto)
        dur, factor = _limpiar_y_apretar(mp3, wav, args.velocidad, args.pausa_max, objetivo_bloque)
        total_dur += dur
        dif = round(dur - objetivo_bloque, 2) if objetivo_bloque else None
        tiempos.append({
            "bloque": idx,
            "archivo": f"audio/{wav.name}",
            "palabras": pal,
            "objetivo_s": objetivo_bloque,
            "duracion_s": dur,
            "diferencia_s": dif,
            "factor_atempo": factor,
            "pps": round(pal / dur, 2) if dur > 0 else 0,
            "texto": texto,
        })
        aviso = f" (dif {dif:+.2f} s)" if dif is not None else ""
        print(f"  off-{idx:02d}.wav → {dur:5.2f} s ({pal} pal · {pal/dur:.1f} pal/s · x{factor:.2f}){aviso}")

    resumen = {
        "motor": "fish-audio",
        "voz": args.voz,
        "modelo": args.modelo,
        "velocidad": args.velocidad,
        "pausa_max": args.pausa_max,
        "ajustar_a": args.ajustar_a,
        "total_bloques_off": len(tiempos),
        "total_palabras_off": total_palabras,
        "duracion_total_off_s": round(total_dur, 2),
        "bloques": tiempos,
    }
    salida_json = carpeta_audio / "tiempos.json"
    salida_json.write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nTotal voz en off: {total_dur:.2f} s · Guardado en {salida_json}")


if __name__ == "__main__":
    main()
