// Render del kit. Se corre desde la carpeta del video (mejor con `python3 herramientas/kit_presentador/kit.py ...`):
//   node <kit>/render.mjs fotos 1.2 3.4 …     cuadros sueltos en control/
//   node <kit>/render.mjs titila              dibuja dos veces cada segundo y avisa si algo cambia (azar por cuadro)
//   node <kit>/render.mjs video [desde] [hasta] [destino.mp4]
// N=32 sube la calidad (cuántas tomas promedia cada cuadro). CHROME=/ruta/al/navegador elige el navegador.
// Los archivos que empiezan con kit/ salen de esta carpeta; el resto, de la carpeta del video. Sin acceso a internet.
import { writeFileSync, mkdirSync, existsSync, realpathSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { fileURLToPath } from 'node:url'
import { resolve, relative, isAbsolute } from 'node:path'
const KIT = fileURLToPath(new URL('.', import.meta.url)), SAL = 'control'; mkdirSync(SAL, { recursive: true })
let chromium
try { ({ chromium } = await import('playwright-core')) } catch { console.error('Falta playwright-core. Corré una vez: python3 herramientas/kit_presentador/kit.py instalar'); process.exit(1) }
const [modo = 'fotos', ...resto] = process.argv.slice(2), n = +(process.env.N || 16)
const CANDIDATOS = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'].filter(Boolean)
const executablePath = CANDIDATOS.find(p => existsSync(p)) // sin Chrome usa el Chromium de Playwright (kit.py instalar lo baja)
const chrome = await chromium.launch({ executablePath, headless: true, args: ['--disable-background-networking', '--disable-sync', '--no-first-run', '--disable-extensions', '--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle'] })
try {
  const page = await chrome.newPage({ viewport: { width: 1280, height: 1280 } })
  page.on('pageerror', e => console.error('ERROR', e.stack || e)); page.on('console', m => { if (['error', 'warning'].includes(m.type()) && !m.text().includes('404')) console.error(m.text().slice(0, 900)) })
  await page.route(/^https?:/, r => r.abort())
  await page.routeWebSocket(/.*/, ws => ws.close()) // sin salida a internet, tampoco por WebSocket
  // Solo se sirven archivos de la carpeta del video y del kit: nada de rutas absolutas ni de salir con .. o enlaces.
  const VIDEO = realpathSync(process.cwd()), KITR = realpathSync(KIT)
  const adentro = (base, f) => { const r = relative(base, f); return r !== '' && !r.startsWith('..') && !isAbsolute(r) }
  await page.route('https://local.invalid/**', r => {
    let p; try { p = decodeURIComponent(new URL(r.request().url()).pathname.slice(1)) } catch { return r.abort() }
    if (!/^[A-Za-z0-9_][A-Za-z0-9_./-]*$/.test(p) || p.includes('..') || p.includes('//')) return r.abort()
    const [base, f] = p.startsWith('kit/') ? [KITR, resolve(KITR, p.slice(4))] : [VIDEO, resolve(VIDEO, p)]
    if (!existsSync(f)) return r.fulfill({ status: 404, body: 'falta ' + p }) // cuadros.json y tomas.json son opcionales
    const real = realpathSync(f)
    if (!adentro(base, real)) return r.abort()
    return r.fulfill({ path: real })
  })
  await page.goto('https://local.invalid/index.html')
  await page.waitForFunction(() => window.ready || window.fail, undefined, { timeout: 240000 })
  const info = await page.evaluate(() => window.fail || window.info); if (typeof info === 'string') throw Error(info)
  const [W, H] = await page.evaluate(() => { const c = document.getElementById('camara'); return [c.width, c.height] })
  // Nada titila: el mismo instante, dibujado dos veces, tiene que dar la misma imagen.
  const titilan = () => page.evaluate(total => {
    const w = 480, h = Math.round(480 * document.getElementById('camara').height / document.getElementById('camara').width)
    const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }), mal = []
    const foto = t => { pintar(t, 4); x.drawImage(document.getElementById('camara'), 0, 0, w, h); return x.getImageData(0, 0, w, h).data }
    for (let f = 12; f < total; f += 24) { const a = foto(f / 24), b = foto(f / 24); let k = 0; for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 4) k++; if (k > 40) mal.push(f / 24) }
    return mal
  }, info.cuadros)
  if (modo !== 'fotos') { const m = await titilan(); if (m.length) throw Error('Titila en los segundos ' + m.join(', ') + '. Algo se sortea en cada cuadro: usar azar con semilla fija y el piso del kit.'); console.log('nada titila') }
  if (modo === 'titila') { /* listo */ } else if (modo === 'fotos') {
    for (const s of resto) { const j = await page.evaluate(([t, n]) => { pintar(+t, n); return document.getElementById('camara').toDataURL('image/jpeg', .93).split(',')[1] }, [s, n]); writeFileSync(`${SAL}/f_${(+s).toFixed(2).padStart(6, '0')}.jpg`, Buffer.from(j, 'base64')) }
    console.log(JSON.stringify({ cuadros: info.cuadros, fotos: resto.length }))
  } else if (modo === 'video') {
    const a = Math.round(+(resto[0] || 0) * 24), b = resto[1] ? Math.round(+resto[1] * 24) : info.cuadros, destino = resto[2] || SAL + '/imagen.mp4'
    // Con H.264 por WebCodecs (Chrome) va rápido; si el navegador no lo trae, pasa cuadros JPEG a ffmpeg.
    const webcodecs = await page.evaluate(async ([W, H]) => {
      const cfg = { codec: 'avc1.640034', avc: { format: 'annexb' }, width: W, height: H, bitrate: 110e6, framerate: 24, latencyMode: 'quality' }
      if (!window.VideoEncoder || !(await VideoEncoder.isConfigSupported(cfg)).supported) return false
      window.tira = []; window.enc = new VideoEncoder({ output(c) { const q = new Uint8Array(c.byteLength); c.copyTo(q); tira.push(q) }, error: e => window.fail = String(e) }); enc.configure(cfg); return true
    }, [W, H])
    const entrada = webcodecs ? ['-r', '24', '-f', 'h264', '-i', '-'] : ['-r', '24', '-f', 'image2pipe', '-c:v', 'mjpeg', '-i', '-']
    const ff = spawn('ffmpeg', ['-v', 'error', '-nostdin', '-y', ...entrada, '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-tune', 'animation', '-pix_fmt', 'yuv420p',
      '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', destino], { stdio: ['pipe', 'inherit', 'inherit'] }), fin = once(ff, 'close'), ini = Date.now()
    try {
      for (let f = a; f < b; f += 24) {
        const d = await page.evaluate(async ([f, h, n, wc]) => {
          const c = document.getElementById('camara'), partes = []
          for (let j = f; j < h; j++) {
            pintar(j / 24, n)
            if (wc) { const v = new VideoFrame(c, { timestamp: Math.round(j * 1e6 / 24), duration: 41667 }); enc.encode(v, { keyFrame: j === f }); v.close(); if (enc.encodeQueueSize > 4) await new Promise(r => setTimeout(r)) }
            else partes.push(await new Promise(ok => c.toBlob(ok, 'image/jpeg', .95)))
            if (window.fail) throw Error(window.fail)
          }
          if (wc) { await enc.flush(); partes.push(...tira.splice(0)) }
          return await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result.split(',')[1]); r.readAsDataURL(new Blob(partes)) })
        }, [f, Math.min(f + 24, b), n, webcodecs])
        if (!ff.stdin.write(Buffer.from(d, 'base64'))) await once(ff.stdin, 'drain')
        if ((f - a) % 240 === 0) console.log(f - a, '/', b - a, Math.round((Date.now() - ini) / 1000) + ' s')
      }
    } finally { ff.stdin.end() }
    const [cod] = await fin; if (cod) throw Error('ffmpeg ' + cod); console.log('listo', destino)
  } else throw Error('Modo desconocido: ' + modo)
} finally { await chrome.close() }
