"""Compaginador visual del canal sobre HyperFrames (clips de Flow + transiciones + cámara + subtítulos + placas).

Lee `<carpeta>/plan-montaje.json` (v2) y `<carpeta>/audio/palabras.json` (opcional si no lleva subtítulos),
arma un proyecto HyperFrames limpio en `<carpeta>/edicion/` (1080×1920 para `9x16` o 1920×1080 para `16x9`),
valida con `hyperframes check` y renderiza `<carpeta>/render/video-mudo.mp4` sin congelar fotogramas.

La mezcla final de audio (voz limpia sin doble compresión, música con sidechain ducking y SFX por palabra, ~ -16 LUFS)
corre aparte en `herramientas/mezcla_pro.py` para poder retocar sonido en 2 segundos sin re-renderizar video.

Uso:
  python3 herramientas/compaginar.py videos/shorts/<carpeta> --solo-armar
  python3 herramientas/compaginar.py videos/shorts/<carpeta>
  python3 herramientas/compaginar.py videos/shorts/<carpeta> --todo
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import config

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo_v3 import generar_css_v3, generar_js_v3, render_escena_html, render_overlay_v3
from escena_frases import resolver_beats

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA_FUENTES = RAIZ / "herramientas" / "plantilla_edicion" / "fuentes"
HYPERFRAMES_VER = "0.9.106"
RATE_MIN = 0.80
RATE_MAX = 1.25


def _duracion(ruta: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return round(float((r.stdout or "0").strip()), 3)


def _vincular_o_copiar(origen: Path, destino: Path) -> None:
    """Usa enlace duro si está en el mismo disco (0 bytes extra); si no, copia."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists() or destino.is_symlink():
        destino.unlink()
    try:
        os.link(origen, destino)
    except OSError:
        shutil.copy2(origen, destino)


def _resolver_tiempo(valor: float | int | str | None, palabras: list[dict], base: float = 0.0) -> float | None:
    """Convierte segundos o referencias de palabra (`p12`, `p12f`, `p12+0.2`, `+0.5`) a segundos globales."""
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return round(float(valor), 3)
    s = str(valor).strip()
    if not s:
        return None
    if s.startswith("+") or s.startswith("-"):
        return round(base + float(s), 3)
    m = re.match(r"^p(\d+)(f)?([+-]\d+(?:\.\d+)?)?$", s, re.I)
    if m:
        idx = int(m.group(1))
        es_fin = bool(m.group(2))
        delta = float(m.group(3) or 0.0)
        if not palabras:
            return round(max(0.0, base + delta), 3)
        idx_clamped = max(0, min(len(palabras) - 1, idx))
        p = palabras[idx_clamped]
        ref = float(p["fin"] if es_fin else p["ini"])
        return round(max(0.0, ref + delta), 3)
    return round(float(s), 3)


def _parsear_reencuadres(cam: dict, palabras: list[dict], inicio_clip: float, fin_clip: float) -> list[dict]:
    """Resuelve cortes secos de reencuadre (`camara.reencuadres`) acotados al rango del clip."""
    salida: list[dict] = []
    for item in cam.get("reencuadres") or []:
        if not isinstance(item, dict):
            continue
        tr = _resolver_tiempo(item.get("t"), palabras, inicio_clip)
        if tr is None or tr >= fin_clip:
            continue
        salida.append({
            "t": max(inicio_clip, tr),
            "escala": round(max(1.0, min(2.2, float(item.get("escala", 1.32)))), 3),
            "x": round(float(item.get("x", 0.0)), 4),
            "y": round(float(item.get("y", 0.0)), 4),
            "dur": round(max(0.0, float(item.get("dur", 0.0))), 3),
        })
    salida.sort(key=lambda r: r["t"])
    return salida


def _preparar_escena(
    carpeta: Path,
    esc_raw: dict,
    eid: str,
    start: float,
    dur: float,
    trans_in: str,
    media_dir: Path,
    palabras: list[dict] | None = None,
) -> dict:
    """Normaliza una escena gráfica HyperFrames y enlaza sus capturas locales en `edicion/media/`."""
    esc = json.loads(json.dumps(esc_raw))
    esc["id"] = eid
    esc["start"] = round(start, 3)
    esc["duration"] = round(dur, 3)
    esc["transIn"] = trans_in
    esc["transOut"] = "corte"

    def _enlazar_img(ruta_str: str | None, prefijo: str) -> str:
        if not ruta_str:
            return ""
        src = (carpeta / ruta_str).resolve()
        if not src.is_file():
            sys.exit(f"Escena {eid}: no existe la imagen {src}.")
        dst_name = f"{prefijo}-{src.name}"
        _vincular_o_copiar(src, media_dir / dst_name)
        return f"media/{dst_name}"

    if esc.get("imagen"):
        esc["imagen_rel"] = _enlazar_img(esc["imagen"], eid)
    for campo_img in ("fondo_imagen", "halo_imagen", "logo_imagen", "icono_imagen"):
        if esc.get(campo_img):
            esc[f"{campo_img}_rel"] = _enlazar_img(esc[campo_img], f"{eid}-{campo_img}")
    if isinstance(esc.get("tarjetas"), list):
        for j, tc in enumerate(esc["tarjetas"]):
            if tc.get("imagen"):
                tc["imagen_rel"] = _enlazar_img(tc["imagen"], f"{eid}-t{j}")
    if esc.get("tipo") == "frases":
        for j, b in enumerate(esc.get("beats") or []):
            if b.get("objeto"):
                b["objeto_rel"] = _enlazar_img(b["objeto"], f"{eid}-b{j}")
            if isinstance(b.get("capas"), list):
                b["capas_rel"] = [{"rel": _enlazar_img(c["imagen"], f"{eid}-b{j}c{k}"), "anim": c.get("anim"), "t": c.get("t")}
                                  for k, c in enumerate(b["capas"])]
        resolver_beats(esc, palabras or [], esc["start"], esc["duration"])
    return esc


