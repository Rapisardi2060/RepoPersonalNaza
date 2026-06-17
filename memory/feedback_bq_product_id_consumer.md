---
name: feedback_bq_product_id_consumer
description: Consumer Credits MLB: usar CRD_PRODUCT_ID (no FLAG_PERSONAL_LOAN). PL=PER_CON_MLB_1, BNPL=resto excl. CON_MLB_DE
type: feedback
---
Para segmentar Consumer Credits MLB por producto, usar CRD_PRODUCT_ID, no FLAG_PERSONAL_LOAN.

**Why:** FLAG_PERSONAL_LOAN no distingue correctamente entre productos. CRD_PRODUCT_ID es el campo canónico.

**How to apply:**
- PL (Personal Loan) = `CRD_PRODUCT_ID = 'PER_CON_MLB_1'`
- BNPL = resto de CONSUMER excluyendo `CON_MLB_DE` (Dinero Express)
- Nunca usar FLAG_PERSONAL_LOAN para esta segmentación
