"""Escenas a medida (Three.js / SVG) que el motor `frases` no tiene: se arman como composición HyperFrames
propia y se renderizan a un clip MP4 que después entra al `plan-montaje.json` como cualquier clip.

Agregado el 10/12/2026 para el episodio largo #2 («la persona en el circuito»). No cambia ninguna escena vieja:
`compaginar.py`, `estilo_v3.py` y `escena_frases.py` siguen igual.

Escenas incluidas (plantillas en `herramientas/escenas_medida/`):
  circuito3d  anillo 3D con un hueco; pasos 1–7 (aparece, pedidos que corren, se abre en línea recta, el caso raro
              se cae, entra la persona violeta, el anillo se cierra violeta, acercamiento a la persona)
  escalera3d  cinco escalones 3D de papel con el robot y la persona violeta; pasos 0–7
  matriz      matriz 2×2 dibujada a mano (¿se deshace? × ¿cuánto cuesta?); pasos 0–4
Una plantilla de otra carpeta también sirve (`"plantilla": "ruta/al/archivo.html"`), p. ej. pantallas redibujadas
propias de un episodio.

Uso (desde la raíz del proyecto):
  python3 herramientas/escena_medida.py <ep>/edicion/escenas.json            # renderiza las que falten
  python3 herramientas/escena_medida.py <ep>/edicion/escenas.json --cuadros  # solo cuadros de control (PNG)
  python3 herramientas/escena_medida.py <ep>/edicion/escenas.json --solo e22 --forzar

`escenas.json` = lista de trabajos:
  {"id": "e22", "escena": "circuito3d", "paso": 1, "dur": 2.4, "texto": "un error de *diseño*",
   "etiqueta": "", "fondo": "oscuro", "desde": 0, "salida": "escenas/e22-circuito3d-p1.mp4"}
(`salida` relativa a la carpeta del episodio; `desde` adelanta la animación N segundos; los demás campos los lee
la plantilla).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import config

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLAS = RAIZ / "herramientas" / "escenas_medida"
FUENTES = RAIZ / "herramientas" / "plantilla_edicion" / "fuentes"
HYPERFRAMES_VER = "0.9.106"  # la misma que compaginar.py

TEMAS = {
    "claro": {"fondo": "#f3eee5", "tinta": "#141414", "acento": "#e1192d", "suave": "#6b645a"},
    "oscuro": {"fondo": "#070707", "tinta": "#f5f5f5", "acento": "#ff2a3d", "suave": "#9a948a"},
}
VIOLETA = config.ACENTO


def _texto_html(texto: str) -> str:
    """`*palabra*` → énfasis; cada palabra en su <span> para que entre escalonada."""
    pals: list[list] = []
    for parte in re.split(r"(\*[^*]+\*)", texto or ""):
        if not parte:
            continue
        enf = parte.startswith("*") and parte.endswith("*")
        for w in (parte[1:-1] if enf else parte).split():
            if pals and not re.search(r"\w", w):  # «,» «.» «?» sueltos se pegan a la palabra anterior
                pals[-1][0] += w
            else:
                pals.append([w, enf])
    return " ".join(f'<span class="w{" enf" if e else ""}">{html.escape(w)}</span>' for w, e in pals)


def armar_html(trabajo: dict, ep: Path) -> str:
    plantilla = trabajo.get("plantilla")
    ruta = (ep / plantilla) if plantilla else (PLANTILLAS / f"{trabajo['escena']}.html")
    if not ruta.is_file():
        sys.exit(f"No encuentro la plantilla de «{trabajo.get('escena')}»: {ruta}")
    cuerpo = ruta.read_text(encoding="utf-8")
    tema = TEMAS[trabajo.get("fondo", "claro")]
    cfg = {**trabajo, "tema": tema, "violeta": VIOLETA}
    dur = float(trabajo["dur"])
    pos = trabajo.get("pos_texto", "izquierda")
    etiqueta = trabajo.get("etiqueta") or ""
    return f"""<!doctype html>
