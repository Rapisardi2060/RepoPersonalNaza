---
name: reference_opf_tables
description: Arquitectura de tablas Open Finance (OpF) en BQ — cuáles tienen TPV_TYPE/POS y cuáles no
type: reference
originSessionId: 63738682-6bda-4d07-977e-c8122906010b
---
## Tablas OpF y su estado (relevado 2026-04-22)

| Tabla | Tipo | Tiene TPV_TYPE/POS | Datos recientes |
|-------|------|--------------------|----------------|
| `BT_CRD_FIN_DATA_TX_IT_TAGGED_OPF` | Tagged | ✅ Sí | Max txn: 2026-02-03 ⚠️ |
| `BT_CRD_FIN_DATA_TX_TAGGED_UNIFICATED` | Tagged unificada | ✅ Sí (campos renombrados: `CRD_FIN_TPV_TYPE`, `CRD_FIN_DATA_BANK_NAME`) | Mismo corte: 2026-02-03 ⚠️ |
| `BT_MP_OPF_CAN_DATA_IN_ACC_TRAN` | Raw canónica | ❌ No (proxy parcial: `TRN_TRANSACTION_TYPE='cartao'`) | Datos hasta Abr 2026 ✅ |
| `BT_FDE_MAUS_OPF_ENRICHED_TRANSACTIONS` | Enriched | Parcial (`SPENDING_DASHBOARD_TAG`) | Datos hasta Abr 2026 ✅ |

## Situación del pipeline (en revisión)

Las tablas IT_TAGGED y UNIFICATED muestran max fecha de transacción = 2026-02-03 y volumen ~38M en feb vs ~1B/mes en meses anteriores. Esto sugiere un problema en el pipeline de tagging (que agrega TPV_TYPE, FLAG_TPV, etc.).

**⚠️ IMPORTANTE:** La causa exacta está **en revisión** — no asumir como hecho confirmado que los datos son confiables solo hasta enero. Puede ser un problema de ingesta, un cambio de pipeline, o tener otra explicación. Verificar estado antes de afirmarlo.

## Campo clave para POS
- Tagged: `TPV_TYPE = 'pos'` o `FIN_DATA_TRANS_TYPE = 'cartao'`
- UNIFICATED: `CRD_FIN_TPV_TYPE = 'pos'`
- Raw: `TRN_TRANSACTION_TYPE = 'cartao'` (proxy, cobertura limitada en algunos bancos)

## Campo banco
- Tagged: `FIN_DATA_BANK_NAME`
- UNIFICATED: `CRD_FIN_DATA_BANK_NAME`
- Raw: `CUS_BANK_NAME`
