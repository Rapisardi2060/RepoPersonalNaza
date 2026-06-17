# Porotos Tracker — CLAUDE.md

Instrucciones específicas del proyecto. Actualizar después de cada intervención significativa.

## Qué es este proyecto

Herramienta de seguimiento operativo quarter a quarter para el equipo de Credits (Negocio x Producto/IT). Desde negocio se emiten "porotos" — pedidos concretos basados en los compromisos del control-tower — con: título, contexto, objetivo, KPI, baseline, meta y fecha comprometida.

Objetivo: eficientizar el diálogo entre negocio y producto/IT, bajando compromisos del control-tower a pedidos accionables con seguimiento de status y responsables.

## Archivo principal

- **Path:** `PROJECTS/porotos-tracker/porotos-tracker.html`
- **Grid doc_id:** `01KN2VCMFVCWYKNF9KWSDQ953T`
- **Grid URL:** https://grid.adminml.com/d/01KN2VCMFVCWYKNF9KWSDQ953T/view

## Arquitectura técnica

- HTML auto-contenido (sin backend, sin build step)
- **Persistencia primaria:** `window.GRID.state.get/set` (key `porotos`)
- **Fallback:** `localStorage` (key `porotos_v3`)
- **Notificaciones:** Slack Incoming Webhook (para asignación de tareas)
- **IA rating:** Gemini 2.0 Flash via API key de Google
- **Dependencias CDN:** Chart.js 4.4.0, Inter font (Google Fonts)

## Cambios implementados (hasta Cambio #12)

| # | Descripción |
|---|-------------|
| 1 | Eliminado botón "Analizar IA" individual → análisis batch por quarter con botón en header |
| 2 | NPA card clickable → abre modal drill-down con porotos que tienen secciones pendientes |
| 5 | Columnas de tabla con anchos fijos y compactos (`col-*`) |
| 6 | Badge "obligatorio" en campos P1/P2 + validación con mensajes de error inline |
| 7 | Reordenamiento de secciones del drawer: "Detalle de datos" primero, luego "Proveedor externo" |
| 8 | Toggle único para comentarios adicionales + textarea libre (reemplaza checkboxes individuales de warnings) |
| 9 | Tareas y @menciones: asignación de tareas con Slack notification al guardar |
| 10 | Dashboard de responsables: chart por responsable de negocio/producto, filtro clickable en tabla |
| 11 | Tabla: eliminada columna Template, columna Producto reemplazada por Segmento (dropdown: Individuals/Sellers/Cross), resize de columnas arrastrando el borde del header |
| 12 | GRID.state como persistencia primaria, eliminado GitHub sync, botón eliminar poroto, productos CF/LS/DE, filtro de segmento (Individuals/Sellers/Cross tabs) |

## Pendiente

_Nada pendiente — setup completo._

## Jerarquía de proyectos

```
control-tower (marco anual, por quarter)
    └── porotos-tracker (operativo, pedidos accionables dentro del quarter)
```

El control-tower define QUÉ se hace y cuándo. El porotos-tracker opera dentro de ese marco.

## Reglas al trabajar en este proyecto

- Siempre editar el HTML directamente (no hay build ni archivos separados de JS/CSS)
- Al agregar features, numerar como "Cambio #N" en comentarios del código
- Para publicar: usar `/grid-sharing:grid` con doc_id `01KN2VCMFVCWYKNF9KWSDQ953T`
- Actualizar este CLAUDE.md después de cada cambio significativo
- Mantener el archivo auto-contenido: no agregar dependencias externas sin evaluar si Chart.js/Inter ya las cubren
- **No reintroducir GitHub sync** — GRID.state maneja persistencia multi-usuario
