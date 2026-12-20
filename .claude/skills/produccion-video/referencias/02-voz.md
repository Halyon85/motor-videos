# 02 · Voz actuada

La voz fija de tu canal es la de `marca.json` (la herramienta `voz_gemini.py` la toma de ahí y usa su modelo de
voz por defecto; `--listar-voces` muestra las recomendadas y `--voz` prueba otra sin cambiar la configuración).
La voz pone el timbre; **la dirección pone la actuación**.

## Cómo se dirige

- **Registro y acento:** la línea `@` de cada bloque arranca con el registro de `marca.json` (por ejemplo
  «Español neutro, de tú»). Si una toma sale con un regionalismo o con otra forma de tratamiento es porque el
  texto lo tiene: corregir el guion, no la voz.

- Cada bloque del `guion-off.txt` lleva **una línea `@`** con la dirección de ese bloque. La línea nombra las
  frases entre comillas y dice cómo va cada una:
  ```
  @ Arranque con curiosidad y complicidad; baja la voz en "casi nadie explica bien". Pausa antes de "el camarero
  de un restaurante", que va sonriendo. Remate lento y firme.
  Capítulo uno: qué es una API. Empecemos por la base que casi nadie explica bien, con el camarero de un restaurante.
  ---
  ```
- **Prohibido usar acotaciones entre corchetes `[ ]` dentro del texto:** la voz las lee en voz alta. El tiempo
  se marca con puntuación: `,` para respirar, `.` para cortar, `?` para subir, `...` para suspenso (pero nunca
  `...` justo antes de la última frase del bloque: hace que la repita; ahí va coma o punto y la pausa se pide en
  la línea `@`).
- **Línea `@` corta:** unas 30 palabras como mucho y 2 o 3 frases citadas. Una línea larga (unas 70 palabras,
  7 frases citadas) hace que la voz lea la instrucción en lugar del texto.
- Dirección base por formato/estilo (`--formato`): `explicador` (largos, consultor cálido con picardía),
  `cartoon` (ritmo ágil animado), `documental` (sereno y cinematográfico), `tutorial` (práctico y claro),
  `noticia` (ágil, con tensión), `anuncio` (presentación directa) y `comedia` (cortos caóticos de humor).
  Se suma a la línea `@` de cada bloque.
- Vocabulario útil para las líneas `@`: curiosidad, complicidad, ironía seca, sonriendo, firme, más lento,
  susurro cómplice, sorpresa, indignación contenida, remate seco, energía que sube, pausa antes de…

## Flujo

1. **Toma de prueba** (paso 2, antes del storyboard): un bloque representativo, comparado con la versión plana.
   ```bash
   python3 herramientas/voz_gemini.py <ep> --formato explicador --bloques 2 --prueba prueba --verificar --confirmar
   python3 herramientas/voz_gemini.py <ep> --formato explicador --bloques 2 --prueba plano --plano --confirmar
   ```
   Quedan en `audio/pruebas/`. Mostrársela al dueño junto al guion.
2. **Voz final** (paso 5, después de aprobar el storyboard):
   ```bash
   python3 herramientas/voz_gemini.py <ep> --formato explicador --verificar --confirmar
   python3 herramientas/transcribir.py <ep>
   ```
   `--verificar` transcribe cada toma y avisa si leyó alguna nota. Leer la transcripción completa: si la toma
   tiene más del 115 % de las palabras del bloque o improvisa, se rehace ese bloque (`--bloques N`) o se recorta.
3. Corregir a mano `audio/palabras.json` (marcas, siglas, nombres) antes del montaje: el montaje sincroniza el
   texto en pantalla con esas palabras. La transcripción suele juntar «Y» con la palabra siguiente, confundir
   siglas y escribir mal los nombres de marcas. Las correcciones que se repiten en todos tus videos (el nombre de
   tu canal, tus productos) se anotan una vez en `marca.json` → `correcciones_transcripcion` y `transcribir.py`
   las aplica solo.

Sin `--confirmar`, `voz_gemini.py` no llama a la API. Las voces se generan de una en una: la API de voz tiene un
cupo de pedidos y, con varias sesiones a la vez, devuelve error 429.

## Si suena plana

- Hacer la línea `@` más concreta (qué frase, qué emoción, dónde pausar), no más larga.
- Partir el bloque: bloques de 40–90 palabras actúan mejor que bloques de 200. Tampoco bajar de 40: los bloques
  muy cortos a veces salen repetidos enteros.
- Probar 2 tomas del mismo bloque y quedarse con la mejor; catalogar la dirección ganadora en `biblioteca/`
  (tipo `voz`).

## Aire entre bloques

Los bloques de voz salen sin silencio en las puntas. Pegados tal cual, la unión queda en 0 s y el cambio de bloque
suena apurado. Por eso:

- `voz_gemini.py` llama solo a `herramientas/aire_voz.py` al terminar: deja 0,3 s por unión en cortos; 0,5 s por
  unión y 1,0 s al abrir capítulo en largos (un bloque abre capítulo si empieza con «Capítulo», o se indica con
  `aire_voz.py <ep> --capitulos 4,7`). También quita el «golpe» sobrante que a veces queda al final de un bloque
  y funde los finales en seco.
- El aire va ANTES de transcribir. Si se aplica después, `aire_voz.py` corre solo los tiempos de `palabras.json` y
  `linea-tiempo.json` (no hace falta transcribir de nuevo), pero hay que rehacer el plan y renderizar.
- Para medir sin tocar nada: `python3 herramientas/aire_voz.py <ep> --seco`. Los originales quedan en
  `audio/_sin-aire/`.
- `mezcla_pro.py` muestra una advertencia si alguna unión quedó sin aire.
- En el guion, cada bloque termina en un punto final de idea y cada capítulo empieza en bloque propio: así la pausa
  larga cae donde corresponde.

## Si grabas con tu propia voz

Cuando el video lleva tu cámara y tu audio real, ese audio va tal cual: no se toca ni se clona. Ver
`06-montaje.md` → «Cámara real».
