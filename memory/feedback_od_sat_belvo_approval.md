---
name: feedback_od_sat_belvo_approval
description: Criterios validados para calcular tasa de aprobación SAT/Belvo en OD Sellers MLM — filtro universo, campo de aprobación, conteo y recurring
type: feedback
originSessionId: 5852b0ed-c416-498c-b738-7a64030f9282
---
## Tasa de aprobación SAT/Belvo — Criterios validados (2026-04-15)

Para calcular la tasa de aprobación de usuarios Open Data Sellers que pasaron por SAT/Belvo en MLM, usar la siguiente metodología:

### 1. Filtro de universo SAT/Belvo (INNER JOIN, no FINAL_STATUS)
Crear CTE `sat_users` con usuarios DISTINCT de `BT_CRD_OM_APPLICATIONS` donde `PROVIDER = 'belvo'` en una ventana de **24 meses**. Luego INNER JOIN contra `MC_OM_NEW_OFFER` (CF) y `MC_OM_NEW_OFFER_DE` (DE).

**Why:** Usar FINAL_STATUS para filtrar "evaluados" deja pasar aplicaciones que nunca tuvieron datos externos y hunde la tasa artificialmente. El INNER JOIN con sat_users acota el universo a usuarios que efectivamente compartieron datos via Belvo/SAT.

**How to apply:** Siempre armar el CTE sat_users como primer paso. No confiar en filtros de FINAL_STATUS para definir "efectivamente evaluados".

### 2. Campo de aprobación: CREDITS_APPLICATION_STATUS (CF) y APPLICATION_RESULT (DE)
- CF: `CREDITS_APPLICATION_STATUS = 'APPROVED'` (no usar FINAL_STATUS)
- DE: `APPLICATION_RESULT = 'APPROVED'` (no usar APPLICATION_RESULT_DETAIL)

**Why:** FINAL_STATUS tiene valores granulares (APROBADO, RATING MAL, SIN POLITICA) que complican el conteo. CREDITS_APPLICATION_STATUS y APPLICATION_RESULT son binarios (APPROVED/REJECTED) y dan tasas consistentes con los reportes del equipo.

### 3. Conteo por aplicaciones, no por usuarios únicos
Usar `COUNT(*)` y `COUNTIF(STATUS = 'APPROVED')`, no `COUNT(DISTINCT CUS_CUST_ID_SEL)`.

**Why:** Un mismo usuario puede tener múltiples aplicaciones en distintos momentos. El conteo por aplicación refleja la tasa real del proceso.

### 4. FLAG_RECURRING_INFORMATION = false (estricto, sin NULLs)
Filtrar `FLAG_RECURRING_INFORMATION = false` sin incluir NULLs.

**Why:** NULLs pueden representar aplicaciones con estado indeterminado que no corresponden a "single" genuino. El criterio estricto `= false` es el que usa el equipo.

### 5. No aplicar filtro de partición AUD_INS_DTTM en MC_OM_NEW_OFFER/DE
El filtro por `APPLICATION_DATE` es suficiente. No agregar `DATE(AUD_INS_DTTM) >= ...`.

**Why:** El filtro de partición adicional puede excluir registros válidos cargados fuera del rango esperado. APPLICATION_DATE es el campo de negocio correcto.

### Query de referencia

```sql
WITH sat_users AS (
  SELECT DISTINCT CAST(CUS_CUST_ID_BORROWER AS INT64) AS CUS_CUST_ID_SEL
  FROM `meli-bi-data.WHOWNER.BT_CRD_OM_APPLICATIONS`
  WHERE PROVIDER = 'belvo'
    AND SIT_SITE_ID = 'MLM'
    AND DATE_CREATED >= DATE_SUB(CURRENT_DATE(), INTERVAL 24 MONTH)
),
cf AS (
  SELECT cf.CUS_CUST_ID_SEL, cf.APPLICATION_DATE, cf.ACCOUNT_ANTIQUITY_DAYS_JV,
    cf.CREDITS_APPLICATION_STATUS AS STATUS, 'CF' AS producto
  FROM `meli-bi-data.SBOX_IT_CREDITS_CREDITSTBL.MC_OM_NEW_OFFER` cf
  INNER JOIN sat_users s ON s.CUS_CUST_ID_SEL = cf.CUS_CUST_ID_SEL
  WHERE cf.SIT_SITE_ID = 'MLM'
    AND cf.FLAG_RECURRING_INFORMATION = false
    AND cf.APPLICATION_DATE >= DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH)
),
de AS (
  SELECT de.CUS_CUST_ID_SEL, de.APPLICATION_DATE, de.ACCOUNT_ANTIQUITY_DAYS_JV,
    de.APPLICATION_RESULT AS STATUS, 'DE' AS producto
  FROM `meli-bi-data.SBOX_IT_CREDITS_CREDITSTBL.MC_OM_NEW_OFFER_DE` de
  INNER JOIN sat_users s ON s.CUS_CUST_ID_SEL = de.CUS_CUST_ID_SEL
  WHERE de.SIT_SITE_ID = 'MLM'
    AND de.FLAG_RECURRING_INFORMATION = false
    AND de.APPLICATION_DATE >= DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH)
),
base AS (SELECT * FROM cf UNION ALL SELECT * FROM de)
SELECT producto,
  CASE
    WHEN ACCOUNT_ANTIQUITY_DAYS_JV < 15  THEN '0-15d'
    WHEN ACCOUNT_ANTIQUITY_DAYS_JV < 30  THEN '15-30d'
    WHEN ACCOUNT_ANTIQUITY_DAYS_JV < 90  THEN '30-90d'
    WHEN ACCOUNT_ANTIQUITY_DAYS_JV < 180 THEN '90-180d'
    WHEN ACCOUNT_ANTIQUITY_DAYS_JV < 360 THEN '180-360d'
    ELSE '+360d'
  END AS cluster,
  COUNT(*) AS total,
  COUNTIF(STATUS = 'APPROVED') AS aprobados,
  ROUND(COUNTIF(STATUS = 'APPROVED') / COUNT(*) * 100, 1) AS tasa
FROM base
GROUP BY 1, 2
ORDER BY 1, CASE cluster WHEN '0-15d' THEN 1 WHEN '15-30d' THEN 2
  WHEN '30-90d' THEN 3 WHEN '90-180d' THEN 4 WHEN '180-360d' THEN 5 ELSE 6 END
```
