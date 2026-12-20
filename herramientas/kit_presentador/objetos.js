// Objetos y ayudas para las escenas de datos: se usan tal cual o como molde para inventar la escena de cada dato.
// El video tiene que traer cuadros.json (cuántos cuadros tiene cada toma) y tomas.json (dónde arranca cada toma del presentador
// en la voz). Los dos los escribe `python3 herramientas/presentador.py <carpeta> integrar`.
import { THREE, clamp, lerp, tramo, suave, sale, entra, pulso, azar, rodar, recorrido, color } from './motor.js'
import { aro, pantalla, cristal, piso, motas, metal, laca, luz, luces, textura, forma, RoundedBoxGeometry, VIOLETA, LILA, HIELO, CORAL, TINTA } from './piezas.js'
import { escenaNueva, camaraNueva } from './consola.js'
import { lona, cuadro, presentadorGrande, enPantalla, velo, letra } from './fijo.js'
import { g as g2d, FUENTE, ACENTO } from './dibujo2d.js'
export const AV = FUENTE
const leer = async f => { const r = await fetch(f); return r.ok ? r.json() : {} }
const cuadros = await leer('cuadros.json')
export const toma = n => { if (!cuadros[n]) throw Error('Sin cuadros: ' + n); return [n, cuadros[n]] }
// Segundo de cada toma del presentador: la voz original menos el arranque de la toma, más su silencio inicial.
const INI = await leer('tomas.json')
export const enToma = (n, voz) => { const [ini, pre] = INI[n.replace(/c$/, '')]; return voz - ini + pre }

/** Escenario: piso, polvo, aro de fondo y tres luces. */
export function plató({ niebla = .035, R = 6.9, aroEn = [0, 1.6, -7.5], brilloAro = .8, piso: p = [60, .6, .015], polvo = 60 } = {}) {
  const e = escenaNueva(niebla), cam = camaraNueva(), foco = new THREE.Vector3(), suelo = piso(...p), loop = aro(R, .5, .6)
  loop.position.set(...aroEn); e.add(suelo, loop, motas(polvo, [20, 7, 6], 9, 1.2, 7))
  for (const [x, y, z, col, f] of [[-5, 4.4, 4, VIOLETA, 34], [5, 4.6, 3.6, 0x9fb4ff, 24], [0, 3.6, -3, VIOLETA, 24]]) { const l = new THREE.PointLight(col, f, 16); l.position.set(x, y, z); e.add(l) }
  const u = loop.userData
  return { e, cam, foco, loop,
    filmar(puntos, mover, extra = {}) {
      const ruta = recorrido(puntos, cam, foco)
      return (t, op) => rodar(e, x => { suelo.userData.mover(); loop.rotation.z = x * .03; u.l1.uniforms.p.value = x * .06; u.l1.uniforms.f.value = brilloAro; mover(x); return ruta(x) }, t, { ...op, brillo: .4, vineta: .5, ...extra })
    } }
}
export const malla = (geo, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); return m }
export const caja = (w, h, p, r, mat) => new THREE.Mesh(new RoundedBoxGeometry(w, h, p, 5, r), mat)
export const brillo = (c = 0xffffff, f = 1) => new THREE.MeshBasicMaterial({ color: color(c, f) })
/** Mesa mate: sin el punto quemado de las luces. */
export const mesada = (c = 0x1a1338) => new THREE.MeshStandardMaterial({ color: c, roughness: .62, metalness: .2, envMap: luces, envMapIntensity: .5 })
/** Superficie dibujada: la función pinta en un lienzo y el mapa se actualiza solo. */
export function dibujo(w, h, px, pintar, { transparente = true, r = 0 } = {}) {
  const c = lona(Math.round(w * px), Math.round(h * px)), x = c.getContext('2d'), m = textura(c), mat = new THREE.MeshBasicMaterial({ map: m, transparent: transparente, depthWrite: !transparente })
  let geo = new THREE.PlaneGeometry(w, h)
  if (r) { geo = new THREE.ShapeGeometry(forma(w, h, r), 12); const p = geo.attributes.position, uv = geo.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / w + .5, p.getY(i) / h + .5) }
  const o = new THREE.Mesh(geo, mat)
  o.refrescar = (...a) => { x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); x.scale(px, px); pintar(x, ...a); m.needsUpdate = true }
  return o
}
export const texto = (s, w, h, alto, { peso = 700, col = '#fff', al = 'center', fuente = AV } = {}) => { const o = dibujo(w, h, 220, x => { x.font = `${peso} ${alto}px ${fuente}`; x.textAlign = al; x.textBaseline = 'middle'; x.fillStyle = col; String(s).split('\n').forEach((l, i, a) => x.fillText(l, al === 'center' ? w / 2 : .06, h / 2 + (i - (a.length - 1) / 2) * alto * 1.22)) }); o.userData.sinReflejo = true; o.refrescar(); return o }
/** Losa de vidrio del color de acento. */
export const losa = (w, h, d = .07, col = VIOLETA) => malla(new THREE.ExtrudeGeometry(forma(w, h, Math.min(.2, h * .2)), { depth: d, bevelEnabled: true, bevelThickness: .018, bevelSize: .018, bevelSegments: 5, curveSegments: 20 }), new THREE.MeshPhysicalMaterial({ color: col, roughness: .16, metalness: .05, envMap: luces, envMapIntensity: .9, clearcoat: 1, clearcoatRoughness: .04, emissive: col, emissiveIntensity: .3 }))

