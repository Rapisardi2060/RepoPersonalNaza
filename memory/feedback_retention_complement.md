---
name: Retención como métrica complementaria obligatoria + simuladores dinámicos
description: Siempre incluir retención ecosistema junto a adopción/incrementalidad; preferir simuladores interactivos sobre proyecciones estáticas
type: feedback
originSessionId: a0358ad6-1c79-471d-b8ca-e528f4d04a95
---
Siempre incluir retención ecosistema (MAU + Buyer) como complemento de cualquier análisis de adopción, incrementalidad o impacto de producto. Sin retención, la foto está incompleta.

Preferir simuladores dinámicos (sliders con variables como Δ adopción pp, Δ aprobación pp) sobre proyecciones estáticas con 3 escenarios fijos. El usuario quiere poder recrear escenarios en tiempo real.

**Why:** En la revisión de OD Long Term Analysis v8 (15-Apr-2026), el usuario pidió agregar retención a la tabla de incrementalidad, curva de retención sobre el chart de recovery de PS, y reemplazar la proyección de 3 escenarios por un simulador con sliders dinámicos.

**How to apply:** En cualquier dashboard/reporte que muestre adopción o incrementalidad, agregar filas/curvas de retención. Para proyecciones de impacto, implementar sliders HTML con range inputs que actualicen Chart.js en tiempo real en lugar de escenarios estáticos.
