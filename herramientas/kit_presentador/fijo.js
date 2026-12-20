// Lo fijo de un video con presentador: el presentador a cuadro completo, letra, rótulos, velos y montaje.
// Cada video solo trae sus escenas. Ver LEEME.md.
import { W, H, FPS, clamp, suave, sale, entra } from './motor.js'
import { g, haz, destello, FUENTE } from './dibujo2d.js'
const CENTRO = [-W / 2, -H / 2]
export const lona = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c }
export const poner = c => g.drawImage(c, ...CENTRO)
export const visible = (t, a, b) => suave(t, a - .1, a + .4) * (1 - suave(t, b, b + .35))

// ── Reloj: pasa un segundo de la voz original al montaje. tramos = [[iniOriginal, finOriginal, iniMontaje], …]
export const relojVoz = tramos => x => { for (const [a, b, n] of tramos) if (x >= a - .3 && x <= b + .5) return x - a + n; throw Error('Fuera de la voz: ' + x) }

// ── Tomas en cuadros sueltos (assets/<nombre>/1.jpg …). Las pasa a cuadros `kit.py preparar` o `presentador.py integrar`.
const seq = {}
export async function cargar(nombre, total) {
  seq[nombre] = []
  await Promise.all(Array.from({ length: total }, (_, i) => new Promise((ok, mal) => { const im = seq[nombre][i] = new Image(); im.onload = ok; im.onerror = () => mal(Error(`Falta assets/${nombre}/${i + 1}.jpg`)); im.src = `assets/${nombre}/${i + 1}.jpg` })))
}
export const hay = nombre => !!seq[nombre]
export const cuadro = (nombre, s) => seq[nombre][Math.round(clamp(s * FPS, 0, seq[nombre].length - 1))]
/** Pinta la toma en la lona de una pantalla, recortada para llenarla. cx elige qué parte queda. */
export function enPantalla(lonaDestino, nombre, s, cx = .5, cy = .5) {
  const im = cuadro(nombre, s), x = lonaDestino.getContext('2d'), z = Math.max(lonaDestino.width / im.width, lonaDestino.height / im.height), w = lonaDestino.width / z, h = lonaDestino.height / z
  x.drawImage(im, clamp(im.width * cx - w / 2, 0, im.width - w), clamp(im.height * cy - h / 2, 0, im.height - h), w, h, 0, 0, lonaDestino.width, lonaDestino.height)
}
/** Igual que enPantalla, pero con una parte exacta de la toma: [x0, y0, x1, y1] en fracción. */
export function enRecorte(lonaDestino, nombre, s, [x0, y0, x1, y1]) {
  const im = cuadro(nombre, s); lonaDestino.getContext('2d').drawImage(im, im.width * x0, im.height * y0, im.width * (x1 - x0), im.height * (y1 - y0), 0, 0, lonaDestino.width, lonaDestino.height)
}
let instante = 0 // el cuadro entero: las submuestras nunca mezclan dos cuadros de una toma
/** PRESENTADOR GRANDE: la toma a cuadro completo. segundo(t) dice qué parte de la toma va; zoom(t) acerca. */
export function presentadorGrande(nombre, segundo, zoom = () => 1) {
  return Object.assign(t => {
    const im = cuadro(nombre, segundo(instante)), z = zoom(t), k = Math.max(W / im.width, H / im.height) * z, w = W / k, h = H / k
    g.drawImage(im, clamp(im.width * .5 - w / 2, 0, im.width - w), clamp(im.height * .42 - h / 2, 0, im.height - h), w, h, ...CENTRO, W, H)
  }, { zoom })
}

