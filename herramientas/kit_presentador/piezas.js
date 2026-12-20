// Piezas comunes del escenario: el aro, los marcos, el piso y la luz. Todas comparten materiales.
// Los colores principales salen de paleta.js (lo escribe `kit.py nuevo` con el acento de marca.json).
import { THREE, estudio, color, azar } from './motor.js'
import { RoundedBoxGeometry } from './vendor/RoundedBoxGeometry.js'
import { Reflector } from './vendor/Reflector.js'
export { RoundedBoxGeometry }

const P = globalThis.PALETA || {}
export const VIOLETA = P.acento ?? 0x8a45ff, LILA = P.claro ?? 0xb794ff, HIELO = P.frio ?? 0xbfe6ff, CORAL = P.alerta ?? 0xff4a3d, TINTA = P.fondo ?? 0x02020b
export const luces = estudio([
  [0, 7, 2.5, 11, 1.6, 0xe4dcff, 10], [-7, 2.5, 2, 1, 6, VIOLETA, 8], [7, 2.5, 2, 1, 6, 0x6f8dff, 5],
  [0, 4.5, 8, 12, 1.1, 0xf2ecff, 5], [-3, -1.5, 8, 5, .25, 0x9d6bff, 3], [0, 4, -8, 12, 1, VIOLETA, 5],
])
export const metal = (c = 0x1b1830, r = .34) => new THREE.MeshStandardMaterial({ color: c, metalness: .92, roughness: r, envMap: luces, envMapIntensity: 1.5 })
export const laca = () => new THREE.MeshPhysicalMaterial({ color: 0x05040c, metalness: .2, roughness: .22, clearcoat: 1, clearcoatRoughness: .06, envMap: luces, envMapIntensity: .6 })

