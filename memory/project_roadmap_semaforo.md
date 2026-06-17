---
name: project-roadmap-semaforo
description: Roadmap Semáforo (completo) y Resumen — dos Grid docs para tracking de iniciativas por sección/país/quarter
metadata: 
  node_type: memory
  type: project
  originSessionId: 940dcd2e-17da-4a15-874c-07218a053333
---

Dos documentos Grid para el roadmap de modelos e iniciativas de Credit Analytics.

**Doc principal (completo):** `01KQJ3BVDFP3HJDFMTDBF1Y8TD`
- Archivo: `PROJECTS/roadmap_semaforo.html`
- Estructura: 2 secciones (Card Payments, Transfers) × 4 iniciativas × audiencias/sub-tracks
- Iniciativas: Estimador de Ingresos, Modelos CHA / BHV, Modelos Grafo, Modelo Fundacional
- Jerarquía CHA: 4 niveles (iniciativa → Ind/Sel → subtype → leaf)
- Jerarquía resto: 2 niveles (iniciativa → Ind/Sel)
- Estado actual: nivel iniciativa muestra Status/ETA (colSpan=2) sin semáforo; semáforo solo en sub-tracks

**Doc resumen:** `01KT4TFY9DVXYFVR2Y0EGB7CYY`
- Archivo: `PROJECTS/roadmap_resumen.html`
- Vista condensada: 1 fila por iniciativa × sección, con semáforo + Status/ETA + flags Q2-Q4-2027
- Carga: usa `BAKED_STATE` embebido en HTML (no fetch — Grid CSP bloquea cross-origin)
- Edits del usuario se persisten en `window.GRID.state`
- Estado inicial: pre-cargado con datos agregados del doc completo (países únicos por quarter)

**Sync resumen:**
- El botón en el resumen no hace fetch (bloqueado por CSP)
- Para sincronizar: pedir a Claude "sync resumen" → Claude lee estado del doc completo vía REST API, agrega países por iniciativa/quarter, re-embebe `BAKED_STATE` en el HTML, re-sube a Grid

**Why:** Tablero de seguimiento interno para el equipo de Credit Analytics — visibilidad de rollout por país y quarter.

**How to apply:** Al pedir "sync resumen", ejecutar el flujo: GET estado completo → agregar → embeber → subir. No intentar hacer el sync client-side desde el HTML.
