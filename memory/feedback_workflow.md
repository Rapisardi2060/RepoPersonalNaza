---
name: feedback_workflow
description: Reglas de workflow preferidas para consultas de datos y BigQuery
type: feedback
---

## Workflow canónico para consultas de datos
Siempre usar `/data-catalog` para descubrir tablas, luego `/bigquery-meli` para generar y ejecutar queries. No inventar nombres de tablas ni usar el CSV directamente como primera opción.

**Why:** El CSV puede estar desactualizado; datty MCP provee info en tiempo real con health status.
**How to apply:** Ante cualquier pedido de datos, disparar el skill chain data-catalog → bigquery-meli.

## Skill `/bigquery` — solo bajo pedido explícito
No usar `/bigquery` como parte del workflow por default. Solo invocarlo si el usuario lo menciona explícitamente. El workflow estándar es `data-catalog` → `bigquery-meli`. `/bigquery` se reserva para cuando el equipo suma repos de contexto o para el auto-ticketing de Shield.

**Why:** El usuario no tiene `fury_fintech-query-builder` configurado como contexto activo y AVA cubre la mayoría de las consultas analíticas de crédito.
**How to apply:** Ante cualquier pedido de datos, ir directo a `data-catalog` → `bigquery-meli`. Ignorar `/bigquery` salvo mención explícita.

## HTML siempre via html-builder + grid-sharing
Ante cualquier pedido de HTML, usar `/html-builder` para generar y `/grid-sharing:grid` para publicar (link permanente, no expira). Nunca escribir HTML directamente ni usar `/publish-html` ni `/auto-publish-html`.

**Why:** El usuario migró a grid-sharing para tener links permanentes. publish-html usa GCS con expiración; grid-sharing no expira.
**How to apply:** Cualquier mención de html, reporte, dashboard o página → invocar html-builder → grid-sharing:grid en secuencia.

## Presentaciones siempre via executive-presentation + gdrive-reader
Ante cualquier pedido de presentación o PPTX, usar `/executive-presentation` y luego `/gdrive-reader` para subir a Google Slides. No usar scripts Python. Salvo que el usuario indique explícitamente lo contrario.

**Why:** El usuario quiere reemplazar la generación manual de PPTX con el skill que respeta el design system de MP y sube directo a Drive.
**How to apply:** Cualquier mención de presentación, pptx, slides, deck → invocar ambos skills.

## No repetir contexto del CSV en CLAUDE.md
La lógica de selección de tablas vive en los skills, no en CLAUDE.md.

**Why:** Duplicar la lógica crea conflictos entre las reglas del CLAUDE.md y el comportamiento actualizado de los skills.
**How to apply:** Si hay contradicción entre CLAUDE.md y el skill, el skill tiene prioridad.
