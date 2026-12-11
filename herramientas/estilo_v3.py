"""Sistema visual v3 («Nítido Editorial») del canal sobre HyperFrames.

Reemplaza el look cartoon plano anterior por un lenguaje unificado de alto contraste para
TODOS los videos del canal (noticias cartoon de Flow + demos de repositorios y apps):
- Tipografía editorial (Plus Jakarta Sans Regular / Bold Italic + JetBrains Mono).
- Escenas gráficas nativas en HyperFrames (`tarjeta_3d`, `capitulo`, `diagrama_nodos`, `cta_repo`).
- Transiciones ópticas determinísticas (`luz`, `foco`, `deslizar3d`, `haz`) + retrocompatibilidad v2.
- Overlays en vidrio esmerilado y subtítulos nítidos sin bordes gruesos.

Toda animación depende exclusivamente del parámetro `t` (sin `Math.random` ni transiciones CSS)
para que HyperFrames renderice cada cuadro en paralelo de forma 100 % determinística.
"""
from __future__ import annotations

import escena_frases
import html
import re
from pathlib import Path

import config

# Íconos vectoriales minimalistas (trazo 1.8px estilo Lucide/macOS) para diagramas de nodos
ICONOS_SVG: dict[str, str] = {
    "phone": '<rect x="6" y="2" width="12" height="20" rx="2.5"/><line x1="10" y1="18" x2="14" y2="18"/>',
    "server": '<rect x="3" y="4" width="18" height="7" rx="2"/><rect x="3" y="13" width="18" height="7" rx="2"/><circle cx="7" cy="7.5" r="1" fill="currentColor"/><circle cx="7" cy="16.5" r="1" fill="currentColor"/>',
    "home": '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/><path d="M9.5 21v-6h5v6"/>',
    "play": '<polygon points="6,4 20,12 6,20" fill="currentColor" stroke="none"/>',
    "photo": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="M21 16l-5-5-6 6-3-3-4 4"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "cloud": '<path d="M17.5 19H7a4.5 4.5 0 0 1-.4-9A6 6 0 0 1 18.2 8.6 3.8 3.8 0 0 1 17.5 19z"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "bolt": '<polygon points="13 2 4 14 11 14 10 22 20 10 13 10 13 2"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "spark": '<path d="M12 2l2.2 6.8L21 11l-6.8 2.2L12 20l-2.2-6.8L3 11l6.8-2.2z"/>',
    "mic": '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><line x1="12" y1="17" x2="12" y2="22"/>',
    "rocket": '<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z"/><path d="M12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/>',
    "infinity": '<path d="M12 12c2.2-3 4.8-3.5 6.8-2a3.6 3.6 0 0 1 0 4c-2 1.5-4.6 1-6.8-2-2.2-3-4.8-3.5-6.8-2a3.6 3.6 0 0 0 0 4c2 1.5 4.6 1 6.8-2z"/>',
}


def formatear_titulo_editorial(texto: str) -> str:
    """Convierte `*palabra*` en énfasis bold italic con glow suave."""
    partes = re.split(r"(\*[^*]+\*)", texto or "")
    out: list[str] = []
    for p in partes:
        if p.startswith("*") and p.endswith("*") and len(p) > 2:
            out.append(f'<em class="ed-em">{html.escape(p[1:-1])}</em>')
        else:
            out.append(html.escape(p))
    return "".join(out)


def _icono_svg(nombre: str, tam: int = 38) -> str:
    trazo = ICONOS_SVG.get((nombre or "spark").lower(), ICONOS_SVG["spark"])
    return (
        f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{trazo}</svg>'
    )


def render_overlay_v3(ov: dict) -> str:
    """Genera HTML de un overlay explicativo en vidrio esmerilado nítido."""
    tipo = ov["tipo"]
    acento = html.escape(ov["acento"])
    pos = html.escape(ov.get("posicion", "arriba"))
    etiqueta_html = (
        f'<div class="ov-etiqueta"><span class="ov-dot" style="background:{acento};box-shadow:0 0 14px {acento}"></span>'
        f'{html.escape(ov["etiqueta"])}</div>'
        if ov.get("etiqueta")
        else ""
    )
    titulo_html = f'<div class="ov-titulo">{formatear_titulo_editorial(ov["titulo"])}</div>' if ov.get("titulo") else ""

    if tipo in ("comparativa", "ecuacion"):
        simbolo = "VS" if tipo == "comparativa" else "×"
        clase_b = "ov-lado-alerta" if tipo == "comparativa" else "ov-lado-violeta"
        cuerpo = (
            f'<div class="ov-split">'
            f'  <div class="ov-lado ov-lado-cian">'
            f'    <div class="ov-lado-lbl">{html.escape(ov["lado_a_titulo"])}</div>'
            f'    <div class="ov-lado-val">{html.escape(ov["lado_a_valor"])}</div>'
            f'  </div>'
            f'  <div class="ov-sep">{simbolo}</div>'
            f'  <div class="ov-lado {clase_b}">'
            f'    <div class="ov-lado-lbl">{html.escape(ov["lado_b_titulo"])}</div>'
            f'    <div class="ov-lado-val">{html.escape(ov["lado_b_valor"])}</div>'
            f'  </div>'
            f'</div>'
        )
        pie = f'<div class="ov-res" style="border-color:{acento}">{html.escape(ov["valor"])}</div>' if ov.get("valor") else ""
        sub = f'<div class="ov-sub">{html.escape(ov["subvalor"])}</div>' if ov.get("subvalor") else ""
        contenido = f"{etiqueta_html}{titulo_html}{cuerpo}{pie}{sub}"
    else:
        val_html = f'<div class="ov-valor">{formatear_titulo_editorial(ov["valor"])}</div>' if ov.get("valor") else ""
        sub_html = f'<div class="ov-sub">{html.escape(ov["subvalor"])}</div>' if ov.get("subvalor") else ""
        contenido = f"{etiqueta_html}{titulo_html}{val_html}{sub_html}"

    return (
        f'        <div id="{html.escape(ov["id"])}" class="ov-item ov-pos-{pos}" style="--ov-acento:{acento}">\n'
        f'          <div class="ov-card">{contenido}</div>\n'
        f'        </div>'
    )


