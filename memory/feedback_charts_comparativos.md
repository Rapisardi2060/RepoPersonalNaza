---
name: Charts siempre comparativos
description: Nunca mezclar MLB+MLM en un solo chart — siempre side-by-side o con gap explícito. Evolución temporal obligatoria.
type: feedback
originSessionId: 8f7a445a-2a04-44c5-899c-7555a2a91692
---
En dashboards comparativos cross-site, NUNCA mostrar métricas de MLB y MLM combinadas/mezcladas en un mismo gráfico sin separación clara.

**Why:** El usuario necesita comparar comportamiento entre sites. Métricas combinadas no permiten identificar diferencias. Lo expresó explícitamente: "Esto no me sirve para nada, porque justamente lo que quiero es comparar comportamiento de estos 2 sites."

**How to apply:**
- Siempre usar **side-by-side** (two-col-charts) o **grouped bars** con colores distintos por site
- Si hay un solo chart, incluir siempre una línea/barra de **gap/delta** explícita
- Nunca mostrar agregaciones temporales estáticas — siempre **evolución mes a mes** (cohort a cohort)
- Si una dimensión no tiene datos mensuales, indicarlo y buscar la fuente mensual
- Priorizar análisis desde el punto de inflexión temporal (en este caso Dic-25)
- Heatmaps comparativos: incluir siempre tab de GAP además de los tabs individuales por site
