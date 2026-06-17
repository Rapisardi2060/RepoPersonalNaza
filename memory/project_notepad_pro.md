---
name: project_notepad_pro
description: Notepad Pro — herramienta personal de gestión de pendientes, HTML autocontenido en PROJECTS/
type: project
originSessionId: 76e0e96e-e3ec-46ae-badc-d02bd7007965
---
Archivo HTML en `PROJECTS/notepad-pro/notepad-pro.html`. Herramienta personal para gestionar tareas, ideas y backlogs laborales. Hosteado en Grid.

**Why:** Necesidad de un notepad profesional persistente. Migrado de localStorage a GRID.state (2026-04-20) porque localStorage se perdía al cambiar de origen/browser.

**How to apply:** Archivo en `PROJECTS/notepad-pro/notepad-pro.html`. Grid doc_id `01KNZ7ME9NGG3MRG3A7ZV4V77A`. Usa EXCLUSIVAMENTE `window.GRID.state` — sin localStorage ni fallback.

## Features implementadas (v5, 2026-04-29)
- Persistencia via `window.GRID.state.get/set` — server-side, cross-browser
- Indicador `● GR` en navbar (conectado) / `○ GR` (sin GRID)
- Debounce 400ms en syncToGRID con `.then/.catch` — indicador refleja éxito/fallo real
- **beforeunload flush** — si el usuario cierra la ventana con save pendiente, se fuerza sync inmediato
- **Campo descripción por tarea** — formulario tiene título + textarea descripción (opcional)
- **Descripción colapsable** — click en el cuerpo de la tarea expande/colapsa la descripción; oculta por defecto
- Descripción editable inline al seleccionar; se guarda automáticamente con debounce
- Búsqueda indexa también el texto de la descripción
- Export .txt incluye descripción si existe
- Fix: deadline ya no se fuerza a hoy al crear (era un bug — ahora es null por defecto)
- Categorías personalizables con emoji picker (CRUD)
- Prioridades Alta/Media/Baja con badges de color
- Dropdown equipo: Sellers / Individuals / Cross + persona con autocomplete
- Tags visuales equipo + persona en esquina top-right
- Sidebar: categorías + personas únicas con contador de pendientes
- Filtros combinables: categoría, prioridad, equipo, persona
- Ordenamiento: fecha, prioridad, A–Z, deadline, persona A–Z, equipo › persona
- Búsqueda en tiempo real, drag & drop, dark/light mode
- Notas libres colapsables (Ctrl+M), export .txt, copiar portapapeles
- Atajos: Ctrl+N, Ctrl+F, Esc, Ctrl+M

## Grid
- **doc_id:** `01KNZ7ME9NGG3MRG3A7ZV4V77A`
- **URL:** https://grid.adminml.com/d/01KNZ7ME9NGG3MRG3A7ZV4V77A/view
