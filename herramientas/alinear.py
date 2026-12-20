"""Mide cuándo suena cada palabra del guion en la voz final y escribe `tiempos.json` para el kit con presentador. No gasta nada.

  python3 herramientas/alinear.py <carpeta> --voz voz.wav --texto guion.txt
  python3 herramientas/alinear.py <carpeta> --voz voz.wav --texto guion.txt --modelo medium   (más exacto, más lento)

- El texto es el guion tal como se dijo. Las líneas que empiezan con # y lo que va entre [corchetes] no se cuentan.
  Una línea con solo `---` separa bloques (B01, B02…): sirven para ubicar cortes y escenas.
- Transcribe en local con `npx hyperframes transcribe` (Whisper) y calza esa transcripción con el guion: las palabras
  quedan escritas como en el guion, no como las entendió el reconocedor.
- El reconocedor a veces adelanta una palabra al silencio de antes. Si una palabra empieza en un silencio, se corre al
  final de la pausa. Igual, **escuchalo**: si algo no cae, corregí ese tiempo a mano en tiempos.json.
- `anclas.json` (opcional) en la carpeta: {"nombre": "frase exacta del guion"}. Cada ancla queda en tiempos.json → "a"
  con el segundo de su primera palabra, para atar escenas a lo que se dice y no a segundos puestos a ojo.
- Si tiempos.json ya existe, se conservan sus tomas, clips y cortes; solo cambian voz, palabras, letra y bloques.
  También escribe Subtitulos.srt."""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
import unicodedata
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transcribir import _transcribir_hyperframes  # noqa: E402

FPS, R = 24, 16000
limpio = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
cuadro = lambda t: round(t * FPS) / FPS


def leer_guion(f: Path) -> list[tuple[str, str]]:
    """[(palabra, bloque)] en el orden en que se dicen."""
    bloques = re.split(r'(?m)^\s*---\s*$', f.read_text(encoding='utf-8'))
    pal = []
    for n, b in enumerate(bloques, 1):
        b = re.sub(r'(?m)^\s*#.*$', '', b)
        b = re.sub(r'\[[^\]]*\]', ' ', b)
        pal += [(p, f'B{n:02}') for p in b.split() if limpio(p)]
    if not pal:
        sys.exit(f'{f} no tiene texto.')
    return pal


def audio(f: Path) -> array:
    x = array('h')
    x.frombytes(subprocess.check_output(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(f), '-ar', str(R), '-ac', '1', '-f', 's16le', '-']))
    return x


def silencios(x: array) -> list[bool]:
    """Cada 10 ms: True si está más de 46 dB por debajo de lo más fuerte."""
    n = R // 100
    e = [sum(v * v for v in x[i:i + n]) / n for i in range(0, len(x) - n + 1, n)]
    tope = max(e) or 1
    return [v < tope * 10 ** (-4.6) for v in e]


def calzar(G: list[str], O: list[tuple[str, float, float]]):
    ini, fin, iguales = [None] * len(G), [None] * len(G), 0
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, G, [o[0] for o in O], autojunk=False).get_opcodes():
        if tag == 'equal' or (tag == 'replace' and a1 - a0 == b1 - b0):
            iguales += (a1 - a0) * (tag == 'equal')
            for k in range(a1 - a0):
                ini[a0 + k], fin[a0 + k] = O[b0 + k][1:]
        elif tag == 'replace':  # lo que se oyó distinto (nombres, marcas) se reparte en su tramo, según el largo de cada palabra
            t0, t1, tot, n = O[b0][1], O[b1 - 1][2], sum(len(g) or 1 for g in G[a0:a1]), 0
            for k in range(a0, a1):
                ini[k] = t0 + (t1 - t0) * n / tot
                n += len(G[k]) or 1
                fin[k] = t0 + (t1 - t0) * n / tot
    # Lo que no se oyó (tag delete) se pone entre sus vecinas.
    for i in range(len(G)):
        if ini[i] is None:
            a = next((fin[j] for j in range(i - 1, -1, -1) if fin[j] is not None), 0.0)
            b = next((ini[j] for j in range(i + 1, len(G)) if ini[j] is not None), a + .3)
            ini[i], fin[i] = a, max(a + .05, b)
    return ini, fin, iguales


def partir(pal, tope=25, ideal=17):
    """Grupos cortos para la letra en pantalla: cortan en la puntuación y nunca dejan «de», «un» o «mi» colgando."""
    N = len(pal)
    mejor, de = [0.0] + [1e18] * N, [0] * (N + 1)
    for j in range(1, N + 1):
        p = pal[j - 1][0]
        colgada = len(limpio(p)) < 4 and p[-1] not in '.,:;?!'
        costo = 0 if p[-1] in '.:?!' else 60 if p[-1] in ',;' else 900 if colgada else 260
        for i in range(j - 1, -1, -1):
            if pal[i][1] != pal[j - 1][1]:
                break
            L = len(' '.join(q[0] for q in pal[i:j]))
            if L > tope or any(q[0][-1] in '.:?!' for q in pal[i:j - 1]):
                break
            c = mejor[i] + costo + ((L - ideal) / ideal) ** 2 * 300
            if c < mejor[j]:
                mejor[j], de[j] = c, i
    g, j = [], N
    while j:
        g.append(list(range(de[j], j)))
        j = de[j]
    return g[::-1]


