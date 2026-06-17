# Create Ticket Web - Playwright Automation

Skill para crear tickets de Shield usando automatización web con Playwright, como alternativa al método basado en API.

## Prerequisites

Este skill requiere el **Playwright MCP Server** instalado en tu entorno de Claude Code.

### Instalación del Playwright MCP Server

**Opción A: Desde el Marketplace Oficial (Recomendado)**

El Playwright MCP viene preinstalado como parte del marketplace oficial de plugins de Claude Code en:
```
.claude/plugins/marketplaces/claude-plugins-official/external_plugins/playwright
```

Verifica que esté disponible ejecutando:
```bash
/mcp
```

Deberías ver las herramientas del Playwright MCP listadas con el prefijo:
```
mcp__plugin_playwright_playwright__browser_*
```

**Opción B: Instalación Manual (Standalone)**

Si no tienes acceso al marketplace oficial, instala manualmente:
```bash
npm install -g @playwright/mcp@latest
```

Luego configura en tu `~/.claude.json` o `~/.config/claude-code/mcp.json`:
```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

**Nota:** Este skill está optimizado para usar los nombres de herramientas del marketplace oficial (`mcp__plugin_playwright_playwright__browser_*`). Si usas instalación standalone, puede que necesites ajustar los nombres de herramientas en `allowed-tools`.

## ¿Cuándo usar este skill?

| Escenario | create-ticket-web | create-ticket (API) |
|-----------|-------------------|---------------------|
| Necesitas ver el formulario | ✅ | ❌ |
| La API no funciona | ✅ | ❌ |
| Testing de cambios en Shield | ✅ | ❌ |
| Debugging | ✅ | ❌ |
| Automatización rápida | ❌ | ✅ |
| Operaciones batch | ❌ | ✅ |

## Estado de Implementación

- ✅ **Categoría 738** (Sandbox): Completamente implementado - 3 campos
- ✅ **Categoría 1058** (Data Warehouse): Completamente implementado - 3 campos
- ✅ **Categoría 1769** (PII/Info Sensible): Completamente implementado - 17 campos

## Ejemplo de Uso

### Categoría 738: Sandbox

```bash
/create-ticket-web dataset="meli-sbox:SHIPPING_BI.AGENT_RULES"
```

**Flujo:**
1. Detecta automáticamente que es un sandbox (categoría 738)
2. Extrae el nombre del sandbox: `SHIPPING_BI`
3. Abre el navegador en el formulario de Shield
4. Completa automáticamente 3 campos:
   - Accesos: `SHIPPING_BI - READER`
   - Email: Tu email de git config
   - Justificación: Texto generado automáticamente
5. Espera autenticación Okta (auto-detecta cuando completa)
6. Envía automáticamente el formulario

### Categoría 1058: Data Warehouse

```bash
/create-ticket-web \
  dataset="meli-bi-data.WHOWNER.TABLE_NAME" \
  error_message="Caller does not have required permission to use project meli-bi-data"
```

**Completa 3 campos:**
- Tipo de usuario: Nominal User
- Email: git config user.email
- Justificación: "Necesito accesos para poder hacer análisis de datos"

### Categoría 1769: PII/Info Sensible

```bash
/create-ticket-web \
  error_message="policy tag Data Protection - project-id - 29 : personal_id-TBL-LK_KYC_VAULT_USER-KYC_IDENTIFICATION_NUMBER"
```

**Completa 17 campos automáticamente:**
- Checkboxes de requisitos (2)
- Proyecto/Dataset/Tabla/Columnas
- Duración, justificaciones
- Tipo de usuario, email
- Preguntas de compliance (regulación, terceras partes, menores, etc.)

### Con justificación personalizada

```bash
/create-ticket-web \
  dataset="meli-sbox:DATA_TEAM.TEST_TABLE" \
  justification="Necesito acceso temporal para testing del proyecto X. Duración: 7 días."
