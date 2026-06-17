---
name: feedback_opf_q6_bug
description: Bug Q6 OPF — OPT_IN_DATE es DATE no DATETIME; usar DATE_DIFF en días, no TIMESTAMP_DIFF de 72hs exactas
type: feedback
originSessionId: f99f920c-79b4-4141-9c05-7392a8de10fd
---
Al calcular ventanas de tiempo post-OPF usando `BT_CRD_BURO_CREDITO_OPT_IN`, la columna `OPT_IN_DATE` es de tipo **DATE** (sin hora), no DATETIME.

**Why:** Una query anterior usó TIMESTAMP_DIFF para calcular "aprobados en 72hs" tomando `TIMESTAMP(OPT_IN_DATE)` como referencia (= medianoche del día), lo que produjo un resultado 5x menor al real (17 en lugar de 84). El bug no era evidente porque la tabla no tiene columna de timestamp para el opt-in.

**How to apply:**
- Siempre usar `DATE_DIFF(DATE(APP.DATE_CREATED), OPF.OPT_IN_DATE, DAY)` para ventanas de tiempo
- "72hs" se expresa como `DATE_DIFF <= 3` (proxy de 3 días)
- "5 días" = `DATE_DIFF <= 5`
- Documentar explícitamente en la query que la granularidad es días, no horas exactas
