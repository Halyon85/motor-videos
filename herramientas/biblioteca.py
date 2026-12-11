"""Biblioteca de todo lo reutilizable del canal (`biblioteca/`) · v2 (09/12/2026).

Cataloga clips de Flow, composiciones e imágenes de NB3, poses de personajes, fondos, archivo histórico, capturas,
material propio, prompts que funcionaron, voces, escenas a medida y referencias de estilo: con nombre
descriptivo, tipo, personajes, tags, el prompt y la herramienta que lo crearon, y registro de usos.

Usa enlaces duros (`os.link`) cuando el origen está en el mismo disco (0 bytes extra) y copia
normal como respaldo. Genera un índice legible para humanos y agentes en `biblioteca/INDICE.md`.

Uso:
  python3 herramientas/biblioteca.py agregar <clip.mp4> --nombre personaje-balcon-atardecer --categoria personaje-apertura --personajes Principal --tags balcon,atardecer,saludo --desc "El personaje mira la ciudad y gira hacia cámara" --origen 2026-12-05-agi-superinteligencia-bucle
  python3 herramientas/biblioteca.py listar
  python3 herramientas/biblioteca.py buscar --texto balcon --formato 9x16
  python3 herramientas/biblioteca.py usar personaje-balcon-atardecer 2026-01-15-mi-video
  Otros tipos (v2):
  biblioteca.py agregar <png> --tipo composicion --nombre mozo-entre-mesa-y-cocina --herramienta nb3 --prompt "..."
  biblioteca.py agregar --tipo prompt --nombre personaje-mozo-bandeja --herramienta flow --prompt "..." --desc "..."
  biblioteca.py buscar --tipo composicion --texto mozo
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path

import config

RAIZ = Path(__file__).resolve().parent.parent
DIR_BIB = RAIZ / "biblioteca"
DIR_CLIPS = DIR_BIB / "clips"
DIR_THUMBS = DIR_BIB / "miniaturas"
CATALOGO_PATH = DIR_BIB / "catalogo.json"
INDICE_PATH = DIR_BIB / "INDICE.md"

# tipo → carpeta dentro de biblioteca/ (los clips siguen en clips/<categoria>/)
TIPOS = {
    "clip": "clips",
    "composicion": "composiciones",
    "imagen": "imagenes",
    "pose": "personajes",
    "fondo": "fondos",
    "archivo": "archivo",
    "captura": "capturas",
    "propio": "material-propio",
    "prompt": "",          # solo texto: vive en el catálogo
    "voz": "voces",
    "escena": "escenas",
    "referencia": "referencias/estilos",
}
EXT_VIDEO = {".mp4", ".mov", ".webm", ".m4v"}
EXT_IMAGEN = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"}
EXT_AUDIO = {".wav", ".m4a", ".mp3", ".aac"}

CATEGORIAS_VALIDAS = (
    "personaje-apertura",
    "personaje-cierre",
    "personaje-reaccion",
    "elenco",
    "transicion",
    "broll-tech",
    "escena-3d",
)


def _slug(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower().strip()).strip("-")
    if not s:
        sys.exit("El nombre del clip no puede quedar vacío.")
    return s


def _vincular_o_copiar(origen: Path, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists() or destino.is_symlink():
        destino.unlink()
    try:
        os.link(origen, destino)
    except OSError:
        shutil.copy2(origen, destino)


def _inspeccionar_video(ruta: Path) -> dict:
    """Devuelve ancho, alto, formato (`9x16`/`16x9`/`1x1`) y duración usando `ffprobe` (sirve para imagen y audio)."""
    if ruta.suffix.lower() == ".svg":
        return {"ancho": 0, "alto": 0, "formato": "svg", "duracion": 0.0}
    r = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height:format=duration",
            "-of", "json", str(ruta),
        ],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)
    st = (info.get("streams") or [{}])[0]
    ancho = int(st.get("width") or 0)
    alto = int(st.get("height") or 0)
    dur = round(float((info.get("format") or {}).get("duration") or 0.0), 2)
    if ruta.suffix.lower() in EXT_IMAGEN:
        dur = 0.0
    fmt = "audio" if not ancho else ("16x9" if ancho > alto * 1.15 else ("9x16" if alto > ancho * 1.15 else "1x1"))
    return {"ancho": ancho, "alto": alto, "formato": fmt, "duracion": dur}


def _generar_miniatura(clip: Path, destino_jpg: Path, dur: float) -> str:
    if clip.suffix.lower() in EXT_AUDIO or clip.suffix.lower() == ".svg":
        return ""
    destino_jpg.parent.mkdir(parents=True, exist_ok=True)
    punto = min(max(0.4, dur * 0.45), max(0.2, dur - 0.2)) if dur else 0
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            *(["-ss", f"{punto:.2f}"] if dur else []), "-i", str(clip),
            "-vframes", "1", "-vf", "scale=420:-1", "-q:v", "3",
            str(destino_jpg),
        ],
        check=True,
    )
    return destino_jpg.relative_to(RAIZ).as_posix()


def _cargar_catalogo() -> list[dict]:
    if not CATALOGO_PATH.is_file():
        return []
    return json.loads(CATALOGO_PATH.read_text(encoding="utf-8"))


def _guardar_catalogo(items: list[dict]) -> None:
    DIR_BIB.mkdir(parents=True, exist_ok=True)
    items_ordenados = sorted(items, key=lambda x: (x.get("categoria", ""), x.get("id", "")))
    CATALOGO_PATH.write_text(
        json.dumps(items_ordenados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _escribir_indice_md(items_ordenados)


def _escribir_indice_md(items: list[dict]) -> None:
    lineas = [
        f"# Biblioteca reutilizable — {config.NOMBRE}",
        "",
        f"Actualizado: {date.today().strftime('%d/%m/%Y')} · Total: **{len(items)}** piezas.",
        "",
        "> Antes de generar algo nuevo (paso 3 y 5 de `produccion-video`), buscar acá si ya existe y sirve para esa "
        "frase: `biblioteca.py buscar --texto <idea>`. No repetir la misma pieza en dos episodios seguidos.",
        "",
    ]
    if not items:
        lineas.append("_Todavía no hay nada catalogado._")
    for tipo in TIPOS:
        grupo = [it for it in items if it.get("tipo", "clip") == tipo]
        if not grupo:
            continue
        lineas += [f"## {tipo} ({len(grupo)})", "",
                   "| ID | Categoría | Formato | Dur. | Personajes | Herramienta | Descripción | Usado en |",
                   "|---|---|---|---|---|---|---|---|"]
        for it in grupo:
            pers = ", ".join(it.get("personajes") or []) or "—"
            usos = ", ".join(it.get("usado_en") or []) or "sin usar"
            dur = f"{it['duracion']:.1f} s" if it.get("duracion") else "—"
            lineas.append(
                f"| `{it['id']}` | `{it.get('categoria', tipo)}` | {it.get('formato', '—')} | {dur} | {pers} | "
                f"{it.get('herramienta') or '—'} | {it.get('descripcion', '')} | {usos} |"
            )
        lineas.append("")
    INDICE_PATH.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def cmd_agregar(args: argparse.Namespace) -> None:
    tipo = args.tipo
    if tipo == "clip" and not args.categoria:
        sys.exit(f"Un clip necesita --categoria ({', '.join(CATEGORIAS_VALIDAS)}).")
    cid = _slug(args.nombre)
    cat = args.categoria or tipo
    meta = {"ancho": 0, "alto": 0, "formato": "texto", "duracion": 0.0}
    archivo_rel, thumb_rel = "", ""
    if args.archivo:
        origen = Path(args.archivo).resolve()
        if not origen.is_file():
            sys.exit(f"No existe el archivo {origen}.")
        meta = _inspeccionar_video(origen)
        ext = origen.suffix.lower()
        carpeta = DIR_CLIPS / cat if tipo == "clip" else DIR_BIB / TIPOS[tipo]
        destino = carpeta / f"{cid}{ext}"
        _vincular_o_copiar(origen, destino)
        archivo_rel = destino.relative_to(RAIZ).as_posix()
        thumb_rel = _generar_miniatura(destino, DIR_THUMBS / f"{cid}.jpg", meta["duracion"])
    elif tipo != "prompt":
        sys.exit("Falta el archivo (solo el tipo `prompt` va sin archivo).")

    items = _cargar_catalogo()
    previo = next((it for it in items if it.get("id") == cid), {})
    nuevo = {
        "id": cid,
        "tipo": tipo,
        "categoria": cat,
        "archivo": archivo_rel,
        "miniatura": thumb_rel,
        "formato": meta["formato"],
        "resolucion": f"{meta['ancho']}x{meta['alto']}" if meta["ancho"] else "",
        "duracion": meta["duracion"],
        "personajes": [p.strip() for p in (args.personajes or "").split(",") if p.strip()],
        "tags": [t.strip().lower() for t in (args.tags or "").split(",") if t.strip()],
        "descripcion": (args.desc or "").strip(),
        "prompt": (args.prompt or "").strip(),
        "herramienta": (args.herramienta or "").strip(),
        "agregado": previo.get("agregado") or date.today().isoformat(),
        "usado_en": sorted(set(previo.get("usado_en") or []) | {u.strip() for u in (args.origen or "").split(",") if u.strip()}),
    }
    items = [it for it in items if it.get("id") != cid] + [nuevo]
    _guardar_catalogo(items)
    print(f"✓ Guardado en biblioteca: {cid} ({tipo} · {cat} · {meta['formato']})")


def cmd_buscar(args: argparse.Namespace) -> None:
    items = _cargar_catalogo()
    q = (args.texto or "").strip().lower()
    cat = (args.categoria or "").strip().lower()
    pers = (args.personaje or "").strip().lower()
    fmt = (args.formato or "").strip().lower()
    tipo = (getattr(args, "tipo", "") or "").strip().lower()

    encontrados = []
    for it in items:
        if tipo and it.get("tipo", "clip") != tipo:
            continue
        if cat and it.get("categoria", "").lower() != cat:
            continue
        if fmt and it.get("formato", "").lower() != fmt:
            continue
        if pers and not any(pers in p.lower() for p in (it.get("personajes") or [])):
            continue
        if q:
            bolsa = " ".join([
                it.get("id", ""),
                it.get("descripcion", ""),
                " ".join(it.get("tags") or []),
                " ".join(it.get("personajes") or []),
                it.get("prompt", ""),
            ]).lower()
            if q not in bolsa:
                continue
        encontrados.append(it)

    if not encontrados:
        print("Sin coincidencias en la biblioteca.")
        return
    for it in encontrados:
        usos = len(it.get("usado_en") or [])
        print(
            f"- {it['id']} [{it.get('tipo', 'clip')} · {it['categoria']} · {it['formato']} · {usos} usos] "
            f"→ {it.get('archivo') or '(prompt)'} | {it.get('descripcion', '')}"
        )


def cmd_usar(args: argparse.Namespace) -> None:
    items = _cargar_catalogo()
    cid = _slug(args.id)
    ep = args.episodio.strip()
    for it in items:
        if it.get("id") == cid:
            usos = it.setdefault("usado_en", [])
            if ep and ep not in usos:
                usos.append(ep)
            _guardar_catalogo(items)
            print(f"✓ Uso registrado: {cid} en {ep} (total: {len(usos)})")
            return
    sys.exit(f"No existe '{cid}' en la biblioteca.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Biblioteca de clips reutilizables del canal.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("agregar", help="Suma o actualiza una pieza en la biblioteca.")
    p_add.add_argument("archivo", nargs="?", default="", help="Archivo (video, imagen, audio, html). Sin archivo solo para --tipo prompt")
    p_add.add_argument("--tipo", default="clip", choices=tuple(TIPOS))
    p_add.add_argument("--nombre", required=True, help="Nombre descriptivo (se convierte a slug)")
    p_add.add_argument("--categoria", default="", help=f"Para clips: {', '.join(CATEGORIAS_VALIDAS)}. Para el resto es libre")
    p_add.add_argument("--prompt", default="", help="Prompt exacto que lo creó (para repetirlo o variarlo)")
    p_add.add_argument("--herramienta", default="", help="flow, nb3, gemini, hyperframes, archive.org, propio…")
    p_add.add_argument("--personajes", default="", help="Personajes separados por coma (ej. Principal,Ayudante)")
    p_add.add_argument("--tags", default="", help="Etiquetas separadas por coma")
    p_add.add_argument("--desc", default="", help="Descripción breve de la acción/plano")
    p_add.add_argument("--origen", default="", help="Episodio(s) donde ya se usó, separados por coma")
    p_add.set_defaults(func=cmd_agregar)

    p_ls = sub.add_parser("listar", help="Lista todos los clips catalogados.")
    p_ls.set_defaults(func=cmd_buscar, texto="", categoria="", personaje="", formato="", tipo="")

    p_q = sub.add_parser("buscar", help="Busca clips por texto, categoría, personaje o formato.")
    p_q.add_argument("--texto", default="")
    p_q.add_argument("--categoria", default="")
    p_q.add_argument("--personaje", default="")
    p_q.add_argument("--formato", default="")
    p_q.add_argument("--tipo", default="", help=", ".join(TIPOS))
    p_q.set_defaults(func=cmd_buscar)

    p_use = sub.add_parser("usar", help="Registra que un clip se usó en un episodio nuevo.")
    p_use.add_argument("id", help="ID del clip en biblioteca")
    p_use.add_argument("episodio", help="Slug o nombre del episodio")
    p_use.set_defaults(func=cmd_usar)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
