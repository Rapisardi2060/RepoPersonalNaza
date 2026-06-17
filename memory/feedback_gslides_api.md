---
name: feedback-gslides-api
description: "Google Slides API patterns en Python — alineamiento, borders, quota project, PowerShell traps"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: a72721aa-ef83-4b65-ab39-de42274bb91c
---

# Google Slides API — Patrones correctos en Python (Windows)

Reglas descubiertas al crear presentaciones via `slides.googleapis.com`:

## Alineamiento de texto
Usar `"START"` / `"CENTER"` / `"END"` — NO `"LEFT"` / `"RIGHT"`.
```python
{"updateParagraphStyle": {"style": {"alignment": "START"}, "fields": "alignment"}}
```
**Why:** La API usa el enum de proto (`START`/`END`), no strings CSS. Devuelve 400 con "LEFT".

## Eliminar bordes de shapes
NO usar `"weight": 0` (400 error). Usar `propertyState: NOT_RENDERED`:
```python
{"updateShapeProperties": {
    "shapeProperties": {"outline": {"propertyState": "NOT_RENDERED"}},
    "fields": "shapeBackgroundFill,outline.propertyState"
}}
```
**Why:** Weight 0 falla con "should not be less than or equal to zero".

## Quota project obligatorio
Agregar header `x-goog-user-project: meli-bi-data` en todos los requests.
Sin él, la API retorna 403 "requires a quota project".
```python
req.add_header("x-goog-user-project", "meli-bi-data")
```

## PowerShell + código Python con `r:`
Si el código Python contiene `r:` (ej: `r += algo` como variable `r` más `:`), PowerShell lo interpreta como drive path y bloquea con "Remove-Item on system path 'r:'".
**Solución:** Siempre escribir el script Python a un archivo `.py` con `Write` tool y ejecutar con `python.exe path/to/script.py`. Nunca meter código Python con `r:` en here-strings de PowerShell.

## Encoding en stdout
Para evitar charmap errors al imprimir respuestas JSON con caracteres no-ASCII:
```python
sys.stdout.buffer.write(response_bytes)
```
En vez de `print(response.decode())`.

**How to apply:** Cada vez que se genere una presentación de Google Slides via API en Windows.
