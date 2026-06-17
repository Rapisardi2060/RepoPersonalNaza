## Error Handling

### Authentication Timeout

If authentication takes longer than 2 minutes (max wait time):

```
⏰ Timeout: Autenticación no completada

El formulario de Shield no apareció después de 2 minutos.

Posibles causas:
1. No completaste la autenticación de Okta en el navegador
2. No tenés acceso a Shield
3. Problemas de red o conectividad

Por favor:
1. Verificá el navegador abierto y completá la autenticación si está pendiente
2. Confirmá que tenés acceso a https://shield.adminml.com
3. Si el problema persiste, intentá crear el ticket manualmente

¿Querés que intente nuevamente? [Y/n]
```

**Note:** Authentication is automatically detected via polling (Step 2), so this timeout should rarely occur. Users don't need to manually signal when authentication completes.

### Permission Not Found in Dropdown

If the permission is not found in the dropdown options:

```javascript
// After opening dropdown, get all available options
const availableOptions = await playwright_get_visible_text();

// Parse options and show to user
const optionsList = /* extract from HTML */;

console.log("⚠️  No se encontró el permiso exacto: " + PERMISSION);
console.log("\nOpciones disponibles:");
optionsList.forEach((opt, i) => {
  console.log(`${i + 1}. ${opt}`);
});
console.log("\n¿Cuál opción debería usar? [Número o nombre exacto]");
```

### Form Fields Changed

If selectors don't match:

```
❌ Error: No se pudo encontrar el campo esperado

Campo buscado: ${FIELD_NAME}
Selector usado: ${SELECTOR}

El formulario de Shield puede haber cambiado.
Por favor:
1. Verificá el navegador abierto
2. Reportá el issue en el repositorio con detalles del selector
3. Mientras tanto, usá la creación manual o el skill create-ticket (API)

Nota: Se puede tomar un screenshot para debugging si es necesario.
```
