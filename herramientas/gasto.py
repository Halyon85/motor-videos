"""Freno 1 dentro del código: ninguna herramienta paga gasta sin cotizar, sin `--si` y por encima del tope del video.

Lo usan todas las herramientas que llaman a un servicio pago (voz, presentador, clips, imágenes):

    import gasto
    if not gasto.autorizar(carpeta, "vivix", "presentador P1, 6,2 s", usd=0.05, si=args.si, motivo=args.motivo):
        return          # solo cotizó: no se envió nada
    claves.leer("vivix")                                   # sin clave corta acá, sin anotar nada
    gasto.anotar(carpeta, "vivix", "presentador P1", usd=0.05)   # antes de enviar
    ...llamar a la API...

El tope sale de `presupuesto` en el `encargo.json` del video (la carpeta dada o la primera de arriba), en USD: «15 USD».
Sin encargo.json, con «0 USD», sin número o en otra moneda, no se gasta nada. Lo gastado queda en `gastos.jsonl` junto al
encargo, sin claves, y se anota antes de enviar.

Los precios son estimados con lo que publica cada servicio: el que manda es el que muestra su panel antes de enviar.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


def encargo(carpeta: Path | None) -> Path | None:
    """La carpeta del video que tiene encargo.json: la dada o la primera de arriba (sin salir del repo).
    Todas las herramientas pagas usan esta misma carpeta, así el tope y el registro son uno solo por video."""
    if carpeta is None:
        return None
    c = Path(carpeta).resolve()
    for p in (c, *c.parents):
        if (p / "encargo.json").is_file():
            return p
        if p == RAIZ or p == p.parent:
            return None
    return None


def tope_usd(carpeta: Path | None) -> float | None:
    """Tope del video en USD, o None si no hay encargo.json. Sin «USD» o sin número, el tope es 0: no se gasta."""
    base = encargo(carpeta)
    if base is None:
        return None
    texto = str(json.loads((base / "encargo.json").read_text(encoding="utf-8")).get("presupuesto", ""))
    m = re.search(r"(\d+(?:[.,]\d+)?)", texto)
    if not m or not re.search(r"\b(USD|US\$|U\$S|dólares?|dolares?)\b", texto, re.I):
        return 0.0
    return float(m.group(1).replace(",", "."))   # «1.500 USD» se lee 1,5: si hay duda, el lado que frena


def gastado_usd(carpeta: Path | None) -> float:
    base = encargo(carpeta)
    ruta = base / "gastos.jsonl" if base else None
    if not ruta or not ruta.is_file():
        return 0.0
    return sum(float(json.loads(l).get("usd", 0)) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip())


def autorizar(carpeta: Path | None, servicio: str, que: str, usd: float, si: bool, motivo: str | None = None) -> bool:
    """Muestra el costo y decide. Devuelve True solo si se puede gastar; si no, explica por qué y no envía nada.
    Con True, el que llama tiene que `anotar` ANTES de enviar: lo que entra al servicio se cobra aunque la respuesta falle."""
    print(f"  Costo estimado en {servicio}: ≈ {usd:.3f} USD · {que}")
    print("  (Es un servicio de terceros: se cobra en tu cuenta. El precio real es el que muestra su panel.)")
    if usd < 0:
        sys.exit("Costo negativo: revisá los datos del pedido. No se envió nada.")
    base = encargo(carpeta)
    if base is None:
        print("  ✗ No hay encargo.json en esta carpeta ni más arriba: sin tope no se gasta. Crealo con "
              "`python3 herramientas/iniciar.py --nuevo ... --presupuesto \"5 USD\"` o escribí uno con {\"presupuesto\": \"5 USD\"}.")
        if si:
            sys.exit("No se envió nada.")
        return False
    tope, usado = tope_usd(base), gastado_usd(base)
    if usado + usd > tope + 1e-9:
        print(f"  ✗ Pasa el tope del video: ya van {usado:.3f} USD de {tope:g} USD (encargo.json de {base.name}). "
              "El presupuesto va en USD (por ejemplo «5 USD»). Subilo solo si la persona dueña del proyecto lo aprueba. No se envió nada.")
        if si:
            sys.exit(1)
        return False
    print(f"  Tope del video: {tope:g} USD · ya gastado {usado:.3f} USD · queda {tope - usado:.3f} USD")
    if not si:
        print("  (Solo cotización. No se envió nada. Para generar de verdad: repetir con --si (o --confirmar en las de voz) y --motivo.)")
        return False
    if not (motivo or "").strip():
        sys.exit("Falta --motivo: qué se buscó en la biblioteca y por qué hace falta generar algo nuevo. No se envió nada.")
    return True


def anotar(carpeta: Path | None, servicio: str, que: str, usd: float, **extra) -> None:
    """Suma el gasto al registro del video. Se llama justo antes de enviar (después de `autorizar`)."""
    base = encargo(carpeta)
    if base is None:
        sys.exit("No hay encargo.json: no se puede anotar el gasto, así que no se envía nada.")
    fila = {"cuando": datetime.now().isoformat(timespec="seconds"), "servicio": servicio, "que": que, "usd": round(usd, 4), **extra}
    with (base / "gastos.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 herramientas/gasto.py videos/<carpeta>   → tope y gastado de ese video")
    c = Path(sys.argv[1])
    print(f"Tope: {tope_usd(c)} USD · gastado: {gastado_usd(c):.3f} USD")
