---
name: BNPL Adopción D0-D20 Dashboard
description: Dashboard de adopción acumulada Consumer Credits MLB por segmento (A/B/C/Total) y producto (BNPL/PL/AMBOS), cohorts Oct25-Mar26
type: project
---

Dashboard interactivo de curva de adopción acumulada D0→D20 para Consumer Credits en Brasil (MLB).

**Grid doc_id:** `01KNSZ89EZ7R94MVABA2JB5AHK`
**URL:** https://grid.adminml.com/d/01KNSZ89EZ7R94MVABA2JB5AHK/view
**Archivo local:** `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/bnpl-adopcion/bnpl-adopcion-d0d20.html`
**Query principal:** `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/bnpl-adopcion/bnpl_pl_d0d20.sql`

**Why:** Análisis pedido para entender en qué momento disminuye el incremento marginal de adopción por segmento de usuario.

**How to apply:** Si se pide actualizar o regenerar este dashboard, usar la query SQL como base y respetar las definiciones de tablas detalladas abajo.

## Definiciones clave

**Encendido (D0):**
- BNPL: `MIN(DATE(CRD_PROP_DATE_APPROVED_ID))` con `FLAG_PERSONAL_LOAN=0` → `BT_MP_CREDITS_PROPOSAL_DETAIL`
- PL: `MIN(SNAPSHOT_DT)` con `FLAG_PERSONAL_LOAN=1` → `DM_MP_CREDITS_PROP_BY_SNAPSHOT`

**Adopción:** primer crédito en `BT_MP_CREDITS_CREDIT_DETAIL` con `DATE(CRD_CREDIT_CREATION_DT_ID) >= fecha_encendido`

**Segmentación** (basada en 24 meses previos al inicio del período):
- A = sin propuestas ni créditos previos (primer encendido real)
- B = tuvo propuesta aprobada previa, nunca originó
- C = al menos un crédito originado previo

**Cohorts:** 6 meses cerrados (Oct-2025 → Mar-2026). Promedio simple entre cohorts.
**Lookback historial:** 30M atrás → 6M atrás (= 24M previos al inicio del período de cohorts)
**Filtros:** `SIT_SITE_ID='MLB'`, `CRD_CREDIT_TYPE='CONSUMER'`

## Universos (últimos 6 cohorts)
- BNPL total: ~15.8M usuarios
- PL total: ~8.8M usuarios (3.6M en últimos 3 meses)
- AMBOS: ~21.6M (deduplicado, fecha encendido más temprana)

## Notas
- Mar-2026 tiene ~10 días de madurez — métricas D10+ subestimadas para ese cohort
- PL tiene volumen irregular: Oct-Dic 2025 muy alto (~1M+/mes), Ene-Mar 2026 más bajo (~1M/mes con snapshot)
- `FLAG_PERSONAL_LOAN` NO existe en `BT_MP_CREDITS_CREDIT_DETAIL` — solo en proposals y snapshot
