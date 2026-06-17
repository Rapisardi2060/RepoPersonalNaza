---
name: feedback-powershell-curl-grid
description: PowerShell + curl.exe para uploads a Grid requiere token --% para que el JSON no se rompa
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 0aec780d-f1c7-47c0-b99b-f10bbc841246
---

En PowerShell, al usar `curl.exe` (no el alias Invoke-WebRequest) con `-F "config={...}"`, los quotes del JSON se rompen y Grid devuelve "Invalid JSON".

**Why:** PowerShell interpreta y stripea los quotes del argumento antes de pasarlo al ejecutable nativo.

**How to apply:** Siempre usar el stop-parsing token `--%` antes de los argumentos al llamar a `curl.exe` para uploads a Grid:

```powershell
& "C:\Windows\System32\curl.exe" --% -s -X POST "https://grid.melioffice.com/api/v1/engine/run" -F "config={\"doc_id\":\"DOC_ID\"}" -F "file=@C:\ruta\archivo.html"
```

Sin `--% `, el JSON llega como `{doc_id:DOC_ID}` (sin quotes) y el engine lo rechaza. Con `--% `, PowerShell deja de parsear y curl.exe recibe el argumento intacto.
