# Material de terceros incluido

El código de este repo es MIT (ver `LICENSE`). Lo que sigue no es de este proyecto.

En `herramientas/plantilla_edicion/fuentes/` hay archivos que no son de este proyecto y conservan su licencia:

| Archivo | Qué es | Licencia |
|---|---|---|
| `jakarta-*.woff2` | Tipografía Plus Jakarta Sans | SIL Open Font License 1.1 |
| `nunito-*.woff2` | Tipografía Nunito | SIL Open Font License 1.1 |
| `jetbrains-500.woff2` | Tipografía JetBrains Mono | SIL Open Font License 1.1 |
| `three.module.min.js` | Biblioteca three.js | MIT |

No vienen incluidos y se instalan o cargan aparte, cada uno con sus propios términos:

- **HyperFrames** (render y transcripción): se ejecuta con `npx hyperframes`.
- **GSAP** (animación): se carga desde su CDN dentro de cada composición.
- **ffmpeg**: hay que tenerlo instalado en el sistema.

Los efectos de sonido no se distribuyen. `herramientas/generar_sfx_base.py` crea un paquete básico por síntesis,
libre de derechos.
