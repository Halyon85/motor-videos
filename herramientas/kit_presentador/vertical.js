// Lo común del 9:16: lienzo, letra palabra por palabra, huecos, clips, presentador, consola vertical y transiciones.
// Las escenas de cada video van en su escenas.js. Coordenadas 2D: 0,0 es la esquina de arriba a la izquierda (1080 × 1920).
// Lee tiempos.json (lo escribe `kit.py tiempos`), cuadros.json y tomas.json (los escribe `presentador.py integrar`).
import { THREE, rodar, recorrido, color, clamp, lerp, tramo, suave, sale, entra, pulso, azar } from './motor.js'
import { aro, pantalla, motas, textura, forma } from './piezas.js'
import { g, ojo, destello, bloom, estrella, opacity, FUENTE, ACENTO, CLARO } from './dibujo2d.js'
export { g, ojo, destello, bloom, estrella, opacity }
export const W = 1080, H = 1920, FPS = 24, AV = FUENTE, MONO = 'ui-monospace, Menlo, Consolas, monospace'
export const VIO = ACENTO, LIL = CLARO, BLANCO = '#F4F2FF', CORALC = '#ff6a5e', TINTAC = '#05060c'
// Zona segura: títulos, rótulos y letra viven adentro de este marco.
export const SEGURA = { x0: 108, x1: 972, y0: 230, y1: 1536 }
const json = async (f, vacio) => { const r = await fetch(f); if (r.ok) return r.json(); if (vacio) return vacio; throw Error('Falta ' + f) }
export const T = await json('tiempos.json'), A = T.a, C = T.corte
const CU = await json('cuadros.json', {}), TOMA = await json('tomas.json', {})
export const lona = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h })

// ── Imágenes y clips en cuadros sueltos (assets/<nombre>/1.jpg …)
const img = {}, seq = {}
const abrir = src => new Promise((ok, mal) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => mal(Error('Falta ' + src)); i.src = src })
export const foto = n => img[n]
export async function cargar(fotos) {
  await Promise.all([...fotos.map(async f => { img[f.split('.')[0]] = await abrir('assets/img/' + f) }),
    ...Object.entries(CU).map(async ([n, c]) => { seq[n] = await Promise.all(Array.from({ length: c }, (_, i) => abrir(`assets/${n}/${i + 1}.jpg`))) }),
    ...[400, 600, 800].map(p => document.fonts.load(`${p} 80px ${AV}`))])
}
export const hay = n => !!seq[n]
export const cuadro = (n, s) => seq[n][Math.round(clamp(s * FPS, 0, seq[n].length - 1))]
/** Llena el rectángulo con la imagen. cx, cy: qué parte queda; z: acercamiento. */
export function llenar(x, im, X, Y, w, h, { cx = .5, cy = .5, z = 1 } = {}) {
  const k = Math.max(w / im.width, h / im.height) * z, sw = w / k, sh = h / k
  x.drawImage(im, clamp(im.width * cx - sw / 2, 0, im.width - sw), clamp(im.height * cy - sh / 2, 0, im.height - sh), sw, sh, X, Y, w, h)
}
export function redondo(x, X, Y, w, h, r) { x.beginPath(); x.roundRect(X, Y, w, h, r) }

// ── Huecos: lo que falta generar se ve a propósito, con su duración exacta.
export const huecos = []
const coma = n => n.toFixed(1).replace('.', ',')
function marca(x, s, X, Y, px = 30) {
  x.save(); x.font = `700 ${px}px ${AV}`; const w = x.measureText(s).width + px * 1.4
  redondo(x, X, Y, w, px * 1.75, px * .5); x.fillStyle = '#05060cdd'; x.fill(); x.strokeStyle = VIO; x.lineWidth = 2.5; x.setLineDash([10, 8]); x.stroke()
  x.setLineDash([]); x.fillStyle = LIL; x.textBaseline = 'middle'; x.textAlign = 'left'; x.fillText(s, X + px * .7, Y + px * .92); x.restore()
}
/** El presentador a cuadro completo, en su toma 9:16. Sin toma todavía: la imagen fija `assets/img/<imagen>.jpg` si existe, o un hueco.
 *  baja: cuánto se corre todo hacia abajo; z: acercamiento alrededor de (cx, cy). */
