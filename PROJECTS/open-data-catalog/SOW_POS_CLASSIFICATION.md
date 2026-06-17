# Share of Wallet POS — Clasificación de Transacciones

## Contexto

Análisis del **Share of Wallet en cobros POS** (Offline) para Mercado Pago.
Permite clasificar cada transacción de tarjeta en un POS en 3 mundos mutuamente excluyentes
según si la tarjeta pertenece al ecosistema MP o no.

**Período de referencia:** marzo 2026 (adaptable)
**Canales cubiertos:** Online (regular + recurring) y Offline (POS)
**Sites:** MLA, MLB, MLC, MLM

---

## Los 3 Mundos

| Grupo | Definición | Señal en BQ |
|-------|-----------|-------------|
| **TCMP** | Tarjeta de crédito/débito **emitida por Mercado Pago** | BIN match en `LK_FRD_BINES.BANK_MAP` o `LK_VU_CARD_TYPE.CARD_ISSUER_TAG` → regex `MERCADO\s*PAGO\|^MP$` |
| **Broad Data** | Tarjeta de **emisor externo** (Visa, MC, Amex, banco local) pero cuyo titular tiene cuenta MP y la usó en el marketplace | Card number match en `LK_CARD_OWNER_PRINCIPAL` → `card_owner_id` no nulo |
| **Outros** | Tarjeta de tercero **sin asociación a ninguna cuenta MP** | Sin match en ninguno de los dos anteriores |

> **Precedencia:** TCMP > Broad Data > Outros (en ese orden en el CASE).

---

## Tablas Involucradas

### Transacciones y Pagos

| Tabla | Alias en query | Propósito |
|-------|---------------|-----------|
| `meli-bi-data.WHOWNER.BT_GTW_TRANSACTIONS` | `t` | Transacciones a nivel gateway — incluye `card_number_id`, `amount`, `status` |
| `meli-bi-data.WHOWNER.BT_MP_PAY_PAYMENTS` | `p` | Pagos MP — aporta `cus_cust_id_buyer` (comprador) y `operation_type` para clasificar canal |

**Join key:** `GTWT_PAYMENT_ID = PAY_PAYMENT_ID` + `gtwt_creation_date = pay_move_date`

### Tablas de Lookup (no particionadas)

| Tabla | Propósito |
|-------|-----------|
| `LK_CARD_OWNER_PRINCIPAL` | Vincula `card_number_id` → `cus_cust_id` (dueño en MP). **Corazón del Broad Data.** |
| `LK_GTW_CARD` | Obtiene el **BIN** a partir del `card_number_id` |
| `LK_FRD_BINES` | Información del emisor por BIN — campo `BANK_MAP` |
| `LK_VU_CARD_TYPE` | Alternativa al emisor — campo `CARD_ISSUER_TAG` |

---

## Campos Clave

### BT_GTW_TRANSACTIONS
- `gtwt_creation_date` — partición (DATE)
- `gtwt_transaction_id` — ID de transacción (para COUNT DISTINCT)
- `sit_site_id` — país (MLA/MLB/MLC/MLM)
- `gtwt_amount` — monto
- `GTWT_TRANSACTION_CARD.number_id` — ID del número de tarjeta (campo nested)
- `GTWT_PAYMENT_ID` — FK hacia BT_MP_PAY_PAYMENTS
- `gtwt_status` — filtrar: `'approved', 'partially_refunded', 'totally_refunded'`

### BT_MP_PAY_PAYMENTS
- `pay_move_date` — partición (DATE)
- `PAY_PAYMENT_ID` — FK hacia BT_GTW_TRANSACTIONS
- `CUS_CUST_ID_BUY` — ID del comprador (STRING → SAFE_CAST a INT64)
- `PAY_OPERATION_TYPE_ID` — tipo de operación:
  - `'pos_payment'` → Offline (POS)
  - `'regular_payment'`, `'recurring_payment'` → Online

### LK_CARD_OWNER_PRINCIPAL
- `card_number_id` — join con `GTWT_TRANSACTION_CARD.number_id`
- `sit_site_id` — necesario en el join (mismo país)
- `cus_cust_id` — ID del dueño de la tarjeta en MP

