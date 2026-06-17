---
name: feedback-grid-baked-state
description: Grid iframe bloquea fetch cross-origin — usar BAKED_STATE embebido en el HTML para carga inicial
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 940dcd2e-17da-4a15-874c-07218a053333
---

Grid iframe bloquea fetch a `grid.melioffice.com` desde documentos servidos en `grid.adminml.com` (CORS/CSP). Tampoco se puede confiar en que `PUT /api/v1/documents/{id}/state` y `window.GRID.state` compartan el mismo storage en un doc recién creado.

**Why:** Intentamos cargar datos vía fetch REST API desde el HTML — ambas rutas fallaban con "Error al cargar".

**How to apply:** Para HTMLs que necesitan datos pre-cargados (resúmenes, snapshots), embeber el estado como `var BAKED_STATE = {...}` directamente en el HTML. La lógica de carga:
1. Intentar `window.GRID.state.get()` primero (maneja edits posteriores del usuario)
2. Si vacío/falla → usar BAKED_STATE y seedear GRID.state
3. El "sync" con otras fuentes se hace externamente (Claude lee API → agrega → re-embebe en HTML → re-sube)

El botón de sync en el HTML muestra `"Pedí a Claude: 'sync resumen'"` — no intenta hacer fetch propio.

Related: [[feedback-grid-csp-slack]], [[project-roadmap-semaforo]]
