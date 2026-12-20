"""Asistente de arranque, diagnóstico y creación de episodios para el motor de videos.

Resuelve el primer contacto de una persona o un agente de IA con el repositorio:
  1. Comprueba dependencias (Python, Node, npx, ffmpeg, ffprobe), `marca.json` y `.env` sin mostrar claves.
  2. Permite configurar `marca.json` de forma interactiva o por parámetros desde un agente.
  3. Crea carpetas de episodios nuevas con `encargo.json` (formato, estilo, objetivo y tope) y `guion-off.txt`.
  4. Genera y renderiza la demo `videos/ejemplo-demo/` sin necesidad de API keys para comprobar que todo funciona.

Uso:
  python3 herramientas/iniciar.py                              # diagnóstico completo
  python3 herramientas/iniciar.py --listar-estilos             # catálogo de estilos disponibles
  python3 herramientas/iniciar.py --configurar                 # configura marca.json paso a paso
  python3 herramientas/iniciar.py --nuevo mi-primer-video --formato 9x16 --estilo cartoon
  python3 herramientas/iniciar.py --demo                       # prueba de render completa sin API keys
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

ESTILOS: dict[str, dict[str, str]] = {
    "marca": {
        "nombre": "Estilo propio de tu marca",
        "tema": "marca",
        "voz_formato": "explicador",
        "cuando": "Videos del canal, noticias, producto propio o presentaciones con tu paleta.",
        "costo": "Funciona a $0 (gráficas/capturas) o con clips e imágenes IA.",
    },
    "cartoon": {
        "nombre": "Cartoon / Animación actuada",
        "tema": "cartoon",
        "voz_formato": "cartoon",
        "cuando": "Historias con personajes, humor, situaciones cotidianas o explicaciones dinámicas.",
        "costo": "Ideal con personajes consistentes en tu generador de clips/imágenes.",
    },
    "documental": {
        "nombre": "Documental con archivo",
        "tema": "documental",
        "voz_formato": "documental",
        "cuando": "Historias reales, cronologías, evolución de una tecnología o relatos del pasado.",
        "costo": "Funciona a $0 usando material de dominio público (ej. archive.org) + gráficas.",
    },
    "infografia": {
        "nombre": "Infografía / Explicador",
        "tema": "infografia",
        "voz_formato": "explicador",
        "cuando": "Explicar conceptos complejos paso a paso con contadores, comparaciones y diagramas.",
        "costo": "Funciona a $0 con gráficas del motor o con ilustraciones sin fondo.",
    },
    "collage": {
        "nombre": "Collage editorial",
        "tema": "collage",
        "voz_formato": "explicador",
        "cuando": "Opinión fuerte, «promesa vs. realidad», desarmar mitos con contraste claro/oscuro.",
        "costo": "Funciona con recortes, capturas o composiciones por frase.",
    },
    "tutorial": {
        "nombre": "Tutorial de pantallas",
        "tema": "tutorial",
        "voz_formato": "tutorial",
        "cuando": "Enseñar una herramienta, flujo, código o app paso a paso.",
        "costo": "Funciona a $0 con capturas/grabaciones reales y ventanas redibujadas.",
    },
    "respuesta": {
        "nombre": "Respuesta rápida (30 s)",
        "tema": "respuesta",
        "voz_formato": "noticia",
        "cuando": "Pregunta directa con veredicto rápido, noticias tech o listas cortas de alto ritmo.",
        "costo": "Funciona a $0 solo con tipografía cinética, listas y sellos.",
    },
}

FORMATOS = ("9x16", "16x9")


def _version_cmd(cmd: list[str]) -> str | None:
    """Ejecuta un comando corto de versión y devuelve la primera línea o None si falla."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    salida = (r.stdout or r.stderr or "").strip()
    return salida.splitlines()[0].strip() if r.returncode == 0 and salida else None


def _leer_env_claves(ruta: Path) -> set[str]:
    """Devuelve solo los nombres de variables no vacías en `.env` (nunca lee ni imprime valores)."""
    presentes: set[str] = set()
    if not ruta.is_file():
        return presentes
    for linea in ruta.read_text(encoding="utf-8", errors="ignore").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        if valor.strip().strip('"').strip("'"):
            presentes.add(clave.strip())
    return presentes


