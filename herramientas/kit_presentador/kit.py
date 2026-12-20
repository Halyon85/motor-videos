"""Kit visual con presentador: escenario 3D, consola, letra palabra por palabra y montaje. No gasta nada.

  python3 herramientas/kit_presentador/kit.py instalar                    una vez: baja playwright-core (y Chromium si no hay Chrome)
  python3 herramientas/kit_presentador/kit.py nuevo <carpeta> [--vertical]  copia el ejemplo 16:9 (o 9:16) con los colores de marca.json
  python3 herramientas/kit_presentador/kit.py paleta <carpeta>             vuelve a escribir paleta.js desde marca.json
  python3 herramientas/kit_presentador/kit.py preparar <carpeta> <video> <nombre> [--desde S] [--hasta S]
                                                                           pasa un clip a cuadros sueltos y lo anota en cuadros.json
  python3 herramientas/kit_presentador/kit.py fotos <carpeta> 1.5 6 10     cuadros sueltos en <carpeta>/control/
  python3 herramientas/kit_presentador/kit.py titila <carpeta>             avisa si algo cambia entre dos dibujos del mismo instante
  python3 herramientas/kit_presentador/kit.py video <carpeta> [desde] [hasta] [destino.mp4]

El presentador (la persona o el avatar que habla) lo genera cada usuario con su proveedor y su clave:
ver `presentador.py`. Mientras falta, el kit muestra un hueco marcado con su duración y el resto avanza igual."""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
RAIZ = KIT.parents[1]
FPS = 24
PLAYWRIGHT = 'playwright-core@1.56.1'


def hexa(s, defecto):
    s = str(s or '').strip()
    return s if re.fullmatch(r'#[0-9A-Fa-f]{6}', s) else defecto


def mezclar(h, otro, u):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(otro[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x + (y - x) * u):02x}' for x, y in zip(a, b))


def paleta(carpeta: Path, vertical: bool | None = None):
    """paleta.js: colores de marca.json y formato del video. Lo leen piezas.js, dibujo2d.js y motor.js."""
    marca = {}
    f = RAIZ / 'marca.json'
    if f.exists():
        marca = json.loads(f.read_text(encoding='utf-8'))
    acento = hexa(marca.get('acento'), '#8a45ff')
    claro = mezclar(acento, '#ffffff', .45)
    if vertical is None:
        vertical = (carpeta / 'escenas.js').exists()
    formato = [1080, 1920] if vertical else [1920, 1080]
    num = lambda h: '0x' + h[1:]
    (carpeta / 'paleta.js').write_text(
        '// Lo escribe kit.py desde marca.json. Se puede editar a mano.\n'
        f'globalThis.FORMATO = {json.dumps(formato)}\n'
        f'globalThis.PALETA = {{ acento: {num(acento)}, claro: {num(claro)}, acentoHex: "{acento}", claroHex: "{claro}" }}\n',
        encoding='utf-8')
    print(f'paleta.js: acento {acento}, formato {formato[0]}×{formato[1]}')


def enlazar_kit(carpeta: Path):
    """La carpeta del video ve el kit como kit/. Con un acceso si se puede; si no (Windows sin permisos), con una copia."""
    k = carpeta / 'kit'
    if k.exists() or k.is_symlink():
        return
    try:
        k.symlink_to(os.path.relpath(KIT, carpeta), target_is_directory=True)
    except OSError:
        shutil.copytree(KIT, k, ignore=shutil.ignore_patterns('ejemplo-*', 'node_modules', '__pycache__'))
        print('kit/ quedó como copia: si actualizás el motor, volvé a copiarlo.')


def nuevo(carpeta: Path, vertical: bool):
    origen = KIT / ('ejemplo-9x16' if vertical else 'ejemplo-16x9')
    if carpeta.exists() and any(carpeta.iterdir()):
        sys.exit(f'{carpeta} ya tiene archivos: elegí una carpeta vacía (nada se pisa).')
    shutil.copytree(origen, carpeta, dirs_exist_ok=True, ignore=shutil.ignore_patterns('kit', 'control', 'paleta.js'))
    enlazar_kit(carpeta)
    paleta(carpeta, vertical)
    print(f'Listo: {carpeta}. Probalo con: python3 herramientas/kit_presentador/kit.py fotos {carpeta} 1 5 9')