```

## Ventajas vs API

### ✅ Pros de Web Automation

1. **Visibilidad**: Ves exactamente qué se está completando
2. **Confiabilidad**: Si Shield cambia la API, el formulario web sigue funcionando
3. **Debugging**: Screenshots en cada paso
4. **Validación**: Puedes revisar antes de enviar
5. **Fallback**: Funciona cuando la API está caída

### ❌ Cons de Web Automation

1. **Velocidad**: ~10-15 segundos vs ~2 segundos de API
2. **UI Dependiente**: Los selectores pueden cambiar si Shield actualiza el frontend
3. **Requiere Browser**: No funciona en ambientes headless sin display
4. **Un ticket a la vez**: No soporta batch operations

## Arquitectura Técnica

### Detección de Categoría

Mismo algoritmo que `create-ticket`:

```
meli-sbox:SANDBOX.TABLE → Categoría 738
policy tag error → Categoría 1769
WHOWNER/DATAMART → Categoría 1058
```

### Selectores del Formulario (Cat 738)

```javascript
{
  accesos_dropdown: 'button[id*="trigger"][aria-label*="Accesos"]',
  email_input: 'input[name="user"]',
  justification_textarea: 'textarea[name="justification"]',
  submit_button: 'button:has-text("Enviar solicitud")'
}
```

### Manejo de Errores

1. **Autenticación requerida**: Pausa y espera que el usuario complete el login
2. **Selector no encontrado**: Captura screenshot y reporta el problema
3. **Permiso no existe en dropdown**: Lista opciones disponibles y pide selección
4. **Formulario cambió**: Reporta el issue y sugiere usar API como fallback

## Desarrollo Futuro

### Mejoras Planeadas

- [ ] Modo headless con screenshots (sin ventana visible)
- [ ] Auto-recovery de selectores (intentar alternativas si falla)
- [ ] Annotated screenshots (resaltar campos completados)
- [ ] Export de datos del formulario como JSON
- [ ] Checking de estado del ticket post-submission
- [ ] Integración con monitoring para detectar cambios en el form

## Testing

### Test Manual

```bash
# 1. Navegar a shield y observar formulario
cd skill/create-ticket-web
claude code  # o usar /create-ticket-web desde cualquier lugar

# 2. Crear ticket de prueba (Categoría 738/1058: auto-submit automático)
/create-ticket-web dataset="meli-sbox:SHIPPING_BI.TEST"

# El skill:
# - Abre el navegador
# - Completa todos los campos automáticamente
# - Envía el formulario automáticamente (categorías 738/1058)
# - Reporta el ticket ID

# 3. Crear ticket PII (Categoría 1769: revisión manual requerida)
/create-ticket-web dataset="meli-bi-data:DATASET.LK_KYC_VAULT_USER"

# El skill:
# - Abre el navegador
# - Completa todos los 17 campos automáticamente
# - PAUSA y pide que revises manualmente
# - Dejas el navegador abierto para tu revisión
# - TÚ haces clic en "Enviar solicitud" cuando estés listo
```

### Selectores a Validar

Si el formulario cambia, verifica estos selectores:

```bash
# Abrir formulario e inspeccionar
open https://shield.adminml.com/requests/create/738

# Elementos clave:
# 1. Dropdown "Accesos" - buscar id del trigger button
# 2. Input "Email del usuario nominal" - buscar name o id
# 3. Textarea "Justificación" - buscar name o id
# 4. Button "Enviar solicitud" - buscar texto exacto
```

## Troubleshooting

### Browser no abre

```bash
# Verificar que Playwright MCP esté instalado
playwright --version  # debe existir

# Si falla, reinstalar
npm install -g playwright
playwright install
```

### Selectores no funcionan

```bash
# 1. Tomar screenshot del formulario
playwright screenshot --url "https://shield.adminml.com/requests/create/738" \
  --output shield-form-current.png

# 2. Inspeccionar HTML
playwright get-html --url "https://shield.adminml.com/requests/create/738"

# 3. Actualizar selectores en SKILL.md sección "Selector Reference"
```

### Autenticación falla

```bash
# 1. Verificar que estás logueado en Shield
open https://shield.adminml.com

# 2. Si no estás logueado, el skill pausará y pedirá que completes auth
# 3. Después de auth, el skill continuará automáticamente
```

## Comparación con create-ticket (API)

| Aspecto | create-ticket-web | create-ticket |
|---------|-------------------|---------------|
| Velocidad | ~10-15 seg | ~2 seg |
| Visibilidad | ✅ Full | ❌ Solo resultado |
| Debugging | ✅ Screenshots | ⚠️ API errors |
| Confiabilidad | ⚠️ UI changes | ⚠️ API changes |
| Batch | ❌ No | ✅ Sí |
| Headless | ⚠️ Con display | ✅ Totalmente |
| Validación pre-submit | ✅ Sí | ❌ No |

## Contribuir

Si el formulario de Shield cambia:

1. Actualizar selectores en `SKILL.md` sección "Selector Reference"
2. Agregar screenshots del nuevo formulario
3. Testear con los 3 ejemplos básicos
4. Crear PR con los cambios

## Referencias

- **Skill original (API)**: `../create-ticket/SKILL.md`
- **Prompt base**: `../../prompts/request_shield_access/main.md`
- **Shield URL**: https://shield.adminml.com
- **Playwright MCP**: https://github.com/playwright/mcp
