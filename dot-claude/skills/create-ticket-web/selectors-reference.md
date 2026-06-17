## Selector Reference

**For Category 738 (Sandbox) form:**

Based on actual form inspection:

```javascript
// Dropdown trigger (Accesos field)
const ACCESOS_DROPDOWN = 'button[id*="trigger"][aria-label*="Accesos"]';
// Alternative: 'div.andes-dropdown button:has-text("Seleccionar opción")'

// Dropdown option (after dropdown opened)
const DROPDOWN_OPTION = (text) => `text="${text}"`;
// Alternative: (text) => `[role="option"]:has-text("${text}")`

// Email input field
const EMAIL_INPUT = 'input[name="user"]';
// Alternative: 'input[aria-label*="Email del usuario nominal"]'

// Justification textarea
const JUSTIFICATION_TEXTAREA = 'textarea[name="justification"]';
// Alternative: 'textarea[aria-label*="Justificación"]'

// Submit button
const SUBMIT_BUTTON = 'button:has-text("Enviar solicitud")';
// Alternative: 'button[type="submit"]'
```

**For Category 1058 (Data Warehouse) form:**

Based on actual Shield form at https://shield.adminml.com/requests/create/1058:

```javascript
// User type dropdown trigger
const USER_TYPE_DROPDOWN = 'button[aria-label*="Tipo de usuario"]';

// User type option (always "Nominal User")
const USER_TYPE_NOMINAL = 'text="Nominal User"';
// Alternative: 'div[role="option"]:has-text("Nominal User")'

// Email input field
const EMAIL_INPUT = 'input[name="user"]';

// Justification textarea
const JUSTIFICATION_TEXTAREA = 'textarea[name="justification"]';

// Submit button
const SUBMIT_BUTTON = 'button:has-text("Enviar solicitud")';
```

**Example fill sequence for Category 1058:**

```javascript
// Navigate to Category 1058 form
await playwright_navigate({
  url: 'https://shield.adminml.com/requests/create/1058',
  headless: false
});

// Auto-wait for authentication (same polling as Category 738)
// ... polling loop ...

// Click user type dropdown
await browser_click({
  selector: 'button[aria-label*="Tipo de usuario"]'
});

// Wait for dropdown to open
await sleep(1000);

// Select "Nominal User" (always - tool is executed by users)
await browser_click({
  selector: 'text="Nominal User"'
});

// Fill email field
await browser_type({
  selector: 'input[name="user"]',
  value: SHIELD_EMAIL
});

// Fill justification field
// NOTE: Justification includes project/dataset/table info in text
await browser_type({
  selector: 'textarea[name="justification"]',
  value: JUSTIFICATION
});

// Submit form automatically
await browser_click({
  selector: 'button:has-text("Enviar solicitud")'
});

// Extract ticket ID from redirect URL or confirmation
// Same as Category 738
```

**Success message for Category 1058:**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Ticket creado exitosamente
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎫 Ticket ID: ${TICKET_ID}
🔗 URL: https://shield.adminml.com/requests/${TICKET_ID}

📋 Detalles:
   • Tipo de usuario: Nominal User
   • Email: ${SHIELD_EMAIL}
   • Justificación: Necesito accesos para poder hacer análisis de datos
   • Categoría: BigQuery - Acceso Data Warehouse (1058)

⏳ Estado: Pendiente de aprobación
   • Requiere aprobación de tu manager
   • Requiere aprobación del equipo de Data Warehouse
   • Recibirás notificaciones por email

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**Selector detection strategy:**

1. Try ID-based selectors first (most stable)
2. Fallback to name attribute
3. Fallback to aria-label
4. Last resort: text content

**If selectors break:**
- Take screenshot of current page
- Use browser_snapshot to inspect form structure
- Extract actual IDs and update selectors
- Report to user: "Form structure changed, please update selectors"