// ── Dado con caras de verdad. El 1 y el 4 en rojo.
const PUNTOS = { 1: [[0, 0]], 2: [[-1, -1], [1, 1]], 3: [[-1, -1], [0, 0], [1, 1]], 4: [[-1, -1], [1, -1], [-1, 1], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]], 6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]] }
let carasDado
export function dado(lado = 1) {
  carasDado ||= [3, 4, 1, 6, 2, 5].map(n => { // orden de caras de la caja: +x −x +y −y +z −z
    const c = lona(256, 256), x = c.getContext('2d'); x.fillStyle = '#f4f1ff'; x.fillRect(0, 0, 256, 256)
    for (const [a, b] of PUNTOS[n]) { const X = 128 + a * 62, Y = 128 + b * 62, R = n === 1 ? 38 : 25, g = x.createRadialGradient(X, Y - 5, 2, X, Y, R); const rojo = n === 1 || n === 4; g.addColorStop(0, rojo ? '#b0102a' : '#0a0714'); g.addColorStop(.85, rojo ? '#e02645' : '#1c1630'); g.addColorStop(1, rojo ? '#ff8a96' : '#5b5178'); x.fillStyle = g; x.beginPath(); x.arc(X, Y, R, 0, 7); x.fill() }
    return new THREE.MeshPhysicalMaterial({ map: textura(c), roughness: .3, clearcoat: .8, clearcoatRoughness: .12, envMap: luces, envMapIntensity: .5 })
  })
  return new THREE.Mesh(new RoundedBoxGeometry(lado, lado, lado, 6, lado * .13), carasDado)
}
const E = (x, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, 0, z))
export const ARRIBA = { 1: E(0, 0), 6: E(Math.PI, 0), 2: E(-Math.PI / 2, 0), 5: E(Math.PI / 2, 0), 3: E(0, Math.PI / 2), 4: E(0, -Math.PI / 2) }
const EJE_Y = new THREE.Vector3(0, 1, 0), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), eu = new THREE.Euler()
/** Deja la cara n arriba, girada `rumbo`, con `vueltas` de tumbo que se apagan con u de 1 a 0. */
export function posar(d, n, rumbo = 0, u = 0, vueltas = [9, 5, 7]) { qa.setFromAxisAngle(EJE_Y, rumbo).multiply(ARRIBA[n]); if (u) { qb.setFromEuler(eu.set(vueltas[0] * u, vueltas[1] * u, vueltas[2] * u)); qa.premultiply(qb) } d.quaternion.copy(qa) }

/** Teléfono con pantalla dibujada. */
export function telefono(pintar, col = 0xd9641e) {
  const g = new THREE.Group(), cara = dibujo(1.1, 2.3, 300, pintar, { transparente: false, r: .13 }); cara.position.z = .072
  g.add(caja(1.2, 2.4, .13, .06, new THREE.MeshStandardMaterial({ color: col, metalness: .75, roughness: .3, envMap: luces, envMapIntensity: 1.6 })), malla(new THREE.ShapeGeometry(forma(1.14, 2.34, .14), 12), brillo(0x05040c), 0, 0, .0665), cara); g.cara = cara; return g
}
/** Lapicera: la punta queda en el origen. */
export function lapicera() {
  const p = (r, y) => new THREE.Vector2(r, y), g = new THREE.Group(), torno = (a, m) => malla(new THREE.LatheGeometry(a.map(q => p(...q)), 64), m)
  g.add(torno([[0, 0], [.012, .012], [.05, .2], [.075, .3]], metal(0xcfc8ee, .18)), torno([[.075, .3], [.1, .42], [.112, .7], [.112, 2.15], [.1, 2.3], [.06, 2.36], [0, 2.37]], laca()), torno([[.114, .72], [.119, .73], [.119, .78], [.114, .79]], brillo(HIELO, 1.6)), torno([[.114, 1.72], [.12, 1.73], [.12, 1.77], [.114, 1.78]], metal(0xcfc8ee, .2)))
  g.children[1].material.color.set(0x3b1aa0); g.rotation.set(.35, 0, -.5); return g
}

