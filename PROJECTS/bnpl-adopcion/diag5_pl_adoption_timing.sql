WITH pl_first_approval AS (
  SELECT
    CUS_CUST_ID_BORROWER AS cust_id,
    MIN(DATE(CRD_PROP_DATE_APPROVED_ID)) AS fecha_primera_aprobacion
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_PROPOSAL_DETAIL`
  WHERE SIT_SITE_ID = 'MLB'
    AND CRD_CREDIT_TYPE = 'CONSUMER'
    AND FLAG_PERSONAL_LOAN = 1
    AND CRD_PROP_DATE_APPROVED_ID IS NOT NULL
    AND CRD_PROP_CREATION_DATE_ID >= DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 3 MONTH)
    AND CRD_PROP_CREATION_DATE_ID < DATE_TRUNC(CURRENT_DATE(), MONTH)
  GROUP BY 1
),
first_credit AS (
  SELECT
    c.CUS_CUST_ID_BORROWER AS cust_id,
    MIN(DATE(c.CRD_CREDIT_CREATION_DT_ID)) AS fecha_primer_credito
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL` c
  JOIN pl_first_approval p ON c.CUS_CUST_ID_BORROWER = p.cust_id
  WHERE c.SIT_SITE_ID = 'MLB'
    AND c.CRD_CREDIT_TYPE = 'CONSUMER'
    AND DATE(c.CRD_CREDIT_CREATION_DT_ID) >= p.fecha_primera_aprobacion
    AND DATE(c.CRD_CREDIT_CREATION_DT_ID) < DATE_TRUNC(CURRENT_DATE(), MONTH)
  GROUP BY 1
),
combined AS (
  SELECT
    p.cust_id,
    p.fecha_primera_aprobacion,
    f.fecha_primer_credito,
    DATE_DIFF(f.fecha_primer_credito, p.fecha_primera_aprobacion, DAY) AS dias_a_adopcion
  FROM pl_first_approval p
  LEFT JOIN first_credit f ON p.cust_id = f.cust_id
)
SELECT
  dias_a_adopcion,
  COUNT(*) AS n_usuarios,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_del_total
FROM combined
WHERE dias_a_adopcion IS NOT NULL AND dias_a_adopcion <= 20
GROUP BY 1
ORDER BY 1
