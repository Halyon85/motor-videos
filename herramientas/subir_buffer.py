#!/usr/bin/env python3
"""Cliente oficial (sin dependencias externas) para la GraphQL API de Buffer + subida tus.

Pensado principalmente para publicar/encolar videos en TikTok (tu cuenta),
pero usable de forma global con cualquier canal conectado a Buffer.

Credencial global:
  - Lee `BUFFER_API_KEY` de entorno o del Llavero de macOS (servicio y cuenta de `marca.json` → llavero).
  - Nunca guarda ni imprime la clave; la enmascara en cualquier mensaje de error.

Reglas de seguridad:
  - Sin `--confirmar`, `subir` y `lote` corren en modo SIMULACIÓN (no suben archivos ni crean posts).
  - Para publicar al instante (`--modo ahora`) exige además `--publicar-ahora` (siempre con el «sí» de quien es dueño del canal).
  - Registra cada video encolado/borrador en `videos/shorts/tiktok-estado.json` para evitar duplicados.

Uso:
  python3 herramientas/subir_buffer.py estado
  python3 herramientas/subir_buffer.py subir <video.mp4> --desde-subida <ep>/subida.md [--modo cola|borrador|programado|ahora] [--fecha 2026-12-09T18:00:00-03:00] [--confirmar]
  python3 herramientas/subir_buffer.py lote [--orden recientes|cronologico] [--incluir-presentacion] [--cola-max 10] [--resto-borrador] [--programar-inicio 2026-12-09T18:00:00-03:00 --cada-horas 12] [--confirmar]
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import config
from typing import Any

BUFFER_GQL_URL = "https://api.buffer.com"
BUFFER_UPLOAD_URL = "https://uploads.buffer.com/uploads"
LLAVERO_CUENTA = config.LLAVERO_CUENTA
LLAVERO_SERVICIO = str(config.LLAVERO.get("buffer") or "buffer-api")
CHUNK_BYTES = 16 * 1024 * 1024  # 16 MB por fragmento tus

CF_ACCOUNT_DEFAULT = config.CLOUDFLARE_CUENTA
R2_BUCKET = config.R2_BUCKET
R2_PUBLIC_HOST = config.R2_HOST_PUBLICO
CF_ENV_PATHS = (config.RAIZ / ".env",)

RAIZ_PROYECTO = config.RAIZ
RUTA_IG_ESTADO = RAIZ_PROYECTO / "videos" / "shorts" / "instagram-estado.json"
RUTA_TT_ESTADO = RAIZ_PROYECTO / "videos" / "shorts" / "tiktok-estado.json"
RUTA_PRESENTACION = RAIZ_PROYECTO / "videos" / "presentacion-canal"


# ───────────────────────── Seguridad / Credenciales ─────────────────────────

def _limpiar(texto: str, secretos: list[str]) -> str:
    out = texto[:1000]
    for s in secretos:
        if s:
            out = out.replace(s, "[OCULTO]")
    return out


def _buffer_token() -> str:
    env_tok = os.environ.get("BUFFER_API_KEY", "").strip()
    if env_tok:
        return env_tok
    for args in (
        [config.SECURITY, "find-generic-password", "-a", LLAVERO_CUENTA, "-s", LLAVERO_SERVICIO, "-w"],
        [config.SECURITY, "find-generic-password", "-s", LLAVERO_SERVICIO, "-w"],
    ):
        r = subprocess.run(args, capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    sys.exit(
        f"Falta la API key de Buffer en el Llavero de macOS (servicio `{LLAVERO_SERVICIO}`).\n"
        f"Guardala de forma segura en Terminal:\n"
        f"  security add-generic-password -U -a {LLAVERO_CUENTA} -s {LLAVERO_SERVICIO} -w"
    )


# ───────────────────────── Cliente GraphQL Buffer ─────────────────────────

def _gql(tok: str, query: str, variables: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    payload: dict[str, Any] = {"query": query}
    if variables:
        payload["variables"] = variables
    req = urllib.request.Request(
        BUFFER_GQL_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {tok}",
            "Content-Type": "application/json",
            "User-Agent": "motor-videos-buffer/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Buffer HTTP {e.code}: {_limpiar(err, [tok])}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Error de red contra Buffer: {_limpiar(str(e), [tok])}") from None

    if data.get("errors"):
        raise RuntimeError(f"Buffer GraphQL error: {_limpiar(json.dumps(data['errors'], ensure_ascii=False), [tok])}")
    return data.get("data") or {}


def _obtener_contexto(tok: str, canal_servicio: str = "tiktok", canal_id: str = "") -> dict[str, Any]:
    q_acc = """
    query {
      account {
        id
        email
        name
        organizations {
          id
          name
          limits { channels scheduledPosts }
        }
      }
    }
    """
    acc = _gql(tok, q_acc).get("account") or {}
    orgs = acc.get("organizations") or []
    if not orgs:
        raise RuntimeError("La cuenta de Buffer no tiene organizaciones.")
    org = orgs[0]
    org_id = org["id"]

    q_ch = """
    query($orgId: OrganizationId!) {
      channels(input: { organizationId: $orgId }) {
        id
        name
        displayName
        service
        type
        isQueuePaused
        isDisconnected
        timezone
        postingSchedule { day times paused }
      }
    }
    """
    canales = _gql(tok, q_ch, {"orgId": org_id}).get("channels") or []
    elegido = None
    if canal_id:
        elegido = next((c for c in canales if c["id"] == canal_id), None)
    else:
        elegido = next((c for c in canales if c.get("service") == canal_servicio and not c.get("isDisconnected")), None)
        if not elegido and canales:
            elegido = canales[0]

    return {"account": acc, "org": org, "channels": canales, "selected_channel": elegido}


def _listar_posts(tok: str, org_id: str, channel_id: str, statuses: list[str] | None = None) -> list[dict[str, Any]]:
    q = """
    query($orgId: OrganizationId!, $chId: ChannelId!) {
      posts(first: 100, input: { organizationId: $orgId, filter: { channelIds: [$chId] } }) {
        edges {
          node {
            id
            status
            dueAt
            text
          }
        }
      }
    }
    """
    data = _gql(tok, q, {"orgId": org_id, "chId": channel_id})
    edges = ((data.get("posts") or {}).get("edges")) or []
    nodos = [e["node"] for e in edges if e.get("node")]
    if statuses:
        nodos = [n for n in nodos if n.get("status") in statuses]
    return nodos


# ───────────────────────── Subida de video vía tus ─────────────────────────

def _b64(val: str) -> str:
    return base64.b64encode(val.encode("utf-8")).decode("ascii")


def _subir_asset_tus(tok: str, org_id: str, archivo: Path) -> str:
    """Sube un archivo binario a Buffer vía protocolo tus 1.0.0 (chunked) y devuelve el asset_id."""
    tam = archivo.stat().st_size
    if tam <= 0:
        raise RuntimeError(f"Archivo vacío: {archivo}")
    if tam > 1024 * 1024 * 1024:
        raise RuntimeError(f"Archivo supera el tope de 1 GB de Buffer: {tam / 1e9:.2f} GB")

    metadata = f"filename {_b64(archivo.name)},organizationId {_b64(org_id)}"

    # Paso 1: Crear sesión de subida tus (POST)
    req_init = urllib.request.Request(
        BUFFER_UPLOAD_URL,
        data=b"",
        headers={
            "Authorization": f"Bearer {tok}",
            "Tus-Resumable": "1.0.0",
            "Upload-Length": str(tam),
            "Upload-Metadata": metadata,
            "User-Agent": "motor-videos-buffer/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req_init, timeout=60) as resp:
            location = resp.headers.get("Location") or ""
            body_init = resp.read().decode("utf-8", errors="replace").strip()
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Buffer tus POST HTTP {e.code}: {_limpiar(err, [tok])}") from None

    if not location:
        # Por si Buffer respondió directo con el asset
        if body_init:
            try:
                parsed = json.loads(body_init)
                aid = parsed.get("id") or (parsed.get("asset") or {}).get("id")
                if aid:
                    return str(aid)
            except json.JSONDecodeError:
                pass
        raise RuntimeError(f"Buffer tus POST no devolvió header Location (body: {body_init[:200]})")

    if location.startswith("/"):
        location = urllib.parse.urljoin(BUFFER_UPLOAD_URL, location)

    # Paso 2: Enviar bytes por fragmentos con PATCH
    offset = 0
    ultimo_body = ""
    ultimo_headers: dict[str, str] = {}
    t0 = time.monotonic()

    with archivo.open("rb") as fh:
        while offset < tam:
            chunk = fh.read(CHUNK_BYTES)
            if not chunk:
                break
            req_patch = urllib.request.Request(
                location,
                data=chunk,
                headers={
                    "Authorization": f"Bearer {tok}",
                    "Tus-Resumable": "1.0.0",
                    "Content-Type": "application/offset+octet-stream",
                    "Upload-Offset": str(offset),
                    "User-Agent": "motor-videos-buffer/1.0",
                },
                method="PATCH",
            )
            try:
                with urllib.request.urlopen(req_patch, timeout=300) as resp:
                    new_off_hdr = resp.headers.get("Upload-Offset")
                    ultimo_headers = {k.lower(): v for k, v in resp.headers.items()}
                    ultimo_body = resp.read().decode("utf-8", errors="replace").strip()
                    offset = int(new_off_hdr) if new_off_hdr and new_off_hdr.isdigit() else offset + len(chunk)
            except urllib.error.HTTPError as e:
                err = e.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"Buffer tus PATCH (offset {offset}) HTTP {e.code}: {_limpiar(err, [tok])}") from None

            pct = min(100.0, offset * 100.0 / tam)
            print(f"    ↑ {offset / 1e6:.1f}/{tam / 1e6:.1f} MB ({pct:.0f}%)", flush=True)

    dt_s = max(0.1, time.monotonic() - t0)
    print(f"  ✓ Subida tus completa en {dt_s:.1f} s ({(tam / 1e6) / dt_s:.1f} MB/s)")

    # Extraer asset_id del cuerpo JSON o headers
    asset_id = ""
    if ultimo_body:
        try:
            parsed = json.loads(ultimo_body)
            asset_id = str(
                parsed.get("id")
                or parsed.get("assetId")
                or (parsed.get("asset") or {}).get("id")
                or ""
            )
        except json.JSONDecodeError:
            pass

    if not asset_id:
        for hdr in ("x-buffer-asset-id", "buffer-asset-id", "x-asset-id"):
            if ultimo_headers.get(hdr):
                asset_id = ultimo_headers[hdr].strip()
                break

    # Fallback: último segmento de Location o consulta GraphQL de assets recientes
    if not asset_id:
        q_assets = """
        query($orgId: OrganizationId!) {
          assets(first: 10, input: { organizationId: $orgId }) {
            edges {
              node { id status type mimeType source }
            }
          }
        }
        """
        try:
            d = _gql(tok, q_assets, {"orgId": org_id})
            edges = ((d.get("assets") or {}).get("edges")) or []
            if edges:
                asset_id = str(edges[0]["node"]["id"])
        except Exception:
            pass

    if not asset_id:
        raise RuntimeError(
            f"Subida tus completada pero no pude identificar el asset_id. "
            f"Body: {ultimo_body[:300]} | Headers: {list(ultimo_headers.keys())}"
        )

    return asset_id


def _esperar_asset_listo(tok: str, org_id: str, asset_id: str, max_s: int = 180) -> None:
    """Espera a que Buffer termine de procesar el video (`status == ready`)."""
    q = """
    query($orgId: OrganizationId!) {
      assets(first: 25, input: { organizationId: $orgId }) {
        edges {
          node { id status }
        }
      }
    }
    """
    t0 = time.monotonic()
    while time.monotonic() - t0 < max_s:
        try:
            d = _gql(tok, q, {"orgId": org_id})
            edges = ((d.get("assets") or {}).get("edges")) or []
            match = next((e["node"] for e in edges if e.get("node", {}).get("id") == asset_id), None)
            if not match:
                return  # Si no figura en el listado, dejar que createPost valide
            st = match.get("status")
            if st == "ready":
                print(f"  ✓ Asset {asset_id} listo (`ready`)")
                return
            if st == "failed":
                raise RuntimeError(f"Buffer marcó el asset {asset_id} como `failed`.")
            print(f"    ⏳ Procesando video en Buffer ({st})...", flush=True)
        except RuntimeError:
            raise
        except Exception:
            return
        time.sleep(4)


def _cf_credenciales() -> tuple[str, str]:
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    acc = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    if not tok or not acc:
        for ruta in CF_ENV_PATHS:
            if not ruta.is_file():
                continue
            for linea in ruta.read_text(encoding="utf-8").splitlines():
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                k, v = linea.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k in ("CLOUDFLARE_API_TOKEN", "CF_API_TOKEN") and not tok:
                    tok = v
                elif k == "CLOUDFLARE_ACCOUNT_ID" and not acc:
                    acc = v
    if not tok:
        sys.exit("Falta CLOUDFLARE_API_TOKEN (en el entorno o en `.env`) para subir videos por URL temporal R2.")
    return acc or CF_ACCOUNT_DEFAULT, tok


def _r2_subir_video(archivo: Path) -> tuple[str, str]:
    """Sube el MP4 al bucket R2 `video-ig-tmp` (lifecycle 24h) y devuelve (url_publica, r2_key)."""
    acc, cf_tok = _cf_credenciales()
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    key = f"tiktok-{ts}-{secrets.token_hex(8)}.mp4"
    url_put = f"https://api.cloudflare.com/client/v4/accounts/{acc}/r2/buckets/{R2_BUCKET}/objects/{key}"
    rc = subprocess.run(
        [
            "curl", "-sS", "-w", "\n%{http_code} %{time_total} %{speed_upload}",
            "-X", "PUT", url_put,
            "-H", f"Authorization: Bearer {cf_tok}",
            "-H", "Content-Type: video/mp4",
            "--data-binary", f"@{archivo}",
        ],
        capture_output=True, text=True, timeout=600,
    )
    if rc.returncode != 0:
        raise RuntimeError(f"Error subiendo a R2 (curl {rc.returncode}): {_limpiar(rc.stderr, [cf_tok])}")
    lineas = rc.stdout.strip().splitlines()
    stats = lineas[-1].split() if lineas else []
    cuerpo = "\n".join(lineas[:-1])
    code = int(stats[0]) if stats and stats[0].isdigit() else 0
    if code not in (200, 201):
        raise RuntimeError(f"R2 PUT devolvió HTTP {code}: {_limpiar(cuerpo, [cf_tok])}")
    tiempo = float(stats[1]) if len(stats) > 1 else 0.0
    vel_kb = (float(stats[2]) / 1024.0) if len(stats) > 2 else 0.0
    url_pub = f"https://{R2_PUBLIC_HOST}/{key}"
    print(f"  ✓ Subido a R2 ({R2_BUCKET}/{key}) en {tiempo:.1f} s ({vel_kb:.0f} KB/s)")
    return url_pub, key


def _r2_borrar(key: str) -> None:
    if not key:
        return
    acc, cf_tok = _cf_credenciales()
    url_del = f"https://api.cloudflare.com/client/v4/accounts/{acc}/r2/buckets/{R2_BUCKET}/objects/{key}"
    req = urllib.request.Request(url_del, headers={"Authorization": f"Bearer {cf_tok}"}, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status in (200, 204):
                print(f"  ✓ Temporal borrado de R2 ({key})")
    except Exception as e:
        print(f"  ⚠ No pude borrar temporal R2 {key} (expira solo en 24h): {_limpiar(str(e), [cf_tok])}")


def _crear_post_buffer(
    tok: str,
    channel_id: str,
    texto: str,
    asset_id: str = "",
    video_url: str = "",
    modo: str = "cola",
    due_at: str = "",
    titulo_tiktok: str = "",
    is_ai_generated: bool = False,
    thumbnail_offset_ms: int | None = None,
) -> dict[str, Any]:
    """Crea un post en Buffer (cola, borrador, programado o ahora) con video adjunto (asset_id o url)."""
    if not asset_id and not video_url:
        raise ValueError("Debés pasar `asset_id` o `video_url`.")
    save_to_draft = modo == "borrador"
    mode_map = {
        "cola": "addToQueue",
        "borrador": "addToQueue",
        "programado": "customScheduled",
        "ahora": "shareNow",
        "siguiente": "shareNext",
    }
    gql_mode = mode_map[modo]

    video_obj: dict[str, Any] = {"id": asset_id} if asset_id else {"url": video_url}
    if thumbnail_offset_ms is not None:
        video_obj["metadata"] = {"thumbnailOffset": int(thumbnail_offset_ms)}

    inp: dict[str, Any] = {
        "channelId": channel_id,
        "text": texto,
        "schedulingType": "automatic",
        "mode": gql_mode,
        "needsApproval": False,
        "saveToDraft": save_to_draft,
        "assets": [{"video": video_obj}],
    }
    if due_at and modo == "programado":
        inp["dueAt"] = due_at

    tiktok_meta: dict[str, Any] = {}
    if titulo_tiktok:
        tiktok_meta["title"] = titulo_tiktok[:90]
    if is_ai_generated:
        tiktok_meta["isAiGenerated"] = True
    if tiktok_meta:
        inp["metadata"] = {"tiktok": tiktok_meta}

    mutation = """
    mutation CreatePost($input: CreatePostInput!) {
      createPost(input: $input) {
        __typename
        ... on PostActionSuccess {
          post {
            id
            status
            dueAt
            text
            assets { id source }
          }
        }
        ... on LimitReachedError { message }
        ... on InvalidInputError { message }
        ... on UnauthorizedError { message }
        ... on NotFoundError { message }
        ... on RestProxyError { message }
        ... on UnexpectedError { message }
      }
    }
    """
    data = _gql(tok, mutation, {"input": inp}, timeout=180)
    res = data.get("createPost") or {}
    tname = res.get("__typename", "")
    if tname == "PostActionSuccess":
        return res.get("post") or {}
    raise RuntimeError(f"Buffer createPost rechazado ({tname}): {res.get('message', res)}")


# ───────────────────────── Utilidades de archivos y textos ─────────────────────────

def _sonda_video(ruta: Path) -> dict[str, Any]:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    datos = json.loads(r.stdout or "{}")
    v = next((s for s in datos.get("streams", []) if s.get("codec_type") == "video"), {})
    dur = float((datos.get("format") or {}).get("duration") or 0.0)
    size = int((datos.get("format") or {}).get("size") or ruta.stat().st_size)
    return {
        "ancho": int(v.get("width") or 0),
        "alto": int(v.get("height") or 0),
        "duracion": round(dur, 2),
        "bytes": size,
        "mb": round(size / 1e6, 2),
    }


def _extraer_caption_subida(ruta: Path) -> tuple[str, str]:
    """Extrae (caption, titulo_corto) de subida.md. Prefiere `## TikTok` y cae a `## Instagram Reels`."""
    crudo = ruta.read_text(encoding="utf-8")

    # Título corto opcional desde YouTube Shorts / encabezado
    titulo = ""
    m_tit = re.search(r"\*\*Título[^*]*:\*\*\s*\n?([^\n#]+)", crudo)
    if m_tit:
        titulo = m_tit.group(1).strip().replace("#shorts", "").replace("#Shorts", "").strip()

    m = re.search(r"^##\s+TikTok[^\n]*\n(.*)", crudo, flags=re.I | re.S | re.M)
    if not m:
        m = re.search(r"^##\s+Instagram\s+Reels[^\n]*\n(.*)", crudo, flags=re.I | re.S | re.M)
    if not m:
        sys.exit(f"No encontré sección '## TikTok' ni '## Instagram Reels' en {ruta}.")

    bloque = re.split(r"\n##\s+", m.group(1), maxsplit=1)[0]
    bloque = re.sub(r"\*\*([^*]+)\*\*", r"\1", bloque)
    bloque = bloque.replace("`", "")
    # Limpiar líneas divisorias sueltas
    bloque = re.sub(r"^\s*---+\s*$", "", bloque, flags=re.M)
    return bloque.strip(), titulo


def _cargar_tt_estado() -> dict[str, Any]:
    if RUTA_TT_ESTADO.is_file():
        return json.loads(RUTA_TT_ESTADO.read_text(encoding="utf-8"))
    return {
        "cuenta": f"@{config.TIKTOK_USUARIO}",
        "plataforma": "tiktok_via_buffer",
        "channel_id": "",
        "registros": [],
    }


def _guardar_tt_estado(est: dict[str, Any]) -> None:
    RUTA_TT_ESTADO.parent.mkdir(parents=True, exist_ok=True)
    RUTA_TT_ESTADO.write_text(json.dumps(est, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _recolectar_catalogo(orden: str = "recientes", incluir_presentacion: bool = True) -> list[dict[str, Any]]:
    """Devuelve todos los videos listos del canal (18 Shorts + opcional Presentación 16:9)."""
    items: list[dict[str, Any]] = []

    if RUTA_IG_ESTADO.is_file():
        ig = json.loads(RUTA_IG_ESTADO.read_text(encoding="utf-8"))
        vistos = set()
        for p in sorted(ig.get("publicados", []), key=lambda x: x["short"]):
            slug = p["slug"]
            vistos.add(slug)
            d = RAIZ_PROYECTO / "videos" / "shorts" / slug
            mp4 = d / "render" / "short-final.mp4"
            sub = d / "subida.md"
            if mp4.is_file() and sub.is_file():
                items.append({"numero": int(p["short"]), "slug": slug, "mp4": mp4, "subida": sub, "tipo": "short"})

        # Detectar Shorts más nuevos ya renderizados 
        max_num = max((x["numero"] for x in items), default=0)
        for d in sorted((RAIZ_PROYECTO / "videos" / "shorts").iterdir()):
            if not d.is_dir() or d.name in vistos:
                continue
            mp4 = d / "render" / "short-final.mp4"
            sub = d / "subida.md"
            if mp4.is_file() and sub.is_file():
                max_num += 1
                items.append({"numero": max_num, "slug": d.name, "mp4": mp4, "subida": sub, "tipo": "short"})

    if orden == "recientes":
        items.sort(key=lambda x: x["numero"], reverse=True)
    else:
        items.sort(key=lambda x: x["numero"])

    if incluir_presentacion:
        mp4_p = RUTA_PRESENTACION / "render" / "presentacion-canal-final.mp4"
        sub_p = RUTA_PRESENTACION / "subida.md"
        if mp4_p.is_file() and sub_p.is_file():
            pres = {
                "numero": 0,
                "slug": "2026-12-04-presentacion-canal",
                "mp4": mp4_p,
                "subida": sub_p,
                "tipo": "presentacion_16x9",
            }
            if orden == "recientes":
                items.insert(0, pres)
            else:
                items.append(pres)

    return items


# ───────────────────────── Comandos CLI ─────────────────────────

def cmd_estado(args: argparse.Namespace) -> None:
    tok = _buffer_token()
    ctx = _obtener_contexto(tok, canal_servicio=args.servicio, canal_id=args.canal_id)
    acc = ctx["account"]
    org = ctx["org"]
    lim = org.get("limits") or {}

    print(f"Buffer conectado ✓  ({acc.get('email')} · Org: {org.get('name')} `{org.get('id')}`)")
    print(f"  Límites de la cuenta: hasta {lim.get('channels')} canales · hasta {lim.get('scheduledPosts')} posts programados en cola a la vez")
    print(f"\nCanales ({len(ctx['channels'])}):")
    for ch in ctx["channels"]:
        estado = "DESCONECTADO" if ch.get("isDisconnected") else ("PAUSADO" if ch.get("isQueuePaused") else "ACTIVO")
        print(f"  • [{ch.get('service')}] @{ch.get('displayName') or ch.get('name')} (`{ch.get('id')}`) · {estado} · TZ: {ch.get('timezone')}")
        sched = ch.get("postingSchedule") or []
        dias = []
        for s in sched:
            if s.get("times") and not s.get("paused"):
                dias.append(f"{s['day']}:{','.join(s['times'])}")
        print(f"    Horarios cola: {' | '.join(dias) if dias else '(sin horarios configurados)'}")

        posts = _listar_posts(tok, org["id"], ch["id"])
        por_st: dict[str, int] = {}
        for p in posts:
            st = p.get("status", "?")
            por_st[st] = por_st.get(st, 0) + 1
        resumen = ", ".join(f"{k}={v}" for k, v in sorted(por_st.items())) or "vacío"
        print(f"    Posts en canal: {resumen}")


def cmd_subir(args: argparse.Namespace) -> None:
    archivo = args.archivo.expanduser().resolve()
    if not archivo.is_file():
        sys.exit(f"No existe el video: {archivo}")

    titulo_auto = ""
    if args.desde_subida:
        caption, titulo_auto = _extraer_caption_subida(args.desde_subida.expanduser().resolve())
    elif args.texto_archivo:
        caption = args.texto_archivo.expanduser().resolve().read_text(encoding="utf-8").strip()
    else:
        caption = args.texto.strip()
    if not caption:
        sys.exit("Falta el caption (--texto, --texto-archivo o --desde-subida).")

    titulo = args.titulo.strip() if args.titulo else titulo_auto
    info = _sonda_video(archivo)

    if args.modo == "programado" and not args.fecha:
        sys.exit("Con `--modo programado` debés indicar `--fecha` en formato ISO-8601 (ej. 2026-12-09T18:00:00-03:00).")

    tok = _buffer_token()
    ctx = _obtener_contexto(tok, canal_servicio=args.servicio, canal_id=args.canal_id)
    ch = ctx["selected_channel"]
    if not ch:
        sys.exit(f"No encontré un canal activo para `{args.servicio}` en Buffer.")

    print(f"Buffer → [{ch['service']}] @{ch.get('displayName') or ch.get('name')} (`{ch['id']}`)")
    print(f"  Video   : {archivo.name} ({info['ancho']}x{info['alto']} · {info['duracion']} s · {info['mb']} MB)")
    print(f"  Modo    : {args.modo}" + (f" ({args.fecha})" if args.fecha else ""))
    print(f"  Caption : {caption[:140]!r}{'...' if len(caption) > 140 else ''}")

    if not args.confirmar:
        print("\n[SIMULACIÓN] No se subió ni creó ningún post en Buffer. Sumá `--confirmar` para ejecutar.")
        return

    if args.modo == "ahora" and not args.publicar_ahora:
        sys.exit("Para publicar al instante (`--modo ahora`) debés sumar `--publicar-ahora` (siempre con el «sí» de quien es dueño del canal).")

    org_id = ctx["org"]["id"]
    asset_id = ""
    video_url = ""
    r2_key = ""
    if args.transporte == "tus":
        print(f"Subiendo {archivo.name} ({info['mb']} MB) a Buffer vía tus...")
        asset_id = _subir_asset_tus(tok, org_id, archivo)
        _esperar_asset_listo(tok, org_id, asset_id)
    else:
        print(f"Subiendo {archivo.name} ({info['mb']} MB) a Cloudflare R2 temporal ({R2_BUCKET}, lifecycle 24h)...")
        video_url, r2_key = _r2_subir_video(archivo)

    post = _crear_post_buffer(
        tok=tok,
        channel_id=ch["id"],
        texto=caption,
        asset_id=asset_id,
        video_url=video_url,
        modo=args.modo,
        due_at=args.fecha or "",
        titulo_tiktok=titulo if ch.get("service") == "tiktok" else "",
        is_ai_generated=args.marcar_ia,
    )
    print(f"\n✓ CREADO EN BUFFER: post_id={post.get('id')} · status={post.get('status')} · dueAt={post.get('dueAt')}")
    if post.get("assets"):
        print(f"  Asset Buffer: {post['assets'][0]}")

    recibo = {
        "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "plataforma": ch.get("service"),
        "cuenta": f"@{ch.get('displayName') or ch.get('name')}",
        "channel_id": ch["id"],
        "post_id": post.get("id"),
        "status": post.get("status"),
        "dueAt": post.get("dueAt"),
        "asset_id": asset_id or ((post.get("assets") or [{}])[0].get("id") if post.get("assets") else ""),
        "asset_source": ((post.get("assets") or [{}])[0].get("source") if post.get("assets") else ""),
        "r2_key": r2_key,
        "archivo_origen": str(archivo),
        "modo": args.modo,
    }
    ruta_recibo = archivo.parent / f"buffer-{ch.get('service')}-subida.json"
    ruta_recibo.write_text(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  Recibo: {ruta_recibo}")


def cmd_lote(args: argparse.Namespace) -> None:
    tok = _buffer_token()
    ctx = _obtener_contexto(tok, canal_servicio=args.servicio, canal_id=args.canal_id)
    ch = ctx["selected_channel"]
    if not ch:
        sys.exit(f"No encontré un canal activo para `{args.servicio}` en Buffer.")

    org = ctx["org"]
    lim_cola = int((org.get("limits") or {}).get("scheduledPosts") or 10)
    ya_programados = _listar_posts(tok, org["id"], ch["id"], statuses=["scheduled", "sending", "needs_approval"])
    libres_cola = max(0, lim_cola - len(ya_programados))

    estado = _cargar_tt_estado()
    ya_cargados = {r["slug"] for r in estado.get("registros", []) if r.get("status") != "error"}

    catalogo = _recolectar_catalogo(orden=args.orden, incluir_presentacion=args.incluir_presentacion)
    pendientes = [item for item in catalogo if item["slug"] not in ya_cargados or args.forzar]
    if args.limite is not None:
        pendientes = pendientes[: args.limite]

    tope_cola = min(args.cola_max if args.cola_max is not None else libres_cola, libres_cola)
    inicio_dt = dt.datetime.fromisoformat(args.programar_inicio) if args.programar_inicio else None

    print(f"Lote Buffer → [{ch['service']}] @{ch.get('displayName') or ch.get('name')} (`{ch['id']}`)")
    print(f"  Cupo en cola activa : {libres_cola}/{lim_cola} disponibles ({len(ya_programados)} ya programados)")
    print(f"  Videos en catálogo  : {len(catalogo)} | Pendientes: {len(pendientes)} | Orden: {args.orden}")
    if args.directo:
        print(f"  Plan de carga       : PUBLICACIÓN DIRECTA (`shareNow`), pausa {args.pausa}s entre videos"
              + (f" (fallback cada {args.fallback_minutos} min si hay tope)" if args.fallback_minutos > 0 else ""))
    else:
        print(f"  Plan de carga       : hasta {tope_cola} en cola activa" + (" + resto en Borradores" if args.resto_borrador else " (solo los que entren en cola)"))
    print()

    plan: list[dict[str, Any]] = []
    idx_cola = 0
    for item in pendientes:
        caption, titulo = _extraer_caption_subida(item["subida"])
        mb = round(item["mp4"].stat().st_size / 1e6, 1)
        if args.directo:
            modo = "ahora"
            fecha_iso = ""
        elif idx_cola < tope_cola:
            if inicio_dt:
                slot = inicio_dt + dt.timedelta(hours=args.cada_horas * idx_cola)
                modo = "programado"
                fecha_iso = slot.isoformat()
            else:
                modo = "cola"
                fecha_iso = ""
            idx_cola += 1
        elif args.resto_borrador:
            modo = "borrador"
            fecha_iso = ""
        else:
            continue

        etiqueta = "PRES 16:9" if item["tipo"] == "presentacion_16x9" else f"#{item['numero']:02d}"
        plan.append({**item, "etiqueta": etiqueta, "mb": mb, "caption": caption, "titulo": titulo, "modo": modo, "fecha_iso": fecha_iso})
        extra = f" → {fecha_iso}" if fecha_iso else ""
        print(f"  {len(plan):02d}. [{etiqueta:9s}] {item['slug']:38s} | {mb:5.1f} MB | {modo.upper():10s}{extra}")

    if not plan:
        print("No hay videos pendientes para cargar.")
        return

    if not args.confirmar:
        print(f"\n[SIMULACIÓN] Se cargarían {len(plan)} videos. Sumá `--confirmar` cuando el dueño del canal dé el OK.")
        return

    if args.directo and not args.publicar_ahora:
        sys.exit("Con `--directo` debés sumar `--publicar-ahora` (siempre con el «sí» de quien es dueño del canal).")

    estado["channel_id"] = ch["id"]
    ok = 0
    fallback_idx = 0
    for idx, p in enumerate(plan, 1):
        modo_actual = p["modo"]
        fecha_actual = p["fecha_iso"]
        print(f"\n[{idx}/{len(plan)}] {p['etiqueta']} · {p['slug']} ({p['mb']} MB) → {modo_actual}")

        asset_id = ""
        video_url = ""
        r2_key = ""
        if args.transporte == "tus":
            asset_id = _subir_asset_tus(tok, org["id"], p["mp4"])
            _esperar_asset_listo(tok, org["id"], asset_id)
        else:
            video_url, r2_key = _r2_subir_video(p["mp4"])

        try:
            post = _crear_post_buffer(
                tok=tok,
                channel_id=ch["id"],
                texto=p["caption"],
                asset_id=asset_id,
                video_url=video_url,
                modo=modo_actual,
                due_at=fecha_actual,
                titulo_tiktok=p["titulo"] if ch.get("service") == "tiktok" else "",
                is_ai_generated=args.marcar_ia,
            )
        except RuntimeError as e:
            if args.directo and args.fallback_minutos > 0:
                fallback_idx += 1
                slot = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))) + dt.timedelta(minutes=args.fallback_minutos * fallback_idx)
                modo_actual = "programado"
                fecha_actual = slot.isoformat(timespec="seconds")
                print(f"  ⚠ Directo rechazado ({e}). Cayendo a programado ({fecha_actual})...")
                try:
                    post = _crear_post_buffer(
                        tok=tok,
                        channel_id=ch["id"],
                        texto=p["caption"],
                        asset_id=asset_id,
                        video_url=video_url,
                        modo=modo_actual,
                        due_at=fecha_actual,
                        titulo_tiktok=p["titulo"] if ch.get("service") == "tiktok" else "",
                        is_ai_generated=args.marcar_ia,
                    )
                except RuntimeError as e2:
                    print(f"  ✗ También falló programado ({e2}). Cortando lote limpiamente para retomar mañana.")
                    break
            else:
                print(f"  ✗ Error en {p['slug']}: {e}. Cortando lote limpiamente.")
                break

        print(f"  ✓ OK: post_id={post.get('id')} · status={post.get('status')} · dueAt={post.get('dueAt')}")
        estado["registros"].append({
            "numero": p["numero"],
            "slug": p["slug"],
            "tipo": p["tipo"],
            "fecha_carga": dt.datetime.now().isoformat(timespec="seconds"),
            "modo": modo_actual,
            "post_id": post.get("id"),
            "status": post.get("status"),
            "dueAt": post.get("dueAt"),
            "asset_id": asset_id or ((post.get("assets") or [{}])[0].get("id") if post.get("assets") else ""),
            "r2_key": r2_key,
        })
        _guardar_tt_estado(estado)
        ok += 1

        if idx < len(plan) and args.pausa > 0:
            time.sleep(args.pausa)

    print(f"\n✓ Lote terminado: {ok}/{len(plan)} videos procesados en Buffer. Registro actualizado en {RUTA_TT_ESTADO}.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Cliente global de Buffer GraphQL + R2/tus (TikTok / redes).")
    ap.add_argument("--servicio", default="tiktok", help="Servicio destino por defecto (tiktok, instagram, youtube, etc.)")
    ap.add_argument("--canal-id", default="", help="ID explícito del canal en Buffer (opcional)")
    ap.add_argument("--transporte", choices=("r2", "tus"), default="r2", help="Cómo entregar el video a Buffer (defecto: r2)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("estado", help="Muestra cuenta, límites, canales, horarios y cola actual")

    p_sub = sub.add_parser("subir", help="Sube y crea un post de video en Buffer")
    p_sub.add_argument("archivo", type=Path, help="Ruta al archivo MP4")
    p_sub.add_argument("--texto", default="", help="Caption manual")
    p_sub.add_argument("--texto-archivo", type=Path, help="Archivo con caption")
    p_sub.add_argument("--desde-subida", type=Path, help="Lee '## TikTok' o '## Instagram Reels' de subida.md")
    p_sub.add_argument("--titulo", default="", help="Título corto opcional para TikTok (máx 90 caracteres)")
    p_sub.add_argument("--modo", choices=("cola", "borrador", "programado", "ahora", "siguiente"), default="cola")
    p_sub.add_argument("--fecha", default="", help="Fecha ISO-8601 para `--modo programado` (ej. 2026-12-09T18:00:00-03:00)")
    p_sub.add_argument("--marcar-ia", action="store_true", help="Marca `isAiGenerated: true` en TikTok")
    p_sub.add_argument("--confirmar", action="store_true", help="Ejecuta la subida real (sin esto solo simula)")
    p_sub.add_argument("--publicar-ahora", action="store_true", help="Obligatorio junto a `--modo ahora`")

    p_lot = sub.add_parser("lote", help="Encola o publica en lote los videos listos del canal")
    p_lot.add_argument("--orden", choices=("recientes", "cronologico"), default="cronologico")
    p_lot.add_argument("--incluir-presentacion", action="store_true", default=True)
    p_lot.add_argument("--sin-presentacion", dest="incluir_presentacion", action="store_false")
    p_lot.add_argument("--directo", action="store_true", help="Publica directo (`shareNow`) en vez de cola")
    p_lot.add_argument("--fallback-minutos", type=int, default=20, help="Si `--directo` falla, programa cada N minutos (0 desactiva)")
    p_lot.add_argument("--pausa", type=float, default=8.0, help="Segundos de pausa entre videos del lote")
    p_lot.add_argument("--limite", type=int, default=None, help="Tope opcional de videos a procesar en esta corrida")
    p_lot.add_argument("--cola-max", type=int, default=None, help="Máximo a poner en cola activa (por defecto el cupo disponible)")
    p_lot.add_argument("--resto-borrador", action="store_true", help="Sube los videos que excedan el cupo de cola como Borradores listos")
    p_lot.add_argument("--programar-inicio", default="", help="Si se indica (ISO-8601), usa `customScheduled` desde esa fecha")
    p_lot.add_argument("--cada-horas", type=float, default=24.0, help="Horas entre publicaciones con `--programar-inicio` (defecto 24)")
    p_lot.add_argument("--marcar-ia", action="store_true", help="Marca `isAiGenerated: true` en TikTok")
    p_lot.add_argument("--forzar", action="store_true", help="Ignora tiktok-estado.json")
    p_lot.add_argument("--confirmar", action="store_true", help="Ejecuta la carga real en Buffer")
    p_lot.add_argument("--publicar-ahora", action="store_true", help="Obligatorio junto a `--directo`")

    args = ap.parse_args()
    if args.cmd == "estado":
        cmd_estado(args)
    elif args.cmd == "subir":
        cmd_subir(args)
    elif args.cmd == "lote":
        cmd_lote(args)


if __name__ == "__main__":
    main()
