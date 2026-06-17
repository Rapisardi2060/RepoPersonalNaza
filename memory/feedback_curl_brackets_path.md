---
name: feedback-curl-brackets-path
description: "curl falla con paths que tienen corchetes [brackets] — usar Python urllib para uploads a Grid desde Windows"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: a1b2cabb-1648-42e4-83cd-66b9e0d54c6f
---

`curl -F "file=@path/con/[brackets]/archivo.html"` falla con **exit code 6** en Windows cuando el path contiene `[` o `]` (como `[MLM-TC]`). El shell interpreta los corchetes como globbing/character class, el path no se resuelve y curl reporta error de DNS/host.

**Why:** Descubierto al intentar subir `[MLM-TC] - Trafico Landings.../estrategia-tc-q4.html` vía curl Bash — fallaba con exit 6 aunque la VPN estuviera conectada.

**How to apply:** Para cualquier upload a Grid (o cualquier curl con `-F file=@...`) donde el path contenga `[`, `]`, espacios u otros caracteres especiales: usar **Python urllib** multipart en su lugar.

Patrón funcional:
```python
import urllib.request, json, ssl
boundary = '----FormBoundaryXXX'
config = json.dumps({'doc_id': '...', ...})
with open(filepath, 'rb') as f: fd = f.read()
body = (f'--{boundary}\r\nContent-Disposition: form-data; name="config"\r\n\r\n{config}\r\n'.encode()
      + f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="archivo.html"\r\nContent-Type: text/html\r\n\r\n'.encode()
      + fd + f'\r\n--{boundary}--\r\n'.encode())
req = urllib.request.Request('https://grid.melioffice.com/api/v1/engine/run', data=body,
      headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}, method='POST')
ctx = ssl.create_default_context()
with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
    d = json.loads(r.read().decode('utf-8'))
```

Ver también: [[feedback-html-patch-scripts]], [[feedback-powershell-curl-grid]]