def _construir_timeline_clips(carpeta: Path, plan: dict, edicion_dir: Path, palabras: list[dict]) -> dict:
    """Resuelve slots de video, escenas gráficas v3, transiciones y eventos de cámara."""
    media_dir = edicion_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    clips_resueltos: list[dict] = []
    escenas_resueltas: list[dict] = []
    transiciones: list[dict] = []
    golpes: list[dict] = []
    sacudidas: list[dict] = []
    audios_preview: list[dict] = []

    cursor = 0.0
    contador_clip = 0
    contador_escena = 0
    contador_items = 0

    def _registrar_transicion(t_corte: float, trans: str, sentido: str = "izq") -> None:
        if contador_items > 1 and trans != "corte":
            transiciones.append({"t": round(t_corte, 3), "tipo": trans, "sentido": sentido})
            # Si la pieza inmediatamente anterior fue una escena gráfica, avisarle su salida óptica
            if escenas_resueltas and abs((escenas_resueltas[-1]["start"] + escenas_resueltas[-1]["duration"]) - t_corte) < 0.05:
                escenas_resueltas[-1]["transOut"] = trans

    for idx_seg, seg in enumerate(plan.get("segmentos") or [], start=1):
        tipo = seg.get("tipo", "off")

        if tipo == "secuencia_off":
            audio_path = (carpeta / seg["audio"]).resolve()
            if not audio_path.is_file():
                sys.exit(f"Segmento {idx_seg}: falta el audio {audio_path}.")
            dur_audio = _duracion(audio_path)
            items = seg.get("clips") or []
            if not items:
                sys.exit(f"Segmento {idx_seg} (secuencia_off): falta la lista `clips`.")

            durs_raw: list[tuple[dict, Path | None, float, float]] = []
            for item in items:
                if item.get("escena"):
                    dur_item = max(0.4, float(item.get("dur", 3.0)))
                    durs_raw.append((item, None, 0.0, dur_item))
                    continue
                src = (carpeta / item["clip"]).resolve()
                if not src.is_file():
                    sys.exit(f"Segmento {idx_seg}: no existe el clip {src}.")
                ini = float(item.get("ini", 0.0))
                dur_src = _duracion(src)
                fin = float(item["fin"]) if item.get("fin") is not None else dur_src
                dur_item = max(0.2, min(dur_src - ini, fin - ini))
                durs_raw.append((item, src, ini, dur_item))

            suma_clips = sum(x[3] for x in durs_raw)
            ajustar = bool(seg.get("ajustar_a_audio", True))
            dur_tramo = dur_audio if ajustar else max(dur_audio, suma_clips)
            ratio_global = suma_clips / max(0.2, dur_tramo)
            rate_tramo = max(RATE_MIN, min(RATE_MAX, ratio_global))
            if ratio_global < RATE_MIN or ratio_global > RATE_MAX:
                print(
                    f"  ⚠ Segmento {idx_seg}: descalce grande entre clips ({suma_clips:.2f} s) y voz ({dur_audio:.2f} s). "
                    f"Ajustado al tope {rate_tramo:.2f}x; conviene revisar guion o sumar un clip."
                )

            audio_dst = media_dir / f"seg-{idx_seg:02d}-{audio_path.name}"
            _vincular_o_copiar(audio_path, audio_dst)
            audios_preview.append({
                "id": f"aud-seg-{idx_seg:02d}",
                "src": f"media/{audio_dst.name}",
                "start": round(cursor, 3),
                "duration": round(dur_audio, 3),
                "volume": 1.0,
            })

            t_local = cursor
            for j, (item, src, ini, dur_item) in enumerate(durs_raw):
                contador_items += 1
                slot_dur = round(dur_tramo * (dur_item / suma_clips), 3)
                if j == len(durs_raw) - 1:
                    slot_dur = round(max(0.2, (cursor + dur_tramo) - t_local), 3)
                trans = str(item.get("transicion") or "corte").lower()
                _registrar_transicion(t_local, trans, item.get("sentido", "izq"))

                if item.get("escena"):
                    contador_escena += 1
                    eid = f"esc-{contador_escena:02d}"
                    escenas_resueltas.append(
                        _preparar_escena(carpeta, item["escena"], eid, t_local, slot_dur, trans, media_dir, palabras)
                    )
                    t_local = round(t_local + slot_dur, 3)
                    continue

                assert src is not None
                contador_clip += 1
                rate = round(max(RATE_MIN, min(RATE_MAX, dur_item / max(0.2, slot_dur))), 4)
                dst_name = f"c{contador_clip:02d}-{src.name}"
                _vincular_o_copiar(src, media_dir / dst_name)

                cam = item.get("camara") or {}
                for g in cam.get("golpes") or []:
                    tg = _resolver_tiempo(g.get("t") if isinstance(g, dict) else g, palabras, t_local)
                    if tg is not None:
                        golpes.append({
                            "t": tg,
                            "escala": float(g.get("escala", 1.13)) if isinstance(g, dict) else 1.13,
                            "dur": float(g.get("dur", 0.35)) if isinstance(g, dict) else 0.35,
                        })
                for sc in cam.get("sacudidas") or []:
                    ts = _resolver_tiempo(sc.get("t") if isinstance(sc, dict) else sc, palabras, t_local)
                    if ts is not None:
                        sacudidas.append({
                            "t": ts,
                            "fuerza": float(sc.get("fuerza", 14.0)) if isinstance(sc, dict) else 14.0,
                            "dur": float(sc.get("dur", 0.28)) if isinstance(sc, dict) else 0.28,
                        })

                reencuadres_clip = _parsear_reencuadres(cam, palabras, t_local, round(t_local + slot_dur, 3))
                clips_resueltos.append({
                    "id": f"clip-{contador_clip:02d}",
                    "src": f"media/{dst_name}",
                    "start": round(t_local, 3),
                    "duration": slot_dur,
                    "mediaStart": round(ini, 3),
                    "rate": rate,
                    "empuje": float(cam.get("empuje", 0.05)),
                    "reencuadres": reencuadres_clip,
                    "tipo": "secuencia_off",
                    "hasAudio": False,
                })
                t_local = round(t_local + slot_dur, 3)

            cursor = round(cursor + dur_tramo, 3)

        elif tipo == "grafica":
            contador_items += 1
            contador_escena += 1
            eid = f"esc-{contador_escena:02d}"
            dur_slot = max(0.4, float(seg.get("dur", 3.0)))
            if seg.get("audio"):
                audio_path = (carpeta / seg["audio"]).resolve()
                dur_slot = _duracion(audio_path)
                audio_dst = media_dir / f"seg-{idx_seg:02d}-{audio_path.name}"
                _vincular_o_copiar(audio_path, audio_dst)
                audios_preview.append({
                    "id": f"aud-seg-{idx_seg:02d}",
                    "src": f"media/{audio_dst.name}",
                    "start": round(cursor, 3),
                    "duration": round(dur_slot, 3),
                    "volume": 1.0,
                })
            trans = str(seg.get("transicion") or "corte").lower()
            _registrar_transicion(cursor, trans, seg.get("sentido", "izq"))
            escenas_resueltas.append(
                _preparar_escena(carpeta, seg["escena"], eid, cursor, dur_slot, trans, media_dir, palabras)
            )
            cursor = round(cursor + dur_slot, 3)

        elif tipo in ("camara", "cierre", "entrada", "off"):
            src = (carpeta / seg["clip"]).resolve()
            if not src.is_file():
                sys.exit(f"Segmento {idx_seg}: no existe el clip {src}.")
            contador_items += 1
            contador_clip += 1
            ini = float(seg.get("ini", seg.get("ini_clip", 0.0)))
            dur_src = _duracion(src)
            if tipo == "off":
                audio_path = (carpeta / seg["audio"]).resolve()
                dur_slot = _duracion(audio_path)
                audio_dst = media_dir / f"seg-{idx_seg:02d}-{audio_path.name}"
                _vincular_o_copiar(audio_path, audio_dst)
                audios_preview.append({
                    "id": f"aud-seg-{idx_seg:02d}",
                    "src": f"media/{audio_dst.name}",
                    "start": round(cursor, 3),
                    "duration": round(dur_slot, 3),
                    "volume": 1.0,
                })
                dur_disp = max(0.2, dur_src - ini)
                rate = round(max(RATE_MIN, min(RATE_MAX, dur_disp / max(0.2, dur_slot))), 4)
            else:
                fin = float(seg["fin"]) if seg.get("fin") is not None else dur_src
                dur_slot = round(max(0.2, min(dur_src - ini, fin - ini)), 3)
                rate = 1.0

            dst_name = f"c{contador_clip:02d}-{src.name}"
            _vincular_o_copiar(src, media_dir / dst_name)

            trans = str(seg.get("transicion") or "corte").lower()
            _registrar_transicion(cursor, trans, seg.get("sentido", "izq"))

            cam = seg.get("camara") or {}
            empuje_def = 0.0 if tipo in ("cierre", "entrada") else 0.03
            for g in cam.get("golpes") or []:
                tg = _resolver_tiempo(g.get("t") if isinstance(g, dict) else g, palabras, cursor)
                if tg is not None:
                    golpes.append({
                        "t": tg,
                        "escala": float(g.get("escala", 1.12)) if isinstance(g, dict) else 1.12,
                        "dur": float(g.get("dur", 0.35)) if isinstance(g, dict) else 0.35,
                    })
            for sc in cam.get("sacudidas") or []:
                ts = _resolver_tiempo(sc.get("t") if isinstance(sc, dict) else sc, palabras, cursor)
                if ts is not None:
                    sacudidas.append({
                        "t": ts,
                        "fuerza": float(sc.get("fuerza", 12.0)) if isinstance(sc, dict) else 12.0,
                        "dur": float(sc.get("dur", 0.25)) if isinstance(sc, dict) else 0.25,
                    })

            reencuadres_clip = _parsear_reencuadres(cam, palabras, cursor, round(cursor + dur_slot, 3))
            clips_resueltos.append({
                "id": f"clip-{contador_clip:02d}",
                "src": f"media/{dst_name}",
                "start": round(cursor, 3),
                "duration": dur_slot,
                "mediaStart": round(ini, 3),
                "rate": rate,
                "empuje": float(cam.get("empuje", empuje_def)),
                "reencuadres": reencuadres_clip,
                "tipo": tipo,
                "hasAudio": tipo in ("camara", "cierre", "entrada"),
            })
            cursor = round(cursor + dur_slot, 3)

        else:
            sys.exit(f"Segmento {idx_seg}: tipo desconocido '{tipo}'.")

    placas_resueltas: list[dict] = []
    for pl in plan.get("placas") or []:
        t_ini = _resolver_tiempo(pl.get("desde"), palabras, 0.0)
        t_fin = _resolver_tiempo(pl.get("hasta"), palabras, t_ini or 0.0)
        if t_ini is None:
            continue
        if t_fin is None or t_fin <= t_ini:
            t_fin = round(t_ini + float(pl.get("dur", 2.2)), 3)
        placas_resueltas.append({
            "tipo": str(pl.get("tipo") or "cartel").lower(),
            "etiqueta": str(pl.get("etiqueta") or "ÚLTIMO MOMENTO"),
            "texto": str(pl.get("texto") or ""),
            "ini": t_ini,
            "fin": min(cursor, t_fin),
        })

    overlays_resueltos: list[dict] = []
    for idx_ov, ov in enumerate(plan.get("overlays") or [], start=1):
        t_ini = _resolver_tiempo(ov.get("desde"), palabras, 0.0)
        t_fin = _resolver_tiempo(ov.get("hasta"), palabras, t_ini or 0.0)
        if t_ini is None:
            continue
        if t_fin is None or t_fin <= t_ini:
            t_fin = round(t_ini + float(ov.get("dur", 3.2)), 3)
        overlays_resueltos.append({
            "id": f"ov-{idx_ov:02d}",
            "tipo": str(ov.get("tipo") or "precio").lower(),
            "etiqueta": str(ov.get("etiqueta") or ""),
            "titulo": str(ov.get("titulo") or ""),
            "valor": str(ov.get("valor") or ""),
            "subvalor": str(ov.get("subvalor") or ""),
            "lado_a_titulo": str(ov.get("lado_a_titulo") or ""),
            "lado_a_valor": str(ov.get("lado_a_valor") or ""),
            "lado_b_titulo": str(ov.get("lado_b_titulo") or ""),
            "lado_b_valor": str(ov.get("lado_b_valor") or ""),
            "acento": str(ov.get("acento") or config.ACENTO),
            "posicion": str(ov.get("posicion") or "arriba").lower(),
            "ini": round(t_ini, 3),
            "fin": round(min(cursor, t_fin), 3),
        })

    return {
        "duracion": round(cursor, 3),
        "clips": clips_resueltos,
        "escenas": escenas_resueltas,
        "transiciones": transiciones,
        "golpes": golpes,
        "sacudidas": sacudidas,
        "placas": placas_resueltas,
        "overlays": overlays_resueltos,
        "audios_preview": audios_preview,
    }


