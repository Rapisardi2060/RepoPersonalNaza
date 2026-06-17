---
name: feedback_bq_join_propuesta_fecha
description: JOIN BT_CREDITS_CREDIT_DETAIL → PROPOSAL_DETAIL no debe filtrar por fecha de propuesta — descarta 56% de créditos
type: feedback
---
No filtrar por fecha de propuesta al hacer JOIN entre BT_MP_CREDITS_CREDIT_DETAIL y PROPOSAL_DETAIL.

**Why:** Filtrar por fecha de propuesta descarta el 56% de los créditos — la fecha de propuesta puede ser muy anterior a la fecha del crédito, por lo que el filtro temporal elimina matches válidos.

**How to apply:** Al joinear estas dos tablas, usar solo CRD_CREDIT_ID como llave de join, sin agregar condiciones de fecha sobre la tabla de propuesta.
