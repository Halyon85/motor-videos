# 05 · Generar (solo lo que pide el storyboard aprobado)

En este módulo, «tu generador» es el servicio de IA con el que haces clips e imágenes. El método no depende de
uno en particular. Al final hay un apartado con los pasos de Google Flow y Gemini web como **ejemplo**; su
interfaz y sus precios cambian, así que tómalo como guía y no como contrato.

**Regla 0:** nada se genera antes del OK del dueño al storyboard (freno 1). Ni para «una demo rápida».
**Regla 1:** usar siempre **la mejor herramienta disponible y sus funciones nativas**. Nada de métodos caseros
(recortes con croma, quitar fondos con herramientas automáticas que se comen los blancos, bajar imágenes pequeñas
de internet). Alta resolución siempre (2K como mínimo; 4K/8K si va a pantalla completa o con zoom).
**Regla 1b — por suscripción antes que por API:** si tu plan del generador incluye imágenes sin costo por
unidad, las imágenes se hacen ahí. La API (`generar_imagen_nb3.py`) cobra por imagen: solo como respaldo y con el
«sí» del dueño para ese uso.
**Regla 2:** todo lo aceptado se **cataloga en `biblioteca/`** con nombre claro y el prompt que lo creó.
**Regla 3:** antes de enviar cualquier generación de pago, leer el costo que muestra el generador y comprobar que
entra en el tope del video.

## Qué herramienta para qué

| Necesito… | Con qué | Costo |
|---|---|---|
| Un personaje actuando | Tu generador de clips, con la referencia guardada del personaje (su hoja de personaje o la función de «personajes» del generador). Duración según lo que pida el momento: lo normal son 5 s, hasta 10 s. Sale mejor con pocos personajes por clip | por segundo de clip |
| Un clip **sin personajes** (objeto, metáfora) | Tu generador de clips, con el estilo de dibujo escrito en el prompt (trazo, colores, sombreado) | por segundo de clip |
| Una imagen **con personajes** (composición, pose, escena) | Tu generador de imágenes, con la misma referencia del personaje, en 2K | según tu plan |
| **Capas**: separar un personaje u objeto de su fondo | La función nativa de extraer o quitar fondo de tu generador. Lo ideal es que cada capa salga a cuadro completo y **en su lugar exacto** (lista para el montaje) | según tu plan |
| Una **composición de beat** con fondo transparente | Tu generador de imágenes pidiendo en el texto «PNG con fondo transparente»; comprobar que devuelve un PNG con canal alfa real | según tu plan |
| Ampliar | La descarga en mayor resolución del generador (cuidado: algunas ampliaciones se cobran aparte) o `generar_imagen_nb3.py --ampliar` | según tu plan / API |
| Un gráfico o icono editable, diagramas limpios | `generar_imagen_nb3.py --svg` (API, respaldo con «sí») | API |
| Pantallas de apps, chats, código | Redibujadas en el montaje (`codigo_terminal`, interfaz animada) o captura real | 0 |
| Algo del pasado (si el guion lo cuenta) | Archivo de dominio público (archive.org), el plano exacto en la mejor resolución disponible | 0 |

El movimiento se hace con un clip o en el montaje. Los GIF generados por IA suelen salir pequeños y sin
transparencia: no sirven para el video.

## Composición por beat (la base de la escena `frases`)

Cada beat del storyboard que no es un clip actuado lleva **una composición**: la frase convertida en una imagen
armada, con todo lo que la cuenta, sobre fondo transparente para que el montaje la anime encima del sistema
visual del video. No un objeto suelto de catálogo.

- Mal: «un teléfono» para «una API no es una aplicación».
- Bien: «un teléfono con una app abierta tachado por un sello rojo, al lado una flecha que lleva a un camarero
  con bandeja»: la idea completa en una imagen.

- **Camino por defecto:** generar en tu generador de imágenes, en **1:1 2K** (o 16:9 2K si va a cuadro
  completo), pidiendo fondo transparente. Si el generador deja encolar varias a la vez, aprovechar.
- **El prompt dice el estilo del sistema visual** (`04-estilos.md`): collage fotográfico recortado, infografía,
  render 3D en los colores de la marca, o dibujo plano cuando convive con los personajes.
- **Dejar lugar para el texto** en el prompt cuando va a cuadro completo («composition on the right half, left
  third empty»).
- **Capas:** generar la escena entera y sacar cada elemento con la función de extraer del generador, para que
  cada capa salga con transparencia, a cuadro completo y en su lugar.