/** Luz que corre: tramos como los de los anillos de la intro y un destello que los recorre. */
export function luz(tramos = 12, c1 = VIOLETA, c2 = HIELO) {
  return new THREE.ShaderMaterial({
    uniforms: { a: { value: color(c1) }, b: { value: color(c2) }, n: { value: tramos }, g: { value: 0 }, f: { value: 1 }, p: { value: 0 } },
    vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec2 v;uniform vec3 a,b;uniform float n,g,f,p;
     void main(){float x=fract(v.x+g)*n,i=floor(x),u=fract(x);float on=smoothstep(.012,.03,u)*(1.-smoothstep(.93,.95,u));
     vec3 c=mod(i,3.)<.5?mix(a,b,.75):a;float d=fract(v.x-p);float cola=pow(1.-d,26.);
     gl_FragColor=vec4((c*(.14+1.25*on)+mix(b,vec3(1.),.5)*cola*2.4)*f,1.);}` })
}
/** Aro: cuerpo metálico torneado y dos líneas de luz. */
export function aro(R, ancho = .34, prof = .5) {
  const g = new THREE.Group()
  const p = (r, z) => new THREE.Vector2(r, z), b = .045
  const perfil = [p(R + b, -prof / 2), p(R + ancho - b, -prof / 2), p(R + ancho, -prof / 2 + b), p(R + ancho, prof / 2 - b), p(R + ancho - b, prof / 2), p(R + ancho * .62, prof / 2), p(R + ancho * .58, prof / 2 - .05), p(R + ancho * .36, prof / 2 - .05), p(R + ancho * .32, prof / 2), p(R + b, prof / 2), p(R, prof / 2 - b), p(R, -prof / 2 + b), p(R + b, -prof / 2)]
  const tornear = (pts, mat, n = 180) => { const geo = new THREE.LatheGeometry(pts, n).toNonIndexed(); geo.computeVertexNormals(); const m = new THREE.Mesh(geo, mat); m.rotation.x = Math.PI / 2; return m }
  const cuerpo = tornear(perfil, metal(0x6a6296, .25)); cuerpo.material.side = THREE.DoubleSide
  const l1 = luz(12), l2 = luz(36)
  const frente = tornear([p(R + ancho * .39, prof / 2 - .035), p(R + ancho * .55, prof / 2 - .035)], l1), dentro = tornear([p(R - .004, .05), p(R - .004, -.02)], l2)
  for (const m of [l1, l2]) m.side = THREE.DoubleSide
  g.add(cuerpo, frente, dentro)
  // Doce bloques mecanizados, uno por tramo de luz.
  const geo = new RoundedBoxGeometry(ancho * .5, .16, prof * .6, 3, .025), bl = new THREE.InstancedMesh(geo, metal(0x8a82b8, .24), 12), o = new THREE.Object3D()
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2 + .02; o.position.set(Math.cos(a) * (R + ancho - .04), Math.sin(a) * (R + ancho - .04), 0); o.rotation.z = a; o.updateMatrix(); bl.setMatrixAt(i, o.matrix) }
  g.add(bl)
  g.userData = { l1, l2 }
  return g
}
export function forma(w, h, r) {
  const s = new THREE.Shape(), x = w / 2, y = h / 2
  s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0); s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2)
  s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI); s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5)
  return s
}
/** Pantalla física: carcasa biselada, canal de luz, vidrio. */
export function pantalla(w, h, mapa, tramos = 16) {
  const g = new THREE.Group(), m = .2
  const s = forma(w + m * 2, h + m * 2, .2); s.holes.push(forma(w + .03, h + .03, .07))
  const caja = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .16, bevelEnabled: true, bevelThickness: .028, bevelSize: .028, bevelSegments: 5, curveSegments: 20 }), metal(0x4a4468, .27))
  caja.position.z = -.14
  const fondo = new THREE.Mesh(new RoundedBoxGeometry(w + .3, h + .3, .26, 5, .1), metal(0x121021, .45)); fondo.position.z = -.27
  const pts = forma(w + .235, h + .235, .13).getPoints(20).map(p => new THREE.Vector3(p.x, p.y, 0))
  const linea = luz(tramos), tubo = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.slice(0, -1), true, 'catmullrom', .02), 700, .0115, 10, true), linea)
  tubo.position.z = .052
  const imagen = new THREE.ShaderMaterial({
    uniforms: { mapa: { value: mapa }, zona: { value: new THREE.Vector4(0, 0, 1, 1) }, foco: { value: 0 }, on: { value: 1 }, uvr: { value: new THREE.Vector4(0, 0, 1, 1) }, dim: { value: new THREE.Vector2(w, h) } },
    vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec2 v;uniform sampler2D mapa;uniform vec4 zona,uvr;uniform float foco,on;uniform vec2 dim;
     float caja(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
     void main(){vec3 c=texture2D(mapa,uvr.xy+v*(uvr.zw-uvr.xy)).rgb;
     vec2 m=(zona.xy+zona.zw)*.5,b=(zona.zw-zona.xy)*.5;float d=caja((v-m)*dim,b*dim,.05);
     c*=mix(1.,mix(1.,.10,smoothstep(0.,.05,d)),foco);c*=on;gl_FragColor=vec4(c+vec3(.0018,.0014,.004),1.);}` })
  const plano = new THREE.Mesh(new THREE.PlaneGeometry(w, h), imagen)
  g.add(fondo, caja, plano, tubo)
  g.userData = { imagen: imagen.uniforms, linea: linea.uniforms }
  return g
}
/** Vidrio sin ruido: borde, dos reflejos de panel de estudio y nada más. */
export function cristal(f = 1) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { f: { value: f }, c: { value: color(0xcfc4ff) } },
    vertexShader: 'varying vec3 n,o;varying float y;void main(){n=normalize(normalMatrix*normal);vec4 q=modelViewMatrix*vec4(position,1.);o=normalize(-q.xyz);y=uv.y;gl_Position=projectionMatrix*q;}',
    fragmentShader: `varying vec3 n,o;varying float y;uniform float f;uniform vec3 c;
     float raya(float x,float a,float w){return smoothstep(w,w*.35,abs(x-a));}
     void main(){vec3 m=normalize(n);float v=clamp(dot(m,normalize(o)),0.,1.),r=pow(1.-v,2.6);
     float s=raya(m.x,-.60,.085)*.62+raya(m.x,-.42,.02)*.3+raya(m.x,.74,.045)*.36+smoothstep(.80,.98,m.y)*.35;
     gl_FragColor=vec4(c*(r*.42+s*.34)*f,1.);}` })
}
/** Piso pulido. El reflejo se difumina adentro de cada toma, siempre con el mismo dibujo: nunca sortear nada por cuadro, porque titila.
 *  Lo que lleva userData.sinReflejo (todo texto()) no se refleja: letras dadas vuelta abajo ensucian. */
