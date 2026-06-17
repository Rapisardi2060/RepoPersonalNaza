---
name: create-ticket-web
description: Create Shield access request tickets using web automation (Playwright)
argument-hint: "dataset=<project.dataset.table> [error_type=policy_tag|sandbox_access|permission_denied|access_denied] [project=<id>] [table=<name>] [column=<name>] [query=<SQL>] [priority=normal|high|urgent]"
allowed-tools: Task, Bash, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_click, mcp__plugin_playwright_playwright__browser_type, mcp__plugin_playwright_playwright__browser_screenshot, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_close
category: access-management
tags: [shield, bigquery, access, pii, tickets, playwright, automation]
---

# Create BigQuery Access Ticket (Web Automation)

This skill creates Shield access request tickets for BigQuery tables using Playwright web automation. Automatically invoked by `/bigquery` when access errors occur.

## When to Use

| Scenario | Use This | Use create-ticket (API) |
|----------|----------|-------------------------|
| **Default for /bigquery errors** | ✅ **Yes (default)** | ⚠️ Fallback |
| Visual confirmation needed | ✅ Yes (browser visible) | ❌ No |
| API is down/unavailable | ✅ Yes | ❌ No |
| Headless environments (CI/CD) | ❌ No | ✅ Yes |

## Execution Flow

When invoked, launch a Task subagent with:

**Subagent type**: `general-purpose`

**Working directory**: Read from `~/.query-builder-config.json` field `project_path`. If missing, use current directory.

**High-level workflow:**

```
1. Rate limiting check (max 3 tickets/10min)
2. Parse dataset and error message
3. Validate error is genuinely from BigQuery
4. Detect Shield category (738/1058/1769)
5. Pre-flight check: Shield accessibility
6. Collect user info from git config
7. Launch Playwright, auto-wait for Okta auth
8. Fill form with intelligent defaults
9. Auto-submit and extract ticket ID
10. Report success to user
```

---

### Step 0: Rate Limiting & Deduplication

**CRITICAL**: Check for duplicate tickets before creating.

Use tracking file `~/.shield-tickets-tracker.tmp`:
- Max 3 tickets per 10-minute window
- Deduplication by `(dataset, category)` combination
- Auto-clean entries older than 10 minutes

If limit exceeded or duplicate found: Exit with clear message.

---

### Step 1: Parse Input

Extract from arguments:
- `dataset`: Full path (e.g., `meli-sbox:SANDBOX.TABLE` or `project.dataset.table`) - **REQUIRED**
- `error_type`: Type of error (optional) - values: `policy_tag`, `sandbox_access`, `permission_denied`, `access_denied`
- `project`: Project ID (optional) - pre-extracted and sanitized by bigquery skill
- `table`: Table name (optional) - pre-extracted and sanitized by bigquery skill
- `column`: Column name (optional) - only for policy tag errors
- `query`: Failed SQL query (optional)
- `priority`: Ticket priority (default: "normal")
- `justification`: Custom text (optional)

🔒 **Security Note**: When invoked from bigquery skill, all fields are already sanitized:
- Truncated to safe lengths
- Dangerous shell metacharacters removed (`` ` $();|&<>``)
- Only alphanumeric, underscore, hyphen allowed

If `error_type` is provided, use it directly for category detection instead of parsing error patterns.

Example parsed input:
```bash
DATASET="meli-sbox.SHIPPING_BI.AGENT_RULES"
ERROR_TYPE="sandbox_access"
PROJECT="meli-sbox"
TABLE="AGENT_RULES"
QUERY="SELECT * FROM meli-sbox:SHIPPING_BI.AGENT_RULES"
```

---

### Step 2: Validate BigQuery Error

**If `error_message` provided**: Validate it's genuinely from BigQuery.

**Reject if matches non-BigQuery patterns:**
- HTTP 403 Forbidden (proxy)
- Connection refused/timeout
- DNS resolution errors
- SSL certificate errors

**Require at least one BigQuery pattern:**
- "bigquery" / "BigQuery"
- "policy tag"
- "permission"
- "meli-sbox" / "meli-bi-data"

Exit with clear error if validation fails.

---

### Step 3: Detect Shield Category

**If `error_type` parameter is provided** (from bigquery skill), use it directly:
```bash
case "$ERROR_TYPE" in
    policy_tag)
        CATEGORY="1769"
        CATEGORY_NAME="BigQuery Info Sensible (PII)"
        SHIELD_URL="https://shield.adminml.com/c/1769"
        ;;
    sandbox_access)
        CATEGORY="738"
        CATEGORY_NAME="BigQuery Sandbox"
        SHIELD_URL="https://shield.adminml.com/requests/create/738"
        ;;
    permission_denied|access_denied)
        CATEGORY="1058"
        CATEGORY_NAME="BigQuery Data Warehouse"
        SHIELD_URL="https://shield.adminml.com/requests/create/1058"
        ;;
