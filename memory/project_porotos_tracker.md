---
name: project_porotos_tracker
description: "Porotos Tracker — Grid doc_id `01KN2VCMFVCWYKNF9KWSDQ953T`, GRID.state persistence, sin GitHub sync"
metadata: 
  node_type: memory
  type: project
  originSessionId: 0a0ef5db-03a3-4c41-807a-2047fff78b07
---

## Porotos Tracker

**Local:** `PROJECTS/porotos-tracker/porotos-tracker.html`
**Grid doc_id:** `01KN2VCMFVCWYKNF9KWSDQ953T`
**Grid URL:** https://grid.adminml.com/d/01KN2VCMFVCWYKNF9KWSDQ953T/view

**Persistencia (2 capas):**
1. `window.GRID.state` (primaria, server-side) — key `porotos`
2. `localStorage` (fallback) — key `porotos_v3`

**GitHub sync eliminado** (2026-04-14) — GRID.state reemplaza la necesidad de sync multi-usuario via GitHub API.
**Slack** se mantiene para notificaciones de tareas/@menciones.

**Cambio #13 (2026-04-14):** Botón eliminar poroto movido del drawer al listado general (columna final `✕`). Confirmación inline doble-click (sin `confirm()` — bloqueado por iframe de Grid). Función `handleDeleteClick()` con `event.stopPropagation()` en botón y td.

**Indicadores header:** `● GR` (GRID.state) + `● SL` (Slack)

**Productos disponibles:** BNPL, TC, DP, PL, CONSIGNADO, CF, LS, DE
**Filtro de segmento:** tabs Todos | Individuals | Sellers | Cross

**Guía de uso (2026-05-30):**
- Local: `PROJECTS/porotos-tracker/porotos-tracker-guia.html`
- Grid doc_id: `01KSWW5Q82VXYZC6DRZJAYXZSR`
- Grid URL: https://grid.adminml.com/d/01KSWW5Q82VXYZC6DRZJAYXZSR/view
- Incluye: 7 secciones del drawer, configuración inicial, cómo obtener Slack webhook y Google AI API Key, tips, exportación, dashboard IA.

**Why:** migrado de GCS+GitHub a Grid para link permanente + persistencia server-side.
**How to apply:** al publicar nueva versión del tracker, usar `doc_id` `01KN2VCMFVCWYKNF9KWSDQ953T`. Al publicar nueva versión de la guía, usar `doc_id` `01KSWW5Q82VXYZC6DRZJAYXZSR`. No reintroducir GitHub sync.
