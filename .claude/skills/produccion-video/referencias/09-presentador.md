# Módulo 9 · Videos con presentador (estilo Max in the Loop)

Un presentador (persona grabada o avatar) conduce; el video alterna **consola** (el material que se comenta en una
pantalla grande y el presentador en la suya), **escenas 3D** que cuentan un dato, **presentador grande** para opinar y
**clips** para actuar un chiste. Todo con el kit `herramientas/kit_presentador/` (guía: su `LEEME.md`).

## Qué es de la persona y qué es del motor

- El motor es gratis: kit, letra, montaje, transcripción local y controles no gastan nada.
- **El presentador, la voz con IA y los clips son de la persona:** su cuenta, su clave, su gasto. Antes de proponer un
  proveedor, pregúntale cuál usa o prefiere. Si no tiene ninguno, ofrécele grabarse con el celular (vertical: sirve para
  9:16 y para la pantalla del presentador en 16:9).
- Claves: `python3 herramientas/claves.py` (estado) y `claves.py guardar <servicio>`. Nunca pidas que pegue una clave en
  el chat ni la escribas en un archivo del proyecto.
- Personaje propio o con permiso, y voz propia o con licencia. Lo que se sube a un proveedor queda en sus servidores.

## Orden

1. **Guion** con etiquetas por tramo: `PRESENTADOR`, `CONSOLA` (qué material, qué segundo), `ESCENA 3D` (qué dato),
   `CLIP` (quién hace qué). Una idea por pantalla.
2. **Voz final** (la de la persona, Gemini TTS o Fish Audio). Todo se escribe en segundos de esa voz.
3. **Tiempos:** `python3 herramientas/alinear.py <carpeta> --voz <voz.wav> --texto <guion.txt>` → `tiempos.json` y
   `Subtitulos.srt`. Escuchar con la letra: si una palabra cae antes de tiempo, corregir ese número a mano.
4. **Escenas:** `kit.py nuevo <carpeta> [--vertical]` y editar el ejemplo. Lo que falta va como hueco marcado.
5. **Freno 1:** guion, storyboard (hoja de `kit.py fotos`) y la cotización de lo pago:
   `presentador.py <carpeta> cotizar` y `clip.py … ` sin `--si`. Recién con el «sí» de la persona para esas tomas exactas:
   `presentador.py <carpeta> enviar P1 P2 --si --motivo "…"` y después `integrar`.
6. **Render** con `kit.py video`, sumar voz y música (`mezcla_pro.py`), revisar (módulo 7). **Freno 2** antes de publicar.

## `presentador.json`

Cada toma es un tramo de la voz final (`desde`, `hasta`, en segundos), con la imagen del presentador y una acción corta.

- Tomas de 4 a 12 s, cortadas en pausas reales de la voz.
- Una acción visible por toma («abre las manos», «levanta una ceja»), nunca un estado («está contento»).
- Si la toma va en la consola 16:9, la imagen mira hacia el video (a la izquierda de cuadro).
- Una repetición se pide con otro nombre (`P3b`): lo ya pedido queda anotado y no se vuelve a pagar.

## Reglas visuales

- La consola entra quieta, con las dos pantallas a la vista desde el primer cuadro.
- El dato se ve, no se escribe: 15 de 184 son 184 luces y se prenden 15.
- La imagen no se adelanta a la voz: pregunta, silencio, respuesta.
- Ningún plano pasa de unos 12 s sin que cambie algo; no van dos escenas iguales seguidas.
- El presentador a la vista cerca del 40 % del video.
- Nada titila: `kit.py titila` antes del render final; azar siempre con semilla.
- Nada de la marca Max in the Loop (intro, personaje, voz, músicas): el kit trae el estilo, no la identidad.
