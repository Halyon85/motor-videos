"""Publicador Full HD de Reels y Fotos en Instagram (tu cuenta) vía Cloudflare R2 temporal.

Resuelve el cuello de botella de `rupload.facebook.com` y permite publicar tanto Reels (`video_url`)
como Fotos del feed (`image_url`):
  1. Para video: prepara copia Full HD (`1080x1920` o `1920x1080`, H.264 High 4.1 · 30 fps · AAC 128k).
     Para foto (`.jpg`, `.jpeg`, `.png`, `.webp`): convierte a JPEG sRGB (< 8 MB) y valida aspect ratio [4:5, 1.91:1].
  2. La sube con nombre aleatorio criptográfico al bucket temporal `video-ig-tmp` en Cloudflare R2
     (que además tiene expiración automática de 24 h como red de seguridad).
  3. Le pasa `video_url` (Reels) o `image_url` (Foto en feed) a la Graph API de Instagram.
  4. Espera `status_code == "FINISHED"`, publica (solo con `--confirmar --publicar-ahora`) y borra el
     archivo temporal de R2 en un `finally:` garantizado.

Regla de seguridad:
  - Sin `--confirmar`, solo muestra la vista previa (no sube ni publica nada).
  - Para publicar en vivo exige `--confirmar --publicar-ahora` (siempre con el «sí» de quien es dueño del canal).
  - Con `--confirmar --solo-probar-contenedor` valida la subida hasta `FINISHED` en Meta
    SIN publicar en el perfil, y borra el archivo de R2 al terminar.
  - Nunca guarda ni imprime tokens (Meta se lee del Llavero; Cloudflare desde `.env` o el entorno).

Uso:
  python3 herramientas/subir_instagram.py videos/shorts/<ep>/render/short-final.mp4 --desde-subida videos/shorts/<ep>/subida.md
  python3 herramientas/subir_instagram.py posts/<carpeta>/foto.jpg --texto-archivo posts/<carpeta>/caption.txt --confirmar --publicar-ahora
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import config
from typing import Any

IG_ID = config.INSTAGRAM_ID
IG_USER = config.INSTAGRAM_USUARIO
META_API = "https://graph.facebook.com/v26.0"
LLAVERO_META = (str(config.LLAVERO.get("meta_servicio") or "meta-api"), str(config.LLAVERO.get("meta_cuenta") or "meta-api-token"))

CF_ACCOUNT_DEFAULT = config.CLOUDFLARE_CUENTA
R2_BUCKET = config.R2_BUCKET
R2_PUBLIC_HOST = config.R2_HOST_PUBLICO
CF_ENV_PATHS = (config.RAIZ / ".env",)


def _limpiar(texto: str, secretos: list[str]) -> str:
    out = texto[:800]
    for s in secretos:
        if s:
            out = out.replace(s, "[OCULTO]")
    return out


def _meta_token() -> str:
    env_tok = os.environ.get("META_TOKEN", "").strip()
    if env_tok:
        return env_tok
    r = subprocess.run(
        [config.SECURITY, "find-generic-password", "-s", LLAVERO_META[0], "-a", LLAVERO_META[1], "-w"],
        capture_output=True, text=True, timeout=10,
    )
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    sys.exit("Falta el token de Meta: definí META_TOKEN en `.env` o guardalo en el Llavero de macOS (ver `marca.json` → llavero).")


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
        sys.exit("Falta CLOUDFLARE_API_TOKEN (en el entorno o en `.env`).")
    return acc or CF_ACCOUNT_DEFAULT, tok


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


def _extraer_caption_subida(ruta: Path, seccion: str = "Instagram Reels") -> str:
    crudo = ruta.read_text(encoding="utf-8")
    patron = (
        r"^##\s+Copy\s+Carrusel\s+Instagram[^\n]*\n(.*)"
        if seccion == "carrusel"
        else r"^##\s+Instagram\s+Reels[^\n]*\n(.*)"
    )
    m = re.search(patron, crudo, flags=re.I | re.S | re.M)
    if not m:
        sys.exit(f"No encontré la sección de {seccion} en {ruta}.")
    bloque = m.group(1)
    # Cortar si hubiera otra sección `## ` después
    bloque = re.split(r"\n##\s+", bloque, maxsplit=1)[0]
    # Quitar negritas Markdown `**...**` y backticks para Instagram plano
    bloque = re.sub(r"\*\*([^*]+)\*\*", r"\1", bloque)
    bloque = bloque.replace("`", "")
    return bloque.strip()


def _preparar_mp4_fullhd(origen: Path, destino: Path, horizontal: bool = False, dur_s: float = 60.0) -> dict[str, Any]:
    """Normaliza a Full HD (1920x1080 si 16:9, 1080x1920 si 9:16) CFR 30fps H.264 High 4.1 closed-GOP sin editlist."""
    w, h = (1920, 1080) if horizontal else (1080, 1920)
    # Tope seguro de ~85 MB para el ingester de video_url de Meta (evita 2207077 en videos > 2 min)
    max_kbps = min(6500, max(2200, int((82 * 8 * 1024) / max(10.0, dur_s)) - 160))
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-threads", "4",
        "-i", str(origen),
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-level", "4.1",
        "-crf", "21", "-maxrate", f"{max_kbps}k", "-bufsize", f"{max_kbps * 2}k",
        "-r", "30", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-flags", "+cgop",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
        "-use_editlist", "0", "-movflags", "+faststart",
        str(destino),
    ]
    subprocess.run(cmd, check=True)
    return _sonda_video(destino)


def _sonda_imagen(ruta: Path) -> dict[str, Any]:
    r = subprocess.run(
        ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    w = h = 0
    for linea in r.stdout.splitlines():
        if "pixelWidth:" in linea:
            w = int(linea.split(":", 1)[1].strip())
        elif "pixelHeight:" in linea:
            h = int(linea.split(":", 1)[1].strip())
    size = ruta.stat().st_size
    ratio = round(w / h, 4) if h else 0.0
    return {"ancho": w, "alto": h, "ratio": ratio, "bytes": size, "mb": round(size / 1e6, 2)}


def _preparar_jpeg_ig(origen: Path, destino: Path) -> dict[str, Any]:
    """Convierte imagen a JPEG sRGB optimizado (máx 1440px ancho, < 8 MB) para Instagram Graph API."""
    info = _sonda_imagen(origen)
    if info["ratio"] < 0.79 or info["ratio"] > 1.92:
        sys.exit(
            f"Proporción {info['ancho']}x{info['alto']} (ratio {info['ratio']}) fuera del rango permitido por Instagram Feed Fotos (4:5 = 0.80 a 1.91:1)."
        )
    cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "92"]
    if info["ancho"] > 1440:
        cmd += ["--resampleWidth", "1440"]
    cmd += [str(origen), "--out", str(destino)]
    subprocess.run(cmd, capture_output=True, text=True, check=True)
    return _sonda_imagen(destino)


def _r2_subir(acc: str, cf_tok: str, key: str, archivo: Path, content_type: str = "video/mp4") -> str:
    url_put = f"https://api.cloudflare.com/client/v4/accounts/{acc}/r2/buckets/{R2_BUCKET}/objects/{key}"
    rc = subprocess.run(
        [
            "curl", "-sS", "-w", "\n%{http_code} %{time_total} %{speed_upload}",
            "-X", "PUT", url_put,
            "-H", f"Authorization: Bearer {cf_tok}",
            "-H", f"Content-Type: {content_type}",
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
    print(f"  ✓ Subido a R2 ({R2_BUCKET}/{key}) en {tiempo:.1f} s ({vel_kb:.0f} KB/s)")
    return f"https://{R2_PUBLIC_HOST}/{key}"


def _r2_borrar(acc: str, cf_tok: str, key: str) -> None:
    url_del = f"https://api.cloudflare.com/client/v4/accounts/{acc}/r2/buckets/{R2_BUCKET}/objects/{key}"
    req = urllib.request.Request(url_del, headers={"Authorization": f"Bearer {cf_tok}"}, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status in (200, 204):
                print(f"  ✓ Temporal borrado de R2 ({key})")
    except Exception as e:
        print(f"  ⚠ No pude borrar temporal R2 {key} (expira solo en 24h): {_limpiar(str(e), [cf_tok])}")


def _verificar_url_publica(url: str) -> None:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "curl/8.7.1"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        ctype = resp.headers.get("Content-Type", "")
        clen = resp.headers.get("Content-Length", "?")
        if resp.status != 200:
            raise RuntimeError(f"URL pública devolvió HTTP {resp.status}")
        print(f"  ✓ URL pública verificada: HTTP 200 · {ctype} · {clen} bytes")


def _meta_api(path: str, tok: str, data: dict[str, str] | None = None) -> dict[str, Any]:
    url = f"{META_API}/{path.lstrip('/')}"
    headers = {"Authorization": f"Bearer {tok}"}
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Meta HTTP {e.code}: {_limpiar(err, [tok])}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Publica un Reel o una Foto en tu cuenta vía R2 + Graph API.")
    ap.add_argument("archivo", type=Path, help="Ruta al MP4 (Reel) o imagen JPG/PNG/WEBP (Foto de feed)")
    ap.add_argument("--texto", default="", help="Caption de la publicación")
    ap.add_argument("--texto-archivo", type=Path, help="Archivo de texto con el caption")
    ap.add_argument("--desde-subida", type=Path, help="Lee automáticamente la sección '## Instagram Reels' de subida.md")
    ap.add_argument("--sin-reencode", action="store_true", help="Sube el MP4 original tal cual sin normalizar a 6.5 Mbps")
    ap.add_argument("--confirmar", action="store_true", help="Ejecuta la subida real (sin esto solo simula)")
    ap.add_argument("--solo-probar-contenedor", action="store_true", help="Con --confirmar, prueba subida hasta FINISHED sin publicar")
    ap.add_argument("--publicar-ahora", action="store_true", help="Con --confirmar, publica en vivo en tu cuenta")
    args = ap.parse_args()

    archivo = args.archivo.expanduser().resolve()
    es_carrusel = archivo.is_dir()
    if not es_carrusel and not archivo.is_file():
        sys.exit(f"No existe el archivo o carpeta: {archivo}")

    if args.desde_subida:
        caption = _extraer_caption_subida(
            args.desde_subida.expanduser().resolve(),
            seccion="carrusel" if es_carrusel else "Instagram Reels",
        )
    elif args.texto_archivo:
        caption = args.texto_archivo.expanduser().resolve().read_text(encoding="utf-8").strip()
    else:
        caption = args.texto.strip()
    if not caption:
        sys.exit("Falta el texto (--texto, --texto-archivo o --desde-subida).")

    if es_carrusel:
        placas = sorted(
            p for p in archivo.iterdir()
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
        )
        if len(placas) < 2 or len(placas) > 10:
            sys.exit(f"Un carrusel de Instagram necesita entre 2 y 10 imágenes (encontré {len(placas)} en {archivo}).")
        print(f"Instagram @{IG_USER} (ID {IG_ID}) — Modo CARRUSEL ({len(placas)} placas) vía R2 + Graph API")
        for idx, pl in enumerate(placas, start=1):
            inf = _sonda_imagen(pl)
            print(f"  [{idx}/{len(placas)}] {pl.name} ({inf['ancho']}x{inf['alto']} · ratio {inf['ratio']} · {inf['mb']} MB)")
        print(f"  Bucket R2    : {R2_BUCKET} (borrado inmediato tras publicar + lifecycle 24h)")
        print(f"  Caption      : {caption[:140]!r}{'...' if len(caption) > 140 else ''}")

        if not args.confirmar:
            print("\n[SIMULACIÓN] No se subió ni publicó nada. Usá `--confirmar --solo-probar-contenedor` o `--confirmar --publicar-ahora`.")
            return
        if not args.solo_probar_contenedor and not args.publicar_ahora:
            sys.exit("Con `--confirmar`, indicá `--solo-probar-contenedor` o `--publicar-ahora`.")

        meta_tok = _meta_token()
        acc, cf_tok = _cf_credenciales()
        ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        keys_subidas: list[str] = []
        hijos: list[str] = []

        with tempfile.TemporaryDirectory(prefix="video-ig-car-") as td:
            try:
                for idx, pl in enumerate(placas, start=1):
                    jpg = Path(td) / f"placa-{idx:02d}.jpg"
                    inf = _preparar_jpeg_ig(pl, jpg)
                    if inf["mb"] > 7.9:
                        sys.exit(f"La placa {pl.name} pesa {inf['mb']} MB (tope 8 MB).")
                    key = f"car-{ts}-{idx:02d}-{secrets.token_hex(6)}.jpg"
                    url_pub = _r2_subir(acc, cf_tok, key, jpg, content_type="image/jpeg")
                    keys_subidas.append(key)
                    cont_hijo = _meta_api(f"{IG_ID}/media", meta_tok, {
                        "image_url": url_pub,
                        "is_carousel_item": "true",
                    })
                    hid = cont_hijo["id"]
                    for _ in range(1, 31):
                        st = _meta_api(f"{hid}?fields=status_code", meta_tok)
                        if st.get("status_code") == "FINISHED":
                            break
                        if st.get("status_code") in ("ERROR", "EXPIRED"):
                            raise RuntimeError(f"Error en placa {idx} ({hid}): {st}")
                        time.sleep(2)
                    hijos.append(hid)
                    print(f"  ✓ Placa {idx}/{len(placas)} lista en Meta ({hid})")

                cont_car = _meta_api(f"{IG_ID}/media", meta_tok, {
                    "media_type": "CAROUSEL",
                    "children": ",".join(hijos),
                    "caption": caption,
                })
                cid = cont_car["id"]
                for intento in range(1, 31):
                    st = _meta_api(f"{cid}?fields=status_code,status", meta_tok)
                    code = st.get("status_code")
                    print(f"  [carrusel {intento}] status_code={code}")
                    if code == "FINISHED":
                        break
                    if code in ("ERROR", "EXPIRED"):
                        raise RuntimeError(f"Instagram rechazó el carrusel {cid}: {st}")
                    time.sleep(3)
                else:
                    raise RuntimeError(f"Timeout esperando procesamiento del carrusel {cid}")

                if args.solo_probar_contenedor:
                    print(f"\n✓ PRUEBA CARRUSEL EXITOSA (SIN PUBLICAR): {len(hijos)} placas → FINISHED ({cid}).")
                    return

                pub = _meta_api(f"{IG_ID}/media_publish", meta_tok, {"creation_id": cid})
                media_id = pub["id"]
                info = _meta_api(f"{media_id}?fields=permalink", meta_tok)
                permalink = info.get("permalink")
                recibo = {
                    "fecha": dt.datetime.now().isoformat(timespec="seconds"),
                    "cuenta": f"@{IG_USER}",
                    "instagram_id": IG_ID,
                    "tipo": "CAROUSEL",
                    "placas": len(placas),
                    "media_id": media_id,
                    "creation_id": cid,
                    "permalink": permalink,
                    "carpeta_origen": str(archivo),
                    "metodo": "r2_carousel",
                }
                ruta_recibo = archivo.parent / "instagram-subida-carrusel.json"
                ruta_recibo.write_text(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print(f"\n✓ CARRUSEL PUBLICADO EN INSTAGRAM ({len(placas)} placas): {permalink}")
                print(f"  Recibo: {ruta_recibo}")
            finally:
                for k in keys_subidas:
                    _r2_borrar(acc, cf_tok, k)
        return

    es_foto = archivo.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")

    if es_foto:
        info_src = _sonda_imagen(archivo)
        print(f"Instagram @{IG_USER} (ID {IG_ID}) — Modo FOTO de Feed vía R2 + image_url")
        print(f"  Imagen origen: {archivo.name} ({info_src['ancho']}x{info_src['alto']} · ratio {info_src['ratio']} · {info_src['mb']} MB)")
        print(f"  Perfil envío : JPEG sRGB (máx 1440px ancho, calidad 92)")
        print(f"  Bucket R2    : {R2_BUCKET} (borrado inmediato tras publicar + lifecycle 24h)")
        print(f"  Caption      : {caption[:140]!r}{'...' if len(caption) > 140 else ''}")
        if info_src["ratio"] < 0.79 or info_src["ratio"] > 1.92:
            print(f"  ⚠ ATENCIÓN: ratio {info_src['ratio']} fuera del rango de Instagram Fotos (0.80 a 1.91).")
    else:
        info_src = _sonda_video(archivo)
        es_horizontal = info_src["ancho"] > info_src["alto"]
        res_obj = "1920x1080" if es_horizontal else "1080x1920"
        print(f"Instagram @{IG_USER} (ID {IG_ID}) — Modo Full HD REELS vía R2 + video_url")
        print(f"  Video origen : {archivo.name} ({info_src['ancho']}x{info_src['alto']} · {info_src['duracion']} s · {info_src['mb']} MB)")
        print(f"  Perfil envío : {'original sin re-encode' if args.sin_reencode else f'Full HD {res_obj} · H.264 High 4.1 · ~6.5 Mbps · AAC 128k'}")
        print(f"  Bucket R2    : {R2_BUCKET} (borrado inmediato tras FINISHED + lifecycle 24h)")
        print(f"  Caption      : {caption[:140]!r}{'...' if len(caption) > 140 else ''}")

    if not args.confirmar:
        print("\n[SIMULACIÓN] No se subió ni publicó nada. Usá `--confirmar --solo-probar-contenedor` o `--confirmar --publicar-ahora`.")
        return

    if not args.solo_probar_contenedor and not args.publicar_ahora:
        sys.exit("Con `--confirmar`, indicá `--solo-probar-contenedor` (prueba sin publicar) o `--publicar-ahora` (con el «sí» de quien es dueño del canal).")

    meta_tok = _meta_token()
    acc, cf_tok = _cf_credenciales()
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    key = f"{'foto' if es_foto else 'reel'}-{ts}-{secrets.token_hex(8)}.{'jpg' if es_foto else 'mp4'}"

    with tempfile.TemporaryDirectory(prefix="video-ig-") as td:
        if es_foto:
            a_subir = Path(td) / "foto-ig.jpg"
            print("Preparando JPEG sRGB optimizado para Instagram Fotos...")
            info_env = _preparar_jpeg_ig(archivo, a_subir)
            print(f"  ✓ Listo: {info_env['ancho']}x{info_env['alto']} · ratio {info_env['ratio']} · {info_env['mb']} MB")
            if info_env["mb"] > 7.9:
                sys.exit(f"La imagen pesa {info_env['mb']} MB (tope Fotos API: 8 MB).")
            ctype = "image/jpeg"
        else:
            if args.sin_reencode:
                a_subir = archivo
                info_env = info_src
            else:
                a_subir = Path(td) / "reel-1080p.mp4"
                print(f"Preparando copia Full HD {res_obj} optimizada para Instagram...")
                info_env = _preparar_mp4_fullhd(archivo, a_subir, horizontal=es_horizontal, dur_s=info_src["duracion"])
                print(f"  ✓ Listo: {info_env['ancho']}x{info_env['alto']} · {info_env['duracion']} s · {info_env['mb']} MB")
            if info_env["mb"] > 290:
                sys.exit(f"El video pesa {info_env['mb']} MB (tope Reels API: 300 MB).")
            ctype = "video/mp4"

        subido_a_r2 = False
        try:
            url_pub = _r2_subir(acc, cf_tok, key, a_subir, content_type=ctype)
            subido_a_r2 = True
            _verificar_url_publica(url_pub)

            if es_foto:
                print("Creando contenedor FOTO en Instagram Graph API vía `image_url`...")
                cont = _meta_api(f"{IG_ID}/media", meta_tok, {
                    "image_url": url_pub,
                    "caption": caption,
                })
            else:
                print("Creando contenedor REELS en Instagram Graph API vía `video_url`...")
                cont = _meta_api(f"{IG_ID}/media", meta_tok, {
                    "media_type": "REELS",
                    "video_url": url_pub,
                    "caption": caption,
                    "share_to_feed": "true",
                })
            cid = cont["id"]
            print(f"  Contenedor creado: {cid} · esperando que Meta procese el contenido...")

            for intento in range(1, 61):
                st = _meta_api(f"{cid}?fields=status_code,status", meta_tok)
                code = st.get("status_code")
                print(f"  [{intento}] status_code={code} · {st.get('status', '')}")
                if code == "FINISHED":
                    break
                if code in ("ERROR", "EXPIRED"):
                    raise RuntimeError(f"Instagram rechazó el contenedor {cid}: {st}")
                time.sleep(3 if es_foto else 5)
            else:
                raise RuntimeError(f"Timeout esperando procesamiento de {cid}")

            if args.solo_probar_contenedor:
                print(f"\n✓ PRUEBA EXITOSA (SIN PUBLICAR): Meta procesó {info_env['ancho']}x{info_env['alto']} ({info_env['mb']} MB) → FINISHED.")
                return

            pub = _meta_api(f"{IG_ID}/media_publish", meta_tok, {"creation_id": cid})
            media_id = pub["id"]
            info = _meta_api(f"{media_id}?fields=permalink", meta_tok)
            permalink = info.get("permalink")
            recibo = {
                "fecha": dt.datetime.now().isoformat(timespec="seconds"),
                "cuenta": f"@{IG_USER}",
                "instagram_id": IG_ID,
                "tipo": "IMAGE" if es_foto else "REELS",
                "media_id": media_id,
                "creation_id": cid,
                "permalink": permalink,
                "archivo_origen": str(archivo),
                "resolucion": f"{info_env['ancho']}x{info_env['alto']}",
                "mb_enviados": info_env["mb"],
                "metodo": "r2_image_url" if es_foto else "r2_video_url_fullhd",
            }
            if not es_foto:
                recibo["duracion_s"] = info_env["duracion"]
            nombre_recibo = f"instagram-subida-{archivo.stem}.json" if es_foto else "instagram-subida.json"
            ruta_recibo = archivo.parent / nombre_recibo
            ruta_recibo.write_text(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"\n✓ PUBLICADO EN INSTAGRAM ({'FOTO' if es_foto else 'REEL'}): {permalink}")
            print(f"  Recibo: {ruta_recibo}")
        finally:
            if subido_a_r2:
                _r2_borrar(acc, cf_tok, key)


if __name__ == "__main__":
    main()
