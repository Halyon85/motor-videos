---
name: produccion-video
description: Sistema de producción de videos con IA «guion primero», para cualquier marca. Usar SIEMPRE para pensar, guionar, storyboardear, generar, montar, revisar o publicar un video — largos 16:9 con capítulos, recortes y Shorts 9:16, noticias, explicadores, repositorios, productos propios o detrás de escena. Analiza el guion frase por frase para elegir la mejor imagen, clip, objeto, gráfica y transición según lo que se dice; voz actuada por bloque; biblioteca de todo lo generado; dos frenos de aprobación humana; y se mejora con cada video. La marca (nombre, colores, tipografías, voz, personajes, cuentas y reglas de tono) se lee de `marca.json`.
---

# Producción de video (guion primero)

**Meta:** videos largos (y sus recortes verticales) con calidad profesional, hechos con IA y con una identidad fija:
la de tu marca. Todo lo que es propio de la marca (nombre, color de acento, voz, registro del narrador,
personajes, cuentas y reglas de tono) vive en **`marca.json`**, en la raíz del repo, y las herramientas lo leen a través de
`herramientas/config.py`. Esta skill nunca fija esos valores: cuando dice «el color de acento» o «la voz», es el de
`marca.json`.

En esta skill, «el dueño» es la persona que aprueba y publica (tú, o quien te encargó el video), y `<ep>` es la
carpeta del episodio (por ejemplo `videos/<AAAA-MM-DD-tema>/`).

## Paso 0 — Antes de tocar nada (siempre)

1. Leer **`APRENDIZAJES.md`** de esta skill (las lecciones generales y las tuyas). Es obligatorio y manda sobre
   todo lo demás.
2. Leer `marca.json` (identidad, voz, personajes, reglas de tono) y, si llevas uno, tu archivo de estado del
   proyecto (qué está en curso, saldo de créditos del generador) y el registro de los últimos videos hechos.
3. Abrir solo el módulo que toca en cada paso (abajo). No cargar todo junto.

## El orden no se negocia

```
1 GUION ─► 2 VOZ (prueba) ─► 3 STORYBOARD ─► [FRENO 1: OK del dueño] ─► 4 GENERAR ─► 5 VOZ final
        ─► 6 MONTAJE ─► 7 REVISIÓN de director ─► [FRENO 2: OK del dueño] ─► 8 PUBLICAR ─► 9 APRENDER
```

- **Nada visual se elige antes del guion.** Ni archivo, ni biblioteca, ni imágenes. El guion se escribe pensando
  qué se va a ver, pero las fuentes se deciden en el storyboard, frase por frase.
- **La biblioteca se consulta en el storyboard para no repetir ni gastar de más, pero no manda:** si la frase pide
  algo propio, se genera.
- **Un solo sistema visual por video** (elegido de `04-estilos.md`). La variedad es *entre* videos, no adentro.

| Paso | Módulo | Qué sale |
|---|---|---|
| 1 Guion | `referencias/01-guion.md` | `guion.md` (con capítulos y recortes si es largo) + `guion-off.txt` con dirección `@` por bloque |
| 2 y 5 Voz | `referencias/02-voz.md` | toma de prueba de 20–30 s → voz final por bloques, verificada |
| 3 Storyboard | `referencias/03-storyboard.md` + `plantillas/storyboard.md` | `storyboard.md`: frase → qué se ve → fuente → transición → costo, con 3–4 imágenes de prueba |
| — Estilos | `referencias/04-estilos.md` | el sistema visual del video y su vocabulario de transiciones |
| 4 Generar | `referencias/05-generar.md` | clips, composiciones sin fondo, capturas, archivo; todo catalogado en `biblioteca/` |
| 6 Montaje | `referencias/06-montaje.md` | `plan-montaje.json` → render 60 fps con escena `frases` y transiciones |
| 7 Revisión | `referencias/07-revision.md` | hoja «frase ↔ cuadro», checklist de director, QA técnico |
| 8 Publicar | `referencias/08-publicar.md` | YouTube / Instagram / TikTok con el «sí» exacto del dueño |
| 9 Aprender | `APRENDIZAJES.md` | lecciones nuevas y reglas que suben de nivel |

## Frenos y gasto

- **Freno 1:** guion + storyboard completo (con imágenes de prueba y costo). Sin este OK no se gasta un crédito.
- **Freno 2:** video terminado. Sin este OK no se publica nada.
- **Pon un tope de gasto por video** antes de empezar y escríbelo en el storyboard. Con el freno 1 aprobado, el
  agente puede gastar en tu generador de clips hasta ese tope sin volver a preguntar, rehaciendo clips fallados
  dentro del tope. Pasado el tope, se pregunta. Como ejemplo de orden de magnitud: con un generador que cobra
  3 créditos por segundo de clip (5 s = 15, 8 s = 24, 10 s = 30), un tope razonable es 90 créditos para un Short
  y 300 para un largo. Ajusta las cifras a tu generador y a tu plan.