export function presentador(n, t, { baja = 0, z = 1, cx = 540, cy = 620 } = {}) {
  const r = T.tomas[n]
  g.save(); g.translate(cx, cy); g.scale(z, z); g.translate(-cx, -cy)
  if (hay(n)) llenar(g, cuadro(n, t - TOMA[n][0] + TOMA[n][1]), 0, baja, W, H)
  else if (img[r.imagen]) llenar(g, img[r.imagen], 0, baja, W, H)
  else { // silueta neutra hasta que llegue la toma
    const f = g.createLinearGradient(0, 0, 0, H); f.addColorStop(0, '#140d33'); f.addColorStop(1, '#04030d'); g.fillStyle = f; g.fillRect(0, 0, W, H)
    g.fillStyle = '#251d52'; g.beginPath(); g.arc(W / 2, baja + 1080, 175, 0, 7); g.fill(); g.beginPath(); g.ellipse(W / 2, baja + 1820, 430, 520, 0, Math.PI, 0); g.fill()
  }
  g.restore(); if (!hay(n)) marca(g, `FALTA ${n} · ${coma(r.hasta - r.desde)} s`, 620, 1580)
}
/** Clip a cuadro completo (de cualquier generador). Con «golpe» corre a velocidad natural y su cuadro «golpe» cae justo en la palabra elegida;
 *  «salta» [a, b] quita los cuadros a a b-1. Sin «golpe» se acomoda al tramo hasta 1,3 veces. */
export function clip(n, que) {
  const r = T.clips[n], largo = r.hasta - r.desde
  if (!hay(n)) huecos.push({ id: n, ...r })
  return t => {
    if (hay(n)) {
      const d = seq[n].length / FPS, v = clamp(d / largo, 1, 1.3)
      let s = (t - r.desde) * v
      if (r.golpe) { let k = r.golpe + Math.round(t * FPS) - r.golpe_en; if (r.salta && k < r.salta[1]) k -= r.salta[1] - r.salta[0]; if (k < 0 || k >= seq[n].length) throw Error(`${n} no tiene el cuadro ${k}`); s = (k + .01) / FPS }
      return llenar(g, cuadro(n, s), 0, 0, W, H)
    }
    const f = g.createLinearGradient(0, 0, 0, H); f.addColorStop(0, '#140d33'); f.addColorStop(1, '#04030d'); g.fillStyle = f; g.fillRect(0, 0, W, H)
    g.save(); g.strokeStyle = VIO; g.lineWidth = 4; g.setLineDash([26, 18]); g.lineDashOffset = -t * 30; redondo(g, 130, 560, 820, 620, 40); g.stroke(); g.setLineDash([])
    g.textAlign = 'center'; g.fillStyle = '#fff'; g.font = `800 190px ${AV}`; g.fillText(n, W / 2, 800)
    g.font = `600 44px ${AV}`; g.fillStyle = LIL; que.split('\n').forEach((l, i) => g.fillText(l, W / 2, 890 + i * 56))
    g.font = `500 36px ${AV}`; g.fillStyle = '#8f83bd'; g.fillText(`Falta el clip · ${coma(largo)} s`, W / 2, 1110); g.restore()
  }
}

