"""Escena `frases` (v6, 09/12/2026): texto cinético palabra por palabra sincronizado con la voz + objeto
literal animado + transiciones entre beats (corte, desenfoque, zoom_a_traves, empuje, glitch, sello).

Se engancha en `estilo_v3.py` (HTML, CSS y JS) y en `compaginar.py` (tiempos desde `audio/palabras.json`).
Temas: marca, cartoon, documental, collage, infografia, tutorial, respuesta (ver skill produccion-video → 04-estilos.md).

Ejemplo de escena en `plan-montaje.json`:
{
  "tipo": "frases", "tema": "collage",
  "beats": [
    {"voz": "una API es simplemente", "texto": "Una API es *simple*", "fondo": "claro"},
    {"voz": "el mozo de un restaurante", "texto": "el *mozo*", "objeto": "recortes/personaje-mozo.png",
     "anim": "rebote", "entrada": "zoom_a_traves"},
    {"voz": "ni a pelear con el chef", "texto": "ni pelear con el *chef*",
     "capas": [{"imagen": "composiciones/07-cocina-capa-00.png", "anim": "fija"},
               {"imagen": "composiciones/07-cocina-capa-01.png", "anim": "caer", "t": 0.3}],
     "entrada": "empuje", "fondo": "oscuro", "sello": "NO"}
  ]
}
"""
from __future__ import annotations

import html
import re
import unicodedata

import config

_ACENTO_MARCA = config.ACENTO

TEMAS = {
    # tema: {fondo: (bg, texto, acento, fuente_normal, fuente_enfasis)}
    "marca": {
        "oscuro": (
            f"radial-gradient(120% 90% at 50% 40%, color-mix(in srgb, {_ACENTO_MARCA} 26%, #090a12) 0%, #05060c 64%)",
            "#f4f2ff",
            _ACENTO_MARCA,
            "sans",
            "sans",
        ),
        "claro": (
            f"radial-gradient(120% 90% at 50% 40%, #ffffff 0%, color-mix(in srgb, {_ACENTO_MARCA} 10%, #f1f0f5) 72%)",
            "#0d0b14",
            _ACENTO_MARCA,
            "sans",
            "sans",
        ),
    },
    "cartoon": {
        "claro": ("radial-gradient(100% 80% at 50% 40%, #fffdf4 0%, #ffefc7 78%)", "#14162b", "#ff4d3d", "sans", "cond"),
        "oscuro": ("radial-gradient(100% 80% at 50% 40%, #242952 0%, #111328 74%)", "#fffdf4", "#ffd43b", "sans", "cond"),
    },
    "documental": {
        "oscuro": ("radial-gradient(95% 75% at 50% 45%, #23201b 0%, #0d0c0a 75%)", "#f3eee2", "#d9a441", "serif", "sans"),
        "claro": ("radial-gradient(95% 75% at 50% 45%, #f7f2e6 0%, #e6ddcb 78%)", "#1b1814", "#9e5c1f", "serif", "sans"),
    },
    "collage": {
        "claro": ("#f3eee5", "#141414", "#e1192d", "sans", "sans"),
        "oscuro": ("radial-gradient(90% 70% at 50% 45%, #1a1a1a 0%, #050505 70%)", "#f5f5f5", "#ff2a3d", "sans", "sans"),
    },
    "infografia": {
        "claro": ("#e4e4e4", "#1a1a1a", "#6d28ff", "serif", "sans"),
        "oscuro": ("#1b1726", "#f1eefa", "#b388ff", "serif", "sans"),
    },
    "tutorial": {
        "claro": ("radial-gradient(70% 50% at 80% 85%, #c9d8ff 0%, rgba(201,216,255,0) 60%), radial-gradient(60% 40% at 10% 20%, #dfe7ff 0%, rgba(223,231,255,0) 60%), #eef2fb", "#101828", "#2f6bff", "sans", "sans"),
        "oscuro": ("#0b1020", "#eef2ff", "#5b8cff", "sans", "sans"),
    },
    "respuesta": {
        "oscuro": ("radial-gradient(90% 70% at 50% 35%, #0d2417 0%, #06110b 70%)", "#e9fff1", "#3dff8a", "cond", "cond"),
        "claro": ("radial-gradient(90% 70% at 50% 35%, #2a0c12 0%, #12060a 70%)", "#fff0f2", "#ff3b4e", "cond", "cond"),
    },
}
FONDO_DEFECTO = {
    "marca": "oscuro",
    "cartoon": "claro",
    "documental": "oscuro",
    "collage": "claro",
    "infografia": "claro",
    "tutorial": "claro",
    "respuesta": "oscuro",
}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", str(t).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ%$]+", "", t)