/** Pared de luces, una por palabra. eventos: [{ t, n, dur }] prende hasta n; baja(x) de 0 a 1 la atenúa. */
export function pared({ cols, filas, paso = .44, y = 2.35, seed = 4, eventos, baja = () => 0, nace, tinte = HIELO, curva = .022 }) {
  const N = cols * filas, g = new THREE.Group(), o = new THREE.Object3D(), k = paso / .44, r = azar(seed)
  const cuerpo = new THREE.InstancedMesh(new RoundedBoxGeometry(.38 * k, .38 * k, .16, 3, .045), metal(0x4a4470, .3), N), cara = new THREE.InstancedMesh(new THREE.ShapeGeometry(forma(.3 * k, .3 * k, .05), 5), new THREE.MeshBasicMaterial(), N)
  const orden = Array.from({ length: N }, (_, i) => [r(), i]).sort((a, b) => a[0] - b[0]), puesto = []; orden.forEach(([, i], q) => puesto[i] = q)
  cuerpo.frustumCulled = cara.frustumCulled = false; g.add(cuerpo, cara)
  const apagada = color(0x2a1c5c, .55), viva = color(tinte, 1.25), tmp = new THREE.Color()
  for (let i = 0; i < N; i++) cara.setColorAt(i, apagada)
  g.prendidas = x => { let n = 0; for (const v of eventos) if (x >= v.t) { const d = v.dur ?? .5; n = v.n - Math.round((v.n - n) * (1 - tramo(x, v.t, v.t + d))) } return n }
  g.mover = x => {
    for (let i = 0; i < N; i++) {
      const c = i % cols - (cols - 1) / 2, f = (filas - 1) / 2 - Math.floor(i / cols), q = puesto[i], s = sale(x, nace + Math.abs(c) * .03 + (filas / 2 - f) * .03, nace + .7 + Math.abs(c) * .03 + (filas / 2 - f) * .03)
      let cuando = 1e9, antes = 0; for (const v of eventos) { if (q < v.n) { cuando = v.t + (v.dur ?? .5) * (q - antes) / Math.max(1, v.n - antes); break } antes = v.n }
      const on = suave(x, cuando, cuando + .16), golpe = pulso(x, cuando, .22)
      // Mientras todo está apagado, un barrido lento recorre la pared.
      const barrido = .5 * Math.exp(-Math.pow((c / cols * 2 - Math.sin(x * 1.3) * 1.1) * 4, 2)) * (1 - on)
      o.position.set(c * paso, y + f * paso + (1 - s) * -.8, c * c * paso * paso * curva + golpe * .12); o.rotation.y = -2 * c * paso * curva; o.scale.setScalar(Math.max(.0001, s)); o.updateMatrix(); cuerpo.setMatrixAt(i, o.matrix)
      o.translateZ(.0815); o.updateMatrix(); cara.setMatrixAt(i, o.matrix)
      tmp.copy(apagada).multiplyScalar(1 + barrido * 6).lerp(viva, on * (1 - .93 * baja(x))).multiplyScalar(1 + golpe * 1.6); cara.setColorAt(i, tmp)
    }
    cuerpo.instanceMatrix.needsUpdate = cara.instanceMatrix.needsUpdate = cara.instanceColor.needsUpdate = true
  }
  g.N = N; return g
}

