"""Genera voz en off natural en local usando Google AI Studio (Gemini Flash TTS).

Resuelve la narración continua al final del flujo (después de medir los clips reales de Flow).
Soporta 1 bloque continuo (`guion-off.txt` sin separador) o múltiples bloques separados por `---`,
clavando cada bloque a su duración real mediante `--ajustar-a medicion` (lee `clips/medicion.json`),
una lista separada por comas (`--ajustar-a 28.5,9.0`) o un total (`--ajustar-a 42.5`).

La clave se lee del Llavero de macOS (`google-ai-studio` / `gemini`), nunca se guarda ni se imprime.

Uso:
  python3 herramientas/voz_gemini.py --listar-voces
  python3 herramientas/voz_gemini.py videos/shorts/<carpeta>                  # vista previa sin gastar
  python3 herramientas/voz_gemini.py videos/shorts/<carpeta> --confirmar --ajustar-a medicion
  python3 herramientas/voz_gemini.py videos/shorts/<carpeta> --confirmar --voz Charon --ajustar-a 28.5,9.0
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import wave
from difflib import SequenceMatcher
from pathlib import Path

import claves  # noqa: E402
import config
import gasto  # noqa: E402

MODELO_DEFECTO = config.VOZ_MODELO
MODELO_CUSTOM_VOZ = config.VOZ_MODELO
VOZ_DEFECTO = config.VOZ_GEMINI  # voz del canal: `marca.json` → voz.gemini_voz
ESTILO_DEFECTO = (
    f"Narrador en {config.VOZ_REGISTRO}. "
    "Actuación viva y teatral de comedia animada para adultos estilo Adult Swim: "
    "arranca filoso e intrigante, acelera con energía cuando la historia escala al caos, "
    "mete micro-pausas cómicas antes de cada remate y remata con ironía seca y sarcasmo."
)
ESCENA_DEFECTO = (
    "Narración en off sobre una mini-historia animada caótica donde todo sale mal "
    "en cadena mientras el narrador cuenta lo absurdo de la situación con timing de stand-up."
)
# Direcciones base por formato/estilo. Cada bloque del guion puede sumar la suya con una línea `@ ...`.
ESTILOS_FORMATO = {
    "comedia": config.VOZ_ESTILO or ESTILO_DEFECTO,
    "cartoon": config.VOZ_ESTILO or (
        f"Narrador en {config.VOZ_REGISTRO}. Ritmo ágil de animación: "
        "arranca con chispa, marca los giros con micro-pausas, exagera apenas los momentos absurdos "
        "y remata con ironía seca."
    ),
    "explicador": (
        f"Narrador en {config.VOZ_REGISTRO}. Consultor que explica a un amigo inteligente: "
        "cálido, seguro y con picardía. Varía la energía frase a frase: curiosidad al plantear, complicidad "
        "en las analogías, firmeza en los datos, ironía seca en lo que es humo. Sonríe en la voz en los remates. "
        "Marca la palabra clave de cada frase. Pausas cortas antes de las ideas importantes. Nunca suena a "
        "locutor de publicidad ni a lectura plana."
    ),
    "documental": (
        f"Narrador en {config.VOZ_REGISTRO}. Voz serena y cinematográfica de documental moderno: "
        "ritmo pausado pero atrapante, enfatiza fechas, hechos y giros de la historia con peso natural, "
        "sin grandilocuencia artificial."
    ),
    "tutorial": (
        f"Narrador en {config.VOZ_REGISTRO}. Guía práctico y claro: tono cercano, paciente y directo, "
        "marca con claridad cada paso, baja apenas el ritmo en las advertencias clave y suena como alguien "
        "mostrando su pantalla a un colega."
    ),
    "noticia": (
        f"Narrador en {config.VOZ_REGISTRO}. Noticiero tech con ritmo ágil y tensión: arranca "
        "con urgencia, baja la voz para el dato sorprendente y remata con ironía seca."
    ),
    "anuncio": (
        f"Narrador en {config.VOZ_REGISTRO}. Presentación directa y con energía controlada: "
        "abre con el problema real, muestra el beneficio con seguridad y cierra con invitación clara, "
        "sin tono de locutor exagerado."
    ),
}
ESCENAS_FORMATO = {
    "comedia": ESCENA_DEFECTO,
    "cartoon": "Video animado con personajes actuando situaciones cotidianas con humor e ironía.",
    "explicador": (
        "Video explicativo donde el narrador desarma conceptos complejos con analogías cotidianas "
        "mientras en pantalla aparecen ilustraciones, gráficas y personajes."
    ),
    "documental": "Mini-documental narrado sobre material de archivo, líneas de tiempo e hitos reales.",
    "tutorial": "Tutorial paso a paso mostrando pantallas, comandos y resultados reales en vivo.",
    "noticia": "Video de actualidad: un hecho real, por qué importa y qué cambia para el espectador.",
    "anuncio": "Presentación breve de producto o proyecto mostrando pruebas reales en pantalla.",
}
ATEMPO_MIN = 0.92
USD_POR_PALABRA = 0.0002  # estimado alto: ~0,4 s de audio por palabra; el precio real es el de ai.google.dev/pricing
TOMAS_MAX = 3  # con --verificar, tomas por bloque antes de avisar que quedó mal
ATEMPO_MAX = 1.22

VOCES_RECOMENDADAS = {
    "Charon": "Masculina grave, informativa, ideal para narración ácida y seca",
    "Puck": "Masculina enérgica y canchera, ritmo rápido",
    "Orus": "Masculina firme, media-grave, tono de documental",
    "Alnilam": "Masculina firme, media-grave, clara y directa",
    "Algieba": "Masculina relajada, media-grave, conversacional",
    "Fenrir": "Masculina joven, expresiva y acelerada",
    "Achird": "Masculina amigable, tono medio y cercano",
    "Algenib": "Masculina rasposa/grave, muy marcada",
    "Kore": "Femenina firme, tono medio",
    "Aoede": "Femenina fresca, tono medio",
    "Laomedeia": "Femenina enérgica, rápida",
}


def _contar_palabras_habladas(texto: str) -> int:
    """Cuenta solo palabras habladas, ignorando acotaciones `[...]` o `<...>`."""
    limpio = re.sub(r"\[[^\]]+\]|<[^>]+>", " ", texto)
    return len(limpio.split())


def _clave_gemini() -> str:
    """Tu clave de Google AI Studio (GEMINI_API_KEY en el entorno o `.env`, o `claves.py guardar gemini`). Nunca se imprime."""
    return claves.leer("gemini")


def _es_voz_custom(voz: str) -> bool:
    return voz.startswith(("voice_", "voicekey_"))


def _limpiar_tags_para_gemini38(texto: str) -> str:
    """Convierte tags estilo Fish (`[pause]`, `[calm]`, etc.) en puntuación natural para Gemini 3.8 TTS."""
    t = re.sub(r"\[long\s+pause\]", "...\n\n", texto, flags=re.I)
    t = re.sub(r"\[pause\]", "... ", t, flags=re.I)
    t = re.sub(r"\[[^\]]+\]|<[^>]+>", "", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _llamar_gemini_tts(
    texto: str,
    voz: str,
    estilo: str,
    modelo: str,
    escena: str = ESCENA_DEFECTO,
    intentos: int = 2,
    actuado: bool = True,
) -> bytes:
    """Llama a la API REST de Gemini TTS (soporta voces prebuilt y custom `voice_...` en 3.8)."""
    clave = _clave_gemini()
    es_custom = _es_voz_custom(voz)
    modelo_efectivo = MODELO_CUSTOM_VOZ if (es_custom and modelo == MODELO_DEFECTO) else modelo
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo_efectivo}:generateContent"

    if (es_custom or "3.8" in modelo_efectivo) and not actuado:
        # Modo plano (legado): solo texto limpio. La dirección actoral NO llega al modelo.
        prompt = _limpiar_tags_para_gemini38(texto)
    elif es_custom or "3.8" in modelo_efectivo:
        texto_dirigido = _limpiar_tags_para_gemini38(texto)
        prompt = (
            # Formato estructurado oficial para Gemini TTS: evita órdenes tipo «no leas lo anterior»
            # porque el modelo suele leer esas frases en voz alta.
            "# AUDIO PROFILE: Narrador\n"
            f"## THE SCENE\n{escena}\n"
            f"### DIRECTOR'S NOTES\n{estilo}\n"
            f"#### TRANSCRIPT\n{texto_dirigido}"
        )
    else:
        prompt = (
            f"[AUDIO PROFILE]\n"
            f"Voice: {voz}\n"
            f"Identity: Narrador ácido de comedia animada para adultos en {config.VOZ_REGISTRO}.\n\n"
            f"[SCENE]\n"
            f"{escena}\n\n"
            f"[DIRECTOR'S NOTES]\n"
            f"{estilo}\n"
            f"Interpretá las acotaciones entre corchetes (como [sarcastic], [whispers], [sigh], [laughing], [rapid pace]) "
            f"y pausas (como <short pause>, <medium pause>) como dirección actoral; NUNCA las leas en voz alta.\n\n"
            f"[TRANSCRIPT]\n"
            f"{texto}"
        )

    voice_cfg = {"voice": voz} if es_custom else {"prebuiltVoiceConfig": {"voiceName": voz}}
    cuerpo = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": voice_cfg,
            },
        },
    }).encode("utf-8")

    ultimo_error = ""
    for intento in range(1, intentos + 1):
        req = urllib.request.Request(
            url,
            data=cuerpo,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": clave,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                datos = json.loads(resp.read().decode("utf-8"))
            partes = datos.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            for parte in partes:
                inline = parte.get("inlineData") or parte.get("inline_data")
                if inline and inline.get("data"):
                    return base64.b64decode(inline["data"])
            sys.exit("Gemini TTS respondió sin pista de audio en `candidates`.")
        except urllib.error.HTTPError as e:
            detalle = e.read().decode("utf-8", errors="replace")[:400].replace(clave, "***")
            if "API_KEY_INVALID" in detalle:
                sys.exit("Tu clave de Google AI Studio no es válida. Creá otra en aistudio.google.com/apikey y guardala con:\n"
                         "  python3 herramientas/claves.py guardar gemini   (o GEMINI_API_KEY en `.env`)")
            ultimo_error = f"HTTP {e.code}: {detalle}"
            # Solo se reintenta lo que el servicio rechazó sin procesar: un 500 o un corte pueden haberse cobrado.
            if e.code in (429, 503) and intento < intentos:
                time.sleep(2.5 * intento)
                continue
            sys.exit(f"Gemini TTS falló ({ultimo_error})")
        except (urllib.error.URLError, TimeoutError) as e:
            ultimo_error = str(e).replace(clave, "***")
            sys.exit(f"Error de red llamando a Gemini TTS: {ultimo_error}. No se reintenta solo: el pedido pudo haberse "
                     "cobrado. Mirá tu panel de Google AI Studio antes de repetir.")

    sys.exit(f"Gemini TTS falló tras {intentos} intentos: {ultimo_error}")


def _guardar_pcm_como_wav(audio_bytes: bytes, destino_wav: Path, sample_rate: int = 24000) -> None:
    if audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE":
        destino_wav.write_bytes(audio_bytes)
        return
    with wave.open(str(destino_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit PCM little-endian
        wf.setframerate(sample_rate)
        wf.writeframes(audio_bytes)


def _duracion(ruta: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return round(float((r.stdout or "0").strip()), 3)


def _resolver_objetivos(
    especificacion: str | None,
    carpeta: Path,
    bloques: list[str],
) -> list[float | None]:
    """Resuelve la duración objetivo en segundos para cada bloque OFF (soporta 1 o N bloques)."""
    n = len(bloques)
    if not especificacion:
        return [None] * n

    spec = especificacion.strip().lower()
    if spec == "medicion":
        med_path = carpeta / "clips" / "medicion.json"
        if not med_path.is_file():
            sys.exit(f"No existe {med_path}. Corré antes `medir_clips.py {carpeta}`.")
        med = json.loads(med_path.read_text(encoding="utf-8"))
        tramos = med.get("tramos_off") or []
        if tramos:
            if len(tramos) != n:
                sys.exit(
                    f"Descalce de bloques: `guion-off.txt` tiene {n} bloque(s), "
                    f"pero `medicion.json` midió {len(tramos)} tramo(s) OFF. "
                    "Separalos con `---` igual que los cortes a cámara."
                )
            return [float(t["duracion_s"]) for t in tramos]
        # Compatibilidad con medicion.json v1 (sin tramos_off)
        dur_off = float(med.get("duracion_off_s") or 0)
        if dur_off <= 0:
            return [None] * n
        spec = str(dur_off)

    partes = [p.strip() for p in spec.split(",") if p.strip()]
    valores: list[float] = []
    for p in partes:
        try:
            v = float(p)
        except ValueError:
            sys.exit(f"`--ajustar-a` inválido: '{especificacion}'. Usá segundos (ej. 42.5), lista (28.5,9.0) o `medicion`.")
        if v <= 0.5:
            sys.exit(f"Objetivo demasiado corto en `--ajustar-a`: {v} s.")
        valores.append(v)

    if len(valores) == n:
        return valores
    if len(valores) == 1:
        # Un solo total con múltiples bloques: repartir proporcionalmente por cantidad de palabras habladas
        total = valores[0]
        pals = [max(1, _contar_palabras_habladas(b)) for b in bloques]
        suma = sum(pals)
        return [round(total * (p / suma), 2) for p in pals]

    sys.exit(
        f"`--ajustar-a` trajo {len(valores)} valores, pero `guion-off.txt` tiene {n} bloques. "
        "Pasá un valor total, exactamente uno por bloque o `medicion`."
    )


def _limpiar_y_ajustar(
    entrada_wav: Path,
    salida_wav: Path,
    velocidad: float,
    pausa_max: float,
    objetivo_s: float | None,
) -> tuple[float, float]:
    """Limpia silencios largos, convierte a 48 kHz mono y ajusta suavemente al objetivo en segundos si se pide."""
    tmp_limpio = salida_wav.with_name(salida_wav.stem + "-clean-tmp.wav")
    filtro_silencio = (
        f"silenceremove=start_periods=1:start_duration=0.05:start_threshold=-42dB:"
        f"stop_periods=-1:stop_duration={pausa_max:.2f}:stop_threshold=-42dB,aresample=48000"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-threads", "4", "-i", str(entrada_wav),
         "-ac", "1", "-ar", "48000", "-af", filtro_silencio, "-c:a", "pcm_s16le", str(tmp_limpio)],
        check=True,
    )
    dur_limpia = _duracion(tmp_limpio)

    factor = velocidad
    if objetivo_s and objetivo_s > 0.5 and dur_limpia > 0.1:
        factor_req = dur_limpia / objetivo_s
        factor = max(ATEMPO_MIN, min(ATEMPO_MAX, factor_req))
        if factor_req > ATEMPO_MAX:
            print(
                f"  ⚠ Texto largo para {objetivo_s:.2f} s (dura {dur_limpia:.2f} s limpio; "
                f"tope natural {ATEMPO_MAX}x). Conviene acortar ~{int((dur_limpia - objetivo_s * ATEMPO_MAX) * 3)} palabras."
            )
        elif factor_req < ATEMPO_MIN:
            print(
                f"  ⚠ Texto corto para {objetivo_s:.2f} s (dura {dur_limpia:.2f} s limpio; "
                f"piso natural {ATEMPO_MIN}x). Queda aire al final o conviene sumar palabras."
            )

    if abs(factor - 1.0) > 0.005:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-threads", "4", "-i", str(tmp_limpio),
             "-ac", "1", "-ar", "48000", "-af", f"atempo={factor:.3f}", "-c:a", "pcm_s16le", str(salida_wav)],
            check=True,
        )
        tmp_limpio.unlink(missing_ok=True)
    else:
        tmp_limpio.replace(salida_wav)

    return _duracion(salida_wav), round(factor, 3)


def _leer_bloques_dirigidos(archivo: Path) -> list[tuple[str, str]]:
    """Devuelve [(texto, direccion_del_bloque)]. Las líneas que empiezan con `@` son dirección actoral."""
    crudo = archivo.read_text(encoding="utf-8")
    bloques = []
    for parte in crudo.split("\n---"):
        lineas = [l.strip() for l in parte.strip().splitlines() if l.strip() and not l.strip().startswith("#")]
        direccion = " ".join(l[1:].strip() for l in lineas if l.startswith("@"))
        texto = " ".join(l for l in lineas if not l.startswith("@")).strip()
        if texto:
            bloques.append((texto, direccion))
    return bloques


def _leer_bloques(archivo: Path) -> list[str]:
    return [t for t, _ in _leer_bloques_dirigidos(archivo)]


def _normalizar(texto: str) -> list[str]:
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", sin_tildes)


def _problemas_de_toma(dicho: str, texto: str) -> list[str]:
    """Compara lo que dijo la toma con el guion: instrucción leída, repeticiones y frases comidas."""
    limpio = _limpiar_tags_para_gemini38(texto)
    guion, toma = _normalizar(limpio), _normalizar(dicho)
    if not guion:
        return []
    if not toma:
        return ["no se entiende ninguna palabra"]
    problemas = []
    leidas = [
        m for m in ("director", "transcript", "acotacion", "scene")
        if any(p.startswith(m) for p in toma) and not any(p.startswith(m) for p in guion)
    ]
    if leidas:
        problemas.append(f"leyó la instrucción en voz alta ({', '.join(leidas)})")
    if len(toma) > len(guion) * 1.15:
        problemas.append(f"dijo {len(toma)} palabras y el guion tiene {len(guion)}: repitió o agregó texto")
    tramos = [t for t in SequenceMatcher(None, guion, toma, autojunk=False).get_matching_blocks() if t.size]
    dichas = {k for t in tramos for k in range(t.a, t.a + t.size)}
    if tramos and tramos[0].b >= 4:
        problemas.append("agregó palabras antes del guion")
    frases = [f for f in (_normalizar(x) for x in re.split(r"[.?!]+(?:\s+|$)", limpio)) if f]
    if frases and not dichas & set(range(len(frases[0]))):
        problemas.append("falta la primera frase")
    if frases and not dichas & set(range(len(guion) - len(frases[-1]), len(guion))):
        problemas.append("falta la última frase")
    hueco = max_hueco = 0
    for k in range(len(guion)):
        hueco = 0 if k in dichas else hueco + 1
        max_hueco = max(max_hueco, hueco)
    if max_hueco >= 8:
        problemas.append(f"falta o cambió un tramo de {max_hueco} palabras")
    return problemas


def _verificar_toma(wav: Path, texto: str) -> list[str] | None:
    """Transcribe la toma y devuelve sus problemas (vacío = limpia; None = no se pudo transcribir)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from transcribir import _transcribir_hyperframes  # misma transcripción que usa el pipeline
        palabras = _transcribir_hyperframes(wav, "small", "es")
    except Exception as e:  # noqa: BLE001
        print(f"  (verificación: no se pudo transcribir: {e}; escuchala a oído)")
        return None
    return _problemas_de_toma(" ".join(str(w.get("texto") or w.get("text") or "") for w in palabras), texto)


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera voz en off natural en local con Google AI Studio (Gemini TTS).")
    ap.add_argument("carpeta", type=Path, nargs="?", help="Carpeta del episodio (con guion-off.txt)")
    ap.add_argument("--listar-voces", action="store_true", help="Muestra voces recomendadas de Gemini TTS")
    ap.add_argument("--voz", default=VOZ_DEFECTO, help=f"Nombre de voz Gemini TTS (default: {VOZ_DEFECTO})")
    ap.add_argument("--formato", choices=sorted(ESTILOS_FORMATO), default="explicador",
                    help="Dirección base según formato/estilo (cartoon, comedia, documental, explicador, noticia, tutorial, anuncio)")
    ap.add_argument("--estilo", default=None, help="Dirección actoral base (pisa la del --formato)")
    ap.add_argument("--escena", default=None, help="Contexto de la escena (pisa el del --formato)")
    ap.add_argument("--plano", action="store_true", help="Modo legado: manda solo texto, sin dirección actoral")
    ap.add_argument("--prueba", type=str, default=None,
                    help="Toma de prueba: genera solo los bloques de --bloques en audio/pruebas/<nombre>-NN.wav (no toca tiempos.json)")
    ap.add_argument("--bloques", type=str, default=None, help="Bloques a generar, ej. 2 o 1,3 (por defecto todos)")
    ap.add_argument("--guion", type=Path, default=None, help="Archivo de guion alternativo (default: guion-off.txt)")
    ap.add_argument("--verificar", action="store_true",
                    help=f"Transcribe cada toma y la rehace sola (hasta {TOMAS_MAX}) si leyó instrucciones, repitió o se comió frases")
    ap.add_argument("--modelo", default=MODELO_DEFECTO, help=f"Modelo TTS (default: {MODELO_DEFECTO})")
    ap.add_argument("--velocidad", type=float, default=1.00, help="Velocidad base si no usás --ajustar-a (default: 1.00 natural)")
    ap.add_argument("--pausa-max", type=float, default=0.55, help="Pausa máxima permitida en segundos (default: 0.55 para conservar aire narrativo)")
    ap.add_argument(
        "--ajustar-a",
        type=str,
        default=None,
        help="Objetivo en segundos: un número (42.5), lista por bloque (28.5,9.0) o `medicion` (lee clips/medicion.json)",
    )
    ap.add_argument("--sin-aire", action="store_true",
                    help="No agrega el aire entre bloques (por defecto aire_voz.py deja 0,3-0,5 s en cada unión y más al abrir capítulo)")
    ap.add_argument("--confirmar", action="store_true", help="Ejecuta el llamado a la API de Gemini TTS (con tu clave y tu cuenta)")
    ap.add_argument("--motivo", help="Para qué es esta voz (queda en gastos.jsonl)")
    ap.add_argument("--solo-medir", action="store_true", help="Re-procesa WAV crudos existentes sin volver a llamar a la API")
    args = ap.parse_args()

    if args.listar_voces:
        print("Voces recomendadas de Gemini TTS (el registro sale de `marca.json`):")
        for nombre, desc in VOCES_RECOMENDADAS.items():
            print(f"  - {nombre:10s}: {desc}")
        return

    if not args.carpeta:
        sys.exit("Indicá la carpeta del episodio o usá `--listar-voces`.")

    guion = args.guion or (args.carpeta / "guion-off.txt")
    estilo_base = args.estilo or ESTILOS_FORMATO[args.formato]
    escena_base = args.escena or ESCENAS_FORMATO[args.formato]
    if not guion.is_file():
        sys.exit(f"No existe {guion}. Escribí ahí la voz en off continua (o separá tramos con `---`).")

    dirigidos = _leer_bloques_dirigidos(guion)
    numeros = list(range(1, len(dirigidos) + 1))  # número real de cada bloque en el guion
    if args.bloques:
        elegidos = [int(x) for x in args.bloques.split(",") if x.strip()]
        dirigidos = [dirigidos[i - 1] for i in elegidos]
        numeros = elegidos
    bloques = [t for t, _ in dirigidos]
    direcciones = [d for _, d in dirigidos]
    if not bloques:
        sys.exit(f"{guion} no tiene texto.")

    objetivos = _resolver_objetivos(args.ajustar_a, args.carpeta, bloques)
    total_palabras = sum(_contar_palabras_habladas(b) for b in bloques)
    print(f"Episodio: {args.carpeta.name}")
    print(f"Motor: Gemini TTS ({args.modelo}) · Voz: {args.voz}")
    print(f"Bloques [OFF]: {len(bloques)} · Palabras habladas: {total_palabras}")
    for idx, (b, obj) in enumerate(zip(bloques, objetivos), start=1):
        pal = _contar_palabras_habladas(b)
        txt_obj = f" → objetivo {obj:.2f} s" if obj else ""
        print(f"  · Bloque {idx:02d}: {pal} palabras{txt_obj}")

    if not args.confirmar and not args.solo_medir:
        print("\nModo vista previa (no llamó a la API). Para generar, corré de nuevo con `--confirmar`.")
    if not args.solo_medir:
        # Estimado orientativo (la voz de Gemini se cobra por audio generado; sin facturación puede ser gratis).
        llamadas = TOMAS_MAX if args.verificar else 1
        usd = round(total_palabras * USD_POR_PALABRA * llamadas, 4)
        if not gasto.autorizar(args.carpeta, "google", f"voz Gemini {args.modelo}, {total_palabras} palabras"
                               + (f", hasta {llamadas} tomas por bloque" if llamadas > 1 else ""), usd, args.confirmar,
                               args.motivo or "voz del guion aprobado"):
            return
        _clave_gemini()  # sin clave corta acá, antes de anotar nada
        gasto.anotar(args.carpeta, "google", f"voz Gemini {args.modelo}", usd)

    carpeta_audio = args.carpeta / "audio"
    if args.prueba:
        carpeta_audio = carpeta_audio / "pruebas"
    carpeta_audio.mkdir(parents=True, exist_ok=True)
    prefijo = args.prueba or "off"

    tiempos = []
    con_problemas: list[int] = []
    total_dur = 0.0
    for pos, (texto, objetivo_bloque) in enumerate(zip(bloques, objetivos), start=1):
        idx = numeros[pos - 1]  # con --bloques 3 escribe off-03.wav, no off-01.wav
        raw_wav = carpeta_audio / f"{prefijo}-{idx:02d}-raw.wav"
        wav = carpeta_audio / f"{prefijo}-{idx:02d}.wav"
        direccion = direcciones[pos - 1]
        estilo_bloque = estilo_base + (f"\nEn este bloque en particular: {direccion}" if direccion else "")
        if args.solo_medir and not raw_wav.is_file():
            sys.exit(f"Falta {raw_wav.name}. Medición cancelada sin llamar a la API.")
        genera = not args.solo_medir
        for toma in range(1, TOMAS_MAX + 1):
            if genera:
                pcm = _llamar_gemini_tts(texto, args.voz, estilo_bloque, args.modelo, escena_base, actuado=not args.plano)
                _guardar_pcm_como_wav(pcm, raw_wav)
            dur, factor = _limpiar_y_ajustar(raw_wav, wav, args.velocidad, args.pausa_max, objetivo_bloque)
            problemas = _verificar_toma(wav, texto) if args.verificar else None
            if problemas == []:
                print(f"  ✓ Bloque {idx:02d}: limpio en la toma {toma}.")
            if not problemas:
                break
            print(f"  ⚠️  Bloque {idx:02d}, toma {toma}: {'; '.join(problemas)}.")
            if not genera or toma == TOMAS_MAX:
                con_problemas.append(idx)
                break
        total_dur += dur
        pal = _contar_palabras_habladas(texto)
        dif = round(dur - objetivo_bloque, 2) if objetivo_bloque else None
        tiempos.append({
            "bloque": idx,
            "archivo": f"audio/{wav.name}",
            "palabras": pal,
            "objetivo_s": objetivo_bloque,
            "duracion_s": dur,
            "diferencia_s": dif,
            "velocidad_aplicada": factor,
            "pps": round(pal / dur, 2) if dur > 0 else 0,
            "texto": texto,
            "direccion": direccion,
        })
        aviso = f" (dif {dif:+.2f} s)" if dif is not None else ""
        print(f"  {wav.name} → {dur:5.2f} s ({pal} pal · {factor}x){aviso}")

    resumen = {
        "motor": "gemini-tts",
        "voz": args.voz,
        "modelo": args.modelo,
        "formato": args.formato,
        "estilo": estilo_base,
        "modo": "plano" if args.plano else "actuado",
        "total_bloques_off": len(tiempos),
        "total_palabras_off": total_palabras,
        "duracion_total_off_s": round(total_dur, 2),
        "bloques": tiempos,
    }
    if con_problemas:
        lista = ",".join(map(str, con_problemas))
        print(f"\n⚠️  Quedaron con problemas los bloques {lista}: rehacer con --bloques {lista} antes de montar.")
    if args.prueba:
        print(f"\nToma de prueba lista en {carpeta_audio} (tiempos.json del episodio sin tocar).")
        return
    salida_json = carpeta_audio / "tiempos.json"
    if args.bloques and salida_json.is_file():
        # Rehacer bloques sueltos: se conservan los demás bloques ya generados.
        previo = json.loads(salida_json.read_text(encoding="utf-8"))
        por_num = {b["bloque"]: b for b in previo.get("bloques", [])}
        por_num.update({b["bloque"]: b for b in tiempos})
        tiempos = [por_num[k] for k in sorted(por_num)]
        total_dur = sum(b["duracion_s"] for b in tiempos)
        resumen.update({
            "total_bloques_off": len(tiempos),
            "total_palabras_off": sum(b["palabras"] for b in tiempos),
            "duracion_total_off_s": round(total_dur, 2),
            "bloques": tiempos,
        })
    salida_json.write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nTotal voz en off: {total_dur:.2f} s · Guardado en {salida_json}")
    if not args.sin_aire:
        # Los bloques salen sin silencio en las puntas: sin este paso la unión entre bloques queda en 0 s y suena
        # apurada (lección del 10/12/2026). Mide y completa; se puede repetir sin acumular.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import aire_voz
        print()
        aire_voz.aplicar(args.carpeta)


if __name__ == "__main__":
    main()
