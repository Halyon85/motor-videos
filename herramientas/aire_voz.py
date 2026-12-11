"""Da aire a las uniones entre bloques de voz en off de un episodio del canal.

Por qué existe (10/12/2026): `voz_gemini.py` deja cada bloque sin silencio al principio y Gemini lo entrega terminado
justo en la última palabra; `mezcla_pro.py` pega un bloque con el siguiente tal cual. Sin esto, la pausa en cada unión
queda en 0,00–0,10 s (dentro de un bloque la voz deja ~0,5 s entre oraciones) y el cambio de bloque suena apurado.

Qué hace, bloque por bloque (`audio/off-NN.wav`, en el orden del plan o del nombre):
  1. Saca un «golpe» sobrante al final: menos de 120 ms de sonido a todo volumen después de un silencio.
  2. Si el final queda cortado en seco, le da un fundido de 40 ms.
  3. Agrega silencio al final hasta que la pausa con el bloque siguiente llegue al mínimo pedido
     (más larga si el bloque siguiente abre capítulo). Nunca recorta una pausa que ya era más larga.
  4. Actualiza `tiempos.json` y corre los tiempos de `palabras.json` y `linea-tiempo.json` (no hace falta volver a
     transcribir, y se conservan las correcciones a mano de las palabras).

Se puede correr todas las veces que haga falta: mide lo que hay y solo completa lo que falta. Los audios originales
quedan en `audio/_sin-aire/`. Lo llama solo `voz_gemini.py` al terminar; también se usa a mano:

    python3 herramientas/aire_voz.py videos/shorts/2026-12-10-tema --seco      # solo mide y muestra
    python3 herramientas/aire_voz.py videos/shorts/2026-12-10-tema             # aplica

Valores por defecto: episodio largo (más de 150 s de voz) 0,5 s por unión y 1,0 s al abrir capítulo; cortos 0,3 s y
0,6 s. Un bloque abre capítulo si su texto empieza con «Capítulo» o si se lo indica con `--capitulos 4,7`.
"""
from __future__ import annotations

import argparse
import array
import json
import re
import shutil
import sys
import wave
import zlib
from pathlib import Path

VENTANA_S = 0.005
UMBRAL_DB = -42.0
GOLPE_MAX_S = 0.12
SILENCIO_ANTES_GOLPE_S = 0.04
FUNDIDO_S = 0.04
COLCHON_S = 0.03
LARGO_DESDE_S = 150.0
RE_CAPITULO = re.compile(r"^\W*cap[ií]tulo\b", re.IGNORECASE)


def _lineal(db: float) -> float:
    return 32768 * 10 ** (db / 20)


def _leer(ruta: Path) -> tuple[array.array, int, int]:
    with wave.open(str(ruta)) as w:
        if w.getsampwidth() != 2:
            sys.exit(f"{ruta.name}: se esperaba audio de 16 bits.")
        sr, canales = w.getframerate(), w.getnchannels()
        datos = array.array("h")
        datos.frombytes(w.readframes(w.getnframes()))
    return datos, sr, canales


def _escribir(ruta: Path, datos: array.array, sr: int, canales: int) -> None:
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(canales)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(datos.tobytes())


def _picos(datos: array.array, sr: int, canales: int) -> list[int]:
    """Pico absoluto por ventana de 5 ms (mirando todos los canales)."""
    paso = int(sr * VENTANA_S) * canales
    return [max(abs(x) for x in datos[i:i + paso]) for i in range(0, len(datos) - paso + 1, paso)]


