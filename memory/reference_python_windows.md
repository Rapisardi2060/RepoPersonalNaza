---
name: reference_python_windows
description: "Path real de Python en Windows — python3 falla en PowerShell non-interactive, usar path absoluto"
metadata: 
  node_type: memory
  type: reference
  originSessionId: 895d4f7a-98c9-4829-9667-34fa661ca953
---

En sesiones PowerShell non-interactive (como Claude Code), `python3` y `python` del sistema pueden fallar con "no se encontró Python" aunque estén en PATH.

**Path funcional:**
```
C:\Users\nrapisardi\AppData\Local\Programs\Python\Python313\python.exe
```

**Uso en PowerShell:**
```powershell
& "C:\Users\nrapisardi\AppData\Local\Programs\Python\Python313\python.exe" "C:\ruta\al\script.py"
```

**Why:** Descubierto al ejecutar scripts de patch para HTMLs — `python3` del Microsoft Store falla en modo non-interactive. El Python real está en `Programs\Python\Python313`.

**How to apply:** Siempre que se necesite correr Python en PowerShell desde Claude, usar el path absoluto completo.

**Bonus — encoding en Windows:** Al inicio de scripts Python que impriman emoji o caracteres non-ASCII (🟢, ⚪, etc.), agregar:
```python
import sys
sys.stdout.reconfigure(encoding='utf-8')
```
Sin esto, `print()` crashea con `UnicodeEncodeError: 'charmap' codec can't encode character` en la consola cp1252 de Windows. Aplica especialmente a scripts de patch de HTMLs que usan emojis de semáforo.
