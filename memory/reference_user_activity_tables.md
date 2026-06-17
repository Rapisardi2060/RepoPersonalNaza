---
name: Tablas BQ de actividad de usuario (MAU MP, Buyer ML)
description: Tablas para medir si un usuario sigue activo en MercadoPago (MAU) o MercadoLibre (buyer) — util para analisis de churn
type: reference
---

## MAU MercadoPago

| Tabla | Uso | Join key | Temporal |
|---|---|---|---|
| `DM_MP_SUMMARY_FINTECH_CORE` | Actividad fintech usuario-dia. Liviana. | `CUS_CUST_ID` + `TIM_MONTH_ID` (YYYYMM) | Diaria/mensual |
| `BT_MP_MAUS_DETAIL` | Detalle MAU con 300+ KPIs por flujo (QR, P2P, TEF, etc.) | `CUS_CUST_ID` + `TIM_MONTH_ID` | Mensual |
| `DM_MKT_MP_ACTIVE_USERS` | Usuarios activos MP con flujo de transaccion | `CUS_CUST_ID` + `TIM_DAY` + `FLOW` | Diaria |

**Para saber si es MAU (si/no):** usar `DM_MP_SUMMARY_FINTECH_CORE` con `METRICA = 'MAU_IN_APP'`. Es la mas eficiente.

## Buyer MercadoLibre

| Tabla | Uso | Join key | Temporal |
|---|---|---|---|
| `BT_CORP_MKTPL_ACC_BuyersSegmentation_PH` | Segmentacion historica buyers ML | `BUYERS_BOTH` (= CUS_CUST_ID), `SITES_BOTH` | Mensual (`PERIOD_FREEZE` = fin de mes) |
| `BT_CORP_MKTPL_ACC_BuyersSegmentation` | Snapshot actual (sin historial) | `BUYERS_BOTH` | Solo foto actual |

**Notas clave:**
- En BuyersSegmentation_PH, la columna de join es **BUYERS_BOTH** (no BUYER_ID que aparece vacia)
- El site es **SITES_BOTH** (no SIT_SITE_ID)
- `BUYER_TYPE`: New_B2C, Constant_2Y, Churn_B2C, New_B2B, Churn_B2B
- `PERIOD_FREEZE` disponible desde Jun-2025
- Para saber si es buyer activo: filtrar `BUYER_TYPE NOT LIKE 'Churn%'`

## Fuente

Descubierto via AVA MCP (14-Apr-2026, thread d0a6419a). Validado con queries reales en el analisis OD Value Analysis.