def _analizar(datos: array.array, sr: int, canales: int) -> dict:
    """Mide un bloque recién generado. Todo en cuadros (frames), salvo `golpe_s`.

    inicio: silencio al principio · fin_fuerte: dónde termina el último sonido · fin_voz: hasta dónde se conserva
    (con un colchón para no comerse el final suave de una palabra) · cola_natural: silencio propio después de la voz
    · cola_medida: silencio que tenía el archivo tal cual llegó · golpe_s: golpe sobrante quitado · fundir: final en seco.
    """
    picos = _picos(datos, sr, canales)
    umbral = _lineal(UMBRAL_DB)
    fuerte = [p > umbral for p in picos]
    cuadros_v = int(sr * VENTANA_S)
    total = len(datos) // canales
    if not any(fuerte):
        return {"inicio": 0, "fin_fuerte": total, "fin_voz": total, "cola_natural": 0, "cola_medida": 0,
                "golpe_s": 0.0, "fundir": False}
    primero = fuerte.index(True)
    ultimo = len(fuerte) - 1 - fuerte[::-1].index(True)
    cola_medida = total - min(total, (ultimo + 1) * cuadros_v)
    golpe_s = 0.0
    cola_natural = cola_medida
    if max(picos[max(0, ultimo - 1):ultimo + 1]) > _lineal(-12.0):
        j = ultimo
        while j >= 0 and fuerte[j]:
            j -= 1
        k = j
        while k >= 0 and not fuerte[k]:
            k -= 1
        largo_golpe = (ultimo - j) * VENTANA_S
        silencio_antes = (j - k) * VENTANA_S
        if k >= 0 and largo_golpe <= GOLPE_MAX_S and silencio_antes >= SILENCIO_ANTES_GOLPE_S:
            golpe_s = round(largo_golpe, 3)
            ultimo = k
            cola_natural = (j - k) * cuadros_v
    fin_fuerte = min(total, (ultimo + 1) * cuadros_v)
    fundir = max(picos[max(0, ultimo - 1):ultimo + 1]) > _lineal(-30.0)
    fin_voz = fin_fuerte if fundir else min(total, fin_fuerte + int(sr * COLCHON_S))
    if golpe_s:
        fin_voz = min(fin_voz, fin_fuerte + cola_natural)
    return {"inicio": primero * cuadros_v, "fin_fuerte": fin_fuerte, "fin_voz": fin_voz, "cola_natural": cola_natural,
            "cola_medida": cola_medida, "golpe_s": golpe_s, "fundir": fundir}