- Con personajes: hacerla siempre con la referencia guardada del personaje, para que sean los mismos de siempre.
- **Respaldo por API (cobra por imagen; SOLO con «sí» explícito del dueño):**
  ```bash
  # SOLO RESPALDO POR API (con «sí» del dueño): por defecto usa lo que incluye tu plan
  python3 herramientas/generar_imagen_nb3.py --transparente --aspect 16:9 --size 2K \
    --prompt "<la escena de la frase, estilo del sistema visual y encuadre>" \
    --salida <ep>/composiciones/<NN>-<idea>.png
  # Así solo cotiza. Con el «sí» del dueño: agregar --si --motivo "qué y por qué". Usa SU clave (GEMINI_API_KEY).
  ```
  (`--capas` por API también queda solo de respaldo con «sí».)

## Personajes consistentes

- Los personajes de la marca (el principal y los secundarios) están descritos en `marca.json`. Ten a mano una
  ficha por personaje: rasgos, vestuario, estilo de dibujo y su hoja de personaje (la imagen de referencia).
- Guarda cada personaje en tu generador como referencia reutilizable y úsala en **todas** las generaciones donde
  aparezca. No lo redibujes desde cero con otra herramienta: cambia la cara.
- **Prompt de clip:** en inglés, una línea, con el personaje donde actúa, la acción concreta (principio, medio,
  final), el plano y el estilo de su ficha escrito de forma explícita. Como ejemplo, para un dibujo 2D plano:
  `100% flat 2D cartoon, same character design and style as the character sheet, thick clean outlines, flat
  colors, no 3D shading, no realism. No text, no subtitles.`
- **Continuidad de vestuario:** entre clips seguidos del mismo personaje, copiar la ropa exacta en el prompt o
  usar el clip anterior como referencia.
- **Texto en la ropa o en objetos** (un estampado, un cartel): los modelos lo pierden o lo duplican. Pedir «print
  appears only once, one single line» y revisar con zoom. Si el texto tiene que leerse sí o sí, hacer una imagen
  fija y animarla.
- **Detalles técnicos:** nombrar la forma, no solo el nombre (pedir un conector por su nombre comercial puede
  dibujar otro: describir «ovalado, pequeño, simétrico»).
- **Vertical 9:16:** un protagonista por clip. Si la escena tiene dos, los personajes se «pasan» un objeto de un
  clip al siguiente.
- **Clip 16:9 que irá a un recorte 9:16:** acción y personaje centrados en el tercio medio.
- Si un clip sale con la escena en una banda y relleno borroso arriba y abajo, no sirve a pantalla completa:
  recortar la banda y usarla como tarjeta, o reintentar si el tope lo permite.

## Marcas y logos reales

Si la voz nombra una marca propia (la tuya o uno de tus productos), la imagen sale del **logo oficial**, nunca de
un texto o un logo dibujado por la IA.

1. Buscar el logo: `python3 herramientas/biblioteca.py buscar --texto logo` (guardar los oficiales en
   `biblioteca/referencias/marcas/`).
2. Subirlo a tu generador como imagen de referencia.
3. Pedir la tarjeta en 16:9 2K con una instrucción como «Use the EXACT logo from the reference image,
   unchanged… do not redraw or restyle the letters». Se pueden sumar varias referencias (logo + una tarjeta
   anterior).
4. Revisar las letras con zoom, una por una, contra el original. Descargar en tamaño original y usar a pantalla
   completa (`06-montaje.md`, `capas` con `.jpg`).

Logos de terceros: solo como mención, nunca como protagonistas, y con crédito.

## Antes de generar algo, siempre

1. `python3 herramientas/biblioteca.py buscar --texto <idea>`: si ya existe y sirve para esta frase, se reutiliza.
2. El prompt sale del storyboard aprobado (la columna «qué se ve»), no se inventa en el momento.
3. Mirar el resultado en su contexto (sobre el fondo del sistema visual, en el tamaño real) antes de aceptarlo.
   Para un clip: una hoja de 6 cuadros.
4. Anotar los créditos gastados y el saldo en tu archivo de estado.

## Biblioteca primero

- **Los cierres, aperturas, reacciones y demás clips genéricos no se vuelven a generar.** Antes de escribir el
  prompt de uno: `python3 herramientas/biblioteca.py buscar --categoria <categoría>` (las categorías válidas
  están en `biblioteca.py agregar --help`) y `--texto <idea>`. Si hay uno que sirve, se usa; uno nuevo solo si el
  dueño lo pide o si el guion necesita algo que ninguno tiene. Lo mismo con objetos e imágenes: buscar por la idea
  antes de generar.
