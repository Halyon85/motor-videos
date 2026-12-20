"""Servicios de generación que el motor sabe usar. Cada uno con la cuenta y la clave de quien corre el motor."""
from __future__ import annotations

import importlib
import sys

PROVEEDORES = {
    # tipo: servicios conectados (el primero es el que se ofrece por defecto)
    "presentador": ["vivix"],
    "clip": ["vivix"],
}


def cargar(nombre: str):
    if not any(nombre in v for v in PROVEEDORES.values()):
        sys.exit(f"«{nombre}» no está conectado. Conectados: {sorted({p for v in PROVEEDORES.values() for p in v})}. "
                 "Para sumar otro: herramientas/proveedores/LEEME.md")
    return importlib.import_module(f"proveedores.{nombre}")


def elegir(tipo: str, nombre: str | None) -> object:
    disponibles = PROVEEDORES.get(tipo) or []
    if nombre is None:
        if not disponibles:
            sys.exit(f"No hay servicios conectados para «{tipo}».")
        nombre = disponibles[0]
    modulo = cargar(nombre)
    if tipo not in modulo.TIPOS:
        sys.exit(f"{nombre} no ofrece «{tipo}».")
    return modulo