- **Presupuesta con el número que muestra el generador antes de enviar**, no con la cuenta hecha a mano: los
  precios cambian y no siempre son lineales.
- **Suscripción antes que API:** si tu plan del generador incluye imágenes sin costo por unidad, genera ahí. La
  API de imágenes (`generar_imagen_nb3.py`) cobra por imagen: solo como respaldo y con un «sí» para ese uso.
- El generador de clips e imágenes lo puede manejar el agente en tu navegador (si tu agente tiene una extensión o
  un MCP de navegador) o tú a mano con los prompts de `prompts.md` (ver `05-generar.md`).

## Reglas duras (se repiten en todos los módulos)

- Nada se publica, programa ni gasta fuera de lo aprobado. Los videos se suben en privado salvo «sí» para público.
- Un «sí» vale para una pieza exacta: no se reutiliza para otra pieza ni para otra red.
- Una marca por conversación: no mezclar piezas de marcas distintas.
- Nunca personas reales, políticos ni proyectos de terceros sin crédito. En repositorios de código abierto:
  crédito al autor en voz y en pantalla.
- Las reglas de tono de `marca.json` (qué se dice, qué nunca se dice, registro y acento del narrador) se cumplen
  en guion, voz, textos en pantalla y publicación.
- No se borra nada: lo que se retira va a `_archivo/`.
- Procesos pesados con límite de núcleos (`--workers 4`).

## Mejora continua (obligatoria al cerrar cada video)

Al terminar (publicado o descartado):
1. Anotar en `APRENDIZAJES.md` → «Tus aprendizajes» lo que dijo el dueño (con sus palabras), qué falló, qué
   funcionó y qué regla cambia. Mantener esa sección corta: cuando pasen 3–5 videos, mover los registros más
   viejos a `APRENDIZAJES-archivo.md` (sin borrar nada).
2. **Si una lección aparece 2 veces, se convierte en regla** en el módulo que corresponde y se marca «→ regla» en
   el registro.
3. Si un estilo, transición, prompt o voz salió muy bien: catalogarlo en `biblioteca/` (tipo `prompt`, `voz`,
   `escena` o `referencia`) para que el próximo video lo encuentre.
4. Si llegan referencias nuevas: analizarlas cuadro a cuadro (ver `04-estilos.md` → «Cómo analizar una
   referencia») y sumar el estilo al catálogo.

## Herramientas

Todas con `python3 herramientas/<archivo>` desde la raíz del repo. Cada una explica sus opciones con `--help`.

- **Configuración:** `config.py` (lee `marca.json`; lo usan las demás herramientas).
- **Voz:** `voz_gemini.py` (voz actuada por bloques) · `aire_voz.py` (pausas entre bloques) · `transcribir.py`
  (`audio/palabras.json`, tiempos palabra por palabra).
- **Imágenes por API (respaldo con «sí»):** `generar_imagen_nb3.py` (transparencia, capas, SVG, ampliar).
- **Biblioteca:** `biblioteca.py` (catálogo de todo lo generado: `agregar`, `buscar`, `listar`, `usar`).
- **Montaje:** `compaginar.py` + `estilo_v3.py` + `escena_frases.py` (montaje 60 fps) · `escena_medida.py`
  (escenas a medida renderizadas a clip) · `medir_clips.py` (mide los clips descargados y puede precargar un plan).
- **Audio final:** `mezcla_pro.py` (mezcla a -14 LUFS) · `generar_sfx_base.py` (pack opcional de efectos
  sintetizados, libres de derechos).
- **Revisión:** `revisar.py` (hoja «frase ↔ cuadro») · `hoja.py` (hoja de contactos y QA técnico).
- **Todo junto:** `producir.py` (transcribir → compaginar → mezclar → QA en un solo comando).
- **Publicación:** `subir_youtube.py`, `subir_instagram.py`, `subir_buffer.py`.

**Marca, claves y cuentas:** `marca.json` se crea copiando `marca.ejemplo.json`, y `.env` copiando
`.env.ejemplo` (ahí están los nombres de las variables que espera cada herramienta). Las claves de API van en
variables de entorno o en ese `.env`, que no se sube al repositorio. Nunca se escriben en `marca.json`, en el
guion, en `subida.md` ni en un mensaje.

Skills de apoyo, si las tienes instaladas: HyperFrames (composición, animación, fotogramas clave), Three.js y GSAP
para las escenas a medida.
