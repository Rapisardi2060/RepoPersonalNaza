---
name: open-data-long-term-analysis
description: "OD Value Analysis + Calculadora de Impacto — dashboard C-suite MLB/MLM + calculadora NCU. Metodología CC_RECURRENCE empírica 2024+ con churn. Jun-2026."
metadata: 
  node_type: memory
  type: project
  originSessionId: b1c8ff21-9356-43b8-abf2-cd042a612261
---

Dashboard de análisis estratégico long-term — nivel C-suite.

## Versiones y Grid IDs

| Versión | Grid doc_id | Archivo local |
|---------|-------------|---------------|
| MLB v3 | `01KP6DW5R1ZS4SV7Q6T341S1Y7` | `open_data_value_analysis.html` |
| MLM v2 | `01KQW467T47AS0TWPC8ZTSW3QP` | `open_data_value_analysis_mlm.html` |
| Lite | `01KTA3GP82NXCQAE1HZT3ABXZG` | `open_data_value_analysis_lite.html` |
| Calculadora v1.4 | `01KTYHTT13KERHHTFEGTWP5BRF` | `od_impact_calculator.html` |

Archivos en: `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/od-value-analysis/`

## CC_RECURRENCE — Metodología final (Jun-2026, CRÍTICO)

Ver [[cc-recurrence-methodology]] para el detalle completo.

**Métrica correcta:** cohort metric = créditos totales en cohort_age=a / cohort_size (incluye churn automáticamente).

**Valores empíricos 2024+ MLB (M0-M17 observado, M18-M35 extrapolado):**
```
[1.797, 0.767, 0.713, 0.703, 0.658, 0.601, 0.576, 0.548,
 0.511, 0.473, 0.449, 0.422, 0.412, 0.378, 0.351, 0.336,
 0.323, 0.303, ...]  // M18+ extrapol. retention_decay × intensity_flat
```

**Retention 2024+ G1:** 100% → 38% (M1) → 18% (M12) → 7% (M24)
**Intensidad por usuario activo:** flat ~2.2 créditos/mes en todos los ages

**El CC_RECURRENCE ANTERIOR era incorrecto** (per-active-user sin churn, sobreestimaba 3-4x).

## Simulador — Descomposición G1/G2/G3 (Jun-2026)

El simulador descompone el delta de los sliders en grupos con curvas propias (valores absolutos, misma base que G1):

| Grupo | Definición | Recurrencia vs G1 (M12) | Delta slider |
|-------|-----------|------------------------|--------------|
| G1 | Adoptaron OD ≤D30 | 100% (base) | Base |
| G2 | Aprobados sin crédito ≤D30 | **81%** | +δ Adopción |
| G3 | Rechazados OD que tomaron crédito | **62%** | +δ Aprobación |

**NOTA:** Los ratios anteriores (G2=32%, G3=16%) eran incorrectos por comparar bases incompatibles.

## Calculadora de Impacto a Largo Plazo

Input: NCU incrementales (cohort único o incremento mensual).
Output: originaciones acumuladas + cartera estimada a M3, M6, M9, M12, M24, M36.

**Ticket variable empírico (BQ Jun-2026):** $18.34 (M0) → $23.56 (M24).
**PL utilización:** ~17% del offer en todos los ages → demanda-constrained, no oferta.
**OD vs PS en recurrencia G1:** sin diferencia (99.99% créditos posteriores son OD).

## Parámetros base (MLB May-2026)

- BASE_EVALUACIONES=3,854,551 · BASE_APPROVAL=16.37% · BASE_ENCENDIDOS=630,943
- BASE_ADOPTION=33.73% · BASE_ORIGINADORES=212,828 · CC_TICKET=$22 (referencia)
- MARGINAL_QUALITY_FACTOR=0.65

## Clasificación G1-G5 (Charts originaciones + cartera)

- G1: primer crédito ever fue OD ≤D30
- G2: primer crédito ever fue OD >D30
- G3: tuvo encendido OD pero nunca tomó crédito (~0%)
- G4: tráfico OD rechazado + originó vía Prescored
- G5: sin conexión OD

## AVA threads de referencia (BQ queries Jun-2026)

- Ticket/offer por age + G2/G3 queries: `f630f923-a60e-4888-b207-87ddb7b434ae`
- CC_RECURRENCE empirical (retention × intensity): `8477cd0e-bcf6-47b5-a277-f637abc7141c`
