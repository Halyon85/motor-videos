---
name: produccion-video
description: Motor y método completo de producción audiovisual con IA («guion primero»), abierto y adaptable a cualquier marca. Usar SIEMPRE que la persona quiera crear, planificar, guionar, generar, montar, revisar o publicar un video (Reels/Shorts/TikTok 9:16, YouTube 16:9, cartoon, documental, infografía, collage editorial, tutorial o anuncio), o cuando pida levantar o configurar el motor de videos. Guía el arranque desde cero, pregunta qué tipo y estilo de video hacer, sincroniza voz y gráficas, exige aprobación humana antes de gastar y antes de publicar, y mejora con cada video.
---

# Producción audiovisual con IA (punto de entrada multi-agente)

Esta copia está pensada para agentes que cargan skills desde `.agents/skills/` (como **Codex**, **Antigravity**, **Cursor** o **Gemini CLI**), compatible con macOS, Linux y Windows sin depender de enlaces simbólicos.

**Fuente única de la skill y sus módulos:** lee y sigue íntegramente [`.claude/skills/produccion-video/SKILL.md`](../../../.claude/skills/produccion-video/SKILL.md), junto con:
- [`.claude/skills/produccion-video/APRENDIZAJES.md`](../../../.claude/skills/produccion-video/APRENDIZAJES.md)
- [`.claude/skills/produccion-video/referencias/`](../../../.claude/skills/produccion-video/referencias/) (`01-guion.md` a `08-publicar.md`)
- [`.claude/skills/produccion-video/plantillas/storyboard.md`](../../../.claude/skills/produccion-video/plantillas/storyboard.md)

## Recordatorio inmediato de arranque (Paso 0)

1. Corre `python3 herramientas/iniciar.py` para comprobar Python, Node, `ffmpeg`, `marca.json` y `.env` (nunca imprimas claves).
2. Si falta `marca.json`, haz las 5 preguntas de marca del Paso 0.2 y créalo con `python3 herramientas/iniciar.py --configurar ...`.
3. Antes de guionar cualquier video, entrevista a la persona (Paso 0.3): **tema/objetivo**, **formato (`9x16` o `16x9`)**, **estilo visual** (`cartoon`, `documental`, `infografia`, `collage`, `tutorial`, `respuesta` o `marca`), **voz** y **presupuesto** (`$0` o tope con generador IA).
4. Crea la carpeta con `python3 herramientas/iniciar.py --nuevo "<tema>" --formato ... --estilo ...` y sigue el orden estricto con los dos frenos humanos (**Freno 1** antes de gastar; **Freno 2** antes de publicar).
