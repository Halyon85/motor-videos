# Aprendizajes · produccion-video

Se lee **antes de cualquier video** (Paso 0), con cualquier agente. Manda sobre el resto de la skill.

Tiene dos partes: las **lecciones generales** que trae el método (errores ya cometidos, para que no los repitas)
y, al final, **tus aprendizajes**, que se llenan después de cada video.

> **Rotación (que se lea en dos minutos):** en «Tus aprendizajes» se guardan los últimos 3 a 5 videos. Cuando
> entra uno nuevo o una lección sube a regla, mover los registros viejos a `APRENDIZAJES-archivo.md` (sin borrar
> nada). Si el archivo pasa de unas 250 líneas, también se pasan al archivo las lecciones generales que ya no
> te aplican.

---

## Reglas firmes

### 1. Proceso y criterio
- **Guion primero, siempre.** Nada se busca, descarga ni genera antes del guion y del storyboard aprobado
  (freno 1), ni para «una demo rápida».
- **No encasillarse en un formato ni caer en un molde nuevo.** Elegir por beat entre composición fija, capas,
  clip actuado, pantalla redibujada, gráfica a medida o cámara real. Alternar sistemas de `04-estilos.md` entre
  videos y variar encuadres dentro de un largo.
- **Archivo histórico solo si el guion habla del pasado.**
- **Las imágenes de control internas no se muestran como resultado.** Si se envían al dueño, aclarar en una línea
  qué son.
- **El material de terceros que se volvió popular se actúa o se redibuja, no se descarga.**

### 2. Voz y guion
- **Un solo registro y acento de narrador** (el de `marca.json`) en todo el video. Nunca anunciar un próximo
  video que no existe todavía.
- **Dirección actoral en la línea `@` del bloque, nunca entre corchetes `[ ]`.** Siempre `--verificar` y leer la
  transcripción completa.
- **Con cámara real, la voz de la persona va tal cual:** no se retoca ni se clona.

### 3. Generación y herramientas
- **Lo que incluye tu suscripción primero; la API de pago por imagen, solo como respaldo y con «sí» explícito.**
- **Lo mejor nativo, cero métodos caseros:** transparencia real, capas extraídas por el generador, SVG y
  resolución nativa. Nunca croma ni quitafondos automáticos.
- **Una composición por beat, no objetos sueltos.**
- **Personajes siempre con su referencia guardada** en el generador: no redibujarlos con otra herramienta.
- **Leer el costo en el generador antes de enviar.** Las ampliaciones caras (4K) no se usan sin «sí».
- **Marcas propias con su logo oficial, nunca inventado**, y revisar las letras con zoom.

### 4. Montaje, recortes y publicación
- **Largos armados por script**, no a mano (tabla de beats → `plan-montaje.json` sincronizado con
  `palabras.json`).
- **Clips que arrancan en su acción (`ini`)** y cierre con unos 3 s de aire después de la voz.
- **Metadatos contra el corte final:** `subida.md` se rehace con los capítulos medidos en la voz definitiva.

---

## Lecciones generales (qué falló, por qué, cómo evitarlo)

### Guion e investigación
- **Tema elegido por novedad y no por interés real.** Falló: para un video sobre repositorios se eligieron
  primero los «creados este mes», y uno resultó tener una fracción mínima de la atención de otro del mismo tema.
  Por qué: nuevo no significa relevante. Cómo evitarlo: mirar las tendencias de la semana, comparar estrellas
  totales, ganadas en la semana y ritmo por día contra 2 o 3 alternativas, y dejar la tabla en `fuentes.md`. El
  número va en pantalla como prueba social.
- **Clips con menos de una frase encima.** Falló: algún clip quedó demasiado corto para lo que decía la voz.
  Por qué: no se estimó la duración de cada beat. Cómo evitarlo: la voz actuada rinde 2,5 a 3,3 palabras por
  segundo (60 s son 175 a 185 palabras); estimar cada beat antes del freno 1.
- **Sitios que bloquean la lectura automática.** Falló: una fuente primaria no se pudo leer con herramientas de
  descarga. Cómo evitarlo: leerla con un navegador y citarla igual; no reemplazarla por una fuente secundaria.

### Voz
- **La voz repite un tramo o agrega palabras.** Falló: tomas con un tramo repetido o una muletilla inventada.
  Por qué: bloques demasiado cortos (menos de 40 palabras salen repetidos enteros) o `...` justo antes del remate
  (repite la última frase). Cómo evitarlo: bloques de 40 a 90 palabras; coma o punto antes del remate y la pausa
  pedida en la línea `@`; `--verificar` y rehacer si la toma supera el 115 % de las palabras del bloque.