// ── Letra: una idea por vez. Entra palabra por palabra.
export function letra(s, x, y, px, t, a, b, { peso = 700, col = '#fff', al = 'left', sombra = .55 } = {}) {
  if (t < a || t > b + .3) return
  g.save(); g.font = `${peso} ${px}px ${FUENTE}`; g.textAlign = 'left'; g.textBaseline = 'alphabetic'
  const pal = s.split(' '), esp = g.measureText(' ').width, an = pal.map(p => g.measureText(p).width), tot = an.reduce((p, q) => p + q, 0) + esp * (pal.length - 1)
  let X = al === 'left' ? x : al === 'center' ? x - tot / 2 : x - tot
  if (X < -W / 2 + 35 || X + tot > W / 2 - 35) { g.restore(); throw Error(`«${s}» se sale del cuadro`) }
  const sal = 1 - suave(t, b, b + .3)
  pal.forEach((p, i) => {
    const u = sale(t, a + i * .07, a + .5 + i * .07)
    g.save(); g.beginPath(); g.rect(X - 30, y - px * 1.05, an[i] + 60, px * 1.42); g.clip()
    g.globalAlpha = Math.min(1, u * 1.6) * sal; g.shadowColor = `rgba(2,2,11,${sombra})`; g.shadowBlur = px * .35; g.fillStyle = col
    g.fillText(p, X, y + (1 - u) * px * .85 - (1 - sal) * 10); g.restore(); X += an[i] + esp
  }); g.restore()
}
/** Oscurece un borde para que la letra se lea. lado: abajo, arriba o derecha. */
export function velo(al, lado = 'abajo') {
  if (al <= .003) return
  g.save(); g.globalAlpha = al
  const r = lado === 'abajo' ? g.createLinearGradient(0, H / 2, 0, H / 2 - 480) : lado === 'arriba' ? g.createLinearGradient(0, -H / 2, 0, -H / 2 + 410) : g.createLinearGradient(W / 2, 0, 20, 0)
  for (const [p, o] of [[0, .86], [.35, .62], [.7, .2], [1, 0]]) r.addColorStop(p, `rgba(2,2,11,${o})`)
  g.fillStyle = r; g.fillRect(...CENTRO, W, H); g.restore()
}
/** Rótulo de abajo con su velo: la forma habitual de nombrar lo que se ve. */
export function rotulo(s, t, a, b, px = 84, peso = 700) { velo(.75 * visible(t, a - .05, b)); letra(s, 0, H / 2 - 88, px, t, a, b, { al: 'center', peso }) }

// ── Montaje
const DURA = { haz: .66, destello: .4 }
/**
 * escenas: [{ desde, entra, dibujar }], ordenadas. `entra`: 'corte' (por defecto), 'haz' o 'destello'.
 * cargas: [[nombre, cuadros], …] tomas a cargar antes de empezar. funde: false si la pieza sigue en otra parte.
 */
export async function montar({ dur, escenas, cargas = [], crear, id = 'arte', calidad = 16, funde = true }) {
  try {
    await Promise.all([...cargas.map(([n, c]) => cargar(n, c)), ...[400, 600, 800].map(p => document.fonts.load(`${p} 80px ${FUENTE}`))])
    if (crear) await crear()
    const E = escenas.map((e, i) => ({ entra: 'corte', ...e, hasta: escenas[i + 1]?.desde ?? dur }))
    E.forEach(e => { if (e.hasta <= e.desde) throw Error('Escenas fuera de orden en ' + e.desde) })
    const movidos = E.flatMap(e => e.entra === 'haz' ? [[e.desde - DURA.haz, e.desde, 4]] : [])
    const blanco = a => { if (a > 0) { g.fillStyle = `rgba(236,228,255,${a})`; g.fillRect(...CENTRO, W, H) } }
    const componer = (t, op) => {
      let i = E.length - 1; while (i && t < E[i].desde) i--
      const e = E[i], s = E[i + 1]
      e.dibujar(t, op)
      if (s?.entra === 'haz' && t > s.desde - DURA.haz) haz(suave(t, s.desde - DURA.haz, s.desde), () => s.dibujar(t, op))
      if (s?.entra === 'destello') { const f = entra(t, s.desde - DURA.destello, s.desde); if (f > 0) { destello(0, 0, f); blanco(f * f) } }
      if (e.entra === 'destello') blanco(1 - sale(t, e.desde, e.desde + .47))
      if (!s && funde) { const f = suave(t, dur - .55, dur - .08); if (f > 0) { g.fillStyle = `rgba(2,2,11,${f})`; g.fillRect(...CENTRO, W, H) } }
    }
    const suma = lona(W, H), sx = suma.getContext('2d')
    window.pintar = (t, n = calidad) => {
      t = instante = clamp(t, 0, dur - .001)
      const base = () => { g.setTransform(1, 0, 0, 1, W / 2, H / 2); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.fillStyle = '#02020b'; g.fillRect(...CENTRO, W, H) }
      const m = n > 4 && movidos.find(([a, b]) => t >= a - .03 && t < b), M = m ? m[2] : 1
      if (M === 1) { base(); componer(t, { n }); return }
      const k = Math.max(1, Math.round(n / M))
      for (let i = 0; i < M; i++) { base(); componer(t + ((i + .5) / M - .5) * .5 / FPS, { n: k, base: i * k, total: n, obturador: 0 }); sx.globalAlpha = 1 / (i + 1); sx.drawImage(g.canvas, 0, 0) }
      g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.drawImage(suma, 0, 0)
    }
    pintar(0, 2)
    // Si la página carga GSAP, la composición también se abre y se renderiza con HyperFrames.
    if (window.gsap) { const r = { t: 0 }, tl = gsap.timeline({ paused: true, onUpdate: () => pintar(r.t, 8) }); tl.fromTo(r, { t: 0 }, { t: dur, duration: dur, ease: 'none', immediateRender: false }, 0); (window.__timelines ||= {})[id] = tl }
    window.info = { cuadros: Math.round(dur * FPS) }; window.ready = true
  } catch (e) { window.fail = String(e.stack || e) }
}
