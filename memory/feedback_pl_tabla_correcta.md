---
name: Tabla correcta para universo PL Consumer Credits
description: Para universo PL usar DM_MP_CREDITS_PROP_BY_SNAPSHOT, no BT_MP_CREDITS_PROPOSAL_DETAIL
type: feedback
---

Para definir el universo de usuarios con oferta de **Personal Loan (PL)** activa, usar `DM_MP_CREDITS_PROP_BY_SNAPSHOT`, NO `BT_MP_CREDITS_PROPOSAL_DETAIL`.

**Why:** `PROPOSAL_DETAIL` solo registra usuarios que interactuaron activamente con la propuesta (la aceptaron/procesaron) — subestima el universo ~35x. El snapshot registra todos los usuarios que tienen la oferta disponible en cada día, independientemente de si la tocaron. Usar PROPOSAL_DETAIL para PL daba ~104K usuarios (3 meses) cuando el real es ~3.6M.

**How to apply:**
- Universo PL → `DM_MP_CREDITS_PROP_BY_SNAPSHOT` con `FLAG_PERSONAL_LOAN=1`, campo fecha = `SNAPSHOT_DT` (DATE)
- Encendido PL = `MIN(SNAPSHOT_DT)` por usuario, con lookback de 12 meses para capturar el verdadero primer encendido
- `FLAG_PERSONAL_LOAN` existe en `BT_MP_CREDITS_PROPOSAL_DETAIL` y en `DM_MP_CREDITS_PROP_BY_SNAPSHOT`, pero **NO** en `BT_MP_CREDITS_CREDIT_DETAIL`
- La tabla de snapshot es grande (particionada por `SNAPSHOT_DT`) — siempre filtrar por rango de fechas para evitar full scan
