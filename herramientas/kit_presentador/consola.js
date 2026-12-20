// La consola (16:9): a la izquierda el video que se comenta, a la derecha el presentador en su propia pantalla vertical.
import { THREE, W, H, clamp, lerp, suave, pulso, azar, rodar, recorrido, color } from './motor.js'
import { aro, pantalla, piso, motas, metal, laca, luz, luces, textura, RoundedBoxGeometry, VIOLETA, HIELO, TINTA } from './piezas.js'
export const escenaNueva = (niebla = .03) => { const e = new THREE.Scene(); e.background = color(TINTA); e.fog = new THREE.FogExp2(TINTA, niebla); e.environment = luces; e.environmentIntensity = .35; return e }
export const camaraNueva = () => new THREE.PerspectiveCamera(32, W / H, .05, 90)
// Medidas de las lonas que recibe: video 1920 × 1080, retrato del presentador 708 × 1080.
export const VIDEO = [1920, 1080], RETRATO = [708, 1080]
const PLANOS = {
  entera: t => [t, .9, 3.5, 11.9, .3, 2.2, 0, 32, .022],      // las dos pantallas y la mesa
  cerca: t => [t, .45, 3.25, 11.1, .3, 2.26, 0, 32, .022],    // lo mismo, un paso adelante
  presentador: t => [t, 2.55, 2.95, 7.2, 2.35, 2.62, .2, 32, .016],   // manda el presentador, el video queda al borde
}
/**
 * planos: recorrido de la cámara. Cada punto es [t, 'entera' | 'cerca' | 'presentador'] o [t, { x, y, dist, corre, desenfoque }],
 *   donde x, y son el lugar del video al que se mira (0 a 1) y dist la distancia (6,2 llena el cuadro; 3 es un detalle).
 * zonas: [[t, [x0, y0, x1, y1]], …] en fracción del video, desde arriba a la izquierda: lo que queda encendido mientras
 *   la cámara está cerca. `resalta`: [[desde, hasta], …]. `pausas`: golpes de la tecla de pausa. `apaga`: segundo final.
 */
