---
name: feedback_soluciones_efectivas
description: Proponer siempre la solución más efectiva por defecto, no la más simple o conservadora
type: feedback
originSessionId: 5749eaef-109f-4918-bb34-42dcc015b2b0
---
Proponer siempre la solución más efectiva desde el inicio, sin esperar que el usuario corrija.

**Why:** El usuario lo señaló explícitamente cuando propuse localStorage para un dato compartido de equipo (Slack IDs en Porotos Tracker), siendo que el patrón correcto era GRID.state — que ya estaban usando para todo lo demás.

**How to apply:** Antes de elegir un mecanismo de persistencia, sharing, o arquitectura, evaluar cuál es la solución óptima dado el contexto real (equipo, uso compartido, escala). No defaultear a la opción más simple si hay una claramente mejor. Ejemplos:
- Dato compartido por equipo → GRID.state, no localStorage
- Notificación a canal → webhook directo, no workaround
- Config que todos usan → server-side, no per-browser
