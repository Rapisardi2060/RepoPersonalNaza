---
name: Ejecutar BQ queries en Windows via Python subprocess
description: El patrón correcto para ejecutar bq.cmd en Windows — stdin redirect con cmd/c falla, usar Python subprocess con shell=True e input=sql
type: feedback
originSessionId: e54ffb8b-463b-449e-8f49-c5ffa3956d7c
---
Para ejecutar queries BQ en Windows con rutas con espacios (como "CLAUDE TOOLS"), el único patrón confiable es Python subprocess:

```python
import subprocess
sql = "SELECT ..."  # o leer de archivo
bq = r'C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin\bq.cmd'
cmd_str = f'"{bq}" query --use_legacy_sql=false --format=json --max_rows=100 --project_id=meli-bi-data'
r = subprocess.run(cmd_str, input=sql, capture_output=True, text=True, timeout=1800, shell=True)
print(r.stdout)
```

**Why:** `cmd /c "bq.cmd ... < /tmp/file.sql"` cuelga indefinidamente porque el stdin redirect no llega a bq — causó un proceso bloqueado por >1 hora. La causa es que `/tmp` en bash no es reconocido por cmd.exe, por lo que bq espera stdin interactivo y nunca termina.

**How to apply:**
- Siempre usar Python subprocess con `shell=True` y `input=sql` para ejecutar bq en este entorno
- Python path: `C:/Users/nrapisardi/AppData/Local/Programs/Python/Python313/python.exe`
- `python3` no está en PATH — usar `python` o el path completo
- Para queries >10 minutos usar `timeout=1800` (30 min)
- El SQL puede tener backticks (table refs BQ) — no hay problema porque Python no los interpreta
