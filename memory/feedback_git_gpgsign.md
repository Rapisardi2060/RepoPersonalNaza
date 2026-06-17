---
name: feedback_git_gpgsign
description: "Cuando el agente GPG no está disponible en sesión automatizada, usar -c commit.gpgsign=false con autorización del usuario"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: b1c8ff21-9356-43b8-abf2-cd042a612261
---

En sesiones PowerShell non-interactive (Claude Code), el agente GPG puede no estar disponible, causando `error: Couldn't get agent socket? / fatal: failed to write commit object`.

**Solución autorizada:** usar `git -c commit.gpgsign=false commit ...` cuando el usuario lo autorice explícitamente.

**Why:** GPG signing requiere que el gpg-agent corra en la sesión del usuario. En sesiones automatizadas de Claude Code ese proceso no está disponible. No hay riesgo práctico en repos personales — la firma digital solo aporta verificación de identidad en repos públicos o de equipo.

**How to apply:** Pedir autorización al usuario antes de usar. Una vez autorizado para la sesión, aplicar a todos los commits restantes de esa sesión. Explicar que no hay riesgo real en uso personal.
