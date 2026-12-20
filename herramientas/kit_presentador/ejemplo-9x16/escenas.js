// Escenas del ejemplo vertical (10 s): consola con el presentador → dato en 3D → clip. Los tiempos salen de tiempos.json.
// Coordenadas: 0,0 arriba a la izquierda, 1080 × 1920. Títulos y letra adentro de SEGURA (si se salen, el render se frena).
import { W, H, AV, g, T, VIO, LIL, consola, rotulo, letra, banda, clip, escenario, TV, sale } from './kit/vertical.js'

// Lo que se ve en la pantalla de arriba (940 × 800). Reemplazalo por una captura, un clip o una escena 3D.
function pantalla(x, t) {
  const f = x.createLinearGradient(0, 0, 0, TV.h); f.addColorStop(0, '#1b1145'); f.addColorStop(1, '#06040f'); x.fillStyle = f; x.fillRect(0, 0, TV.w, TV.h)
  x.textAlign = 'center'; x.fillStyle = '#fff'; x.font = `800 92px ${AV}`; x.fillText('Tu pantalla', TV.w / 2, 380)
  x.font = `600 40px ${AV}`; x.fillStyle = LIL; x.fillText('captura, clip o escena 3D', TV.w / 2, 450); x.textAlign = 'left'
}

function dato() {
  const s = escenario(), f = s.filmar([[4, 0, 2.6, 13, 0, 3, -2, 34, .02], [6.5, 1.2, 2.9, 11.5, 0, 3, -2, 34, .02]], () => {})
  return (t, op) => { g.drawImage(f(t, op), 0, 0); banda(1180, 360, .7); rotulo('UN DATO EN 3D', 1200, 96, t, 4.3, 6.2) }
}

export function escenas() {
  const c = consola(), c1 = clip('C1', 'Un clip de cualquier generador\no del archivo')
  return [
    { desde: 0, dibujar: t => { c(t, pantalla, 'P1'); letra(t, 1460) } },
    { desde: 4, entra: 'haz', dibujar: dato() },
    { desde: 6.5, entra: 'destello', dibujar: t => { c1(t); letra(t, 1460) } },
  ]
}