def render_escena_html(esc: dict, fmt: str) -> str:
    """Genera el marcado HTML de una escena gráfica nativa HyperFrames (`tarjeta_3d`, `capitulo`, `diagrama_nodos`, `cta_repo`)."""
    eid = html.escape(esc["id"])
    tipo = esc["tipo"]
    acento = html.escape(esc.get("acento") or config.ACENTO)
    es_vert = fmt != "16x9"

    if tipo == "frases":
        return escena_frases.render_html(esc, fmt)

    if tipo == "tarjeta_3d":
        tarjetas = esc.get("tarjetas") or [esc]
        cards_html: list[str] = []
        for idx, tcard in enumerate(tarjetas):
            cid = f"{eid}-card-{idx}"
            src = html.escape(tcard.get("imagen_rel") or "")
            etiqueta = html.escape(tcard.get("etiqueta") or "")
            titulo_html = formatear_titulo_editorial(tcard.get("titulo") or "")
            subtitulo = html.escape(tcard.get("subtitulo") or "")
            orientacion = str(tcard.get("orientacion") or "auto").lower()
            clase_marco = "t3d-marco-phone" if orientacion == "vertical" else "t3d-marco-screen"

            censuras_html: list[str] = []
            for cz in tcard.get("censurar") or []:
                cx = float(cz.get("x", 0))
                cy = float(cz.get("y", 0))
                cw = float(cz.get("w", 20))
                ch = float(cz.get("h", 8))
                lbl = html.escape(str(cz.get("etiqueta") or ""))
                lbl_tag = f'<span class="censura-lbl" data-layout-ignore>{lbl}</span>' if lbl else ""
                censuras_html.append(
                    f'<div class="censura-pill" style="left:{cx:.2f}%;top:{cy:.2f}%;width:{cw:.2f}%;height:{ch:.2f}%">{lbl_tag}</div>'
                )

            cards_html.append(
                f'          <div id="{cid}" class="t3d-slide">\n'
                f'            <div class="t3d-stage">\n'
                f'              <div class="t3d-bezel {clase_marco}">\n'
                f'                <span class="hud-corner hc-tl"></span><span class="hud-corner hc-tr"></span>\n'
                f'                <span class="hud-corner hc-bl"></span><span class="hud-corner hc-br"></span>\n'
                f'                <div class="t3d-viewport">\n'
                f'                  <div class="t3d-media-wrap">\n'
                f'                    <img class="t3d-img" src="{src}" alt="" />\n'
                f'                    {"".join(censuras_html)}\n'
                f'                  </div>\n'
                f'                </div>\n'
                f'              </div>\n'
                f'            </div>\n'
                f'            <div class="t3d-caption">\n'
                f'              <div class="ed-eyebrow">{etiqueta}</div>\n'
                f'              <div class="ed-title">{titulo_html}</div>\n'
                f'              {f"<div class=ed-sub>{subtitulo}</div>" if subtitulo else ""}\n'
                f'            </div>\n'
                f'          </div>'
            )
        return (
            f'      <div id="{eid}" class="escena-capa esc-tarjeta3d" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="t3d-streak"></div>\n'
            f'{chr(10).join(cards_html)}\n'
            f'      </div>'
        )

    if tipo == "capitulo":
        num = str(esc.get("numero") or "1")
        numeros = [str(x) for x in (esc.get("numeros") or ["5", "6", num, "2", "3"])]
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        etiqueta = html.escape(esc.get("etiqueta") or "")
        pills = []
        for idx, n in enumerate(numeros):
            activo = " cap-tile-active" if n == num else ""
            pills.append(f'<div class="cap-tile{activo}" data-idx="{idx}">{html.escape(n)}</div>')
        return (
            f'      <div id="{eid}" class="escena-capa esc-capitulo" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="cap-carousel">{"".join(pills)}</div>\n'
            f'        <div class="cap-beam-wrap"><div class="cap-beam-halo"></div><div class="cap-beam-core"></div></div>\n'
            f'        <div class="cap-hero">\n'
            f'          <div class="cap-big-num">{html.escape(num)}</div>\n'
            f'          {f"<div class=ed-eyebrow>{etiqueta}</div>" if etiqueta else ""}\n'
            f'          <div class="cap-hero-title">{titulo_html}</div>\n'
            f'        </div>\n'
            f'      </div>'
        )

    if tipo == "diagrama_nodos":
        etiqueta = html.escape(esc.get("etiqueta") or "")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        icono_centro = str(esc.get("icono_centro") or "phone")
        centro_lbl = html.escape(esc.get("centro_titulo") or "")
        nodos = esc.get("nodos") or []
        n_count = max(1, len(nodos))
        # Coordenadas SVG determinísticas para ramas curvas desde el nodo central hacia las teclas
        svg_w = 960 if es_vert else 1400
        svg_h = 300 if es_vert else 240
        cx0 = svg_w / 2.0
        cables_svg: list[str] = []
        pulsos_svg: list[str] = []
        nodos_html: list[str] = []

        for i, nd in enumerate(nodos):
            frac = 0.5 if n_count == 1 else i / (n_count - 1)
            margen = 0.12 if es_vert else 0.10
            tx = svg_w * (margen + frac * (1.0 - 2 * margen))
            d_path = f"M {cx0:.1f} 12 C {cx0:.1f} {svg_h * 0.56:.1f}, {tx:.1f} {svg_h * 0.34:.1f}, {tx:.1f} {svg_h - 10:.1f}"
            cables_svg.append(f'<path class="nodo-cable" data-i="{i}" d="{d_path}" />')
            pulsos_svg.append(f'<path class="nodo-pulso" data-i="{i}" d="{d_path}" />')
            lbl = html.escape(str(nd.get("titulo") or ""))
            sub = html.escape(str(nd.get("sub") or ""))
            ico = _icono_svg(str(nd.get("icono") or "spark"), 42 if es_vert else 40)
            nodos_html.append(
                f'            <div class="mac-tile-wrap" data-i="{i}">\n'
                f'              <div class="mac-tile">{ico}</div>\n'
                f'              <div class="mac-tile-lbl">{lbl}</div>\n'
                f'              {f"<div class=mac-tile-sub>{sub}</div>" if sub else ""}\n'
                f'            </div>'
            )

        linea_tiempo = esc.get("linea_tiempo")
        tl_html = ""
        if isinstance(linea_tiempo, dict):
            hitos = linea_tiempo.get("hitos") or []
            et_tl = html.escape(str(linea_tiempo.get("etiqueta") or ""))
            puntos = "".join(
                f'<div class="tl-hito"><span class="tl-dot"></span><span class="tl-lbl">{html.escape(str(h))}</span></div>'
                for h in hitos
            )
            tl_html = (
                f'        <div class="esc-timeline">\n'
                f'          <div class="tl-head">{et_tl}</div>\n'
                f'          <div class="tl-rail"><div class="tl-rail-fill"></div><div class="tl-orb"></div></div>\n'
                f'          <div class="tl-hitos">{puntos}</div>\n'
                f'        </div>'
            )

        return (
            f'      <div id="{eid}" class="escena-capa esc-diagrama" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="diag-wrap">\n'
            f'          <div class="diag-header">\n'
            f'            {f"<div class=ed-eyebrow>{etiqueta}</div>" if etiqueta else ""}\n'
            f'            <div class="ed-title">{titulo_html}</div>\n'
            f'          </div>\n'
            f'          <div class="diag-hub">\n'
            f'            <div class="mac-tile mac-tile-hub">{f"<img class=hub-logo-img src={html.escape(esc[chr(105)+chr(99)+chr(111)+chr(110)+chr(111)+chr(95)+chr(105)+chr(109)+chr(97)+chr(103)+chr(101)+chr(110)+chr(95)+chr(114)+chr(101)+chr(108)])} alt= />" if esc.get("icono_imagen_rel") else _icono_svg(icono_centro, 58)}</div>\n'
            f'            {f"<div class=hub-lbl>{centro_lbl}</div>" if centro_lbl else ""}\n'
            f'          </div>\n'
            f'          <svg class="diag-cables" viewBox="0 0 {svg_w} {svg_h}" preserveAspectRatio="none">\n'
            f'            {"".join(cables_svg)}\n'
            f'            {"".join(pulsos_svg)}\n'
            f'          </svg>\n'
            f'          <div class="diag-nodos">{"".join(nodos_html)}</div>\n'
            f'        </div>\n'
            f'{tl_html}\n'
            f'      </div>'
        )

    if tipo == "imagen_full":
        src = html.escape(esc.get("imagen_rel") or "")
        etiqueta = html.escape(esc.get("etiqueta") or "")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        subtitulo = html.escape(esc.get("subtitulo") or "")
        pos_cap = str(esc.get("posicion_texto") or "arriba").lower()
        cap_html = ""
        if etiqueta or titulo_html or subtitulo:
            cap_html = (
                f'        <div class="imgfull-cap imgfull-pos-{html.escape(pos_cap)}">\n'
                f'          {f"<div class=ed-eyebrow>{etiqueta}</div>" if etiqueta else ""}\n'
                f'          {f"<div class=ed-title>{titulo_html}</div>" if titulo_html else ""}\n'
                f'          {f"<div class=ed-sub>{subtitulo}</div>" if subtitulo else ""}\n'
                f'        </div>\n'
            )
        pilares_raw = esc.get("pilares") or []
        pilares_html = ""
        if pilares_raw:
            items_p = []
            for idx_p, pil in enumerate(pilares_raw):
                pk = html.escape(str(pil.get("clave") or f"0{idx_p + 1}"))
                pt = formatear_titulo_editorial(str(pil.get("titulo") or ""))
                pd = html.escape(str(pil.get("desc") or ""))
                items_p.append(
                    f'          <div class="imgfull-pilar" data-i="{idx_p}">\n'
                    f'            <div class="imgfull-pilar-key">{pk}</div>\n'
                    f'            <div class="imgfull-pilar-txt">\n'
                    f'              <div class="imgfull-pilar-tit">{pt}</div>\n'
                    f'              {f"<div class=imgfull-pilar-desc>{pd}</div>" if pd else ""}\n'
                    f'            </div>\n'
                    f'          </div>'
                )
            pilares_html = f'        <div class="imgfull-pilares">\n{chr(10).join(items_p)}\n        </div>\n'
        return (
            f'      <div id="{eid}" class="escena-capa esc-imgfull" style="--esc-acento:{acento}">\n'
            f'        <div class="imgfull-wrap"><img class="imgfull-img" src="{src}" alt="" /></div>\n'
            f'        <div class="imgfull-scrim"></div>\n'
            f'{cap_html}'
            f'{pilares_html}'
            f'      </div>'
        )

    if tipo == "marca_hero":
        fondo_rel = html.escape(esc.get("fondo_imagen_rel") or "")
        halo_rel = html.escape(esc.get("halo_imagen_rel") or "")
        logo_rel = html.escape(esc.get("logo_imagen_rel") or "")
        etiqueta = html.escape(esc.get("etiqueta") or "")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        subtitulo = html.escape(esc.get("subtitulo") or "")
        pildoras = esc.get("pildoras") or []
        pils_html = "".join(
            f'<span class="mh-pill" data-i="{idx_p}">{html.escape(str(p))}</span>'
            for idx_p, p in enumerate(pildoras)
        )
        return (
            f'      <div id="{eid}" class="escena-capa esc-marcahero" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="mh-beam-top"></div>\n'
            f'        {f"<div class=mh-planet-wrap><img class=mh-planet src={fondo_rel} alt= /></div>" if fondo_rel else ""}\n'
            f'        <div class="mh-flare"><div class="cap-beam-halo"></div><div class="cap-beam-core"></div></div>\n'
            f'        <div class="mh-stage">\n'
            f'          <div class="mh-emblem">\n'
            f'            {f"<img class=mh-halo src={halo_rel} alt= />" if halo_rel else ""}\n'
            f'            <div class="mh-core-disc"></div>\n'
            f'            {f"<img class=mh-logo src={logo_rel} alt= />" if logo_rel else ""}\n'
            f'          </div>\n'
            f'          <div class="mh-copy">\n'
            f'            {f"<div class=ed-eyebrow>{etiqueta}</div>" if etiqueta else ""}\n'
            f'            {f"<div class=mh-title>{titulo_html}</div>" if titulo_html else ""}\n'
            f'            {f"<div class=ed-sub>{subtitulo}</div>" if subtitulo else ""}\n'
            f'            {f"<div class=mh-pills>{pils_html}</div>" if pils_html else ""}\n'
            f'          </div>\n'
            f'        </div>\n'
            f'      </div>'
        )

    if tipo == "cta_repo":
        etiqueta = html.escape(esc.get("etiqueta") or "ACCESO DIRECTO")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "Comentá para recibir el *repositorio*")
        palabra = html.escape(esc.get("palabra") or "REPO")
        sub = html.escape(esc.get("subtitulo") or "Te mando el link y la guía al instante")
        return (
            f'      <div id="{eid}" class="escena-capa esc-cta" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="cta-box">\n'
            f'          <div class="ed-eyebrow">{etiqueta}</div>\n'
            f'          <div class="ed-title">{titulo_html}</div>\n'
            f'          <div class="cta-pill">\n'
            f'            <span class="cta-shimmer"></span>\n'
            f'            <span class="cta-prompt">&gt;_</span>\n'
            f'            <span class="cta-word">{palabra}</span>\n'
            f'          </div>\n'
            f'          <div class="ed-sub">{sub}</div>\n'
            f'        </div>\n'
            f'      </div>'
        )

    if tipo == "comparativa":
        etiqueta = html.escape(esc.get("etiqueta") or "COMPARATIVA")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        izq = esc.get("izquierda") or {}
        der = esc.get("derecha") or {}
        def _col_html(col: dict, lado: str, defecto_color: str) -> str:
            c_col = html.escape(col.get("color") or defecto_color)
            badge = html.escape(col.get("badge") or "")
            tit = html.escape(col.get("titulo") or "")
            items = "".join(
                f'<li class="cmp-item" data-i="{idx_i}"><span class="cmp-dot"></span><span>{html.escape(str(it))}</span></li>'
                for idx_i, it in enumerate(col.get("puntos") or [])
            )
            return (
                f'<div class="cmp-card cmp-{lado}" style="--cmp-c:{c_col}">'
                f'  {f"<div class=cmp-badge>{badge}</div>" if badge else ""}'
                f'  <div class="cmp-tit">{tit}</div>'
                f'  <ul class="cmp-list">{items}</ul>'
                f'</div>'
            )
        return (
            f'      <div id="{eid}" class="escena-capa esc-cmp" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="cmp-stage">\n'
            f'          <div class="ed-eyebrow">{etiqueta}</div>\n'
            f'          <div class="ed-title">{titulo_html}</div>\n'
            f'          <div class="cmp-cols">\n'
            f'            {_col_html(izq, "izq", "#f59e0b")}\n'
            f'            <div class="cmp-vs">VS</div>\n'
            f'            {_col_html(der, "der", acento)}\n'
            f'          </div>\n'
            f'        </div>\n'
            f'      </div>'
        )

    if tipo == "metrica_hero":
        etiqueta = html.escape(esc.get("etiqueta") or "DATO CLAVE")
        prefijo = html.escape(esc.get("prefijo") or "")
        val_raw = esc.get("valor")
        valor = html.escape("90" if val_raw is None else str(val_raw))
        sufijo = html.escape(esc.get("sufijo") or "%")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        subtitulo = html.escape(esc.get("subtitulo") or "")
        fuente = html.escape(esc.get("fuente") or "")
        barra = esc.get("barra_pct")
        barra_html = (
            f'<div class="met-bar-wrap"><div class="met-bar-track"><div class="met-bar-fill" data-pct="{int(barra)}"></div></div></div>'
            if barra is not None else ""
        )
        return (
            f'      <div id="{eid}" class="escena-capa esc-met" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="met-stage">\n'
            f'          <div class="ed-eyebrow">{etiqueta}</div>\n'
            f'          <div class="met-num" data-prefijo="{prefijo}" data-valor="{valor}" data-sufijo="{sufijo}">{prefijo}{valor}{sufijo}</div>\n'
            f'          {barra_html}\n'
            f'          <div class="ed-title">{titulo_html}</div>\n'
            f'          {f"<div class=ed-sub>{subtitulo}</div>" if subtitulo else ""}\n'
            f'          {f"<div class=met-src>{fuente}</div>" if fuente else ""}\n'
            f'        </div>\n'
            f'      </div>'
        )

    if tipo == "codigo_terminal":
        etiqueta = html.escape(esc.get("etiqueta") or "EN VIVO")
        titulo_html = formatear_titulo_editorial(esc.get("titulo") or "")
        archivo = html.escape(esc.get("archivo") or "request.json")
        lineas = esc.get("lineas") or []
        lineas_html = "".join(
            f'<div class="term-line" data-i="{idx_l}"><span class="term-ln">{idx_l + 1:02d}</span><span class="term-code">{html.escape(str(ln))}</span></div>'
            for idx_l, ln in enumerate(lineas)
        )
        pie = html.escape(esc.get("subtitulo") or "")
        return (
            f'      <div id="{eid}" class="escena-capa esc-term" style="--esc-acento:{acento}">\n'
            f'        <div class="esc-bg"><div class="esc-grid"></div><div class="esc-glow"></div></div>\n'
            f'        <div class="term-stage">\n'
            f'          <div class="ed-eyebrow">{etiqueta}</div>\n'
            f'          <div class="ed-title">{titulo_html}</div>\n'
            f'          <div class="term-win">\n'
            f'            <div class="term-top"><span class="term-dot r"></span><span class="term-dot y"></span><span class="term-dot g"></span><span class="term-file">{archivo}</span></div>\n'
            f'            <div class="term-body">{lineas_html}</div>\n'
            f'          </div>\n'
            f'          {f"<div class=ed-sub>{pie}</div>" if pie else ""}\n'
            f'        </div>\n'
            f'      </div>'
        )

    return ""


