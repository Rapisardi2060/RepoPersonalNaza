-- PL universe: first day with PL offer available (snapshot)
-- BNPL universe: first approved proposal with FLAG_PERSONAL_LOAN=0
-- Adoption: first credit in BT_MP_CREDITS_CREDIT_DETAIL >= encendido date
-- Window: 6 closed cohort months, segmentation lookback 24M prior

WITH pl_first_encendido AS (
  SELECT
    CUS_CUST_ID_BORROWER AS cust_id,
    MIN(SNAPSHOT_DT) AS fecha_encendido
  FROM `meli-bi-data.WHOWNER.DM_MP_CREDITS_PROP_BY_SNAPSHOT`
  WHERE SIT_SITE_ID = 'MLB'
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND FLAG_PERSONAL_LOAN = 1
    AND SNAPSHOT_DT >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 12 MONTH)
    AND SNAPSHOT_DT < DATE_TRUNC(CURRENT_DATE(), MONTH)
  GROUP BY 1
),
pl_cohort AS (
  SELECT
    cust_id,
    DATE_TRUNC(fecha_encendido, MONTH) AS cohort_month,
    fecha_encendido                    AS fecha_primera_aprobacion,
    'PL'                               AS tipo_producto
  FROM pl_first_encendido
  WHERE fecha_encendido >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
),
bnpl_first_raw AS (
  SELECT
    CUS_CUST_ID_BORROWER AS cust_id,
    DATE(CRD_PROP_DATE_APPROVED_ID) AS fecha_aprobacion,
    ROW_NUMBER() OVER (PARTITION BY CUS_CUST_ID_BORROWER ORDER BY DATE(CRD_PROP_DATE_APPROVED_ID)) AS rn
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_PROPOSAL_DETAIL`
  WHERE SIT_SITE_ID = 'MLB'
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND FLAG_PERSONAL_LOAN = 0
    AND CRD_PROP_DATE_APPROVED_ID IS NOT NULL
    AND CRD_PROP_CREATION_DATE_ID >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
    AND CRD_PROP_CREATION_DATE_ID < DATE_TRUNC(CURRENT_DATE(), MONTH)
),
bnpl_cohort AS (
  SELECT
    cust_id,
    DATE_TRUNC(fecha_aprobacion, MONTH) AS cohort_month,
    fecha_aprobacion                    AS fecha_primera_aprobacion,
    'BNPL'                              AS tipo_producto
  FROM bnpl_first_raw
  WHERE rn = 1
),
ambos_cohort AS (
  SELECT
    cust_id,
    DATE_TRUNC(fecha_encendido, MONTH) AS cohort_month,
    fecha_encendido                    AS fecha_primera_aprobacion,
    'AMBOS'                            AS tipo_producto
  FROM (
    SELECT cust_id, MIN(fecha) AS fecha_encendido
    FROM (
      SELECT cust_id, fecha_primera_aprobacion AS fecha FROM pl_cohort
      UNION ALL
      SELECT cust_id, fecha_primera_aprobacion AS fecha FROM bnpl_cohort
    )
    GROUP BY 1
  )
  WHERE fecha_encendido >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
),
all_cohorts AS (
  SELECT * FROM pl_cohort
  UNION ALL
  SELECT * FROM bnpl_cohort
  UNION ALL
  SELECT * FROM ambos_cohort
),
prior_proposals AS (
  SELECT DISTINCT CUS_CUST_ID_BORROWER AS cust_id
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_PROPOSAL_DETAIL`
  WHERE SIT_SITE_ID = 'MLB'
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND CRD_PROP_DATE_APPROVED_ID IS NOT NULL
    AND CRD_PROP_CREATION_DATE_ID >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 30 MONTH)
    AND CRD_PROP_CREATION_DATE_ID < DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
),
prior_credits AS (
  SELECT DISTINCT CUS_CUST_ID_BORROWER AS cust_id
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
  WHERE SIT_SITE_ID = 'MLB'
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND DATE(CRD_CREDIT_CREATION_DT_ID) >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 30 MONTH)
    AND DATE(CRD_CREDIT_CREATION_DT_ID) < DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
),
user_segment AS (
  SELECT
    f.cust_id,
    f.cohort_month,
    f.fecha_primera_aprobacion,
    f.tipo_producto,
    CASE
      WHEN pc.cust_id IS NOT NULL THEN 'C_ya_origino'
      WHEN pp.cust_id IS NOT NULL THEN 'B_ya_tuvo_oferta'
      ELSE 'A_primer_encendido'
    END AS segmento
  FROM all_cohorts f
  LEFT JOIN prior_proposals pp ON f.cust_id = pp.cust_id
  LEFT JOIN prior_credits    pc ON f.cust_id = pc.cust_id
),
credits AS (
  SELECT
    CUS_CUST_ID_BORROWER AS cust_id,
    DATE(CRD_CREDIT_CREATION_DT_ID) AS fecha_credito
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
  WHERE SIT_SITE_ID = 'MLB'
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND DATE(CRD_CREDIT_CREATION_DT_ID) >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
    AND DATE(CRD_CREDIT_CREATION_DT_ID) < DATE_TRUNC(CURRENT_DATE(), MONTH)
),
user_data AS (
  SELECT
    u.cust_id,
    u.cohort_month,
    u.fecha_primera_aprobacion,
    u.segmento,
    u.tipo_producto,
    MIN(CASE WHEN c.fecha_credito >= u.fecha_primera_aprobacion THEN c.fecha_credito END) AS fecha_primer_credito
  FROM user_segment u
  LEFT JOIN credits c ON u.cust_id = c.cust_id
  GROUP BY 1,2,3,4,5
),
cohort_day_agg AS (
  SELECT
    cohort_month,
    tipo_producto,
    segmento,
    COUNT(DISTINCT cust_id) AS total_aprobados,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 0)  AS adop_d0,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 1)  AS adop_d1,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 2)  AS adop_d2,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 3)  AS adop_d3,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 4)  AS adop_d4,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 5)  AS adop_d5,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 6)  AS adop_d6,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 7)  AS adop_d7,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 8)  AS adop_d8,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 9)  AS adop_d9,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 10) AS adop_d10,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 11) AS adop_d11,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 12) AS adop_d12,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 13) AS adop_d13,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 14) AS adop_d14,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 15) AS adop_d15,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 16) AS adop_d16,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 17) AS adop_d17,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 18) AS adop_d18,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 19) AS adop_d19,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 20) AS adop_d20
  FROM user_data
  GROUP BY 1,2,3
),
with_total_segment AS (
  SELECT * FROM cohort_day_agg
  UNION ALL
  SELECT cohort_month, tipo_producto, 'D_TOTAL' AS segmento,
    SUM(total_aprobados), SUM(adop_d0), SUM(adop_d1), SUM(adop_d2), SUM(adop_d3), SUM(adop_d4),
    SUM(adop_d5), SUM(adop_d6), SUM(adop_d7), SUM(adop_d8), SUM(adop_d9), SUM(adop_d10),
    SUM(adop_d11), SUM(adop_d12), SUM(adop_d13), SUM(adop_d14), SUM(adop_d15), SUM(adop_d16),
    SUM(adop_d17), SUM(adop_d18), SUM(adop_d19), SUM(adop_d20)
  FROM cohort_day_agg GROUP BY 1,2
),
pct AS (
  SELECT
    cohort_month,
    tipo_producto,
    segmento,
    total_aprobados,
    ROUND(100.0 * adop_d0  / NULLIF(total_aprobados,0), 2) AS pct_d0,
    ROUND(100.0 * adop_d1  / NULLIF(total_aprobados,0), 2) AS pct_d1,
    ROUND(100.0 * adop_d2  / NULLIF(total_aprobados,0), 2) AS pct_d2,
    ROUND(100.0 * adop_d3  / NULLIF(total_aprobados,0), 2) AS pct_d3,
    ROUND(100.0 * adop_d4  / NULLIF(total_aprobados,0), 2) AS pct_d4,
    ROUND(100.0 * adop_d5  / NULLIF(total_aprobados,0), 2) AS pct_d5,
    ROUND(100.0 * adop_d6  / NULLIF(total_aprobados,0), 2) AS pct_d6,
    ROUND(100.0 * adop_d7  / NULLIF(total_aprobados,0), 2) AS pct_d7,
    ROUND(100.0 * adop_d8  / NULLIF(total_aprobados,0), 2) AS pct_d8,
    ROUND(100.0 * adop_d9  / NULLIF(total_aprobados,0), 2) AS pct_d9,
    ROUND(100.0 * adop_d10 / NULLIF(total_aprobados,0), 2) AS pct_d10,
    ROUND(100.0 * adop_d11 / NULLIF(total_aprobados,0), 2) AS pct_d11,
    ROUND(100.0 * adop_d12 / NULLIF(total_aprobados,0), 2) AS pct_d12,
    ROUND(100.0 * adop_d13 / NULLIF(total_aprobados,0), 2) AS pct_d13,
    ROUND(100.0 * adop_d14 / NULLIF(total_aprobados,0), 2) AS pct_d14,
    ROUND(100.0 * adop_d15 / NULLIF(total_aprobados,0), 2) AS pct_d15,
    ROUND(100.0 * adop_d16 / NULLIF(total_aprobados,0), 2) AS pct_d16,
    ROUND(100.0 * adop_d17 / NULLIF(total_aprobados,0), 2) AS pct_d17,
    ROUND(100.0 * adop_d18 / NULLIF(total_aprobados,0), 2) AS pct_d18,
    ROUND(100.0 * adop_d19 / NULLIF(total_aprobados,0), 2) AS pct_d19,
    ROUND(100.0 * adop_d20 / NULLIF(total_aprobados,0), 2) AS pct_d20
  FROM with_total_segment
)
SELECT
  tipo_producto,
  segmento,
  COUNT(DISTINCT cohort_month)  AS n_cohorts,
  SUM(total_aprobados)          AS total_aprobados_sum,
  ROUND(AVG(pct_d0),  2) AS avg_d0,
  ROUND(AVG(pct_d1),  2) AS avg_d1,
  ROUND(AVG(pct_d2),  2) AS avg_d2,
  ROUND(AVG(pct_d3),  2) AS avg_d3,
  ROUND(AVG(pct_d4),  2) AS avg_d4,
  ROUND(AVG(pct_d5),  2) AS avg_d5,
  ROUND(AVG(pct_d6),  2) AS avg_d6,
  ROUND(AVG(pct_d7),  2) AS avg_d7,
  ROUND(AVG(pct_d8),  2) AS avg_d8,
  ROUND(AVG(pct_d9),  2) AS avg_d9,
  ROUND(AVG(pct_d10), 2) AS avg_d10,
  ROUND(AVG(pct_d11), 2) AS avg_d11,
  ROUND(AVG(pct_d12), 2) AS avg_d12,
  ROUND(AVG(pct_d13), 2) AS avg_d13,
  ROUND(AVG(pct_d14), 2) AS avg_d14,
  ROUND(AVG(pct_d15), 2) AS avg_d15,
  ROUND(AVG(pct_d16), 2) AS avg_d16,
  ROUND(AVG(pct_d17), 2) AS avg_d17,
  ROUND(AVG(pct_d18), 2) AS avg_d18,
  ROUND(AVG(pct_d19), 2) AS avg_d19,
  ROUND(AVG(pct_d20), 2) AS avg_d20
FROM pct
GROUP BY 1,2
ORDER BY tipo_producto, segmento
