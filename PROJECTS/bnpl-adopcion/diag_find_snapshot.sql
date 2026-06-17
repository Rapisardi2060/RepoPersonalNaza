SELECT
  table_name
FROM `meli-bi-data.WHOWNER.INFORMATION_SCHEMA.TABLES`
WHERE LOWER(table_name) LIKE '%credits%snapshot%'
   OR LOWER(table_name) LIKE '%snapshot%credits%'
   OR LOWER(table_name) LIKE '%credits%proposal%snap%'
ORDER BY 1
