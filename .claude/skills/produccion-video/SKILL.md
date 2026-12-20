---
name: produccion-video
description: Motor y método completo de producción audiovisual con IA («guion primero»), abierto y adaptable a cualquier marca. Usar SIEMPRE que la persona quiera crear, planificar, guionar, generar, montar, revisar o publicar un video (Reels/Shorts/TikTok 9:16, YouTube 16:9, cartoon, documental, infografía, collage editorial, tutorial o anuncio), o cuando pida levantar o configurar el motor de videos. Guía el arranque desde cero, pregunta qué tipo y estilo de video hacer, sincroniza voz y gráficas, exige aprobación humana antes de gastar y antes de publicar, y mejora con cada video.
---

# Producción audiovisual con IA (guion primero)

**Meta:** ayudar a cualquier persona (sepa programar o no) a producir videos cortos (`9:16`) o largos (`16:9`) con calidad editorial usando este motor de línea de comandos y el método paso a paso.

Todo lo propio de la marca (nombre, color de acento, estilo por defecto, voz, registro del narrador, personajes, cuentas y reglas de tono) vive en **`marca.json`** en la raíz del repo, y las herramientas lo leen desde `herramientas/config.py`. Nunca fijes esos valores dentro del código ni inventes datos de marca.

En esta skill, «el dueño» es la persona que te pide el video, aprueba y publica, y `<ep>` es la carpeta del episodio (por ejemplo `videos/2026-12-20-mi-video/`).

---

## Paso 0 — Arranque guiado y entrevista (SIEMPRE antes de escribir una línea)

No saltes directo al guion ni asumas que la persona ya configuró el entorno. Sigue estos cuatro pasos cortos en orden:

### 0.1 Comprobar el entorno (1 comando, sin exponer claves)

```bash
python3 herramientas/iniciar.py
```

- Si falta **Python 3.10+, Node 20+ o `ffmpeg`**, dale a la persona el comando exacto de instalación para su sistema (lo imprime el propio script) y espera a que lo instale antes de seguir.
- Nunca leas ni muestres el contenido de `.env` ni imprimas claves de API.

### 0.2 Si es la primera vez (no existe `marca.json`)

No le pidas a la persona que edite JSON a mano. Hazle **5 preguntas cortas** en un solo mensaje:
1. ¿Cómo se llama tu canal, proyecto o marca?
2. ¿Qué color principal te identifica (hex o nombre de color para elegir juntos)?
3. ¿En qué idioma, acento y trato habla tu narrador? (ej. *español neutro de tú*, *rioplatense con vos*, *español de España*, *inglés*).
4. ¿Tienes personajes propios o vas a usar solo gráficas, capturas o tu cámara?
5. ¿Qué llamada a la acción sueles usar al cierre? (ej. *suscribirse*, *visitar tu web*, *comentar una palabra*).

Con sus respuestas, crea `marca.json` y `.env` usando el asistente:

```bash
python3 herramientas/iniciar.py --configurar \
  --nombre "Nombre" --acento "#9B5CFF" --estilo marca --formato 9x16 \
  --voz Charon --registro "español neutro, de tú" --cta "Suscríbete para más"
```

Si la persona todavía nunca probó el motor en su compu, ofrécele correr la **demo a `$0` sin API keys** (`python3 herramientas/iniciar.py --demo`) para ver un MP4 terminado en menos de un minuto.

### 0.3 Entrevista del video (obligatoria antes de guionar cada pieza)

Pregunta de forma clara y en un solo mensaje lo que falte definir para **este video**:

1. **Tema y objetivo:** ¿de qué trata el video, para quién es y qué quieres que pase al final? (Si hay un enlace, repo o referencia, pídelo).
2. **Formato:**
   - **`9x16` Vertical** (Instagram Reels, TikTok, YouTube Shorts).
   - **`16x9` Horizontal** (YouTube largo con capítulos + opción de recortes verticales).
3. **Estilo visual** *(muestra estas opciones claras para que elija uno)*:
   - **`cartoon` · Cartoon / Animación actuada:** personajes con humor, ritmo rápido y sombreado limpio.
   - **`documental` · Documental con archivo:** tono cinematográfico, fechas, historia real y planos de archivo (funciona a `$0` con dominio público).
   - **`infografia` · Infografía / Explicador:** contadores, diagramas y analogías para explicar ideas complejas.
   - **`collage` · Collage editorial:** contraste claro/oscuro, opinión fuerte, «promesa vs. realidad».
   - **`tutorial` · Tutorial de pantallas:** paso a paso con capturas reales, código y ventanas animadas (`$0`).
   - **`respuesta` · Respuesta rápida (30 s):** veredicto directo, tipografía gigante y ritmo alto (`$0`).
   - **`marca` · Estilo propio de tu marca:** usa el color de acento de tu `marca.json` con estética editorial limpia.
   - **Con presentador (estilo Max in the Loop):** escenario 3D, consola con el video comentado y una persona o avatar que conduce. Se arma con el kit `herramientas/kit_presentador/` (ver `referencias/09-presentador.md`). El presentador lo graba la persona o lo genera con su proveedor y su clave.
