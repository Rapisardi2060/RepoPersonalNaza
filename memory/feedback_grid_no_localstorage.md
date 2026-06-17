---
name: feedback_grid_no_localstorage
description: Grid rechaza HTMLs que usan localStorage/sessionStorage/cookies — usar solo window.GRID.state
type: feedback
originSessionId: 76e0e96e-e3ec-46ae-badc-d02bd7007965
---
HTMLs hosteados en Grid NO pueden usar `localStorage`, `sessionStorage` ni `document.cookie`. Grid valida esto en el upload y rechaza el archivo con error `file_replaced: Upload rejected`.

**Why:** Grid inyecta `window.GRID.state` como capa de persistencia server-side, colaborativa y cross-browser. El uso de browser storage APIs rompe ese modelo.

**How to apply:** En cualquier HTML destinado a Grid, usar exclusivamente `window.GRID.state.get()` (async) y `window.GRID.state.set(obj)` para persistencia. Si el HTML debe funcionar también fuera de Grid, aceptar que sin GRID el estado no persiste (sin fallback a localStorage). Patrón correcto:

```js
// Cargar
let state = null;
if (window.GRID?.state?.get) {
  try { state = await window.GRID.state.get(); } catch(e) {}
}

// Guardar (con debounce recomendado)
if (window.GRID?.state?.set) {
  window.GRID.state.set({ ...data, updated_at: Date.now() });
}
```