def preparar(carpeta: Path, video: Path, nombre: str, desde=None, hasta=None, alto=1080):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', nombre):
        sys.exit('El nombre va sin espacios ni signos: letras, números, - y _.')
    if not video.exists():
        sys.exit(f'No está {video}')
    destino = carpeta / 'assets' / nombre
    if destino.exists():
        sys.exit(f'{destino} ya existe: usá otro nombre o pasalo a _archivo/ primero.')
    destino.mkdir(parents=True)
    corte = (['-ss', str(desde)] if desde is not None else []) + (['-to', str(hasta)] if hasta is not None else [])
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', *corte, '-i', str(video), '-vf', f'fps={FPS},scale=-2:{alto}', '-q:v', '3',
                    str(destino / '%d.jpg')], check=True)
    n = len(list(destino.glob('*.jpg')))
    f = carpeta / 'cuadros.json'
    cuadros = json.loads(f.read_text()) if f.exists() else {}
    cuadros[nombre] = n
    f.write_text(json.dumps(cuadros, ensure_ascii=False, indent=1))
    print(f'{nombre}: {n} cuadros ({n / FPS:.2f} s) en assets/{nombre}/. Cargalo en la escena con toma("{nombre}").')


def instalar():
    if not shutil.which('npm'):
        sys.exit('Falta Node.js (trae npm): https://nodejs.org')
    subprocess.run(['npm', 'install', '--no-save', '--no-audit', '--no-fund', '--prefix', str(KIT), PLAYWRIGHT], check=True)
    chrome = [os.environ.get('CHROME'), '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome',
              r'C:\Program Files\Google\Chrome\Application\chrome.exe']
    if not any(c and Path(c).exists() for c in chrome):
        print('No encontré Google Chrome: bajo el Chromium de Playwright (unos 150 MB).')
        subprocess.run(['npx', '--prefix', str(KIT), 'playwright-core', 'install', 'chromium'], check=True, cwd=KIT)
    print('Listo.')


def render(carpeta: Path, modo: str, resto: list[str]):
    if not (KIT / 'node_modules' / 'playwright-core').exists():
        sys.exit('Primero: python3 herramientas/kit_presentador/kit.py instalar')
    if not (carpeta / 'index.html').exists():
        sys.exit(f'{carpeta} no tiene index.html. Empezá con: kit.py nuevo {carpeta}')
    if not (carpeta / 'paleta.js').exists():
        paleta(carpeta)
    r = subprocess.run(['node', str(KIT / 'render.mjs'), modo, *resto], cwd=carpeta)
    sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('accion', choices=['instalar', 'nuevo', 'paleta', 'preparar', 'fotos', 'titila', 'video'])
    ap.add_argument('carpeta', nargs='?')
    ap.add_argument('resto', nargs='*')
    ap.add_argument('--vertical', action='store_true', help='con nuevo: formato 9:16')
    ap.add_argument('--desde', type=float)
    ap.add_argument('--hasta', type=float)
    a = ap.parse_args()
    if a.accion == 'instalar':
        return instalar()
    if not a.carpeta:
        sys.exit('Falta la carpeta del video.')
    c = Path(a.carpeta).resolve()
    if a.accion == 'nuevo':
        return nuevo(c, a.vertical)
    if a.accion == 'paleta':
        return paleta(c)
    if a.accion == 'preparar':
        if len(a.resto) != 2:
            sys.exit('Uso: kit.py preparar <carpeta> <video> <nombre>')
        return preparar(c, Path(a.resto[0]).resolve(), a.resto[1], a.desde, a.hasta)
    render(c, a.accion, a.resto)


if __name__ == '__main__':
    main()
