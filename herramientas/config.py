"""Configuración de marca del motor de videos.

Todas las herramientas leen de acá lo que cambia de un canal a otro: nombre, color de acento, voz,
correcciones de transcripción, cuentas de redes y almacenamiento temporal. Nada de eso va escrito en el código.

De dónde sale cada cosa:
  - `marca.json` en la raíz del proyecto (o la ruta de la variable `VIDEO_MARCA`): datos de la marca. NO lleva claves.
    Copiá `marca.ejemplo.json` a `marca.json` y completalo.
  - `.env` en la raíz del proyecto (no se sube al repo) o variables de entorno: las claves.
    En macOS las claves también pueden vivir en el Llavero; en Linux o en la nube, solo por variables.

Uso desde una herramienta:
    import config
    config.ACENTO            # color de acento de la marca
    config.NOMBRE            # nombre del canal
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

DEFECTOS: dict = {
    "nombre": "Mi Canal",
    "acento": "#9B5CFF",
    "voz": {
        # Voz de Gemini TTS: una prearmada (ej. "Charon", "Kore", "Puck") o el id de una voz propia.
        "gemini_voz": "Charon",
        # Modelo de Gemini TTS (se puede cambiar también con la variable de entorno GEMINI_TTS_MODEL).
        "gemini_modelo": "gemini-3.8-flash-tts",
        # Dirección de actuación por defecto. Vacío = usa la del motor.
        "gemini_estilo": "",
        # Registro y acento del narrador. Entra en la dirección de todas las tomas.
        "registro": "español neutro, de tú",
    },
    # Estilo visual y formato sugeridos por defecto (el agente siempre pregunta antes de cada video).
    "estilo_defecto": "marca",
    "formato_defecto": "9x16",
    # Lo que sigue no lo usa el código: lo lee el agente para escribir guion, storyboard y textos de subida.
    "tono": {"reglas": [], "nunca": []},
    "llamada_a_la_accion": "",
    "enlaces": [],
    "personajes": [],
    # Nombres propios que la transcripción suele escribir mal: [expresión regular, texto correcto].
    "correcciones_transcripcion": [],
    "cuentas": {
        "instagram_usuario": "",
        "instagram_id": "",
        "tiktok_usuario": "",
    },
    # Depósito temporal (Cloudflare R2) para pasar el video a Instagram y a Buffer por enlace.
    "almacen_temporal": {
        "r2_bucket": "",
        "r2_host_publico": "",
        "cloudflare_cuenta": "",
    },
    # Solo macOS: nombres de los registros del Llavero donde están las claves.
    "llavero": {
        "cuenta": "",
        "youtube": "youtube-oauth",
        "buffer": "buffer-api",
        "meta_servicio": "meta-api",
        "meta_cuenta": "meta-api-token",
    },
}


def _mezclar(base: dict, extra: dict) -> dict:
    salida = dict(base)
    for clave, valor in (extra or {}).items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = _mezclar(salida[clave], valor)
        else:
            salida[clave] = valor
    return salida


def _cargar_env() -> None:
    """Suma al entorno las claves de `<raíz>/.env` sin pisar las que ya estén definidas."""
    ruta = RAIZ / ".env"
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def _cargar_marca() -> dict:
    ruta = Path(os.environ.get("VIDEO_MARCA") or (RAIZ / "marca.json"))
    if not ruta.is_file():
        return _mezclar(DEFECTOS, {})
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"`{ruta}` no es JSON válido: {e}")
    return _mezclar(DEFECTOS, datos)


_cargar_env()
MARCA = _cargar_marca()

NOMBRE: str = str(MARCA["nombre"])
ACENTO: str = str(MARCA["acento"])
VOZ_GEMINI: str = str(MARCA["voz"].get("gemini_voz") or "")
VOZ_MODELO: str = str(os.environ.get("GEMINI_TTS_MODEL") or MARCA["voz"].get("gemini_modelo") or "gemini-3.8-flash-tts")
VOZ_ESTILO: str = str(MARCA["voz"].get("gemini_estilo") or "")
VOZ_REGISTRO: str = str(MARCA["voz"].get("registro") or "español neutro")
ESTILO_DEFECTO: str = str(MARCA.get("estilo_defecto") or "marca")
FORMATO_DEFECTO: str = str(MARCA.get("formato_defecto") or "9x16")
CORRECCIONES: list[tuple[str, str]] = [(str(a), str(b)) for a, b in MARCA["correcciones_transcripcion"]]

INSTAGRAM_USUARIO: str = str(MARCA["cuentas"].get("instagram_usuario") or "")
INSTAGRAM_ID: str = str(MARCA["cuentas"].get("instagram_id") or "")
TIKTOK_USUARIO: str = str(MARCA["cuentas"].get("tiktok_usuario") or "")

R2_BUCKET: str = str(MARCA["almacen_temporal"].get("r2_bucket") or "")
R2_HOST_PUBLICO: str = str(MARCA["almacen_temporal"].get("r2_host_publico") or "")
CLOUDFLARE_CUENTA: str = str(MARCA["almacen_temporal"].get("cloudflare_cuenta") or "")

LLAVERO: dict = MARCA["llavero"]
LLAVERO_CUENTA: str = str(LLAVERO.get("cuenta") or os.environ.get("USER") or "")

# Programa del Llavero de macOS. Fuera de macOS se usa `false`: devuelve error y cada herramienta
# sigue de largo hasta su mensaje «falta la clave», sin romperse.
SECURITY: str = "/usr/bin/security" if Path("/usr/bin/security").exists() else (shutil.which("false") or "false")
