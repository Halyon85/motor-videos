"""Vivix (vivix.ai): presentador que habla con tu voz (modelo A1) y clips de video (modelo W1.2).

Servicio de terceros: se usa con tu propia cuenta y tu clave (`python3 herramientas/claves.py guardar vivix`).
Lo que se sube para generar (imagen del personaje, audio) queda en una dirección pública de su CDN: no subas
datos de clientes ni una voz que no sea tuya o que no tengas permiso de usar.

Precios estimados con lo publicado en docs.vivix.ai (revisar antes de una tanda: pueden cambiar).
"""
from __future__ import annotations

import base64
import json
import mimetypes
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import claves  # noqa: E402

NOMBRE = "vivix"
TIPOS = ("presentador", "clip")
BASE = "https://api.vivix.ai"
USD_POR_CREDITO = 0.003
A1_CREDITOS_SEG = 2.5          # presentador: créditos A por segundo de audio
W12_USD_SEG = {"720p": 0.005, "1080p": 0.010, "1440p": 0.015}   # clips W1.2, USD por segundo
REF_IMG_USD = 0.015


def _pedir(metodo: str, ruta: str, cuerpo: bytes | None = None, tipo: str = "application/json") -> dict:
    clave = claves.leer(NOMBRE)
    req = urllib.request.Request(BASE + ruta, data=cuerpo, method=metodo)
    req.add_header("Authorization", "Bearer " + clave)
    if cuerpo is not None:
        req.add_header("Content-Type", tipo)
    try:
        with urllib.request.urlopen(req, timeout=150) as r:
            datos = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            datos = json.loads(e.read().decode())
        except Exception:
            sys.exit(f"Error HTTP {e.code} de Vivix.")
    if datos.get("code") != 0:
        sys.exit(claves.tapar(f"Vivix respondió error {datos.get('code')}: {datos.get('message')}", clave))
    return datos.get("data") or {}


def saldo() -> dict:
    return {b.get("scope"): b.get("available", 0) for b in _pedir("GET", "/v1/balance").get("balances", [])}


def subir(ruta: Path) -> str:
    """Sube una imagen o un audio de referencia y devuelve su URL (pública)."""
    ruta = Path(ruta)
    mime = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
    mime = {"audio/x-wav": "audio/wav", "audio/mp4a-latm": "audio/mp4"}.get(mime, mime)
    destino = {"image": "images", "audio": "audios", "video": "videos"}.get(mime.split("/")[0])
    if not destino:
        sys.exit(f"Vivix no acepta {mime}")
    if ruta.stat().st_size > 10 * 1024 * 1024:
        sys.exit(f"{ruta.name} pesa más de 10 MB (límite de Vivix).")
    borde = uuid.uuid4().hex
    cuerpo = (f"--{borde}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{ruta.name}\"\r\n"
              f"Content-Type: {mime}\r\n\r\n").encode() + ruta.read_bytes() + f"\r\n--{borde}--\r\n".encode()
    return _pedir("POST", f"/v1/files/{destino}", cuerpo, f"multipart/form-data; boundary={borde}")["url"]


def _bajar(url: str, salida: Path) -> None:
    if urllib.parse.urlparse(url).scheme != "https":
        sys.exit("Vivix devolvió una dirección que no es https: no se baja.")
    tmp = salida.with_name("bajando-" + salida.name)
    with urllib.request.urlopen(url, timeout=150) as r:
        if urllib.parse.urlparse(r.geturl()).scheme != "https":  # una redirección a http no se sigue
            sys.exit("La descarga terminó en una dirección que no es https: no se guarda.")
        datos = r.read()
    if datos.startswith(b"#EXTM3U"):  # a veces entrega una lista HLS en lugar del MP4
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-protocol_whitelist", "https,tls,tcp,crypto", "-f", "hls", "-i", url,
                        "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-movflags", "+faststart", str(tmp)], check=True)
    else:
        tmp.write_bytes(datos)
    tmp.rename(salida)


# ── Presentador: una imagen del personaje + tu audio exacto → toma con los labios sincronizados (720p)
def cotizar_presentador(segundos_audio: float) -> float:
    return A1_CREDITOS_SEG * segundos_audio * USD_POR_CREDITO


def enviar_presentador(imagen: Path, audio_wav: Path, actua: str) -> str:
    """Devuelve el id del pedido. `actua`: dirección en inglés (gesto, mirada, encuadre). Gasta: llamar solo después de gasto.autorizar."""
    url_imagen = subir(imagen)
    args = {"model": "vivix-a1", "resolution": "720p", "prompt": actua, "first_frame_image": url_imagen,
            "audio_data": base64.b64encode(Path(audio_wav).read_bytes()).decode()}
    return _pedir("POST", "/v1/videos/generations", json.dumps(args).encode())["video_id"]


def esperar_presentador(pedido: str, salida: Path, minutos: int = 20) -> None:
    for _ in range(minutos * 12):
        item = (_pedir("GET", "/v1/videos/generations/" + pedido).get("items") or [{}])[0]
        estado = item.get("status")
        if estado in ("failed", "timeout"):
            sys.exit(f"Vivix: el pedido {pedido} terminó en {estado}. Mirá el saldo antes de repetir.")
        if estado == "succeeded" and item.get("playback_url"):
            return _bajar(item["playback_url"], salida)
        time.sleep(5)
    sys.exit(f"Sin entrega todavía. Repetir el mismo comando consulta el pedido {pedido} sin volver a pagarlo.")


# ── Clip: escena actuada a partir de un texto, con imágenes de referencia opcionales (5 a 15 s)
def cotizar_clip(segundos: int, resolucion: str = "720p", imagenes: int = 0) -> float:
    if not 5 <= segundos <= 15:
        sys.exit("Vivix W1.2 genera de 5 a 15 s (número entero). No se envió nada.")
    extra = (REF_IMG_USD + REF_IMG_USD * max(0, imagenes - 5)) if imagenes else 0
    return W12_USD_SEG[resolucion] * segundos + extra


def enviar_clip(prompt: str, segundos: int, aspecto: str = "9:16", resolucion: str = "720p", imagenes: list[Path] = ()) -> str:
    if not 5 <= segundos <= 15:
        sys.exit("Vivix W1.2 genera de 5 a 15 s (número entero).")
    job = {"prompt": prompt, "duration": segundos, "aspect_ratio": aspecto, "resolution": resolucion}
    if imagenes:
        job["ref_images"] = [{"url": subir(p)} for p in imagenes]
    return _pedir("POST", "/v1/videos/jobs", json.dumps({"model": "vivix-w1.2", "jobs": [job]}).encode())["results"][0]["job_id"]


def esperar_clip(pedido: str, salida: Path, minutos: int = 15) -> None:
    for _ in range(minutos * 10):
        d = _pedir("GET", f"/v1/videos/jobs/{pedido}")
        if d.get("status") == "succeeded":
            return _bajar(d["video_url"], salida)
        if d.get("status") == "failed":
            sys.exit(f"Vivix: el pedido {pedido} falló: {d.get('error')}. Mirá el saldo antes de repetir.")
        time.sleep(6)
    sys.exit(f"Sin entrega todavía. Repetir el mismo comando consulta el pedido {pedido} sin volver a pagarlo.")


def duracion_audio(ruta: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

