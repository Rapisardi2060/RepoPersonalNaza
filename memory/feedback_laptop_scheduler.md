---
name: feedback_laptop_scheduler
description: Schedulers complejos en laptop son insostenibles — solución final es shortcut manual + toast mínimo
type: feedback
originSessionId: 05986235-7e0f-480c-a5cd-ba46290a70fa
---
No parchear schedulers en laptop para tareas que duran >5 minutos o dependen de APIs externas. Después de ~10+ fixes en od_daily_report (sleep guard, quota BQ, execution time limit, BAT externo, Start-Process desacoplado, etc.) siempre aparece una nueva causa de fallo.

**Why:** El problema es estructural: cuando el laptop despierta tarde, Task Scheduler dispara todas las tareas pendientes simultáneamente. El antivirus/MDM corporativo mata múltiples procesos PowerShell concurrentes con SIGBREAK (0xC000013A). Cualquier fix dentro del proceso llega tarde — el proceso ya fue matado. Además: sleep, VPN inestable post-wake, BQ quota impredecible.

**How to apply:**
- Para tareas <2 min sin APIs externas: scheduler diario OK
- Para tareas >5 min o con BQ/APIs en laptop: **eliminar el scheduler complejo**
  - Reemplazar con **shortcut en el desktop** (doble-click → output visible → pausa al final)
  - Agregar **toast reminder mínimo** (Task Scheduler solo ejecuta 2 líneas de PS para mostrar la notificación — no Python, no APIs, nada que el antivirus pueda matar)
- Cloud es la solución definitiva pero en MELI las credenciales GCP son corporativas y no hay service account propio para sacarlas de la laptop