- **Todo lo reutilizable se cataloga al cerrar la generación, no al publicar.** Si trabajas varias piezas a la
  vez, cada una deja un `biblioteca-candidatos.json` en su carpeta (archivo, tipo, nombre, categoría, personajes,
  tags, desc, prompt, herramienta) y una sola sesión lo carga con `biblioteca.py agregar`, de una en una, para
  que no se pisen.
- **Nombre concreto:** quién o qué + acción u objeto + lugar o estilo + formato si no es 9:16, sacado de mirar el
  archivo y no del prompt. Tiene que alcanzar para elegir sin abrir. Los `tags` dicen qué ideas sirve para
  ilustrar (seguridad, costo, error, espera…), porque así se busca desde el guion.

## Si el agente maneja el generador en tu navegador

- **Un solo agente a la vez en el navegador.** Si hay varias sesiones, turnarse con un candado (por ejemplo
  `mkdir /tmp/generador.lock`; al terminar, `rmdir`). La voz también va de una en una.
- Abrir una pestaña propia y cerrarla al final.
- Esperar a que la página cargue antes de hacer clic; comprobar que el cuadro de texto tiene el foco antes de
  escribir (un clic mal caído seguido de texto puede disparar atajos de teclado).
- Leer el costo en pantalla antes de cada envío. Los controles suelen recordar el último valor usado (duración,
  cantidad de variantes).
- **La aprobación de gasto no se hereda entre sesiones.** Si una sesión de agente no recibió el «sí» del dueño,
  no envía generaciones de pago: se le pide el «sí» en esa sesión o lo genera la sesión que lo recibió. No se
  esquiva.
- Nunca tocar acciones destructivas de la interfaz (mover a la papelera, borrar proyecto).

---

## Apartado de ejemplo: Google Flow y Gemini web

> **Esto es un ejemplo, no un requisito.** Describe cómo se hizo con Google Flow (clips e imágenes) y Gemini web
> (imágenes) manejados por un agente en el navegador, con un plan de suscripción que incluía imágenes sin costo
> por unidad. Nombres de modelos, botones, selectores y precios son los que había al escribirlo y **pueden
> cambiar**. Si usas otro generador, quédate con el método de arriba.

### Qué se usó para qué

- **Clips con personajes:** Flow → Video → Ingredientes, con un modelo de video que respeta al personaje
  guardado. Duración dinámica de 3 a 15 s. Se generaba en 720p y se descargaba en 1080p sin costo. El modelo más
  económico a veces metía textos y elementos que no se habían pedido, y perdía el texto del vestuario.
- **Precio de referencia:** 3 créditos por segundo hasta 10 s (5 s = 15, 10 s = 30). No era lineal: 11 s = 36,
  12 s = 42, 13 s = 48. El reescalado a 1080p fue gratis en clips cortos y costó 1 crédito en uno de 11 s. El
  reescalado a 4K costaba 50 créditos: no usarlo sin «sí».
- **Imágenes con personajes y composiciones:** Flow → Imagen, con el modelo de imagen del plan, en 2K. En 1:1 2K
  pidiendo fondo transparente devolvía PNG RGBA 2048×2048 real y dejaba encolar varias en paralelo.
- **Capas:** abrir la imagen → Editar → herramienta de selección → clic en el elemento → «Extraer» → Listo.
  Salía una imagen nueva: PNG RGBA a cuadro completo con el elemento en su lugar exacto. «Quitar fondo» dejaba
  solo el elemento sin crear otra imagen. «Borrar» servía para dejar el fondo sin el personaje.
- **Gemini web → Imágenes:** composiciones con fondo transparente pidiéndolo en el texto (PNG RGBA 2688×1512).
  El margen sobrante se recorta con `generar_imagen_nb3.recortar_margen`. El formato GIF se descartó.

### Pasos en Flow

1. **Barra de abajo** (el cuadro de la instrucción). Si saluda y pregunta qué vas a hacer, está encendido el
   asistente de Flow: apagarlo con el interruptor para generar directo.
2. **Ajustes** (la píldora de la barra): Imagen / Video; Fotogramas / Ingredientes; proporción; modelo;
   resolución; duración; x1–x4. Abajo dice **cuántos créditos usa**: leerlo siempre antes.
3. **Personajes:** escribir `@` en el texto → buscador de recursos (Todos, Estilo, Imágenes, Videos, Voces,
   Personajes, Avatares, Cargas) → elegir el personaje → «Agregar a la instrucción». Queda una etiqueta con su
   nombre en el texto y su hoja arriba. Si la etiqueta muestra una advertencia, pasar el cursor: algunos modelos
   solo aceptan personajes en ciertas duraciones. «Estilo» son ajustes fotográficos: no sirven para dibujo; el
   estilo va escrito en el prompt.
