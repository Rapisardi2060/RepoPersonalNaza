---
name: Proyecciones solo cuando no hay data empirica
description: No usar assumptions editables cuando hay datos observados accesibles en BQ — anclar siempre en datos reales; proyecciones solo cuando se explicita y/o cuando la data empirica no es accesible
type: feedback
originSessionId: e9257997-5747-4bbd-bbe8-7b1f9870d790
---
Cuando hay datos empíricos accesibles (ej. BQ), siempre anclar parámetros en datos observados, no en assumptions manuales. Los parámetros derivados de datos deben ser constantes (no inputs editables por el usuario).

Usar proyecciones/assumptions **solo cuando**:
1. Se aclara explícitamente que es una proyección (no dato observado), Y/O
2. El análisis central no está basado en data empírica accesible (ej. no hay tabla BQ disponible)

**Why:** El usuario genera análisis para decisiones estratégicas C-suite. Assumptions editables invitan a cherry-picking y debilitan el argumento. Datos observados son defendibles.

**How to apply:** Antes de usar un parámetro estimado en un modelo/simulador, verificar si se puede obtener de BQ. Si sí, construir la query y hardcodear el resultado. Si no, etiquetar claramente como "proyección" y documentar la lógica.

Origen: conversación od-value-analysis v9b — el usuario pidió reemplazar 3 PL assumptions ($120 ticket, 8% cross-sell, onset 4M) por datos reales de BT_MP_CREDITS_CREDIT_DETAIL, que resultaron ser muy diferentes (14.02%, $72.67, onset M3).