/** Para escribir las escenas en segundos de la voz: off = voz − montaje. */
export function capitulo(off) {
  const v = f => Object.assign((t, op, cam) => f(t + off, op, cam), f.ancho ? { ancho: f.ancho, zoom: t => f.zoom(t + off) } : {})
  const presentador = (n, zoom = () => 1) => { const m = presentadorGrande(n, L => enToma(n, L + off), zoom); return Object.assign((t, op) => m(t + off, op), { zoom: t => zoom(t + off) }) }
  return { v, presentador, a: x => x - off }
}
/** Video real a cuadro completo. rect: parte de la toma, 16:9 en píxeles. */
export function pleno(nombre, segundo, rect = () => [0, 0, 1, 1]) {
  return t => { const im = cuadro(nombre, segundo(t)), [x0, y0, x1, y1] = rect(t); g2d.drawImage(im, im.width * x0, im.height * y0, im.width * (x1 - x0), im.height * (y1 - y0), -g2d.canvas.width / 2, -g2d.canvas.height / 2, g2d.canvas.width, g2d.canvas.height) }
}
/** Una escena 3D dentro de la pantalla de la consola. */
export const enTv = (tv, escena, t, n = 6) => tv.getContext('2d').drawImage(escena(t, { n }), 0, 0)
export const retrato = (rt, n, t, cx = .515) => enPantalla(rt, n, enToma(n, t), cx)
/** Mientras no hay toma del presentador: una silueta neutra en su pantalla, con el aviso de qué falta. */
export function sinPresentador(rt, que = 'Acá va tu presentador') {
  const x = rt.getContext('2d'), w = rt.width, h = rt.height, f = x.createLinearGradient(0, 0, 0, h); f.addColorStop(0, '#1a1240'); f.addColorStop(1, '#06040f'); x.fillStyle = f; x.fillRect(0, 0, w, h)
  x.fillStyle = '#2c2360'; x.beginPath(); x.arc(w / 2, h * .36, w * .17, 0, 7); x.fill(); x.beginPath(); x.ellipse(w / 2, h * .9, w * .42, h * .3, 0, Math.PI, 0); x.fill()
  x.fillStyle = '#c9bbff'; x.font = `600 ${w * .07}px ${AV}`; x.textAlign = 'center'; x.fillText(que, w / 2, h * .62); x.textAlign = 'left'
}
export const fondoTv = tv => { const x = tv.getContext('2d'), f = x.createRadialGradient(960, 480, 100, 960, 540, 1250); f.addColorStop(0, '#1b1145'); f.addColorStop(1, '#05030f'); x.globalAlpha = 1; x.fillStyle = f; x.fillRect(0, 0, 1920, 1080); return x }

