---
name: Tabla y campo para cartera activa Consumer Credits
description: CRD_CREDIT_FINISH_DATE_ID en BT_MP_CREDITS_CREDIT_DETAIL permite derivar cartera activa sin necesidad de DM_CRD_PORTFOLIO
type: reference
originSessionId: e54ffb8b-463b-449e-8f49-c5ffa3956d7c
---
Para obtener "cartera activa" (créditos vigentes en un punto en el tiempo) de Consumer Credits MLB:

## Opción A — BT_MP_CREDITS_CREDIT_DETAIL (recomendada para Consumer)
Crédito activo en fecha X si:
- `CRD_CREDIT_CREATION_DATE_ID <= X`
- `(CRD_CREDIT_FINISH_DATE_ID IS NULL OR CRD_CREDIT_FINISH_DATE_ID > X)`

Ventaja: incluye `CRD_PRODUCT_ID` para clasificar PL/BNPL. USD disponible (`CRD_CREDIT_AMOUNT_USD`).
Scan recomendado: `CRD_CREDIT_CREATION_DT_ID BETWEEN 2022-01-01 AND 2026-xx-xx` para cubrir créditos PL de hasta 36 meses.

## Opción B — DM_CRD_PORTFOLIO
Snapshot diario de cartera. Partición: `TIM_DAY` (DATE). Campo estado: `CRD_STATUS_AT_PHOTO_TIME` (CREDITED/ON_TIME/OVERDUE/DEFAULTED/FINISHED/CANCELLED/ANNULLED). Tiene `REMAINING_CAPITAL` (saldo pendiente en moneda local, no USD).
**Nota:** descripción dice "Argentina" pero tiene `SIT_SITE_ID` — cubre todos los sites. Peso: 55K GB lógicos, scannear por `TIM_DAY` específico es eficiente.

## Join key entre ambas
`DM_CRD_PORTFOLIO.CRD_CREDIT_ID = BT_MP_CREDITS_CREDIT_DETAIL.CRD_CREDIT_ID`

## Patrón para cartera activa mensual (12 snapshots)
```sql
CROSS JOIN UNNEST([DATE('2025-04-30'), ...]) AS snap_date
WHERE creation_date <= snap_date AND (finish_date IS NULL OR finish_date > snap_date)
```
Pre-filtrar con `finish_date IS NULL OR finish_date >= DATE('2025-04-30')` para reducir el volumen antes del CROSS JOIN.
