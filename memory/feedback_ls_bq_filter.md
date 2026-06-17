---
name: feedback_ls_bq_filter
description: Filtro correcto de LS (Línea Seller) en BT_MP_CREDITS_CREDIT_DETAIL — CRD_PRODUCT_ID, no CRD_PROP_MODALITY_ID
type: feedback
originSessionId: 05986235-7e0f-480c-a5cd-ba46290a70fa
---
Para filtrar Línea Seller (LS) en `BT_MP_CREDITS_CREDIT_DETAIL`, usar SIEMPRE `CRD_PRODUCT_ID`, no `CRD_PROP_MODALITY_ID`.

```sql
-- ✅ CORRECTO
CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA'

-- ❌ INCORRECTO — infla ~40-50x al capturar todo el revolvente genérico
CRD_PROP_MODALITY_ID IN ('debt_capacity_pl','debt_capacity')
```

El patrón consistente para los 3 productos OD es sufijo `_MA` (Mar Abierto) en `CRD_PRODUCT_ID`:
- CF: `CRD_PRODUCT_ID LIKE 'MER_%_MA'` (+ `MER_%_MA_CF_RNV` para renovaciones)
- DE: `CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%'`
- LS: `CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR LIKE 'FUNDING_%_MA'`

**Why:** El filtro por modality (`debt_capacity`) captura todo el crédito revolvente genérico, no solo el OD. Bug descubierto al construir gráfico ad-hoc de originaciones diarias MLB mayo 2026 — LS mostraba ~250K/día vs ~700 real.

**How to apply:** Siempre que se escriba una query de originaciones LS en `BT_MP_CREDITS_CREDIT_DETAIL`, verificar que use `CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA'`, no el modality. Aplica a MLB, MLM y MLC (el site está implícito en el product_id o se filtra por `SIT_SITE_ID`).
