---
name: project_roadmap_tc_bnpl
description: Roadmap TC & BNPL 2026 — HTML full screen interactivo, bullets desplegables/editables/checkbox, Grid doc_id
type: project
originSessionId: 6f62d66c-4d15-4b4e-b1c0-bd9f4ce9a95c
---
HTML full screen (100vw / min-height:100vh, dark theme) con roadmap de iniciativas 2026 para Tarjeta de Crédito y BNPL, Mercado Abierto, ciclo Abr–Dic.

**Archivo:** `PROJECTS/roadmap-tc-bnpl/roadmap_tc_bnpl_2026.html`
**Grid doc_id:** `01KP45X7884EZH28V67MCJZ1X3`
**URL:** https://grid.adminml.com/d/01KP45X7884EZH28V67MCJZ1X3/view

**Why:** Presentación ejecutiva (C-level) del roadmap de riesgo crédito para dos productos (TC y BNPL) en dos países (México y Brasil).

**How to apply:** Al retomar este proyecto, usar el doc_id para subir nuevas versiones vía Grid engine (`-F 'config={"doc_id":"01KP45X7884EZH28V67MCJZ1X3",...}'`).

## Interactividad (v2 — 2026-04-20)

Cada bullet (`.pi`) tiene 3 elementos interactivos:
1. **Checkbox ✓** (`.pi-check`) — click marca/desmarca el ítem como realizado. Persiste en GRID.state.
2. **Texto editable** (`.pi-text`, contenteditable) — click directo sobre el texto para editar. Guarda con debounce 500ms en GRID.state.
3. **Panel Detalles** (`.pi-detail`) — chevron `›` a la derecha abre/cierra un textarea de notas. Persiste en GRID.state.

**GRID.state key:** `roadmap-tc-bnpl-details`
**Keys por bullet** (sufijo = `data-id` del `.pi`):
- `open_{id}` — panel abierto
- `checked_{id}` — checkbox marcado
- `text_{id}` — texto del bullet editado
- `detail_{id}` — texto del panel Detalles

**data-ids de bullets:** `mx-tc-ong-1`, `mx-tc-am-{1-3}`, `mx-tc-ja-{1-2}`, `mx-tc-od-{1-4}`, `mx-bnpl-ong-1`, `mx-bnpl-abr-{1-3}`, `mx-bnpl-may-{1-5}`, `mx-bnpl-jun-1`

## Estructura del layout

- **Navbar**: amarillo MP (#FFE600), logo base64
- **Header**: "Roadmap de Iniciativas 2026 | Tarjeta de Crédito & BNPL"
- **México** 🇲🇽 (acento verde):
  - TC (izq 51%): 4 phase cards — On Going | Abr-May | Jun-Ago | Oct-Dic
  - BNPL (der): 4 phase cards — On Going | Abril | Mayo | Junio
- **Brasil** 🇧🇷 (acento amarillo):
  - TC (izq 51%): Gantt 9 meses, 2 iniciativas en Abril (barras dashed `.b-pbl`/`.b-pgr`)
  - BNPL (der): vacío — "Sin iniciativas planificadas"
- **Footer**: "Track Riesgo Crédito · Q2 2026"