// ── Letra
/** Sombra pareja para leer sobre cualquier fondo, centrada en y. */
export function banda(y, alto, a) { if (a < .004) return; const f = g.createLinearGradient(0, y - alto / 2, 0, y + alto / 2); for (const [p, o] of [[0, 0], [.2, .22], [.4, .7], [.6, .7], [.8, .22], [1, 0]]) f.addColorStop(p, `rgba(3,3,14,${o * a})`); g.fillStyle = f; g.fillRect(0, y - alto / 2, W, alto) }
function controlar(s, x, w, y, px) { if (x < SEGURA.x0 - 1 || x + w > SEGURA.x1 + 1 || y - px * .75 < SEGURA.y0 || y + px * .25 > SEGURA.y1) throw Error(`«${s}» sale de la zona segura: x ${x | 0} a ${(x + w) | 0}, y ${y | 0}`) }
/** Rótulo: entra palabra por palabra desde abajo. */
export function rotulo(s, y, px, t, a, b = 1e9, { col = '#fff', peso = 800, sombra = .7 } = {}) {
  if (t < a || t > b + .25) return
  g.save(); g.font = `${peso} ${px}px ${AV}`; g.textAlign = 'left'; g.textBaseline = 'alphabetic'
  const p = s.split(' '), esp = g.measureText(' ').width, an = p.map(q => g.measureText(q).width), tot = an.reduce((m, n) => m + n, 0) + esp * (p.length - 1), fuera = suave(t, b, b + .25)
  let X = (W - tot) / 2; controlar(s, X, tot, y, px)
  p.forEach((q, i) => { const u = sale(t, a + i * .07, a + .45 + i * .07); g.save(); g.beginPath(); g.rect(X - 20, y - px * 1.05, an[i] + 40, px * 1.42); g.clip(); g.globalAlpha = Math.min(1, u * 1.6) * (1 - fuera); g.shadowColor = `rgba(2,2,11,${sombra})`; g.shadowBlur = px * .3; g.fillStyle = col; g.fillText(q, X, y + (1 - u) * px * .85); g.restore(); X += an[i] + esp })
  g.restore()
}
/** Letra de la voz: grupos cortos, una palabra por vez, con la que suena en lila. */
export function letra(t, y, px = 66) {
  const P = T.palabras; let k = T.letra.length - 1; while (k && t < P[T.letra[k][0]][1] - .04) k--
  const q = T.letra[k], ini = P[q[0]][1], fin = P[q.at(-1)][2]; if (t > fin + .38 || t < ini - .04) return
  g.save(); g.font = `700 ${px}px ${AV}`; g.textAlign = 'left'; g.textBaseline = 'alphabetic'
  const w = q.map(i => P[i][0]); let tot = g.measureText(w.join(' ')).width; if (tot > 850) { px *= 850 / tot; g.font = `700 ${px}px ${AV}`; tot = g.measureText(w.join(' ')).width }
  let X = (W - tot) / 2; controlar(w.join(' '), X, tot, y, px); g.globalAlpha = 1 - suave(t, fin + .24, fin + .38); const al = g.globalAlpha
  g.shadowColor = 'rgba(2,2,11,.95)'; g.shadowBlur = 16; g.shadowOffsetY = 4
  q.forEach((i, j) => { const u = sale(t, P[i][1] - .04, P[i][1] + .16), suena = t >= P[i][1] - .04 && t < (j + 1 < q.length ? P[q[j + 1]][1] - .04 : P[i][2] + .05); g.globalAlpha = al * u; g.fillStyle = suena ? LIL : '#fff'; g.fillText(w[j], X, y + (1 - u) * 18); X += g.measureText(w[j] + ' ').width }); g.restore()
}

// ── Consola vertical: el presentador en 9:16 a cuadro completo y, arriba, la pantalla colgada en la pared. Cámara fija, sin zoom.
export const TV = { x: 70, y: 96, w: 940, h: 800 }, BAJA = 130
export function consola() {
  return (t, arriba, toma) => {
    const { x, y, w, h } = TV; presentador(toma, t, { baja: BAJA })
    // Luz de la pantalla sobre la pared, sombra y marco
    g.save(); g.globalCompositeOperation = 'lighter'; let f = g.createRadialGradient(540, 520, 300, 540, 520, 900); f.addColorStop(0, VIO + '57'); f.addColorStop(1, VIO + '00'); g.fillStyle = f; g.fillRect(0, 0, W, 1420); g.restore()
    g.save(); g.shadowColor = 'rgba(0,0,0,.85)'; g.shadowBlur = 60; g.shadowOffsetY = 22; redondo(g, x - 14, y - 14, w + 28, h + 28, 36); g.fillStyle = '#08070f'; g.fill(); g.restore()
    g.save(); redondo(g, x, y, w, h, 24); g.clip(); g.translate(x, y); g.fillStyle = '#0b0a14'; g.fillRect(0, 0, w, h); g.save(); arriba(g, t); g.restore()
    f = g.createLinearGradient(0, 0, w * .7, h); f.addColorStop(0, 'rgba(255,255,255,.055)'); f.addColorStop(.35, 'rgba(255,255,255,.012)'); f.addColorStop(.36, 'rgba(255,255,255,0)'); g.fillStyle = f; g.fillRect(0, 0, w, h); g.restore()
    // Filo del color de acento con un brillo que lo recorre despacio
    g.save(); redondo(g, x - 8, y - 8, w + 16, h + 16, 31); g.strokeStyle = VIO; g.lineWidth = 5; g.shadowColor = VIO; g.shadowBlur = 30; g.stroke(); const L = 2 * (w + h); g.setLineDash([260, L - 260]); g.lineDashOffset = -(t * .07 % 1) * L; g.strokeStyle = '#e6d8ff'; g.lineWidth = 4; g.stroke(); g.restore()
  }
}

