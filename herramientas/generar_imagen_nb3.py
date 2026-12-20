"""Genera o edita imágenes con Google Nano Banana 3 (`models/gemini-nano-banana-3`) vía API de Google AI Studio.

Usa las funciones NATIVAS del modelo (v6, 09/12/2026): fondo transparente (PNG RGBA), escenas separadas en capas
móviles, SVG editable por capas y ampliación a 4K/8K sin cambiar el diseño. Sin trucos caseros de recorte.

OJO: la API cobra por imagen. Si ya pagás una suscripción que incluye generación (Flow / Gemini web), conviene
generar ahí; esta herramienta es el respaldo por API, siempre con aprobación antes de gastar.

Es un servicio de Google: se usa con tu clave (GEMINI_API_KEY o GOOGLE_AI_STUDIO_API_KEY en `.env`, o
`python3 herramientas/claves.py guardar gemini`) y se cobra en tu cuenta. Sin `--si` solo cotiza: no envía nada.
Sin dependencias externas (solo stdlib).

Uso:
  python3 herramientas/generar_imagen_nb3.py --prompt "..." --aspect 4:5 \
    --ref marca/logo.png --salida videos/<carpeta>/imagenes/01-portada.png            # cotiza
  (sumar --si --motivo "..." para generar de verdad; el tope sale de videos/<carpeta>/encargo.json)

  Composición con fondo transparente nativo (para la escena `frases`):
  python3 herramientas/generar_imagen_nb3.py --transparente --aspect 16:9 \
    --prompt "..." --salida <ep>/composiciones/03-mozo-entre-mesa-y-cocina.png
  Por capas animables: --capas · SVG editable: --svg · Ampliar a 4K/8K: --ampliar --ref <png> --size 4K
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import claves
import config
import gasto

MODELO_DEFAULT = "gemini-nano-banana-3"
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
# Estimado por imagen. El precio real es el que publica Google (ai.google.dev/pricing) y puede cambiar.
USD_POR_IMAGEN = {"1K": 0.04, "2K": 0.08, "4K": 0.16, "8K": 0.32}
EXT_POR_MIME = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/svg+xml": ".svg"}


def _api_key() -> str:
    """Tu clave de Google AI Studio: GEMINI_API_KEY (o GOOGLE_AI_STUDIO_API_KEY) en el entorno o `.env`, o
    `python3 herramientas/claves.py guardar gemini`. Nunca se imprime."""
    return os.environ.get("GOOGLE_AI_STUDIO_API_KEY", "").strip() or claves.leer("gemini")


def _cargar_imagen(ruta: Path) -> dict:
    mime, _ = mimetypes.guess_type(str(ruta))
    if not mime or not mime.startswith("image/"):
        ext = ruta.suffix.lower()
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext, "image/png")
    data = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return {"inlineData": {"mimeType": mime, "data": data}}


def recortar_margen(ruta: Path, margen: int = 24) -> None:
    """Saca el margen transparente sobrante de un PNG RGBA (deja `margen` px). No toca los colores."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(ruta), "-vf", "alphaextract,bbox=min_val=16", "-f", "null", "-"],
                       capture_output=True, text=True)
    cajas = [l for l in r.stderr.splitlines() if "x1:" in l]
    if not cajas:
        return
    v = dict(par.split(":", 1) for par in cajas[-1].split() if par.count(":") == 1 and par.split(":")[0] in ("x1", "x2", "y1", "y2"))
    x1, x2, y1, y2 = (int(v[k]) for k in ("x1", "x2", "y1", "y2"))
    x1, y1 = max(0, x1 - margen), max(0, y1 - margen)
    w, h = x2 - x1 + 1 + margen, y2 - y1 + 1 + margen
    tmp = ruta.with_name(ruta.stem + ".tmp.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ruta), "-vf", f"crop={w}:{h}:{x1}:{y1}", str(tmp)], check=True)
    tmp.replace(ruta)


def generar(
    prompt: str,
    salida: Path,
    refs: list[Path] | None = None,
    aspect: str = "4:5",
    image_size: str = "2K",
    modelo: str = MODELO_DEFAULT,
    fondo: str | None = None,
    tarea: str | None = None,
) -> list[Path]:
    key = _api_key()
    parts: list[dict] = []
    for ref in (refs or []):
        if not ref.is_file():
            sys.exit(f"No existe la referencia: {ref}")
        parts.append(_cargar_imagen(ref))
    parts.append({"text": prompt})

    image_cfg: dict[str, str] = {}
    if aspect:
        image_cfg["aspectRatio"] = aspect
    if image_size:
        image_cfg["imageSize"] = image_size
    if fondo:  # nativo: AUTO | OPAQUE | TRANSPARENT (TRANSPARENT devuelve PNG RGBA)
        image_cfg["background"] = fondo
    if tarea:  # nativo: SVG_LAYERING (SVG editable por capas, hasta 2K) | UPSCALE (2K/4K/8K sin cambiar el diseño)
        image_cfg["task"] = tarea

    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"], **({"imageConfig": image_cfg} if image_cfg else {})},
    }
    req = urllib.request.Request(
        f"{API_BASE}/{modelo}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace").replace(key, "[OCULTO]")
        sys.exit(f"Error HTTP {e.code} en {modelo}: {err[:800]}")

    imagenes: list[tuple[bytes, str]] = []
    notas: list[str] = []
    for cand in data.get("candidates") or []:
        for p in (cand.get("content") or {}).get("parts") or []:
            if "inlineData" in p:
                imagenes.append((base64.b64decode(p["inlineData"]["data"]), p["inlineData"].get("mimeType", "image/png")))
            elif "text" in p:
                notas.append(p["text"])
    if not imagenes:
        sys.exit(f"El modelo no devolvió imagen. Respuesta: {json.dumps(data, ensure_ascii=False)[:800]}")

    salida.parent.mkdir(parents=True, exist_ok=True)
    guardadas: list[Path] = []
    for n, (datos, mime) in enumerate(imagenes):
        ext = EXT_POR_MIME.get(mime, salida.suffix or ".png")
        # Varias imágenes = capas: capa-00 es el fondo limpio; las siguientes, capas RGBA a lienzo completo
        destino = salida.with_suffix(ext) if len(imagenes) == 1 else salida.with_name(f"{salida.stem}-capa-{n:02d}{ext}")
        destino.write_bytes(datos)
        # Composición suelta transparente: sin margen vacío (las capas NO se recortan: su posición importa)
        if fondo == "TRANSPARENT" and len(imagenes) == 1 and ext == ".png":
            recortar_margen(destino)
        guardadas.append(destino)
        print(f"✓ Generada ({mime}, {len(datos) / 1024:.0f} KB): {destino}")
    for nota in notas:
        print(f"  nota del modelo: {nota.strip()[:300]}")
    return guardadas


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera imágenes con Nano Banana 3 (Google AI Studio).")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--ref", type=Path, action="append", default=[], help="Imagen de referencia (repetible)")
    ap.add_argument("--aspect", default="4:5", help="Aspect ratio (ej. 4:5, 1:1, 9:16, 16:9)")
    ap.add_argument("--size", default="2K", help="Tamaño (1K, 2K, 4K, 8K)")
    ap.add_argument("--modelo", default=MODELO_DEFAULT)
    ap.add_argument("--transparente", action="store_true",
                    help="Fondo transparente NATIVO (PNG RGBA): composiciones y objetos para la escena `frases`")
    ap.add_argument("--capas", action="store_true",
                    help="Transparente + escena separada en capas móviles (fondo limpio + una capa por elemento)")
    ap.add_argument("--svg", action="store_true", help="SVG editable por capas (task SVG_LAYERING, hasta 2K)")
    ap.add_argument("--ampliar", action="store_true",
                    help="Amplía la imagen de --ref sin cambiar el diseño (task UPSCALE); usar --size 4K u 8K")
    ap.add_argument("--si", action="store_true", help="Generar de verdad (cobra en tu cuenta de Google)")
    ap.add_argument("--motivo", help="Qué se buscó en la biblioteca y por qué hace falta una imagen nueva (obligatorio con --si)")
    args = ap.parse_args()

    carpeta = args.salida.resolve().parent  # gasto busca el encargo.json del video desde acá hacia arriba
    usd = USD_POR_IMAGEN.get(args.size.upper(), 0.32) * (3 if args.capas else 1)
    if not gasto.autorizar(carpeta, "google", f"imagen {args.size} {args.aspect}", usd, args.si, args.motivo):
        return
    _api_key()  # sin clave corta acá, antes de anotar nada
    gasto.anotar(carpeta, "google", f"imagen {args.salida.name}", usd)  # antes de enviar: lo que entra se cobra
    prompt = args.prompt
    fondo = "TRANSPARENT" if (args.transparente or args.capas) else None
    tarea = "SVG_LAYERING" if args.svg else ("UPSCALE" if args.ampliar else None)
    if args.capas:
        prompt += (" Decompose the scene into separate movable transparent layers: one clean background layer "
                   "and one full-canvas transparent layer per main element, so each can be animated independently.")
    generar(prompt, args.salida, refs=args.ref, aspect=args.aspect, image_size=args.size, modelo=args.modelo,
            fondo=fondo, tarea=tarea)


if __name__ == "__main__":
    main()
