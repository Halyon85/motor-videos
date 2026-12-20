// Dibujo 2D sobre el lienzo final (#camara): brillos, destello, haz entre escenas y ventana redonda («ojo»).
// Coordenadas centradas: 0,0 es el centro del cuadro (fijo.js pone esa transformación antes de cada escena).
import { W, H } from './motor.js'
export const lienzo2d = document.getElementById('camara')
export const g = lienzo2d.getContext('2d')
export const FUENTE = '"Plus Jakarta Sans"'
const P = globalThis.PALETA || {}
export const ACENTO = P.acentoHex || '#8a45ff', CLARO = P.claroHex || '#c9b0ff', FRIO = P.frioHex || '#bfe6ff'
const { cos, sin, min, PI } = Math, T = 2 * PI

export function place(x, y, z, r, draw) { if (z <= .0001) return; g.save(); g.translate(x, y); g.rotate(r); g.scale(z, z); draw(); g.restore() }
export function opacity(a, draw) { if (a <= 0) return; g.save(); g.globalAlpha *= min(1, a); draw(); g.restore() }
function stops(grad, list) { list.forEach(([p, c]) => grad.addColorStop(p, c)); return grad }
export function dot(x, y, r, col) { g.beginPath(); g.arc(x, y, r, 0, T); g.fillStyle = col; g.fill() }
/** Resplandor elíptico aditivo. col en #rrggbb. */
export function bloom(x, y, w, h, col, al = 1) {
  if (al <= 0 || w < .01 || h < .01) return
  g.save(); g.globalAlpha *= min(1, al); g.translate(x, y); g.scale(w, h); g.globalCompositeOperation = 'lighter'
  g.fillStyle = stops(g.createRadialGradient(0, 0, 0, 0, 0, 1), [[0, col], [.18, col + '9c'], [.53, col + '34'], [1, col + '00']]); g.fillRect(-1, -1, 2, 2); g.restore()
}
export function estrella(x, y, r, f = 1) {
  bloom(x, y, r * 13, r * 9, ACENTO, .82 * f); bloom(x, y, r * 5, r * 4, CLARO, .77 * f)
  bloom(x, y, r * 27, r * .36, ACENTO, .83 * f); bloom(x, y, r * 9, r * .15, '#effbff', f)
  dot(x, y, r, '#fff')
}
export function line(x, y, a, b, w, col) { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(x, y); g.lineTo(a, b); g.stroke() }
export function arc(x, y, r, from, to, w, col) { g.beginPath(); g.arc(x, y, r, from, to); g.lineWidth = w; g.strokeStyle = col; g.stroke() }
export function tramo(a, b, w, col) { line(a[0], a[1], b[0], b[1], w, col) }
export function recorte(path, draw) { g.save(); g.beginPath(); path(); g.closePath(); g.clip(); draw(); g.restore() }
/** Destello para un remate. a de 0 a 1. */
export function destello(x, y, a) { if (a < .004) return; bloom(x, y, 1360, 740, ACENTO, a * .74); bloom(x, y, 1270, 49, CLARO, a * .83); bloom(x, y, 500, 430, '#e7deff', a * .85) }
/** Ventana redonda con borde de luz. draw(r) pinta lo de adentro. */
export function ojo(f, x, y, r, draw, roll = 0, alpha = 1, col = ACENTO) {
  if (r < 1) return
  opacity(alpha, () => place(x, y, 1, roll, () => {
    const w = min(34, 3 + r * .039)
    if (r < 1300) bloom(0, 0, 1.53 * r, 1.53 * r, col, .81)
    recorte(() => g.arc(0, 0, r, 0, T), () => draw(r))
    arc(0, 0, r, 0, T, w * 1.6, '#13092a'); arc(0, 0, r, 0, T, w, col); arc(0, 0, Math.max(.1, r - w * .45), 0, T, w * .12, '#f0e8ff')
    const h = .08 * f
    for (let j = 0; j < 7; j++) { const t = h + j * T / 7; arc(0, 0, r + w * .97, t, t + .34, w * .15, j % 2 ? FRIO : CLARO); arc(0, 0, r, t, t + .14, w * .36, '#f0eaff') }
    estrella(r * cos(h), r * sin(h), min(23, .041 * r), 1)
  }))
}
/** Haz diagonal que corta de una escena a la siguiente. u de 0 a 1; nueva() pinta la escena que entra. */
export function haz(u, nueva) {
  const sx = W / 1920, sy = H / 1080, x = (1290 - 2580 * u) * sx, a = [x + 171 * sx, -546 * sy], b = [x - 171 * sx, 546 * sy]
  recorte(() => { g.moveTo(...a); g.lineTo(W * 1.4, a[1]); g.lineTo(W * 1.4, b[1]); g.lineTo(...b) }, nueva)
  const y = (-520 + 1040 * u) * sy, px = x - .313 * y
  bloom(x, 0, 420, 900 * sy, ACENTO, .55)
  for (const [w, col] of [[54, ACENTO + '66'], [20, ACENTO], [6, '#fffaff']]) tramo(a, b, w, col)
  estrella(px, y, 22)
}