/** Hilos de señal que viajan hacia el aro y salen trenzados. Cada hilo: { tipo, col, y, z, t0 }. */
export function trenza(c, hilos, { ruido = () => 0, frente = null, anillo = -.4, objetivo = null, panel = null, puntos }) {
  const s = plató({ niebla: .04, aroEn: [0, 1.6, -9], R: 7.4, brilloAro: .45 }), { e } = s, Y = 2.15, o = new THREE.Object3D(), tmp = new THREE.Color()
  const loop = aro(1.12, .3, .42); loop.position.set(anillo, Y, 0); loop.rotation.y = 1.02; e.add(loop)
  const pie = caja(.5, .9, .5, .06, metal(0x1a1632, .36)); pie.position.set(anillo, .3, 0); e.add(pie)
  const nucleo = new THREE.PointLight(0xcbb6ff, 0, 5); nucleo.position.set(anillo + .5, Y, .8); e.add(nucleo)
  const N = 150, GEO = { cuadro: () => new RoundedBoxGeometry(.2, .145, .025, 3, .02), onda: () => new RoundedBoxGeometry(.03, 1, .03, 2, .012), letra: () => new RoundedBoxGeometry(1, .05, .03, 2, .015) }
  const H = hilos.map((h, k) => { const m = new THREE.InstancedMesh(GEO[h.tipo](), new THREE.MeshBasicMaterial(), N), r = azar(31 + k); m.frustumCulled = false; e.add(m); for (let i = 0; i < N; i++) m.setColorAt(i, tmp.set(1, 1, 1)); return { ...h, m, col: color(h.col), r: Array.from({ length: N }, () => [r(), r(), r(), r()]) } })
  if (objetivo) e.add(objetivo); if (panel) e.add(panel)
  const L = 15, mover = x => {
    const salta = pulso(x, c.cruza, .5); loop.rotation.z = x * .25; loop.userData.l1.uniforms.f.value = loop.userData.l2.uniforms.f.value = .35 + .75 * suave(x, c.cruza - .5, c.cruza) + salta * 1.4; loop.userData.l1.uniforms.p.value = loop.userData.l2.uniforms.p.value = x * .2; nucleo.intensity = 10 * suave(x, c.cruza - .2, c.cruza + .2) + 22 * salta
    H.forEach((h, k) => {
      const q = ruido(x, k), punta = frente ? frente(x, k) : x < c.cruza ? lerp(-L / 2, anillo, suave(x, h.t0, c.cruza)) : lerp(anillo, h.tope ?? L / 2 + 1, suave(x, c.cruza, c.sale))
      for (let i = 0; i < N; i++) {
        const [a, b, d, f] = h.r[i], X = ((i / N * L + x * .95) % L) - L / 2, sep = suave(anillo - X, .5, 4.4), an = X * 1.75 + k * Math.PI * 2 / hilos.length - x * .6, R = .2 + .05 * (hilos.length - 2)
        const roto = q * suave(X, anillo - 3.6, anillo + 2.2)
        o.position.set(X, Y + h.y * sep + (1 - sep) * R * Math.sin(an) + roto * (a - .5) * 4.2, (h.z || 0) * sep + (1 - sep) * R * Math.cos(an) + roto * (b - .5) * 3.4)
        o.rotation.set(roto * a * 5, h.tipo === 'cuadro' ? .12 * Math.sin(i) + roto * b * 5 : 0, h.tipo === 'letra' ? 0 : (1 - sep) * .5 * Math.cos(an) + roto * d * 5)
        const vive = Math.max(.0001, suave(punta - X, 0, .5) * suave(X, -L / 2, -L / 2 + .8) * (1 - suave(X, L / 2 - .8, L / 2)) * (1 - roto * .35)), w = Math.abs(Math.sin(i * .53) * .6 + Math.sin(i * 1.31 + 1) * .4)
        if (h.tipo === 'onda') o.scale.set(vive, vive * (.06 + .62 * w * (.45 + .55 * sep)), vive); else if (h.tipo === 'letra') o.scale.set(vive * (.07 + .2 * d), vive, vive); else o.scale.setScalar(vive)
        o.updateMatrix(); h.m.setMatrixAt(i, o.matrix); h.m.setColorAt(i, tmp.copy(h.col).multiplyScalar((.55 + .75 * f) * (1 + .8 * Math.exp(-Math.pow((X - punta) * 1.6, 2))) * (1 - .55 * roto)))
      }
      h.m.instanceMatrix.needsUpdate = h.m.instanceColor.needsUpdate = true
    })
    c.extra?.(x)
  }
  return s.filmar(puntos, mover, { brillo: .5 })
}

