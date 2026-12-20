# 06 · Montaje (HyperFrames · 60 fps)

Del storyboard aprobado sale `<ep>/plan-montaje.json`.
Motor: `herramientas/compaginar.py` + `estilo_v3.py` + **`escena_frases.py`**.

## La escena `frases` (el corazón del estilo)

Una escena = un tramo de voz partido en **beats**. Cada beat: texto cinético que aparece **palabra por palabra
cuando la voz lo dice**, una composición (o capas) que entra animada, y una transición al siguiente.

```json
{"dur": 29.9, "transicion": "corte", "escena": {"tipo": "frases", "tema": "collage", "beats": [
  {"voz": "capítulo uno", "texto": "¿Qué es una *API*?", "etiqueta": "Capítulo 01", "fondo": "oscuro"},
  {"voz": "no es una aplicación", "texto": "No es una *app*", "objeto": "composiciones/03-app-tachada.png",
   "anim": "rebote", "entrada": "empuje", "sello": "NO"},
  {"voz": "el camarero de un restaurante", "texto": "Es el *camarero*", "entrada": "zoom_a_traves", "fondo": "claro",
   "capas": [{"imagen": "composiciones/05-camarero-capa-00.png", "anim": "fija"},
             {"imagen": "composiciones/05-camarero-capa-01.png", "anim": "caer", "t": 0.3}]},
  {"voz": "", "texto": "*3* de cada *10*", "contador": {"desde": 0, "hasta": 3}, "entrada": "glitch"}
]}}
```

| Campo del beat | Qué hace |
|---|---|
| `voz` | Frase exacta de la voz donde arranca el beat (se busca en `audio/palabras.json`). Alternativa: `t` en segundos desde el inicio de la escena |
| `texto` | 1–6 palabras; `*palabra*` = énfasis (color de acento, golpe de escala). Cada palabra sale cuando la voz la dice |
| `fondo` | `claro` / `oscuro` del tema (alternar para marcar contraste de ideas) |
| `objeto` + `anim` | Una composición PNG transparente. `anim`: `rebote`, `caer`, `crecer`, `flotar`, `rotar`, `giro3d`, `fija` |
| `capas` | Varias imágenes a cuadro completo, cada una con `anim` y `t` propios: la composición se arma por partes. Ideal: el fondo sin el personaje (`.jpg`) + el personaje extraído con transparencia (`.png`) |
| `placa_texto` | Placa oscura detrás del texto. Se enciende sola si la primera capa es un fondo opaco (`.jpg`); `false` la apaga |
| `entrada` | `corte`, `desenfoque`, `zoom_a_traves`, `empuje`, `glitch`, `sello` (la salida del anterior se adapta sola) |
| `sello` / `sello_t` | Palabra que golpea rotada («NO», «LISTO», «FALSO») y a qué segundo del beat |
| `contador` | Número que sube: `desde`, `hasta`, `prefijo`, `sufijo`, `decimales` |
| `etiqueta` | Píldora pequeña arriba («Capítulo 01», «Paso 2») |
| `pos_texto` / `pos_objeto` | `arriba`/`centro`/`abajo`; en 16:9 `derecha`/`izquierda`/`centro` |
| `espera_max` | (beat o escena) El texto no espera más de N s a que la voz diga la palabra; si llega tarde, aparece escalonado desde el arranque del beat. Usar `0.5` cuando el texto resume y no repite la voz |

**Imagen a pantalla completa** (tarjeta de marca, escena ya armada): `"texto": "", "capas": [{"imagen":
"composiciones/x.jpg", "anim": "fija"}], "placa_texto": false`.

Temas: `marca`, `cartoon`, `documental`, `collage`, `infografia`, `tutorial`, `respuesta` (`04-estilos.md`). Mientras la escena está en
pantalla, los subtítulos de abajo se apagan solos (el texto grande ya es el subtítulo).

Otras escenas del motor que nombra el storyboard: `codigo_terminal`, `metrica_hero`, `comparativa`,
`diagrama_nodos`, `marca_hero`, `tarjeta_3d`. Sus campos están en `herramientas/estilo_v3.py`.

## Reglas de montaje

- **Continuidad: un personaje entra una sola vez por escena.** Si varios beats seguidos pasan en el mismo lugar,
  el personaje entra en el primero y en los siguientes queda quieto (`anim: fija`); no desaparece ni vuelve a
  caer en cada frase. Si la acción es larga (llega, anota, se va), se hace **un clip** de esa acción y después se
  sigue con la imagen fija de la misma escena.
- **El texto nunca tapa una cara.** Con una ilustración a cuadro completo y un personaje, `pos_texto` va donde no
  está la cara (casi siempre `abajo`). Mirar el cuadro antes de dar por bueno el beat.
- **Sin pantallas con media hoja vacía esperando la voz:** en `frases`, usar `espera_max: 0.4–0.5` cuando el
  texto resume la frase (y evitar que un beat arranque 1–2 s solo con el objeto y la mitad izquierda en blanco o
  una sola palabra suelta).
- **Sellos legibles y limpios:** si un beat lleva `sello`, verificar en la hoja de revisión que no tape una cara
  ni el detalle clave del objeto y que tenga buen contraste sobre el fondo.
- **No repetir el mismo encuadre todo el video:** en largos 16:9, alternar `frases` (texto a la izquierda /
  objeto a la derecha) con `capas` a cuadro completo, pantallas redibujadas (`codigo_terminal`), `comparativa`,
  `diagrama_nodos`, clips actuados o escenas a medida para que cada capítulo respire distinto.
