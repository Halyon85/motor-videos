# Motor de Producción Audiovisual con IA

> **Open source (MIT) · Hecho por [Halyon Team](https://halyon.team) y [Max in the Loop](https://www.youtube.com/@max_intheloop)**

Un motor completo + **skill para agentes de IA** (**Claude Code, Codex, Antigravity, Cursor, Gemini CLI** u otro) que convierte a tu IA en tu asistente de producción audiovisual: del guion al video renderizado y revisado, con **dos frenos humanos obligatorios** para que nunca gaste créditos ni publique sin tu aprobación.

No es una app llena de botones ni una promesa mágica: son **herramientas locales en Python + HyperFrames + `ffmpeg`** y una **skill** que le enseña a tu agente el método completo, pregunta qué tipo y estilo de video quieres hacer, y arma todo paso a paso.

---

## Arranca en 3 pasos

### 1. Requisitos previos
- **Python 3.10+** (sin paquetes `pip` obligatorios: usa librería estándar; `numpy` es opcional y suma algunos controles).
- **Node.js 20+** (recomendado 22+, para `npx hyperframes`).
- **`ffmpeg`** instalado en tu sistema.
- *(Opcional)* Una clave gratuita de [Google AI Studio](https://aistudio.google.com/apikey) en `.env` si quieres generar voz IA actuada con Gemini TTS.
- *(Opcional)* El generador de clips/imágenes IA que ya uses (Flow, Veo, Kling, Runway, Midjourney, etc.) si quieres escenas actuadas.
- *(Opcional)* Una cuenta propia en el proveedor de voz o de presentador que elijas (ver «Qué es gratis y qué no»).

### 2. Clona y comprueba que anda en tu compu (a `$0`, sin API keys)

```bash
git clone https://github.com/Halyon85/motor-videos.git
cd motor-videos

# Comprueba que Python, Node y ffmpeg estén listos
python3 herramientas/iniciar.py

# Renderiza un video vertical de demostración sin gastar nada ni poner claves
python3 herramientas/iniciar.py --demo
```

Si todo sale bien, vas a tener tu primer video listo en `videos/ejemplo-demo/render/short-final.mp4` y su hoja de control visual en `videos/ejemplo-demo/render/qa/`.

### 3. Abre la carpeta con tu agente de IA y pídele tu video

Abre `motor-videos` en **Claude Code, Codex, Antigravity, Cursor o Gemini CLI** y escribe:

> **«Levanta la skill `produccion-video`, configura mi marca y hagamos mi primer video.»**

La skill se carga sola (está preparada tanto en `.claude/skills/` como en `.agents/skills/` y `AGENTS.md`). Apenas arrancas:
1. Comprueba tu entorno con `herramientas/iniciar.py`.
2. Si es tu primera vez, te hace 5 preguntas cortas y crea tu `marca.json` (sin que edites JSON a mano).
3. Antes de escribir una línea, te entrevista sobre **el tema, el formato (`9x16` o `16x9`), el estilo visual, la voz y el presupuesto (`$0` o tope con IA)**.

---

## 7 estilos visuales listos para elegir

Tu agente te muestra estas opciones antes de guionar cada video (todas funcionan en vertical `9:16` y horizontal `16:9`):

| Estilo (`tema`) | Para qué sirve | Presupuesto |
|---|---|---|
| **`cartoon`** · Cartoon / Animación | Mini-historias, humor y explicadores dinámicos con personajes | Brilla con generador de clips/imágenes |
| **`documental`** · Documental con archivo | Historias reales, cronologías y planos de archivo | Funciona a `$0` (dominio público + gráficas) |
| **`infografia`** · Infografía / Explicador | Desarmar ideas complejas con contadores, barras y diagramas | Funciona a `$0` o con ilustraciones |
| **`collage`** · Collage editorial | Opinión fuerte, «promesa vs. realidad», contraste claro/oscuro | Gráficas, recortes o imágenes por frase |
| **`tutorial`** · Tutorial de pantallas | Enseñar una herramienta, código o flujo paso a paso | Funciona a `$0` (capturas + ventanas animadas) |
| **`respuesta`** · Respuesta rápida (30 s) | Veredicto directo, noticias tech y listas de alto ritmo | Funciona a `$0` (tipografía cinética + sellos) |
| **`marca`** · Estilo propio de tu marca | Usa el color de acento de tu `marca.json` con estética editorial | Funciona a `$0` o con clips propios |

---

## Estilo con presentador (como Max in the Loop)

`herramientas/kit_presentador/` trae el estilo visual de los videos de Max in the Loop, **sin la marca**: escenario 3D con
un aro de luz, una consola con el video que se comenta y el presentador al lado, datos contados con objetos 3D, letra
palabra por palabra y pasos entre escenas. En 16:9 y en 9:16, con el color de acento de tu `marca.json`.

```bash
python3 herramientas/kit_presentador/kit.py instalar
python3 herramientas/kit_presentador/kit.py nuevo videos/mi-video/kit --vertical
python3 herramientas/kit_presentador/kit.py fotos videos/mi-video/kit 1 5 9
```

Lo que **no** trae: la intro del canal, el personaje de Max, su voz ni sus músicas. El presentador lo pones tú: te grabas,
o lo generas con el proveedor que elijas (`presentador.py`). Mientras falta, el video muestra un hueco marcado con su
duración y todo lo demás avanza. Guía completa: [`herramientas/kit_presentador/LEEME.md`](herramientas/kit_presentador/LEEME.md).

## Qué es gratis y qué no

**El motor es gratis y lo será siempre (MIT).** Todo lo que corre en tu compu no cuesta nada: el kit visual, el montaje,
la mezcla, los subtítulos, la transcripción local, los controles y la demo.

Lo que usa servicios de terceros **lo pagas tú, con tu propia cuenta y tu propia clave**. El motor no trae claves, no
usa las de nadie y no tiene crédito incluido:

| Para qué | Proveedores que ya vienen conectados | Clave |
|---|---|---|
| Voz con IA | Gemini TTS (`voz_gemini.py`), Fish Audio (`voz_fish.py`) | `GEMINI_API_KEY`, `FISH_API_KEY` |
| Presentador animado con tu voz | Vivix (`presentador.py`) | `VIVIX_API_KEY` |
| Clips de video | Vivix (`clip.py`) o cualquier generador a mano (Flow, Kling, Runway…) | la de ese servicio |
| Imágenes | Gemini (`generar_imagen_nb3.py`) | `GEMINI_API_KEY` |

- **Multi-proveedor:** si usas otro servicio, copia `herramientas/proveedores/plantilla.py` y completa sus cuatro funciones.
  Tu agente de IA puede hacerlo contigo leyendo la documentación de ese servicio.
- **Tus claves, guardadas en tu compu:** `python3 herramientas/claves.py` muestra cuáles tienes (sin mostrarlas) y
  `python3 herramientas/claves.py guardar vivix` guarda una en el llavero del sistema. También sirve `.env`.
- **Tope de gasto:** cada herramienta paga solo cotiza si no le pasas `--si` (o `--confirmar` en las de voz) y un
  `--motivo`, respeta el `presupuesto` en USD del `encargo.json` del video («0 USD» bloquea todo; sin `encargo.json` no se
  gasta nada) y anota cada gasto en `gastos.jsonl` antes de enviarlo.
- Los precios son de cada proveedor y cambian: el estimado del motor es orientativo, mira tu saldo antes y después.

---

## Cómo es el método

```text
0 arranque guiado → 1 guion → 2 voz de prueba → 3 storyboard → [FRENO 1: tu OK]
                  → 4 generar → 5 voz final → 6 montaje → 7 revisión → [FRENO 2: tu OK]
                  → 8 publicar → 9 aprender
```

- **Guion primero:** nada se genera antes de tener el guion y el storyboard aprobados frase por frase.
- **Freno 1 (antes de gastar):** apruebas guion, voz de prueba, storyboard y costo estimado antes de gastar un crédito.
- **Freno 2 (antes de publicar):** ves el video terminado y la hoja «frase ↔ cuadro» antes de subir nada.
- **Biblioteca:** todo lo reutilizable se cataloga en `biblioteca/` para no generarlo ni pagarlo dos veces.
- **Mejora continua:** cada video deja anotado qué funcionó y qué falló en `APRENDIZAJES.md`.

---

## Las herramientas

Cada script explica sus opciones con `python3 herramientas/<nombre>.py --help`:

| Herramienta | Para qué sirve |
|---|---|
| `iniciar.py` | Diagnóstico del entorno, configuración guiada de `marca.json`, `--listar-estilos`, `--nuevo` y `--demo` sin API keys |
| `config.py` | Lee `marca.json` y `.env` sin hardcodear nada de ninguna marca |
| `voz_gemini.py` | Genera voz actuada por bloques (Gemini TTS), con verificación y reintento automático (`--verificar`) |
| `aire_voz.py` | Agrega pausas naturales entre bloques de voz (la llama sola `voz_gemini.py`) |
| `transcribir.py` | Saca tiempos palabra por palabra (`audio/palabras.json`) para sincronizar textos y subtítulos |
| `alinear.py` | Calza la voz final con el guion palabra por palabra y escribe `tiempos.json` y subtítulos para el kit con presentador |
| `kit_presentador/kit.py` | Kit visual con presentador: crea un video desde el ejemplo, prepara clips y renderiza (`fotos`, `titila`, `video`) |
| `presentador.py`, `clip.py` | Presentador animado con tu voz y clips de video, con el proveedor que elijas (solo cotizan sin `--si`) |
| `voz_fish.py` | Voz con Fish Audio, con tu clave y tu voz |
| `claves.py`, `gasto.py` | Tus claves (llavero o `.env`) y el freno de gasto con tope y registro |
| `compaginar.py` | Arma el proyecto HyperFrames a partir de `plan-montaje.json`, valida con `check` y renderiza |
| `estilo_v3.py`, `escena_frases.py`, `escena_medida.py` | Sistema visual: los 7 temas cinéticos, placas, gráficas y escenas HTML/Three.js a medida |
| `mezcla_pro.py` | Mezcla limpia de voz natural (~`-16 LUFS`), música con sidechain ducking y efectos |
| `revisar.py`, `hoja.py` | Hoja visual «frase ↔ cuadro» (`index.html`), hojas de contactos y control técnico (`qa`) |
| `biblioteca.py` | Catálogo de clips, imágenes, prompts y escenas reutilizables |
| `medir_clips.py`, `producir.py` | Medición de clips y corrida completa (`transcribir → compaginar → mezclar → QA`) en un comando |
| `generar_imagen_nb3.py` | Imágenes por API (respaldo opcional con «sí» explícito) |
| `generar_sfx_base.py` | Sintetiza un paquete inicial de 8 efectos de sonido libres de derechos |
| `subir_youtube.py`, `subir_instagram.py`, `subir_buffer.py` | Publicación opcional; sin `--confirmar` solo simulan |

---

## Seguridad y privacidad

- **Ninguna herramienta publica sin `--confirmar`**, y publicar en público exige además `--publicar-ahora`.
- `.env`, `marca.json`, `videos/` y los archivos multimedia pesados están en `.gitignore`: nunca se suben al repo.
- Las claves de API nunca se imprimen ni se guardan en archivos del proyecto. El motor no trae ninguna: cada usuario usa las suyas.
- Ninguna herramienta paga sin `--si` y un `--motivo`, ni pasa el tope de `presupuesto` de `encargo.json`.
- Lo que subes a un proveedor (imágenes, audios) queda en sus servidores con sus reglas: no subas datos de clientes ni voces ajenas sin permiso.
- Material de terceros y licencias: [`LICENCIAS-TERCEROS.md`](LICENCIAS-TERCEROS.md).

---

## Ejemplos reales y créditos

Este sistema es la base open source con la que producimos videos para **[Max in the Loop](https://www.youtube.com/@max_intheloop)** (YouTube, Reels y Shorts).

- YouTube (largos y serie): [youtube.com/@max_intheloop](https://www.youtube.com/@max_intheloop)
- Instagram: [instagram.com/max_intheloop](https://instagram.com/max_intheloop)
- Desarrollo e ingeniería: **[Halyon Team](https://halyon.team)**

Úsalo, cámbialo, crea tus propios estilos y hazlo tuyo: licencia **[MIT](LICENSE)**.
