# 07 · Revisión (antes del freno 2)

Nada llega al dueño sin pasar por estas tres capas. Si una falla, se arregla y se vuelve a revisar.

## 1. Hoja «frase ↔ cuadro» (la más importante)

```bash
python3 herramientas/revisar.py <ep> --cada 2      # → <ep>/render/revision/index.html
```
Un cuadro cada 2 s con la frase que dice la voz en ese momento. Mirarla entera y preguntarse en cada tarjeta:
**¿esta imagen cuenta lo que dice la voz?** Si la respuesta es «más o menos», está mal.

## 2. Checklist de director

- [ ] **Gancho:** los primeros 3 s muestran algo que engancha (no un fondo vacío, no un logo).
- [ ] **Cada beat tiene sentido propio:** composición armada para esa frase, nada de objetos sueltos genéricos.
- [ ] **Ritmo:** nada quieto más de 3,5 s sin que algo pase adentro (capas, sello, contador, cámara).
- [ ] **Personajes fieles:** el personaje principal y los secundarios iguales a su ficha (cara, vestuario, textos
      de la ropa, estilo de dibujo) en todos los clips e imágenes.
- [ ] **Transiciones con sentido:** las 3–4 del storyboard, cada una donde la idea cambia.
- [ ] **Texto legible y sin vacíos:** mínimo 28 px, tiempo de lectura suficiente, sin mitad izquierda vacía
      esperando la voz, sin encimarse con imágenes ni sellos tapando caras u objetos clave.
- [ ] **Variedad real dentro del video:** no caer en un molde (evitar más de 5–6 beats seguidos del mismo
      encuadre texto a la izquierda / objeto a la derecha sin alternar capas, clip actuado, pantalla redibujada o
      gráfica).
- [ ] **Voz:** registro y acento de `marca.json` de principio a fin, sin acotaciones leídas en voz alta, sin
      tramos repetidos, sin anuncio de un próximo video.
- [ ] **Marca:** se cumplen las reglas de tono de `marca.json` (lo que nunca se dice ni se muestra), sin personas
      reales, sin logos ajenos como protagonistas, logos propios idénticos al oficial.
- [ ] **Archivo histórico:** solo si el guion habla del pasado.
- [ ] **Final:** la última frase queda 2 s como mínimo y cierra la idea (no se corta).

## 3. QA técnico

- `hyperframes check` con 0 errores (lo corre `compaginar.py`); los avisos `craft`/`layout` se revisan uno por uno.
- `python3 herramientas/hoja.py qa <ep>/render/short-final.mp4` (lo corre `compaginar.py --todo` y `producir.py`):
  audio limpio entre `-17` y `-13 LUFS` (cerca de `-16`), sin cuadros negros ni congelados largos, fps válidos (`24/25/30/50/60`).
  Un «congelado» dentro de una escena `frases` con cámara lenta puede ser falso positivo: mirarlo en la hoja.
  Lo mismo los «negros» de unos 0,08 s al entrar un beat de fondo oscuro (el fondo casi negro antes del texto):
  mirar ese cuadro con `npx hyperframes snapshot <ep>/edicion --at <s> --no-end` (con la misma versión de
  HyperFrames que fija `compaginar.py`) y declararlo en el informe.
- Cambios pequeños sin renderizar todo: `compaginar.py <ep> --solo-armar` + `snapshot --at` en los segundos
  tocados.
- Duración y formato correctos (16:9 1920×1080 para el largo; 9:16 1080×1920 para Shorts).
- `mezcla_pro.py` sin advertencias de uniones de voz sin aire (`02-voz.md`).

## Entrega al dueño (freno 2)

Entregar el MP4 final y la hoja de revisión (`render/revision/index.html`) por el medio que use tu agente:
adjuntando los archivos o dando sus rutas para abrirlos. Mensaje corto: duración, qué se generó (créditos usados
y saldo), qué no convenció y se resolvió de otra forma. Una sola pregunta: «¿Lo subo en privado?».
