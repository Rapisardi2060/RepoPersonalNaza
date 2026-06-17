---
name: Share of Wallet GTW — Clasificación POS (TCMP / Broad Data / Outros)
description: Tablas, campos y lógica BQ para clasificar transacciones de gateway en 3 mundos según si la tarjeta pertenece al ecosistema MP. Incluye resultados de referencia marzo 2026.
type: reference
originSessionId: 7adefb83-4ca6-42f1-8ec9-bc8d126d3707
---
## Qué cubre

Análisis de **Share of Wallet en transacciones de tarjeta** (POS y Online) a partir del gateway de pagos. Clasifica cada transacción en 3 grupos mutuamente excluyentes.

## Los 3 Grupos (precedencia: TCMP > Broad Data > Outros)

| Grupo | Señal BQ |
|-------|----------|
| **TCMP** | BIN match en `LK_FRD_BINES.BANK_MAP` o `LK_VU_CARD_TYPE.CARD_ISSUER_TAG` → regex `MERCADO\s*PAGO\|^MP$` |
| **Broad Data** | `card_number_id` match en `LK_CARD_OWNER_PRINCIPAL` → card_owner_id no nulo |
| **Outros** | Sin match en ninguno de los dos |

## Tablas clave

| Tabla | Rol |
|-------|-----|
| `BT_GTW_TRANSACTIONS` | Fuente principal — card_number_id, amount, status, payment_id |
| `BT_MP_PAY_PAYMENTS` | Aporta buyer_id y tipo canal (pos_payment=Offline) |
| `LK_CARD_OWNER_PRINCIPAL` | Vínculo card → usuario MP (corazón del Broad Data) |
| `LK_GTW_CARD` | card_number_id → BIN |
| `LK_FRD_BINES` | BIN → BANK_MAP (nombre emisor) |
| `LK_VU_CARD_TYPE` | BIN → CARD_ISSUER_TAG (alternativo) |

**Join key transactions↔payments:** `GTWT_PAYMENT_ID = PAY_PAYMENT_ID AND gtwt_creation_date = pay_move_date` (doble condición obligatoria)

## Campos nested críticos

- `t.GTWT_TRANSACTION_CARD.number_id` — card_number_id (nested)
- `gtw.GTW_CR_CARD_NUMBER.BIN` — BIN (nested, SAFE_CAST a INT64)
- `CUS_CUST_ID_BUY` en BT_MP_PAY_PAYMENTS es STRING → SAFE_CAST a INT64

## Lógica CASE

```sql
CASE
  WHEN ii.is_tcmp = TRUE              THEN 'TCMP'
  WHEN co.card_owner_id IS NOT NULL   THEN 'Broad Data'
  ELSE                                     'Outros'
END AS grupo
```

`is_tcmp`:
```sql
REGEXP_CONTAINS(
  UPPER(COALESCE(frd.BANK_MAP, vuc.CARD_ISSUER_TAG, '')),
  r'MERCADO\s*PAGO|^MP$'
) AS is_tcmp
```

## Métricas de output

| Métrica | Cálculo |
|---------|---------|
| `tpn` | `COUNT(DISTINCT gtwt_transaction_id)` |
| `tpv` | `SUM(gtwt_amount)` |
| `share_tpn_pct` | `ROUND(SAFE_DIVIDE(tpn, total_tpn) * 100, 2)` |
| `share_tpv_pct` | `ROUND(SAFE_DIVIDE(tpv, total_tpv) * 100, 2)` |

> Los totales agrupan por `(mes, sit_site_id, canal)` — el share es **intra-país e intra-canal**.

## Filtros habituales

- Solo POS: `WHERE b.canal = 'Offline'` (`PAY_OPERATION_TYPE_ID = 'pos_payment'`)
- Solo Online: `WHERE b.canal = 'Online'` (`'regular_payment'`, `'recurring_payment'`)
- Cambio de período: modificar `date_from` / `date_to` en `date_params` (aplica a ambas tablas BT_)

## Gotchas críticos

1. `GTWT_TRANSACTION_CARD.number_id` es nested — acceder como `t.GTWT_TRANSACTION_CARD.number_id`, no como columna plana.
2. Join transactions↔payments requiere **doble condición** (payment_id + fecha) — sin la fecha el join explota en volumen.
3. `CUS_CUST_ID_BUY` es STRING → siempre `SAFE_CAST(...AS INT64)`.
4. `GTW_CR_CARD_NUMBER.BIN` es nested y puede fallar el cast → usar `SAFE_CAST(...AS INT64) IS NOT NULL` como filtro.
5. `is_tcmp` necesita `COALESCE(frd.BANK_MAP, vuc.CARD_ISSUER_TAG, '')` — algunas BINs solo tienen info en una de las dos tablas.
6. Share es **intra-canal** — un mismo grupo puede tener share X% en Online e Y% en Offline porque los denominadores son distintos.
7. `LK_CARD_OWNER_PRINCIPAL` no tiene partición temporal — es lookup estática, **no filtrar por fecha**.

## Extensiones comunes

- **Segmento de usuario**: joinear `cus_cust_id_buyer` con tablas de segmentación (NISE, buyers segment).
- **Red de tarjeta**: usar `LK_VU_CARD_TYPE.CARD_BRAND` para separar Visa / Mastercard / Amex dentro de Broad Data.
- **Serie temporal**: cambiar `DATE_TRUNC(..., MONTH)` por `WEEK` o día.
- **Drill-down por comercio**: agregar `gtwt_seller_id` (verificar disponibilidad en BT_GTW_TRANSACTIONS).

## Resultados de referencia — POS marzo 2026

| País | TCMP TPV | Broad Data TPV | Outros TPV | Total TXs |
|------|----------|----------------|-----------|-----------|
| MLA | 0.33% | **53.28%** | 46.39% | 52.7M |
| MLB | ~0% | 25.58% | 74.42% | 215.3M |
| MLC | ~0% | 30.68% | 69.32% | 81.4M |
| MLM | ~0% | 23.36% | 76.64% | 94.7M |

> TCMP es marginal en POS (<1%) en todos los países. MLA es el outlier: Broad Data captura >50% del TPV.

## Documento completo

`C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\open-data-catalog\SOW_POS_CLASSIFICATION.md`