4. **Voz:**
   - **Voz IA actuada (Gemini TTS):** requiere `GEMINI_API_KEY` en `.env` (puedes mostrar voces con `python3 herramientas/voz_gemini.py --listar-voces`).
   - **Voz de Fish Audio:** requiere `FISH_API_KEY` y la voz elegida en `marca.json` → `voz.fish_voz` (`voz_fish.py`).
   - Cualquier voz con IA la paga la persona con su propia cuenta: dile cuál le conviene y que cree **su** clave. `python3 herramientas/claves.py` muestra cuáles tiene sin mostrarlas.
   - **Voz o cámara real de la persona:** se usa su audio original sin clonar ni distorsionar.
   - **Sin voz (`$0`):** solo tipografía cinética + música/efectos.
5. **Presupuesto visual:**
   - **`$0`:** solo gráficas del motor (`frases`, contadores, diagramas, código), capturas reales, archivo libre o cámara.
   - **Con generador de imágenes/clips IA:** el servicio que ya pague la persona (Flow, Veo, Kling, Runway, Midjourney, etc.), acordando un **tope máximo** antes de empezar.

### 0.4 Crear la carpeta del episodio y leer aprendizajes

1. Crea la carpeta ordenada con las decisiones guardadas en `encargo.json`:
   ```bash
   python3 herramientas/iniciar.py --nuevo "<tema-corto>" \
     --formato <9x16|16x9> --estilo <estilo> \
     --objetivo "<objetivo>" --presupuesto "<presupuesto>"
   ```
2. Lee **`.claude/skills/produccion-video/APRENDIZAJES.md`** (las lecciones generales y las propias de la marca). Es obligatorio y manda sobre el resto.
3. Abre solo el módulo de `.claude/skills/produccion-video/referencias/` que toque en cada etapa. No cargues todo junto.

---

## El orden no se negocia

```
0 ARRANQUE ─► 1 GUION ─► 2 VOZ (prueba) ─► 3 STORYBOARD ─► [FRENO 1: OK del dueño]
          ─► 4 GENERAR ─► 5 VOZ final ─► 6 MONTAJE ─► 7 REVISIÓN ─► [FRENO 2: OK del dueño]
          ─► 8 PUBLICAR ─► 9 APRENDER
```

- **Nada visual se genera antes del guion y del storyboard aprobado.**
- **Biblioteca primero:** antes de generar un clip o imagen nueva, busca con `python3 herramientas/biblioteca.py buscar --texto "<qué buscas>"`. Si la frase pide algo propio, se genera y luego se cataloga.
- **Un solo sistema visual por video** (el elegido en el Paso 0.3, detallado en `04-estilos.md`). La variedad está *entre* videos y en los encuadres dentro del mismo sistema.

| Paso | Módulo (`.claude/skills/produccion-video/`) | Qué sale |
|---|---|---|
| 1 Guion | `referencias/01-guion.md` | `guion.md` (con capítulos/recortes si es largo) + `guion-off.txt` con líneas `@` |
| 2 y 5 Voz | `referencias/02-voz.md` | toma de prueba de 20–30 s → voz final verificada + pausas naturales |
| 3 Storyboard | `referencias/03-storyboard.md` + `plantillas/storyboard.md` | `storyboard.md`: frase → visual → fuente → transición → costo + tabla reutilizado/nuevo |
| — Estilos | `referencias/04-estilos.md` | paleta, ritmo y vocabulario visual de los 7 sistemas |
| 4 Generar | `referencias/05-generar.md` | clips, composiciones transparentes, capturas o archivo; todo catalogado en `biblioteca/` |
| 6 Montaje | `referencias/06-montaje.md` | `plan-montaje.json` → render con HyperFrames (`frases`, escenas y transiciones) + mezcla limpia |
| 7 Revisión | `referencias/07-revision.md` | hoja «frase ↔ cuadro» (`revisar.py`), checklist de director y QA técnico (`hoja.py qa`) |
| 8 Publicar | `referencias/08-publicar.md` | YouTube / Instagram / TikTok (solo con «sí» explícito por pieza y red) |
| — Con presentador | `referencias/09-presentador.md` | kit visual 3D, `alinear.py`, tomas del presentador con el proveedor elegido y render del kit |
| 9 Aprender | `APRENDIZAJES.md` | lecciones nuevas y reglas que mejoran los próximos videos |

