# Kit visual con presentador

El estilo de los videos de **Max in the Loop**, sin la marca: un escenario 3D oscuro con un aro de luz, una consola donde
se ve el video que se comenta con el presentador al lado, datos contados con objetos 3D, letra palabra por palabra y pasos
entre escenas (corte, haz diagonal, destello). Sirve en 16:9 (largos) y 9:16 (Shorts, Reels, TikTok).

**El kit es gratis y no gasta nada.** El presentador (una persona grabada o un avatar animado) lo pone cada uno: lo graba,
o lo genera con el proveedor que elija, **con su propia cuenta y su propia clave**. Ver «El presentador» más abajo.

## Qué trae y qué no

| Trae | No trae |
|---|---|
| Motor 3D, piso con reflejo sin parpadeo, aro, pantallas, polvo | La cortina, la firma y la intro del canal Max in the Loop |
| Consola 16:9 y consola vertical | El personaje de Max, sus tomas ni su voz |
| Pared de luces, dados, losas, teléfono, hilos, ojo | Las músicas y los efectos del canal |
| Letra palabra por palabra, rótulos, velos, zona segura 9:16 | Claves, cuentas o crédito de ningún servicio |
| Huecos marcados para lo que todavía falta | |
| Colores tomados de tu `marca.json` (`acento`) | |

## Empezar (5 minutos, $0)

```bash
python3 herramientas/kit_presentador/kit.py instalar
python3 herramientas/kit_presentador/kit.py nuevo videos/mi-video/kit-16x9
python3 herramientas/kit_presentador/kit.py fotos videos/mi-video/kit-16x9 1 5 9
```

Para vertical, `nuevo … --vertical`. Las fotos quedan en `control/`. Si se ven bien, `video` arma el MP4 (sin sonido:
la voz y la música se suman después con `mezcla_pro.py` o `compaginar.py`).

## Cómo se arma un video

1. **Voz final** primero. Todo se escribe en segundos de esa voz.
2. **Tiempos de cada palabra:** `python3 herramientas/alinear.py <carpeta> --voz voz.wav --texto guion.txt` escribe
   `tiempos.json` (lo usan la letra y los cortes). Revísalo a oído: el reconocedor a veces adelanta palabras.
3. **Escenas.** En 16:9, `principal.js`; en 9:16, `escenas.js`. Cada escena es una función que dibuja un instante.
   Lo que falta va como hueco (`hueco('P1', …)` o `clip('C1', …)`): se ve marcado y el resto avanza igual.
4. **Clips reales:** `kit.py preparar <carpeta> clip.mp4 C1` los pasa a cuadros sueltos.
5. **El presentador:** `presentador.py` (ver abajo). Con las tomas listas, el hueco se reemplaza por la toma.
6. **Mirar:** `kit.py fotos` en el principio, medio y final de cada escena. `kit.py titila` avisa si algo parpadea.
7. **Render:** `kit.py video <carpeta>`. Uno por vez: es pesado.

## El presentador

`python3 herramientas/presentador.py <carpeta> cotizar` lee `presentador.json` (qué tramo de la voz dice cada toma y con
qué imagen) y muestra el costo **sin enviar nada**. Con `enviar … --si --motivo "…"` lo manda al proveedor elegido; después
`integrar` lo deja en `assets/` con `cuadros.json` y `tomas.json`.

- Proveedores incluidos: ver `herramientas/proveedores/`. Para sumar otro, copia `proveedores/plantilla.py`.
- **La clave es tuya:** `python3 herramientas/claves.py guardar <servicio>` la guarda en el llavero del sistema (o en `.env`).
  El motor nunca trae claves ni las muestra.
- **El gasto es tuyo:** el tope sale de `presupuesto` en `encargo.json` y cada gasto queda anotado en `gastos.jsonl`.
- Sin proveedor: grábate con el celular, en vertical (9:16 sirve para los dos formatos), y pásalo con `kit.py preparar`.

## Reglas que hacen que se vea bien

- **Una idea por pantalla.** Si hay seis datos y uno importa, los otros cinco no llevan nombre.
- **El dato se ve, no se escribe:** 15 de 184 son 184 luces y se prenden 15.
- **La consola entra quieta**, con las dos pantallas a la vista desde el primer cuadro. Nada de zoom para entrar.
- **Nada se sortea por cuadro:** todo azar con semilla fija (`azar(n)`), y el piso del kit para los reflejos.
- **La imagen no se adelanta a la voz.** Pregunta, silencio, respuesta.
- Ningún plano pasa de unos 12 s sin que cambie algo.

## Piezas

| Archivo | Qué hace |
|---|---|
| `motor.js` | Render 3D por acumulación (desenfoque de movimiento, profundidad de campo, brillo), curvas y azar con semilla |
| `piezas.js` | Materiales, aro, pantallas, piso con reflejo, polvo. Colores desde `paleta.js` |
| `objetos.js` | Escenario (`plató`), pared de luces, dado, losa, teléfono, hilos, ojo, huecos y la silueta de espera |
| `consola.js` | La consola 16:9: video a la izquierda, presentador a la derecha; planos `entera`, `cerca`, `presentador` |
| `fijo.js` | 16:9: presentador a cuadro completo, letra, rótulo, velo y `montar` (escenas y pasos) |
| `vertical.js` | 9:16: presentador, clips, letra de la voz, consola vertical, escenario y `montar` |
| `dibujo2d.js` | Brillos, destello, haz entre escenas y ventana redonda |
| `render.mjs` | Fotos, control de parpadeo y video. Sin internet: todo sale de la carpeta del video y del kit |
| `kit.py` | Instalar, crear un video desde el ejemplo, preparar clips y renderizar |
