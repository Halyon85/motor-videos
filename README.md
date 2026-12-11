# Motor de videos con IA

Un sistema para producir videos cortos y largos con ayuda de un agente de IA (Claude Code, Codex u otro): del guion
al video publicado, con dos frenos donde una persona aprueba antes de gastar y antes de publicar.

No es una app con botones: son **herramientas de línea de comandos** más una **skill** que le enseña al agente el
método completo. Tú le pides el video; el agente sigue el método y usa las herramientas.

## Cómo es el método

`guion → voz de prueba → storyboard → freno 1 → generar → montaje → revisión → freno 2 → publicar → aprender`

- **Guion primero.** Cada imagen, clip o gráfica se elige frase por frase según lo que se dice.
- **Freno 1:** apruebas guion, voz y storyboard antes de gastar en generar nada.
- **Freno 2:** ves el video terminado antes de que se publique.
- **Biblioteca:** todo lo que se genera se cataloga para reutilizarlo y no pagarlo dos veces.
- **Aprender:** cada video deja anotado qué salió mal, para no repetirlo.

El detalle está en `.claude/skills/produccion-video/`.

## Qué necesitas

- Python 3.10 o más nuevo (las herramientas no usan paquetes externos).
- Node 22 o más nuevo (para `npx hyperframes`, que arma y renderiza el video).
- `ffmpeg` instalado.
- Una clave de Google AI Studio para la voz (Gemini TTS).
- Un generador de clips e imágenes a tu elección. El método está pensado para usar el que ya pagas.
- Opcional, para publicar: acceso a la API de YouTube, de Instagram (Meta), de Buffer y un depósito Cloudflare R2.

Funciona en macOS y en Linux. En macOS las claves pueden vivir en el Llavero; en Linux van en `.env`.

## Puesta en marcha

1. Copia `marca.ejemplo.json` como `marca.json` y completa el nombre de tu canal, tu color de acento y tu voz.
2. Copia `.env.ejemplo` como `.env` y pon solo las claves que vayas a usar. `.env` y `marca.json` no se suben.
3. Abre la carpeta con tu agente y pídele un video. La skill `produccion-video` se carga sola.

## Las herramientas

| Herramienta | Para qué sirve |
|---|---|
| `config.py` | Lee `marca.json` y `.env`. Todas las demás toman la marca de acá |
| `voz_gemini.py` | Genera la voz en off por bloques, con actuación por bloque |
| `aire_voz.py` | Deja una pausa natural entre bloques de voz (la llama sola la herramienta de voz) |
| `transcribir.py` | Saca el tiempo de cada palabra para sincronizar imágenes y subtítulos |
| `compaginar.py` | Arma el video a partir del plan de montaje y lo renderiza |
| `estilo_v3.py`, `escena_frases.py`, `escena_medida.py` | El sistema visual: placas, gráficas, subtítulos y escenas a medida |
| `mezcla_pro.py` | Mezcla final de audio a volumen de plataforma |
| `revisar.py`, `hoja.py` | Control técnico y hojas de cuadros para revisar el video sin verlo entero |
| `biblioteca.py` | Catálogo de todo lo reutilizable |
| `medir_clips.py`, `producir.py` | Medición de clips y corrida completa de la posproducción |
| `generar_imagen_nb3.py` | Imágenes por API (cobra por imagen; es el respaldo) |
| `generar_sfx_base.py` | Crea un paquete básico de efectos de sonido, libre de derechos |
| `subir_youtube.py`, `subir_instagram.py`, `subir_buffer.py` | Publicación. Sin `--confirmar` solo simulan |

Cada una explica su uso con `python3 herramientas/<nombre>.py --help`.

## Seguridad

- Ninguna herramienta publica sin `--confirmar`, y publicar en público pide además `--publicar-ahora`.
- Las claves nunca se imprimen ni se guardan en archivos del repo.
- Material de terceros y sus licencias: `LICENCIAS-TERCEROS.md`.

## Créditos y licencia

Creado por **Max**, de [Max in the Loop](https://instagram.com/max_intheloop), junto a
[**Halyon Team**](https://halyon.team).

Es el mismo sistema con el que se hacen los videos del canal. Úsalo, cámbialo y hazlo tuyo: licencia
[MIT](LICENSE).
