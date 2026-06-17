---
name: grid-colaborativo
description: >-
  Agrega persistencia colaborativa via window.GRID.state a un HTML embebido en Grid.
  Implementa el patrón get/set con fallback localStorage, detección de conflictos
  via updated_at, e indicador de conexión (● GR). Usar cuando un HTML necesita
  persistir estado compartido entre múltiples viewers en Grid.
argument-hint: '<path/to/file.html> [--key <state-key>] [--no-conflict-detection]'
allowed-tools: Read, Edit, Bash, AskUserQuestion
---

# grid-colaborativo

User input: $ARGUMENTS

Agrega persistencia colaborativa GRID.state a un HTML existente.

---

## Step 1 — Parsear argumentos

- `HTML_FILE` = primer argumento (path al archivo HTML). Si está vacío, preguntar: "¿Cuál es el path del HTML al que querés agregar GRID.state?"
- `STATE_KEY` = valor de `--key <nombre>`. Si no se provee, inferirlo del nombre del archivo (ej: `porotos-tracker.html` → `porotos`). Confirmar con el usuario antes de continuar.
- `CONFLICT_DETECTION` = `true` salvo que se pase `--no-conflict-detection`

---

## Step 2 — Leer el archivo

Leer `HTML_FILE` completo.

Identificar:
1. ¿Ya existe una función `loadData()` o `saveData()`? → si sí, modificarlas en lugar de crearlas
2. ¿Existe ya algún uso de `window.GRID`? → si sí, actualizar en lugar de reescribir
3. ¿Hay una clave de `localStorage` definida? → capturarla como `STORAGE_KEY`
4. ¿Hay un indicador de estado GRID (`● GR`)? → si ya existe, no duplicar

---

## Step 3 — Implementar el patrón

### 3a. Variable de control de conflicto (solo si `CONFLICT_DETECTION = true`)

Agregar antes de `loadData()`:

```javascript
let _gridLastUpdatedAt = null; // para detección de conflictos
```

### 3b. loadData() — GRID.state primero, localStorage como fallback

Reemplazar o crear `loadData()` con este patrón:

```javascript
async function loadData() {
  // 1. GRID.state (fuente primaria — persiste entre viewers)
  if (window.GRID && window.GRID.state) {
    try {
      const { state, updated_at } = await window.GRID.state.get();
      _gridLastUpdatedAt = updated_at;                          // guardar para conflict detection
      if (state && state[STATE_KEY]) {
        // [APLICAR state[STATE_KEY] a las variables del app]
        setGridIndicator('ok');
        return;
      }
    } catch(e) {
      console.warn('GRID.state.get failed:', e);
      setGridIndicator('error');
    }
  } else {
    setGridIndicator('off');
  }
  // 2. localStorage (fallback local)
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      // [APLICAR JSON.parse(stored) a las variables del app]
    }
  } catch(e) { console.warn('localStorage.get failed:', e); }
}
```

> **IMPORTANTE:** Reemplazar `[APLICAR ...]` con el código real del app según las variables que maneja.

### 3c. saveData() — GRID.state + localStorage

Reemplazar o crear `saveData()`:

```javascript
async function saveData() {
  const payload = { /* [construir payload con los datos del app] */ };

  // 1. GRID.state
  if (window.GRID && window.GRID.state) {
    try {
      // Conflict detection: verificar si otro viewer modificó el estado
      if (_gridLastUpdatedAt !== null) {
        const { updated_at } = await window.GRID.state.get();
        if (updated_at !== _gridLastUpdatedAt) {
          console.warn('GRID.state: conflicto detectado — estado fue modificado por otro viewer');
          // Estrategia: last-write-wins (guardar igual) o mostrar aviso
          // → Por defecto usar last-write-wins y actualizar _gridLastUpdatedAt
        }
      }
      const { state } = await window.GRID.state.get();
      await window.GRID.state.set({ ...(state || {}), [STATE_KEY]: payload });
      const { updated_at: newTs } = await window.GRID.state.get();
      _gridLastUpdatedAt = newTs;
      setGridIndicator('ok');
    } catch(e) {
      console.warn('GRID.state.set failed:', e);
      setGridIndicator('error');
    }
  }
  // 2. localStorage siempre (redundancia local)
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  } catch(e) { console.warn('localStorage.set failed:', e); }
}
```

> Si `CONFLICT_DETECTION = false`, omitir el bloque de conflict detection y usar directamente el `get()` para spread.

### 3d. Indicador de conexión GRID

Agregar la función `setGridIndicator()` si no existe:

```javascript
function setGridIndicator(state) {
  const el = document.getElementById('gridIndicator');
  if (!el) return;
  if (state === 'ok')    el.innerHTML = '<span title="GRID.state conectado" style="color:#00A650">● GR</span>';
  else if (state === 'error') el.innerHTML = '<span title="Error GRID.state" style="color:#F23D4F">✕ GR</span>';
  else                   el.innerHTML = '<span title="Sin GRID.state (local)" style="color:#BBBBBB">— GR</span>';
}
```

Y agregar en el HTML (en el header/navbar) el elemento:

```html
<span id="gridIndicator" style="font-size:12px;font-weight:600;margin-left:8px">— GR</span>
```

---

## Step 4 — Aplicar los cambios

Usar `Edit` para modificar el archivo:

1. Si ya había funciones `loadData()` / `saveData()` → reemplazarlas con las versiones nuevas
2. Si no existían → agregar el bloque completo antes del cierre `</script>`
3. Agregar `_gridLastUpdatedAt` en la sección de variables globales
4. Agregar `<span id="gridIndicator">` en el HTML si no existe

No modificar ninguna otra lógica del app.

---

## Step 5 — Verificar y reportar

Confirmar los cambios aplicados:

```
## grid-colaborativo aplicado

- Archivo: <HTML_FILE>
- State key: `<STATE_KEY>`
- Conflict detection: <on/off>
- Indicador GR: <nuevo/ya existía>

### Patrón implementado
- loadData(): GRID.state.get() → { state, updated_at } → fallback localStorage
- saveData(): GRID.state.set({ ...state, <STATE_KEY>: payload }) + localStorage
- _gridLastUpdatedAt: rastrea el timestamp del último get exitoso

### Próximos pasos
1. Abrir el HTML en Grid para verificar que ● GR aparece en verde
2. Editar desde dos browsers distintos para probar conflict detection
3. Si querés subir el archivo: `/grid-sharing:grid`
```

---

## Notas de comportamiento

- **Nunca** sobreescribir el `state` completo sin spread: siempre `{ ...(state || {}), [STATE_KEY]: payload }` para no pisar keys de otros apps en el mismo doc
- **`confirm()` y `alert()` están bloqueados** dentro de iframes de Grid — usar confirmación inline (doble-click u otro mecanismo visual) si el conflict detection requiere intervención del usuario
- Si `window.GRID` no está disponible (dev local), el skill debe degradar gracefully a localStorage sin errores
- El `_gridLastUpdatedAt` se actualiza en cada `get()` exitoso dentro de `saveData()` para mantener la referencia fresca