---

## Frenos humanos y control de gasto

- **Freno 1 (antes de gastar):** entregar guion + toma de prueba de voz (si lleva voz IA) + storyboard completo con costo estimado. **Sin el «sí» del dueño no se gasta un solo crédito ni se llama a APIs pagas.**
- **Freno 2 (antes de publicar):** entregar el MP4 final ya revisado + la hoja `render/revision/index.html`. **Sin el «sí» del dueño no se sube ni programa nada.**
- **Tope explícito:** el presupuesto acordado en `encargo.json` no se supera nunca sin volver a preguntar. Presupuesta siempre con el precio real que muestre el generador antes de enviar.
- **Suscripción antes que API:** si el plan del usuario incluye imágenes o clips sin cargo por unidad, úsalo primero. `generar_imagen_nb3.py` cobra por imagen y es solo respaldo con «sí» explícito.
- **Las claves y el gasto son de la persona.** El motor no trae claves ni crédito. Cada herramienta paga (`voz_fish.py --confirmar`, `presentador.py`, `clip.py`, `generar_imagen_nb3.py`) solo cotiza si no recibe `--si` (o `--confirmar`) y un `--motivo`, respeta el `presupuesto` de `encargo.json` y anota en `gastos.jsonl`. Pasa `--si` solo después del «sí» de la persona para ese pedido exacto.
- **Otro proveedor:** si la persona usa un servicio que no está en `herramientas/proveedores/`, copia `plantilla.py`, lee con ella la documentación oficial de ese servicio y completa las funciones. La clave va en su llavero o en `.env`, nunca en el código.

---

## Reglas duras (valen en todos los pasos)

- Nada se publica, programa ni gasta fuera de lo aprobado. Un «sí» vale solo para esa pieza y ese destino.
- Una marca por conversación: no mezclar identidades ni cuentas.
- Nunca personas reales sin permiso ni proyectos open source sin crédito visible y nombrado al autor.
- Cumplir siempre el tono y las prohibiciones de `marca.json`.
- No borrar material: lo retirado va a `_archivo/` dentro del episodio.
- Cuidar la computadora del usuario: renderizar con `--workers 2` por defecto y un solo render pesado a la vez.

---

## Mejora continua (obligatoria al cerrar cada video)

Al terminar un video (publicado o descartado):
1. Anotar en `.claude/skills/produccion-video/APRENDIZAJES.md` → «Tus aprendizajes» lo que dijo el dueño, qué falló, qué funcionó y qué regla cambia.
2. Si una lección se repite 2 veces, subirla a regla en el módulo correspondiente.
3. Catalogar en `biblioteca/` todo lo reutilizable (clips genéricos, prompts ganadores, escenas a medida o referencias).

---

## Mapa rápido de herramientas (`python3 herramientas/<nombre>.py --help`)

- **Arranque:** `iniciar.py` (diagnóstico, configuración de `marca.json`, `--listar-estilos`, `--nuevo`, `--demo`).
- **Configuración:** `config.py` (lee `marca.json` y `.env`).
- **Voz:** `voz_gemini.py` (voz actuada por bloques + `--verificar` con reintento automático) · `aire_voz.py` (pausas naturales entre bloques) · `transcribir.py` (tiempos palabra por palabra en `audio/palabras.json`).
- **Imágenes por API (respaldo con «sí»):** `generar_imagen_nb3.py` (sin `--si` solo cotiza).
- **Claves y gasto:** `claves.py` (estado, `guardar`, `borrar`) · `gasto.py` (tope y registro; lo usan las herramientas pagas).
- **Con presentador:** `kit_presentador/kit.py` (`nuevo`, `preparar`, `fotos`, `titila`, `video`) · `alinear.py` (tiempos de cada palabra → `tiempos.json`) · `presentador.py` y `clip.py` (proveedor elegido) · `voz_fish.py`.
- **Biblioteca:** `biblioteca.py` (`agregar`, `buscar`, `listar`, `usar`).
- **Montaje y sonido:** `compaginar.py` + `estilo_v3.py` + `escena_frases.py` · `escena_medida.py` (escenas HTML/Three.js a medida) · `medir_clips.py` · `mezcla_pro.py` (voz natural ~`-16 LUFS`, ducking y SFX) · `generar_sfx_base.py` (8 SFX libres de derechos).
- **Revisión y todo junto:** `revisar.py` (hoja «frase ↔ cuadro») · `hoja.py` (hojas de contactos y `qa`) · `producir.py` (transcribir → compaginar → mezclar → QA en un comando).
- **Publicación (opcional):** `subir_youtube.py`, `subir_instagram.py`, `subir_buffer.py` (sin `--confirmar` solo simulan).
