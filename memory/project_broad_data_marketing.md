---
name: Broad Data Marketing — Buyer Profile Inventory
description: Proyecto de análisis de Broad Data para marketing: inventario de campos BQ disponibles para construir perfiles de compradores a partir de transacciones POS y Online. HTML publicado en Grid.
type: project
originSessionId: 8aaf0758-b6c3-4c32-8a9d-9cb91664252c
---
## Descripción

Inventario exhaustivo de campos BigQuery disponibles para construir un **perfil del comprador** a partir de sus transacciones de gateway (POS y Online). El objetivo es entender qué información se puede recabar sobre un comprador en base a sus transacciones, para uso en marketing/segmentación.

**Why:** Mapear hasta qué punto es posible construir un perfil de comprador usando los datos de transacciones del gateway, sin depender exclusivamente del CUS_CUST_ID_BUY.

**How to apply:** Antes de armar cualquier análisis de segmentación o audiencia basada en transacciones POS, consultar este inventario para saber qué campos están disponibles por país.

## Deliverable

- **Archivo:** `PROJECTS/open-data-catalog/BUYER_PROFILE_INVENTORY.html`
- **Grid doc_id:** `01KQW6Q1X2GNK09E0D1ZGRT03R`
- **URL:** https://grid.adminml.com/d/01KQW6Q1X2GNK09E0D1ZGRT03R/view

## Estructura del inventario

11 dimensiones del perfil de comprador:
1. 🕐 Temporal — fecha, hora, derivados
2. 💰 Monetario — montos bruto/neto/impuestos, fees
3. 📡 Canal — POS / online / app / producto MP
4. 🏪 Comercio / Seller — MCC, nombre, segmento, canal de alta
5. 📍 Ubicación del comercio — ciudad, estado, CP (en tx y en seller master)
6. 💳 Tarjeta — red, tipo, BIN, banco emisor, marca
7. 👤 Identidad del comprador — cus_cust_id, nombre, DNI/CPF
8. 🖥️ Dispositivo POS — tipo terminal, modo ingreso, POS_ID, STORE_ID
9. 🔌 Red / Adquirente — processing mode (aggregator vs gateway)
10. 💸 Contexto financiero — cuotas, PSJ, costo financiero, cupones
11. 📦 Otros — estado del pago, marketplace, order_id, adquirente, red procesadora, serial device

## Tablas principales

- `BT_GTW_TRANSACTIONS` — fuente gateway
- `BT_MP_PAY_PAYMENTS` — pagos MP (buyer_id, tarjeta, canal, POS)
- `DM_MP_GVA_AUTHORIZATION` — ubicación del comercio en la transacción
- `BT_MP_SELLERS_FAST_INFO_360` — ficha maestra del seller (MCC, segmento, dirección)
- `LK_FRD_BINES + LK_VU_CARD_TYPE` — banco emisor y marca desde BIN
- `LK_CARD_OWNER_PRINCIPAL` — vincula tarjeta a cuenta MP (Broad Data)

## Cobertura por país

- **ALL** disponible para la mayoría de campos (tablas BT_ son multi-site)
- MCC descripción inglés: MLB 57%, MLA 51%, MLM 35%, MLC 38%
- Dirección seller master: MLB 19%, MLM 14%, MLA 8%, MLC 6% (cobertura baja)

## Gaps críticos

- ❌ Lat/Long del POS — no existe en ninguna tabla
- ❌ Dirección exacta del comercio — solo ciudad + CP
- ❌ MCC descripción en español para MLA/MLC — requiere lookup externo ISO 18245
- ❌ Empleados del seller — datos sucios