def _palabras_texto(texto: str) -> list[tuple[str, bool]]:
    """Separa el texto en palabras marcando el énfasis (*así*)."""
    out: list[tuple[str, bool]] = []
    for parte in re.split(r"(\*[^*]+\*)", texto or ""):
        if not parte:
            continue
        enf = parte.startswith("*") and parte.endswith("*")
        ws = parte.strip("*").split()
        # Signos pegados a la palabra anterior («*API*?» → «API?»), no como palabra suelta.
        if ws and out and not enf and not parte[0].isspace():
            out[-1] = (out[-1][0] + ws.pop(0), out[-1][1])
        for w in ws:
            out.append((w, enf))
    return out


def resolver_beats(esc: dict, palabras: list[dict], start: float, dur: float) -> None:
    """Calcula t_ini/t_fin de cada beat (relativos a la escena) y el momento de cada palabra en pantalla.

    Prioridad: `t` explícito (segundos desde el inicio de la escena) → frase `voz` buscada en palabras.json
    dentro de la ventana de la escena → reparto parejo.
    """
    beats = esc.get("beats") or []
    if not beats:
        return
    ventana = [p for p in palabras if start - 0.25 <= float(p["ini"]) < start + dur + 0.05]
    tokens = [_norm(p["texto"]) for p in ventana]
    cursor = 0
    inicios: list[float | None] = []
    for b in beats:
        t = b.get("t")
        if t is not None:
            inicios.append(float(t))
            continue
        voz = [_norm(w) for w in str(b.get("voz") or "").split() if _norm(w)]
        hallado = None
        if voz and tokens:
            clave = voz[:3]
            for i in range(cursor, len(tokens) - len(clave) + 1):
                if tokens[i:i + len(clave)] == clave:
                    hallado = i
                    break
            if hallado is None:  # tolera un error de Whisper: busca solo la primera palabra
                for i in range(cursor, len(tokens)):
                    if tokens[i] == voz[0]:
                        hallado = i
                        break
        if hallado is not None:
            inicios.append(max(0.0, float(ventana[hallado]["ini"]) - start - 0.06))
            cursor = hallado + 1
        else:
            inicios.append(None)
    # Rellenar huecos con reparto parejo entre vecinos conocidos
    n = len(beats)
    if inicios[0] is None:
        inicios[0] = 0.0
    for i in range(n):
        if inicios[i] is None:
            j = i
            while j < n and inicios[j] is None:
                j += 1
            fin_conocido = inicios[j] if j < n else dur
            ini_conocido = inicios[i - 1]
            paso = (fin_conocido - ini_conocido) / (j - i + 1)
            for k in range(i, j):
                inicios[k] = ini_conocido + paso * (k - i + 1)
    inicios[0] = 0.0  # el primer beat arranca con la escena
    for i, b in enumerate(beats):
        b["t_ini"] = round(inicios[i], 3)
        b["t_fin"] = round(inicios[i + 1] if i + 1 < n else dur, 3)
        # Palabras en pantalla: cada una aparece cuando la voz la dice (si coincide), si no, escalonadas
        abs_ini, abs_fin = start + b["t_ini"], start + b["t_fin"]
        voz_beat = [p for p in palabras if abs_ini - 0.1 <= float(p["ini"]) < abs_fin]
        usados = 0
        tiempos = []
        previo = b["t_ini"] + 0.04
        # `espera_max` (beat o escena, opcional): el texto no espera más de N s a que la voz diga la palabra clave;
        # si la palabra llega tarde, aparece igual escalonada desde el arranque del beat (evita pantallas vacías).
        espera = b.get("espera_max", esc.get("espera_max"))
        for k_w, (w, _enf) in enumerate(_palabras_texto(b.get("texto") or "")):
            nw = _norm(w)
            t_w = None
            for k in range(usados, len(voz_beat)):
                if _norm(voz_beat[k]["texto"]) == nw:
                    t_w = float(voz_beat[k]["ini"]) - start
                    usados = k + 1
                    break
            if t_w is None:
                t_w = previo + 0.12
            if espera is not None:
                t_w = min(t_w, b["t_ini"] + float(espera) + 0.18 * k_w)
            t_w = max(b["t_ini"], min(t_w, b["t_fin"] - 0.2))
            tiempos.append(round(t_w, 3))
            previo = t_w
        b["w_t"] = tiempos


