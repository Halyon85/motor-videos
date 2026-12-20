"""Molde para conectar otro servicio (otra API de avatares, clips o voz). Copialo como `<servicio>.py`.

Pasos (los puede hacer tu agente leyendo la documentación oficial del servicio):
  1. Copiá este archivo como `herramientas/proveedores/<servicio>.py` y cambiá NOMBRE y TIPOS.
  2. Sumá el servicio a SERVICIOS en `herramientas/claves.py` (variable de entorno y dónde se crea la clave).
  3. Completá solo las funciones de los TIPOS que ofrece, con los precios que publica el servicio.
  4. Agregalo a PROVEEDORES en `herramientas/proveedores/__init__.py`.
  5. Probá primero `cotizar` (no gasta). Con el «sí» de la persona dueña del proyecto, un pedido corto.

Reglas: la clave se lee siempre con `claves.leer(NOMBRE)` y nunca se imprime (usá `claves.tapar` en los errores);
nada se envía sin pasar antes por `gasto.autorizar`; si un pedido ya se envió, repetir el comando lo consulta,
no lo vuelve a pagar.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import claves  # noqa: E402,F401

NOMBRE = "mi-servicio"
TIPOS: tuple[str, ...] = ()          # alguno de: "presentador", "clip"


def cotizar_presentador(segundos_audio: float) -> float:
    """USD estimados para animar una imagen con `segundos_audio` de voz."""
    raise NotImplementedError


def enviar_presentador(imagen: Path, audio_wav: Path, actua: str) -> str:
    """Manda el pedido y devuelve su id. La imagen es el personaje; el audio, la voz exacta que tiene que decir."""
    raise NotImplementedError


def esperar_presentador(pedido: str, salida: Path, minutos: int = 20) -> None:
    """Espera el pedido y guarda el MP4 en `salida`."""
    raise NotImplementedError


def cotizar_clip(segundos: int, resolucion: str = "720p", imagenes: int = 0) -> float:
    raise NotImplementedError


def enviar_clip(prompt: str, segundos: int, aspecto: str = "9:16", resolucion: str = "720p", imagenes: list[Path] = ()) -> str:
    raise NotImplementedError


def esperar_clip(pedido: str, salida: Path, minutos: int = 15) -> None:
    raise NotImplementedError