<html lang="es" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>Escena a medida · {html.escape(trabajo['id'])}</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "Jakarta"; src: url("fuentes/jakarta-600.woff2") format("woff2"); font-weight: 600; font-display: block; }}
      @font-face {{ font-family: "Jakarta"; src: url("fuentes/jakarta-800.woff2") format("woff2"); font-weight: 800; font-display: block; }}
      @font-face {{ font-family: "JetMono"; src: url("fuentes/jetbrains-500.woff2") format("woff2"); font-weight: 500; font-display: block; }}
      :root {{ --fondo: {tema['fondo']}; --tinta: {tema['tinta']}; --acento: {tema['acento']}; --suave: {tema['suave']}; --violeta: {VIOLETA}; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: var(--fondo); }}
      #root {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; background: var(--fondo);
               font-family: "Jakarta", -apple-system, sans-serif; color: var(--tinta); }}
      .papel::after {{ content: ""; position: absolute; inset: 0; pointer-events: none;
        background: radial-gradient(80% 60% at 50% 50%, rgba(255,255,255,.35), rgba(0,0,0,0) 70%); }}
      #txt {{ position: absolute; z-index: 20; max-width: 760px; }}
      #txt.pos-izquierda {{ left: 120px; top: 50%; transform: translateY(-50%); }}
      #txt.pos-arriba {{ left: 120px; right: 120px; top: 90px; max-width: none; }}
      #txt.pos-abajo {{ left: 120px; right: 120px; bottom: 110px; max-width: none; }}
      #txt .etq {{ display: inline-block; font-weight: 600; font-size: 30px; letter-spacing: .04em; padding: 8px 22px;
                   border-radius: 999px; background: var(--tinta); color: var(--fondo); margin-bottom: 26px; opacity: 0; }}
      #txt .tit {{ font-weight: 800; font-size: 92px; line-height: 1.02; letter-spacing: -0.02em; }}
      #txt .w {{ display: inline-block; opacity: 0; }}
      #txt .enf {{ color: var(--acento); }}
      #txt.violeta .enf {{ color: var(--violeta); }}
    </style>
  </head>
  <body>
    <div id="root" class="papel" data-composition-id="main" data-start="0" data-duration="{dur:.3f}" data-width="1920" data-height="1080">
{cuerpo}
      <div id="txt" class="pos-{html.escape(pos)}{' violeta' if trabajo.get('acento_violeta') else ''}">
        {f'<div class="etq">{html.escape(etiqueta)}</div><br/>' if etiqueta else ''}
        <div class="tit">{_texto_html(trabajo.get('texto', ''))}</div>
      </div>
    </div>
    <script>
      window.CFG = {json.dumps(cfg, ensure_ascii=False)};
      window.__timelines = window.__timelines || {{}};
      // Texto: entra palabra por palabra en los primeros 0,6 s (o en `texto_t` si viene).
      window.dibujarTexto = function (t) {{
        const t0 = Number(CFG.texto_t || 0.12);
        const ws = document.querySelectorAll("#txt .w");
        ws.forEach((w, i) => {{
          const k = Math.min(1, Math.max(0, (t - t0 - i * 0.09) / 0.28));
          const e = 1 - Math.pow(1 - k, 3);
          w.style.opacity = e.toFixed(3);
          w.style.transform = `translateY(${{(1 - e) * 26}}px) scale(${{w.classList.contains("enf") ? 1 + (1 - e) * 0.25 : 1}})`;
        }});
        const etq = document.querySelector("#txt .etq");
        if (etq) etq.style.opacity = Math.min(1, Math.max(0, (t - 0.05) / 0.25)).toFixed(3);
      }};
    </script>
    <script type="module">
      // La plantilla define window.prepararEscena (async, opcional) y window.dibujarEscena(t).
      await (window.prepararEscena ? window.prepararEscena(window.CFG) : Promise.resolve());
      const reloj = {{ t: 0 }};
      const desde = Number(window.CFG.desde || 0);
      const dibujar = (t) => {{ window.dibujarTexto(t); window.dibujarEscena && window.dibujarEscena(t + desde, window.CFG); }};
      const tl = gsap.timeline({{ paused: true }});
      tl.to(reloj, {{ t: {dur:.3f}, duration: {dur:.3f}, ease: "none", onUpdate: () => dibujar(reloj.t) }}, 0);
      dibujar(0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""


def preparar_proyecto(trabajo: dict, ep: Path, base: Path) -> Path:
    d = base / trabajo["id"]
    if d.exists():
        shutil.rmtree(d)
    (d / "fuentes").mkdir(parents=True)
    for f in FUENTES.iterdir():
        if f.suffix in (".woff2", ".js"):
            shutil.copy2(f, d / "fuentes" / f.name)
    # Imágenes que pida la plantilla (logos, íconos): se copian al proyecto con su nombre.
    for clave in ("imagenes",):
        for rel in trabajo.get(clave) or []:
            src = (ep / rel).resolve()
            if src.is_file():
                (d / "img").mkdir(exist_ok=True)
                shutil.copy2(src, d / "img" / src.name)
            else:
                print(f"  ⚠ {trabajo['id']}: falta la imagen {rel}")
    (d / "index.html").write_text(armar_html(trabajo, ep), encoding="utf-8")
    (d / "package.json").write_text(json.dumps({"name": f"escena-{trabajo['id']}", "private": True, "type": "module"}) + "\n")
    return d


def npx(*args: str, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(["npx", "--yes", f"hyperframes@{HYPERFRAMES_VER}", *args], capture_output=True, text=True,
                          timeout=timeout)


def main() -> None:
    ap = argparse.ArgumentParser(description="Renderiza escenas a medida (Three.js / SVG) a clips MP4.")
    ap.add_argument("escenas", type=Path, help="<ep>/edicion/escenas.json")
    ap.add_argument("--cuadros", action="store_true", help="Solo cuadros de control (PNG), sin renderizar video")
    ap.add_argument("--solo", default="", help="ids separados por coma")
    ap.add_argument("--forzar", action="store_true", help="Rehacer aunque el MP4 ya exista")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    ep = args.escenas.resolve().parent.parent
    trabajos = json.loads(args.escenas.read_text(encoding="utf-8"))
    if args.solo:
        ids = set(args.solo.split(","))
        trabajos = [t for t in trabajos if t["id"] in ids]
    base = ep / "edicion" / "escenas-proyectos"
    for tr in trabajos:
        salida = ep / tr["salida"]
        if not args.cuadros and salida.is_file() and not args.forzar:
            print(f"· {tr['id']}: ya está ({salida.name})")
            continue
        d = preparar_proyecto(tr, ep, base)
        if args.cuadros:
            dur = float(tr["dur"])
            ats = ",".join(f"{x:.2f}" for x in (0.35, dur * 0.5, max(0.4, dur - 0.1)))
            out = ep / "edicion" / "revision" / "escenas" / tr["id"]
            r = npx("snapshot", str(d), "--at", ats, "--no-end", "--output", str(out), timeout=300)
            ok = r.returncode == 0
            print(f"{'✓' if ok else '✗'} {tr['id']} cuadros → {out.relative_to(ep)}" + ("" if ok else f"\n{(r.stderr or r.stdout)[-1500:]}"))
            continue
        salida.parent.mkdir(parents=True, exist_ok=True)
        r = npx("render", str(d), "--fps", "60", "--workers", str(args.workers), "--output", str(salida))
        if r.returncode != 0 or not salida.is_file():
            sys.exit(f"✗ {tr['id']}: falló el render\n{(r.stderr or r.stdout)[-2000:]}")
        print(f"✓ {tr['id']} → {tr['salida']}")


if __name__ == "__main__":
    main()