def _validar_hex(color: str) -> str:
    c = color.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return c.upper()
    sys.exit(f"Color de acento inválido: '{color}'. Usa formato hexadecimal de 6 dígitos (ej. #9B5CFF).")


def _slug(texto: str) -> str:
    limpio = re.sub(r"[^a-z0-9]+", "-", texto.lower().strip()).strip("-")
    return limpio or "nuevo-video"


def listar_estilos() -> None:
    print("Estilos visuales disponibles en el motor:\n")
    for clave, info in ESTILOS.items():
        print(f"  - {clave:12s} · {info['nombre']}")
        print(f"    Cuándo usarlo: {info['cuando']}")
        print(f"    Recursos:      {info['costo']}")
    print("\nTodos funcionan en vertical (9x16) y horizontal (16x9).")


def diagnosticar() -> int:
    """Revisa requisitos locales, configuración de marca y estado de claves sin exponer secretos."""
    print("=== Diagnóstico del Motor de Videos con IA ===\n")
    problemas = 0

    py_ok = sys.version_info >= (3, 10)
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    print(f"  [{'OK' if py_ok else 'FALTA'}] Python {py_ver} (mínimo 3.10)")
    if not py_ok:
        problemas += 1

    for nombre, args in (("node", ["node", "--version"]), ("npx", ["npx", "--version"]),
                         ("ffmpeg", ["ffmpeg", "-version"]), ("ffprobe", ["ffprobe", "-version"])):
        ruta = shutil.which(nombre)
        ver = _version_cmd(args) if ruta else None
        ok = bool(ruta and ver)
        if nombre == "node" and ver:
            m = re.search(r"v?(\d+)", ver)
            if m and int(m.group(1)) < 20:
                ok = False
                ver += " (se recomienda Node 22+)"
        print(f"  [{'OK' if ok else 'FALTA'}] {nombre:8s} → {ver or 'no instalado'}")
        if not ok:
            problemas += 1

    print("\nConfiguración del proyecto:")
    marca_path = RAIZ / "marca.json"
    if marca_path.is_file():
        try:
            datos = json.loads(marca_path.read_text(encoding="utf-8"))
            print(
                f"  [OK]    marca.json → «{datos.get('nombre', 'Sin nombre')}» · "
                f"acento {datos.get('acento', '#9B5CFF')} · estilo {datos.get('estilo_defecto', 'marca')}"
            )
        except json.JSONDecodeError as e:
            print(f"  [ERROR] marca.json tiene JSON inválido: {e}")
            problemas += 1
    else:
        print("  [FALTA] marca.json → corre `python3 herramientas/iniciar.py --configurar` (o pídeselo a tu agente)")

    env_path = RAIZ / ".env"
    claves_env = _leer_env_claves(env_path)
    print(f"  [{'OK' if env_path.is_file() else 'OPC.'}]  .env → {'presente' if env_path.is_file() else 'todavía no creado (opcional para la demo)'}")
    # Claves de servicios pagos: son del usuario (su cuenta, su gasto). Solo se dice si están, nunca cuáles son.
    try:
        import claves
        for servicio, (variable, _url, uso) in claves.SERVICIOS.items():
            esta = bool(os.environ.get(variable) or variable in claves_env or claves.hay(servicio))
            print(f"  [{'OK' if esta else 'OPC.'}]  {variable} → {'configurada' if esta else 'sin configurar (solo para ' + uso + ', con tu cuenta)'}")
    except Exception:  # el diagnóstico nunca se corta por esto
        tiene_gemini = bool(os.environ.get("GEMINI_API_KEY") or "GEMINI_API_KEY" in claves_env)
        print(f"  [{'OK' if tiene_gemini else 'OPC.'}]  GEMINI_API_KEY → {'configurada' if tiene_gemini else 'sin configurar'}")

    if problemas:
        print("\nQué instalar si falta algo:")
        print("  · macOS (Homebrew): brew install node ffmpeg")
        print("  · Ubuntu / Debian:  sudo apt update && sudo apt install -y nodejs npm ffmpeg")
        print("  · Windows (winget): winget install OpenJS.NodeJS.LTS Gyan.FFmpeg")
        return 1

    print("\n✓ Entorno base listo.")
    print("Siguientes pasos sugeridos:")
    if not marca_path.is_file():
        print("  1. Configura tu marca:  python3 herramientas/iniciar.py --configurar")
    print("  2. Prueba la demo ($0): python3 herramientas/iniciar.py --demo")
    print("  3. Abre esta carpeta con tu agente de IA (Claude Code, Codex, Antigravity o Cursor) y dile: «Quiero hacer un video».")
    return 0


