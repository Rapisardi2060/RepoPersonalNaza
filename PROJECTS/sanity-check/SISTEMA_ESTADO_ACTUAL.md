# SISTEMA_ESTADO_ACTUAL.md
*Última actualización: 2026-04-23 — Sanity Check #2*

---

## PROYECTOS ACTIVOS

| Nombre | Área | Estado | Última revisión |
|--------|------|--------|-----------------|
| META — Sanity Check | META | ACTIVO | 2026-04-23 |
| control-tower | TRABAJO | ACTIVO | 2026-04-23 |
| od_daily_report | TRABAJO | ACTIVO | 2026-04-23 |
| porotos-tracker | TRABAJO | ACTIVO | 2026-04-23 |
| unidentified_sellers | TRABAJO | ACTIVO | 2026-04-23 |
| bnpl-adopcion | TRABAJO | ACTIVO | 2026-04-23 |
| cc-ranking | TRABAJO | ACTIVO | 2026-04-23 |
| notepad-pro | TRABAJO | ACTIVO | 2026-04-23 |
| od-value-analysis | TRABAJO | ACTIVO | 2026-04-23 |
| od_strategic_reports | TRABAJO | ACTIVO | 2026-04-23 |
| open-data-catalog | DATOS | ACTIVO | 2026-04-23 |
| Broad_Data_Marketing | TRABAJO | ACTIVO | 2026-05-05 |
| [MLM-TC] Trafico Landings (Plata Model) | TRABAJO | ACTIVO | 2026-06-01 |
| roadmap-tc-bnpl | TRABAJO | ACTIVO | 2026-04-23 |
| slack-digest | TRABAJO | ACTIVO | 2026-04-23 |
| tc-adoption-comparacion | TRABAJO | ACTIVO | 2026-04-23 |
| od-sellers-opf | TRABAJO | ACTIVO | 2026-04-23 |

## PROYECTOS ARCHIVADOS

| Nombre | Área | Fecha archivo |
|--------|------|---------------|
| fury_ai-first-individuals-mlb | TRABAJO | 2026-03-27 |
| Analisis Pay To Learn MLM | TRABAJO | anterior |
| MLM Cards for Z's | TRABAJO | anterior |

## CARPETAS DE OUTPUTS (no son proyectos auditables)

| Carpeta | Descripción |
|---------|-------------|
| `PROJECTS/optimization-reviews/` | Outputs del skill `/optimization-review`. No requiere CLAUDE.md ni auditoría. |

---

## MEMORIAS

| Total archivos | 51 |
|---|---|
| Indexados en MEMORY.md | 51 |
| Sin indexar | 0 |

---

## SKILLS ACTIVOS (31)

| Skill | Uso principal |
|-------|---------------|
| `/data-catalog` | Descubrir tablas BQ en catálogo (usa datty MCP) |
| `/bigquery-meli` | Workflow estándar: SQL sobre tablas validadas por data-catalog |
| `/bigquery` | Workflow avanzado multi-contexto (no estándar Meli) |
| `/bigquery-setup` | Setup inicial del entorno BQ |
| `/executive-presentation` | Presentaciones con design system MercadoPago |
| `/gdrive-reader` | Crear/subir a Google Slides |
| `/html-builder` | Generar reportes HTML |
| `/publish-html` | Publicar HTMLs a GCS |
| `/auto-publish-html` | Mantener HTMLs publicados permanentemente |
| `/meeting-notes` | Resumen de reuniones |
| `/meeting-share-actions` | Compartir actions de reunión a Slack |
| `/daily-brief` | Brief diario / standup |
| `/weekly-digest` | Resumen semanal |
| `/optimization-review` | Auditoría del setup de Claude (trimestral) |
| `/create-ticket-web` | Crear tickets web |
| `/ensure-looker-access` | Gestión de accesos Looker |
| `/starmeup-performance-review` | Reviews de performance StarMeUp |
| `/manage-contexts` | Gestión de contextos para skill bigquery |
| `/grid-colaborativo` | Persistencia GRID.state en HTMLs embebidos en Grid |
| `/grid-sharing:grid` | Subir/compartir archivos vía Grid (Slack, Gmail, GCS) |
| `/claude-api` | Build/debug apps con Anthropic SDK |
| `/loop` | Repetir prompts o slash commands en intervalo |
| `/schedule` | Scheduling de agentes remotos con cron |
| `/pre-compact` | Verificación antes de /compact |
| `/simplify` | Review de código cambiado para calidad/eficiencia |
| `/less-permission-prompts` | Reducir prompts de permisos vía allowlist |
| `/keybindings-help` | Personalizar atajos de teclado |
| `/update-config` | Configurar settings.json / hooks del harness |
| `/init` | Inicializar CLAUDE.md en nuevo proyecto |
| `/review` | Review de pull request |
| `/security-review` | Security review de cambios pendientes |

---

## TOOLS / MCPs CONECTADOS

| MCP | Namespace | Uso |
|-----|-----------|-----|
| backend | fury_for_development, kvs, os, bigqueue, secrets | Fury platform services |
| genai_code_review | — | Code review automático |
| meli_appsec_codeguard | — | Security scanning |
| ava | — | Análisis métricas crédito MP (portfolio, originaciones, TPV) |
| datty | — | Búsqueda de tablas BQ en catálogo (configurado vía plugin conversational-analytics del Meli Marketplace) |

---

## AUTOMATIZACIONES

| Nombre | Frecuencia | Estado | Alerta en fallo |
|--------|-----------|--------|-----------------|
| od_daily_report | Lunes 9:00 SP | ACTIVO | Slack OK, sin email |
| od_strategic_reports | Lunes 10:00 + mensual | ACTIVO ⚠️ | Sin alerta — falló silenciosamente 2026-04-20 |
| slack-digest | Manual / scheduled | ACTIVO | Sin verificar |

---

## MÉTRICAS

- Total proyectos activos: 15
- Total proyectos archivados: 3
- Total memorias: 51
- Total skills: 31
- Total MCPs: 5
- Puntuación Sanity Check #2: 5/10 (2026-04-23)