- **La voz lee la instrucción en lugar del texto.** Falló: en varias tomas de prueba se escuchó la dirección
  interna. Por qué: línea `@` demasiado larga (unas 70 palabras, 7 frases citadas). Cómo evitarlo: unas 30
  palabras como mucho y 2 o 3 frases citadas.
- **La voz lee las acotaciones.** Falló: las notas entre corchetes se oían en la toma. Cómo evitarlo: nada entre
  `[ ]` dentro del texto; el tiempo se marca con puntuación.
- **Sale un regionalismo que no era el de la marca.** Por qué: el texto lo tenía. Cómo evitarlo: corregir el
  guion, no la voz.
- **Uniones apuradas entre bloques.** Falló: los cambios de bloque (sobre todo al abrir capítulo) sonaban
  antinaturales, sin cortar palabras. Por qué (medido): cada bloque llega terminado justo en la última palabra y
  la mezcla los pegaba sin pausa: 0,00 a 0,10 s en la unión, contra unos 0,54 s entre oraciones dentro de un
  bloque. Además, algunos bloques terminaban con un golpe de 30 a 55 ms a todo volumen (un sonido de más que
  quedó cortado). Cómo evitarlo: `aire_voz.py` (lo llama `voz_gemini.py` y lo vigila `mezcla_pro.py`): unos 0,5 s
  por unión, cerca de 1 s al abrir capítulo y 0,3 s en cortos; un final «caliente» (más de -12 dB en los últimos
  10 ms) tras un silencio se recorta y se funde en 40 ms. El aire se agrega ANTES de transcribir, porque corre
  todos los tiempos.
- **Errores de cupo al generar varias voces a la vez.** Por qué: la API de voz tiene un cupo de pedidos
  compartido y devuelve error 429. Cómo evitarlo: las voces, de una en una.
- **Voz saturada o aplastada en la mezcla final.** Falló: la voz sonaba comprimida de más al empujar la mezcla
  con dos compresores y `loudnorm` a -14 LUFS. Cómo evitarlo: `mezcla_pro.py` ahora solo iguala volumen y aplica
  un limitador suave cerca de -16 LUFS (sin doble compresión); escuchar siempre el MP4 final contra `mezcla.wav`.
- **Texto en pantalla desincronizado o mal escrito.** Por qué: la transcripción junta «Y» con la palabra
  siguiente, confunde siglas y escribe mal nombres de marcas. Cómo evitarlo: corregir `audio/palabras.json` a
  mano antes del montaje. Con cámara real, transcribir el crudo y mapear los tiempos a la pista final.

### Generación
- **Vestuario que cambia entre clips seguidos.** Falló: el mismo personaje apareció con otra ropa en el clip
  siguiente y hubo que rehacerlo. Cómo evitarlo: copiar la ropa exacta en el prompt o usar el clip anterior como
  referencia.
- **Texto del vestuario perdido o duplicado.** Por qué: los modelos de video no sostienen texto pequeño, sobre
  todo en planos lejanos. Cómo evitarlo: pedir que el estampado aparezca una sola vez, en una línea; para planos
  donde se lee, imagen fija animada; el modelo más económico solo para algo puntual.
- **Detalle técnico mal dibujado.** Falló: se pidió un conector por su nombre y salió otro. Cómo evitarlo:
  describir la forma, no solo el nombre.
- **Quitafondos que se come los blancos.** Por qué: los recortes automáticos y el croma borran las zonas claras
  del objeto. Cómo evitarlo: pedir transparencia real al generador o extraer la capa con su función nativa.
- **GIF generado por IA.** Falló: salió pequeño y sin transparencia. Cómo evitarlo: el movimiento se hace con un
  clip o en el montaje.
- **Presupuesto que no coincide con lo cobrado.** Por qué: el precio por segundo no era lineal en clips largos y
  algunos reescalados se cobraban aparte. Cómo evitarlo: presupuestar con el número que muestra el generador
  antes de enviar.
- **Clip con la escena en una banda y relleno borroso.** Cómo evitarlo: no usarlo a pantalla completa; recortar
  la banda y usarla como tarjeta, o reintentar si el tope lo permite.
- **Dos personajes en un clip vertical.** Por qué: en 9:16 no caben bien. Cómo evitarlo: un protagonista por
  clip; los personajes se «pasan» un objeto de un clip al siguiente.
