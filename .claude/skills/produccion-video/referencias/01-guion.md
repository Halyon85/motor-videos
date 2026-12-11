# 01 · Guion

El guion es lo primero y lo único que se escribe sin pensar en los materiales disponibles. Pero se escribe **para
ser visto**: cada frase tiene que poder dibujarse.

## Antes de escribir

- Investigar con fuentes primarias (noticias: 2 fuentes de no más de 7 días; repositorios:
  `gh api repos/<owner>/<repo>`).
- Cruzar contra tu registro de videos ya hechos para no repetir tema ni ángulo.
- Definir en una línea: **para quién** (la audiencia de tu marca; si tienes varias, elige una para este video),
  **qué se lleva** y **qué sensación** tiene que dejar.
- Si el video es sobre un repositorio o una herramienta de terceros, comprobar con números que el tema le importa
  a la gente antes de guionar: estrellas totales, ganadas en la semana y ritmo por día, comparadas contra 2 o 3
  alternativas del mismo tema. Dejar la tabla en `fuentes.md`. Revisar también en qué sistemas corre de verdad,
  las cifras medidas en equipos comunes (no las del titular) y la licencia.

## Estructura

**Largo 16:9:**
1. **Gancho (0–30 s):** un caso concreto o una escena, no una opinión. Plantear la pregunta que el video responde
   y prometer qué se va a entender. Abrir una intriga que se cierra al final.
2. **Capítulos (3–5)** con título claro (van a las marcas de tiempo de `subida.md`). Cada capítulo: idea →
   analogía visual → ejemplo real → remate. Cerrar cada capítulo con un puente que empuje al siguiente («y aquí
   aparece el problema…»).
3. **Recortes 9:16:** marcar `[RECORTE 9:16 #N]` en bloques que se entiendan solos (gancho propio de 2 s).
4. **Cierre:** volver a la intriga del gancho, una regla práctica y la llamada a la acción de `marca.json`
   (suscribirse y, cuando aplica, el enlace o producto de la marca).

**Short / Reel 9:16:** una sola idea. Gancho en el primer segundo, desarrollo, giro, remate, llamada a la acción
corta. Duración: la que pida la idea (sin tope).

## Cómo se escribe

- **El registro y el acento del narrador son los de `marca.json`, iguales en todo el video.** La voz dice lo que
  está escrito: si el guion mezcla formas de tratamiento o regionalismos, la toma sale mezclada. Elige una forma
  de tratar al espectador y mantenla en cada frase. Solo un personaje hablando dentro de un clip puede tener un
  acento distinto, si así lo define su ficha.
- Nunca anunciar el próximo video ni un episodio que no existe todavía («en el próximo hacemos la comparativa»).
  Si hace falta conectar dos videos, se hace otro video puente.
- Frases cortas, de una idea. Si una frase tiene dos ideas, son dos imágenes: partirla.
- **Cada frase tiene un sustantivo dibujable** (el camarero, la cocina, el enchufe, la factura). Si no lo tiene,
  reescribirla o anotar qué gráfica la sostiene.
- Analogías cotidianas que tu audiencia reconozca (restaurante, transporte público, tienda de barrio, fútbol),
  nunca localismos cerrados que solo se entienden en una ciudad.
- Datos con fuente; nada de promesas vacías ni de plazos.
- Ritmo: alternar frases cortas de golpe con otras de desarrollo. Preguntas retóricas para retener.
- **Momentos clave:** marcar 2 a 4 momentos donde un personaje actúa la idea (tu personaje principal haciendo de
  camarero, un personaje secundario vendiendo promesas vacías). Son los que justifican gastar en clips.
- **Si se quiere usar archivo histórico, el guion tiene que contar algo del pasado** («en 1927 las operadoras
  conectaban cada llamada a mano: eran una API humana»). Sin eso, no hay archivo.
- Medida útil: la voz actuada rinde entre 2,5 y 3,3 palabras por segundo (un corto de 60 s son 175 a 185
  palabras). Estimar el tiempo de cada beat antes del freno 1 para que ningún clip quede con menos de una frase.

## Lo que sale de este paso

- `guion.md`: guion completo con capítulos, recortes marcados y una columna «idea visual» en borrador (todavía
  sin fuentes).
- `guion-off.txt`: solo la voz, partida en bloques con `---`. **Cada bloque arranca con una línea `@`** de
  dirección actoral (ver `02-voz.md`).
