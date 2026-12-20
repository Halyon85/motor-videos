"""Clips de escenas actuadas (personajes, situaciones) por el servicio que elijas, con tu cuenta y tu clave.

Para los cortes de personajes que se ven en los videos de Max in the Loop. Si tu generador favorito no tiene API
(por ejemplo Flow, en la web), generalo ahí, bajá el MP4 a `videos/<carpeta>/clips/` y seguí con el montaje igual.

  python3 herramientas/clip.py videos/<carpeta> C1 --prompt "..." --seg 6 --aspecto 9:16 [--ref imagen.png]          # cotiza
  python3 herramientas/clip.py videos/<carpeta> C1 --prompt "..." --seg 6 --aspecto 9:16 --si --motivo "..."        # gasta
Servicios conectados y cómo sumar otro: herramientas/proveedores/LEEME.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claves  # noqa: E402
import gasto  # noqa: E402
import proveedores  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("nombre", help="nombre corto del clip: queda como clips/<nombre>.mp4")
    ap.add_argument("--prompt", required=True, help="qué pasa, en orden: lugar, encuadre, acción por tiempos. Sin texto legible")
    ap.add_argument("--seg", type=int, default=6)
    ap.add_argument("--aspecto", default="9:16", choices=["9:16", "16:9", "1:1"])
    ap.add_argument("--res", default="720p", choices=["720p", "1080p"])
    ap.add_argument("--ref", type=Path, action="append", default=[], help="imagen de referencia (personaje, lugar). Repetible")
    ap.add_argument("--proveedor")
    ap.add_argument("--si", action="store_true", help="enviar de verdad: gasta en tu cuenta del servicio")
    ap.add_argument("--motivo")
    a = ap.parse_args()
    prov = proveedores.elegir("clip", a.proveedor)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", a.nombre):
        sys.exit("El nombre del clip va sin espacios ni signos (letras, números, - y _).")
    if not a.carpeta.is_dir():
        sys.exit(f"No existe la carpeta {a.carpeta}: revisá la ruta (no se crea sola).")
    for r in a.ref:
        if not r.is_file():
            sys.exit(f"No está la imagen de referencia {r}. No se envió nada.")
    (a.carpeta / "clips").mkdir(exist_ok=True); (a.carpeta / "privado").mkdir(exist_ok=True)
    salida, ficha = a.carpeta / "clips" / f"{a.nombre}.mp4", a.carpeta / "privado" / f"clip-{a.nombre}.json"
    if salida.exists():
        sys.exit(f"Ya existe {salida}: para otra versión usá otro nombre.")
    if not ficha.exists():
        usd = prov.cotizar_clip(a.seg, a.res, len(a.ref))
        if not gasto.autorizar(a.carpeta, prov.NOMBRE, f"clip {a.nombre}, {a.seg} s {a.aspecto}", usd, a.si, a.motivo):
            return
        claves.leer(prov.NOMBRE)
        orden = {"clip": a.nombre, "proveedor": prov.NOMBRE, "prompt": a.prompt, "seg": a.seg, "aspecto": a.aspecto}
        with ficha.open("x", encoding="utf-8") as f:
            json.dump(orden, f, indent=2, ensure_ascii=False)
        gasto.anotar(a.carpeta, prov.NOMBRE, f"clip {a.nombre}", usd)  # antes de enviar: lo que entra se cobra
        orden["pedido"] = prov.enviar_clip(a.prompt, a.seg, a.aspecto, a.res, a.ref)
        ficha.write_text(json.dumps(orden, indent=2, ensure_ascii=False), encoding="utf-8")
    orden = json.loads(ficha.read_text(encoding="utf-8"))
    if not orden.get("pedido"):
        sys.exit(f"El pedido anterior quedó a medias ({ficha}). Mirá el panel del servicio: si no figura, borrá ese archivo y repetí.")
    prov.esperar_clip(orden["pedido"], salida)
    print(f"Guardado: {salida}")


if __name__ == "__main__":
    main()