def _generar_html(plan: dict, timeline: dict, palabras: list[dict], incluir_audio_preview: bool) -> str:
    fmt = plan.get("formato", "9x16")
    ancho, alto = (1920, 1080) if fmt == "16x9" else (1080, 1920)
    res_attr = "landscape" if fmt == "16x9" else "portrait"
    fps = int(plan.get("fps", 60))
    estilo = plan.get("estilo") or {}
    acento = str(estilo.get("acento") or config.ACENTO)
    sub_on = bool(estilo.get("subtitulos", True)) and bool(palabras)
    pos_sub = float(estilo.get("posicion_subtitulos", 0.78 if fmt == "9x16" else 0.84))
    max_pal = int(estilo.get("max_palabras_linea", 3 if fmt == "9x16" else 5))

    video_tags = []
    for c in timeline["clips"]:
        audio_attr = 'data-has-audio="true"' if (incluir_audio_preview and c["hasAudio"]) else "muted"
        rate_attr = f' data-playback-rate="{c["rate"]}"' if abs(c["rate"] - 1.0) > 0.002 else ""
        video_tags.append(
            f'          <video id="{c["id"]}" class="clip flow-vid" src="{html.escape(c["src"])}" '
            f'data-start="{c["start"]}" data-duration="{c["duration"]}" '
            f'data-media-start="{c["mediaStart"]}"{rate_attr} data-track-index="0" '
            f'playsinline {audio_attr}></video>'
        )

    audio_tags = []
    if incluir_audio_preview:
        for a in timeline["audios_preview"]:
            audio_tags.append(
                f'      <audio id="{a["id"]}" src="{html.escape(a["src"])}" '
                f'data-start="{a["start"]}" data-duration="{a["duration"]}" '
                f'data-track-index="5" data-volume="{a["volume"]}"></audio>'
            )

    overlay_tags = [render_overlay_v3(ov) for ov in timeline.get("overlays") or []]
    escena_tags = [render_escena_html(esc, fmt) for esc in timeline.get("escenas") or []]
    css_v3 = generar_css_v3(ancho, alto, fmt, acento, pos_sub)
    js_v3 = generar_js_v3()

    datos_js = json.dumps({
        "fps": fps,
        "ancho": ancho,
        "alto": alto,
        "duracion": timeline["duracion"],
        "acento": acento,
        "subtitulos": sub_on,
        "maxPalabras": max_pal,
        "clips": timeline["clips"],
        "escenas": timeline.get("escenas") or [],
        "transiciones": timeline["transiciones"],
        "golpes": timeline["golpes"],
        "sacudidas": timeline["sacudidas"],
        "placas": timeline["placas"],
        "overlays": timeline.get("overlays") or [],
        "palabras": palabras if sub_on else [],
    }, ensure_ascii=False)

    return f"""<!doctype html>
<html lang="es" data-resolution="{res_attr}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={ancho}, height={alto}" />
    <title>{html.escape(config.NOMBRE)} — Edición</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
{css_v3}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{timeline["duracion"]}" data-width="{ancho}" data-height="{alto}">
      <svg id="svgFiltros" width="0" height="0" style="position:absolute;pointer-events:none" aria-hidden="true">
        <defs>
          <filter id="whipBlur" x="-15%" y="0%" width="130%" height="100%" color-interpolation-filters="sRGB">
            <feGaussianBlur id="whipBlurNode" in="SourceGraphic" stdDeviation="0 0" edgeMode="duplicate" />
          </filter>
        </defs>
      </svg>
      <div id="camStage" data-layout-allow-overflow>
        <div id="camShake" data-layout-allow-overflow>
{chr(10).join(video_tags)}
        </div>
      </div>

      <div id="capaEscenas">
{chr(10).join(escena_tags)}
      </div>
      <div id="particulasBg"></div>

      <div id="capaVineta"></div>

      <div id="capaPlacas">
        <div id="placaTitular">
          <div id="titularBadge" class="titular-badge">ÚLTIMO MOMENTO</div>
          <div id="titularTexto" class="titular-caja"></div>
        </div>
        <div id="placaCartel"></div>
        <div id="placaCensura">#%&amp;@!</div>
      </div>

      <div id="capaOverlays">
{chr(10).join(overlay_tags)}
      </div>

      <div id="capaSubtitulos">
        <div id="subLinea"></div>
      </div>

      <div id="capaTransicion">
        <div id="luzWrap">
          <div id="luzWash"></div>
          <div id="luzCloudA" class="luz-cloud"></div>
          <div id="luzCloudB" class="luz-cloud"></div>
          <div id="luzPrism"></div>
        </div>
        <div id="hazOverlay">
          <div id="hazHalo"></div>
          <div id="hazLinea"></div>
        </div>
        <div id="streakOverlay"></div>
        <div id="flashOverlay"></div>
        <svg id="portalSvg" viewBox="0 0 {ancho} {alto}" preserveAspectRatio="none">
          <rect id="portalBg" width="{ancho}" height="{alto}" fill="#0a0614" opacity="0" />
          <g id="portalRings" transform="translate({ancho // 2} {alto // 2})">
            <path id="portalInfOuter"
              d="M0 0 C180 -220 460 -220 460 0 C460 220 180 220 0 0 C-180 -220 -460 -220 -460 0 C-460 220 -180 220 0 0 Z"
              fill="none" stroke="{acento}" stroke-width="64" stroke-linecap="round" />
            <path id="portalInfInner"
              d="M0 0 C180 -220 460 -220 460 0 C460 220 180 220 0 0 C-180 -220 -460 -220 -460 0 C-460 220 -180 220 0 0 Z"
              fill="none" stroke="#ffffff" stroke-width="20" stroke-linecap="round" />
          </g>
        </svg>
        <div id="glitchLayer"></div>
      </div>
{chr(10).join(audio_tags)}
    </div>

    <script>
      const CFG = {datos_js};
      const $ = (id) => document.getElementById(id);
      const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
      const rnd = (n, k = 0) => {{
        const s = Math.sin(n * 12.9898 + k * 78.233) * 43758.5453;
        return s - Math.floor(s);
      }};
{js_v3}
      // Pool fijo de barras para transición glitch (retrocompatibilidad)
      const glitchBars = [];
      const glitchEl = $("glitchLayer");
      const GLITCH_COLORS = ["#9b5cff", "#5ce1ff", "#ff2a6d", "#ffffff", "#0d0a12", "#ffe44d"];
      for (let i = 0; i < 9; i++) {{
        const b = document.createElement("div");
        b.className = "glitch-bar";
        glitchEl.appendChild(b);
        glitchBars.push(b);
      }}

      // Agrupa palabras en líneas cortas de 1..maxPalabras sin cortar palabras largas
      const gruposSub = [];
      if (CFG.subtitulos && CFG.palabras.length) {{
        let actual = [];
        let letras = 0;
        for (const p of CFG.palabras) {{
          const t = String(p.texto || "").trim();
          if (!t) continue;
          const saltoGrande = actual.length > 0 && (p.ini - actual[actual.length - 1].fin) > 0.36;
          const cambiaSeg = actual.length > 0 && p.segmento !== actual[actual.length - 1].segmento;
          if (actual.length >= CFG.maxPalabras || letras + t.length > 18 || saltoGrande || cambiaSeg) {{
            gruposSub.push(actual);
            actual = [];
            letras = 0;
          }}
          actual.push(p);
          letras += t.length + 1;
        }}
        if (actual.length) gruposSub.push(actual);
      }}

      let ultimoGrupoIdx = -1;
      let ultimaPalabraIdx = -1;

      function actualizarSubtitulos(t) {{
        if (!gruposSub.length) return;
        const cont = $("subLinea");
        // v6: mientras hay texto cinético en pantalla (escena `frases`), no se duplican subtítulos
        if ((CFG.escenas || []).some((e) => e.tipo === "frases" && !e.subtitulos && t >= e.start && t < e.start + e.duration)) {{
          if (ultimoGrupoIdx !== -1) {{ cont.innerHTML = ""; ultimoGrupoIdx = -1; ultimaPalabraIdx = -1; }}
          return;
        }}
        let gIdx = -1;
        let pActiva = -1;
        for (let gi = 0; gi < gruposSub.length; gi++) {{
          const g = gruposSub[gi];
          const ini = g[0].ini;
          const fin = g[g.length - 1].fin + 0.14;
          if (t >= ini && t <= fin) {{
            gIdx = gi;
            for (let pi = 0; pi < g.length; pi++) {{
              if (t >= g[pi].ini) pActiva = pi;
            }}
            break;
          }}
        }}
        if (gIdx === -1) {{
          if (ultimoGrupoIdx !== -1) {{
            cont.innerHTML = "";
            ultimoGrupoIdx = -1;
            ultimaPalabraIdx = -1;
          }}
          return;
        }}
        if (gIdx !== ultimoGrupoIdx || pActiva !== ultimaPalabraIdx) {{
          const g = gruposSub[gIdx];
          cont.innerHTML = g
            .map((p, i) => `<span class="sub-pal${{i === pActiva ? " activa" : ""}}">${{p.texto.replace(/</g, "&lt;")}}</span>`)
            .join("");
          ultimoGrupoIdx = gIdx;
          ultimaPalabraIdx = pActiva;
        }}
      }}

      function dibujar(t) {{
        const frame = Math.round(t * CFG.fps);

        // 0. Escenas gráficas HyperFrames v3 (tarjeta_3d, capitulo, diagrama_nodos, cta_repo)
        renderEscenas(t);

        // 1. Cámara sobre clips de Flow
        let escala = 1.0;
        let tx = 0;
        let ty = 0;
        let rot = 0;
        let refX = 0;
        let refY = 0;
        let camBlur = 0;
        let camBright = 1.0;

        for (const c of CFG.clips) {{
          if (t >= c.start && t < c.start + c.duration) {{
            const k = clamp((t - c.start) / Math.max(0.1, c.duration));
            escala *= 1.0 + (c.empuje || 0) * k;

            let refEsc = 1.0;
            let curX = 0;
            let curY = 0;
            for (const r of c.reencuadres || []) {{
              if (t < r.t) break;
              const objX = Math.abs(r.x) <= 1 ? r.x * CFG.ancho : r.x;
              const objY = Math.abs(r.y) <= 1 ? r.y * CFG.alto : r.y;
              if (r.dur > 0 && t < r.t + r.dur) {{
                const p = clamp((t - r.t) / r.dur);
                const ease = easeOutExpo(p);
                refEsc = refEsc + (r.escala - refEsc) * ease;
                curX = curX + (objX - curX) * ease;
                curY = curY + (objY - curY) * ease;
              }} else {{
                refEsc = r.escala;
                curX = objX;
                curY = objY;
              }}
            }}
            escala *= refEsc;
            refX = curX;
            refY = curY;
            break;
          }}
        }}

        for (const g of CFG.golpes) {{
          if (t >= g.t && t < g.t + g.dur) {{
            const k = (t - g.t) / g.dur;
            const pulso = k < 0.2 ? easeOutCubic(k / 0.2) : 1 - easeOutCubic((k - 0.2) / 0.8);
            escala *= 1.0 + (g.escala - 1.0) * pulso;
          }}
        }}

        const maxPanX = Math.max(0, (CFG.ancho * (escala - 1)) / 2);
        const maxPanY = Math.max(0, (CFG.alto * (escala - 1)) / 2);
        tx += clamp(refX, -maxPanX, maxPanX);
        ty += clamp(refY, -maxPanY, maxPanY);

        let shX = 0;
        let shY = 0;
        for (const sc of CFG.sacudidas) {{
          if (t >= sc.t && t < sc.t + sc.dur) {{
            const dec = 1 - (t - sc.t) / sc.dur;
            shX += (rnd(frame, 1) - 0.5) * 2 * sc.fuerza * dec;
            shY += (rnd(frame, 2) - 0.5) * 2 * sc.fuerza * dec;
          }}
        }}

        // 2. Transiciones ópticas v3 (`luz`, `foco`, `deslizar3d`, `haz`) + retrocompatibilidad v2
        let luzOp = 0;
        let luzProg = 0;
        let hazOp = 0;
        let hazProg = 0;
        let streakOp = 0;
        let streakProg = 0;
        let flashOp = 0;
        let portalOp = 0;
        let portalScale = 0.2;
        let portalRot = 0;
        let portalBgOp = 0;
        let glitchOp = 0;
        let whipBlurX = 0;

        for (const tr of CFG.transiciones) {{
          const dt = t - tr.t;
          if (tr.tipo === "luz" && Math.abs(dt) <= 0.28) {{
            // Barrido volumétrico prismático (en la paleta de la marca + blanco)
            const u = clamp((dt + 0.28) / 0.56);
            const env = Math.sin(u * Math.PI);
            const pico = Math.pow(env, 1.35);
            if (pico > luzOp) {{
              luzOp = pico;
              luzProg = u;
            }}
            camBright = Math.max(camBright, 1 + pico * 0.42);
            camBlur = Math.max(camBlur, pico * 5.5);
          }} else if (tr.tipo === "foco" && Math.abs(dt) <= 0.24) {{
            // Cambio de foco en profundidad (rack-focus óptico)
            const k = 1 - Math.abs(dt) / 0.24;
            const e = easeInOutCubic(k);
            camBlur = Math.max(camBlur, e * 22);
            escala *= dt < 0 ? (1 - e * 0.08) : (1 + e * 0.09);
          }} else if (tr.tipo === "deslizar3d" && Math.abs(dt) <= 0.22) {{
            const dir = tr.sentido === "der" ? 1 : -1;
            const u = clamp((dt + 0.22) / 0.44);
            const env = Math.sin(u * Math.PI);
            whipBlurX = Math.max(whipBlurX, Math.round(CFG.ancho * 0.036 * env));
            const shift = dt < 0 ? -easeInOutCubic(u * 2) * CFG.ancho * 0.16 : easeOutExpo(1 - (u - 0.5) * 2) * CFG.ancho * 0.16;
            tx += shift * dir;
            escala = Math.max(escala, 1 + (2.0 * (Math.abs(tx) + whipBlurX * 1.4)) / CFG.ancho);
            streakOp = Math.max(streakOp, env * 0.95);
            streakProg = u;
          }} else if (tr.tipo === "haz" && Math.abs(dt) <= 0.22) {{
            const u = clamp((dt + 0.22) / 0.44);
            const env = Math.sin(u * Math.PI);
            hazOp = Math.max(hazOp, env);
            hazProg = u;
            camBright = Math.max(camBright, 1 + env * 0.35);
          }} else if (tr.tipo === "destello" && Math.abs(dt) <= 0.16) {{
            flashOp = Math.max(flashOp, Math.pow(1 - Math.abs(dt) / 0.16, 1.4) * 0.88);
          }} else if (tr.tipo === "portal" && Math.abs(dt) <= 0.20) {{
            const k = 1 - Math.abs(dt) / 0.20;
            portalOp = Math.max(portalOp, clamp(k * 1.4));
            portalBgOp = Math.max(portalBgOp, k * 0.88);
            portalScale = 0.35 + k * 2.4;
            portalRot = dt * 240;
          }} else if (tr.tipo === "glitch" && Math.abs(dt) <= 0.14) {{
            glitchOp = 1;
            tx += (rnd(frame, 8) - 0.5) * 56;
          }} else if (tr.tipo === "barrido") {{
            const df = frame - Math.round(tr.t * CFG.fps);
            const radio = Math.max(2, Math.round(CFG.fps / 15));
            if (Math.abs(df) <= radio) {{
              const dir = tr.sentido === "der" ? 1 : -1;
              const env = 1 - Math.abs(df) / (radio + 0.5);
              const bPx = Math.round(CFG.ancho * 0.042 * env);
              const sPx = Math.round(CFG.ancho * 0.16 * env * (df < 0 ? -1 : 1)) * dir;
              whipBlurX = Math.max(whipBlurX, bPx);
              tx += sPx;
              escala = Math.max(escala, 1 + (2.1 * (Math.abs(tx) + bPx * 1.4)) / CFG.ancho);
            }}
          }}
        }}

        const camStageEl = $("camStage");
        const filtrosCam = [];
        if (whipBlurX > 0) {{
          $("whipBlurNode").setAttribute("stdDeviation", `${{whipBlurX}} 0`);
          filtrosCam.push("url(#whipBlur)");
        }}
        if (camBlur > 0.25) filtrosCam.push(`blur(${{camBlur.toFixed(1)}}px)`);
        if (camBright > 1.01) filtrosCam.push(`brightness(${{camBright.toFixed(2)}})`);
        const filtroFinal = filtrosCam.length ? filtrosCam.join(" ") : "none";
        if (camStageEl.style.filter !== filtroFinal) camStageEl.style.filter = filtroFinal;

        gsap.set("#camStage", {{ scale: escala, x: tx, y: ty, rotation: rot, transformOrigin: "50% 50%" }});
        gsap.set("#camShake", {{ x: shX, y: shY }});

        // Actualizar barrido volumétrico `luz`
        const luzEl = $("luzWrap");
        luzEl.style.opacity = luzOp.toFixed(3);
        if (luzOp > 0.005) {{
          const dx = (luzProg - 0.5) * CFG.ancho * 0.65;
          const dy = (luzProg - 0.5) * CFG.alto * 0.28;
          gsap.set("#luzCloudA", {{ x: dx, y: dy, scale: 0.9 + luzOp * 0.38 }});
          gsap.set("#luzCloudB", {{ x: -dx * 0.7, y: -dy * 0.6, scale: 0.85 + luzOp * 0.42 }});
          gsap.set("#luzPrism", {{ x: dx * 1.35, y: dy * 0.4, scaleY: 0.7 + luzOp * 0.9 }});
          $("luzWash").style.opacity = Math.pow(luzOp, 1.5).toFixed(3);
        }}

        // Haz horizontal anamórfico `haz`
        const hazEl = $("hazOverlay");
        hazEl.style.opacity = hazOp.toFixed(3);
        if (hazOp > 0.005) {{
          gsap.set("#hazLinea", {{ scaleX: 0.2 + hazProg * 1.15, scaleY: 0.5 + hazOp * 1.4 }});
          gsap.set("#hazHalo", {{ scale: 0.8 + hazOp * 0.45 }});
        }}

        // Estela diagonal `deslizar3d`
        const stEl = $("streakOverlay");
        stEl.style.opacity = streakOp.toFixed(3);
        if (streakOp > 0.005) {{
          const sx = (streakProg - 0.5) * CFG.ancho * 1.1;
          stEl.style.transform = `translate(${{sx.toFixed(0)}}px, ${{(-sx * 0.45).toFixed(0)}}px) rotate(-34deg)`;
        }}

        $("flashOverlay").style.opacity = flashOp;
        $("portalSvg").style.opacity = portalOp;
        $("portalBg").setAttribute("opacity", portalBgOp.toFixed(3));
        $("portalRings").setAttribute(
          "transform",
          `translate(${{CFG.ancho / 2}} ${{CFG.alto / 2}}) rotate(${{portalRot.toFixed(1)}}) scale(${{portalScale.toFixed(3)}})`
        );

        glitchEl.style.opacity = glitchOp;
        if (glitchOp > 0) {{
          glitchBars.forEach((b, i) => {{
            b.style.top = `${{rnd(frame, i + 10) * CFG.alto}}px`;
            b.style.height = `${{16 + rnd(frame, i + 20) * 90}}px`;
            b.style.background = GLITCH_COLORS[(frame + i) % GLITCH_COLORS.length];
            b.style.opacity = rnd(frame, i + 30) > 0.3 ? 0.82 : 0;
          }});
        }}

        // 3. Placas gráficas editoriales
        let showTit = null;
        let showCar = null;
        let showCen = null;
        for (const pl of CFG.placas) {{
          if (t >= pl.ini && t <= pl.fin) {{
            if (pl.tipo === "titular") showTit = pl;
            else if (pl.tipo === "censura") showCen = pl;
            else showCar = pl;
          }}
        }}

        const titEl = $("placaTitular");
        if (showTit) {{
          $("titularBadge").textContent = showTit.etiqueta || "ÚLTIMO MOMENTO";
          $("titularTexto").textContent = showTit.texto;
          const kIn = easeOutExpo(clamp((t - showTit.ini) / 0.24));
          titEl.style.opacity = kIn.toFixed(3);
          titEl.style.filter = (1 - kIn) * 10 > 0.2 ? `blur(${{((1 - kIn) * 10).toFixed(1)}}px)` : "none";
          gsap.set(titEl, {{ y: (1 - kIn) * -22, scale: 0.95 + 0.05 * kIn }});
        }} else {{
          titEl.style.opacity = 0;
        }}

        const carEl = $("placaCartel");
        if (showCar) {{
          carEl.textContent = showCar.texto;
          const kIn = easeOutExpo(clamp((t - showCar.ini) / 0.22));
          carEl.style.opacity = kIn.toFixed(3);
          carEl.style.filter = (1 - kIn) * 10 > 0.2 ? `blur(${{((1 - kIn) * 10).toFixed(1)}}px)` : "none";
          gsap.set(carEl, {{ scale: 0.92 + 0.08 * kIn }});
        }} else {{
          carEl.style.opacity = 0;
        }}

        const cenEl = $("placaCensura");
        if (showCen) {{
          cenEl.textContent = showCen.texto || "#%&@!";
          cenEl.style.opacity = 1;
          gsap.set(cenEl, {{ rotation: (rnd(frame, 91) - 0.5) * 4 }});
        }} else {{
          cenEl.style.opacity = 0;
        }}

        // 3b. Overlays en vidrio esmerilado con entrada blur-to-focus
        for (const ov of CFG.overlays || []) {{
          const el = $(ov.id);
          if (!el) continue;
          if (t >= ov.ini && t <= ov.fin) {{
            const kIn = easeOutExpo(clamp((t - ov.ini) / 0.28));
            const kOut = ov.fin - t < 0.18 ? easeOutCubic(clamp((ov.fin - t) / 0.18)) : 1;
            const op = Math.min(kIn, kOut);
            const bl = Math.max((1 - kIn) * 10, (1 - kOut) * 8);
            el.style.opacity = op.toFixed(3);
            el.style.filter = bl > 0.2 ? `blur(${{bl.toFixed(1)}}px)` : "none";
            gsap.set(el, {{ y: (1 - kIn) * -20, scale: 0.94 + 0.06 * kIn }});
          }} else {{
            el.style.opacity = 0;
          }}
        }}

        // 4. Subtítulos dinámicos palabra por palabra
        actualizarSubtitulos(t);
      }}

      const tl = gsap.timeline({{ paused: true }});
      const reloj = {{ t: 0 }};
      tl.to(reloj, {{ t: CFG.duracion, duration: CFG.duracion, ease: "none", onUpdate: () => dibujar(reloj.t) }}, 0);
      dibujar(0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""


def _escribir_proyecto(carpeta: Path, plan: dict, incluir_audio_preview: bool) -> tuple[Path, dict]:
    edicion_dir = carpeta / "edicion"
    edicion_dir.mkdir(parents=True, exist_ok=True)

    palabras_path = carpeta / "audio" / "palabras.json"
    palabras = json.loads(palabras_path.read_text(encoding="utf-8")) if palabras_path.is_file() else []

    timeline = _construir_timeline_clips(carpeta, plan, edicion_dir, palabras)

    # Copiar fuentes locales para cero dependencia externa
    fuentes_dst = edicion_dir / "fuentes"
    fuentes_dst.mkdir(parents=True, exist_ok=True)
    for f in PLANTILLA_FUENTES.glob("*.woff2"):
        _vincular_o_copiar(f, fuentes_dst / f.name)

    html_str = _generar_html(plan, timeline, palabras, incluir_audio_preview)
    (edicion_dir / "index.html").write_text(html_str, encoding="utf-8")

    pkg = {
        "name": f"video-{carpeta.name}",
        "private": True,
        "type": "module",
        "scripts": {
            "dev": f"npx --yes hyperframes@{HYPERFRAMES_VER} preview",
            "check": f"npx --yes hyperframes@{HYPERFRAMES_VER} check",
            "render": f"npx --yes hyperframes@{HYPERFRAMES_VER} render",
        },
    }
    (edicion_dir / "package.json").write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")
    (edicion_dir / "timeline-resuelto.json").write_text(
        json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return edicion_dir, timeline


def _correr_check(edicion_dir: Path) -> None:
    print("Validando composición con HyperFrames check...")
    r = subprocess.run(
        ["npx", "--yes", f"hyperframes@{HYPERFRAMES_VER}", "check", str(edicion_dir)],
        capture_output=True, text=True, timeout=180,
    )
    salida = (r.stdout or "").strip() or (r.stderr or "").strip()
    if r.returncode != 0:
        sys.exit(f"HyperFrames check falló:\n{salida[-2000:]}")
    print("  ✓ HyperFrames check en verde.")


def _correr_render(edicion_dir: Path, salida_mp4: Path, fps: int, trabajadores: int) -> None:
    salida_mp4.parent.mkdir(parents=True, exist_ok=True)
    print(f"Renderizando video con HyperFrames ({fps} fps · {trabajadores} workers)...")
    cmd = [
        "npx", "--yes", f"hyperframes@{HYPERFRAMES_VER}", "render", str(edicion_dir),
        "--fps", str(fps),
        "--workers", str(trabajadores),
        "--output", str(salida_mp4.resolve()),
    ]
    r = subprocess.run(cmd, timeout=900)
    if r.returncode != 0 or not salida_mp4.is_file():
        sys.exit(f"HyperFrames render falló (exit {r.returncode}).")
    print(f"  ✓ Video renderizado en {salida_mp4} ({_duracion(salida_mp4):.2f} s)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Compagina clips, imágenes y escenas con HyperFrames (transiciones, cámara, subtítulos y placas).")
    ap.add_argument("carpeta", type=Path, help="Carpeta del episodio (con plan-montaje.json)")
    ap.add_argument("--solo-armar", action="store_true", help="Solo genera <carpeta>/edicion/ + check (ideal para abrir en Studio)")
    ap.add_argument("--preview-audio", action="store_true", help="Incluye pistas de audio en la composición para escuchar en Studio")
    ap.add_argument("--workers", type=int, default=2, help="Workers de render en local (default: 2 para cuidar la memoria)")
    ap.add_argument("--todo", action="store_true", help="Renderiza video + corre mezcla_pro.py + hoja.py qa al final")
    args = ap.parse_args()

    plan_path = args.carpeta / "plan-montaje.json"
    if not plan_path.is_file():
        sys.exit(f"Falta {plan_path}. Corré antes `medir_clips.py {args.carpeta} --crear-plan`.")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    incluir_audio = args.preview_audio or args.solo_armar
    edicion_dir, timeline = _escribir_proyecto(args.carpeta, plan, incluir_audio)
    print(f"Proyecto HyperFrames armado en {edicion_dir} ({timeline['duracion']:.2f} s · {len(timeline['clips'])} clips)")

    _correr_check(edicion_dir)
    if args.solo_armar:
        print(f"Para abrir en Studio: npx hyperframes@{HYPERFRAMES_VER} preview {edicion_dir}")
        return

    # Para el render visual mudo, reescribimos sin audio si estaba en modo preview-audio
    if incluir_audio:
        edicion_dir, timeline = _escribir_proyecto(args.carpeta, plan, incluir_audio_preview=False)

    video_mudo = args.carpeta / "render" / "video-mudo.mp4"
    _correr_render(edicion_dir, video_mudo, int(plan.get("fps", 60)), args.workers)

    if args.todo:
        py = sys.executable
        subprocess.run([py, str(RAIZ / "herramientas" / "mezcla_pro.py"), str(args.carpeta)], check=True)
        salida_final = args.carpeta / "render" / "short-final.mp4"
        subprocess.run([py, str(RAIZ / "herramientas" / "hoja.py"), "qa", str(salida_final)], check=True)


if __name__ == "__main__":
    main()
