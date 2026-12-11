"""Genera el pack inicial de 8 efectos de sonido cartoon/sci-fi limpios (100 % libres de derechos) en `sonidos/`.

Usa síntesis pura en Python (stdlib `wave` + `math` + `random` con semilla fija) para crear
archivos WAV 48 kHz estéreo listos para `mezcla_pro.py`:
  beep.wav, pop.wav, whoosh.wav, portal.wav, glitch.wav, boom.wav, cash.wav, alarma.wav

Uso:
  python3 herramientas/generar_sfx_base.py
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

SR = 48000
DESTINO = Path(__file__).resolve().parent.parent / "sonidos"


def _guardar_wav(nombre: str, muestras: list[float]) -> Path:
    DESTINO.mkdir(parents=True, exist_ok=True)
    ruta = DESTINO / nombre
    pico = max((abs(x) for x in muestras), default=1.0) or 1.0
    escala = 0.85 / pico
    frames = bytearray()
    for x in muestras:
        v = max(-32767, min(32767, int(x * escala * 32767)))
        frames += struct.pack("<hh", v, v)
    with wave.open(str(ruta), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(frames))
    return ruta


def _env(i: int, n: int, atk: float = 0.01, rel: float = 0.04) -> float:
    t = i / SR
    dur = n / SR
    e = 1.0
    if atk > 0 and t < atk:
        e = min(e, t / atk)
    if rel > 0 and t > dur - rel:
        e = min(e, max(0.0, (dur - t) / rel))
    return e


def _beep() -> list[float]:
    n = int(SR * 0.36)
    return [math.sin(2 * math.pi * 1000 * (i / SR)) * _env(i, n, 0.008, 0.015) for i in range(n)]


def _pop() -> list[float]:
    n = int(SR * 0.14)
    out = []
    fase = 0.0
    for i in range(n):
        k = i / n
        f = 220 + 620 * (1 - k) ** 2
        fase += 2 * math.pi * f / SR
        out.append(math.sin(fase) * math.exp(-k * 5.5) * _env(i, n, 0.003, 0.02))
    return out


def _whoosh() -> list[float]:
    rng = random.Random(42)
    n = int(SR * 0.28)
    out = []
    y = 0.0
    for i in range(n):
        k = i / n
        ruido = rng.uniform(-1, 1)
        alpha = 0.05 + 0.35 * math.sin(math.pi * k)
        y = y + alpha * (ruido - y)
        tono = 0.25 * math.sin(2 * math.pi * (180 + 520 * k) * (i / SR))
        out.append((y + tono) * math.sin(math.pi * k) ** 1.4)
    return out


def _portal() -> list[float]:
    rng = random.Random(99)
    n = int(SR * 0.38)
    out = []
    fase1 = fase2 = 0.0
    y = 0.0
    for i in range(n):
        k = i / n
        f1 = 160 + 780 * (math.sin(math.pi * k) ** 1.2)
        f2 = f1 * 1.498  # quinta justa sci-fi
        fase1 += 2 * math.pi * f1 / SR
        fase2 += 2 * math.pi * f2 / SR
        y = 0.85 * y + 0.15 * rng.uniform(-1, 1)
        sig = 0.55 * math.sin(fase1) + 0.30 * math.sin(fase2) + 0.35 * y
        out.append(sig * math.sin(math.pi * k))
    return out


def _glitch() -> list[float]:
    rng = random.Random(7)
    n = int(SR * 0.22)
    out = []
    for i in range(n):
        bloque = i // 900
        f = 180 + ((bloque * 317) % 1400)
        sq = 1.0 if math.sin(2 * math.pi * f * (i / SR)) >= 0 else -1.0
        ruido = rng.uniform(-1, 1)
        gan = 0.8 if (bloque % 3 != 1) else 0.15
        out.append((0.6 * sq + 0.4 * ruido) * gan * _env(i, n, 0.004, 0.02))
    return out


def _boom() -> list[float]:
    rng = random.Random(13)
    n = int(SR * 0.45)
    out = []
    fase = 0.0
    y = 0.0
    for i in range(n):
        k = i / n
        f = 145 * math.exp(-k * 3.8) + 32
        fase += 2 * math.pi * f / SR
        y = 0.92 * y + 0.08 * rng.uniform(-1, 1)
        golpe = (0.75 * math.sin(fase) + 0.45 * y) * math.exp(-k * 4.2)
        out.append(golpe * _env(i, n, 0.002, 0.05))
    return out


def _cash() -> list[float]:
    n = int(SR * 0.42)
    out = []
    for i in range(n):
        t = i / SR
        s1 = math.sin(2 * math.pi * 1568 * t) * math.exp(-t * 11)
        t2 = max(0.0, t - 0.09)
        s2 = (math.sin(2 * math.pi * 2093 * t2) + 0.4 * math.sin(2 * math.pi * 4186 * t2)) * math.exp(-t2 * 9) if t >= 0.09 else 0.0
        out.append((s1 + s2) * _env(i, n, 0.003, 0.04))
    return out


def _alarma() -> list[float]:
    n = int(SR * 0.52)
    out = []
    for i in range(n):
        t = i / SR
        pulso = 1.0 if (0.0 <= t < 0.18 or 0.26 <= t < 0.44) else 0.0
        f = 880 if t < 0.22 else 740
        sig = 0.7 * math.sin(2 * math.pi * f * t) + 0.3 * math.sin(2 * math.pi * f * 2 * t)
        out.append(sig * pulso * _env(i, n, 0.005, 0.03))
    return out


def main() -> None:
    pack = {
        "beep.wav": _beep(),
        "pop.wav": _pop(),
        "whoosh.wav": _whoosh(),
        "portal.wav": _portal(),
        "glitch.wav": _glitch(),
        "boom.wav": _boom(),
        "cash.wav": _cash(),
        "alarma.wav": _alarma(),
    }
    for nombre, muestras in pack.items():
        ruta = _guardar_wav(nombre, muestras)
        print(f"  ✓ {ruta.relative_to(DESTINO.parent)}")
    print(f"Pack base listo en {DESTINO}")


if __name__ == "__main__":
    main()