def render_html(esc: dict, fmt: str) -> str:
    eid = html.escape(esc["id"])
    tema = esc.get("tema") if esc.get("tema") in TEMAS else "marca"
    es_vert = fmt != "16x9"
    partes = [f'      <div id="{eid}" class="escena-capa esc-frases tema-{tema} {"fr-vert" if es_vert else "fr-hor"}">']
    for i, b in enumerate(esc.get("beats") or []):
        fondo = b.get("fondo") or FONDO_DEFECTO[tema]
        bg, txt, acento, f_norm, f_enf = TEMAS[tema].get(fondo, TEMAS[tema][FONDO_DEFECTO[tema]])
        capas = b.get("capas_rel") or ([{"rel": b["objeto_rel"], "anim": b.get("anim"), "t": b.get("objeto_t")}]
                                        if b.get("objeto_rel") else [])
        tiene_obj = bool(capas)
        pos_t = html.escape(str(b.get("pos_texto") or ("arriba" if es_vert and tiene_obj else "centro")))
        pos_o = html.escape(str(b.get("pos_objeto") or ("abajo" if es_vert else "derecha")))
        clases = f"fr-beat fr-{fondo} {'fr-con-obj' if tiene_obj else 'fr-solo-txt'} fr-txt-{pos_t} fr-obj-{pos_o}"
        if b.get("capas_rel"):
            clases += " fr-capas"  # capas a lienzo completo: cada una ya viene en su lugar
        # Placa detrás del texto cuando va sobre una ilustración de fondo completo (primera capa opaca, jpg).
        fondo_opaco = bool(b.get("capas_rel")) and str(b["capas_rel"][0].get("rel", "")).lower().endswith((".jpg", ".jpeg"))
        if b.get("placa_texto", fondo_opaco):
            clases += " fr-placa"
        if b.get("sello") and not tiene_obj:
            clases += " fr-con-sello"  # el texto sube y el sello baja para no pisarse
        if b.get("contador") and not tiene_obj:
            clases += " fr-con-contador"  # reserva zona propia al contador grande
        estilo = f"--fr-bg:{bg};--fr-tx:{txt};--fr-ac:{acento};"
        palabras = []
        for k, (w, enf) in enumerate(_palabras_texto(b.get("texto") or "")):
            fam = f_enf if enf else f_norm
            palabras.append(f'<span class="fr-w fr-f-{fam}{" fr-enf" if enf else ""}" data-k="{k}">{html.escape(w)}</span>')
        etiqueta = html.escape(str(b.get("etiqueta") or ""))
        partes.append(f'        <div class="{clases}" data-i="{i}" style="{estilo}">')
        partes.append('          <div class="fr-bg" data-layout-ignore></div>')
        if etiqueta:
            partes.append(f'          <div class="fr-etiqueta">{etiqueta}</div>')
        if tiene_obj:
            imgs = "".join(f'<img class="fr-obj" data-c="{c}" src="{html.escape(cp["rel"])}" alt="" />' for c, cp in enumerate(capas))
            sello_obj = f'<div class="fr-sello">{html.escape(str(b["sello"]))}</div>' if b.get("sello") else ""
            partes.append(f'          <div class="fr-obj-wrap">{imgs}{sello_obj}</div>')
        if b.get("contador"):
            c = b["contador"]
            partes.append(
                f'          <div class="fr-contador" data-desde="{float(c.get("desde", 0))}" data-hasta="{float(c.get("hasta", 0))}" '
                f'data-dec="{int(c.get("decimales", 0))}" data-pre="{html.escape(str(c.get("prefijo", "")))}" '
                f'data-suf="{html.escape(str(c.get("sufijo", "")))}"></div>'
            )
        partes.append(f'          <div class="fr-txt">{" ".join(palabras)}</div>')
        if b.get("sello") and not tiene_obj:
            partes.append(f'          <div class="fr-sello">{html.escape(str(b["sello"]))}</div>')
        partes.append('        </div>')
    partes.append('      </div>')
    return "\n".join(partes)


