// Motor de imagen. Cada cuadro es el promedio de varias tomas del mismo instante:
// de ahí salen el desenfoque de movimiento, la profundidad de campo, los bordes limpios y las sombras suaves.
import * as THREE from 'three'
// Formato: lo fija index.html con `FORMATO = [ancho, alto]` antes de cargar el kit (por defecto 16:9).
export const [W, H] = globalThis.FORMATO || [1920, 1080]
export const FPS = 24

export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v))
export const lerp = (a, b, u) => a + (b - a) * u
export const tramo = (t, a, b) => clamp((t - a) / (b - a))
export const suave = (t, a, b) => { const u = tramo(t, a, b); return u * u * u * (u * (u * 6 - 15) + 10) }
export const sale = (t, a, b) => 1 - Math.pow(1 - tramo(t, a, b), 4)
export const entra = (t, a, b) => Math.pow(tramo(t, a, b), 3)
export const pulso = (t, a, cae = .3) => t < a ? 0 : Math.exp(-(t - a) / cae)
export function azar(seed) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6D2B79F5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b) } return r }

export const lienzo = document.createElement('canvas')
export const renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' })
renderer.setPixelRatio(1)
renderer.setSize(W, H, false)
renderer.toneMapping = THREE.NoToneMapping
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFShadowMap

const opciones = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }
const toma = new THREE.WebGLRenderTarget(W, H, { ...opciones, depthBuffer: true, samples: 4 })
const suma = new THREE.WebGLRenderTarget(W, H, { ...opciones, type: THREE.FloatType })
const niveles = []
for (let i = 1; i <= 7; i++) niveles.push([0, 1].map(() => new THREE.WebGLRenderTarget(Math.max(4, W >> i), Math.max(4, H >> i), opciones)))

const tri = new THREE.Mesh(new THREE.PlaneGeometry(2, 2))
tri.frustumCulled = false
const escenaTri = new THREE.Scene(); escenaTri.add(tri)
const camTri = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)
const vert = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}'
const pase = (fragmentShader, uniforms, extra = {}) => new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: 'varying vec2 v;' + fragmentShader, uniforms, depthTest: false, depthWrite: false, ...extra })
function correr(mat, destino) { tri.material = mat; renderer.setRenderTarget(destino); renderer.render(escenaTri, camTri) }

const mSuma = pase('uniform sampler2D a;uniform float p;void main(){gl_FragColor=vec4(min(texture2D(a,v).rgb,vec3(40.))*p,1.);}',
  { a: { value: null }, p: { value: 1 } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, transparent: true })
// Solo lo que supera el blanco de una pantalla genera resplandor: el video real no se lava.
const mBrillo = pase(`uniform sampler2D a;uniform vec2 px;void main(){vec3 c=vec3(0.);
 for(int i=0;i<4;i++){vec2 o=vec2(float(i&1)-.5,float(i>>1)-.5)*px;c+=texture2D(a,v+o).rgb*.25;}
 float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(.95,1.7,l),1.);}`, { a: { value: null }, px: { value: new THREE.Vector2() } })
const mBaja = pase(`uniform sampler2D a;uniform vec2 px;void main(){vec3 c=texture2D(a,v).rgb*4.;
 c+=texture2D(a,v+px).rgb+texture2D(a,v-px).rgb+texture2D(a,v+vec2(px.x,-px.y)).rgb+texture2D(a,v+vec2(-px.x,px.y)).rgb;gl_FragColor=vec4(c/8.,1.);}`, { a: { value: null }, px: { value: new THREE.Vector2() } })
const mSube = pase(`uniform sampler2D a,b;uniform vec2 px;uniform float m;void main(){vec3 c=vec3(0.);
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){float w=(x==0?2.:1.)*(y==0?2.:1.);c+=texture2D(a,v+vec2(x,y)*px).rgb*w;}
 gl_FragColor=vec4(texture2D(b,v).rgb+c/16.*m,1.);}`, { a: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, m: { value: 1 } })
// Identidad hasta 0,8 y hombro suave arriba: los colores del presentador y de los videos quedan como son.
const mFinal = pase(`uniform sampler2D a,b;uniform float f,vin,s;
 vec3 hombro(vec3 c){vec3 d=max(c-.8,0.);return min(c,.8)+.2*(1.-exp(-d/.2));}
 vec3 srgb(vec3 c){return mix(12.92*c,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));}
 float n(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
 void main(){vec3 c=texture2D(a,v).rgb+texture2D(b,v).rgb*f;
 float mx=max(c.r,max(c.g,c.b));c=mix(c,vec3(mx),smoothstep(1.4,9.,mx)*.72);
 vec2 q=(v-.5)*vec2(1.,.8);c*=1.-vin*smoothstep(.16,.62,dot(q,q)*2.);
 c=srgb(hombro(c));c+=(n(gl_FragCoord.xy+s)-.5)/255.;gl_FragColor=vec4(c,1.);}`,
  { a: { value: null }, b: { value: null }, f: { value: .3 }, vin: { value: .5 }, s: { value: 0 } })

