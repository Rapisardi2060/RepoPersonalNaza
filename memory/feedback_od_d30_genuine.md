---
name: od-genuino-credito-d30-post-encendido
description: Criterio de atribucion para Open Data Individuals — solo creditos tomados dentro de 30 dias del encendido son genuinamente OD
metadata: 
  node_type: memory
  type: feedback
  originSessionId: b1c8ff21-9356-43b8-abf2-cd042a612261
---

Un usuario de Open Data "genuino" es aquel que toma su primer credito dentro de los 30 dias posteriores al encendido de su oferta (aprobacion de propuesta via Mar Abierto).

Despues del dia 30, la atribucion de la ORIGINACION a OD es dudosa — puede ser resultado de Prescored u otro canal, no necesariamente de OD.

**Distincion critica (Jun-2026):** la atribucion dudosa aplica a ANALYTICS (¿este credito lo generó OD?), NO a SIMULACION/PROYECCION. En simulación, los >D30 SÍ son atribuibles porque la aprobacion OD temprana impacta la retencion del usuario, que eventualmente se materializa como credito — aunque tarde. Ratios empiricos BQ (MLB): D31-D60 21%, D61-D90 14%, D91-D120 10%, >D120 90% del volumen ≤D30.

**Why:** La diferencia es critica: a 12M el 24% de rechazados OD se "recupera" via Prescored, pero a 30d solo el 2.4%. Los aprobados OD que NO adoptan en D30 tienen +13pp de retencion vs rechazados, lo que eventualmente genera originaciones. Sin este corte en analytics se sobreestima OD; pero excluirlo en simulacion subestima el impacto.

**How to apply:**
- **Analytics/KPIs:** separar OD Genuino (≤D30) y Post-D30; mostrar Post-D30 con caveat de atribucion dudosa
- **Simulacion/proyeccion:** incluir todos los buckets >D30 con sus lags empiricos (son atribuibles via efecto retencion)
- Para calcular D30: OM_ADOP_30 + FLAG_PRIMER_CREDITO=1, SIN filtro FLAG_CC_ENCENDIDOS_MA (ese filtro descarta ~20% de adoptantes validos)
- Fuente canonica de metodologia: repo jgopendata (CLAUDE.md)