export function consola(video, retrato, { planos, zonas = [], resalta = [], pausas = [], apaga = 1e9 }) {
  if (video.width !== VIDEO[0] || video.height !== VIDEO[1] || retrato.width !== RETRATO[0] || retrato.height !== RETRATO[1]) throw Error('Las lonas de la consola son de 1920 × 1080 y 708 × 1080')
  const e = escenaNueva(.028), cam = camaraNueva(), foco = new THREE.Vector3()
  const tv = textura(video), tm = textura(retrato)
  const A = pantalla(6.4, 3.6, tv, 18), B = pantalla(2.42, 3.6, tm, 12)
  A.position.set(-1.42, 2.62, 0); A.rotation.y = .05
  B.position.set(3.46, 2.62, .36); B.rotation.y = -.23
  e.add(A, B)
  // Mesa de mandos: teclas, dos perillas y la tecla de pausa.
  const mesa = new THREE.Group()
  const tapa = new THREE.Mesh(new RoundedBoxGeometry(9.5, .22, 1.35, 6, .09), metal(0x413b60, .3)); mesa.add(tapa)
  const hueco = new THREE.Mesh(new RoundedBoxGeometry(9.1, .04, .98, 4, .02), laca()); hueco.position.y = .105; mesa.add(hueco)
  const r = azar(12), teclas = [], geo = new RoundedBoxGeometry(.25, .13, .25, 4, .035)
  for (let f = 0; f < 3; f++) for (let c = 0; c < 22; c++) {
    if (c > 8 && c < 13) continue
    const on = r() > .84
    const m = new THREE.Mesh(geo, on ? new THREE.MeshStandardMaterial({ color: VIOLETA, emissive: r() > .3 ? VIOLETA : HIELO, emissiveIntensity: .85, roughness: .4 }) : metal(0x55507a, .34))
    m.position.set(-4.15 + c * .395, .165, -.3 + f * .3); mesa.add(m); teclas.push(m)
  }
  for (const x of [-.62, .62]) {
    const d = new THREE.Mesh(new THREE.CylinderGeometry(.2, .235, .17, 48), metal(0x3a3560, .24)); d.position.set(x, .2, 0); mesa.add(d)
    const l = new THREE.Mesh(new THREE.TorusGeometry(.275, .012, 10, 64), luz(12)); l.rotation.x = Math.PI / 2; l.position.set(x, .135, 0); mesa.add(l)
  }
  const pausa = new THREE.Mesh(new RoundedBoxGeometry(.5, .15, .4, 5, .05), metal(0x6a6494, .3)); pausa.position.set(0, .18, 0); mesa.add(pausa)
  const signo = new THREE.MeshBasicMaterial({ color: 0xffffff }); for (const x of [-.055, .055]) { const b = new THREE.Mesh(new RoundedBoxGeometry(.045, .012, .17, 3, .005), signo); b.position.set(x, .078, 0); pausa.add(b) }
  mesa.position.set(.3, .4, 1.25); mesa.rotation.x = .2; e.add(mesa)
  const pie = new THREE.Mesh(new RoundedBoxGeometry(8.6, .5, .7, 5, .08), metal(0x0f0d1c, .5)); pie.position.set(.3, .2, .5); e.add(pie)
  for (const x of [-2.6, .0, 3.3]) { const c = new THREE.Mesh(new RoundedBoxGeometry(.34, 1, .22, 4, .05), metal(0x15122a, .4)); c.position.set(x, .62, -.3); e.add(c) }
  const loop = aro(5.4, .5, .7); loop.position.set(.4, 3.1, -6.4); e.add(loop)
  const loop2 = aro(8.2, .3, .4); loop2.position.set(.4, 3.1, -11); e.add(loop2)
  const suelo = piso(60, .5, .013); e.add(suelo)
  e.add(motas(110, [24, 8, 10], 4, 1.6, 6))
  const p1 = new THREE.PointLight(VIOLETA, 46, 16); p1.position.set(-5.6, 5.2, -1.6); const p2 = new THREE.PointLight(0x8fb0ff, 16, 14); p2.position.set(6.2, 4.6, 2.4); const p3 = new THREE.PointLight(0xe0d6ff, 26, 12); p3.position.set(.2, 3.4, 4.6)
  e.add(p1, p2, p3)
  const giro = new THREE.Vector3(0, 1, 0), n = new THREE.Vector3(Math.sin(.05), 0, Math.cos(.05))
  const mirar = (t, { x = .5, y = .5, dist = 6.2, corre = 0, desenfoque = 0 }) => { const p = new THREE.Vector3((x - .5) * 6.4, (.5 - y) * 3.6, 0).applyAxisAngle(giro, .05).add(A.position), q = p.clone().addScaledVector(n, dist); return [t, q.x + corre, q.y, q.z, p.x, p.y, p.z, 32, desenfoque] }
  const puntos = planos.map(([t, p]) => { if (typeof p === 'string' && !PLANOS[p]) throw Error('Plano desconocido: ' + p); return typeof p === 'string' ? PLANOS[p](t) : mirar(t, p) })
  const ruta = recorrido(puntos, cam, foco)
  // Cuánto se ve la sala (1) o solo el video (0), para la viñeta y la luz de cada marco.
  const sala = t => { let i = 0; while (i < planos.length - 2 && t > planos[i + 1][0]) i++; const v = p => typeof p === 'string' ? 1 : 0; return lerp(v(planos[i][1]), v(planos[i + 1][1]), suave(t, planos[i][0], planos[i + 1][0])) }
  const rect = zonas.map(([t, [x0, y0, x1, y1]]) => [t, [x0, 1 - y1, x1, 1 - y0]])
  return (t, op) => {
    tv.needsUpdate = tm.needsUpdate = true
    const im = A.userData.imagen
    if (rect.length) { let i = 0; while (i < rect.length - 1 && t > rect[i + 1][0] - .3) i++; const a = rect[Math.max(0, i - 1)][1], b = rect[i], u = i ? suave(t, b[0] - .3, b[0] + .3) : 1; im.zona.value.set(...b[1].map((v, j) => lerp(a[j], v, u))) }
    im.foco.value = Math.max(0, ...resalta.map(([a, b]) => suave(t, a, a + .7) * (1 - suave(t, b - .6, b))))
    im.on.value = 1 - suave(t, apaga, apaga + .22)
    return rodar(e, x => {
      suelo.userData.mover()
      const s = sala(x), golpe = pausas.reduce((m, p) => Math.max(m, pulso(x, p, .5)), 0), brillo = pausas.reduce((m, p) => Math.max(m, pulso(x, p, 2.2)), 0)
      loop.rotation.z = x * .035; loop2.rotation.z = -x * .025
      loop.userData.l1.uniforms.f.value = .75; loop2.userData.l1.uniforms.f.value = .5
      for (const l of [loop, loop2]) l.userData.l1.uniforms.p.value = x * .07
      A.userData.linea.p.value = x * .09; B.userData.linea.p.value = .4 + x * .09
      B.userData.linea.f.value = .6 + .7 * s; A.userData.linea.f.value = 1.2 - .5 * s
      pausa.position.y = .18 - .05 * golpe; signo.color.setScalar(1.1 + 5 * brillo)
      return ruta(x)
    }, t, { ...op, brillo: .34, vineta: .5 * clamp(Math.max(sala(t), im.foco.value)) })
  }
}