def generar_css_v3(ancho: int, alto: int, fmt: str, acento: str, pos_sub: float) -> str:
    """CSS del motor v3 + escena `frases` (v6)."""
    return _generar_css_v3_base(ancho, alto, fmt, acento, pos_sub) + escena_frases.css(fmt)


def _generar_css_v3_base(ancho: int, alto: int, fmt: str, acento: str, pos_sub: float) -> str:
    """Devuelve el bloque CSS completo del motor v3 (tipografía editorial, vidrio 3D, transiciones y subtítulos)."""
    es_vert = fmt != "16x9"
    sub_px = 64 if es_vert else 52
    title_px = 68 if es_vert else 64
    eyebrow_px = 28 if es_vert else 22
    sub_top = int(alto * pos_sub)

    return f"""      @font-face {{
        font-family: "Jakarta";
        src: url("fuentes/jakarta-400.woff2") format("woff2");
        font-weight: 400;
        font-style: normal;
        font-display: block;
      }}
      @font-face {{
        font-family: "Jakarta";
        src: url("fuentes/jakarta-600.woff2") format("woff2");
        font-weight: 600;
        font-style: normal;
        font-display: block;
      }}
      @font-face {{
        font-family: "Jakarta";
        src: url("fuentes/jakarta-800.woff2") format("woff2");
        font-weight: 800;
        font-style: normal;
        font-display: block;
      }}
      @font-face {{
        font-family: "Jakarta";
        src: url("fuentes/jakarta-800-italic.woff2") format("woff2");
        font-weight: 800;
        font-style: italic;
        font-display: block;
      }}
      @font-face {{
        font-family: "JetMono";
        src: url("fuentes/jetbrains-500.woff2") format("woff2");
        font-weight: 500;
        font-style: normal;
        font-display: block;
      }}
      :root {{
        --acento: {acento};
        --acento-suave: #c4a1ff;
        --cian: #5ce1ff;
        --carbon: #05060c;
        --tinta: #090810;
      }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        width: {ancho}px;
        height: {alto}px;
        overflow: hidden;
        background: var(--carbon);
        font-family: "Jakarta", -apple-system, sans-serif;
        -webkit-font-smoothing: antialiased;
        text-rendering: geometricPrecision;
      }}
      #root {{
        position: relative;
        width: 100%;
        height: 100%;
        overflow: hidden;
        background: var(--carbon);
      }}
      #camStage, #camShake {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        will-change: transform, filter;
      }}
      .flow-vid {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }}

      /* === CAPA DE ESCENAS GRÁFICAS HYPERFRAMES v3 === */
      #capaEscenas {{
        position: absolute;
        inset: 0;
        z-index: 14;
        pointer-events: none;
        overflow: hidden;
      }}
      .escena-capa {{
        position: absolute;
        inset: 0;
        display: none;
        opacity: 0;
        overflow: hidden;
        will-change: transform, opacity, filter;
      }}
      .esc-bg {{
        position: absolute;
        inset: 0;
        background:
          radial-gradient(ellipse 90% 65% at 50% 36%, rgba(155, 92, 255, 0.22) 0%, rgba(28, 18, 56, 0.55) 45%, #05060c 100%),
          linear-gradient(180deg, #070812 0%, #05060c 100%);
      }}
      .esc-grid {{
        position: absolute;
        inset: -40px;
        background-image: radial-gradient(rgba(215, 200, 255, 0.17) 1.3px, transparent 1.3px);
        background-size: 36px 36px;
        mask-image: radial-gradient(ellipse 82% 72% at 50% 48%, rgba(0,0,0,0.85) 20%, transparent 100%);
        -webkit-mask-image: radial-gradient(ellipse 82% 72% at 50% 48%, rgba(0,0,0,0.85) 20%, transparent 100%);
      }}
      .esc-glow {{
        position: absolute;
        width: {920 if es_vert else 1180}px;
        height: {760 if es_vert else 720}px;
        left: 50%;
        top: 42%;
        transform: translate(-50%, -50%);
        background: radial-gradient(circle, rgba(155, 92, 255, 0.26) 0%, rgba(92, 225, 255, 0.08) 42%, transparent 72%);
        filter: blur(42px);
      }}
      #particulasBg {{
        position: absolute;
        inset: 0;
        z-index: 15;
        pointer-events: none;
        opacity: 0;
      }}
      .bokeh-dot {{
        position: absolute;
        border-radius: 999px;
        background: rgba(216, 202, 255, 0.55);
      }}

      /* === TIPOGRAFÍA EDITORIAL (adaptada al canal) === */
      .ed-eyebrow {{
        font-family: "JetMono", monospace;
        font-size: {eyebrow_px}px;
        letter-spacing: 0.28em;
        text-transform: uppercase;
        color: rgba(216, 204, 255, 0.78);
        text-align: center;
      }}
      .ed-title {{
        font-family: "Jakarta", sans-serif;
        font-weight: 400;
        font-size: {title_px}px;
        line-height: 1.08;
        letter-spacing: -0.025em;
        color: #f8f7ff;
        text-align: center;
      }}
      .ed-em {{
        font-weight: 800;
        font-style: italic;
        background: linear-gradient(135deg, #ffffff 0%, #c8a2ff 52%, #7ae7ff 100%);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
        filter: drop-shadow(0 0 22px rgba(155, 92, 255, 0.45));
        padding-right: 6px;
      }}
      .ed-sub {{
        font-family: "Jakarta", sans-serif;
        font-weight: 400;
        font-size: {30 if es_vert else 28}px;
        line-height: 1.3;
        color: rgba(214, 216, 232, 0.78);
        text-align: center;
        max-width: {880 if es_vert else 1100}px;
      }}

      /* === ESCENA: TARJETA 3D EN MARCO VIDRIADO === */
      .t3d-slide {{
        position: absolute;
        inset: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: {38 if es_vert else 22}px;
        padding: {160 if es_vert else 46}px {56 if es_vert else 120}px {470 if es_vert else 185}px;
        opacity: 0;
        will-change: transform, opacity, filter;
      }}
      .t3d-stage {{
        perspective: 1600px;
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;
      }}
      .t3d-bezel {{
        position: relative;
        padding: 12px;
        border-radius: 28px;
        background: linear-gradient(145deg, rgba(176, 130, 255, 0.58) 0%, rgba(155, 92, 255, 0.24) 45%, rgba(92, 225, 255, 0.36) 100%);
        box-shadow:
          0 36px 90px rgba(0, 0, 0, 0.72),
          0 0 65px rgba(155, 92, 255, 0.32),
          inset 0 1px 0 rgba(255, 255, 255, 0.55);
        transform-style: preserve-3d;
        will-change: transform;
      }}
      .t3d-marco-screen {{
        width: {940 if es_vert else 960}px;
        aspect-ratio: 16 / 10;
      }}
      .t3d-marco-phone {{
        width: {390 if es_vert else 320}px;
        aspect-ratio: 9 / 19.5;
        border-radius: 40px;
      }}
      .t3d-marco-phone .t3d-viewport {{ border-radius: 34px; }}
      .hud-corner {{
        position: absolute;
        width: 28px;
        height: 28px;
        border-color: rgba(255, 255, 255, 0.85);
        border-style: solid;
        border-width: 0;
        pointer-events: none;
        z-index: 4;
      }}
      .hc-tl {{ top: -7px; left: -7px; border-top-width: 2.5px; border-left-width: 2.5px; border-top-left-radius: 14px; }}
      .hc-tr {{ top: -7px; right: -7px; border-top-width: 2.5px; border-right-width: 2.5px; border-top-right-radius: 14px; }}
      .hc-bl {{ bottom: -7px; left: -7px; border-bottom-width: 2.5px; border-left-width: 2.5px; border-bottom-left-radius: 14px; }}
      .hc-br {{ bottom: -7px; right: -7px; border-bottom-width: 2.5px; border-right-width: 2.5px; border-bottom-right-radius: 14px; }}
      .t3d-viewport {{
        position: relative;
        width: 100%;
        height: 100%;
        border-radius: 18px;
        overflow: hidden;
        background: #0b0d14;
      }}
      .t3d-media-wrap {{
        position: relative;
        width: 100%;
        height: 100%;
        transform-origin: center center;
        will-change: transform;
      }}
      .t3d-img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }}
      .censura-pill {{
        position: absolute;
        border-radius: 10px;
        background: rgba(15, 11, 28, 0.56);
        backdrop-filter: blur(18px) saturate(140%);
        -webkit-backdrop-filter: blur(18px) saturate(140%);
        border: 1.5px solid rgba(196, 161, 255, 0.55);
        box-shadow: 0 0 24px rgba(155, 92, 255, 0.4);
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
      }}
      .censura-lbl {{
        font-family: "JetMono", monospace;
        font-size: 16px;
        letter-spacing: 0.14em;
        color: #f3ecff;
        text-transform: uppercase;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.85);
      }}
      .t3d-caption {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 16px;
        will-change: transform, opacity, filter;
      }}
      .t3d-streak {{
        position: absolute;
        left: -20%;
        top: 50%;
        width: 140%;
        height: 3px;
        background: linear-gradient(90deg, transparent 0%, rgba(155, 92, 255, 0.7) 40%, #ffffff 68%, transparent 100%);
        box-shadow: 0 0 24px 6px rgba(155, 92, 255, 0.65);
        transform: rotate(-34deg);
        opacity: 0;
        z-index: 8;
      }}

      /* === ESCENA: CAPÍTULO CON CARRUSEL + HAZ HORIZONTAL === */
      .cap-carousel {{
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: {34 if es_vert else 46}px;
        will-change: transform, opacity;
      }}
      .cap-tile {{
        width: {104 if es_vert else 112}px;
        height: {104 if es_vert else 112}px;
        border-radius: 22px;
        background: linear-gradient(180deg, rgba(28, 26, 46, 0.88) 0%, rgba(12, 12, 22, 0.96) 100%);
        border: 1.5px solid rgba(180, 155, 255, 0.24);
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-style: italic;
        font-size: {50 if es_vert else 54}px;
        color: rgba(235, 230, 255, 0.72);
        box-shadow: 0 18px 40px rgba(0, 0, 0, 0.6);
      }}
      .cap-tile-active {{
        border-color: rgba(196, 161, 255, 0.88);
        color: #ffffff;
        box-shadow: 0 0 42px rgba(155, 92, 255, 0.62), inset 0 1px 0 rgba(255, 255, 255, 0.45);
      }}
      .cap-beam-wrap {{
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        opacity: 0;
        z-index: 6;
      }}
      .cap-beam-halo {{
        position: absolute;
        width: 120%;
        height: 220px;
        background: radial-gradient(ellipse 65% 50% at 50% 50%, rgba(178, 128, 255, 0.75) 0%, rgba(92, 225, 255, 0.35) 35%, transparent 72%);
        filter: blur(36px);
      }}
      .cap-beam-core {{
        position: absolute;
        width: 130%;
        height: 7px;
        background: linear-gradient(90deg, transparent 0%, #c8a2ff 14%, #ffffff 50%, #c8a2ff 86%, transparent 100%);
        filter: drop-shadow(0 0 18px rgba(155, 92, 255, 0.95)) drop-shadow(0 0 8px #ffffff);
      }}
      .cap-hero {{
        position: absolute;
        inset: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 18px;
        opacity: 0;
        z-index: 5;
      }}
      .cap-big-num {{
        position: absolute;
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-style: italic;
        font-size: {340 if es_vert else 360}px;
        line-height: 1;
        background: linear-gradient(180deg, rgba(196, 161, 255, 0.52) 0%, rgba(92, 225, 255, 0.14) 100%);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
        filter: drop-shadow(0 0 42px rgba(155, 92, 255, 0.38));
      }}
      .cap-hero-title {{
        position: relative;
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-style: italic;
        font-size: {76 if es_vert else 74}px;
        letter-spacing: -0.02em;
        color: #ffffff;
        text-align: center;
        padding: 0 64px;
        text-shadow: 0 8px 34px rgba(0, 0, 0, 0.85), 0 0 28px rgba(155, 92, 255, 0.45);
      }}

      /* === ESCENA: DIAGRAMA DE NODOS ESTILO TECLA MACOS === */
      .diag-wrap {{
        position: absolute;
        inset: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: flex-start;
        padding: {230 if es_vert else 46}px {48 if es_vert else 120}px {540 if es_vert else 240}px;
      }}
      .diag-header {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: {14 if es_vert else 10}px;
        margin-bottom: {48 if es_vert else 20}px;
        will-change: transform, opacity, filter;
      }}
      .diag-hub {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: {14 if es_vert else 10}px;
        z-index: 3;
        will-change: transform, opacity, filter;
      }}
      .mac-tile {{
        width: {116 if es_vert else 96}px;
        height: {116 if es_vert else 96}px;
        border-radius: 26px;
        background: linear-gradient(180deg, #1b1a29 0%, #0d0d16 100%);
        border: 1.5px solid rgba(255, 255, 255, 0.16);
        box-shadow:
          0 22px 44px rgba(0, 0, 0, 0.72),
          inset 0 1.5px 0 rgba(255, 255, 255, 0.28),
          inset 0 -10px 20px rgba(0, 0, 0, 0.45);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #f6f4ff;
      }}
      .mac-tile-hub {{
        width: {152 if es_vert else 120}px;
        height: {152 if es_vert else 120}px;
        border-radius: 34px;
        border-color: rgba(196, 161, 255, 0.55);
        background: linear-gradient(180deg, #241942 0%, #100d1c 100%);
        box-shadow:
          0 26px 60px rgba(0, 0, 0, 0.78),
          0 0 54px rgba(155, 92, 255, 0.42),
          inset 0 1.5px 0 rgba(255, 255, 255, 0.38);
      }}
      .hub-lbl {{
        font-family: "JetMono", monospace;
        font-size: 22px;
        letter-spacing: 0.14em;
        color: #d8c7ff;
        text-transform: uppercase;
      }}
      .diag-cables {{
        width: {940 if es_vert else 1280}px;
        height: {190 if es_vert else 112}px;
        overflow: visible;
        margin: -6px 0;
      }}
      .nodo-cable {{
        fill: none;
        stroke: rgba(185, 165, 245, 0.30);
        stroke-width: 2.4;
        stroke-linecap: round;
      }}
      .nodo-pulso {{
        fill: none;
        stroke: #d7b8ff;
        stroke-width: 4;
        stroke-linecap: round;
        filter: drop-shadow(0 0 10px rgba(155, 92, 255, 0.95));
      }}
      .diag-nodos {{
        width: {960 if es_vert else 1320}px;
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 16px;
        padding: 0 {34 if es_vert else 52}px;
      }}
      .mac-tile-wrap {{
        flex: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 14px;
        opacity: 0;
        will-change: transform, opacity, filter;
      }}
      .mac-tile-lbl {{
        font-family: "Jakarta", sans-serif;
        font-weight: 600;
        font-size: {30 if es_vert else 26}px;
        color: #f3f1ff;
        text-align: center;
      }}
      .mac-tile-sub {{
        font-family: "JetMono", monospace;
        font-size: {24 if es_vert else 20}px;
        color: rgba(196, 198, 222, 0.76);
        text-align: center;
      }}
      .esc-timeline {{
        position: absolute;
        left: {72 if es_vert else 160}px;
        right: {72 if es_vert else 160}px;
        bottom: {520 if es_vert else 185}px;
        display: flex;
        flex-direction: column;
        gap: {18 if es_vert else 12}px;
      }}
      .tl-head {{
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-size: 32px;
        color: #ffffff;
        letter-spacing: -0.01em;
      }}
      .tl-rail {{
        position: relative;
        height: 2px;
        background: rgba(255, 255, 255, 0.16);
      }}
      .tl-rail-fill {{
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 0%;
        background: linear-gradient(90deg, rgba(155, 92, 255, 0.25) 0%, #c8a2ff 75%, #ffffff 100%);
      }}
      .tl-orb {{
        position: absolute;
        top: 50%;
        left: 0%;
        width: 14px;
        height: 14px;
        border-radius: 999px;
        background: #ffffff;
        transform: translate(-50%, -50%);
        box-shadow: 0 0 0 6px rgba(155, 92, 255, 0.35), 0 0 22px #c8a2ff;
      }}
      .tl-hitos {{
        display: flex;
        justify-content: space-between;
      }}
      .tl-hito {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 8px;
      }}
      .tl-dot {{
        width: 6px;
        height: 6px;
        border-radius: 999px;
        background: rgba(210, 200, 255, 0.45);
      }}
      .tl-lbl {{
        font-family: "JetMono", monospace;
        font-size: {24 if es_vert else 20}px;
        color: rgba(210, 204, 238, 0.74);
      }}

      /* === ESCENA: IMAGEN FULL-BLEED ANIMADA (NANO BANANA 3) === */
      .esc-imgfull {{ background: #05060c; }}
      .imgfull-wrap {{
        position: absolute;
        inset: -6%;
        width: 112%;
        height: 112%;
        will-change: transform;
      }}
      .imgfull-img {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }}
      .imgfull-scrim {{
        position: absolute;
        inset: 0;
        background: linear-gradient(180deg, rgba(5, 6, 12, 0.72) 0%, rgba(5, 6, 12, 0.08) 38%, rgba(5, 6, 12, 0.14) 68%, rgba(5, 6, 12, 0.78) 100%);
      }}
      .imgfull-cap {{
        position: absolute;
        left: {56 if es_vert else 120}px;
        right: {56 if es_vert else 120}px;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 14px;
        z-index: 4;
        will-change: transform, opacity, filter;
      }}
      .imgfull-pos-arriba {{ top: {140 if es_vert else 64}px; }}
      .imgfull-pos-centro {{ top: 44%; transform: translateY(-50%); }}
      .imgfull-pos-bajo {{ bottom: {440 if es_vert else 185}px; }}

      /* === ESCENA: CTA REPO === */
      .cta-box {{
        position: absolute;
        inset: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 28px;
        padding: 0 72px;
      }}
      .cta-pill {{
        position: relative;
        display: inline-flex;
        align-items: center;
        gap: 18px;
        padding: 24px 54px;
        border-radius: 999px;
        background: linear-gradient(135deg, rgba(155, 92, 255, 0.28) 0%, rgba(18, 15, 34, 0.92) 100%);
        border: 1.5px solid rgba(206, 174, 255, 0.72);
        box-shadow: 0 24px 64px rgba(0, 0, 0, 0.68), 0 0 48px rgba(155, 92, 255, 0.45);
        overflow: hidden;
      }}
      .cta-shimmer {{
        position: absolute;
        inset: 0;
        width: 45%;
        background: linear-gradient(105deg, transparent 0%, rgba(255, 255, 255, 0.28) 50%, transparent 100%);
        transform: translateX(-140%);
      }}
      .cta-prompt {{
        font-family: "JetMono", monospace;
        font-size: 40px;
        color: #c8a2ff;
      }}
      .cta-word {{
        font-family: "JetMono", monospace;
        font-size: 56px;
        font-weight: 500;
        letter-spacing: 0.14em;
        color: #ffffff;
        text-shadow: 0 0 24px rgba(196, 161, 255, 0.65);
      }}

      /* === VIÑETA, OVERLAYS DE VIDRIO Y PLACAS EDITORIALES === */
      #capaVineta {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        background: radial-gradient(ellipse 88% 82% at 50% 48%, rgba(0,0,0,0) 60%, rgba(5,5,12,0.44) 100%);
        z-index: 18;
      }}
      #capaOverlays {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 24;
      }}
      .ov-item {{
        position: absolute;
        left: {56 if es_vert else 120}px;
        right: {56 if es_vert else 120}px;
        opacity: 0;
        font-variant-numeric: tabular-nums;
        will-change: transform, opacity, filter;
      }}
      .ov-pos-arriba {{ top: {124 if es_vert else 56}px; }}
      .ov-pos-centro {{ top: {520 if es_vert else 280}px; }}
      .ov-pos-bajo {{ top: {1140 if es_vert else 710}px; }}
      /* Tarjeta compacta en una esquina baja: para cámara real (no tapa cara ni pecho). */
      .ov-pos-esquina-izq {{ top: {1060 if es_vert else 640}px; right: auto; max-width: {640 if es_vert else 560}px; }}
      .ov-pos-esquina-der {{ top: {1060 if es_vert else 640}px; left: auto; max-width: {640 if es_vert else 560}px; }}
      .ov-card {{
        background: linear-gradient(165deg, rgba(18, 16, 32, 0.84) 0%, rgba(9, 9, 18, 0.90) 100%);
        backdrop-filter: blur(22px) saturate(145%);
        -webkit-backdrop-filter: blur(22px) saturate(145%);
        color: #f8f7ff;
        padding: {20 if es_vert else 20}px {28 if es_vert else 26}px;
        border: 1.5px solid rgba(206, 184, 255, 0.24);
        border-top-color: rgba(255, 255, 255, 0.34);
        border-radius: 26px;
        box-shadow:
          0 28px 64px rgba(0, 0, 0, 0.56),
          0 0 42px color-mix(in srgb, var(--ov-acento) 22%, transparent);
        display: flex;
        flex-direction: column;
        gap: 10px;
      }}
      .ov-etiqueta {{
        display: inline-flex;
        align-items: center;
        gap: 10px;
        font-family: "JetMono", monospace;
        font-size: {28 if es_vert else 22}px;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: rgba(224, 214, 255, 0.86);
      }}
      .ov-dot {{
        width: 9px;
        height: 9px;
        border-radius: 999px;
        display: inline-block;
      }}
      .ov-titulo {{
        font-size: {30 if es_vert else 26}px;
        font-weight: 600;
        color: rgba(224, 214, 255, 0.92);
      }}
      .ov-valor {{
        font-size: {56 if es_vert else 48}px;
        font-weight: 800;
        line-height: 1.06;
        letter-spacing: -0.025em;
        color: #ffffff;
      }}
      .ov-sub {{
        font-size: {28 if es_vert else 24}px;
        font-weight: 400;
        line-height: 1.25;
        color: rgba(218, 220, 238, 0.84);
      }}
      .ov-split {{
        display: flex;
        align-items: stretch;
        gap: 14px;
        margin-top: 4px;
      }}
      .ov-lado {{
        flex: 1;
        padding: 16px 18px;
        border-radius: 18px;
        border: 1px solid rgba(255, 255, 255, 0.14);
        background: rgba(255, 255, 255, 0.04);
        display: flex;
        flex-direction: column;
        gap: 6px;
      }}
      .ov-lado-cian {{ border-color: rgba(92, 225, 255, 0.36); background: rgba(92, 225, 255, 0.08); }}
      .ov-lado-alerta {{ border-color: rgba(255, 77, 109, 0.42); background: rgba(255, 77, 109, 0.10); }}
      .ov-lado-violeta {{ border-color: rgba(155, 92, 255, 0.44); background: rgba(155, 92, 255, 0.12); }}
      .ov-lado-lbl {{
        font-family: "JetMono", monospace;
        font-size: {20 if es_vert else 18}px;
        color: rgba(228, 222, 255, 0.8);
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}
      .ov-lado-val {{
        font-size: {40 if es_vert else 36}px;
        font-weight: 800;
        line-height: 1.06;
        color: #ffffff;
      }}
      .ov-sep {{
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-style: italic;
        font-size: {32 if es_vert else 28}px;
        color: #c8a2ff;
        padding: 0 4px;
      }}
      .ov-res {{
        padding: 14px 20px;
        border-radius: 16px;
        background: rgba(155, 92, 255, 0.14);
        border: 1px solid rgba(196, 161, 255, 0.45);
        font-size: {34 if es_vert else 30}px;
        font-weight: 800;
        color: #ffffff;
        text-align: center;
      }}

      #capaPlacas {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 25;
        display: flex;
        flex-direction: column;
        align-items: center;
      }}
      #placaTitular {{
        position: absolute;
        top: {116 if es_vert else 56}px;
        left: 56px;
        right: 56px;
        opacity: 0;
      }}
      .titular-badge {{
        display: inline-block;
        background: rgba(155, 92, 255, 0.92);
        color: #ffffff;
        font-family: "JetMono", monospace;
        font-size: 22px;
        letter-spacing: 0.14em;
        padding: 8px 18px;
        border-radius: 12px 12px 0 0;
        text-transform: uppercase;
      }}
      .titular-caja {{
        background: rgba(12, 12, 22, 0.86);
        backdrop-filter: blur(18px);
        color: #ffffff;
        font-size: {40 if es_vert else 38}px;
        font-weight: 800;
        line-height: 1.15;
        padding: 20px 26px;
        border: 1.5px solid rgba(196, 161, 255, 0.34);
        border-radius: 0 20px 20px 20px;
        box-shadow: 0 24px 54px rgba(0, 0, 0, 0.6);
      }}
      #placaCartel {{
        position: absolute;
        top: {160 if es_vert else 76}px;
        max-width: 84%;
        background: rgba(12, 12, 22, 0.84);
        backdrop-filter: blur(18px);
        color: #ffffff;
        font-size: {42 if es_vert else 38}px;
        font-weight: 800;
        line-height: 1.15;
        text-align: center;
        padding: 18px 34px;
        border: 1.5px solid rgba(196, 161, 255, 0.45);
        border-radius: 20px;
        box-shadow: 0 22px 54px rgba(0, 0, 0, 0.58);
        opacity: 0;
      }}
      #placaCensura {{
        position: absolute;
        top: 44%;
        left: 14%;
        right: 14%;
        background: rgba(12, 10, 22, 0.9);
        backdrop-filter: blur(14px);
        color: #ffe44d;
        font-family: "JetMono", monospace;
        font-size: {56 if es_vert else 52}px;
        letter-spacing: 0.12em;
        text-align: center;
        padding: 20px 28px;
        border: 1.5px solid rgba(255, 228, 77, 0.65);
        border-radius: 18px;
        box-shadow: 0 20px 54px rgba(0, 0, 0, 0.7);
        opacity: 0;
      }}

      /* === SUBTÍTULOS NÍTIDOS EDITORIALES === */
      #capaSubtitulos {{
        position: absolute;
        left: 56px;
        right: 56px;
        top: {sub_top}px;
        display: flex;
        justify-content: center;
        align-items: center;
        text-align: center;
        pointer-events: none;
        z-index: 28;
      }}
      #subLinea {{
        display: inline-flex;
        flex-wrap: wrap;
        justify-content: center;
        align-items: baseline;
        gap: 20px;
        padding: 10px 26px;
        border-radius: 20px;
        background: rgba(7, 8, 15, 0.44);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-size: {sub_px}px;
        line-height: 1.12;
        letter-spacing: -0.02em;
        color: #ffffff;
        text-shadow: 0 4px 18px rgba(0, 0, 0, 0.92), 0 1px 4px rgba(0, 0, 0, 0.95);
      }}
      #subLinea:empty {{ display: none; }}
      .sub-pal {{
        display: inline-block;
        color: rgba(255, 255, 255, 0.94);
      }}
      .sub-pal.activa {{
        color: #ffe44d;
        font-style: italic;
        padding-right: 4px;
        text-shadow: 0 4px 20px rgba(0, 0, 0, 0.92), 0 0 22px rgba(255, 228, 77, 0.42);
        transform: scale(1.06);
      }}

      /* === CAPA DE TRANSICIONES ÓPTICAS === */
      #capaTransicion {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 35;
        overflow: hidden;
      }}
      #luzWrap {{
        position: absolute;
        inset: 0;
        opacity: 0;
        mix-blend-mode: screen;
        overflow: hidden;
      }}
      .luz-cloud {{
        position: absolute;
        border-radius: 999px;
        will-change: transform, opacity;
      }}
      #luzWash {{
        position: absolute;
        inset: -15%;
        background: radial-gradient(ellipse 90% 85% at 50% 50%, rgba(255, 255, 255, 0.96) 0%, rgba(196, 154, 255, 0.85) 36%, rgba(102, 58, 220, 0.65) 68%, transparent 100%);
        filter: blur(48px);
      }}
      #luzCloudA {{
        width: 145%;
        height: 110%;
        left: -35%;
        top: -25%;
        background: radial-gradient(ellipse 65% 55% at 45% 45%, rgba(255, 255, 255, 0.98) 0%, rgba(182, 134, 255, 0.78) 38%, rgba(92, 225, 255, 0.35) 64%, transparent 82%);
        filter: blur(55px);
      }}
      #luzCloudB {{
        width: 130%;
        height: 100%;
        left: 10%;
        top: 15%;
        background: radial-gradient(ellipse 60% 50% at 55% 55%, rgba(224, 198, 255, 0.95) 0%, rgba(155, 92, 255, 0.72) 44%, transparent 78%);
        filter: blur(62px);
      }}
      #luzPrism {{
        position: absolute;
        width: 190%;
        height: 36%;
        left: -45%;
        top: 32%;
        background: linear-gradient(90deg, transparent 0%, rgba(92, 225, 255, 0.42) 22%, rgba(255, 255, 255, 0.95) 50%, rgba(155, 92, 255, 0.65) 78%, transparent 100%);
        filter: blur(36px);
        transform: rotate(-28deg);
      }}
      #hazOverlay {{
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        opacity: 0;
        mix-blend-mode: screen;
      }}
      #hazHalo {{
        position: absolute;
        width: 130%;
        height: 340px;
        background: radial-gradient(ellipse 70% 50% at 50% 50%, rgba(255, 255, 255, 0.9) 0%, rgba(178, 128, 255, 0.75) 38%, transparent 74%);
        filter: blur(44px);
      }}
      #hazLinea {{
        position: absolute;
        width: 130%;
        height: 8px;
        background: linear-gradient(90deg, transparent 0%, #c8a2ff 14%, #ffffff 50%, #c8a2ff 86%, transparent 100%);
        filter: drop-shadow(0 0 22px rgba(155, 92, 255, 0.95)) drop-shadow(0 0 10px #ffffff);
      }}
      #streakOverlay {{
        position: absolute;
        left: -25%;
        top: 48%;
        width: 150%;
        height: 4px;
        background: linear-gradient(90deg, transparent 0%, rgba(155, 92, 255, 0.85) 36%, #ffffff 64%, transparent 100%);
        box-shadow: 0 0 28px 8px rgba(155, 92, 255, 0.78);
        transform: rotate(-34deg);
        opacity: 0;
        mix-blend-mode: screen;
      }}
      #flashOverlay {{
        position: absolute;
        inset: 0;
        background: radial-gradient(circle at 50% 50%, #ffffff 0%, #dfc7ff 45%, var(--acento) 100%);
        opacity: 0;
        mix-blend-mode: screen;
      }}
      #portalSvg {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        opacity: 0;
      }}
      #glitchLayer {{
        position: absolute;
        inset: 0;
        opacity: 0;
      }}
      .glitch-bar {{
        position: absolute;
        left: 0;
        width: 100%;
      }}
      /* Marca Hero (presentación oficial de marca con planeta, eclipse y wordmark vectorial) */
      .hub-logo-img {{
        width: 68%;
        height: 68%;
        object-fit: contain;
        filter: drop-shadow(0 0 14px rgba(155, 92, 255, 0.55));
      }}
      .esc-marcahero {{
        overflow: hidden;
      }}
      .mh-beam-top {{
        position: absolute;
        top: -8%;
        left: 50%;
        width: 520px;
        height: 78%;
        transform: translateX(-50%);
        background: radial-gradient(ellipse 42% 72% at 50% 0%, rgba(168, 128, 255, 0.52) 0%, rgba(125, 84, 253, 0.22) 42%, transparent 78%);
        filter: blur(28px);
        mix-blend-mode: screen;
        pointer-events: none;
      }}
      .mh-planet-wrap {{
        position: absolute;
        left: 50%;
        top: {("52%" if es_vert else "56%")};
        width: {("1140px" if es_vert else "1080px")};
        height: {("1140px" if es_vert else "1080px")};
        transform: translate(-50%, -50%);
        opacity: 0.42;
        pointer-events: none;
      }}
      .mh-planet {{
        width: 100%;
        height: 100%;
        object-fit: contain;
        filter: brightness(0.76) contrast(1.12);
      }}
      .mh-flare {{
        position: absolute;
        left: 0;
        right: 0;
        top: {("34%" if es_vert else "38%")};
        height: 140px;
        display: flex;
        align-items: center;
        justify-content: center;
        opacity: 0;
        mix-blend-mode: screen;
        pointer-events: none;
      }}
      .mh-stage {{
        position: relative;
        z-index: 3;
        width: 100%;
        height: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: {("34px" if es_vert else "24px")};
        padding: {("0 74px 190px" if es_vert else "0 120px 60px")};
        text-align: center;
      }}
      .mh-emblem {{
        position: relative;
        width: {("540px" if es_vert else "420px")};
        height: {("540px" if es_vert else "420px")};
        display: flex;
        align-items: center;
        justify-content: center;
      }}
      .mh-halo {{
        position: absolute;
        inset: -14%;
        width: 128%;
        height: 128%;
        object-fit: contain;
        mix-blend-mode: screen;
        filter: drop-shadow(0 0 42px rgba(155, 92, 255, 0.55));
      }}
      .mh-core-disc {{
        position: absolute;
        width: 72%;
        height: 72%;
        border-radius: 50%;
        background: radial-gradient(circle at 60% 35%, rgba(28, 22, 46, 0.94) 0%, #07070c 72%);
        box-shadow: inset 0 0 38px rgba(155, 92, 255, 0.22);
      }}
      .mh-logo {{
        position: relative;
        z-index: 2;
        width: 60%;
        height: auto;
        object-fit: contain;
        filter: drop-shadow(0 6px 26px rgba(125, 84, 253, 0.55));
      }}
      .mh-copy {{
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 14px;
        max-width: {("900px" if es_vert else "1100px")};
      }}
      .mh-title {{
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-size: {("76px" if es_vert else "66px")};
        line-height: 1.05;
        letter-spacing: -0.025em;
        color: #f6f8ff;
        text-shadow: 0 12px 36px rgba(0, 0, 0, 0.72);
      }}
      .mh-pills {{
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 12px;
        margin-top: 10px;
      }}
      .mh-pill {{
        font-family: "JetMono", monospace;
        font-size: 21px;
        font-weight: 500;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #e6deff;
        padding: 12px 22px;
        border-radius: 999px;
        background: rgba(18, 16, 30, 0.72);
        border: 1.5px solid rgba(196, 178, 255, 0.28);
        backdrop-filter: blur(14px);
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
      }}
      /* Pilares en cascada sobre imagen_full */
      .imgfull-pilares {{
        position: absolute;
        left: 64px;
        right: 64px;
        bottom: {("470px" if es_vert else "185px")};
        z-index: 4;
        display: flex;
        flex-direction: column;
        gap: 16px;
      }}
      .imgfull-pilar {{
        display: flex;
        align-items: center;
        gap: 22px;
        padding: 20px 26px;
        border-radius: 22px;
        background: linear-gradient(155deg, rgba(22, 19, 36, 0.86) 0%, rgba(11, 11, 18, 0.90) 100%);
        border: 1.5px solid rgba(196, 178, 255, 0.24);
        backdrop-filter: blur(16px);
        box-shadow: 0 18px 42px rgba(0, 0, 0, 0.58), inset 0 1px 0 rgba(255, 255, 255, 0.10);
        opacity: 0;
      }}
      .imgfull-pilar-key {{
        flex: 0 0 64px;
        height: 64px;
        border-radius: 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: "JetMono", monospace;
        font-size: 24px;
        font-weight: 600;
        color: #dfd2ff;
        background: rgba(125, 84, 253, 0.22);
        border: 1.5px solid rgba(184, 154, 255, 0.42);
      }}
      .imgfull-pilar-txt {{
        display: flex;
        flex-direction: column;
        gap: 4px;
        text-align: left;
      }}
      .imgfull-pilar-tit {{
        font-family: "Jakarta", sans-serif;
        font-weight: 700;
        font-size: 32px;
        line-height: 1.15;
        color: #f6f8ff;
      }}
      .imgfull-pilar-desc {{
        font-family: "Jakarta", sans-serif;
        font-weight: 400;
        font-size: 23px;
        line-height: 1.28;
        color: rgba(218, 222, 240, 0.78);
      }}

      /* ===== Escenas nuevas v5: comparativa, metrica_hero, codigo_terminal ===== */
      .cmp-stage, .met-stage, .term-stage {{
        position: relative;
        z-index: 3;
        width: 100%;
        height: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: {("26px" if es_vert else "20px")};
        padding: {("120px 58px 250px" if es_vert else "56px 110px 180px")};
        text-align: center;
      }}
      .cmp-cols {{
        width: 100%;
        max-width: {("960px" if es_vert else "1560px")};
        display: flex;
        flex-direction: {("column" if es_vert else "row")};
        align-items: stretch;
        justify-content: center;
        gap: {("22px" if es_vert else "32px")};
        margin-top: 10px;
      }}
      .cmp-card {{
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 14px;
        padding: {("26px 28px" if es_vert else "34px 38px")};
        border-radius: 26px;
        background: linear-gradient(155deg, rgba(22, 19, 36, 0.88) 0%, rgba(10, 10, 18, 0.94) 100%);
        border: 1.5px solid color-mix(in srgb, var(--cmp-c) 45%, rgba(255,255,255,0.12));
        box-shadow: 0 22px 54px rgba(0, 0, 0, 0.56), inset 0 1px 0 rgba(255, 255, 255, 0.10);
        text-align: left;
        opacity: 0;
      }}
      .cmp-badge {{
        align-self: flex-start;
        font-family: "JetMono", monospace;
        font-size: 18px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        padding: 7px 14px;
        border-radius: 999px;
        color: #f8faff;
        background: color-mix(in srgb, var(--cmp-c) 26%, rgba(12,12,20,0.9));
        border: 1px solid color-mix(in srgb, var(--cmp-c) 55%, transparent);
      }}
      .cmp-tit {{
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-size: {("34px" if es_vert else "38px")};
        line-height: 1.12;
        color: #f6f8ff;
      }}
      .cmp-list {{
        list-style: none;
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 4px;
      }}
      .cmp-item {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        font-family: "Jakarta", sans-serif;
        font-weight: 500;
        font-size: {("24px" if es_vert else "25px")};
        line-height: 1.3;
        color: rgba(232, 236, 252, 0.88);
        opacity: 0;
      }}
      .cmp-dot {{
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: var(--cmp-c);
        box-shadow: 0 0 12px var(--cmp-c);
        flex: 0 0 10px;
        margin-top: 10px;
      }}
      .cmp-vs {{
        align-self: center;
        font-family: "JetMono", monospace;
        font-weight: 600;
        font-size: 22px;
        letter-spacing: 0.14em;
        color: rgba(220, 212, 255, 0.72);
        padding: 10px 16px;
        border-radius: 999px;
        background: rgba(155, 92, 255, 0.14);
        border: 1px solid rgba(155, 92, 255, 0.35);
      }}

      .met-num {{
        font-family: "Jakarta", sans-serif;
        font-weight: 800;
        font-size: {("190px" if es_vert else "210px")};
        line-height: 0.96;
        letter-spacing: -0.04em;
        background: linear-gradient(180deg, #ffffff 10%, var(--esc-acento) 115%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 16px 48px rgba(155, 92, 255, 0.38));
        opacity: 0;
      }}
      .met-bar-wrap {{
        width: {("82%" if es_vert else "56%")};
        margin: 4px 0 8px;
      }}
      .met-bar-track {{
        width: 100%;
        height: 14px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.09);
        overflow: hidden;
        border: 1px solid rgba(255, 255, 255, 0.12);
      }}
      .met-bar-fill {{
        width: 0%;
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, var(--esc-acento), #e0d4ff);
        box-shadow: 0 0 24px var(--esc-acento);
      }}
      .met-src {{
        font-family: "JetMono", monospace;
        font-size: 20px;
        letter-spacing: 0.06em;
        color: rgba(196, 192, 224, 0.64);
        padding: 8px 18px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.10);
        margin-top: 8px;
      }}

      .term-win {{
        width: 100%;
        max-width: {("940px" if es_vert else "1320px")};
        border-radius: 24px;
        overflow: hidden;
        background: linear-gradient(160deg, rgba(16, 16, 26, 0.94) 0%, rgba(8, 9, 15, 0.97) 100%);
        border: 1.5px solid rgba(184, 154, 255, 0.28);
        box-shadow: 0 28px 70px rgba(0, 0, 0, 0.65), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        text-align: left;
        opacity: 0;
      }}
      .term-top {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 16px 22px;
        background: rgba(255, 255, 255, 0.04);
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      }}
      .term-dot {{
        width: 13px;
        height: 13px;
        border-radius: 50%;
      }}
      .term-dot.r {{ background: #ff5f56; }}
      .term-dot.y {{ background: #ffbd2e; }}
      .term-dot.g {{ background: #27c93f; }}
      .term-file {{
        margin-left: 10px;
        font-family: "JetMono", monospace;
        font-size: 20px;
        color: rgba(215, 214, 238, 0.72);
      }}
      .term-body {{
        padding: {("26px 26px" if es_vert else "30px 36px")};
        display: flex;
        flex-direction: column;
        gap: 11px;
      }}
      .term-line {{
        display: flex;
        align-items: baseline;
        gap: 18px;
        font-family: "JetMono", monospace;
        font-size: {("22px" if es_vert else "25px")};
        line-height: 1.38;
        color: #eceeff;
        opacity: 0;
      }}
      .term-ln {{
        color: rgba(155, 92, 255, 0.55);
        user-select: none;
        flex: 0 0 34px;
      }}
      .term-code {{
        white-space: pre-wrap;
        word-break: break-word;
      }}
"""


