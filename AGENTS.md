# Guía para el agente

Este repo es un motor para producir videos con IA. La marca del canal está en `marca.json` (nombre, color, voz,
cuentas); las claves, en `.env` o en el entorno. Nunca escribas una clave en un archivo del repo.

## Cómo trabajar

- Para cualquier video, sigue la skill `produccion-video` en `.claude/skills/produccion-video/` y lee antes su
  `APRENDIZAJES.md`. El orden es fijo: guion → voz de prueba → storyboard → freno 1 → generar → montaje → revisión →
  freno 2 → publicar → aprender.
- **Nada se publica, se programa ni se gasta sin el «sí» de la persona para esa pieza exacta.** Los dos frenos no
  se saltan.
- Antes de generar un clip o una imagen, busca en `biblioteca/` si ya existe algo que sirva.
- No borres material: lo que se descarta va a `_descartes/` o `_archivo/`.
- Cada episodio vive en su carpeta dentro de `videos/`, que no se sube al repo.

## Dónde va cada cosa

| Carpeta o archivo | Qué hay |
|---|---|
| `marca.json` | La marca del canal. No lleva claves |
| `herramientas/` | El motor |
| `.claude/skills/produccion-video/` | El método, paso por paso |
| `biblioteca/` | Catálogo de lo reutilizable (los archivos pesados no se suben) |
| `videos/` | Un episodio por carpeta (no se sube) |
