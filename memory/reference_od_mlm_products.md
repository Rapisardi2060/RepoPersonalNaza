---
name: Productos OD MLM — códigos y curvas BQ
description: Códigos de producto Consumer Credits MLM para análisis de Open Data, con datos de recurrencia y cross-sell PL observados (AVA thread fff2ba89, cohorte Abr-2023 a Mar-2024)
type: reference
originSessionId: d488d9e4-7748-4850-b0d9-e9691c1195bb
---
## Productos Consumer Credits MLM (para análisis OD)

| Código | Nombre | Estado | Incluir en proyecciones |
|---|---|---|---|
| `MA_CON_MLM` | Crédito Mar Abierto MLM (activo) | Activo | Sí |
| `MICRO_MA_CON_MLM` | Crédito Mar Abierto MLM micro (legacy) | Descontinuado | Sí — tiene historia relevante |
| `PER_CON_MLM_1` | Personal Loan MLM | Activo | Toggle separado |
| `CON_MLM_DE` | Dinero Express MLM | Activo | Excluir (mismo criterio que MLB) |

## Filtros BQ para simulador (Opción B — sin doble conteo)

**BNPL-OD base:**
```sql
CRD_CREDIT_TYPE = 'CONSUMER' AND SIT_SITE_ID = 'MLM'
AND CRD_PRODUCT_ID != 'PER_CON_MLM_1'   -- excluye PL
-- incluye MA_CON_MLM + MICRO_MA_CON_MLM
```

**PL cross-sell (toggle):**
```sql
CRD_PRODUCT_ID = 'PER_CON_MLM_1'
```

## Parámetros observados BQ (AVA thread fff2ba89, cohorte Abr-2023 a Mar-2024, n=1.02M)

**BNPL-OD (excl. PL):**
- CC_RECURRENCE M12 = 10.27x, M24 = 15.19x
- Ticket 1er crédito: $34.12 USD
- Composición: 62% MA_CON_MLM + 24% MICRO_MA_CON_MLM (+ 14% PL en total consumer)

**PL cross-sell (PER_CON_MLM_1):**
- Adopción M12 = 12.81%, M24 = 23.23%
- Ticket: $85.03 USD
- Créditos/user cross-sold: 5.19 a 12M, 9.90 a 24M
- Validación: BNPL(10.27) + PL/cohort(0.66) = 10.93 ≈ total(10.94) ✓

## Equivalentes MLB

| MLM | MLB |
|---|---|
| `MA_CON_MLM` | `MA_CON_MLB` |
| `MICRO_MA_CON_MLM` | `MICRO_MA_CON_MLB` |
| `PER_CON_MLM_1` | `PER_CON_MLB_1` |
| `CON_MLM_DE` | `CON_MLB_DE` |
