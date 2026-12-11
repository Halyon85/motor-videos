"""Hoja de revisión de director (v6): un cuadro cada N segundos con la frase que dice la voz debajo.

Sirve para comprobar, de un vistazo, que cada imagen cuenta lo que dice la voz (paso 7 de la skill
produccion-video). Lee `render/short-final.mp4` (o `video-mudo.mp4`) y `audio/palabras.json`.

Uso:
  python3 herramientas/revisar.py <ep> [--cada 2] [--columnas 5]
Salida: <ep>/render/revision/index.html (abrir en el navegador)
"""
from __future__ import annotations

import argparse
import html
import json
import subprocess
from pathlib import Path

def _dur(ruta: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def _frase(palabras: list[dict], t: float, ventana: float) -> str:
    return " ".join(p["texto"] for p in palabras if t - ventana <= float(p["ini"]) <= t + ventana)


def main() -> None:
    ap = argparse.ArgumentParser(description="Hoja de revisión: cuadro + frase de la voz.")
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--cada", type=float, default=2.0, help="Segundos entre cuadros (default 2)")
    ap.add_argument("--columnas", type=int, default=5)
    args = ap.parse_args()

    render = args.carpeta / "render"
    video = render / "short-final.mp4"
    if not video.is_file():
        video = render / "video-mudo.mp4"
    pal_path = args.carpeta / "audio" / "palabras.json"
    palabras = json.loads(pal_path.read_text(encoding="utf-8")) if pal_path.is_file() else []
    dur = _dur(video)
    tiempos = [round(args.cada / 2 + i * args.cada, 2) for i in range(int(dur // args.cada))]

    carpeta_rev = render / "revision"
    carpeta_rev.mkdir(parents=True, exist_ok=True)
    tarjetas = []
    for n, t in enumerate(tiempos):
        img = carpeta_rev / f"c{n:03d}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=640:-2", "-q:v", "3", str(img)], check=True)
        frase = html.escape(_frase(palabras, t, args.cada / 2) or "—")
        tarjetas.append(f'<figure><img src="{img.name}"><figcaption><b>{t:05.1f}s</b> {frase}</figcaption></figure>')
    pagina = f"""<!DOCTYPE html><html lang="es"><meta charset="utf-8"><title>Revisión · {html.escape(args.carpeta.name)}</title>
<style>body{{background:#0b0b0f;color:#eee;font:15px -apple-system,sans-serif;margin:24px}}
h1{{font-size:20px}}main{{display:grid;grid-template-columns:repeat({args.columnas},1fr);gap:14px}}
figure{{margin:0;background:#16161d;border-radius:10px;overflow:hidden}}img{{width:100%;display:block}}
figcaption{{padding:8px 10px;line-height:1.35}}b{{color:#a970ff}}</style>
<h1>Revisión de director · {html.escape(args.carpeta.name)} · ¿cada imagen cuenta lo que dice la voz?</h1>
<main>{''.join(tarjetas)}</main></html>"""
    destino = carpeta_rev / "index.html"
    destino.write_text(pagina, encoding="utf-8")
    print(f"✓ {destino} ({len(tarjetas)} cuadros)")


if __name__ == "__main__":
    main()