def _preguntar(etiqueta: str, defecto: str) -> str:
    resp = input(f"  {etiqueta} [{defecto}]: ").strip()
    return resp or defecto


def configurar_marca(args: argparse.Namespace) -> None:
    """Crea o actualiza `marca.json` (interactivo o por parámetros) y copia `.env.ejemplo` si falta `.env`."""
    destino = RAIZ / "marca.json"
    if destino.is_file() and not args.forzar:
        sys.exit(
            f"Ya existe `{destino.name}`. Para sobrescribirlo usa `--forzar`, o edítalo directamente."
        )

    plantilla = json.loads((RAIZ / "marca.ejemplo.json").read_text(encoding="utf-8"))
    interactivo = not any((args.nombre, args.acento, args.estilo, args.formato, args.voz, args.registro))

    if interactivo:
        print("=== Configuración inicial de tu marca ===\n")
        nombre = _preguntar("Nombre de tu canal o proyecto", plantilla["nombre"])
        acento = _validar_hex(_preguntar("Color de acento (hex)", plantilla["acento"]))
        print("  Estilos:", ", ".join(ESTILOS.keys()))
        estilo = _preguntar("Estilo visual habitual", plantilla.get("estilo_defecto", "marca")).lower()
        if estilo not in ESTILOS:
            sys.exit(f"Estilo '{estilo}' no reconocido. Opciones: {', '.join(ESTILOS)}")
        formato = _preguntar("Formato habitual (9x16 vertical / 16x9 horizontal)", plantilla.get("formato_defecto", "9x16")).lower()
        if formato not in FORMATOS:
            sys.exit(f"Formato '{formato}' inválido. Usa 9x16 o 16x9.")
        voz = _preguntar("Voz Gemini TTS (Charon, Kore, Puck, Orus, Achird...)", plantilla["voz"]["gemini_voz"])
        registro = _preguntar("Registro e idioma (ej. español neutro, de tú / español rioplatense)", plantilla["voz"]["registro"])
        cta = _preguntar("Llamada a la acción habitual", plantilla.get("llamada_a_la_accion", "Suscríbete para más"))
    else:
        nombre = (args.nombre or plantilla["nombre"]).strip()
        acento = _validar_hex(args.acento or plantilla["acento"])
        estilo = (args.estilo or plantilla.get("estilo_defecto") or "marca").lower()
        if estilo not in ESTILOS:
            sys.exit(f"Estilo '{estilo}' no reconocido. Opciones: {', '.join(ESTILOS)}")
        formato = (args.formato or plantilla.get("formato_defecto") or "9x16").lower()
        if formato not in FORMATOS:
            sys.exit(f"Formato '{formato}' inválido. Usa 9x16 o 16x9.")
        voz = (args.voz or plantilla["voz"]["gemini_voz"]).strip()
        registro = (args.registro or plantilla["voz"]["registro"]).strip()
        cta = (args.cta or plantilla.get("llamada_a_la_accion") or "Suscríbete para más").strip()

    plantilla["nombre"] = nombre
    plantilla["acento"] = acento
    plantilla["estilo_defecto"] = estilo
    plantilla["formato_defecto"] = formato
    plantilla["voz"]["gemini_voz"] = voz
    plantilla["voz"]["registro"] = registro
    plantilla["llamada_a_la_accion"] = cta
    if args.enlace:
        plantilla["enlaces"] = [args.enlace.strip()]

    destino.write_text(json.dumps(plantilla, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✓ Guardado {destino.relative_to(RAIZ)} («{nombre}» · {acento} · estilo {estilo} · {formato})")

    env_path = RAIZ / ".env"
    if not env_path.is_file():
        shutil.copyfile(RAIZ / ".env.ejemplo", env_path)
        print("✓ Creado `.env` desde `.env.ejemplo` (completa `GEMINI_API_KEY` solo cuando vayas a generar voz IA).")


def crear_episodio(args: argparse.Namespace) -> None:
    """Crea la estructura limpia de un nuevo video con su `encargo.json` y `guion-off.txt` base."""
    estilo = (args.estilo or "marca").lower()
    if estilo not in ESTILOS:
        sys.exit(f"Estilo '{estilo}' no reconocido. Opciones: {', '.join(ESTILOS)}")
    formato = (args.formato or "9x16").lower()
    if formato not in FORMATOS:
        sys.exit(f"Formato '{formato}' inválido. Usa 9x16 o 16x9.")

    hoy = dt.date.today().isoformat()
    slug = _slug(args.nuevo)
    nombre_carpeta = slug if re.match(r"^\d{4}-\d{2}-\d{2}-", slug) else f"{hoy}-{slug}"
    carpeta = RAIZ / "videos" / nombre_carpeta
    if carpeta.exists():
        sys.exit(f"Ya existe la carpeta `{carpeta.relative_to(RAIZ)}`.")

    for sub in ("audio", "clips", "composiciones", "capturas", "edicion", "render"):
        (carpeta / sub).mkdir(parents=True, exist_ok=True)

    info_estilo = ESTILOS[estilo]
    encargo = {
        "titulo": args.nuevo.strip(),
        "fecha": hoy,
        "formato": formato,
        "estilo": estilo,
        "tema_motor": info_estilo["tema"],
        "voz_formato": info_estilo["voz_formato"],
        "objetivo": args.objetivo or "",
        "presupuesto": args.presupuesto or "0 USD (solo gráficas/capturas)",
        "duracion_max": 90 if formato == "9x16" else 900,
    }
    (carpeta / "encargo.json").write_text(json.dumps(encargo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    guion_base = (
        "# Voz en off del episodio. Separa bloques con `---` (40 a 90 palabras por bloque).\n"
        "# La línea que empieza con `@` dirige la actuación (máx. ~30 palabras, nunca uses [corchetes] en el texto).\n\n"
        "@ Gancho con energía y curiosidad; pausa breve antes de la idea central.\n"
        "Escribe aquí el primer bloque de tu guion.\n"
    )
    (carpeta / "guion-off.txt").write_text(guion_base, encoding="utf-8")
    print(f"✓ Carpeta creada en `{carpeta.relative_to(RAIZ)}`")
    print(f"  Formato: {formato} · Estilo: {estilo} ({info_estilo['nombre']}) · Tema motor: {info_estilo['tema']}")


def _generar_cama_musical_demo(destino: Path, duracion_s: float = 11.5) -> None:
    """Genera una cama musical ambiental suave en WAV 48 kHz estéreo usando solo librería estándar."""
    sr = 48000
    n = int(sr * duracion_s)
    # Progresión suave en La menor / Fa / Do / Sol (acordes limpios con pulso lento para que el audio pase QA).
    acordes = [
        (220.00, 261.63, 329.63),
        (174.61, 220.00, 261.63),
        (261.63, 329.63, 392.00),
        (196.00, 246.94, 293.66),
    ]
    tramo = duracion_s / len(acordes)
    destino.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()
    for i in range(n):
        t = i / sr
        idx = min(len(acordes) - 1, int(t / tramo))
        t_local = t - idx * tramo
        f1, f2, f3 = acordes[idx]
        # Envolvente suave de acorde + fade-in/out global
        env_acorde = min(1.0, t_local / 0.18) * min(1.0, max(0.0, (tramo - t_local) / 0.25))
        env_global = min(1.0, t / 0.35) * min(1.0, max(0.0, (duracion_s - t) / 0.6))
        pulso = 0.85 + 0.15 * math.sin(2.0 * math.pi * 2.0 * t)
        s_izq = (
            0.38 * math.sin(2.0 * math.pi * (f1 * 0.5) * t)
            + 0.28 * math.sin(2.0 * math.pi * f1 * t)
            + 0.20 * math.sin(2.0 * math.pi * f2 * t)
            + 0.14 * math.sin(2.0 * math.pi * f3 * t)
        )
        s_der = (
            0.38 * math.sin(2.0 * math.pi * (f1 * 0.5) * t + 0.08)
            + 0.26 * math.sin(2.0 * math.pi * f1 * t + 0.12)
            + 0.22 * math.sin(2.0 * math.pi * f2 * t + 0.05)
            + 0.14 * math.sin(2.0 * math.pi * f3 * t + 0.15)
        )
        amp = 0.34 * env_global * (0.45 + 0.55 * env_acorde) * pulso
        vi = max(-32767, min(32767, int(s_izq * amp * 32767)))
        vd = max(-32767, min(32767, int(s_der * amp * 32767)))
        frames += struct.pack("<hh", vi, vd)
    with wave.open(str(destino), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def correr_demo(workers: int) -> None:
    """Ejecuta un render completo de prueba sin API keys sobre `videos/ejemplo-demo`."""
    demo_dir = RAIZ / "videos" / "ejemplo-demo"
    if not (demo_dir / "plan-montaje.json").is_file():
        sys.exit(f"No se encontró `{demo_dir / 'plan-montaje.json'}`.")

    cama = demo_dir / "audio" / "demo-musica.wav"
    print("1/2 · Generando pista musical de prueba (sin API keys)...")
    _generar_cama_musical_demo(cama, duracion_s=12.0)
    print(f"  ✓ {cama.relative_to(RAIZ)}")

    print("2/2 · Renderizando y validando `videos/ejemplo-demo`...")
    cmd = [
        sys.executable,
        str(RAIZ / "herramientas" / "producir.py"),
        str(demo_dir),
        "--sin-transcribir",
        "--workers",
        str(max(1, workers)),
    ]
    r = subprocess.run(cmd, cwd=str(RAIZ))
    if r.returncode != 0:
        sys.exit(f"La demo falló (exit {r.returncode}). Revisa la salida anterior o corre `python3 herramientas/iniciar.py`.")
    print(f"\n✓ Demo terminada y aprobada por QA: `{(demo_dir / 'render' / 'short-final.mp4').relative_to(RAIZ)}`")


def main() -> None:
    ap = argparse.ArgumentParser(description="Asistente de arranque, diagnóstico y demo del motor de videos.")
    ap.add_argument("--listar-estilos", action="store_true", help="Muestra todos los estilos visuales disponibles")
    ap.add_argument("--configurar", action="store_true", help="Crea `marca.json` (interactivo o con parámetros)")
    ap.add_argument("--forzar", action="store_true", help="Con --configurar, permite sobrescribir `marca.json`")
    ap.add_argument("--nombre", help="Nombre de tu canal o proyecto (para --configurar sin preguntas)")
    ap.add_argument("--acento", help="Color hexadecimal de tu marca, ej. #9B5CFF")
    ap.add_argument("--estilo", help="Estilo visual (marca, cartoon, documental, infografia, collage, tutorial, respuesta)")
    ap.add_argument("--formato", help="Formato por defecto o del nuevo video (9x16 o 16x9)")
    ap.add_argument("--voz", help="Voz Gemini TTS por defecto (ej. Charon, Kore, Puck)")
    ap.add_argument("--registro", help="Registro del narrador (ej. 'español neutro, de tú')")
    ap.add_argument("--cta", help="Llamada a la acción habitual")
    ap.add_argument("--enlace", help="Enlace principal de tu marca")
    ap.add_argument("--nuevo", help="Crea una carpeta de episodio nueva en `videos/`")
    ap.add_argument("--objetivo", help="Objetivo breve del episodio (para --nuevo)")
    ap.add_argument("--presupuesto", help="Presupuesto o tope del episodio (para --nuevo)")
    ap.add_argument("--demo", action="store_true", help="Renderiza `videos/ejemplo-demo` de punta a punta sin API keys")
    ap.add_argument("--workers", type=int, default=2, help="Workers para --demo (default: 2)")
    args = ap.parse_args()

    if args.listar_estilos:
        listar_estilos()
        return
    if args.configurar:
        configurar_marca(args)
        return
    if args.nuevo:
        crear_episodio(args)
        return
    if args.demo:
        correr_demo(args.workers)
        return
    sys.exit(diagnosticar())


if __name__ == "__main__":
    main()
