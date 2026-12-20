"""Tomas de tu presentador hablando con tu voz ya grabada, por el servicio que elijas (multi-API).

Es la forma de tener un conductor animado como en los videos de Max in the Loop: una imagen fija de tu personaje
y tu voz final, cortada en tomas; el servicio devuelve cada toma con los labios sincronizados.

El servicio es de terceros: se usa con tu cuenta y tu clave, y lo pagás vos. El motor solo cotiza, pide con tu «sí»,
baja y mide. Usá un personaje propio o con permiso, y tu voz o una voz con licencia.

Desde la raíz del repo, con `videos/<carpeta>/presentador.json` así:
  {"proveedor": "vivix", "voz": "audio/voz.wav",
   "imagenes": {"frente": "biblioteca/personajes/presentador-frente.png"},
   "base": " Locked static medium shot. Preserve this exact character, outfit and background. Natural expressive face, blinks and precise lip sync.",
   "tomas": {"P1": {"desde": 0.0, "hasta": 6.4, "imagen": "frente", "actua": "Smiles and opens both hands."}}}

  python3 herramientas/presentador.py videos/<carpeta> cotizar                 # corta el audio y dice cuánto cuesta. No gasta
  python3 herramientas/presentador.py videos/<carpeta> enviar P1 P2 --si --motivo "..."   # pide y baja. Gasta
  python3 herramientas/presentador.py videos/<carpeta> integrar                # mide labios y pasa a cuadros. No gasta

Un pedido enviado queda anotado en `privado/<toma>.json`: repetir `enviar` lo consulta, no lo vuelve a pagar.
Reglas para pedir bien: `.claude/skills/produccion-video/referencias/09-presentador.md`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claves  # noqa: E402
import gasto  # noqa: E402
import proveedores  # noqa: E402

AIRE = .3        # silencio antes de cada toma: el servicio arranca a mover la boca un poco antes de la voz
COLA = .15
FPS = 24


def _plan(carpeta: Path) -> dict:
    ruta = carpeta / "presentador.json"
    if not ruta.is_file():
        sys.exit(f"Falta {ruta}. Mirá el ejemplo con: python3 herramientas/presentador.py --help")
    plan = json.loads(ruta.read_text(encoding="utf-8"))
    for n, t in plan["tomas"].items():
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", n):
            sys.exit(f"«{n}»: el nombre de cada toma va sin espacios ni signos (letras, números, - y _).")
        if t["imagen"] not in plan["imagenes"]:
            sys.exit(f"{n}: la imagen «{t['imagen']}» no está en «imagenes».")
        if not 1 <= t["hasta"] - t["desde"] <= 15:
            sys.exit(f"{n}: cada toma va de 1 a 15 s de voz.")
    return plan


def _dura(wav: Path) -> float:
    return (wav.stat().st_size - 44) / (24000 * 2)


def cortar(carpeta: Path, plan: dict) -> dict[str, Path]:
    priv = carpeta / "privado"; priv.mkdir(exist_ok=True)
    voz = carpeta / plan["voz"]
    salida = {}
    for n, t in plan["tomas"].items():
        w = priv / f"{n}.wav"
        if not w.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t["desde"]), "-t", str(t["hasta"] - t["desde"]), "-i", str(voz),
                            "-af", f"adelay={int(AIRE * 1000)},apad=pad_dur={COLA}", "-ar", "24000", "-ac", "1",
                            "-c:a", "pcm_s16le", "-bitexact", "-map_metadata", "-1", str(w)], check=True)
        salida[n] = w
    return salida


def cotizar(carpeta: Path, plan: dict) -> None:
    prov = proveedores.elegir("presentador", plan.get("proveedor"))
    wavs = cortar(carpeta, plan)
    total = 0.0
    for n, w in wavs.items():
        usd = prov.cotizar_presentador(_dura(w)); total += usd
        print(f"  {n}: {_dura(w):.2f} s de voz · ≈ {usd:.3f} USD")
    print(f"Total estimado en {prov.NOMBRE}: ≈ {total:.3f} USD (se cobra en tu cuenta).")
    tope = gasto.tope_usd(carpeta)
    if tope is None:
        print("Sin encargo.json en esta carpeta ni más arriba: hasta que haya uno con presupuesto en USD no se envía nada.")
    else:
        print(f"Tope del video: {tope:g} USD · ya gastado {gasto.gastado_usd(carpeta):.3f} USD")


def enviar(carpeta: Path, plan: dict, tomas: list[str], si: bool, motivo: str | None) -> None:
    prov = proveedores.elegir("presentador", plan.get("proveedor"))
    wavs = cortar(carpeta, plan)
    (carpeta / "clips").mkdir(exist_ok=True)
    for n in tomas:
        if n not in plan["tomas"]:
            sys.exit(f"No hay una toma {n} en presentador.json.")
        t, ficha, salida = plan["tomas"][n], carpeta / "privado" / f"{n}.json", carpeta / "clips" / f"{n}.mp4"
        if salida.exists():
            print(f"{n}: ya está en {salida}"); continue
        if not ficha.exists():
            imagen = Path(plan["imagenes"][t["imagen"]])
            imagen = imagen if imagen.is_absolute() else Path.cwd() / imagen
            if not imagen.is_file():
                sys.exit(f"{n}: no está la imagen {imagen}. No se envió nada.")
            usd = prov.cotizar_presentador(_dura(wavs[n]))
            if not gasto.autorizar(carpeta, prov.NOMBRE, f"toma {n} del presentador, {_dura(wavs[n]):.1f} s", usd, si, motivo):
                return
            claves.leer(prov.NOMBRE)  # sin clave corta acá, antes de anotar nada
            orden = {"toma": n, "proveedor": prov.NOMBRE, "segundos": round(_dura(wavs[n]), 3), "actua": t["actua"] + plan.get("base", "")}
            with ficha.open("x", encoding="utf-8") as f:
                json.dump(orden, f, indent=2, ensure_ascii=False)
            gasto.anotar(carpeta, prov.NOMBRE, f"presentador {n}", usd)  # antes de enviar: lo que entra se cobra
            orden["pedido"] = prov.enviar_presentador(imagen, wavs[n], orden["actua"])
            ficha.write_text(json.dumps(orden, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"{n}: pedido {orden['pedido']} (≈ {usd:.3f} USD)")
        orden = json.loads(ficha.read_text(encoding="utf-8"))
        if not orden.get("pedido"):
            sys.exit(f"{n}: el pedido anterior quedó a medias (privado/{n}.json sin id). Mirá el panel del servicio: si no figura ningún pedido, borrá ese archivo y repetí.")
        prov.esperar_presentador(orden["pedido"], salida)
        print(f"{n}: guardada en {salida}")


def _desfase(a: Path, b: Path) -> tuple[float, float] | None:
    try:
        import numpy as np
    except ImportError:
        return None
    x, y = (np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(f), "-ar", "8000", "-ac", "1", "-f", "f32le", "-"]),
                          np.float32).astype(float) for f in (a, b))
    n = 2 ** (len(x) + len(y)).bit_length()
    c = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(x, n)), n)
    p = int(np.argmax(c))
    return (p if p < n // 2 else p - n) / 8000, float(c[p] / np.sqrt(np.sum(x * x) * np.sum(y * y)))


def integrar(carpeta: Path, plan: dict) -> None:
    """Mide cuánto se corrió la voz en cada toma y la pasa a cuadros sueltos para el kit (assets/<toma>/1.jpg …)."""
    lee = lambda f: json.loads((carpeta / f).read_text()) if (carpeta / f).exists() else {}
    cuadros, tomas = lee("cuadros.json"), lee("tomas.json")
    for n, t in plan["tomas"].items():
        clip = carpeta / "clips" / f"{n}.mp4"
        if not clip.exists():
            print(f"{n}: falta el clip"); continue
        m = _desfase(carpeta / "privado" / f"{n}.wav", clip)
        d = m[0] if m else 0.0
        destino = carpeta / "assets" / n
        if not destino.exists():
            destino.mkdir(parents=True)
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-vf", f"fps={FPS},scale=-2:1080:flags=lanczos", "-q:v", "2",
                            str(destino / "%d.jpg")], check=True)
        cuadros[n] = len(list(destino.glob("*.jpg")))
        tomas[n] = [t["desde"], round(AIRE + d, 3), t["desde"], t["hasta"]]
        if m:
            print(f"{n}: voz corrida {d * 1000:.0f} ms, parecido {m[1]:.2f} · {'bien' if m[1] > .9 and abs(d) < .1 else 'REVISAR'}")
        else:
            print(f"{n}: pasada a cuadros (sin numpy no se mide la voz: pip install numpy)")
    (carpeta / "cuadros.json").write_text(json.dumps(cuadros, indent=1))
    (carpeta / "tomas.json").write_text(json.dumps(tomas, indent=1))
    print("Listo: cuadros.json y tomas.json, que lee el kit del presentador.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("accion", choices=["cotizar", "enviar", "integrar"])
    ap.add_argument("tomas", nargs="*")
    ap.add_argument("--si", action="store_true", help="enviar de verdad: gasta en tu cuenta del servicio")
    ap.add_argument("--motivo", help="qué se buscó en la biblioteca y por qué hace falta generar (obligatorio con --si)")
    a = ap.parse_args()
    os.umask(0o077)
    plan = _plan(a.carpeta)
    if a.accion == "cotizar":
        cotizar(a.carpeta, plan)
    elif a.accion == "enviar":
        enviar(a.carpeta, plan, a.tomas or list(plan["tomas"]), a.si, a.motivo)
    else:
        integrar(a.carpeta, plan)


if __name__ == "__main__":
    main()
