---
name: reference_tools
description: Paths absolutos, MCPs y skills clave del entorno de trabajo
type: reference
---

## Paths críticos
- **bq CLI:** `C:/Users/nrapisardi/CLAUDE TOOLS/TOOLS/google-cloud-sdk/bin/bq`
- **gcloud:** `C:/Users/nrapisardi/CLAUDE TOOLS/TOOLS/google-cloud-sdk/bin/gcloud`
- **Skills dir:** `C:/Users/nrapisardi/CLAUDE TOOLS/SKILLS/`
- **HTML análisis puntuales:** `C:/Users/nrapisardi/CLAUDE TOOLS/HTML_REPO/` — concentra HTMLs de análisis standalone que no pertenecen a un proyecto activo (ej: estrategia_tc_usuarios_z.html, cohort_analysis_z.html). Los HTMLs de proyectos activos viven en su propia carpeta de proyecto.

## MCPs configurados
| MCP | URL | Uso |
|-----|-----|-----|
| backend | https://mcp.melioffice.com/namespaces/backend/mcp | Fury platform (kvs, os, bigqueue, secrets) |
| genai_code_review | https://genai-code-review-mcp.melioffice.com/mcp | Code review |
| meli_appsec_codeguard | https://codeguard-mcp.melioffice.com/mcp/ | Security scanning |
| ava | (system) | Análisis de métricas de crédito MP — consultar para portfolio, originaciones, TPV |
| datty | (system) | Búsqueda de tablas BigQuery en catálogo — usado por skill data-catalog |

## Skills — diferencias clave
- **`/bigquery-meli`** — workflow estándar del día a día: recibe tablas validadas por `/data-catalog` y genera SQL seguro para WHOWNER. Usar este por defecto.
- **`/bigquery`** — skill general/avanzado con soporte de múltiples contextos (repos), descubrimiento de repos, integración con fintech-query-builder. Para casos fuera del workflow estándar de Meli.

## Skills clave y su chain
- Descubrimiento de tablas: `/data-catalog`
- Queries BQ: `/bigquery-meli` (requiere output de data-catalog)
- Presentaciones ejecutivas: `/executive-presentation`
- HTML reports: `/html-builder` → `/grid-sharing:grid` (link permanente, no expira)
- Google Drive: `/gdrive-reader`
- Reuniones: `/meeting-notes`, `/meeting-share-actions`, `/daily-brief`, `/weekly-digest`

## Optimization Reviews
- **Skill:** `/optimization-review` — análisis completo del setup con comparación vs revisión anterior
- **Reportes:** `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/optimization-reviews/`
- **Frecuencia:** cada 3 meses — recordatorio automático por email el día 14 de marzo, junio, septiembre, diciembre (próximo: 2026-06-14)
- **Task Scheduler:** "Claude Optimization Review Reminder" registrado en Windows

## BigQuery
- **Proyecto:** meli-bi-data
- **Dataset principal:** WHOWNER
- **Timezone:** UTC-4
- **Prefijos de tablas:** BT_ (transaccional), LK_ (lookup/dimensión), DM_ (data mart)