def generar_js_v3() -> str:
    """Devuelve el runtime JS determinístico de escenas v3 (+ `frases` v6), partículas y transiciones."""
    return _JS_V3_BASE.replace("      //__FRASES_JS__", escena_frases.JS)


_JS_V3_BASE = r"""
      // Curvas de frenado editoriales (estilo After Effects)
      const easeOutExpo = (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(x)));
      const easeInOutCubic = (x) => {
        const c = clamp(x);
        return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
      };
      const easeOutCubic = (x) => 1 - Math.pow(1 - clamp(x), 3);

      // Partículas micro-bokeh determinísticas sobre escenas gráficas (livianas para GPU)
      const partLayer = $("particulasBg");
      const particulas = [];
      for (let i = 0; i < 10; i++) {
        const d = document.createElement("div");
        d.className = "bokeh-dot";
        const sz = 4 + rnd(i + 1, 7) * 6;
        d.style.width = `${sz.toFixed(1)}px`;
        d.style.height = `${sz.toFixed(1)}px`;
        partLayer.appendChild(d);
        particulas.push({
          el: d,
          x0: rnd(i + 3, 11) * CFG.ancho,
          y0: rnd(i + 5, 17) * CFG.alto,
          vx: (rnd(i + 7, 23) - 0.5) * 28,
          vy: -10 - rnd(i + 9, 29) * 24,
          op: 0.14 + rnd(i + 13, 31) * 0.34,
        });
      }

      // Longitud fija determinística para cables SVG (cero mediciones DOM en render)
      const CABLE_LEN = 460;
      document.querySelectorAll(".nodo-cable, .nodo-pulso").forEach((p) => {
        p.style.strokeDasharray = `${CABLE_LEN}`;
        p.style.strokeDashoffset = `${CABLE_LEN}`;
      });

      //__FRASES_JS__
      function renderEscenas(t) {
        let hayEscenaActiva = false;
        for (const esc of CFG.escenas || []) {
          const el = $(esc.id);
          if (!el) continue;
          const fadeIn = esc.fadeIn || 0.24;
          const fadeOut = esc.fadeOut || 0.24;
          const tIni = esc.start;
          const tFin = esc.start + esc.duration;
          if (t < tIni - 0.08 || t > tFin + 0.08) {
            el.style.display = "none";
            el.style.opacity = 0;
            continue;
          }
          el.style.display = "block";
          hayEscenaActiva = true;
          const localT = t - tIni;
          const dur = Math.max(0.2, esc.duration);
          // La escena que abre el video no entra desde negro: el primer cuadro es la miniatura en redes.
          const pIn = tIni <= 0.01 ? 1 : clamp(localT / fadeIn);
          const pOut = clamp((tFin - t) / fadeOut);

          // Entrada/salida óptica: rack-focus si la transición es `foco`, fade limpio si es `luz`
          let opEsc = Math.min(easeOutCubic(pIn), easeOutCubic(pOut));
          let blurEsc = 0;
          let scEsc = 1.0;
          if (esc.transIn === "foco" && localT < fadeIn * 1.4) {
            const k = easeOutExpo(clamp(localT / (fadeIn * 1.4)));
            blurEsc = Math.max(blurEsc, (1 - k) * 22);
            scEsc *= 1.12 - 0.12 * k;
          }
          if (esc.transOut === "foco" && tFin - t < fadeOut * 1.4) {
            const k = easeOutCubic(clamp((tFin - t) / (fadeOut * 1.4)));
            blurEsc = Math.max(blurEsc, (1 - k) * 22);
            scEsc *= 0.88 + 0.12 * k;
          }
          if (esc.transIn === "luz" && localT < 0.08) opEsc = clamp((localT + 0.04) / 0.12);
          if (esc.transOut === "luz" && tFin - t < 0.08) opEsc = clamp((tFin - t + 0.04) / 0.12);

          el.style.opacity = opEsc.toFixed(3);
          el.style.filter = blurEsc > 0.25 ? `blur(${blurEsc.toFixed(1)}px)` : "none";
          gsap.set(el, { scale: scEsc });

          // Deriva sutil del fondo atmosférico
          const glow = el.querySelector(".esc-glow");
          if (glow) {
            const driftX = Math.sin(localT * 0.7) * 34;
            const driftY = Math.cos(localT * 0.55) * 22;
            glow.style.transform = `translate(calc(-50% + ${driftX.toFixed(1)}px), calc(-50% + ${driftY.toFixed(1)}px))`;
          }

          if (esc.tipo === "tarjeta_3d") {
            const cards = esc.tarjetas || [esc];
            const n = cards.length;
            const slot = dur / n;
            const streakEl = el.querySelector(".t3d-streak");
            let streakOp = 0;
            let streakX = -400;

            for (let i = 0; i < n; i++) {
              const cEl = $(`${esc.id}-card-${i}`);
              if (!cEl) continue;
              const cIni = i * slot;
              const cFin = (i + 1) * slot;
              const ct = localT - cIni;
              const transT = 0.36;

              if (localT < cIni - transT * 0.5 || localT > cFin + transT * 0.5) {
                cEl.style.opacity = 0;
                continue;
              }

              let cOp = 1;
              let cX = 0;
              let cBlur = 0;
              let cScale = 1;

              // Entrada con deslizamiento 3D + desenfoque direccional
              if (ct < transT) {
                const k = easeOutExpo(clamp((ct + transT * 0.2) / (transT * 1.2)));
                cOp = clamp(k * 1.25);
                if (i > 0) {
                  cX = (1 - k) * (CFG.ancho * 0.42);
                  cBlur = (1 - k) * 18;
                  streakOp = Math.max(streakOp, Math.sin(k * Math.PI) * 0.92);
                  streakX = (k - 0.5) * CFG.ancho * 1.1;
                } else {
                  cScale = 0.92 + 0.08 * k;
                  cBlur = (1 - k) * 14;
                }
              }
              // Salida hacia la izquierda cuando pasa a la tarjeta siguiente
              if (i < n - 1 && localT > cFin - transT * 0.5) {
                const ko = easeInOutCubic(clamp((localT - (cFin - transT * 0.5)) / transT));
                cOp = Math.min(cOp, 1 - ko);
                cX -= ko * (CFG.ancho * 0.48);
                cBlur = Math.max(cBlur, ko * 22);
              }

              cEl.style.opacity = cOp.toFixed(3);
              cEl.style.filter = cBlur > 0.3 ? `blur(${cBlur.toFixed(1)}px)` : "none";
              gsap.set(cEl, { x: cX, scale: cScale });

              // Inclinación 3D flotante (`rotateY` + `rotateX` sedoso)
              const bezel = cEl.querySelector(".t3d-bezel");
              if (bezel) {
                const prog = clamp(ct / Math.max(0.2, slot));
                const ry = -9 + prog * 15;
                const rx = 5 - prog * 4;
                const fy = Math.sin(ct * 1.6 + i) * 7;
                bezel.style.transform = `translateY(${fy.toFixed(1)}px) rotateY(${ry.toFixed(2)}deg) rotateX(${rx.toFixed(2)}deg)`;
              }

              // Zoom/paneo suave interno hacia una zona destacada de la captura
              const enf = cards[i].enfoque;
              const mediaWrap = cEl.querySelector(".t3d-media-wrap");
              if (mediaWrap && enf) {
                const zProg = easeInOutCubic(clamp((ct - 0.35) / Math.max(0.4, slot - 0.55)));
                const zEsc = 1 + ((enf.escala || 1.0) - 1) * zProg;
                const zX = (enf.x || 0) * zProg;
                const zY = (enf.y || 0) * zProg;
                mediaWrap.style.transform = `scale(${zEsc.toFixed(3)}) translate(${zX.toFixed(1)}%, ${zY.toFixed(1)}%)`;
              }

              // Caption con blur-to-focus reveal
              const cap = cEl.querySelector(".t3d-caption");
              if (cap) {
                const capK = easeOutExpo(clamp((ct - 0.14) / 0.48));
                cap.style.opacity = capK.toFixed(3);
                cap.style.filter = (1 - capK) * 12 > 0.2 ? `blur(${((1 - capK) * 12).toFixed(1)}px)` : "none";
                gsap.set(cap, { y: (1 - capK) * 24 });
              }
            }
            if (streakEl) {
              streakEl.style.opacity = streakOp.toFixed(3);
              streakEl.style.transform = `translate(${streakX.toFixed(0)}px, ${(-streakX * 0.45).toFixed(0)}px) rotate(-34deg)`;
            }
          } else if (esc.tipo === "capitulo") {
            const p = clamp(localT / dur);
            const car = el.querySelector(".cap-carousel");
            const beam = el.querySelector(".cap-beam-wrap");
            const hero = el.querySelector(".cap-hero");
            const heroTitle = el.querySelector(".cap-hero-title");
            const bigNum = el.querySelector(".cap-big-num");

            // Fase 1 (0..0.38): carrusel numerado se desliza y frena en el número activo
            const pSlide = easeOutExpo(clamp(p / 0.34));
            const carOut = clamp((p - 0.36) / 0.14);
            if (car) {
              car.style.opacity = (1 - carOut).toFixed(3);
              gsap.set(car, { x: (1 - pSlide) * 240, scale: 0.94 + 0.14 * carOut });
              car.querySelectorAll(".cap-tile").forEach((tile) => {
                const esAct = tile.classList.contains("cap-tile-active");
                tile.style.filter = esAct ? "none" : "blur(2.5px)";
                tile.style.opacity = esAct ? "1" : "0.42";
              });
            }
            // Fase 2 (0.30..0.58): haz anamórfico horizontal + bloom central
            if (beam) {
              const bp = clamp((p - 0.28) / 0.28);
              const env = Math.sin(bp * Math.PI);
              beam.style.opacity = (env * 1.15).toFixed(3);
              gsap.set(beam, { scaleX: 0.25 + bp * 1.15, scaleY: 0.6 + env * 0.9 });
            }
            // Fase 3 (0.44..1.0): emerge el número grande + título en foco
            if (hero) {
              const hp = easeOutExpo(clamp((p - 0.42) / 0.26));
              hero.style.opacity = hp.toFixed(3);
              if (bigNum) gsap.set(bigNum, { scale: 1.24 - 0.24 * hp });
              if (heroTitle) {
                const bl = (1 - hp) * 14;
                heroTitle.style.filter = bl > 0.2 ? `blur(${bl.toFixed(1)}px)` : "none";
                gsap.set(heroTitle, { y: (1 - hp) * 22 });
              }
            }
          } else if (esc.tipo === "diagrama_nodos") {
            const pHdr = easeOutExpo(clamp(localT / 0.45));
            const hdr = el.querySelector(".diag-header");
            if (hdr) {
              hdr.style.opacity = pHdr.toFixed(3);
              hdr.style.filter = (1 - pHdr) * 12 > 0.2 ? `blur(${((1 - pHdr) * 12).toFixed(1)}px)` : "none";
              gsap.set(hdr, { y: (1 - pHdr) * 20 });
            }
            const pHub = easeOutExpo(clamp((localT - 0.12) / 0.48));
            const hub = el.querySelector(".diag-hub");
            if (hub) {
              hub.style.opacity = pHub.toFixed(3);
              hub.style.filter = (1 - pHub) * 14 > 0.2 ? `blur(${((1 - pHub) * 14).toFixed(1)}px)` : "none";
              gsap.set(hub, { scale: 0.78 + 0.22 * pHub });
            }
            // Cables SVG se dibujan desde el hub + pulso luminoso viajando
            el.querySelectorAll(".nodo-cable").forEach((path) => {
              const idx = Number(path.dataset.i || 0);
              const pc = easeOutExpo(clamp((localT - 0.34 - idx * 0.07) / 0.55));
              path.style.strokeDashoffset = `${(CABLE_LEN * (1 - pc)).toFixed(1)}`;
            });
            el.querySelectorAll(".nodo-pulso").forEach((path) => {
              const idx = Number(path.dataset.i || 0);
              const ciclo = ((localT - 0.55 - idx * 0.14) % 1.35) / 1.35;
              if (localT > 0.55 + idx * 0.14 && ciclo >= 0 && ciclo <= 1) {
                const seg = 92;
                path.style.opacity = `${Math.sin(ciclo * Math.PI).toFixed(3)}`;
                path.style.strokeDasharray = `${seg} ${CABLE_LEN * 2}`;
                path.style.strokeDashoffset = `${(seg - ciclo * (CABLE_LEN + seg)).toFixed(1)}`;
              } else {
                path.style.opacity = "0";
              }
            });
            // Teclas macOS aparecen escalonadas con blur-to-focus
            el.querySelectorAll(".mac-tile-wrap").forEach((nd) => {
              const idx = Number(nd.dataset.i || 0);
              const pn = easeOutExpo(clamp((localT - 0.56 - idx * 0.11) / 0.44));
              nd.style.opacity = pn.toFixed(3);
              nd.style.filter = (1 - pn) * 10 > 0.2 ? `blur(${((1 - pn) * 10).toFixed(1)}px)` : "none";
              gsap.set(nd, { y: (1 - pn) * 28, scale: 0.86 + 0.14 * pn });
            });
            // Línea de tiempo opcional abajo
            const railFill = el.querySelector(".tl-rail-fill");
            const tlOrb = el.querySelector(".tl-orb");
            if (railFill && tlOrb) {
              const pt = easeInOutCubic(clamp((localT - 0.2) / Math.max(0.5, dur - 0.4)));
              const pct = 8 + pt * 84;
              railFill.style.width = `${pct.toFixed(1)}%`;
              tlOrb.style.left = `${pct.toFixed(1)}%`;
            }
          } else if (esc.tipo === "imagen_full") {
            const p = clamp(localT / dur);
            const wrap = el.querySelector(".imgfull-wrap");
            if (wrap) {
              const iniEsc = Number(esc.escala_ini || 1.02);
              const finEsc = Number(esc.escala_fin || 1.11);
              const dx = Number(esc.pan_x || 0) * p;
              const dy = Number(esc.pan_y || -18) * p;
              const sc = iniEsc + (finEsc - iniEsc) * p;
              gsap.set(wrap, { scale: sc, x: dx, y: dy });
            }
            const cap = el.querySelector(".imgfull-cap");
            if (cap) {
              const ck = easeOutExpo(clamp((localT - 0.16) / 0.48));
              cap.style.opacity = ck.toFixed(3);
              cap.style.filter = (1 - ck) * 12 > 0.2 ? `blur(${((1 - ck) * 12).toFixed(1)}px)` : "none";
              gsap.set(cap, { y: (1 - ck) * 20 });
            }
            const pilDelay = Number(esc.pilares_inicio || 0.45);
            const pilStep = Number(esc.pilares_paso || 1.35);
            el.querySelectorAll(".imgfull-pilar").forEach((pil) => {
              const idx = Number(pil.dataset.i || 0);
              const pk = easeOutExpo(clamp((localT - pilDelay - idx * pilStep) / 0.48));
              pil.style.opacity = pk.toFixed(3);
              pil.style.filter = (1 - pk) * 10 > 0.2 ? `blur(${((1 - pk) * 10).toFixed(1)}px)` : "none";
              gsap.set(pil, { y: (1 - pk) * 26, scale: 0.94 + 0.06 * pk });
            });
          } else if (esc.tipo === "marca_hero") {
            const p = clamp(localT / dur);
            const planet = el.querySelector(".mh-planet");
            if (planet) {
              const scP = 1.0 + p * 0.09;
              const rotP = -6 + p * 14;
              planet.style.transform = `scale(${scP.toFixed(3)}) rotate(${rotP.toFixed(2)}deg)`;
            }
            const beamTop = el.querySelector(".mh-beam-top");
            if (beamTop) {
              const pulse = 0.78 + 0.22 * Math.sin(localT * 2.1);
              beamTop.style.opacity = (easeOutCubic(clamp(localT / 0.45)) * pulse).toFixed(3);
            }
            const flare = el.querySelector(".mh-flare");
            if (flare) {
              const fp = clamp((localT - 0.06) / 0.68);
              const fEnv = Math.sin(fp * Math.PI);
              flare.style.opacity = (fEnv * 1.1).toFixed(3);
              gsap.set(flare, { scaleX: 0.3 + fp * 1.2, scaleY: 0.65 + fEnv * 0.8 });
            }
            const emb = el.querySelector(".mh-emblem");
            if (emb) {
              const ek = easeOutExpo(clamp(localT / 0.62));
              const scEmb = (0.80 + 0.20 * ek) * (1.0 + p * 0.06);
              emb.style.opacity = ek.toFixed(3);
              emb.style.filter = (1 - ek) * 14 > 0.2 ? `blur(${((1 - ek) * 14).toFixed(1)}px)` : "none";
              gsap.set(emb, { scale: scEmb });
            }
            const halo = el.querySelector(".mh-halo");
            if (halo) {
              const hRot = p * 22;
              const hSc = 1.0 + 0.03 * Math.sin(localT * 2.8);
              halo.style.transform = `rotate(${hRot.toFixed(2)}deg) scale(${hSc.toFixed(3)})`;
            }
            const copy = el.querySelector(".mh-copy");
            if (copy) {
              const ck = easeOutExpo(clamp((localT - 0.36) / 0.56));
              copy.style.opacity = ck.toFixed(3);
              copy.style.filter = (1 - ck) * 12 > 0.2 ? `blur(${((1 - ck) * 12).toFixed(1)}px)` : "none";
              gsap.set(copy, { y: (1 - ck) * 26 });
            }
            el.querySelectorAll(".mh-pill").forEach((pill) => {
              const idx = Number(pill.dataset.i || 0);
              const pk = easeOutExpo(clamp((localT - 0.85 - idx * 0.22) / 0.44));
              pill.style.opacity = pk.toFixed(3);
              gsap.set(pill, { y: (1 - pk) * 16, scale: 0.92 + 0.08 * pk });
            });
          } else if (esc.tipo === "cta_repo") {
            const pBox = easeOutExpo(clamp(localT / 0.46));
            const box = el.querySelector(".cta-box");
            if (box) {
              box.style.opacity = pBox.toFixed(3);
              box.style.filter = (1 - pBox) * 14 > 0.2 ? `blur(${((1 - pBox) * 14).toFixed(1)}px)` : "none";
              gsap.set(box, { scale: 0.90 + 0.10 * pBox, y: (1 - pBox) * 22 });
            }
            const sh = el.querySelector(".cta-shimmer");
            if (sh) {
              const sp = clamp(((localT - 0.35) % 1.4) / 0.85);
              sh.style.transform = `translateX(${(-140 + sp * 360).toFixed(1)}%)`;
            }
          } else if (esc.tipo === "comparativa") {
            const cards = el.querySelectorAll(".cmp-card");
            cards.forEach((c, idx) => {
              const ck = easeOutExpo(clamp((localT - 0.10 - idx * 0.28) / 0.50));
              const flot = Math.sin(localT * 1.45 + idx * 1.6) * 5.0 * ck;
              c.style.opacity = ck.toFixed(3);
              c.style.filter = (1 - ck) * 10 > 0.2 ? `blur(${((1 - ck) * 10).toFixed(1)}px)` : "none";
              gsap.set(c, { y: (1 - ck) * 28 + flot, scale: 0.95 + 0.05 * ck });
              c.querySelectorAll(".cmp-item").forEach((it) => {
                const ii = Number(it.dataset.i || 0);
                const ik = easeOutExpo(clamp((localT - 0.35 - idx * 0.35 - ii * 0.22) / 0.40));
                it.style.opacity = ik.toFixed(3);
                gsap.set(it, { x: (1 - ik) * -16 });
              });
            });
          } else if (esc.tipo === "metrica_hero") {
            const num = el.querySelector(".met-num");
            if (num) {
              const nk = easeOutExpo(clamp(localT / 0.72));
              const flot = Math.sin(localT * 1.6) * 5.5 * nk;
              num.style.opacity = nk.toFixed(3);
              gsap.set(num, { scale: (0.86 + 0.14 * nk) * (1 + 0.012 * Math.sin(localT * 1.3)), y: (1 - nk) * 22 + flot });
              const rawVal = Number(num.dataset.valor);
              if (!Number.isNaN(rawVal)) {
                const cur = Math.round(rawVal * easeOutExpo(clamp(localT / 1.05)));
                num.textContent = `${num.dataset.prefijo || ""}${cur}${num.dataset.sufijo || ""}`;
              }
            }
            const bar = el.querySelector(".met-bar-fill");
            if (bar) {
              const pct = Number(bar.dataset.pct || 0);
              const bk = easeOutExpo(clamp((localT - 0.20) / 0.95));
              bar.style.width = `${(pct * bk).toFixed(1)}%`;
            }
          } else if (esc.tipo === "frases") {
            renderFrases(esc, el, localT);
          } else if (esc.tipo === "codigo_terminal") {
            const win = el.querySelector(".term-win");
            if (win) {
              const wk = easeOutExpo(clamp(localT / 0.45));
              const flot = Math.sin(localT * 1.35) * 4.5 * wk;
              win.style.opacity = wk.toFixed(3);
              gsap.set(win, { y: (1 - wk) * 26 + flot, scale: 0.95 + 0.05 * wk });
            }
            el.querySelectorAll(".term-line").forEach((ln) => {
              const ii = Number(ln.dataset.i || 0);
              const lk = easeOutExpo(clamp((localT - 0.28 - ii * 0.24) / 0.34));
              ln.style.opacity = lk.toFixed(3);
              gsap.set(ln, { x: (1 - lk) * -14 });
            });
          }
        }

        // Partículas micro-bokeh solo cuando hay escena gráfica visible
        partLayer.style.opacity = hayEscenaActiva ? "1" : "0";
        if (hayEscenaActiva) {
          for (const pt of particulas) {
            const px = ((pt.x0 + pt.vx * t) % CFG.ancho + CFG.ancho) % CFG.ancho;
            const py = ((pt.y0 + pt.vy * t) % CFG.alto + CFG.alto) % CFG.alto;
            pt.el.style.transform = `translate(${px.toFixed(1)}px, ${py.toFixed(1)}px)`;
            pt.el.style.opacity = pt.op.toFixed(2);
          }
        }
      }
"""
