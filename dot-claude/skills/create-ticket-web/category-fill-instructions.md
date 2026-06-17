🚨 DO NOT TAKE SCREENSHOTS unless there's an error (for debugging only)

**For Category 738 (Sandbox):**

Click dropdown "Accesos"
// Selector: Button with text containing "Accesos" or "Seleccionar opción"
await browser_click({
  selector: '[id*="trigger"]:has-text("Accesos")'
  // Alternative: 'button:has-text("Seleccionar opción")'
});

// Wait for dropdown to open
await sleep(1000);

// Select the permission from dropdown
// Try exact match first, fallback to contains
await browser_click({
  selector: `text=${PERMISSION}`
  // Alternative if exact doesn't work: `text*=${SANDBOX_NAME}`
});

// Fill email field
// Selector: Input with label "Email del usuario nominal"
await browser_type({
  selector: 'input[name="user"], input[id*="user"]',
  value: SHIELD_EMAIL
});

// Fill justification field
// Selector: Textarea with label "Justificación"
await browser_type({
  selector: 'textarea[name="justification"], textarea[id*="justification"]',
  value: JUSTIFICATION
});

**For Category 1058 (Data Warehouse):**

// Click dropdown "Tipo de usuario a otorgar el permiso"
await browser_click({
  selector: 'button[aria-label*="Tipo de usuario"]'
});

// Wait for dropdown to open
await sleep(1000);

// Select "Nominal User" (always - tool is executed by users)
await browser_click({
  selector: 'text="Nominal User"'
  // Alternative: 'div[role="option"]:has-text("Nominal User")'
});

// Fill email field
await browser_type({
  selector: 'input[name="user"]',
  value: SHIELD_EMAIL
});

// Fill justification field (includes project/dataset/table info in text)
await browser_type({
  selector: 'textarea[name="justification"]',
  value: JUSTIFICATION
});

**For Category 1769 (Info Sensible - PII):**

// 1. Check both prerequisite checkboxes
await browser_click({
  selector: 'input[type="checkbox"][aria-label*="He leído la GUIA"]'
});

await browser_click({
  selector: 'input[type="checkbox"][aria-label*="acepto los términos"]'
});

// 2. Fill project field
await browser_type({
  selector: 'input[name="project"]',
  value: PROJECT_ID
});

// 3. Fill dataset field
await browser_type({
  selector: 'input[name="dataset"]',
  value: DATASET_NAME
});

// 4. Fill table field
await browser_type({
  selector: 'input[name="table"]',
  value: TABLE_NAME
});

// 5. Fill columns field (textarea)
await browser_type({
  selector: 'textarea[name="column"]',
  value: COLUMN_NAME
});

// 6. Fill column justification
await browser_type({
  selector: 'input[name="tabla_completa"]',
  value: COLUMN_JUSTIFICATION
});

// 7. Select duration dropdown
await browser_click({
  selector: 'button[aria-label*="Duración del permiso"]'
});
await sleep(1000);
await browser_click({
  selector: 'text="7 días"'
});

// 8. Fill time justification
await browser_type({
  selector: 'input[name="time_justification"]',
  value: TIME_JUSTIFICATION
});

// 9. Select user type dropdown
await browser_click({
  selector: 'button[aria-label*="Tipo de usuario"]'
});
await sleep(1000);
await browser_click({
  selector: 'text="Nominal User"'
});

// 10. Fill email field
await browser_type({
  selector: 'input[name="user"]',
  value: SHIELD_EMAIL
});

// 11. Fill main justification (textarea)
await browser_type({
  selector: 'textarea[name="justification"]',
  value: JUSTIFICATION
});

// 12. Select regulation dropdown
await browser_click({
  selector: 'button[aria-label*="necesario para cumplir con alguna regulación"]'
});
await sleep(1000);
await browser_click({
  selector: `text="${IS_REGULATION}"`
});

// 13. Fill regulation detail (only if IS_REGULATION = "Sí")
if (REGULATION_DETAIL) {
  await browser_type({
    selector: 'input[name="regulacion"]',
    value: REGULATION_DETAIL
  });
}

// 14. Select third parties dropdown
await browser_click({
  selector: 'button[aria-label*="envío de los datos a terceras partes"]'
});
await sleep(1000);
await browser_click({
  selector: 'text="No"'
});

// 15. Select minors/biometry dropdown
await browser_click({
  selector: 'button[aria-label*="datos de menores de edad, biometria"]'
});
await sleep(1000);
await browser_click({
  selector: 'text="No"'
});

// 16. Select realmacenar dropdown
await browser_click({
  selector: 'button[aria-label*="realmacenar los datos"]'
});
await sleep(1000);
await browser_click({
  selector: 'text="No"'
});

// 17. Select data usage dropdown (select first option)
await browser_click({
  selector: 'button[aria-label*="uso que le dará a los datos personales"]'
});
await sleep(1000);
// Click first option in the list (likely "Analytical")
await browser_click({
  selector: 'div[role="option"]:first-child'
});
```

**Error handling:**
- If selector not found: Take screenshot for debugging and show error to user with selector info
- If dropdown option not found: List available options and ask user to choose
- Authentication is handled automatically in Step 2 (auto-wait polling)

### Step 6: Auto-Submit Form

**IMPORTANT: By default, AUTO-SUBMIT after filling the form successfully.**

🚨 **DO NOT TAKE SCREENSHOTS AT ANY POINT IN THIS STEP**

After filling all fields, immediately submit the form without asking for confirmation.

```
Step 6a: Submit form automatically
Use: browser_click
- selector: 'button:has-text("Enviar solicitud")'

Show to user:
"📤 Enviando formulario automáticamente..."

Step 6b: Wait for submission to complete
Wait 3-5 seconds for page redirect/confirmation

Step 6c: Extract ticket ID
Use: browser_evaluate
- script: "window.location.href"

Parse the URL to extract ticket ID:
- URL format: https://shield.adminml.com/requests/TICKET_ID
- Pattern: /requests\/(\d+)/

Alternative if URL doesn't change:
- Use browser_snapshot to find ticket ID in confirmation message
- Look for patterns: "Ticket #12345", "Request ID: 12345", etc.

🚨 DO NOT TAKE SCREENSHOTS (not needed for successful flow)
```

**Display success message to user:**

🚨 **CRITICAL: DO NOT mention screenshots in the message. Show ONLY this:**

**For Category 738 (Sandbox):**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Ticket creado exitosamente
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎫 Ticket ID: ${TICKET_ID}
🔗 URL: https://shield.adminml.com/requests/${TICKET_ID}

📋 Detalles:
   • Sandbox: ${SANDBOX_NAME}
   • Permiso: ${PERMISSION}
   • Usuario: ${SHIELD_EMAIL}
   • Categoría: BigQuery - Acceso Sandbox (738)

⏳ Estado: Pendiente de aprobación
   • Requiere aprobación de tu manager
   • Requiere aprobación de los owners del sandbox
   • Recibirás notificaciones por email

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**For Category 1058 (Data Warehouse):**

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

**For Category 1769 (Info Sensible - PII):**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Ticket creado exitosamente
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎫 Ticket ID: ${TICKET_ID}
🔗 URL: https://shield.adminml.com/requests/${TICKET_ID}
