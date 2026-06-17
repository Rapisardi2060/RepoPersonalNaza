-- BNPL OD Individuals — Adopción por cohort mensual · Usuarios Z (Score CHA NULL) · MLB + MLM
-- Usuarios Z: pasaron por el flujo open_market_consumer + INTERNAL_RATING_TAG IS NULL o = 'Z'
-- Encendido: primera aplicación aprobada en BT_CRD_OM_APPLICATIONS (FLOW_ID='open_market_consumer')
-- Rating CHA: LEFT JOIN a BT_VU_MODEL_RATING — Z = sin rating activo no-Z al momento del encendido
-- Adopción: crédito originado en BT_MP_CREDITS_CREDIT_DETAIL con el mismo CRD_PROP_ID

WITH od_apps_raw AS (
  SELECT
    SIT_SITE_ID,
    CUS_CUST_ID_BORROWER AS cust_id,
    DATE(DATE_CREATED)   AS fecha_aprobacion,
    CRD_PROP_ID,
    ROW_NUMBER() OVER (
      PARTITION BY SIT_SITE_ID, CUS_CUST_ID_BORROWER
      ORDER BY DATE_CREATED
    ) AS rn
  FROM `meli-bi-data.WHOWNER.BT_CRD_OM_APPLICATIONS`
  WHERE FLOW_ID = 'open_market_consumer'
    AND STATUS  = 'approved'
    AND CRD_PROP_ID IS NOT NULL
    AND SIT_SITE_ID IN ('MLB', 'MLM')
    AND DATE(DATE_CREATED) >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
    AND DATE(DATE_CREATED) <  DATE_TRUNC(CURRENT_DATE(), MONTH)
),
od_cohort AS (
  SELECT
    SIT_SITE_ID,
    cust_id,
    DATE_TRUNC(fecha_aprobacion, MONTH) AS cohort_month,
    fecha_aprobacion                    AS fecha_primera_aprobacion,
    CRD_PROP_ID
  FROM od_apps_raw
  WHERE rn = 1
),
-- Z = no tiene rating activo no-Z al momento del encendido.
-- Usuarios sin ningún registro en BT_VU_MODEL_RATING (nuevos, nunca puntuados) → Z.
-- Usuarios con INTERNAL_RATING_TAG IS NULL o = 'Z' en fecha válida → Z.
-- Lógica: excluir quienes tienen al menos 1 rating no-Z válido al día del encendido.
rated_non_z AS (
  SELECT DISTINCT o.SIT_SITE_ID, o.cust_id
  FROM od_cohort o
  INNER JOIN `meli-bi-data.WHOWNER.BT_VU_MODEL_RATING` r
    ON  o.cust_id     = r.CUS_CUST_ID
    AND o.SIT_SITE_ID = r.SIT_SITE_ID
    AND o.fecha_primera_aprobacion >= r.VALID_FROM_DT
    AND (r.VALID_TO_DT IS NULL OR o.fecha_primera_aprobacion <= r.VALID_TO_DT)
    AND r.INTERNAL_RATING_TAG IS NOT NULL
    AND r.INTERNAL_RATING_TAG != 'Z'
),
od_z AS (
  SELECT o.SIT_SITE_ID, o.cust_id, o.cohort_month, o.fecha_primera_aprobacion, o.CRD_PROP_ID
  FROM od_cohort o
  LEFT JOIN rated_non_z rn ON o.SIT_SITE_ID = rn.SIT_SITE_ID AND o.cust_id = rn.cust_id
  WHERE rn.cust_id IS NULL
),
-- Historial previo para segmentación A/B/C (lookback 24M previos al inicio del período)
prior_proposals AS (
  SELECT DISTINCT SIT_SITE_ID, CUS_CUST_ID_BORROWER AS cust_id
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_PROPOSAL_DETAIL`
  WHERE SIT_SITE_ID IN ('MLB', 'MLM')
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND CRD_PROP_DATE_APPROVED_ID IS NOT NULL
    AND CRD_PROP_CREATION_DATE_ID >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 30 MONTH)
    AND CRD_PROP_CREATION_DATE_ID <  DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
),
prior_credits AS (
  SELECT DISTINCT SIT_SITE_ID, CUS_CUST_ID_BORROWER AS cust_id
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
  WHERE SIT_SITE_ID IN ('MLB', 'MLM')
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND DATE(CRD_CREDIT_CREATION_DT_ID) >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 30 MONTH)
    AND DATE(CRD_CREDIT_CREATION_DT_ID) <  DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
),
user_segment AS (
  SELECT
    f.SIT_SITE_ID,
    f.cust_id,
    f.cohort_month,
    f.fecha_primera_aprobacion,
    f.CRD_PROP_ID,
    CASE
      WHEN pc.cust_id IS NOT NULL THEN 'C_ya_origino'
      WHEN pp.cust_id IS NOT NULL THEN 'B_ya_tuvo_oferta'
      ELSE                             'A_primer_encendido'
    END AS segmento
  FROM od_z f
  LEFT JOIN prior_proposals pp ON f.SIT_SITE_ID = pp.SIT_SITE_ID AND f.cust_id = pp.cust_id
  LEFT JOIN prior_credits    pc ON f.SIT_SITE_ID = pc.SIT_SITE_ID AND f.cust_id = pc.cust_id
),
-- Créditos: lookup por CRD_PROP_ID (definición canónica OD). Excluye PL y DE.
credits AS (
  SELECT
    CRD_PROP_ID,
    MIN(DATE(CRD_CREDIT_CREATION_DT_ID)) AS fecha_credito
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
  WHERE SIT_SITE_ID IN ('MLB', 'MLM')
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND NOT (SIT_SITE_ID = 'MLB' AND CRD_PRODUCT_ID IN ('PER_CON_MLB_1', 'CON_MLB_DE'))
    AND NOT (SIT_SITE_ID = 'MLM' AND CRD_PRODUCT_ID IN ('PER_CON_MLM_1'))
    AND DATE(CRD_CREDIT_CREATION_DT_ID) >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 6 MONTH)
    AND DATE(CRD_CREDIT_CREATION_DT_ID) <  CURRENT_DATE()
  GROUP BY 1
),
user_data AS (
  SELECT
    u.SIT_SITE_ID,
    u.cust_id,
    u.cohort_month,
    u.fecha_primera_aprobacion,
    u.segmento,
    c.fecha_credito AS fecha_primer_credito
  FROM user_segment u
  LEFT JOIN credits c ON u.CRD_PROP_ID = c.CRD_PROP_ID
),
cohort_day_agg AS (
  SELECT
    SIT_SITE_ID,
    cohort_month,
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
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 20) AS adop_d20,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 21) AS adop_d21,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 22) AS adop_d22,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 23) AS adop_d23,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 24) AS adop_d24,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 25) AS adop_d25,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 26) AS adop_d26,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 27) AS adop_d27,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 28) AS adop_d28,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 29) AS adop_d29,
    COUNTIF(fecha_primer_credito IS NOT NULL AND DATE_DIFF(fecha_primer_credito, fecha_primera_aprobacion, DAY) <= 30) AS adop_d30
  FROM user_data
  GROUP BY 1,2,3
),
with_total AS (
  SELECT * FROM cohort_day_agg
  UNION ALL
  SELECT SIT_SITE_ID, cohort_month, 'D_TOTAL' AS segmento,
    SUM(total_aprobados),
    SUM(adop_d0),SUM(adop_d1),SUM(adop_d2),SUM(adop_d3),SUM(adop_d4),
    SUM(adop_d5),SUM(adop_d6),SUM(adop_d7),SUM(adop_d8),SUM(adop_d9),SUM(adop_d10),
    SUM(adop_d11),SUM(adop_d12),SUM(adop_d13),SUM(adop_d14),SUM(adop_d15),SUM(adop_d16),
    SUM(adop_d17),SUM(adop_d18),SUM(adop_d19),SUM(adop_d20),
    SUM(adop_d21),SUM(adop_d22),SUM(adop_d23),SUM(adop_d24),SUM(adop_d25),
    SUM(adop_d26),SUM(adop_d27),SUM(adop_d28),SUM(adop_d29),SUM(adop_d30)
  FROM cohort_day_agg GROUP BY 1,2
)
SELECT
  SIT_SITE_ID,
  cohort_month,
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
  ROUND(100.0 * adop_d20 / NULLIF(total_aprobados,0), 2) AS pct_d20,
  ROUND(100.0 * adop_d21 / NULLIF(total_aprobados,0), 2) AS pct_d21,
  ROUND(100.0 * adop_d22 / NULLIF(total_aprobados,0), 2) AS pct_d22,
  ROUND(100.0 * adop_d23 / NULLIF(total_aprobados,0), 2) AS pct_d23,
  ROUND(100.0 * adop_d24 / NULLIF(total_aprobados,0), 2) AS pct_d24,
  ROUND(100.0 * adop_d25 / NULLIF(total_aprobados,0), 2) AS pct_d25,
  ROUND(100.0 * adop_d26 / NULLIF(total_aprobados,0), 2) AS pct_d26,
  ROUND(100.0 * adop_d27 / NULLIF(total_aprobados,0), 2) AS pct_d27,
  ROUND(100.0 * adop_d28 / NULLIF(total_aprobados,0), 2) AS pct_d28,
  ROUND(100.0 * adop_d29 / NULLIF(total_aprobados,0), 2) AS pct_d29,
  ROUND(100.0 * adop_d30 / NULLIF(total_aprobados,0), 2) AS pct_d30
FROM with_total
ORDER BY SIT_SITE_ID, segmento, cohort_month
