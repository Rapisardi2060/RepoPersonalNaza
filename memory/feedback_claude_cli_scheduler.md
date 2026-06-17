---
name: feedback_claude_cli_scheduler
description: claude.cmd falla en Task Scheduler (rc=1 vacío) — usar node directo en lugar de claude.cmd
metadata: 
  node_type: memory
  type: feedback
  originSessionId: fc9155f3-bf22-4416-a2a4-e4cb7573bbb2
---

Llamar `claude.cmd` desde subprocess Python en Task Scheduler (`powershell -NonInteractive`) falla con `rc=1` y stderr vacío, o cuelga indefinidamente. El problema también afecta cualquier contexto sin TTY interactiva.

**Why:** `claude.cmd` internamente ejecuta `bash.exe -lc "node ..."`. El flag `-l` (login shell) intenta inicializar un entorno de terminal que no existe en contextos non-interactive. Sin TTY, bash cuelga o falla silenciosamente.

**How to apply:** Siempre reemplazar `claude.cmd --print` con llamada directa a node cuando el script corre desde Task Scheduler, CI, o cualquier subprocess sin TTY:

```python
node_exe = r"C:\Program Files\nodejs\node.exe"
cli_js   = str(Path.home() / ".claude" / "node_modules" / "@anthropic-ai" / "claude-code" / "dist" / "cli.js")

result = subprocess.run(
    [node_exe, cli_js, "--print"],
    input=prompt,
    capture_output=True, text=True, encoding="utf-8", timeout=300
    # NO shell=True — lista de args es más confiable
)
```

Señales de este bug:
- `Claude CLI error (rc=1)` con stderr vacío y stdout vacío
- El script falla ~40 segundos después de llamar a Claude (timeout interno de bash)
- Funciona perfectamente cuando se corre manualmente desde terminal
- `rc=3221225786` (0xC000013A = STATUS_CONTROL_C_EXIT) en casos donde Windows mata el proceso colgado

Ver [[project_od_strategic_reports]] para el caso concreto donde se detectó y resolvió.
