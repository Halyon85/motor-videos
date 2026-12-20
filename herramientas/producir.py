"""Orquestador en un solo comando para la post-producción local de un episodio del canal.

Encadena todo el flujo sin pasos manuales repetitivos:
  1. `transcribir.py` → saca `audio/palabras.json` (timestamps exactos palabra por palabra)
  2. `compaginar.py`  → arma proyecto HyperFrames, valida (`check`) y renderiza `render/video-mudo.mp4`
  3. `mezcla_pro.py`  → mezcla voz natural, música con sidechain ducking y SFX (~ -16 LUFS) → `render/short-final.mp4`
  4. `hoja.py`        → genera hoja de contactos (`render/qa/`) y corre QA técnico completo

Uso:
  python3 herramientas/producir.py videos/shorts/<carpeta>
  python3 herramientas/producir.py videos/shorts/<carpeta> --solo-audio
  python3 herramientas/producir.py videos/shorts/<carpeta> --sin-transcribir
  python3 herramientas/producir.py videos/shorts/<carpeta> --estimado
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PY = sys.executable


def _correr(script: str, extra: list[str]) -> None:
    cmd = [PY, str(RAIZ / "herramientas" / script), *extra]
    print(f"\n▶ {' '.join(cmd)}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(f"Falló `{script}` (exit {r.returncode}).")


def main() -> None:
    ap = argparse.ArgumentParser(description="Corre toda la post-producción local de un episodio del canal.")
    ap.add_argument("carpeta", type=Path, help="Carpeta del episodio (con clips/, audio/ y plan-montaje.json)")
    ap.add_argument("--solo-audio", action="store_true", help="Solo re-mezcla audio sobre render/video-mudo.mp4 + QA")
    ap.add_argument("--sin-transcribir", action="store_true", help="Reutiliza audio/palabras.json existente")
    ap.add_argument("--estimado", action="store_true", help="Pasa --estimado a transcribir.py (pruebas sin Whisper)")
    ap.add_argument("--workers", type=int, default=2, help="Workers de HyperFrames render (default: 2 para cuidar RAM)")
    ap.add_argument("--sin-hojas", action="store_true", help="Omite generar JPGs de hoja de contactos (sí corre QA)")
    args = ap.parse_args()

    carpeta_str = str(args.carpeta)
    final_mp4 = args.carpeta / "render" / "short-final.mp4"

    if args.solo_audio:
        _correr("mezcla_pro.py", [carpeta_str])
        _correr("hoja.py", ["qa", str(final_mp4)])
        return

    if not args.sin_transcribir:
        tr_args = [carpeta_str]
        if args.estimado:
            tr_args.append("--estimado")
        _correr("transcribir.py", tr_args)

    _correr("compaginar.py", [carpeta_str, "--workers", str(args.workers)])
    _correr("mezcla_pro.py", [carpeta_str])

    if not args.sin_hojas:
        _correr("hoja.py", [str(final_mp4), "--fps", "2", "-o", str(args.carpeta / "render" / "qa")])
    _correr("hoja.py", ["qa", str(final_mp4)])
    print(f"\n✓ Episodio listo para revisión en: {final_mp4}")


if __name__ == "__main__":
    main()
