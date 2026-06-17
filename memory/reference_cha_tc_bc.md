---
name: CHA TC BC — Behaviour Rating para TC
description: Tabla y join para obtener el rating Character × Bureau Credit (CHA TC BC) en el flujo TC de Mar Abierto. Solo disponible para MLB.
type: reference
originSessionId: a9bb66b1-de06-4532-aaf2-444d592dde70
---
## CHA TC BC — Behaviour Rating para TC

**Tabla:** `meli-bi-data.WHOWNER.LK_CRD_OM_EVALUA_CONDITION_CREDIT_CARD`
**Campo clave:** `PREV_RATING` (STRING) — rating combinado Character × Bureau Credit

### Join correcto

```sql
FROM BT_CRD_OM_APPLICATIONS app
LEFT JOIN LK_CRD_OM_EVALUA_CONDITION_CREDIT_CARD lk
  ON CAST(app.EVALUATION_ID AS STRING) = CAST(lk.PREV_EVALUATION_ID AS STRING)
WHERE app.FLOW_ID = 'open_market_credit_card'
```

**IMPORTANTE:** el join es `EVALUATION_ID = PREV_EVALUATION_ID` (no al revés).

### Mapeo de ratings (CASE estándar del equipo)

```sql
CASE WHEN lk.PREV_RATING LIKE '%B1%' THEN 'B1'
     WHEN lk.PREV_RATING LIKE '%B2%' THEN 'B2'
     WHEN lk.PREV_RATING LIKE '%B3%' THEN 'B3'
     WHEN lk.PREV_RATING LIKE '%D1%' THEN 'D1'
     WHEN lk.PREV_RATING LIKE '%D2%' THEN 'D2'
     WHEN lk.PREV_RATING LIKE '%D3%' THEN 'D3'
     WHEN lk.PREV_RATING LIKE '%E1%' THEN 'E1'
     WHEN lk.PREV_RATING LIKE '%E2%' THEN 'E2'
     WHEN lk.PREV_RATING LIKE '%E3%' THEN 'E3'
     ELSE lk.PREV_RATING
END AS CHA_TC_BC
```

Ratings resultantes (MLB): ZZ, AC1, BD, BC3, BC2, B3, B2, B1, AA2, AA1

### Cobertura

| Site | Cobertura | Detalle |
|------|-----------|---------|
| MLB | ~17% de evaluados | Usuarios con evaluación previa (re-evaluados) |
| MLM | 0% | MLM no compra bureau credit (gran data) en flujo TC |

### Adoption rates por rating (Oct-25, MLB)

ZZ=72%, AC1=83%, BD=75%, BC3=75%, BC2=77%, B3=67%, B2=65%, B1=62%, AA2=59%, AA1=49%

### Dónde se usa

Toggle "Behaviour (BC)" en TC Adoption Comparacion v12.3 — secciones Rating Evolución y Heatmap.
Tabla del equipo que usa este campo: `SBOX_CREDITS_SB.RBA_RT_HISP_SOLICITUDES_TC_MA_MLM`.
