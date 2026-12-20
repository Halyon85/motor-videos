# Guía para el agente (Claude Code, Codex, Antigravity, Cursor, Gemini CLI)

Este repositorio es un **motor open source de producción audiovisual con IA**, creado por **Halyon Team** y **Max in the Loop** (licencia MIT).

La identidad del canal o proyecto del usuario vive en `marca.json` (sin claves); las credenciales, en `.env` o variables de entorno. Nunca escribas ni imprimas una clave en archivos ni mensajes.

## Qué hacer apenas empieza una conversación

1. **Levanta la skill `produccion-video`**:
   - En Claude Code: `.claude/skills/produccion-video/SKILL.md`
   - En Codex / Antigravity / Cursor / Gemini CLI: `.agents/skills/produccion-video/SKILL.md`
2. **Sigue siempre el Paso 0 de la skill**:
   - Corre `python3 herramientas/iniciar.py` para revisar requisitos locales sin mostrar claves.
   - Si no existe `marca.json`, guía a la persona en 5 preguntas cortas y créalo con `python3 herramientas/iniciar.py --configurar ...`.
   - Antes de escribir una línea de guion, pregúntale qué **tema**, **formato** (`9x16` o `16x9`), **estilo visual** (`cartoon`, `documental`, `infografia`, `collage`, `tutorial`, `respuesta` o `marca`), **voz** y **presupuesto** (`$0` o con generador IA) quiere para este video.
   - Lee `.claude/skills/produccion-video/APRENDIZAJES.md`.
3. **Respeta los dos frenos obligatorios**:
   - **Freno 1:** nunca gastar créditos ni llamar APIs pagas sin el «sí» explícito sobre guion + storyboard + costo.
   - **Freno 2:** nunca publicar ni programar sin el «sí» explícito después de que la persona vea el video final.
4. **Claves y gasto del usuario:** el motor no trae claves ni crédito. Pregunta qué proveedor quiere usar, que cree **su** clave y la guarde con `python3 herramientas/claves.py guardar <servicio>`. Las herramientas pagas solo cotizan sin `--si` y un `--motivo`.
5. **Biblioteca primero:** antes de generar un clip o imagen nueva, busca en `biblioteca/` con `python3 herramientas/biblioteca.py buscar`.
6. **No borres material:** lo que se descarta va a `_archivo/` dentro de la carpeta del episodio.

## Dónde va cada cosa

| Carpeta o archivo | Qué hay |
|---|---|
| `marca.json` | La marca del usuario (se crea con `iniciar.py --configurar`; no se sube) |
| `.env` | Claves opcionales (copiada desde `.env.ejemplo`; no se sube) |
| `herramientas/` | El motor completo (`iniciar.py`, `voz_gemini.py`, `compaginar.py`, `mezcla_pro.py`, `producir.py`, etc.) |
| `herramientas/kit_presentador/` | Kit visual con presentador (estilo Max in the Loop, sin la marca): 3D, consola, letra y render |
| `herramientas/proveedores/` | Servicios pagos conectados (multi-API). Cada usuario pone su clave y paga lo suyo |
| `.claude/skills/produccion-video/` | La skill completa, sus 9 módulos y `APRENDIZAJES.md` |
| `.agents/skills/produccion-video/` | Punto de entrada multi-agente (Codex, Antigravity, Cursor, Gemini CLI) |
| `biblioteca/` | Catálogo de clips, imágenes, sonidos y prompts reutilizables |
| `videos/ejemplo-demo/` | Demo de prueba sin API keys (`python3 herramientas/iniciar.py --demo`) |
| `videos/` | Un episodio por carpeta (no se sube al repo) |
