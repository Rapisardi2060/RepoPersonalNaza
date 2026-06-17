---
name: feedback-html-patch-scripts
description: Para editar HTMLs complejos con Python multiline en Bash — escribir script a archivo Temp y ejecutar
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 701354f0-9a78-4948-a154-ab6bf13b136a
---

Para editar HTMLs complejos generando código Python con strings largos o caracteres especiales: **nunca usar heredoc en Bash** (`<< 'PYEOF'`), porque falla silenciosamente cuando el contenido tiene comillas u otros caracteres problemáticos.

**Why:** En la sesión [MLM-TC] Trafico Landings, los scripts heredoc fallaban con SyntaxError o simplemente no ejecutaban. Escribir el script a un archivo temp y ejecutarlo separadamente funcionó perfectamente.

**How to apply:**
1. Usar `Write` tool para crear el `.py` en `C:\Users\nrapisardi\AppData\Local\Temp\patchN.py`
2. Ejecutar con `Bash: "C:\...\python.exe" "C:/.../patchN.py"`
3. Para reemplazos en HTML: usar `re.compile(pattern, re.DOTALL)` para encontrar secciones completas y reemplazarlas
4. Para slides HTML generadas programáticamente: generar el HTML con f-strings en Python (más seguro que concatenar en Bash)
5. Upload a Grid desde Bash con curl multipart (no PowerShell — el `--% ` token no siempre funciona en todos los contextos)
