---
name: feedback_grid_view_audience_wildcard
description: "Grid view_audience no soporta wildcards — [\"*\"] se almacena como user literal, no como \"todos\""
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 95d14980-74e8-4532-bbd8-4d4191b18418
---

Grid no tiene modo de tracking abierto. Pasar `["*"]` en `view_audience` lo trata como un user ID literal `*`, no como wildcard.

**Why:** Lo descubrimos al intentar activar tracking para "cualquier usuario" en un doc público — el endpoint devolvió `pending: ["*"]` con `audience_count: 1`.

**How to apply:** Para tracking siempre especificar user IDs explícitos (máximo 50). Si el usuario pide "trackear a todos", aclarar la limitación y pedirle que liste las personas concretas a rastrear.
