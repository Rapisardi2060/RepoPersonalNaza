---
name: od_strategic_reports
description: "Estado del scheduler semanal/mensual McKinsey — bug fix node directo, horario 13:00, StartWhenAvailable activo"
metadata: 
  node_type: memory
  type: project
  originSessionId: fc9155f3-bf22-4416-a2a4-e4cb7573bbb2
---

Weekly (lunes 13:00) y monthly (día 1 13:00) están en Task Scheduler como "OD Strategic Report Weekly/Monthly", llaman a `od_strategic_weekly.bat` / `od_strategic_monthly.bat` → `run_scheduled.ps1` → `run_analysis.py`.

**Bug root cause (detectado 2026-06-03):** `claude.cmd` usa internamente `bash.exe -lc "node ..."` (login shell). Cuando Task Scheduler llama via `powershell -NonInteractive`, el login shell de bash no tiene TTY y cuelga o devuelve `rc=1` con stderr vacío. El script fallaba silenciosamente desde 2026-05-11.

**Fix aplicado (2026-06-03):** `run_analysis.py` → `generate_html_via_claude()` ahora llama node directamente:
```python
node_exe = r"C:\Program Files\nodejs\node.exe"
cli_js   = str(Path.home() / ".claude" / "node_modules" / "@anthropic-ai" / "claude-code" / "dist" / "cli.js")
result = subprocess.run([node_exe, cli_js, "--print"], input=prompt, ...)
```
Ver [[feedback_claude_cli_scheduler]] para patrón generalizable.

**Horario actualizado:** 08:00 → 13:00 para ambas tareas (2026-06-03). XMLs actualizados en `config/`.

**StartWhenAvailable=true** ya estaba activo — si la computadora está apagada a las 13:00, la tarea corre en cuanto el usuario se loguea.

**Fix aplicado (2026-04-13):** `$ScriptDir` hardcodeado en `run_scheduled.ps1` (ruta absoluta, no dinámica).

**Fix aplicado (2026-04-20):** eliminado `*>> $LogFile` del ps1 → evita PermissionError al lockear el log. `run_analysis.py` maneja su propio logging.

**Fix aplicado (2026-04-21):** prompt refactorizado dato-primero + rolling avg baseline (8 semanas weekly, 6 meses monthly) para evitar falsas alarmas WoW.

**Grid doc IDs (links permanentes):**
- Weekly: `GRID_WEEKLY_DOC_ID=01KP443ZWF1MY7058XXP3CMQRF`
- Monthly: `GRID_MONTHLY_DOC_ID=01KNJ8JNMEXWDZBS4R5265AYH7`

**Why:** El patrón "corre OK manualmente → falla desde Task Scheduler sin log" se repite cuando hay bash -lc sin TTY. Siempre bypassear claude.cmd y llamar node directo.

**How to apply:** Si un reporte deja de llegar, verificar primero `generate_html_via_claude()` en `run_analysis.py` — que use node directo, no `claude.cmd`. Si el scheduler falla con `rc=1` stderr vacío, es casi siempre el bash -lc sin TTY.
