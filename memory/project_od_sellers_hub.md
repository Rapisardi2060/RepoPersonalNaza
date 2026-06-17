---
name: project_od_sellers_hub
description: od-sellers-hub repo clonado — path local, AGENTS.md como fuente primaria para OD Sellers, hook git pull automático
type: project
originSessionId: bdea4c2e-a7a9-4027-a4bb-34595140e51f
---
Repo `od-sellers-hub` — **clone canónico:** `C:\Users\nrapisardi\repos\od-sellers-hub` (2026-04-08). Hay un segundo clone accidental en `C:\Users\nrapisardi\CLAUDE TOOLS\REPOS GIT\od-sellers-hub` — ignorar para uso real, solo usar el canónico.

**Why:** Centralizar el conocimiento del equipo OD Sellers para que Claude lea contexto de tablas, métricas y patrones SQL sin explicaciones manuales cada vez.

**How to apply:** Ante cualquier pregunta sobre OD Sellers, leer primero `C:\Users\nrapisardi\repos\od-sellers-hub\AGENTS.md` (está en la raíz, no en subcarpeta). Contiene tablas principales, filtros SQL por producto (CF/DE/LS) y patrones críticos para evitar errores comunes.

## Detalles técnicos

- **AGENTS.md path (canónico):** `C:\Users\nrapisardi\repos\od-sellers-hub\AGENTS.md` (en la raíz del repo)
- **Segundo clone (accidental):** `C:\Users\nrapisardi\CLAUDE TOOLS\REPOS GIT\od-sellers-hub` — no usar como referencia
- **Estructura real del repo:** carpetas 01_scripts, 02_negocio, 03_experiencia, 04_metodologia, 05_sql, 06_reporte_templates, 07_analisis_adhoc, 08_proyectos, 09_porotos
- **Contenido clave (2026-04-22):** nuevo proyecto `08_proyectos/external_provider/Mastercard/MLB/`, tablas `BT_OD_UPSELL_CF/DE`, `BT_OD_NEW_OFFER_CF/DE`, `LK_MP_MAUS_SEGMENTATION`, `FINAL_MERCH_MARK`; skills `.claude/commands/grid-skill`, `monthly-report`, `slack-reader`
- **Hook activo:** `UserPromptSubmit` en `~/.claude/settings.json` corre `git pull` automático al detectar `od.sellers|open.data.sellers`