esac
```

**If `error_type` NOT provided** (manual invocation), detect from dataset/error:

**Category 738 (Sandbox)**:
- Dataset contains `meli-sbox`
- URL: `https://shield.adminml.com/requests/create/738`
- Fields: 3 (Accesos dropdown, Email, Justificación)

**Category 1769 (PII)**:
- Error contains "policy tag" OR table matches PII patterns (LK_KYC_VAULT_*, BT_MP_OPF_*, etc.)
- URL: `https://shield.adminml.com/c/1769`
- Fields: 17 (complex form with compliance questions)

**Category 1058 (Data Warehouse)**:
- Generic access errors (fallback)
- URL: `https://shield.adminml.com/requests/create/1058`
- Fields: 3 (Tipo usuario, Email, Justificación)

Store `CATEGORY` variable for later use.

---

### Step 4: Pre-Flight Check

**Before opening browser**: Verify Shield is accessible.

```bash
HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
  --max-time 10 --connect-timeout 5 --retry 0 \
  "$SHIELD_URL" 2>&1)
```

**Expected status**: 200, 302, or 401

**If fails**: Exit with detailed error (VPN, DNS, Shield down, etc.)

---

### Step 4.5: Form Structure Validation

**After authentication, before filling**: Verify that the expected form elements exist on the page. This catches Shield UI changes early instead of failing mid-form.

```javascript
// Take snapshot after auth
const html = await browser_snapshot();

// Define critical selectors per category
const CRITICAL_SELECTORS = {
  "738":  ['button[aria-label*="Accesos"]', 'input[name="user"]', 'textarea[name="justification"]'],
  "1058": ['button[aria-label*="Tipo de usuario"]', 'input[name="user"]', 'textarea[name="justification"]'],
  "1769": ['input[name="user"]', 'textarea[name="justification"]']  // minimal check for complex form
};

// Check if at least the submit button exists as a proxy for form load
const submitPresent = html.includes('Enviar solicitud');
const criticalFieldMissing = CRITICAL_SELECTORS[CATEGORY].some(sel => !html.includes(sel.split('"')[1]));

if (!submitPresent || criticalFieldMissing) {
  // Take screenshot for debugging
  await browser_screenshot({ filename: "/tmp/shield-form-debug.png" });

  console.error("⚠️  Shield form structure has changed.");
  console.error("   Screenshot saved to /tmp/shield-form-debug.png");
  console.error("   Please update selectors in: SKILLS/create-ticket-web/selectors-reference.md");
  console.error("   Refer to PLAYWRIGHT-TOOLS-VERIFICATION.md for selector update steps.");
  process.exit(1);
}
```

**If validation passes** → proceed to Step 5
**If validation fails** → exit immediately with screenshot and instructions to update `selectors-reference.md`

---

### Step 5: Collect User Info

Get from git config:
```bash
EMAIL=$(git config user.email)
FULL_NAME=$(git config user.name)
```

**If email missing**: Exit with error (user must configure git)

