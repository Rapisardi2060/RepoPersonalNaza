---
name: reference_opf_bq_schemas
description: Schemas BQ de BT_CRD_BURO_CREDITO_OPT_IN y BT_CRD_OM_APPLICATIONS para análisis OPF consumer BNPL
type: reference
originSessionId: f99f920c-79b4-4141-9c05-7392a8de10fd
---
## BT_CRD_BURO_CREDITO_OPT_IN
- **Partición:** `OPT_IN_DATE` (DATE)
- **Join key:** `CUS_CUST_ID` (NUMERIC)
- **Filtro iniciativa:** `OPT_IN_INITIATIVE = 'consumer-open-sea'` (para BNPL consumer)
- **Site:** `SIT_SITE_ID` (STRING)
- Otros campos: `OPT_IN_NAME`, `CHECKPOINT_ID`, `PLATFORM`, `AUD_INS_DTTM`, `AUD_UPD_DTTM`

⚠️ `OPT_IN_DATE` es DATE (sin hora) — no usar TIMESTAMP_DIFF para calcular ventanas; usar DATE_DIFF en días.

## BT_CRD_OM_APPLICATIONS
- **Sin partición** → full scan; filtrar por `AUD_INS_DT` (DATE) como pseudo-filtro si hace falta reducir costo
- **Join key:** `CUS_CUST_ID_BORROWER` (NUMERIC) — NO es `CUST_ID`
- **Status:** `STATUS` (STRING) — valores: `'rejected'`, `'approved'`, `'started'`, `'data_sent'`, `'error'`
- **Fecha:** `DATE_CREATED` (DATETIME)
- **Tipo de crédito:** `CRD_PROP_ID` (consumer), `CCARD_PROP_ID` (credit card), `CRD_PROP_ID_MERCHANT` (merchant)
- Otros: `SIT_SITE_ID`, `FLOW_ID`, `FLOW_RESOLUTION`, `SOURCE_PLATFORM`, `SOURCE_CHANNEL`, `EVALUATION_ID`, `PREV_EVALUATION_ID`

## Hallazgos Q6 OPF post-rechazo (MLB, 12m a Abr-2026)
- Total OPF consumer-open-sea: ~23.8K
- Con rechazo previo (<1d): 19.861 (83.35%)
- Aprobados ≤72hs: 84 (0.42%)
- Aprobados ≤5d: 94 (0.47%)
- Aprobados ≤30d: 580 (2.9%)
- Aprobados ≤90d: 1.352 (6.8%)
- Conclusión: OPF consent en BNPL **no activa re-evaluación automática inmediata**