const eje = new THREE.Vector3(), alto = new THREE.Vector3()
/** poner(t) ubica todo y devuelve {cam, foco, apertura}. */
export function rodar(escena, poner, t, { n = 16, base = 0, total = n, obturador = .5, brillo = .3, vineta = .45 } = {}) {
  renderer.autoClear = true
  renderer.setRenderTarget(suma); renderer.setClearColor(0, 1); renderer.clear()
  for (let i = 0; i < n; i++) {
    const j = base + i + 1
    const dt = total > 1 ? ((j - .5) / total - .5) * obturador / FPS : 0
    const { cam, foco, apertura = 0 } = poner(t + dt, j)
    cam.updateMatrixWorld()
    const r = Math.sqrt(halton(j, 2)) * apertura, g = halton(j, 3) * Math.PI * 2
    eje.setFromMatrixColumn(cam.matrixWorld, 0); alto.setFromMatrixColumn(cam.matrixWorld, 1)
    const p = cam.position.clone()
    if (apertura && n > 1) { cam.position.addScaledVector(eje, Math.cos(g) * r).addScaledVector(alto, Math.sin(g) * r); cam.lookAt(foco) }
    cam.setViewOffset(W, H, n > 1 ? halton(j, 5) - .5 : 0, n > 1 ? halton(j, 7) - .5 : 0, W, H)
    cam.updateMatrixWorld()
    renderer.setRenderTarget(toma); renderer.clear(); renderer.render(escena, cam)
    cam.position.copy(p)
    renderer.autoClear = false
    mSuma.uniforms.a.value = toma.texture; mSuma.uniforms.p.value = 1 / n; correr(mSuma, suma)
    renderer.autoClear = true
  }
  let antes = suma
  for (let i = 0; i < niveles.length; i++) {
    const m = i ? mBaja : mBrillo
    m.uniforms.a.value = antes.texture; m.uniforms.px.value.set(1 / antes.width, 1 / antes.height)
    correr(m, niveles[i][0]); antes = niveles[i][0]
  }
  for (let i = niveles.length - 2; i >= 0; i--) {
    mSube.uniforms.a.value = antes.texture; mSube.uniforms.b.value = niveles[i][0].texture
    mSube.uniforms.px.value.set(1 / antes.width, 1 / antes.height); mSube.uniforms.m.value = .92
    correr(mSube, niveles[i][1]); antes = niveles[i][1]
  }
  mFinal.uniforms.a.value = suma.texture; mFinal.uniforms.b.value = antes.texture
  mFinal.uniforms.f.value = brillo; mFinal.uniforms.vin.value = vineta; mFinal.uniforms.s.value = Math.floor(t * 24) % 61 * 5.588
  correr(mFinal, null)
  return lienzo
}

/** Recorrido de cámara por puntos: [t, x,y,z, miraX,miraY,miraZ, lente, apertura]. Frena suave en cada punto. */
export function recorrido(puntos, cam, foco) {
  return t => {
    let i = 0
    while (i < puntos.length - 2 && t > puntos[i + 1][0]) i++
    const a = puntos[i], b = puntos[i + 1], u = suave(t, a[0], b[0]), q = a.map((v, j) => lerp(v, b[j], u))
    cam.position.set(q[1], q[2], q[3]); foco.set(q[4], q[5], q[6])
    cam.position.x += Math.sin(t * .62) * .035; cam.position.y += Math.sin(t * .47 + 1) * .025
    cam.fov = q[7]; cam.lookAt(foco); cam.updateProjectionMatrix()
    return { cam, foco, apertura: q[8] }
  }
}

/** Estudio de luces propio: paneles largos violeta y hielo que dibujan los bordes del metal y del vidrio. */
export function estudio(lista) {
  const sc = new THREE.Scene()
  sc.background = new THREE.Color(0x030208)
  for (const [x, y, z, w, h, col, f] of lista) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(f), side: THREE.DoubleSide }))
    m.position.set(x, y, z); m.lookAt(0, 0, 0); sc.add(m)
  }
  const gen = new THREE.PMREMGenerator(renderer), rt = gen.fromScene(sc, .012)
  return rt.texture
}
export const color = (hex, f = 1) => new THREE.Color(hex).multiplyScalar(f)
export { THREE }
