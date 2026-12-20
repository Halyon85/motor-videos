# Proveedores (multi-API)

Cada archivo conecta un servicio pago de terceros. **Ninguno trae clave ni crédito:** cada persona usa su propia
cuenta y su propia clave (`python3 herramientas/claves.py guardar <servicio>` o `.env`) y paga lo que usa.

| Archivo | Servicio | Sirve para | Clave |
|---|---|---|---|
| `vivix.py` | Vivix | presentador que habla con tu voz (`presentador.py`) y clips (`clip.py`) | `VIVIX_API_KEY` |
| `plantilla.py` | el que elijas | molde para sumar otro | la de ese servicio |

La voz tiene sus propias herramientas: `voz_gemini.py` (Gemini TTS) y `voz_fish.py` (Fish Audio).

## Sumar otro servicio

1. Copia `plantilla.py` con el nombre del servicio (`mi_servicio.py`) y completa sus funciones siguiendo la
   documentación oficial del servicio. Tu agente de IA puede hacerlo contigo.
2. Agrégalo en `PROVEEDORES` de `__init__.py` y su clave en `SERVICIOS` de `claves.py`.
3. Prueba primero `cotizar` (no gasta). La primera toma real, una sola y corta.

Reglas que ya cumplen las herramientas y que el proveedor nuevo no tiene que saltear: la clave se lee solo con
`claves.leer()`, nunca se imprime (`claves.tapar()` en los errores) y no se paga nada sin pasar por `gasto.autorizar()`.
