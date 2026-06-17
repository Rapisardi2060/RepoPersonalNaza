---
name: Adoption BNPL
description: Dashboard ejecutivo MLB+MLM con toggle, análisis adopción BNPL por cohort/rating/NISE/monto/canal/OPF
type: project
originSessionId: cb8c8022-04be-496e-9825-7e513f415ec0
---
Dashboard completo de adopción BNPL Consumer Credits Open Data Individuals, con toggle MLB (Brasil) / MLM (México).

**Grid doc_id:** `01KPR3S15G7Z41AS7SB2FAHM1Y`
**URL:** https://grid.adminml.com/d/01KPR3S15G7Z41AS7SB2FAHM1Y/view
**Archivo local:** `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/bnpl-adoption-analysis.html`
**Período:** Abril 2025 – Abril 2026

**Why:** Análisis integral de adopción (≤30d desde solicitud aprobada) para Open Data Consumer Credits, con segmentación por OPF.

**How to apply:** Si se pide actualizar este dashboard, re-correr las queries BQ y actualizar los objetos JS `D.mlb` y `D.mlm` en el HTML. Ver definiciones de producto abajo.

## Definiciones producto

**MLB BNPL:** `CRD_PRODUCT_ID NOT IN ('PER_CON_MLB_1', 'CON_MLB_DE')` + `CRD_CREDIT_TYPE='CONSUMER'` + `CRD_CREDIT_SUBTYPE='CONSUMER'` + `SIT_SITE_ID='MLB'`
**MLM BNPL:** `CRD_PRODUCT_ID NOT IN ('PER_CON_MLM_1')` (sin Dinero Express en MLM) + `SIT_SITE_ID='MLM'`
**Adopción:** `DATE_DIFF(CRD_CREDIT_CREATION_DATE_ID, DATE(APP.DATE_CREATED), DAY) <= 30`
**Join clave:** `BT_CRD_OM_APPLICATIONS.CRD_PROP_ID = BT_MP_CREDITS_CREDIT_DETAIL.CRD_PROP_ID`
**Flujo:** `FLOW_ID = 'open_market_consumer'` + `STATUS = 'approved'` + `CRD_PROP_ID IS NOT NULL`
**OPF initiative:** `consumer-open-sea` en `BT_CRD_BURO_CREDITO_OPT_IN`

## KPIs clave (Apr2025-Apr2026)

**MLB:**
- 4.36M aprobados | 28.8% adopción ≤30d global | tasa promedio 27.4%
- Rating D/E + NISE BRONZE/SILVER = 55-58% (mejor segmento)
- Monto dominante: 100-200 BRL (70.3%), > 900 BRL cae a 31%
- credit_card_component | on_line = 56.5% (mejor canal)

**MLM:**
- 2.72M aprobados | 26.6% adopción ≤30d | tasa promedio 24.5%
- Rating SD (Sin Dato) = segmento dominante (2.5M+). Sin OPF.
- Monto dominante: 300-500 MXN (322K usuarios, 66.79%)
- credit_card_component | on_line = 66% (mejor canal)

## Hallazgo clave OPF (MLB)

- Con OPF previo: +15-30pp de adopción (46% vs 27%)
- OPF post-rechazo: 19,358 rechazados dan OPF mismo día, pero solo **17 aprobados en 72h** (0.09%). Pathway inactivo.

## Tablas fuente con caveats

- `BT_CRD_OM_APPLICATIONS`: NO particionada, date = `DATE_CREATED` (DATETIME), campo = `FLOW_ID` (no flow_id)
- `BT_MP_CREDITS_CREDIT_DETAIL`: NO particionada, date = `CRD_CREDIT_CREATION_DATE_ID`
- `BT_OD_SCORING_LOG`: solo cubre SELLERS_LINE (Merchants), NO Consumer Credits
- Para Rating×NISE en MLM sin timeout: usar `DM_MP_CRD_OPEN_DATA_DASHBOARD` (particionada por TIM_MONTH) como proxy