4. **Prompt** en inglés, una línea (ver «Personajes consistentes»).
5. Enviar con la flecha. Imagen: unos 20 s. Video: 40–60 s. Aparece primero en la cuadrícula con el porcentaje.
6. **Abrir** el resultado: en imagen hay Editar (selección por segmentos con edición por texto, Extraer, Color y
   Borrar; y recorte) y Animar; en video hay línea de tiempo y edición por texto.
7. **Descargar** con la flecha de arriba a la derecha: imagen 2K/4K/8K; video 720p o 1080p (se reescala, tarda
   1–2 min y baja solo). Llega a la carpeta de descargas con el nombre del título: moverlo a `<ep>/clips/` o
   `<ep>/composiciones/` y mirarlo antes de aceptarlo.
8. **Subir un logo o una referencia:** botón `+` de la barra → buscador de recursos → «Subir contenido
   multimedia». Abre un selector de archivos del sistema que una extensión de navegador no puede tocar: el agente
   necesita capturar antes el `input[type=file]` de la página y pasarle la ruta con su herramienta de subida de
   archivos. El archivo queda en «Cargas» del proyecto.

### Método rápido con un agente en el navegador

1. **No hacer clic en la barra por coordenadas.** Enfocar por JS y comprobar antes de escribir:
   `const pm=document.querySelector('.ProseMirror'); pm.focus(); document.activeElement===pm` → `true`.
   Para escribir sirve `document.execCommand('insertText', false, texto)` y `execCommand('delete')` para vaciar.
2. **Ajustes:** clic en la píldora, elegir la proporción y **cerrar con otro clic en la píldora** (Escape a veces
   no la cierra). Comprobar por JS que la píldora quedó en la proporción pedida. Leer «La generación usará N
   créditos» antes de enviar.
3. **Enviar siempre con un clic real en la flecha:** el `click()` por JS no envía. Con «Borrar la instrucción al
   enviar» encendido, el cuadro queda vacío y se puede **encolar el siguiente prompt enseguida** (se probaron 5
   imágenes y 6 clips seguidos sin esperar). x2 da dos variantes.
4. **Etiqueta de personaje:** escribir el texto hasta el lugar del personaje terminando en `@`, esperar 2 s,
   abrir la pestaña «Personajes» del buscador y hacer clic en el nombre exacto. A veces el clic agrega la
   etiqueta y a veces solo marca el ítem: contar `pm.querySelectorAll('.mention-chip')` y, si no subió, pulsar
   «Agregar a la instrucción». Las demás menciones del mismo personaje van como texto simple (sin `@`).
   En modo Video · Ingredientes el personaje no queda como etiqueta sino como miniatura arriba del prompt. El
   selector reordena los personajes según el último usado: elegir por nombre y mirar la vista previa.
5. **Imagen de referencia como ingrediente:** igual, pero en la pestaña «Imágenes» y buscando parte del
   **título automático** de la imagen (Flow la titula sola en inglés; no sirve buscar por el prompt).
6. **Duración del clip:** enfocar el control deslizante (`input[type=range]`, valor = segundos − 3) y moverlo
   con las flechas. Queda en el último valor usado.
7. **Descargar todo sin abrir cada pieza:** clic derecho sobre la tarjeta → Descargar → «Tamaño original»
   (imagen) o «1080p» (video). Para muchas, un script JS que recorre las tarjetas de la cuadrícula
   (`flow-grid-tile-container`; su `aria-label` es el título; van de la más nueva a la más vieja), despacha un
   `contextmenu`, pulsa el ítem «Descargar» (comparar el texto sin espacios) y luego el de «Tamaño original»,
   con 2,5 s de espera entre una y otra. Lanzarlo sin `await` y dejar el avance en una variable de `window`.
   Pedir varias descargas de 1080p seguidas funcionó: llegaron juntas en 1 a 2 minutos.

### Pasos en Gemini web → Imágenes

1. El cuadro de texto es un editor `.ql-editor.textarea`: a veces el clic no le da foco; enfocarlo por JS y
   escribir.
2. Después de la primera imagen aparecen dos menús: relación de aspecto y formato.
3. **Fondo transparente:** se pide en el texto («PNG con fondo TRANSPARENTE, solo los objetos recortados con canal
   alfa»).
4. **Descargar:** pasar el cursor sobre la imagen → «Descargar en tamaño original» (a veces el primer clic solo
   muestra la ayuda: repetir).