def hora(t):
    m = round(t * 1000)
    return f'{m // 3600000:02}:{m // 60000 % 60:02}:{m // 1000 % 60:02},{m % 1000:03}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('carpeta')
    ap.add_argument('--voz', required=True)
    ap.add_argument('--texto', required=True)
    ap.add_argument('--modelo', default='small')
    ap.add_argument('--idioma', default='es')
    ap.add_argument('--aire', type=float, default=.6, help='segundos después de la última palabra')
    a = ap.parse_args()
    c, voz, txt = Path(a.carpeta).resolve(), Path(a.voz).resolve(), Path(a.texto).resolve()
    for f in (voz, txt):
        if not f.exists():
            sys.exit(f'No está {f}')
    c.mkdir(parents=True, exist_ok=True)
    pal = leer_guion(txt)
    G = [limpio(p) for p, _ in pal]
    print(f'Transcribiendo {voz.name} en local (modelo {a.modelo})…')
    O = [(limpio(w['texto']), w['ini'], w['fin']) for w in _transcribir_hyperframes(voz, a.modelo, a.idioma) if limpio(w['texto'])]
    if not O:
        sys.exit('La transcripción vino vacía: ¿la voz tiene sonido?')
    ini, fin, iguales = calzar(G, O)
    if iguales < .7 * len(G):
        sys.exit(f'La voz no coincide con el guion ({iguales} de {len(G)} palabras iguales). ¿Es el texto correcto?')
    callado = silencios(audio(voz))
    corridas = 0
    for i, t in enumerate(ini):
        q = s = int(t * 100)
        while s < len(callado) and callado[s]:
            s += 1
        if s - q >= 8 and s / 100 < fin[i] + .6:
            ini[i], fin[i], corridas = s / 100, max(fin[i], s / 100 + .08), corridas + 1
    for i in range(len(ini) - 1):
        fin[i] = min(fin[i], ini[i + 1]) if fin[i] > ini[i] else ini[i + 1]
    # Y no se estira sobre una pausa: termina donde empieza el primer silencio de más de 0,15 s.
    for i in range(len(fin)):
        s, hasta = int(ini[i] * 100) + 8, min(int(fin[i] * 100), len(callado))
        while s < hasta:
            if callado[s] and all(callado[s:s + 15]) and s + 15 <= hasta:
                fin[i] = s / 100
                break
            s += 1
    dur = cuadro(fin[-1] + a.aire)

    f = c / 'tiempos.json'
    T = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    T.setdefault('tomas', {}); T.setdefault('clips', {}); T.setdefault('corte', {}); T.setdefault('a', {})
    T.update({'voz': str(voz.name), 'dur': dur, 'cuadros': round(dur * FPS),
              'palabras': [[p, round(i, 3), round(q, 3), b] for (p, b), i, q in zip(pal, ini, fin)], 'letra': partir(pal)})
    bl = sorted({b for _, b in pal})
    T['bloques'] = {b: round(ini[next(i for i, p in enumerate(pal) if p[1] == b)], 3) for b in bl}
    fa = c / 'anclas.json'
    if fa.exists():
        for n, frase in json.loads(fa.read_text(encoding='utf-8')).items():
            w = [limpio(p) for p in frase.split()]
            i = next((i for i in range(len(G)) if G[i:i + len(w)] == w), None)
            if i is None:
                sys.exit(f'El ancla «{n}» busca «{frase}» y no está en el guion.')
            T['a'][n] = round(ini[i], 3)
    f.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding='utf-8')

    srt, grupos = [], partir(pal, 70, 46)
    for n, g in enumerate(grupos):
        w = [pal[k][0] for k in g]
        L = ' '.join(w)
        if len(L) > 36:
            k = min(range(1, len(w)), key=lambda k: abs(len(' '.join(w[:k])) - len(' '.join(w[k:]))))
            L = ' '.join(w[:k]) + '\n' + ' '.join(w[k:])
        sale = min(fin[g[-1]] + .25, ini[grupos[n + 1][0]] if n + 1 < len(grupos) else 1e9)
        srt.append(f'{n + 1}\n{hora(ini[g[0]])} --> {hora(sale)}\n{L}\n')
    (c / 'Subtitulos.srt').write_text('\n'.join(srt), encoding='utf-8')
    print(f'{len(pal)} palabras ({iguales} iguales al guion, {corridas} corridas al final de una pausa). Video {T["dur"]:.2f} s.')
    print(f'Escribí {f.name} y Subtitulos.srt. Escuchá la voz con la letra antes de seguir.')


if __name__ == '__main__':
    main()
