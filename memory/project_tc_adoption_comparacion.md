---
name: TC Adoption Comparacion
description: Dashboard HTML de brecha de adopción TC MLB vs MLM — 4 tabs, scripts BQ, análisis de audiencia
type: project
originSessionId: 8f7a445a-2a04-44c5-899c-7555a2a91692
---
Dashboard interactivo de análisis de brecha de adopción TC entre MLB (Brasil) y MLM (México). Publicado en Grid. Datos refreshables via scripts BQ en TOOLS/.

**Grid doc_id:** `01KNMAVRTMS5VP2DBARCVB8SAM`
**URL:** https://grid.adminml.com/d/01KNMAVRTMS5VP2DBARCVB8SAM/view
**Archivo local:** `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/tc-adoption-comparacion/adopcion-tc-open-data.html`
**Versión actual:** v13.0 (2026-04-23) — Rename Adopción→Activación + Toggle Behaviour MLM funcional + Emitidas Oct/Nov/Dic MLM

**Why:** Análisis comparativo MLB vs MLM del colapso de adopción TC en MLM desde Dic-25. Dashboard tipo consultoría con análisis de gap multi-dimensional.

**How to apply:** Cuando el usuario pida cambios, releer este archivo. Los datos se refreshean con `refresh_dashboard_data.py` + `process_dashboard_refresh.py`. El HTML tiene datos hardcodeados que se reemplazan manualmente.

---

## Estructura del dashboard v12.2 (4 tabs)

1. **Tab Aprobación**: KPIs comparativos MLB|MLM|Gap, funnel Oct-25→Mar-26 side-by-side, volumen aprobados chart, conversión Aprob→Emit chart, placement MLB, NISE comparativo stacked bars MLB|MLM + delta table
2. **Tab Audiencia** (nuevo v12.2): Tabla resumen comparativa 6 métricas, avg límite USD (líneas divergentes), distribución límite stacked MLB|MLM, score distribution MLB|MLM, OPF callout (0% vs 50%), rating composición MLB|MLM, NISE composición MLB|MLM, síntesis con 3 insights
3. **Tab Adopción**: KPIs de brecha (6 cards), cohort evolution, gap evolution, MoM change, rating temporal (heatmap lines), shared ratings B1/B2/B3, placement separado MLB|MLM, NISE gap + tabla, crédito límite con selector mensual + gap, heatmap Rating×Cohort, heatmap NISE×Cohort (MLB|MLM|GAP), insights
4. **Tab Definiciones**: Metodología, fuentes, glosario

## Hallazgos clave (datos 2026-04-15)

- Oct-25: adopción idéntica (66.5% = 66.5%, gap 0pp)
- Feb-26: gap 19.0pp (MLB 57.2% vs MLM 38.2%)
- Dic-25→Ene-26: mayor salto (+11.2pp de gap en un mes)
- La brecha es por caída de MLM (-28.3pp) no por mejora de MLB (-9.3pp)
- MLM abrió compuertas: +85% vol, -32% límite, 0% OPF, SD 35%
- MLB hizo lo opuesto: -47% vol, +30% límite, OPF 50%
- PLATINUM: único tier donde MLM adoptaba MÁS que MLB (gap negativo hasta Dic-25)
- BRONZE: mayor gap (27pp en Feb-26)
- Crédito límite: gap converge de 40pp ($0-99) a 2pp ($900+)

## Scripts BQ (en TOOLS/)

| Script | Qué hace |
|--------|----------|
| `refresh_dashboard_data.py` | Refresh completo: cohort, rating heatmap, placement, NISE, credit limit |
| `process_dashboard_refresh.py` | Procesa JSON del refresh → JS arrays para copiar al HTML |
| `run_mlm_profile_analysis.py` | Perfil MLM: avg metrics, limit dist, score dist, rating dist |
| `run_mlb_profile_analysis.py` | Perfil MLB: ídem |
| `run_nise_monthly.py` | Adopción por NISE × mes para ambos sites |
| `run_funnel_extended.py` | Funnel aprobados+emitidos desde Oct-25 |
| `run_credit_limit_monthly.py` | Crédito límite mensual por bucket (selector de cohort) |

## Tablas fuente

- `DM_MP_OPEN_DATA_GROUPED` — TIPO_PRODUCTO='CREDIT CARD', múltiples TIPO_QUERY
- `DM_MP_CCARD_OPEN_DATA_DASHBOARD` — nivel usuario, flags TC, score, límite
- `BT_CRD_OM_APPLICATIONS` — aplicaciones TC (funnel)
- `BT_CCARD_PROPOSAL` — propuestas TC (funnel emitidas)

## v13.0 (2026-04-23) — Cambios

### Terminología
- **Adopción** → **Activación** (primera compra con TC ≤30d desde emisión). Rename aplicado en todos los títulos, KPIs, ejes Y y labels visibles (IDs internos como `mainNav-adopcion` sin cambios).
- **Emisión** = tarjeta emitida (TC_USO_FLAG_ADOPCION=1) — ahora denominador del toggle Behaviour.

### Toggle Rating Mode (fix semántico)
- Antes: Gran Data ↔ Behaviour cambiaba MLB también (incorrecto — MLB no tiene Gran Data).
- Ahora: toggle afecta SOLO MLM. MLB siempre muestra Character.
- Modo **Gran Data (MLM)**: data original del heatmap (denom=APROBADOS, rates 25-50%).
- Modo **Behaviour MLM**: modelo `consumers_character_credit_card` via `BT_CRD_CREDITS_RISK_SCORING`+`CC_PARAM_CUTOFFS` (denom=EMITIDOS, rates 55-78%).

### Query Behaviour MLM
- Ver `scratch/bq_query_beh_mlm.sql`. Usa PREV_EVALUATION_ID join con `LK_CRD_OM_EVALUA_CONDITION_CREDIT_CARD` + scoring join via `BT_CRD_CREDITS_RISK_SCORING` para `consumers_character_credit_card`.
- Output en `scratch/bq_out_beh.txt`. Ratings principales (con datos 6 meses): D2, D3, D1, E1, B3, E3, E2, B2, F1, F2, B1, H, SD. Threshold aplicado: emit<50 → null.

### Funnel Emitidas MLM Oct/Nov/Dic-25
- Fuente: `DM_MP_CCARD_OPEN_DATA_DASHBOARD` (FLAG_TC_USO=1, TC_USO_FLAG_ADOPCION=1)
- Oct-25: 6.613 (61.6% conv) · Nov-25: 6.380 (61.7%) · Dic-25: 7.095 (54.7%)
- Caída post-Dic-25 a 46-48% coincide con deterioro general funnel MLM
