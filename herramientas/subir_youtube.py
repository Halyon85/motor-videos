"""Cliente oficial (sin dependencias externas) para YouTube Data API v3 y Analytics API v2.

Guarda las credenciales OAuth 2.0 (`client_id`, `client_secret`, `refresh_token`) únicamente en el
Llavero de macOS (servicio de `marca.json` → llavero.youtube), nunca dentro del repositorio ni en logs.

Regla de seguridad del canal:
  - Sin `--confirmar`, solo muestra la vista previa (no sube ni edita nada).
  - Toda subida arranca en `private` por defecto.
  - Para subir o cambiar a `public`, exige además `--publicar-ahora` (siempre con el «sí» de quien es dueño del canal).

Uso:
  python3 herramientas/subir_youtube.py auth ~/Downloads/client_secret_*.json
  python3 herramientas/subir_youtube.py estado
  python3 herramientas/subir_youtube.py subir render/short-final.mp4 \
      --titulo "..." --descripcion "..." [--etiquetas "ia,tech"] [--miniatura thumb.jpg] [--confirmar]
  python3 herramientas/subir_youtube.py actualizar VIDEO_ID \
      --privacidad unlisted --confirmar
  python3 herramientas/subir_youtube.py metricas [--dias 28] [--video VIDEO_ID]
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import http.server
import json
import mimetypes
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

import config
from typing import Any

LLAVERO_CUENTA = config.LLAVERO_CUENTA
LLAVERO_SERVICIO = str(config.LLAVERO.get("youtube") or "youtube-oauth")

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL_DEFECTO = "https://oauth2.googleapis.com/token"
YT_API = "https://www.googleapis.com/youtube/v3"
YT_UPLOAD_API = "https://www.googleapis.com/upload/youtube/v3"
YT_ANALYTICS_API = "https://youtubeanalytics.googleapis.com/v2/reports"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

CHUNK_BYTES = 8 * 1024 * 1024  # 8 MB (múltiplo de 256 KB requerido por YouTube resumable upload)


# ───────────────────────── Llavero de macOS ─────────────────────────

def _leer_credenciales() -> dict[str, Any]:
    # Fuera de macOS (o en la nube): el JSON de OAuth completo va en la variable YOUTUBE_OAUTH_JSON.
    env_json = os.environ.get("YOUTUBE_OAUTH_JSON", "").strip()
    if env_json:
        try:
            return json.loads(env_json)
        except json.JSONDecodeError:
            sys.exit("La variable YOUTUBE_OAUTH_JSON no es JSON válido.")
    r = subprocess.run(
        [config.SECURITY, "find-generic-password", "-a", LLAVERO_CUENTA, "-s", LLAVERO_SERVICIO, "-w"],
        capture_output=True, text=True,
    )
    if r.returncode != 0 or not r.stdout.strip():
        sys.exit(
            f"No encontré credenciales en el Llavero (servicio `{LLAVERO_SERVICIO}`).\n"
            "Primero ejecutá: python3 herramientas/subir_youtube.py auth <ruta-al-client_secret.json>"
        )
    try:
        return json.loads(r.stdout.strip())
    except json.JSONDecodeError:
        sys.exit("El registro del Llavero no es JSON válido. Volvé a correr `auth`.")


def _guardar_credenciales(datos: dict[str, Any]) -> None:
    payload = json.dumps(datos, ensure_ascii=False)
    r = subprocess.run(
        [
            config.SECURITY, "add-generic-password", "-U",
            "-a", LLAVERO_CUENTA,
            "-s", LLAVERO_SERVICIO,
            "-w", payload,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        sys.exit(f"No pude guardar en el Llavero de macOS: {r.stderr.strip()}")


def _limpiar_error(texto: str, secretos: list[str]) -> str:
    out = texto[:500]
    for s in secretos:
        if s:
            out = out.replace(s, "***")
    return out


# ───────────────────────── OAuth 2.0 + Refresh ─────────────────────────

def _puerto_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _intercambiar_token(token_uri: str, params: dict[str, str], secretos: list[str]) -> dict[str, Any]:
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(
        token_uri,
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalle = _limpiar_error(e.read().decode("utf-8", errors="replace"), secretos)
        sys.exit(f"Error OAuth ({e.code}): {detalle}")


def _access_token(creds: dict[str, Any]) -> str:
    resp = _intercambiar_token(
        creds.get("token_uri") or TOKEN_URL_DEFECTO,
        {
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "refresh_token": creds["refresh_token"],
            "grant_type": "refresh_token",
        },
        [creds.get("client_secret", ""), creds.get("refresh_token", "")],
    )
    tok = resp.get("access_token")
    if not tok:
        sys.exit("Google no devolvió access_token al renovar. Probá correr `auth` de nuevo.")
    return str(tok)


def _api_json(url: str, token: str, method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        detalle = _limpiar_error(e.read().decode("utf-8", errors="replace"), [token])
        sys.exit(f"YouTube API respondió {e.code} en {method} {url.split('?')[0]}:\n{detalle}")


def _mi_canal(token: str) -> dict[str, Any]:
    res = _api_json(f"{YT_API}/channels?part=snippet,statistics&mine=true", token)
    items = res.get("items") or []
    if not items:
        sys.exit("La cuenta autorizada no tiene ningún canal de YouTube activo (o elegiste otra cuenta de marca).")
    return items[0]


# ───────────────────────── Subcomandos ─────────────────────────

def _resolver_json_cliente(ruta_arg: str | None) -> Path:
    if ruta_arg:
        p = Path(ruta_arg).expanduser().resolve()
        if not p.is_file():
            sys.exit(f"No encontré el archivo JSON: {p}")
        return p
    descargas = Path.home() / "Downloads"
    candidatos = sorted(descargas.glob("client_secret_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
    if not candidatos:
        sys.exit(
            "No encontré ningún `client_secret_*.json` en ~/Downloads.\n"
            "Pasame la ruta exacta: subir_youtube.py auth <ruta-al-json>"
        )
    return candidatos[0]


def cmd_auth(args: argparse.Namespace) -> None:
    ruta_json = _resolver_json_cliente(args.json)
    crudo = json.loads(ruta_json.read_text(encoding="utf-8"))
    bloque = crudo.get("installed") or crudo.get("web")
    if not bloque or not bloque.get("client_id") or not bloque.get("client_secret"):
        sys.exit("El archivo JSON no tiene un bloque `installed` válido de Google Cloud OAuth (Aplicación de escritorio).")

    client_id = str(bloque["client_id"])
    client_secret = str(bloque["client_secret"])
    token_uri = str(bloque.get("token_uri") or TOKEN_URL_DEFECTO)

    puerto = _puerto_libre()
    redirect_uri = f"http://127.0.0.1:{puerto}/callback"
    state = secrets.token_urlsafe(24)
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")

    resultado: dict[str, str] = {}

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            qs = urllib.parse.parse_qs(parsed.query)
            resultado["code"] = (qs.get("code") or [""])[0]
            resultado["state"] = (qs.get("state") or [""])[0]
            resultado["error"] = (qs.get("error") or [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            if resultado["error"]:
                msg = "<h1>Autorización cancelada</h1><p>Podés cerrar esta pestaña.</p>"
            else:
                msg = "<h1>¡Listo! Canal conectado</h1><p>Ya podés cerrar esta pestaña y volver a Antigravity.</p>"
            self.wfile.write(msg.encode("utf-8"))

        def log_message(self, fmt: str, *a: Any) -> None:
            return

    auth_params = urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    })
    url_login = f"{AUTH_URL}?{auth_params}"

    print(f"Usando credencial: {ruta_json.name}")
    print("Abriendo navegador para autorizar el canal de YouTube (elegí la cuenta y el canal correctos)...")
    print(f"\nSi no se abre solo, pegá esta URL en tu navegador:\n{url_login}\n")
    if not args.sin_navegador:
        webbrowser.open(url_login)

    srv = http.server.HTTPServer(("127.0.0.1", puerto), CallbackHandler)
    srv.timeout = 300
    t0 = time.time()
    while not resultado and (time.time() - t0) < 300:
        srv.handle_request()
    srv.server_close()

    if not resultado:
        sys.exit("Se venció el tiempo de espera (5 min) sin recibir la autorización.")
    if resultado.get("error"):
        sys.exit(f"Google devolvió error en OAuth: {resultado['error']}")
    if resultado.get("state") != state:
        sys.exit("Error de seguridad: `state` no coincide. Abortado.")

    tok = _intercambiar_token(
        token_uri,
        {
            "code": resultado["code"],
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
            "code_verifier": code_verifier,
        },
        [client_secret],
    )
    refresh_token = tok.get("refresh_token")
    access_token = tok.get("access_token")
    if not refresh_token or not access_token:
        sys.exit("Google no devolvió `refresh_token`. Revocá la app en myaccount.google.com/permissions y reintentá.")

    canal = _mi_canal(str(access_token))
    snip = canal.get("snippet") or {}
    creds = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "token_uri": token_uri,
        "channel_id": canal.get("id", ""),
        "channel_title": snip.get("title", ""),
        "custom_url": snip.get("customUrl", ""),
        "conectado_en": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    _guardar_credenciales(creds)

    print(f"✓ Credenciales guardadas en el Llavero de macOS (`{LLAVERO_SERVICIO}`).")
    print(f"✓ Canal conectado: {creds['channel_title']} ({creds['custom_url']}) · ID: {creds['channel_id']}")
    print(f"  Recordatorio: ya podés borrar `{ruta_json}` de Descargas si no lo necesitás más.")


def cmd_estado(_args: argparse.Namespace) -> None:
    creds = _leer_credenciales()
    token = _access_token(creds)
    canal = _mi_canal(token)
    snip = canal.get("snippet") or {}
    stats = canal.get("statistics") or {}
    print(f"✓ Conexión OK con YouTube Data API v3")
    print(f"  Canal        : {snip.get('title')} ({snip.get('customUrl', 'sin handle')})")
    print(f"  Channel ID   : {canal.get('id')}")
    print(f"  Suscriptores : {stats.get('subscriberCount', '0')} · Videos: {stats.get('videoCount', '0')} · Vistas: {stats.get('viewCount', '0')}")


def _normalizar_publish_at(valor: str) -> str:
    try:
        fecha = dt.datetime.fromisoformat(valor)
    except ValueError:
        sys.exit(f"Fecha inválida para `--programar`: `{valor}`. Usá formato ISO, ej: 2026-12-04T18:00:00-03:00")
    if fecha.tzinfo is None:
        sys.exit("`--programar` debe incluir zona horaria, ej: `2026-12-04T18:00:00-03:00` o `...Z`.")
    return fecha.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _validar_privacidad(privacidad: str, programar: str | None, publicar_ahora: bool) -> tuple[str, str | None]:
    if programar:
        if privacidad != "private":
            print("Nota: YouTube exige `privacyStatus=private` cuando se define `--programar`; ajustado automáticamente.")
        return "private", _normalizar_publish_at(programar)
    if privacidad == "public" and not publicar_ahora:
        sys.exit(
            "Bloqueado por seguridad: para publicar en `public` directo tenés que pasar también `--publicar-ahora` "
            "(después del «sí» explícito de quien es dueño del canal). Por defecto se sube en `private`."
        )
    return privacidad, None


def _subir_miniatura(video_id: str, ruta_img: Path, token: str) -> None:
    if not ruta_img.is_file():
        sys.exit(f"No encontré la miniatura: {ruta_img}")
    mime = mimetypes.guess_type(str(ruta_img))[0] or "image/jpeg"
    data = ruta_img.read_bytes()
    if len(data) > 2 * 1024 * 1024:
        sys.exit(f"La miniatura pesa {len(data) / (1024 * 1024):.2f} MB (máximo YouTube: 2 MB).")
    url = f"{YT_UPLOAD_API}/thumbnails/set?videoId={urllib.parse.quote(video_id)}&uploadType=media"
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": mime, "Content-Length": str(len(data))},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            resp.read()
    except urllib.error.HTTPError as e:
        detalle = _limpiar_error(e.read().decode("utf-8", errors="replace"), [token])
        sys.exit(f"Error subiendo miniatura ({e.code}): {detalle}")
    print(f"✓ Miniatura cargada: {ruta_img.name}")


def _subir_resumable(video: Path, metadata: dict[str, Any], token: str) -> dict[str, Any]:
    tam = video.stat().st_size
    body_bytes = json.dumps(metadata, ensure_ascii=False).encode("utf-8")
    init_url = f"{YT_UPLOAD_API}/videos?uploadType=resumable&part=snippet,status"
    init_req = urllib.request.Request(
        init_url,
        data=body_bytes,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(tam),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(init_req, timeout=60) as resp:
            upload_url = resp.headers.get("Location")
    except urllib.error.HTTPError as e:
        detalle = _limpiar_error(e.read().decode("utf-8", errors="replace"), [token])
        sys.exit(f"No pude iniciar la subida reanudable ({e.code}): {detalle}")

    if not upload_url:
        sys.exit("YouTube no devolvió header `Location` para la sesión reanudable.")

    enviado = 0
    with video.open("rb") as f:
        while enviado < tam:
            f.seek(enviado)
            bloque = f.read(CHUNK_BYTES)
            if not bloque:
                break
            fin = enviado + len(bloque) - 1
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "video/mp4",
                "Content-Length": str(len(bloque)),
                "Content-Range": f"bytes {enviado}-{fin}/{tam}",
            }
            for intento in range(1, 5):
                req = urllib.request.Request(upload_url, data=bloque, headers=headers, method="PUT")
                try:
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        raw = resp.read().decode("utf-8")
                        print(f"  100% ({tam / (1024 * 1024):.1f} MB) — subida completa.")
                        return json.loads(raw)
                except urllib.error.HTTPError as e:
                    if e.code == 308:
                        rango = e.headers.get("Range")
                        if rango and "-" in rango:
                            enviado = int(rango.split("-")[-1]) + 1
                        else:
                            enviado = fin + 1
                        pct = (enviado / tam) * 100
                        print(f"  {pct:5.1f}% ({enviado / (1024 * 1024):.1f}/{tam / (1024 * 1024):.1f} MB)")
                        break
                    if e.code in (500, 502, 503, 504) and intento < 4:
                        espera = 2 ** intento
                        print(f"  Reintento {intento}/3 tras HTTP {e.code} (esperando {espera}s)...")
                        time.sleep(espera)
                        continue
                    detalle = _limpiar_error(e.read().decode("utf-8", errors="replace"), [token])
                    sys.exit(f"Error en subida reanudable ({e.code}): {detalle}")
                except urllib.error.URLError as e:
                    if intento < 4:
                        espera = 2 ** intento
                        print(f"  Corte de red ({e.reason}), reintento {intento}/3 en {espera}s...")
                        time.sleep(espera)
                        continue
                    sys.exit(f"Error de red al subir el video: {e}")

    sys.exit("La subida terminó sin confirmación JSON de YouTube.")


def cmd_subir(args: argparse.Namespace) -> None:
    video = Path(args.video).expanduser().resolve()
    if not video.is_file():
        sys.exit(f"No encontré el video: {video}")
    titulo = args.titulo.strip()
    if not titulo or len(titulo) > 100:
        sys.exit(f"El título debe tener entre 1 y 100 caracteres (tiene {len(titulo)}).")

    descripcion = args.descripcion
    if args.descripcion_archivo:
        descripcion = Path(args.descripcion_archivo).expanduser().read_text(encoding="utf-8")
    if len(descripcion.encode("utf-8")) > 5000:
        sys.exit("La descripción supera los 5.000 bytes permitidos por YouTube.")

    etiquetas = [t.strip() for t in (args.etiquetas or "").split(",") if t.strip()]
    privacidad, publish_at = _validar_privacidad(args.privacidad, args.programar, args.publicar_ahora)

    snippet: dict[str, Any] = {
        "title": titulo,
        "description": descripcion,
        "categoryId": str(args.categoria),
        "defaultLanguage": args.idioma,
        "defaultAudioLanguage": args.idioma,
    }
    if etiquetas:
        snippet["tags"] = etiquetas

    status: dict[str, Any] = {
        "privacyStatus": privacidad,
        "selfDeclaredMadeForKids": bool(args.para_ninos),
    }
    if publish_at:
        status["publishAt"] = publish_at

    metadata = {"snippet": snippet, "status": status}
    mb = video.stat().st_size / (1024 * 1024)

    print("Resumen de subida a YouTube:")
    print(f"  Archivo      : {video} ({mb:.1f} MB)")
    print(f"  Título       : {titulo} ({len(titulo)}/100)")
    print(f"  Privacidad   : {privacidad}" + (f" (programado UTC: {publish_at})" if publish_at else ""))
    print(f"  Categoría    : {args.categoria} · Idioma: {args.idioma} · Para niños: {args.para_ninos}")
    if etiquetas:
        print(f"  Etiquetas    : {', '.join(etiquetas)}")
    if args.miniatura:
        print(f"  Miniatura    : {args.miniatura}")

    if not args.confirmar:
        print("\n[SIMULACIÓN] No se subió nada. Agregá `--confirmar` cuando el dueño del canal dé el OK.")
        return

    creds = _leer_credenciales()
    token = _access_token(creds)
    print("\nSubiendo video por carga reanudable...")
    resp = _subir_resumable(video, metadata, token)
    video_id = resp.get("id", "")
    if not video_id:
        sys.exit(f"Subida sin videoId en respuesta: {resp}")

    if args.miniatura:
        _subir_miniatura(video_id, Path(args.miniatura).expanduser().resolve(), token)

    recibo = {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "titulo": titulo,
        "privacidad": privacidad,
        "publish_at_utc": publish_at,
        "archivo": str(video),
        "subido_en": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    ruta_recibo = video.parent / "youtube-subida.json"
    ruta_recibo.write_text(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"\n✓ Video subido en `{privacidad}`.")
    print(f"  Video ID : {video_id}")
    print(f"  Studio   : {recibo['studio_url']}")
    print(f"  Recibo   : {ruta_recibo}")


def cmd_actualizar(args: argparse.Namespace) -> None:
    if args.privacidad or args.programar:
        privacidad, publish_at = _validar_privacidad(
            args.privacidad or "private", args.programar, args.publicar_ahora
        )
    else:
        privacidad, publish_at = None, None

    if not args.confirmar:
        print(f"[SIMULACIÓN] Se actualizaría el video `{args.video_id}` (agregá `--confirmar` para aplicar).")
        return

    creds = _leer_credenciales()
    token = _access_token(creds)
    actual = _api_json(f"{YT_API}/videos?part=snippet,status&id={urllib.parse.quote(args.video_id)}", token)
    items = actual.get("items") or []
    if not items:
        sys.exit(f"No encontré el video `{args.video_id}` en tu canal.")
    item = items[0]
    snippet = item.get("snippet") or {}
    status = item.get("status") or {}

    if args.titulo:
        snippet["title"] = args.titulo.strip()
    if args.descripcion is not None:
        snippet["description"] = args.descripcion
    if args.etiquetas is not None:
        snippet["tags"] = [t.strip() for t in args.etiquetas.split(",") if t.strip()]
    if privacidad:
        status["privacyStatus"] = privacidad
    if publish_at:
        status["publishAt"] = publish_at

    cuerpo = {
        "id": args.video_id,
        "snippet": {
            "title": snippet["title"],
            "description": snippet.get("description", ""),
            "categoryId": snippet.get("categoryId", "28"),
            **({"tags": snippet["tags"]} if snippet.get("tags") else {}),
        },
        "status": {
            "privacyStatus": status.get("privacyStatus", "private"),
            "selfDeclaredMadeForKids": bool(status.get("selfDeclaredMadeForKids", False)),
            **({"publishAt": status["publishAt"]} if status.get("publishAt") else {}),
        },
    }
    _api_json(f"{YT_API}/videos?part=snippet,status", token, method="PUT", body=cuerpo)
    if args.miniatura:
        _subir_miniatura(args.video_id, Path(args.miniatura).expanduser().resolve(), token)
    print(f"✓ Video `{args.video_id}` actualizado · estado: {cuerpo['status']['privacyStatus']}")


def cmd_borrar(args: argparse.Namespace) -> None:
    if not args.confirmar:
        print(f"[SIMULACIÓN] Se borraría el video `{args.video_id}` de YouTube (agregá `--confirmar` con el «sí» del dueño del canal).")
        return
    creds = _leer_credenciales()
    token = _access_token(creds)
    _api_json(f"{YT_API}/videos?id={urllib.parse.quote(args.video_id)}", token, method="DELETE")
    print(f"✓ Video `{args.video_id}` borrado de YouTube.")


def cmd_metricas(args: argparse.Namespace) -> None:
    creds = _leer_credenciales()
    token = _access_token(creds)
    hoy = dt.date.today()
    inicio = hoy - dt.timedelta(days=args.dias)
    params: dict[str, str] = {
        "ids": "channel==MINE",
        "startDate": inicio.isoformat(),
        "endDate": hoy.isoformat(),
        "metrics": "views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,shares",
        "dimensions": "day",
        "sort": "day",
    }
    if args.video:
        params["filters"] = f"video=={args.video}"
    url = f"{YT_ANALYTICS_API}?{urllib.parse.urlencode(params)}"
    res = _api_json(url, token)
    filas = res.get("rows") or []
    cols = [c.get("name") for c in (res.get("columnHeaders") or [])]
    if not filas:
        print(f"Sin filas de métricas entre {inicio} y {hoy} (normal si el canal/video es nuevo o tiene pocas vistas).")
        return
    print(" · ".join(str(c) for c in cols))
    for f in filas:
        print(" · ".join(str(v) for v in f))


def main() -> None:
    p = argparse.ArgumentParser(description="YouTube Data API v3 + Analytics API v2 del canal")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_auth = sub.add_parser("auth", help="Conectar cuenta/canal con OAuth 2.0 y guardar en el Llavero")
    p_auth.add_argument("json", nargs="?", help="Ruta al client_secret_*.json (si se omite, busca el último en ~/Downloads)")
    p_auth.add_argument("--sin-navegador", action="store_true", help="No abrir navegador automáticamente; solo imprimir URL")
    p_auth.set_defaults(func=cmd_auth)

    p_est = sub.add_parser("estado", help="Comprobar conexión y ver datos del canal conectado")
    p_est.set_defaults(func=cmd_estado)

    p_sub = sub.add_parser("subir", help="Subir video (por defecto en private; requiere --confirmar)")
    p_sub.add_argument("video", help="Ruta al MP4")
    p_sub.add_argument("--titulo", required=True, help="Título (máx 100 caracteres)")
    p_sub.add_argument("--descripcion", default="", help="Descripción del video")
    p_sub.add_argument("--descripcion-archivo", help="Leer descripción desde un archivo .txt/.md")
    p_sub.add_argument("--etiquetas", default="", help="Etiquetas separadas por coma")
    p_sub.add_argument("--categoria", default="28", help="Categoría YouTube (28 = Ciencia y tecnología)")
    p_sub.add_argument("--idioma", default="es", help="Idioma (default: es)")
    p_sub.add_argument("--privacidad", default="private", choices=["private", "unlisted", "public"])
    p_sub.add_argument("--programar", help="Fecha ISO con zona horaria (ej: 2026-12-04T18:00:00-03:00)")
    p_sub.add_argument("--miniatura", help="Ruta a miniatura JPG/PNG (máx 2 MB)")
    p_sub.add_argument("--para-ninos", action="store_true", help="Marcar como contenido para niños")
    p_sub.add_argument("--confirmar", action="store_true", help="Ejecutar la subida real (sin esto solo simula)")
    p_sub.add_argument("--publicar-ahora", action="store_true", help="Requerido además de --confirmar si --privacidad=public")
    p_sub.set_defaults(func=cmd_subir)

    p_act = sub.add_parser("actualizar", help="Editar metadatos, estado o miniatura de un video ya subido")
    p_act.add_argument("video_id", help="ID del video en YouTube")
    p_act.add_argument("--titulo", help="Nuevo título")
    p_act.add_argument("--descripcion", help="Nueva descripción")
    p_act.add_argument("--etiquetas", help="Nuevas etiquetas separadas por coma")
    p_act.add_argument("--privacidad", choices=["private", "unlisted", "public"])
    p_act.add_argument("--programar", help="Fecha ISO con zona horaria")
    p_act.add_argument("--miniatura", help="Ruta a nueva miniatura JPG/PNG")
    p_act.add_argument("--confirmar", action="store_true")
    p_act.add_argument("--publicar-ahora", action="store_true")
    p_act.set_defaults(func=cmd_actualizar)

    p_bor = sub.add_parser("borrar", help="Borrar un video de YouTube (exige --confirmar)")
    p_bor.add_argument("video_id", help="ID del video a borrar")
    p_bor.add_argument("--confirmar", action="store_true")
    p_bor.set_defaults(func=cmd_borrar)

    p_met = sub.add_parser("metricas", help="Consultar métricas de YouTube Analytics API v2")
    p_met.add_argument("--dias", type=int, default=28, help="Ventana de días hacia atrás")
    p_met.add_argument("--video", help="Filtrar por un VIDEO_ID puntual")
    p_met.set_defaults(func=cmd_metricas)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
