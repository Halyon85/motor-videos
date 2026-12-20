"""Mide los clips reales de Flow por tramo y genera el plan de compaginación v2.

Flujo del canal:
  1. Primero se generan y descargan los clips de video en `<carpeta>/clips/`.
     Los clips mudos van como `01.mp4`, `02.mp4`...; un corte hablado a cámara va como `04-camara.mp4`.
  2. Este script mide cada clip, agrupa los tramos OFF continuos por separado (para que un corte
     a cámara en el medio no descalibre la voz) y guarda `clips/medicion.json`.
  3. Con `--crear-plan` arma `plan-montaje.json` v2 listo para `compaginar.py` (HyperFrames) y
     `mezcla_pro.py` (audio limpio ~ -16 LUFS), soportando tanto `9x16` (Shorts) como `16x9` (largos).

Uso:
  python3 herramientas/medir_clips.py videos/shorts/<carpeta>
  python3 herramientas/medir_clips.py videos/shorts/<carpeta> --crear-plan
  python3 herramientas/medir_clips.py videos/shorts/<carpeta> --crear-plan --formato 16x9 --con-cierre
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import config

PALABRAS_POR_SEGUNDO = 3.1
SALIDA_FIJA_REL = "../../intro/pruebas/salida-shorts-v1.mp4"
EXTENSIONES_VIDEO = {".mp4", ".mov", ".webm", ".mkv"}


def _duracion(ruta: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return round(float((r.stdout or "0").strip()), 3)


def _resolucion(ruta: Path) -> str:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", str(ruta)],
        capture_output=True, text=True,
    )
    return (r.stdout or "?").strip()


def _listar_clips(carpeta: Path) -> list[Path]:
    clips_dir = carpeta / "clips"
    if not clips_dir.is_dir():
        sys.exit(f"No existe la carpeta {clips_dir}. Descargá ahí tus clips (01.mp4, 02.mp4…).")
    clips = sorted(p for p in clips_dir.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONES_VIDEO)
    if not clips:
        sys.exit(f"No hay videos en {clips_dir}.")
    return clips


def _presupuesto_palabras(segundos: float) -> list[int]:
    pal_min = max(1, int(round(segundos * (PALABRAS_POR_SEGUNDO - 0.3))))
    pal_max = max(pal_min, int(round(segundos * (PALABRAS_POR_SEGUNDO + 0.3))))
    return [pal_min, pal_max]


def _agrupar_tramos(clips: list[Path], duraciones: dict[Path, float]) -> tuple[list[dict], list[dict]]:
    """Agrupa clips consecutivos en segmentos `secuencia_off` y `camara`, devolviendo (segmentos, tramos_off)."""
    segmentos: list[dict] = []
    tramos_off: list[dict] = []
    bloque_actual: list[dict] = []
    indice_off = 1
    orden_global = 0

    def _volcar_bloque() -> None:
        nonlocal bloque_actual, indice_off
        if not bloque_actual:
            return
        dur_tramo = round(sum(c["fin"] - c["ini"] for c in bloque_actual), 3)
        audio_rel = f"audio/off-{indice_off:02d}.wav"
        segmentos.append({
            "tipo": "secuencia_off",
            "bloque": indice_off,
            "audio": audio_rel,
            "conservar_sfx": True,
            "sfx_db": -18.0,
            "ajustar_a_audio": True,
            "clips": bloque_actual,
        })
        tramos_off.append({
            "bloque": indice_off,
            "audio": audio_rel,
            "duracion_s": dur_tramo,
            "palabras_sugeridas": _presupuesto_palabras(dur_tramo),
            "clips": [c["clip"] for c in bloque_actual],
        })
        bloque_actual = []
        indice_off += 1

    # Alternancia base de transiciones dentro de una secuencia OFF (el primer clip del video siempre entra en corte seco)
    ciclo_transiciones = ["barrido", "portal", "corte", "glitch"]

    for clip in clips:
        dur = duraciones[clip]
        rel = f"clips/{clip.name}"
        es_camara = "camara" in clip.stem.lower()
        if es_camara:
            _volcar_bloque()
            segmentos.append({
                "tipo": "camara",
                "clip": rel,
                "ini": 0.0,
                "fin": round(dur, 2),
                "transicion": "corte",
                "silenciar_musica": True,
                "camara": {
                    "empuje": 0.03,
                    "reencuadres": [],
                    "golpes": [],
                    "sacudidas": [],
                },
            })
        else:
            trans = "corte" if orden_global == 0 else ciclo_transiciones[(orden_global - 1) % len(ciclo_transiciones)]
            bloque_actual.append({
                "clip": rel,
                "ini": 0.0,
                "fin": round(dur, 2),
                "transicion": trans,
                "camara": {
                    "empuje": 0.05,
                    "reencuadres": [],
                    "golpes": [],
                    "sacudidas": [],
                },
            })
        orden_global += 1

    _volcar_bloque()
    return segmentos, tramos_off


def _crear_plan_v2(
    carpeta: Path,
    segmentos: list[dict],
    formato: str,
    con_cierre: bool,
    entrada: str,
    forzar: bool,
) -> Path:
    destino = carpeta / "plan-montaje.json"
    if destino.exists() and not forzar:
        sys.exit(f"Ya existe {destino}. Usá `--forzar` si querés reemplazarlo.")

    segs_final: list[dict] = []
    if entrada:
        entrada_abs = (carpeta / entrada).resolve()
        if entrada_abs.is_file():
            segs_final.append({
                "tipo": "entrada",
                "clip": entrada,
                "transicion": "corte",
                "sin_musica": False,
            })

    segs_final.extend(segmentos)

    # Cierre oficial de marca incluido por defecto (se puede omitir con `--sin-cierre`).
    if con_cierre:
        cierre_abs = (carpeta / SALIDA_FIJA_REL).resolve()
        if cierre_abs.is_file():
            segs_final.append({
                "tipo": "cierre",
                "clip": SALIDA_FIJA_REL,
                "transicion": "portal",
                "sin_musica": True,
            })

    plan = {
        "version": 2,
        "formato": formato,
        "fps": 30,
        "estilo": {
            "acento": config.ACENTO,
            "subtitulos": True,
            "posicion_subtitulos": 0.72 if formato == "9x16" else 0.84,
            "max_palabras_linea": 3 if formato == "9x16" else 5,
            "marca_agua": False,
        },
        "musica": {
            "archivo": "",
            "desde": 0.0,
            "db": -12.0,
            "ducking": True,
        },
        "efectos": [],
        "placas": [],
        "segmentos": segs_final,
    }
    destino.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destino


def main() -> None:
    ap = argparse.ArgumentParser(description="Mide clips reales por tramo y genera plan-montaje.json v2.")
    ap.add_argument("carpeta", type=Path, help="Carpeta del episodio (ej. videos/shorts/2026-12-02-tema)")
    ap.add_argument("--crear-plan", action="store_true", help="Crea plan-montaje.json v2 precargado con los clips")
    ap.add_argument("--formato", choices=("9x16", "16x9"), default="9x16", help="Formato de salida (default: 9x16)")
    ap.add_argument("--con-cierre", action="store_true", help="Agrega placa de salida fija (por defecto se omite para corte seco)")
    ap.add_argument("--entrada", default="", help="Ruta relativa opcional a un clip de entrada/intro")
    ap.add_argument("--forzar", action="store_true", help="Sobrescribe plan-montaje.json si ya existe")
    args = ap.parse_args()

    clips = _listar_clips(args.carpeta)
    duraciones: dict[Path, float] = {}
    total_off = 0.0
    total_camara = 0.0

    print(f"Carpeta: {args.carpeta} ({args.formato})")
    for clip in clips:
        dur = _duracion(clip)
        res = _resolucion(clip)
        duraciones[clip] = dur
        es_camara = "camara" in clip.stem.lower()
        etiqueta = "CAMARA" if es_camara else "OFF   "
        if es_camara:
            total_camara += dur
        else:
            total_off += dur
        print(f"  [{etiqueta}] {clip.name:28s} · {dur:6.2f} s · {res}")

    segmentos, tramos_off = _agrupar_tramos(clips, duraciones)
    total_video = round(total_off + total_camara, 2)
    pal_totales = _presupuesto_palabras(total_off) if total_off > 0 else [0, 0]

    print(f"\nDuración total clips: {total_video:.2f} s (OFF: {total_off:.2f} s · CAMARA: {total_camara:.2f} s)")
    if tramos_off:
        print(f"Presupuesto total voz en off: {pal_totales[0]} a {pal_totales[1]} palabras (~{PALABRAS_POR_SEGUNDO} pal/s)")
        for t in tramos_off:
            pmin, pmax = t["palabras_sugeridas"]
            print(f"  · Tramo OFF {t['bloque']:02d} ({len(t['clips'])} clips): {t['duracion_s']:.2f} s → {pmin} a {pmax} palabras")
        print("Tip: generá la voz clavada por tramo con `--ajustar-a medicion`.")

    resumen = {
        "version": 2,
        "formato": args.formato,
        "total_clips": len(clips),
        "duracion_off_s": round(total_off, 2),
        "duracion_camara_s": round(total_camara, 2),
        "duracion_total_s": total_video,
        "palabras_off_sugeridas": pal_totales,
        "tramos_off": tramos_off,
        "clips": [
            {
                "archivo": f"clips/{c.name}",
                "modo": "camara" if "camara" in c.stem.lower() else "off",
                "duracion_s": duraciones[c],
            }
            for c in clips
        ],
    }
    (args.carpeta / "clips" / "medicion.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if args.crear_plan:
        plan = _crear_plan_v2(args.carpeta, segmentos, args.formato, args.con_cierre, args.entrada, args.forzar)
        print(f"Plan v2 creado en {plan}")


if __name__ == "__main__":
    main()