### LK_GTW_CARD
- `GTW_CR_CARD_NUMBER_ID` — join con `card_number_id`
- `GTW_CR_CARD_NUMBER.BIN` — BIN (nested, castear a INT64)
- `cus_cust_id` — join con `card_owner_id` de LK_CARD_OWNER_PRINCIPAL

### LK_FRD_BINES / LK_VU_CARD_TYPE
- `BIN` / `CARD_BIN_ID` — join con el BIN extraído
- `BANK_MAP` / `CARD_ISSUER_TAG` — nombre del emisor (revisar COALESCE de ambos)

---

## Lógica de Clasificación (CASE)

```sql
CASE
  WHEN ii.is_tcmp = TRUE              THEN 'TCMP'
  WHEN co.card_owner_id IS NOT NULL   THEN 'Broad Data'
  ELSE                                     'Outros'
END AS grupo
```

Donde `is_tcmp` se calcula como:
```sql
REGEXP_CONTAINS(
  UPPER(COALESCE(frd.BANK_MAP, vuc.CARD_ISSUER_TAG, '')),
  r'MERCADO\s*PAGO|^MP$'
) AS is_tcmp
```

---

## Métricas de Output

| Métrica | Cálculo |
|---------|---------|
| `tpn` | `COUNT(DISTINCT gtwt_transaction_id)` — transacciones únicas |
| `tpv` | `SUM(gtwt_amount)` — monto total |
| `share_tpn_pct` | `ROUND(SAFE_DIVIDE(tpn, total_tpn) * 100, 2)` |
| `share_tpv_pct` | `ROUND(SAFE_DIVIDE(tpv, total_tpv) * 100, 2)` |

Los totales (`total_tpn`, `total_tpv`) agrupan por `(mes, sit_site_id, canal)` — el share es **dentro del mismo país y canal**.

---

## Filtros Habituales

Para analizar **solo POS** → agregar `WHERE b.canal = 'Offline'` al SELECT final.

Para analizar **solo Online** → `WHERE b.canal = 'Online'`.

Para cambiar el período → modificar `date_params`:
```sql
SELECT DATE('2026-01-01') AS date_from, DATE('2026-04-01') AS date_to
-- Ambas tablas BT_ necesitan el filtro de fecha en sus WHERE
```

---

## Gotchas Críticos

1. **`GTWT_TRANSACTION_CARD.number_id` es un campo nested** — acceder como `t.GTWT_TRANSACTION_CARD.number_id`, no como columna plana.

2. **Join de transactions + payments necesita doble condición**: `payment_id = PAY_PAYMENT_ID AND gtwt_creation_date = pay_move_date`. Sin la fecha el join explota en volumen.

3. **`CUS_CUST_ID_BUY` es STRING** en BT_MP_PAY_PAYMENTS — siempre usar `SAFE_CAST(...AS INT64)`.

4. **`GTW_CR_CARD_NUMBER.BIN` es nested y puede fallar el cast** — usar `SAFE_CAST(...AS INT64) IS NOT NULL` como filtro.

5. **`is_tcmp` necesita `COALESCE`** — algunas BINs tienen info en `LK_FRD_BINES` pero no en `LK_VU_CARD_TYPE` y viceversa.

6. **El share es intra-canal** — un mismo grupo puede tener share X% en Online y Y% en Offline porque los denominadores son distintos.

7. **LK_CARD_OWNER_PRINCIPAL no tiene partición temporal** — es una lookup estática; no filtrar por fecha.

---

## Extensiones Comunes

- **Agregar segmento de usuario**: joinear `cus_cust_id_buyer` con tablas de segmentación (NISE, buyers segment).
- **Agregar red de tarjeta**: usar `LK_VU_CARD_TYPE.CARD_BRAND` para separar Visa / Mastercard / Amex dentro de Broad Data.
- **Serie temporal**: cambiar `DATE_TRUNC(..., MONTH)` por `DATE_TRUNC(..., WEEK)` o por día.
- **Drill-down por comercio**: agregar `gtwt_seller_id` (verificar si disponible en BT_GTW_TRANSACTIONS).

---

*Última actualización: 2026-04-22 | Autor: Nazareno Rapisardi*