def _fundir_final(voz: array.array, sr: int, canales: int) -> None:
    n = min(int(sr * FUNDIDO_S), len(voz) // canales)
    base = len(voz) - n * canales
    for i in range(n):
        g = 1 - (i + 1) / n
        for c in range(canales):
            voz[base + i * canales + c] = int(voz[base + i * canales + c] * g)


def _bloques(carpeta: Path) -> list[tuple[int | None, Path]]:
    """(número de segmento en el plan, archivo) de cada bloque de voz, en orden."""
    plan_json = carpeta / "plan-montaje.json"
    if plan_json.is_file():
        plan = json.loads(plan_json.read_text(encoding="utf-8"))
        salida = [(i, carpeta / s["audio"]) for i, s in enumerate(plan.get("segmentos") or [], start=1) if s.get("audio")]
        if salida:
            return salida
    return [(None, p) for p in sorted((carpeta / "audio").glob("off-[0-9][0-9].wav"))]


def _textos(carpeta: Path) -> dict[str, str]:
    tiempos = carpeta / "audio" / "tiempos.json"
    if not tiempos.is_file():
        return {}
    datos = json.loads(tiempos.read_text(encoding="utf-8"))
    return {Path(b.get("archivo", "")).name: b.get("texto", "") for b in datos.get("bloques", [])}


def aplicar(
    carpeta: Path,
    aire: float | None = None,
    aire_capitulo: float | None = None,
    final: float = 0.35,
    capitulos: tuple[int, ...] = (),
    seco: bool = False,
    callado: bool = False,
) -> dict:
    """Aplica (o solo mide, con `seco`) el aire en las uniones. Devuelve un resumen con lo hecho."""
    carpeta = Path(carpeta)
    carpeta_audio = carpeta / "audio"
    bloques = _bloques(carpeta)
    if not bloques:
        sys.exit(f"No hay bloques de voz en {carpeta_audio}.")
    for _, ruta in bloques:
        if not ruta.is_file():
            sys.exit(f"Falta el audio {ruta}")

    registro_json = carpeta_audio / "aire.json"
    registro = json.loads(registro_json.read_text(encoding="utf-8")) if registro_json.is_file() else {}
    textos = _textos(carpeta)

    leidos = []
    for seg, ruta in bloques:
        datos, sr, canales = _leer(ruta)
        hecho = registro.get(ruta.name)
        ya = bool(hecho) and hecho.get("crc") == zlib.crc32(datos.tobytes())
        if ya:
            # Bloque que ya pasó por acá: se respeta lo medido la primera vez y solo se recalcula el silencio final.
            total = len(datos) // canales
            info = {"inicio": hecho["inicio"], "fin_fuerte": hecho["fin_fuerte"], "fin_voz": hecho["cuadros_voz"],
                    "cola_natural": hecho["cola_natural"], "cola_medida": total - hecho["fin_fuerte"],
                    "golpe_s": 0.0, "fundir": False}
        else:
            info = _analizar(datos, sr, canales)
        leidos.append({"seg": seg, "ruta": ruta, "datos": datos, "sr": sr, "canales": canales, "ya": ya, **info})

    voz_total = sum(b["fin_fuerte"] / b["sr"] for b in leidos)
    es_largo = voz_total >= LARGO_DESDE_S
    aire = aire if aire is not None else (0.5 if es_largo else 0.3)
    aire_capitulo = aire_capitulo if aire_capitulo is not None else (1.0 if es_largo else 0.6)

    filas, deltas = [], {}
    for n, b in enumerate(leidos):
        sr, canales = b["sr"], b["canales"]
        total_antes = len(b["datos"]) // canales
        siguiente = leidos[n + 1] if n + 1 < len(leidos) else None
        abre = False
        if siguiente is None:
            objetivo, inicio_sig = final, 0.0
        else:
            abre = (n + 2) in capitulos or bool(RE_CAPITULO.match(textos.get(siguiente["ruta"].name, "")))
            objetivo = aire_capitulo if abre else aire
            inicio_sig = siguiente["inicio"] / siguiente["sr"]
        # Pausa propia del bloque (la que dejó la voz) o el mínimo pedido, lo que sea más largo.
        cola_s = max(b["cola_natural"] / sr, objetivo - inicio_sig, 0.0)
        voz = array.array("h", b["datos"][: b["fin_voz"] * canales])
        if b["fundir"]:
            _fundir_final(voz, sr, canales)
        silencio = max(0, int(round(cola_s * sr)) - (b["fin_voz"] - b["fin_fuerte"]))
        nuevo = voz + array.array("h", [0] * (silencio * canales))
        total_despues = len(nuevo) // canales
        filas.append({
            "bloque": n + 1, "archivo": b["ruta"].name, "abre_capitulo_despues": abre,
            "pausa_antes_s": round(b["cola_medida"] / sr + inicio_sig, 2),
            "pausa_despues_s": round((total_despues - b["fin_fuerte"]) / sr + inicio_sig, 2),
            "golpe_quitado_s": b["golpe_s"] if not b["ya"] else registro[b["ruta"].name].get("golpe_quitado_s", 0.0),
            "fundido": b["fundir"] if not b["ya"] else registro[b["ruta"].name].get("fundido", False),
            "duracion_antes_s": round(total_antes / sr, 3), "duracion_despues_s": round(total_despues / sr, 3),
        })
        deltas[b["seg"] if b["seg"] is not None else n + 1] = (total_despues - total_antes) / sr
        if seco:
            continue
        if nuevo != b["datos"]:
            respaldo = carpeta_audio / "_sin-aire" / b["ruta"].name
            if not b["ya"]:
                # Original tal cual salió de la voz (si se regeneró el bloque, el respaldo viejo se guarda con número).
                respaldo.parent.mkdir(parents=True, exist_ok=True)
                if respaldo.is_file():
                    k = 1
                    while respaldo.with_name(f"{respaldo.stem}-v{k}{respaldo.suffix}").is_file():
                        k += 1
                    respaldo.rename(respaldo.with_name(f"{respaldo.stem}-v{k}{respaldo.suffix}"))
                shutil.copy2(b["ruta"], respaldo)
            _escribir(b["ruta"], nuevo, sr, canales)
        registro[b["ruta"].name] = {
            "crc": zlib.crc32(nuevo.tobytes()), "inicio": b["inicio"], "fin_fuerte": b["fin_fuerte"],
            "cuadros_voz": b["fin_voz"], "cola_natural": b["cola_natural"],
            "golpe_quitado_s": filas[-1]["golpe_quitado_s"], "fundido": filas[-1]["fundido"],
        }

    resumen = {"aire_s": aire, "aire_capitulo_s": aire_capitulo, "final_s": final, "bloques": filas,
               "agregado_total_s": round(sum(deltas.values()), 3), "seco": seco}
    if not callado:
        print(f"Aire en las uniones de {carpeta.name}: {aire} s por unión · {aire_capitulo} s al abrir capítulo"
              + (" (simulación)" if seco else ""))
        for f in filas:
            extra = (" · abre capítulo" if f["abre_capitulo_despues"] else "") \
                + (f" · golpe de {f['golpe_quitado_s']} s quitado" if f["golpe_quitado_s"] else "") \
                + (" · fundido" if f["fundido"] else "")
            print(f"  {f['archivo']}: pausa después {f['pausa_antes_s']:.2f} → {f['pausa_despues_s']:.2f} s"
                  f" · dura {f['duracion_antes_s']:.2f} → {f['duracion_despues_s']:.2f} s{extra}")
        print(f"  Total agregado: {resumen['agregado_total_s']:.2f} s")
    if seco:
        return resumen

    if any(abs(d) > 1e-6 for d in deltas.values()):
        # Copia de los tiempos tal como estaban antes del primer cambio.
        respaldo = carpeta_audio / "_sin-aire"
        respaldo.mkdir(parents=True, exist_ok=True)
        for nombre in ("tiempos.json", "palabras.json", "linea-tiempo.json"):
            if (carpeta_audio / nombre).is_file() and not (respaldo / nombre).is_file():
                shutil.copy2(carpeta_audio / nombre, respaldo / nombre)
    registro_json.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _actualizar_tiempos(carpeta_audio, filas, aire, aire_capitulo)
    _correr_palabras(carpeta_audio, deltas, callado)
    return resumen


def _actualizar_tiempos(carpeta_audio: Path, filas: list[dict], aire: float, aire_capitulo: float) -> None:
    ruta = carpeta_audio / "tiempos.json"
    if not ruta.is_file():
        return
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    por_archivo = {f["archivo"]: f for f in filas}
    for b in datos.get("bloques", []):
        f = por_archivo.get(Path(b.get("archivo", "")).name)
        if f:
            b["duracion_s"] = f["duracion_despues_s"]
            b["pausa_despues_s"] = f["pausa_despues_s"]
    datos["duracion_total_off_s"] = round(sum(b.get("duracion_s", 0) for b in datos.get("bloques", [])), 2)
    datos["aire"] = {"union_s": aire, "capitulo_s": aire_capitulo}
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _correr_palabras(carpeta_audio: Path, deltas: dict, callado: bool) -> None:
    """Corre los tiempos globales de palabras.json y linea-tiempo.json según lo que se alargó cada segmento."""
    if not any(abs(d) > 1e-6 for d in deltas.values()):
        return
    linea_json = carpeta_audio / "linea-tiempo.json"
    palabras_json = carpeta_audio / "palabras.json"
    if not linea_json.is_file() or not palabras_json.is_file():
        if not callado:
            print("  (Todavía no hay palabras.json: los tiempos salen bien al transcribir.)")
        return
    linea = json.loads(linea_json.read_text(encoding="utf-8"))
    corrimiento, acumulado = {}, 0.0
    for s in linea.get("segmentos", []):
        n = s["segmento"]
        corrimiento[n] = acumulado
        d = deltas.get(n, 0.0)
        s["ini_s"] = round(s["ini_s"] + acumulado, 3)
        s["fin_s"] = round(s["fin_s"] + acumulado + d, 3)
        s["duracion_s"] = round(s["duracion_s"] + d, 3)
        acumulado += d
    linea["duracion_total_s"] = round(linea.get("duracion_total_s", 0) + acumulado, 3)
    palabras = json.loads(palabras_json.read_text(encoding="utf-8"))
    lista = palabras if isinstance(palabras, list) else palabras.get("palabras", [])
    for p in lista:
        c = corrimiento.get(p.get("segmento"), 0.0)
        if c:
            p["ini"] = round(p["ini"] + c, 3)
            p["fin"] = round(p["fin"] + c, 3)
    linea_json.write_text(json.dumps(linea, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    palabras_json.write_text(json.dumps(palabras, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not callado:
        print(f"  Tiempos de palabras.json y linea-tiempo.json corridos (+{acumulado:.2f} s en total).")


def main() -> None:
    ap = argparse.ArgumentParser(description="Da aire a las uniones entre bloques de voz en off.")
    ap.add_argument("carpeta", type=Path, help="Carpeta del episodio")
    ap.add_argument("--aire", type=float, default=None, help="Pausa mínima en cada unión (default: 0.5 largo · 0.3 corto)")
    ap.add_argument("--aire-capitulo", type=float, default=None, help="Pausa mínima antes de un capítulo (default: 1.0 largo · 0.6 corto)")
    ap.add_argument("--final", type=float, default=0.35, help="Silencio mínimo después del último bloque (default: 0.35)")
    ap.add_argument("--capitulos", type=str, default="", help="Bloques que abren capítulo, ej. 4,7,11 (además de los que empiezan con «Capítulo»)")
    ap.add_argument("--seco", action="store_true", help="Solo mide y muestra; no cambia nada")
    args = ap.parse_args()
    caps = tuple(int(x) for x in args.capitulos.split(",") if x.strip())
    aplicar(args.carpeta, args.aire, args.aire_capitulo, args.final, caps, args.seco)


if __name__ == "__main__":
    main()
