# 04 · Catálogo de estilos (sistemas visuales)

Cada video usa **un** sistema. Tus personajes (el principal y los secundarios de `marca.json`) entran en todos
como identidad, actuando los momentos clave. Los videos de referencia que vayas juntando se guardan en
`biblioteca/referencias/estilos/` (tipo `referencia` en el catálogo). El `tema` es el valor que se pone en la
escena `frases` del montaje (`06-montaje.md`).

## Qué estilo para qué historia

| Historia | Estilo recomendado |
|---|---|
| Explicar conceptos (qué es una API, cómo funciona un agente) | **Infografía** o **Marca** + momentos con personajes |
| Opinión fuerte, «promesa vs. realidad», mitos | **Collage editorial** (contraste claro ↔ oscuro) |
| Cómo hacer algo con una herramienta, paso a paso | **Tutorial de pantallas** |
| Pregunta concreta con respuesta corta («¿esta herramienta puede…?») | **Respuesta en 30 s** |
| Noticia del día | **Marca** o **Respuesta en 30 s** |
| Historia de la tecnología, «hace 60 años…» | **Documental con archivo** |
| Mini-historia caótica, humor | **Animación actuada** (los clips mandan, gráfica mínima) |
| Producto propio | **Marca** con capturas reales y logo oficial |

## Los sistemas

Los colores que aparecen abajo son los que trae cada tema por defecto en el motor. El tema **Marca** es la
excepción: su color de acento es el de `marca.json`.

### Marca (`tema: "marca"`) — el de la casa
Color de acento de `marca.json`; fondo oscuro y tipografías del motor (se cambian reemplazando los archivos de
`herramientas/plantilla_edicion/fuentes/`). Elemento fijo: partículas desenfocadas y resplandor en el
color de acento. Transiciones: `desenfoque`, `zoom_a_traves`, `glitch` (en el color de acento).

### Collage editorial (`tema: "collage"`)
Crema `#f3eee5` que alterna con negro `#050505` según el sentido (claro = planteo, oscuro = problema). Rojo
`#e1192d` para la palabra clave, con brillo en fondo negro. Texto sans compacto, palabra por palabra.
**Un objeto recortado y literal por frase** (bombilla = idea, payaso = ruido, maletín = dinero), con sombra suave.
Recursos: emojis 3D, nota con chincheta, interfaz falsa de una red social. Transiciones: `corte` con cambio de
fondo, `desenfoque` por palabra, `sello` para veredictos. Objetos con `rebote` o `caer`.

### Infografía «¿Sabías que…?» (`tema: "infografia"`)
Gris papel `#e4e4e4` con cuadrícula fina. Violeta `#7a2cff` + naranja `#f39a2b` para números. Mezcla de serif
itálica fina (Georgia) con sans gruesa condensada. Objetos fotográficos recortados (cerebro, diana,
rompecabezas), contadores que suben, barras que crecen, estrellas 3D. Transiciones: **`zoom_a_traves`** (el título
crece hasta llenar la pantalla y revela lo siguiente), **`empuje`** lateral de todo el panel, objetos que nacen de
un punto (`crecer`).

### Tutorial de pantallas (`tema: "tutorial"`)
Claro `#eef2fb` con esferas de vidrio desenfocadas; azul `#2f6bff`. Etiqueta fija arriba (por ejemplo
«Tutorial») y píldora «PASO 01». Ventanas de apps **redibujadas** (chat, generador de voz, editor) con texto que
se escribe y cursor. Transiciones: tarjetas que suben con desenfoque, iconos con `rebote`.

### Respuesta en 30 segundos (`tema: "respuesta"`)
Verde muy oscuro `#06110b` con verde neón `#3dff8a` y brillo. Títulos gigantes condensados en mayúsculas.
Elemento fijo: barra de progreso de 3 pasos (Preguntar → Analizar → Decidir) y cinta de datos arriba. Chat que se
escribe solo, lista que se va marcando, sello «LISTO». Giro a rojo `#ff3b4e` para «la trampa». Transiciones:
**`glitch`** RGB al entrar y salir, desenfoque de movimiento, `sello`. Cierre: palabra clave para comentar.

### Documental con archivo
Planos exactos de archivo de dominio público (por ejemplo la colección Prelinger de archive.org) con grano,
viñeta y fecha en pantalla («1927»). Solo cuando el guion habla del pasado. Transición: `desenfoque` lento,
títulos tipo máquina de escribir.

### Animación actuada
Los clips mandan: la historia la actúan tu personaje principal y los secundarios, en el estilo de dibujo que
define su ficha (por ejemplo 2D plano con sombreado de celdas). Gráfica solo para el dato clave. Para
mini-historias caóticas de 3 actos.

## Cómo analizar una referencia nueva (y sumarla aquí)

1. Copiarla a `biblioteca/referencias/estilos/<nombre-claro>.mp4` y catalogarla
   (`python3 herramientas/biblioteca.py agregar ... --tipo referencia`).
2. Hoja de contactos general: `ffmpeg -i ref.mp4 -vf "fps=24/<dur>,scale=270:-1,tile=8x3" -frames:v 1 hoja.jpg`.
3. **Transiciones cuadro a cuadro:** detectar los cambios (`select='gte(scene,0)',metadata=print`) y sacar 8 cuadros
   en 1 s alrededor de cada pico. Mirar qué se mueve, cuánto dura y con qué curva.
4. Anotar: paleta (hex), tipografías, elemento fijo, cuánto dura cada beat, de dónde salen los objetos, qué
   transiciones usa y para qué sentido.
5. Sumar el sistema a este archivo y, si hace falta, el tema o la transición nueva al motor (`06-montaje.md`).

Una referencia se analiza para entender el sistema (ritmo, jerarquía, transiciones), no para copiar sus piezas:
el material de terceros no se descarga ni se reutiliza.
