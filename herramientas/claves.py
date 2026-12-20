"""Claves de API de quien usa el motor. Un solo lugar para leerlas y guardarlas.

El motor es gratis y no trae ninguna clave. Cada servicio pago (voz, avatar, clips, imágenes) se usa con la
cuenta y la clave de la persona que lo corre: ella elige el servicio, paga lo que use y se hace cargo de su cuenta.

De dónde sale cada clave, en este orden:
  1. Una variable de entorno o el archivo `.env` de la raíz (nunca se sube al repo).
  2. Solo en macOS: el Llavero, en el registro `motor-videos-<servicio>`.

Nunca se imprime, nunca se guarda en un archivo del proyecto y nunca viaja en una URL.

Uso:
  python3 herramientas/claves.py              # qué servicios tienen clave cargada (sin mostrarlas)
  python3 herramientas/claves.py guardar vivix  # pide la clave oculta y la guarda en el Llavero (macOS)
  python3 herramientas/claves.py borrar vivix
"""
from __future__ import annotations

import os
import subprocess
import sys

import config

# servicio: (variable de entorno, dónde se saca, para qué sirve)
SERVICIOS: dict[str, tuple[str, str, str]] = {
    "gemini": ("GEMINI_API_KEY", "https://aistudio.google.com/apikey", "voz (Gemini TTS) e imágenes"),
    "fish": ("FISH_API_KEY", "https://fish.audio/app/api-keys/", "voz actuada (Fish Audio)"),
    "vivix": ("VIVIX_API_KEY", "https://vivix.ai (panel de la API)", "presentador que habla y clips de video (Vivix)"),
}
PREFIJO_LLAVERO = "motor-videos-"


def _llavero(servicio: str) -> str:
    if not config.SECURITY.endswith("security"):
        return ""
    r = subprocess.run([config.SECURITY, "find-generic-password", "-s", PREFIJO_LLAVERO + servicio, "-w"],
                       capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def hay(servicio: str) -> bool:
    variable = SERVICIOS.get(servicio, (servicio.upper() + "_API_KEY",))[0]
    return bool(os.environ.get(variable, "").strip() or _llavero(servicio))


def leer(servicio: str, variable: str | None = None) -> str:
    """Devuelve la clave o corta con un mensaje claro. Nunca la imprime."""
    variable = variable or SERVICIOS.get(servicio, (servicio.upper() + "_API_KEY",))[0]
    clave = os.environ.get(variable, "").strip() or _llavero(servicio)
    if clave:
        return clave
    donde = SERVICIOS.get(servicio, ("", "el panel de ese servicio", ""))[1]
    sys.exit(
        f"Falta tu clave de {servicio}. El motor no trae claves: cada servicio se usa con tu propia cuenta y lo paga quien lo usa.\n"
        f"  1. Creala en {donde}.\n"
        f"  2. Guardala sin escribirla en ningún archivo del proyecto:\n"
        f"     macOS:          python3 herramientas/claves.py guardar {servicio}\n"
        f"     Linux/Windows:  definí {variable} en `.env` (no se sube al repo) o como variable de entorno."
    )


def tapar(texto: str, *claves: str) -> str:
    """Borra cualquier clave de un texto antes de mostrarlo (mensajes de error de una API, por ejemplo)."""
    for c in claves:
        if c:
            texto = texto.replace(c, "***")
    return texto


def _guardar(servicio: str) -> None:
    if not config.SECURITY.endswith("security"):
        sys.exit(f"El Llavero es solo de macOS. En este sistema definí {SERVICIOS.get(servicio, (servicio.upper() + '_API_KEY',))[0]} en `.env`.")
    # La clave no pasa por la línea de comandos (otro usuario la vería en `ps`): `security` la pide, oculta.
    print(f"Pegá tu clave de {servicio} cuando el Llavero la pida (dos veces; no se ve al escribir).")
    r = subprocess.run([config.SECURITY, "add-generic-password", "-U", "-a", config.LLAVERO_CUENTA,
                        "-s", PREFIJO_LLAVERO + servicio, "-w"])
    if r.returncode:
        sys.exit("El Llavero no la aceptó.")
    print(f"Guardada en el Llavero como {PREFIJO_LLAVERO}{servicio}.")


def main() -> None:
    args = sys.argv[1:]
    if args[:1] == ["guardar"] and len(args) == 2:
        return _guardar(args[1])
    if args[:1] == ["borrar"] and len(args) == 2:
        subprocess.run([config.SECURITY, "delete-generic-password", "-s", PREFIJO_LLAVERO + args[1]], capture_output=True)
        return print(f"Si había una clave de {args[1]} en el Llavero, ya no está.")
    if args:
        sys.exit(__doc__)
    print("El motor es gratis. Los servicios de abajo son de terceros: se usan con tu cuenta y los pagás vos.\n")
    for s, (variable, donde, para) in SERVICIOS.items():
        print(f"  {'✓' if hay(s) else '·'} {s:<7} {para:<48} {'cargada' if hay(s) else 'sin clave · ' + donde}")
    print("\nPara otro servicio que no esté en la lista: herramientas/proveedores/LEEME.md")


if __name__ == "__main__":
    main()