export function piso(tam = 60, fuerza = .42, rug = .02) {
  const r = new Reflector(new THREE.PlaneGeometry(tam, tam), {
    textureWidth: 1280, textureHeight: 720, multisample: 4, clipBias: .001,
    shader: {
      name: 'piso', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, rug: { value: rug }, f: { value: fuerza }, luzc: { value: color(0x2a1660, .22) }, centro: { value: new THREE.Vector2() } },
      vertexShader: 'uniform mat4 textureMatrix;varying vec4 q;varying vec3 w;void main(){q=textureMatrix*vec4(position,1.);w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `uniform sampler2D tDiffuse;uniform vec2 centro;uniform float f,rug;uniform vec3 luzc;varying vec4 q;varying vec3 w;
       void main(){vec2 u=q.xy/q.w;vec3 c=vec3(0.);
       for(int i=0;i<40;i++){float k=float(i)+.5,g=k*2.39996323,a=sqrt(k/40.)*rug*1.5;c+=min(textureLod(tDiffuse,u+vec2(cos(g),sin(g)*1.7)*a,2.5).rgb,vec3(6.));}
       c/=40.;vec3 e=normalize(cameraPosition-w);float fr=mix(.35,1.,pow(1.-max(e.y,0.),3.));
       float d=length(w.xz-centro);float niebla=exp(-d*d*.012);gl_FragColor=vec4(c*f*fr*niebla+luzc*exp(-d*d*.05)+vec3(.0006,.0006,.0033),1.);}` } })
  const tex = r.getRenderTarget().texture; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter
  r.rotation.x = -Math.PI / 2
  const reflejar = r.onBeforeRender
  r.onBeforeRender = function (dibujante, escena, camara) {
    const ocultos = []; escena.traverseVisible(o => { if (o.userData.sinReflejo) ocultos.push(o) })
    for (const o of ocultos) o.visible = false
    reflejar.call(this, dibujante, escena, camara)
    for (const o of ocultos) o.visible = true
  }
  r.userData.mover = () => {} // queda por las escenas que todavía lo llaman
  return r
}
/** Motas de luz con profundidad. Pocas, redondas y fuera de foco. */
export function motas(n, caja, seed = 5, f = 1.6, libre = 0) {
  const geo = new THREE.SphereGeometry(.008, 8, 6), m = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: 0xffffff }), n), r = azar(seed), o = new THREE.Object3D()
  for (let i = 0; i < n; i++) {
    o.position.set((r() - .5) * caja[0], r() * caja[1], (r() - .5) * caja[2] - libre); o.scale.setScalar(.5 + r() * 1.3); o.updateMatrix(); m.setMatrixAt(i, o.matrix)
    m.setColorAt(i, color(r() > .25 ? VIOLETA : HIELO, f * (.4 + r())))
  }
  m.frustumCulled = false
  return m
}
export function textura(canvas, srgb = true) {
  const t = new THREE.CanvasTexture(canvas)
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace
  t.anisotropy = 16
  return t
}
