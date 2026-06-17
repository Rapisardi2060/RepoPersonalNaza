---
name: cc-recurrence-methodology
description: "CC_RECURRENCE debe ser métrica cohort (créditos/cohort_size) no per-active-user — el churn explica 95%+ de la variación, la intensidad es flat"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 8dc1b87e-73eb-40d4-93f1-9dff685545cf
---

Para cualquier análisis de recurrencia crediticia en modelos de proyección, usar siempre la **métrica cohort**, no la per-active-user.

**Regla:** `CC_RECURRENCE[a] = créditos totales en cohort_age=a / cohort_size_original`

Esta métrica incluye el churn automáticamente — los usuarios que dejaron de tomar crédito contribuyen 0 al numerador.

**Why:** El modelo anterior usaba una curva creciente (1.00→1.64 a M24) que representa la intensidad POR USUARIO ACTIVO, ignorando que el 62% de los usuarios no vuelve a tomar crédito en M1 y solo el 7% permanece activo a M24. Al aplicar esa tasa al cohort completo sin corrección de churn, el modelo sobreestimaba 3-4x el volumen real de originaciones.

**How to apply:**
- Para construir CC_RECURRENCE desde BQ: `SELECT cohort_age, COUNT(*) / cohort_size` donde cohort_size es el tamaño original del cohort (no los usuarios activos ese mes)
- Para comparar grupos (G1, G2, G3): usar la misma métrica en todos — si comparás G2/G3 (absoluto) contra G1 (per-active-user), obtenés ratios falsos (era el error que daba G2=32%, G3=16%; la realidad es G2=81%, G3=62%)
- Para extrapolación: descomponer en retention_rate[a] × intensity[a]. La intensidad es flat (~2.2 créditos/usuario activo para MLB OD G1); modelar solo la curva de retention.

**Hallazgo empírico MLB 2024+ (BQ Jun-2026):**
- Retention: 100% → 38% (M1) → 18% (M12) → 7% (M24) para G1 OD
- Intensity: flat 2.0-2.3 créditos/usuario activo independientemente del age
- Canal OD vs PS: sin diferencia para G1 (99.99% créditos posteriores son OD)

[[open-data-long-term-analysis]]
