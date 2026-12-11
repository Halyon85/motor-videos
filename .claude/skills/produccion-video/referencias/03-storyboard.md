# 03 · Storyboard: analizar el guion frase por frase

Aquí se decide **todo lo que se ve**. Es el documento que aprueba el dueño (freno 1). Plantilla:
`plantillas/storyboard.md`.

## 1. Elegir el sistema visual del video

Leer `04-estilos.md` y elegir **un** sistema según el tipo de historia (tabla «Qué estilo para qué historia»).
Anotar en el storyboard: sistema, paleta, tipografía, elemento fijo y las 3–4 transiciones que va a usar (no más:
repetir pocas transiciones da coherencia).

## 2. Partir el guion en beats

Un **beat** = una frase o media frase con una sola idea visual. Ritmo objetivo:
- Gráfica / texto cinético: **un beat cada 1,5 a 3 s**.
- Clip de personaje: 2,5 a 6 s (lo que dure la acción, cortado justo).
- Pantalla con algo para leer (código, captura con dato): 3,5 a 5 s, con zoom guiando la mirada.

Nunca una imagen quieta más de 4 s sin que pase algo (zoom, objeto que entra, palabra que aparece).

## 3. Para cada beat, responder en orden

1. **¿Qué dice exactamente?** Copiar la frase de la voz (sirve para sincronizar).
2. **¿Cuál es el sustantivo o la acción dibujable?** (el camarero, la cocina, «se rompe todo»).
3. **¿Quién lo cuenta mejor?** Elegir la fuente con este árbol:

| Si la frase… | Fuente | Por qué |
|---|---|---|
| es un momento clave con emoción, humor o acción de una persona | **Clip de tu generador** con tu personaje principal o los secundarios actuándolo | los personajes son la identidad; actúan, no decoran |
| nombra un objeto o concepto concreto | **Composición sin fondo** (imagen con transparencia) + texto cinético (`frases`) | literal y rápido; sin gasto de video |
| da un dato o un número | **Contador / barra** en `frases` o `metrica_hero` | el número tiene que moverse |
| muestra cómo se usa algo (app, chat, código, API) | **Pantalla redibujada** (`codigo_terminal`, interfaz animada) o captura real con zoom | se entiende viéndolo funcionar |
| compara dos cosas | `comparativa` o dos beats enfrentados (fondo claro ↔ oscuro) | contraste visual = contraste de idea |
| cuenta algo del pasado | **Archivo histórico de dominio público** (por ejemplo archive.org), el plano exacto | solo si el guion habla del pasado |
| es un producto propio | **Captura real** + logo oficial (`marca_hero`, `tarjeta_3d`) | se muestra lo real |
| es una reacción genérica, apertura o cierre | **Biblioteca** (`biblioteca.py buscar`) | ahorra créditos sin perder sentido |
| es una idea abstracta difícil | **Escena a medida** (`escena_medida.py`, HyperFrames / Three.js) o ilustración | cuando nada de lo anterior la explica |

4. **¿Qué texto va en pantalla?** 1 a 6 palabras, con la palabra clave entre `*asteriscos*` (énfasis). Nunca la
   frase entera ni viñetas.
5. **¿Cómo entra?** Transición del sistema elegido (ver `04-estilos.md`), según el sentido:
   - continúa la misma idea → `desenfoque` o `corte`;
   - cambia de tema o de capítulo → `zoom_a_traves`;
   - «en cambio», «pero», contraste → `empuje` o cambio de fondo claro ↔ oscuro;
   - alerta, engaño, trampa, error → `glitch`;
   - veredicto, «no es esto», aprobado → `sello`.
6. **¿Cuánto cuesta?** Créditos de tu generador para los clips (segundos × precio por segundo que muestra el
   generador) o «0» para lo que tu plan incluye sin costo por unidad.
7. **¿Existe ya en biblioteca?** Buscar con `python3 herramientas/biblioteca.py buscar --texto ...`. Si existe y
   sirve **para esta frase**, reutilizar y anotar el ID. Si es genérico pero la frase pide algo propio, generar.

## 4. Revisar el storyboard antes de mostrarlo

- ¿Cada beat muestra lo que dice la voz? (si se tapa el audio, ¿se entiende la historia con las imágenes?)
- ¿Hay al menos 2 momentos clave actuados por personajes en un largo (1 en un Short)?
- ¿Algún tramo de más de 10 s sin cambio visual real? → partir.
- ¿Más de 3 beats seguidos del mismo tipo de fuente? → alternar.
- **¿Riesgo de molde?** No pasar más del 50–60 % de un largo en el mismo encuadre «texto a la izquierda / objeto a
  la derecha»: alternar con escenas de capas completas, pantallas redibujadas (`codigo_terminal`, interfaz viva),
  `comparativa`, `diagrama_nodos`, clips actuados o cámara real.
- **¿Clips 16:9 pensados para recortes 9:16?** Si un clip va a ir a un recorte vertical, pedir en el prompt que
  la acción y el personaje queden **centrados en el tercio medio** para poder recortar más grande en el teléfono.
- **¿Cada clip tiene al menos una frase completa de voz encima?** Estimar la duración de cada beat con el ritmo
  de la voz (2,5 a 3,3 palabras por segundo).
- ¿El costo total está dentro del tope que fijaste para este video?
- ¿Qué ya se resolvió en videos anteriores y conviene reutilizar? (biblioteca: tipo `escena`, `prompt`, `clip`).

## 5. Imágenes de prueba (para el freno 1)

Generar 3 o 4 cuadros que muestren el sistema visual: 1 beat de texto cinético con objeto, 1 personaje (un cuadro
de la biblioteca o una imagen del concepto del clip), 1 pantalla redibujada. Sirven para que el dueño apruebe el
aspecto, no solo el texto. Hacerlas con lo que tu plan incluye sin costo: el gasto real empieza después del
freno 1.

Las imágenes de control internas (hojas de cuadros, comprobaciones) no se muestran como resultado. Si se envían,
aclarar en una línea qué son.