def css(fmt: str) -> str:
    vert = fmt != "16x9"
    tx = 88 if vert else 128
    tx_solo = 104 if vert else 176
    base = f"""
      /* ===== Escena frases (v6) ===== */
      .esc-frases {{ overflow: hidden; }}
      .esc-frases .fr-beat {{ position: absolute; inset: 0; display: none; will-change: transform, opacity, filter; }}
      .esc-frases .fr-bg {{ position: absolute; inset: -4%; z-index: 0; background: var(--fr-bg); }}
      .tema-infografia .fr-claro .fr-bg::after {{ content: ""; position: absolute; inset: 0;
        background-image: linear-gradient(rgba(0,0,0,.055) 1px, transparent 1px), linear-gradient(90deg, rgba(0,0,0,.055) 1px, transparent 1px);
        background-size: 54px 54px; }}
      .tema-collage .fr-claro .fr-bg::after {{ content: ""; position: absolute; inset: 0;
        background: radial-gradient(80% 60% at 50% 50%, rgba(255,255,255,.55), rgba(0,0,0,0) 70%); }}
      .tema-respuesta .fr-bg::after {{ content: ""; position: absolute; inset: 0;
        background-image: linear-gradient(rgba(61,255,138,.05) 1px, transparent 1px); background-size: 100% 6px; }}
      .tema-documental .fr-bg::after {{ content: ""; position: absolute; inset: 0;
        background: radial-gradient(85% 75% at 50% 50%, rgba(0,0,0,0) 45%, rgba(0,0,0,.46) 100%); }}
      .tema-cartoon .fr-claro .fr-bg::after {{ content: ""; position: absolute; inset: 0;
        background-image: radial-gradient(rgba(20,22,43,.075) 2px, transparent 2px); background-size: 28px 28px; }}
      .tema-cartoon .fr-w {{ text-shadow: 0 5px 0 rgba(20,22,43,.16); }}
      .tema-cartoon .fr-oscuro .fr-w {{ text-shadow: 0 6px 0 rgba(0,0,0,.45); }}
      .esc-frases .fr-txt {{ position: absolute; z-index: 2; color: var(--fr-tx); font-family: "Jakarta", sans-serif;
        font-weight: 800; font-size: {tx}px; line-height: 1.06; letter-spacing: -0.035em; text-align: center;
        display: flex; flex-wrap: wrap; justify-content: center; align-content: center; gap: 0 0.26em; }}
      .esc-frases .fr-solo-txt .fr-txt {{ font-size: {tx_solo}px; }}
      .esc-frases .fr-w {{ display: inline-block; opacity: 0; will-change: transform, opacity, filter; }}
      .esc-frases .fr-f-serif {{ font-family: Georgia, "Times New Roman", serif; font-style: italic; font-weight: 400; letter-spacing: -0.01em; }}
      .esc-frases .fr-f-cond {{ text-transform: uppercase; letter-spacing: -0.02em; transform-origin: 50% 60%; }}
      .esc-frases .fr-enf {{ color: var(--fr-ac); }}
      .esc-frases .fr-oscuro .fr-enf {{ text-shadow: 0 0 34px color-mix(in srgb, var(--fr-ac) 70%, transparent); }}
      .tema-respuesta .fr-w {{ text-shadow: 0 0 26px color-mix(in srgb, var(--fr-ac) 45%, transparent); }}
      .esc-frases .fr-obj-wrap {{ position: absolute; display: flex; align-items: center; justify-content: center; }}
      .esc-frases .fr-obj {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; will-change: transform, opacity;
        filter: drop-shadow(0 34px 38px rgba(0,0,0,.28)); }}
      .esc-frases .fr-oscuro .fr-obj {{ filter: drop-shadow(0 0 46px color-mix(in srgb, var(--fr-ac) 35%, transparent)) drop-shadow(0 30px 40px rgba(0,0,0,.6)); }}
      .esc-frases .fr-etiqueta {{ position: absolute; z-index: 2; left: 50%; top: {12 if vert else 8}%; transform: translateX(-50%);
        font-family: "JetMono", monospace; font-size: {28 if vert else 28}px; letter-spacing: .16em; text-transform: uppercase;
        white-space: nowrap; color: var(--fr-ac); padding: 10px 22px; border: 2px solid color-mix(in srgb, var(--fr-ac) 60%, transparent); border-radius: 999px; }}
      .esc-frases .fr-contador {{ position: absolute; z-index: 2; left: 0; right: 0; text-align: center; color: var(--fr-ac);
        font-family: "Jakarta", sans-serif; font-weight: 800; font-size: {220 if vert else 220}px; letter-spacing: -0.05em;
        top: {52 if vert else 44}%; }}
      .esc-frases .fr-sello {{ position: absolute; z-index: 3; left: 50%; top: {58 if vert else 58}%; opacity: 0;
        font-family: "Jakarta", sans-serif; font-weight: 800; font-size: {112 if vert else 110}px; letter-spacing: .04em;
        color: var(--fr-ac); border: 12px solid var(--fr-ac); border-radius: 22px; padding: 4px 34px; text-transform: uppercase; }}
      .esc-frases .fr-obj-wrap .fr-sello {{ top: 50%; z-index: 3; background: color-mix(in srgb, var(--fr-bg, #fff) 55%, transparent); }}
      .esc-frases .fr-beat.fr-placa .fr-txt {{ z-index: 4; color: #fff; left: 50%; right: auto; width: max-content; max-width: 84%;
        height: auto; transform: translateX(-50%); padding: 18px 40px 24px; border-radius: 28px;
        background: rgba(12, 10, 22, .72); box-shadow: 0 18px 50px rgba(0,0,0,.35); font-size: {int(tx * 0.72)}px; }}
      .esc-frases .fr-placa .fr-enf {{ text-shadow: none; }}
      .esc-frases .fr-beat.fr-con-sello .fr-txt {{ top: {20 if vert else 10}%; height: {28 if vert else 42}%; }}
      .esc-frases .fr-beat.fr-con-sello .fr-sello {{ top: {58 if vert else 64}%; }}
      .esc-frases .fr-beat.fr-con-contador .fr-txt {{ top: {20 if vert else 10}%; height: {26 if vert else 30}%; }}
      .esc-frases .fr-beat.fr-con-contador .fr-contador {{ top: {50 if vert else 45}%; }}
"""
    extra = (f"""
      .fr-vert .fr-txt {{ left: 11%; right: 11%; }}
      .fr-vert .fr-txt-arriba .fr-txt {{ top: 18%; height: 22%; }}
      .fr-vert .fr-txt-centro .fr-txt {{ top: 28%; height: 36%; }}
      .fr-vert .fr-txt-abajo .fr-txt {{ top: 64%; height: 20%; }}
      .fr-vert .fr-obj-wrap {{ left: 9%; right: 9%; top: 39%; height: 46%; }}
      .fr-vert .fr-obj-arriba .fr-obj-wrap {{ top: 12%; height: 46%; }}
      .fr-vert .fr-obj-centro .fr-obj-wrap {{ top: 27%; height: 46%; }}
      .fr-vert .fr-capas .fr-obj-wrap {{ left: 0; right: 0; top: 0; height: 100%; }}
""" if vert else """
      .fr-hor .fr-solo-txt .fr-txt { left: 10%; right: 10%; top: 22%; height: 56%; }
      .fr-hor .fr-con-obj .fr-txt { left: 6%; width: 46%; top: 18%; height: 64%; justify-content: flex-start; text-align: left; }
      .fr-hor .fr-con-obj.fr-obj-izquierda .fr-txt { left: auto; right: 6%; }
      .fr-hor .fr-obj-wrap { left: 54%; width: 40%; top: 14%; height: 72%; }
      .fr-hor .fr-obj-izquierda .fr-obj-wrap { left: 6%; }
      .fr-hor .fr-obj-centro .fr-obj-wrap { left: 28%; width: 44%; top: 30%; height: 62%; }
      .fr-hor .fr-obj-centro .fr-txt { left: 8%; right: 8%; width: auto; top: 6%; height: 26%; justify-content: center; text-align: center; }
      .fr-hor .fr-txt-abajo .fr-txt { top: 70%; height: 22%; }
      .fr-hor .fr-capas .fr-obj-wrap { left: 0; width: 100%; top: 0; height: 100%; }
""")
    return base + extra


