# Control Tower — CLAUDE.md

Instrucciones específicas del proyecto. Actualizar después de cada intervención significativa.

## Qué es este proyecto

Marco anual de seguimiento de compromisos del equipo Open Data Cross 2026.
Define QUÉ se hace y cuándo por quarter — es la fuente de verdad de la que
se derivan los pedidos del porotos-tracker.

## Archivos

- **Contenido:** `PROJECTS/control-tower/control_tower_content.html` — HTML auto-contenido
- **Wrapper Grid (descargado):** `PROJECTS/control-tower/control_tower.html` — shell de Grid viewer, no editar
- **Grid doc_id:** `01KN00W0HVKT1KG060CFK585XH`
- **Grid URL:** https://grid.adminml.com/d/01KN00W0HVKT1KG060CFK585XH/view

## Jerarquía de proyectos

```
control-tower (marco anual, por quarter)
    └── porotos-tracker (operativo, pedidos accionables dentro del quarter)
```

El control-tower define compromisos. El porotos-tracker opera dentro de ese marco.

## Reglas al trabajar en este proyecto

- Editar el HTML directamente (no hay archivos separados de JS/CSS)
- Para publicar: usar `/publish-html` (nunca subir manualmente a GCS)
- Mantener el archivo auto-contenido: no agregar dependencias externas
- Si se agrega lógica nueva, verificar consistencia con porotos-tracker
- **Actualizar este CLAUDE.md** después de cada cambio significativo

## Arquitectura técnica

- HTML auto-contenido (sin backend, sin build step)
- **Persistencia primaria:** `window.GRID.state.get/set` (key `tracks` + `changelog`)
- **Fallback:** `localStorage` (key `od_control_tower_v1`)
- **Seed:** array RAW hardcodeado con 76 tracks iniciales

## Cambios implementados

| # | Descripción |
|---|-------------|
| 1 | Integración `window.GRID.state.get/set` para persistencia entre sesiones/viewers |
| 2 | Status editable inline (dropdown en tabla), agregar y eliminar tracks |
| 3 | Pestaña **Changelog** — loguea fecha, acción (edit/add/delete), track, campo y detalle del cambio |
| 4 | Encoding corregido (mojibake → UTF-8 correcto) |

## Pendiente

_Nada pendiente._