**Security**: Define redaction helpers for logging:
```bash
redact_email()    # user@domain.com → u***@domain.com
redact_project()  # project-id → proj***-id
redact_dataset()  # DATASET_NAME → DATA***AME
```

Use redacted values in all echo statements.

---

### Step 6: Prepare Form Data

Based on detected category, prepare field values.

**Category 738**: Extract sandbox name from dataset
**Category 1058**: Use standard justification text
**Category 1769**: Extract project/dataset/table/column from policy tag error

Generate intelligent defaults:
- Duración: 7 días
- Tipo usuario: Nominal User
- Justificación: Templates based on table type (KYC, OPF, CCARD)

---

### Step 7: Launch Playwright & Fill Form

**Navigate** to Shield URL (determined by category)

**Auto-wait for authentication** (up to 2 minutes):
```javascript
// Poll every 2 seconds for form presence
while (not_authenticated && retries < 60) {
  html = browser_snapshot()
  if (html.contains(expected_form_indicator)) break
  sleep(2000)
}
```

**Fill form fields**:

🚨 **CRITICAL**: You MUST follow the EXACT fill sequence from [category-fill-instructions.md](category-fill-instructions.md)

**DO NOT:**
- ❌ Skip any fields
- ❌ Ask user to complete fields manually
- ❌ Tell user "complete these fields yourself"
- ❌ Stop before ALL fields are filled

**DO:**
- ✅ Fill EVERY single field for the detected category
- ✅ Use exact selectors from category-fill-instructions.md
- ✅ Wait 1 second between dropdown operations
- ✅ Continue until ALL fields are complete

**Category-specific field counts:**
- Category 738: 3 fields (dropdown, email, textarea)
- Category 1058: 3 fields (dropdown, email, textarea)
- Category 1769: 17 fields (2 checkboxes + 15 inputs/dropdowns)

**If a field fails**: Try alternative selectors, but DO NOT skip.

---

### Step 8: Auto-Submit (Conditional by Category)

🚨 **CRITICAL**: Submission behavior depends on category.

**Category 738 (Sandbox) and 1058 (Data Warehouse):**
- ✅ Auto-submit immediately after filling all fields
- ✅ Extract ticket ID from response
- ✅ Report ticket ID to user

**Category 1769 (PII - Información Sensible):**
- ⚠️ **DO NOT auto-submit** due to compliance requirements
- ✅ Show warning message to user
- ✅ Instruct user to review manually and submit
- ✅ Keep browser open for manual review

**Implementation:**

```bash
#!/bin/bash
# Check category after filling all fields
if [ "$CATEGORY" = "1769" ]; then
    # Category 1769: PII - requires manual review
    echo "⚠️  ATENCIÓN: Ticket de Información Sensible (PII)"
    echo ""
    echo "Este formulario contiene preguntas de cumplimiento que requieren revisión manual."
    echo ""
    echo "📋 Por favor, revisa los siguientes campos antes de enviar:"
    echo "   • ¿Los datos serán utilizados solo para el propósito declarado?"
    echo "   • ¿Se implementarán medidas de seguridad adecuadas?"
    echo "   • ¿Se cumple con las políticas de privacidad de la empresa?"
    echo ""
    echo "✅ Todos los campos están completados. Por favor:"
    echo "   1. Revisa la información en el navegador"
    echo "   2. Haz clic en 'Enviar solicitud' cuando estés listo"
    echo "   3. El navegador permanecerá abierto para tu revisión"
    echo ""
    echo "❌ NO cerraré el navegador automáticamente."

    # DO NOT call browser_close()
    # DO NOT auto-submit
    # User will manually submit after review

else
    # Categories 738/1058: Auto-submit
    echo "✅ Enviando solicitud automáticamente (Categoría $CATEGORY)..."

    # Submit form automatically
    await browser_click({selector: 'button:has-text("Enviar solicitud")'})

    # Wait for redirect/confirmation
    await sleep(2000)

    # Extract ticket ID from URL or page
    const html = await browser_snapshot()
    # Parse ticket ID from: "Solicitud #12345" or URL pattern
    TICKET_ID=$(echo "$html" | grep -oP 'Solicitud #\K[0-9]+' | head -1)

    if [ -z "$TICKET_ID" ]; then
        # Try alternative: extract from URL
        TICKET_URL=$(browser_evaluate({script: 'window.location.href'}))
        TICKET_ID=$(echo "$TICKET_URL" | grep -oP '/requests/\K[0-9]+' | head -1)
    fi

    # Close browser after successful submission
    await browser_close()

    # Report success
    echo ""
    echo "✅ Shield Ticket Created: SHIELD-$TICKET_ID"
    echo "   URL: https://shield.adminml.com/requests/$TICKET_ID"
    echo "   Category: $CATEGORY_NAME"
    echo "   Approval: 1-3 business days"
fi
```

