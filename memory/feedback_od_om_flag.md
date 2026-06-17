---
name: feedback_od_om_flag
description: CF/DE son productos no canales OD — OM_FLAG=True define OD genuino en BT_VU_PROPOSAL
type: feedback
originSessionId: 63738682-6bda-4d07-977e-c8122906010b
---
CF (Crédito Fijo) y DE (Dinero Express) son **productos crediticios**, no canales de adquisición. No son sinónimos de Open Data.

Lo que define si una propuesta es Open Data genuino es `OM_FLAG = True` en `BT_VU_PROPOSAL` (flujo Open Market). `OM_FLAG = False` = prescored tradicional.

**Why:** Análisis mezclaban audiencia OD y prescored al filtrar solo por producto, inflando el universo y distorsionando approve rates.

**How to apply:** Siempre filtrar `OM_FLAG = True` en BT_VU_PROPOSAL para análisis de Open Data Sellers. Para primera consulta OD: `ROW_NUMBER() OVER (PARTITION BY CUS_CUST_ID ORDER BY CRD_PROP_CREATION_DT) = 1` donde `OM_FLAG = True`. Aprobación: `CRD_PROP_STATUS IN ('APPROVED')` vs `'CANCELLED'`, `CURRENT_FLAG = True`.

Primera consulta vs recurrente también disponible en `DM_MP_CRD_OPEN_DATA_DASHBOARD` via `CC_TRAFICO_PREV_EVALUATION_ID` (NULL = primera, NOT NULL = recurrente).