- **Clips genéricos generados dos veces.** Falló: se volvieron a generar cierres y reacciones que ya existían.
  Cómo evitarlo: biblioteca primero; catalogar al cerrar la generación, con nombre concreto sacado de mirar el
  archivo.
- **Un clic mal caído en la interfaz del generador.** Falló: el clic fue a otro elemento y lo que se escribió
  después disparó atajos que cambiaron la vista. Cómo evitarlo: enfocar el cuadro de texto, comprobar el foco y
  solo entonces escribir; un solo agente a la vez en el navegador.
- **Una sesión de agente sin aprobación intenta gastar.** Por qué: el «sí» del dueño estaba en otra sesión. Cómo
  evitarlo: la aprobación no se hereda; se pide en esa sesión o genera la sesión que la recibió.

### Montaje
- **El personaje «cae» en cada frase.** Falló: en beats seguidos del mismo lugar, el personaje volvía a entrar
  cada vez y no tenía sentido. Cómo evitarlo: entra una vez por escena y queda fijo; una acción larga es un clip.
- **Media pantalla vacía esperando la voz.** Por qué: el texto resumía la frase y esperaba una palabra que la voz
  decía tarde. Cómo evitarlo: `espera_max: 0.4–0.5` en los textos que resumen.
- **Sellos que tapan.** Falló: un sello cubrió el objeto o tuvo poco contraste. Cómo evitarlo: revisarlos en la
  hoja «frase ↔ cuadro».
- **El mismo encuadre casi todo el video.** Falló: un largo pasó cerca del 75 % en «texto a la izquierda / objeto
  a la derecha». Cómo evitarlo: alternar con capas a cuadro completo, pantallas redibujadas, comparativas,
  diagramas y clips; revisar la proporción en el storyboard.
- **Primer cuadro negro.** Por qué: el primer beat arrancaba sin contenido, y ese cuadro es la miniatura en
  redes. Cómo evitarlo: el primer beat empieza con texto o imagen visible.
- **Personaje pequeño en el recorte vertical.** Por qué: el clip 16:9 no tenía la acción centrada. Cómo
  evitarlo: pedirla centrada en el tercio medio desde el storyboard.
- **Clip de biblioteca con franjas negras.** Cómo evitarlo: `camara.reencuadres` con escala `1.16`.
- **Dato equivocado dicho a cámara.** Cómo evitarlo: revisar los datos del crudo antes de montar; cortar el
  tramo y tapar el salto con un reencuadre (1.10–1.15). Tarjetas compactas en una esquina, alternando el lado,
  sin tapar a la persona.

### Publicación
- **Metadatos viejos.** Falló: `subida.md` tenía tiempos de capítulos y cifras de una versión anterior. Cómo
  evitarlo: rehacerla contra el corte final.
- **Video programado que ya no existe al momento de publicarse.** Por qué: el almacenamiento temporal borra el
  archivo a las 24 h y el servicio lo copia al momento del envío, no al programar. Cómo evitarlo: no programar a
  más de 22 h (o lo que dure tu almacenamiento, con margen).
- **Bloqueo por publicar en ráfaga.** Por qué: varias publicaciones inmediatas seguidas disparan el freno contra
  spam de la red (unas 24 h). Cómo evitarlo: espaciar al menos 20–30 min.

### Trabajo en paralelo (varias piezas a la vez)
- **Funcionó:** una sesión por pieza, cada una con su carpeta propia y la lista de los temas de las demás para no
  pisarse; cada sesión escribe solo en su carpeta y deja una nota de «lista para el freno 1»; un tablero único
  con el estado de todas. No renderizar hasta tener todo preparado.
- **Ojo:** un mensaje enviado a una sesión en pleno turno queda en cola hasta que termina; si es urgente, hay que
  interrumpirla.

---

## Tus aprendizajes

Esta sección empieza vacía y es tuya. Después de cada video (publicado o descartado), anota aquí una entrada
corta. Es lo que hace que el método mejore con tu marca y no solo con la de otro.

Qué anotar en cada entrada:
- **Qué dijo el dueño**, con sus palabras.
- **Qué falló** y por qué (la causa, medida si se puede).
- **Qué funcionó** y conviene repetir.
- **Qué regla cambia.** Si una lección aparece 2 veces, súbela a «Reglas firmes» o al módulo que corresponde y
  márcala «→ regla».

Formato sugerido:

```
### <fecha> · <título del video> (<formato>)
- Dijo el dueño: …
- Falló: … · Por qué: … · Cómo evitarlo: …
- Funcionó: …
- Regla que cambia: …
```

<!-- Escribe tus entradas debajo de esta línea -->
