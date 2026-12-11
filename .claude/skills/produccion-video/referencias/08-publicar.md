# 08 · Publicar (solo con el «sí» del dueño para esa pieza exacta)

Las cuentas de la marca están en `marca.json`; las claves y los permisos de cada red, en variables de entorno o
en un `.env` que no se sube (ver `SKILL.md` → «Claves y cuentas»). Aquí, el orden y las reglas.

1. **`subida.md`** del episodio: título (≤ 60 caracteres, curiosidad + palabra buscada), descripción con
   capítulos (`00:00 Intro`, `01:12 ¿Qué es una API?`…), los enlaces de la marca (los de `marca.json`), etiquetas
   y el texto para Instagram y TikTok. **Los capítulos se miden contra el corte final** (`palabras.json` de la
   voz definitiva): si el video cambió después de escribir `subida.md`, se rehace.
2. **Miniatura** del largo: un personaje con expresión fuerte + 2–4 palabras grandes. Va al storyboard como una
   tarjeta más y la aprueba el dueño.
3. **YouTube en privado primero:**
   ```bash
   python3 herramientas/subir_youtube.py subir <mp4> --titulo "…" --descripcion "…" --confirmar
   ```
   (título y descripción salen de `subida.md`)
   Sube en privado por defecto (sin `--confirmar` solo simula). El dueño lo mira ahí y lo publica, o da el «sí»
   para `--privacidad public --confirmar --publicar-ahora`.
4. **Recortes 9:16** del largo (uno por capítulo con gancho propio) y Shorts: cada uno con su «sí».
5. Instagram (`subir_instagram.py`) y TikTok (`subir_buffer.py`, a través de Buffer): solo con el «sí» para cada
   red. Las dos simulan si no llevan `--confirmar`, y piden además `--publicar-ahora` para publicar al momento.
   - **Si la subida pasa por un almacenamiento temporal** (`subir_buffer.py --transporte r2`, el modo por
     defecto, deja el video en un bucket del que Buffer lo copia **al momento del envío, no al programar**):
     nunca programar más allá de la vida de ese archivo. Como referencia, con un bucket que borra a las 24 h, no
     programar a más de 22 h. Si hace falta más adelante, esperar o avisar.
   - **No lanzar ráfagas de publicaciones inmediatas en TikTok:** dispara su freno contra spam (unas 24 h).
     Espaciar los envíos al menos 20–30 min.
6. Anotar en tu archivo de estado lo publicado (fecha, enlace, red) y pasar a «9 · Aprender» (`SKILL.md` →
   «Mejora continua»).

Nunca: publicar o programar sin el «sí», reutilizar un «sí» de otra pieza, subir con música o imágenes de
terceros sin licencia, escribir una clave o un identificador de cuenta en `subida.md`.