JS = r"""
      // ===== Escena frases (v6): beats con texto cinético, objeto literal y transiciones =====
      const easeOutBack = (x) => { const c1 = 1.70158, c3 = c1 + 1, k = clamp(x); return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); };
      const easeInCubic = (x) => Math.pow(clamp(x), 3);
      const easeOutBounce = (x) => {
        let k = clamp(x); const n1 = 7.5625, d1 = 2.75;
        if (k < 1 / d1) return n1 * k * k;
        if (k < 2 / d1) { k -= 1.5 / d1; return n1 * k * k + 0.75; }
        if (k < 2.5 / d1) { k -= 2.25 / d1; return n1 * k * k + 0.9375; }
        k -= 2.625 / d1; return n1 * k * k + 0.984375;
      };
      const FR_PRE = { corte: 0, sello: 0, desenfoque: 0, glitch: 0, zoom_a_traves: 0, empuje: 0.2 };
      const FR_POST = { corte: 0, sello: 0, desenfoque: 0.22, glitch: 0, zoom_a_traves: 0, empuje: 0.25 };

      function renderFrases(esc, el, localT) {
        const beats = esc.beats || [];
        const nodos = el.querySelectorAll(".fr-beat");
        beats.forEach((b, i) => {
          const be = nodos[i];
          if (!be) return;
          const nb = beats[i + 1];
          const ent = i === 0 ? "corte" : (b.entrada || "desenfoque");
          const sal = nb ? (nb.entrada || "desenfoque") : "corte";
          const tin = b.t_ini, tout = b.t_fin;
          if (localT < tin - (FR_PRE[ent] || 0) || localT >= tout + (FR_POST[sal] || 0)) {
            be.style.display = "none";
            return;
          }
          be.style.display = "block";
          let op = 1, sc = 1, x = 0, bl = 0, gl = 0;
          const W = CFG.ancho;
          // Entrada
          if (ent === "desenfoque") {
            const k = easeOutExpo(clamp((localT - tin) / 0.3));
            op = k; bl = (1 - k) * 16; sc *= 1.05 - 0.05 * k;
          } else if (ent === "zoom_a_traves") {
            const k = easeOutExpo(clamp((localT - tin) / 0.45));
            op = clamp((localT - tin) / 0.1); sc *= 0.7 + 0.3 * k; bl = (1 - k) * 10;
          } else if (ent === "empuje") {
            const k = easeInOutCubic(clamp((localT - (tin - 0.2)) / 0.45));
            x += (1 - k) * W * 1.08; bl = Math.sin(k * Math.PI) * 7;
          } else if (ent === "glitch") {
            gl = Math.max(gl, 1 - clamp((localT - tin) / 0.32));
          }
          // Salida (la define la entrada del beat siguiente)
          if (sal === "desenfoque" && localT > tout) {
            const k = clamp((localT - tout) / 0.22);
            op *= 1 - k; bl += k * 12;
          } else if (sal === "zoom_a_traves" && localT > tout - 0.34) {
            const k = easeInCubic(clamp((localT - (tout - 0.34)) / 0.34));
            sc *= 1 + 5.5 * k; bl += k * 5; op *= 1 - clamp((localT - (tout - 0.1)) / 0.1);
          } else if (sal === "empuje" && localT > tout - 0.2) {
            const k = easeInOutCubic(clamp((localT - (tout - 0.2)) / 0.45));
            x -= k * W * 1.08; bl += Math.sin(k * Math.PI) * 7;
          } else if (sal === "glitch" && localT > tout - 0.14) {
            gl = Math.max(gl, clamp((localT - (tout - 0.14)) / 0.14));
          }
          // Cámara viva: deriva suave para que ningún beat quede quieto
          const vida = clamp((localT - tin) / Math.max(0.4, tout - tin));
          sc *= 1 + 0.06 * vida;
          const derivaY = -14 * vida;
          let jx = 0, jy = 0, filtro = bl > 0.3 ? `blur(${bl.toFixed(1)}px)` : "";
          if (gl > 0.02) {
            const f = Math.floor(localT * 60);
            jx = (rnd(f, 3) - 0.5) * 34 * gl; jy = (rnd(f, 9) - 0.5) * 10 * gl;
            const d = (6 + 10 * gl).toFixed(1);
            filtro += ` drop-shadow(-${d}px 0 rgba(255,30,80,${(0.85 * gl).toFixed(2)})) drop-shadow(${d}px 0 rgba(0,240,255,${(0.85 * gl).toFixed(2)}))`;
            if (rnd(f, 17) < 0.25 * gl) op *= 0.35;
          }
          // Sello: golpe con temblor
          const se = be.querySelector(".fr-sello");
          if (se) {
            const ts = tin + Number(b.sello_t != null ? b.sello_t : 0.5);
            const k = clamp((localT - ts) / 0.18);
            se.style.opacity = (localT >= ts ? 1 : 0).toString();
            gsap.set(se, { xPercent: -50, yPercent: -50, rotation: -13, scale: 2.4 - 1.4 * easeOutExpo(k) });
            if (localT >= ts && localT < ts + 0.16) { const f = Math.floor(localT * 60); jx += (rnd(f, 21) - 0.5) * 18; jy += (rnd(f, 23) - 0.5) * 18; }
          }
          be.style.opacity = clamp(op).toFixed(3);
          be.style.filter = filtro.trim() || "none";
          gsap.set(be, { x: x + jx, y: jy + derivaY, scale: sc });

          // Palabras: aparecen cuando la voz las dice
          const ws = be.querySelectorAll(".fr-w");
          ws.forEach((w, k) => {
            const tw = (b.w_t || [])[k] != null ? b.w_t[k] : tin;
            const p = easeOutExpo(clamp((localT - tw) / 0.3));
            const enf = w.classList.contains("fr-enf");
            w.style.opacity = p.toFixed(3);
            w.style.filter = (1 - p) * 12 > 0.3 ? `blur(${((1 - p) * 12).toFixed(1)}px)` : "none";
            gsap.set(w, { y: (1 - p) * 22, scale: enf ? 1 + 0.35 * (1 - easeOutBack(clamp((localT - tw) / 0.45))) : 1 });
          });

          // Objeto literal
          be.querySelectorAll(".fr-obj").forEach((ob, c) => {
            const capa = (b.capas || [])[c] || {};
            const tc = capa.t != null ? capa.t : (b.objeto_t != null ? b.objeto_t : 0.05 + c * 0.22);
            const to = tin + Number(tc);
            const lt = localT - to;
            const anim = capa.anim || b.anim || "rebote";
            let os = 1, oy = 0, orot = 0, oop = 1, ry = 0;
            if (anim === "rebote") { os = Math.max(0, easeOutBack(clamp(lt / 0.55))); oop = clamp(lt / 0.12); }
            else if (anim === "caer") { const k = easeOutBounce(clamp(lt / 0.8)); oy = (1 - k) * -CFG.alto * 0.7; orot = (1 - k) * -10; oop = lt >= 0 ? 1 : 0; }
            else if (anim === "crecer") { os = easeOutExpo(clamp(lt / 0.6)); oop = clamp(lt / 0.1); }
            else if (anim === "flotar") { oop = easeOutCubic(clamp(lt / 0.4)); oy = (1 - oop) * 40; }
            else if (anim === "rotar") { oop = clamp(lt / 0.3); os = 0.9 + 0.1 * easeOutExpo(clamp(lt / 0.5)); orot = lt * 38; }
            else if (anim === "giro3d") { oop = clamp(lt / 0.3); ry = Math.sin(lt * 1.25) * 32 + (1 - easeOutExpo(clamp(lt / 0.7))) * 120; }
            if (anim !== "rotar" && anim !== "fija" && lt > 0) { oy += Math.sin(lt * 1.6) * 10; orot += Math.sin(lt * 1.1) * 2.2; }
            ob.style.opacity = clamp(oop).toFixed(3);
            if (anim === "fija") { os = 1; oy = 0; orot = 0; oop = clamp(lt / 0.2); }
            gsap.set(ob, { y: oy, rotation: orot, rotationY: ry, scale: os, transformPerspective: 1200 });
          });

          // Contador
          const ct = be.querySelector(".fr-contador");
          if (ct) {
            const k = easeOutCubic(clamp((localT - tin - 0.1) / 1.1));
            const v = Number(ct.dataset.desde) + (Number(ct.dataset.hasta) - Number(ct.dataset.desde)) * k;
            ct.textContent = `${ct.dataset.pre}${v.toLocaleString("es-AR", { minimumFractionDigits: Number(ct.dataset.dec), maximumFractionDigits: Number(ct.dataset.dec) })}${ct.dataset.suf}`;
          }
        });
      }
"""