- **Ritmo:** beats de 1,5 a 3 s. Un beat de más de 3,5 s necesita algo que pase adentro (capas que entran,
  sello, contador) o partirse en dos.
- **Primer cuadro con contenido** (es la miniatura en redes): el primer beat arranca con texto o imagen visible.
- **Tiempo de lectura:** cada texto queda en pantalla al menos 0,5 s + 0,3 s por palabra; la última frase del
  video, 2 s como mínimo.
- **Letra:** nunca menos de 28 px.
- **Clips de personajes** entre escenas `frases` con la `transicion` del segmento (`luz`, `foco`, `corte`).
  Cortar el clip justo cuando termina la acción.
- **Arranque de cada clip (`ini`):** el ítem de clip lleva `"clip"`, `"ini"` y `"fin"` en segundos del archivo.
  Mirar la hoja de 16 cuadros y arrancar donde empieza la acción (no en el segundo 0 si el personaje está quieto).
- **Cierre con aire:** el último clip sigue unos 3 s después de la voz: en el último tramo
  `"ajustar_a_audio": false` y `fin` = `ini` + momento + 3.
- **Clip con franjas negras** (algunos de biblioteca): `"camara": {"reencuadres": [{"t": "+0", "escala": 1.16}]}`.
- **Episodio largo: no escribir el plan a mano.** Escribir un script pequeño del episodio (por ejemplo
  `<ep>/edicion/armar_plan.py`) que convierta la tabla de beats del storyboard en `plan-montaje.json`: toma los
  inicios de cada beat de `palabras.json`, agrupa los beats en escenas `frases`, y coloca capítulos y clips. Así
  el plan queda sincronizado exacto con la voz y se rehace en segundos si la voz cambia.
- **Transiciones:** usar solo las 3–4 del storyboard. Mismo sentido = misma transición.
- **Escena a medida:** si un concepto pide algo que el motor no tiene (un objeto 3D girando de verdad, un mapa,
  un diagrama que se arma), se construye como composición propia con `escena_medida.py`, que la renderiza a un
  clip MP4 que entra al plan como cualquier otro clip. Las plantillas están en `herramientas/escenas_medida/` y
  también acepta una plantilla HTML propia del episodio. Registrarla en la biblioteca como tipo `escena` para
  reutilizarla.
  ```bash
  python3 herramientas/escena_medida.py <ep>/edicion/escenas.json            # renderiza las que falten
  python3 herramientas/escena_medida.py <ep>/edicion/escenas.json --cuadros  # solo cuadros de control (PNG)
  ```

## Comandos

```bash
python3 herramientas/compaginar.py <ep> --workers 2          # valida con `hyperframes check` y renderiza
python3 herramientas/compaginar.py <ep> --workers 2 --todo   # + mezcla limpia (~ -16 LUFS) + QA técnico
python3 herramientas/compaginar.py <ep> --solo-armar         # solo arma el proyecto y lo valida (sin renderizar)
```
`hyperframes check` tiene que dar **0 errores**. Sus avisos de oficio (`craft`: lectura, primer cuadro, letra
pequeña; `layout`: textos encimados) se revisan uno por uno en `07-revision.md`.

Alternativa en un solo comando, con el plan ya escrito: `python3 herramientas/producir.py <ep>` (transcribe,
compagina, mezcla y corre el QA; `--sin-transcribir` reutiliza `palabras.json`, `--solo-audio` solo rehace la
mezcla).

## Recortes 9:16 del largo (ganchos para Shorts y Reels)

1. **Un recorte por capítulo** (40–65 s). Arranca en la pregunta del capítulo, sin «Capítulo N:» (el corte de la
   voz sale de `palabras.json`); el primer beat es la pregunta con su objeto, visible desde el primer cuadro.
2. **Clips a 9:16 sin perder a nadie:** fondo del mismo clip desenfocado + el clip recortado alrededor de la
   acción (centro x y ancho por clip, mirado en una hoja de 3 cuadros: 1080 px si hay un personaje, 1440–1920 si
   hay dos). Se hace con un script propio de ffmpeg por episodio. Si el clip 16:9 se planificó desde el
   storyboard con la acción centrada, el recorte vertical entra mucho más grande y evita que el personaje quede
   pequeño en el teléfono. Las composiciones se reutilizan tal cual (en vertical: texto arriba, objeto abajo).
3. **Cierre:** una voz corta propia, grabada una sola vez para todos los recortes («El video completo… está en
   el canal», con `voz_gemini.py`) + la miniatura del largo como objeto + 1 s de cola. Nunca anunciar «el próximo
   video».
4. Los planes de los recortes salen de la misma tabla de beats del largo; cada recorte lleva su `subida.md` con
   título, descripción con el enlace al largo y texto para las redes verticales.

## Cámara real (cuando grabas tú)

- Tu audio original es la pista de voz (por ejemplo `audio/off-01.wav`, armada con ffmpeg: gancho + tramos sin
  errores + silencio de la placa final). No se toca ni se clona. Los tramos del crudo y los clips van como `clips`
  con `ini`/`fin`.
- Revisar los datos dichos en el crudo antes de montar: un dato equivocado se corta, no se tapa con texto.
- Saltos de corte dentro de una frase: tapar con `camara.reencuadres` (escala 1.10–1.15) o un `golpes`.
- Chasquidos o cambios de lugar: `transicion: "destello"`.
- Tarjetas: `posicion: "esquina-izq"` o `"esquina-der"` con el texto grande en `valor`, alternando el lado; nunca
  sobre la cara.
- Subtítulos: transcribir el crudo y mapear los tiempos a la pista final (no transcribir la pista armada).
- Para grabar: luz de frente y cámara fija dan el mejor material de partida.
