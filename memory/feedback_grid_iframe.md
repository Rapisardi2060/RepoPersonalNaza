---
name: feedback_grid_iframe
description: Grid sandboxea HTMLs en iframe — confirm()/alert()/prompt() no funcionan, usar confirmación inline
type: feedback
---

Los HTML publicados en Grid se renderizan dentro de un **iframe sandboxeado**. Las funciones nativas `confirm()`, `alert()` y `prompt()` están bloqueadas y devuelven `undefined`/`null` silenciosamente.

**Why:** Grid usa iframe con sandbox restrictivo por seguridad. No hay error visible en consola, simplemente la función retorna falso/null y el código que depende de ella falla silenciosamente.

**How to apply:** En cualquier HTML destinado a Grid, nunca usar `confirm()`/`alert()`/`prompt()`. Reemplazar con UX inline:
- **Confirmación de borrado:** patrón doble-click (primer click → "¿Seguro?" en rojo, segundo click → ejecuta, auto-reset 3 seg)
- **Alertas:** usar toast/snackbar custom (como `showToast()` en porotos-tracker)
- **Inputs:** usar modales HTML propios
