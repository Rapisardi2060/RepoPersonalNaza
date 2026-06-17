---
name: od_strategic_reports — estilo de escritura del prompt
description: El prompt McKinsey debe prohibir lenguaje dramático/literario y usar estilo directo dato-primero
type: feedback
originSessionId: 2dbaf35c-13fb-40e6-a456-41ffa71c73fe
---
Estilo directo y orientado a datos. Cada oración arranca con el dato, no con la interpretación.

**Why:** El usuario detectó que los reportes generados usaban lenguaje demasiado literario/dramático ("colapsa", "arrastra", "destruye", "paradoja", "el crédito no la sigue") que no es útil para audiencia C-level que quiere hechos concretos.

**How to apply:** Al modificar `MCKINSEY_PROMPT` en `run_analysis.py`, siempre incluir:
- Regla explícita: oración arranca con el dato → `"DE: –26% amount, –24% usuarios."` en vez de `"La contracción no es marginal."`
- Verbos prohibidos: colapsa, arrastra, destruye, paradoja, se deteriora, no la sigue
- Verbos permitidos: baja, sube, cae, crece, se mantiene (neutros + número)
- Insight box: máx 3 oraciones formato dato → acción concreta. Sin narrativa.
- Situation line: 3 datos concretos, sin adjetivos dramáticos.