// ── Escenario 3D vertical: piso del kit (sin reflejo de letras ni azar), aro y luces.
import { plató } from './objetos.js'
export const escenario = (o = {}) => plató({ R: 3.6, aroEn: [0, 3.2, -5], niebla: .03, polvo: 46, ...o })

// ── Montaje: corte, haz o destello. El desenfoque del haz sale de promediar doce instantes.
const DURA = { haz: .625, destello: .375 }
function haz(u, nueva) {
  const x = 820 - 1640 * u, a = [x + 250, -1000], b = [x - 250, 1000]
  g.save(); g.translate(W / 2, H / 2); g.save(); g.beginPath(); g.moveTo(...a); g.lineTo(2400, -1000); g.lineTo(2400, 1000); g.lineTo(...b); g.closePath(); g.clip(); g.translate(-W / 2, -H / 2); nueva(); g.restore()
  const y = -900 + 1800 * u, px = x - .25 * y
  bloom(x, 0, 380, 1500, VIO, .5); for (const [w, c] of [[60, VIO + '66'], [22, VIO], [7, '#fffaff']]) { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke() } estrella(px, y, 24); g.restore()
}
export const luz = (x, y, a) => { g.save(); g.translate(x, y); g.scale(.62, 1); destello(0, 0, a); g.restore() }
export function montar(escenas, dur) {
  const E = escenas.map((e, i) => ({ entra: 'corte', ...e, hasta: escenas[i + 1]?.desde ?? dur }))
  for (const e of E) if (e.hasta <= e.desde) throw Error('Escenas fuera de orden en ' + e.desde)
  const blanco = a => { if (a > 0) { g.fillStyle = `rgba(236,228,255,${a})`; g.fillRect(0, 0, W, H) } }
  const limpio = () => { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.fillStyle = '#02020b'; g.fillRect(0, 0, W, H) }
  const aislar = (f, t, op) => { g.save(); f(t, op); g.restore() }
  const componer = (t, op) => {
    let i = E.length - 1; while (i && t < E[i].desde - 1e-6) i--
    const e = E[i], s = E[i + 1]; aislar(e.dibujar, t, op)
    if (s?.entra === 'haz' && t > s.desde - DURA.haz) haz(suave(t, s.desde - DURA.haz, s.desde), () => aislar(s.dibujar, t, op))
    if (s?.entra === 'destello') { const f = entra(t, s.desde - DURA.destello, s.desde); if (f > 0) { luz(W / 2, 820, f * .9); blanco(f * f * .8) } }
    if (e.entra === 'destello') blanco(.8 * (1 - sale(t, e.desde, e.desde + .42)))
  }
  const suma = lona(W, H), sx = suma.getContext('2d')
  return (t, n) => {
    t = clamp(t, 0, dur - .001)
    if (n <= 4 || !E.some(e => e.entra === 'haz' && t >= e.desde - DURA.haz - .03 && t < e.desde)) { limpio(); componer(t, { n }); return }
    for (let i = 0; i < 12; i++) { limpio(); componer(t + ((i + .5) / 12 - .5) * .5 / FPS, { n: 2, obturador: 0 }); sx.globalAlpha = 1 / (i + 1); sx.drawImage(g.canvas, 0, 0) }
    limpio(); g.drawImage(suma, 0, 0)
  }
}
export { THREE, rodar, recorrido, color, clamp, lerp, tramo, suave, sale, entra, pulso, azar, textura, forma, pantalla }