/** Un ojo con algo reflejado. grande(t): tamaño del reflejo; abre(t): párpados; mas(escena): suma piezas y devuelve su movimiento. */
export function crearOjo(palabra, grande, puntos, abre, mas, parpadea = 1e9) {
  const s = plató({ aroEn: [0, 2, -8], R: 6.4 }), Y = 2.0, plano = (R, th) => { const q = new THREE.SphereGeometry(R, 96, 64, 0, Math.PI * 2, 0, th).rotateX(Math.PI / 2), p = q.attributes.position, uv = q.attributes.uv, k = R * Math.sin(th) * 2; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / k + .5, p.getY(i) / k + .5); return q }
  const iris = lona(1400, 1400), x = iris.getContext('2d'), r = azar(9); { const f = x.createRadialGradient(700, 700, 180, 700, 700, 690); f.addColorStop(0, '#1a0a4a'); f.addColorStop(.35, '#6b35e8'); f.addColorStop(.7, '#8f63ff'); f.addColorStop(.93, '#2b1280'); f.addColorStop(1, '#0c0530'); x.fillStyle = f; x.fillRect(0, 0, 1400, 1400); for (let i = 0; i < 900; i++) { const a = r() * 6.2832, d0 = 250 + r() * 130, d1 = 420 + r() * 240; x.strokeStyle = r() > .5 ? `rgba(206,180,255,${.1 + r() * .35})` : `rgba(20,6,70,${.12 + r() * .35})`; x.lineWidth = 1 + r() * 5; x.beginPath(); x.moveTo(700 + Math.cos(a) * d0, 700 + Math.sin(a) * d0); const b = a + (r() - .5) * .16; x.lineTo(700 + Math.cos(b) * d1, 700 + Math.sin(b) * d1); x.stroke() } x.fillStyle = '#030109'; x.beginPath(); x.arc(700, 700, 262, 0, 7); x.fill() }
  const ojo = new THREE.Group(), blanco = malla(new THREE.SphereGeometry(1.6, 96, 64), new THREE.MeshPhysicalMaterial({ color: 0xd9d0f2, roughness: .35, clearcoat: 1, clearcoatRoughness: .1, envMap: luces, envMapIntensity: .35 }))
  const ir = malla(plano(1.612, .56), new THREE.MeshBasicMaterial({ map: textura(iris) })), cor = malla(plano(1.66, .62), cristal(.9))
  const rc = lona(1100, 1100), rx = rc.getContext('2d'), rm = textura(rc), ref = malla(plano(1.64, .52), new THREE.MeshBasicMaterial({ map: rm, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }))
  ojo.add(blanco, ir, ref, cor); ojo.position.y = Y; s.e.add(ojo)
  const pm = metal(0x3a2a7a, .38), par = k => { const q = malla(new THREE.SphereGeometry(1.78, 96, 48, 0, Math.PI * 2, 0, Math.PI / 2), pm); q.material.side = THREE.DoubleSide; const l = malla(new THREE.TorusGeometry(1.78, .022, 12, 160), brillo(VIOLETA, 1.4)); l.rotation.x = Math.PI / 2; const gr = new THREE.Group(); gr.add(q, l); if (k < 0) gr.rotation.z = Math.PI; const w = new THREE.Group(); w.add(gr); w.position.y = Y; s.e.add(w); return w }, sup = par(1), inf = par(-1)
  const extra = mas?.(s.e), f = s.filmar(puntos, t => { extra?.(t); const a = abre(t) * (1 - Math.max(0, 1 - Math.abs(t - parpadea) / .12)); sup.rotation.x = lerp(.02, -.62, a); inf.rotation.x = lerp(-.02, .55, a); ojo.rotation.set(.03 * Math.sin(t * .9), .05 * Math.sin(t * .7), 0) }, { brillo: .42 })
  return (t, op) => { const k = grande(t); ref.visible = !!palabra; rx.clearRect(0, 0, 1100, 1100); rx.save(); rx.translate(550, 560); rx.fillStyle = 'rgba(150,175,255,.16)'; rx.beginPath(); rx.roundRect(-500 * Math.max(k, .12), -190 * Math.max(k, .12), 1000 * Math.max(k, .12), 380 * Math.max(k, .12), 40 * k); rx.fill(); rx.filter = k < .6 ? `blur(${(.6 - k) * 10}px)` : 'none'; rx.textAlign = 'center'; rx.textBaseline = 'middle'; rx.fillStyle = '#eef4ff'; rx.font = `700 ${330 * k}px ${AV}`; rx.fillText(palabra, 0, 12 * k); rx.restore(); rm.needsUpdate = true; return f(t, op) }
}

// ── Tramos que esperan un clip o una toma del presentador. Se ven a propósito como un hueco.
const g2 = () => g2d
export const huecos = []
export function hueco(id, que, ini, fin) {
  huecos.push({ id, que, ini, fin })
  return t => {
    const g = g2(), f = g.createLinearGradient(0, -540, 0, 540); f.addColorStop(0, '#0b0820'); f.addColorStop(1, '#03020c'); g.fillStyle = f; g.fillRect(-960, -540, 1920, 1080)
    g.strokeStyle = ACENTO; g.lineWidth = 3; g.setLineDash([22, 16]); g.lineDashOffset = -t * 30; g.strokeRect(-820, -420, 1640, 840); g.setLineDash([])
    g.textAlign = 'center'; g.fillStyle = '#fff'; g.font = `700 150px ${AV}`; g.fillText(id, 0, -30); g.font = `600 50px ${AV}`; g.fillStyle = '#c9bbff'; g.fillText(que, 0, 70)
    g.font = `500 36px ${AV}`; g.fillStyle = '#8f83bd'; g.fillText((id[0] === 'C' ? 'Falta el clip' : 'Falta la toma del presentador') + ' · ' + (fin - ini).toFixed(1).replace('.', ',') + ' s', 0, 140); g.textAlign = 'left'
  }
}
export { THREE, clamp, lerp, tramo, suave, sale, entra, pulso, azar, rodar, recorrido, color, aro, pantalla, cristal, piso, motas, metal, laca, luz, luces, textura, forma, RoundedBoxGeometry, VIOLETA, LILA, HIELO, CORAL, TINTA }
