// Une todo: carga, arma las escenas y deja la línea de tiempo lista para render.mjs (y para HyperFrames si la página trae GSAP).
try {
  const { T, cargar, montar, hay, huecos } = await import('./kit/vertical.js')
  await cargar([]) // fotos de assets/img/ que usen las escenas, por ejemplo ['presentador.jpg']
  const { escenas } = await import('./escenas.js')
  const dibujar = montar(escenas(), T.dur)
  for (const [id, r] of Object.entries(T.tomas)) if (!hay(id)) huecos.push({ id, ...r })
  window.pintar = (t, n = 16) => dibujar(t, n)
  window.info = { cuadros: T.cuadros, huecos: huecos.sort((a, b) => a.desde - b.desde) }
  document.getElementById('arte').dataset.duration = T.dur
  if (window.gsap) { const r = { t: 0 }, tl = gsap.timeline({ paused: true }); tl.to(r, { t: T.dur, duration: T.dur, ease: 'none', onUpdate: () => pintar(r.t, 4) }); (window.__timelines ||= {}).arte = tl }
  pintar(0, 4); window.ready = true
} catch (e) { window.fail = String(e.stack || e) }
