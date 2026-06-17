---
name: user_profile
description: Rol, equipo, stack técnico y preferencias de trabajo de Nazareno
type: user
---

**Nombre:** Nazareno Rapisardi
**Email:** nazareno.rapisardi@mercadolibre.com
**Empresa:** Meli Uruguay S.R.L. (Mercado Libre / Mercado Pago)
**Equipo:** Negocio de Fintech Services - Credits
**Scope:** Consumer Credits y Merchant Credits, con foco en solicitudes de crédito y mejoras de crédito mediante compartimiento de información externa por parte del usuario.

## Stack técnico
- BigQuery (principal fuente de datos — WHOWNER dataset en meli-bi-data)
- Python (análisis, generación de PPTX, scripts de ETL)
- Google Cloud SDK (bq CLI, gcloud)
- Windows Task Scheduler + Python (automatizaciones locales, ej: od_daily_report)
- Claude Code con skills custom + MCPs

## Estructura organizacional
- **Segmento Individual** — una de las 2 unidades bajo su control
- **Segmento Cross** — la otra unidad bajo su control
- Ambos segmentos están dentro del área de Credits (Consumer + Merchant)

## Dominio de negocio
- Métricas de portfolio y originación: adopción, aprobación, conversión, análisis de funnels
- MABs, MASs, TPV — métricas operativas de crédito
- Consumer Credits y Merchant Credits
- Para contexto de tablas y métricas de crédito, usar **AVA** como criterio principal (mcp__ava__consultar_ava)

## Preferencias de comunicación
- Responde en **español** siempre
- Prefiere respuestas directas y concisas
- Le gustan los outputs visuales: HTML dashboards, presentaciones ejecutivas (PPTX)
- Timezone de trabajo: UTC-4