**Summary:**
- **Auto-submit**: Categories 738, 1058 (standard access requests)
- **Manual review**: Category 1769 (PII - requires compliance verification)

---

### Step 9: Cleanup & Report

**For Categories 738/1058 (auto-submitted):**

Browser is already closed after auto-submit in Step 8. Success message already reported.

**For Category 1769 (manual review):**

Browser remains open for user to review and submit manually. Report instructions:
```
⚠️  Browser permanece abierto para revisión manual
   • Usuario debe revisar campos de cumplimiento
   • Usuario hace clic en 'Enviar solicitud' cuando esté listo
   • Ticket será creado después de la revisión manual
```

**Note**: Cleanup happens automatically in Step 8 based on category.

---

## Important Notes

**Authentication**:
- NEVER ask user to signal when ready
- ALWAYS use automatic polling to detect form

**Security**:
- All bash variables sanitized before use
- PII redacted in logs
- Input validation on all fields

**Rate Limiting**:
- Max 3 tickets per 10 minutes
- Deduplication prevents duplicate tickets

**Auto-Submit Behavior**:
- Categories 738/1058: Auto-submit immediately (standard access)
- Category 1769: Manual review required (PII compliance)
- Browser remains open for Category 1769 for user review

**Error Handling**: See [error-handling.md](error-handling.md) for:
- Authentication timeout
- Permission not found in dropdown
- Form fields changed

**Selectors**: See [selectors-reference.md](selectors-reference.md) for:
- Playwright selectors for all 3 categories
- Fill sequences and examples
- Selector update strategy

---

## Integration with BigQuery Skill

When `/bigquery` detects access errors, it automatically invokes this skill:

```bash
# Automatic invocation from bigquery skill
Skill tool with:
  skill: "create-ticket-web"
  args: 'dataset="project.dataset.table" error_type="policy_tag" project="project-id" table="TABLE_NAME" query="..."'
```

**Behavior by category:**
- Categories 738/1058: User sees browser open, form fill, auto-submit, and ticket ID reported
- Category 1769 (PII): User sees browser open, form fill, then manual review prompt

---

## Limitations

**Current implementation:**
- ✅ Category 738 (Sandbox) - Fully implemented
- ✅ Category 1058 (Data Warehouse) - Fully implemented
- ✅ Category 1769 (PII) - Fully implemented
- ✅ Rate limiting (max 3/10min)
- ✅ Deduplication
- ✅ Input sanitization
- ✅ PII redaction

**Requirements:**
- Browser display required (not fully headless)
- Categories 738/1058: ~10-15 seconds (authentication + fill + auto-submit)
- Category 1769: ~15-20 seconds (authentication + fill), then manual review required
- User must authenticate in Okta once per session

**Known issues:**
- Selectors may break if Shield UI changes
- Cannot run in CI/CD without display

---

## Related Resources

- **README.md**: Usage examples and setup
- **selectors-reference.md**: Playwright selectors for all categories
- **error-handling.md**: Detailed error handling scenarios
- **SKILL.md (bigquery)**: Parent skill that invokes this
- **Shield**: https://shield.adminml.com
