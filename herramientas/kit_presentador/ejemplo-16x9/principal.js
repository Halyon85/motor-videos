// Ejemplo de 12 s, sin gastar nada: consola → dato en 3D → hueco del presentador.
// Los tiempos van en segundos de la VOZ. Con tomas reales: retrato(rt, 'P1', t) en la consola y presentador('P2', zoom) a cuadro completo.
import { suave, plató, pared, capitulo, fondoTv, sinPresentador, hueco } from './kit/objetos.js'
import { lona, poner, rotulo, letra, montar } from './kit/fijo.js'
import { consola, VIDEO, RETRATO } from './kit/consola.js'
const tv = lona(...VIDEO), rt = lona(...RETRATO), INI = 0, FIN = 12, { v, a } = capitulo(INI)

// ── Consola: el video que se comenta a la izquierda, el presentador a la derecha. Entra quieta, sin zoom.
const sala = consola(tv, rt, { planos: [[0, 'entera'], [2, 'entera'], [3.2, 'presentador'], [4, 'presentador']] })
function comenta(t, op) {
  const x = fondoTv(tv); x.fillStyle = '#fff'; x.font = '800 120px "Plus Jakarta Sans"'; x.textAlign = 'center'; x.fillText('Tu video acá', 960, 540); x.textAlign = 'left'
  sinPresentador(rt); poner(sala(t, op)); rotulo('Un rótulo corto', t, .6, 3.4)
}

// ── Un dato contado en 3D: 184 luces, se prenden 15. Cámara: [t, x, y, z, miraX, miraY, miraZ, lente, desenfoque]
let grilla
function crearGrilla() {
  const s = plató({ aroEn: [0, 2, -9] }), p = pared({ cols: 23, filas: 8, nace: 4.1, eventos: [{ t: 5.6, n: 15, dur: .5 }] }); s.e.add(p)
  return s.filmar([[4, -2.5, 2.4, 11, 0, 2.3, 0, 34, .02], [8, 1.5, 2.6, 10, 0, 2.3, 0, 34, .02]], x => p.mover(x))
}
function dato(t, op) { poner(grilla(t, op)); letra('15 de 184', 0, 430, 96, t, 6, 7.8, { al: 'center', peso: 800 }) }

montar({ dur: FIN - INI, crear() { grilla = crearGrilla() }, escenas: [
  { desde: a(0), dibujar: v(comenta) },
  { desde: a(4), entra: 'haz', dibujar: v(dato) },
  { desde: a(8), entra: 'destello', dibujar: v(hueco('P1', 'El presentador a cámara', 8, 12)) },
] })
