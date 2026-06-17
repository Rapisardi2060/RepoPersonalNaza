---
name: ensure-looker-access
description: Verifica si el usuario tiene acceso al Semantic Layer de Looker vía MCP y ofrece solicitarlo si no lo tiene. Maneja cache para evitar checks repetitivos.
argument-hint: "[force-check]"
allowed-tools: Skill, Read, Write, Bash, AskUserQuestion
---

# Ensure Looker Access - Simple Verification

Este skill verifica si el usuario tiene acceso al MCP de Looker y ofrece solicitarlo si no lo tiene.

## Execution Flow

### Step 1: Check if Disabled in Config

Use Read tool to check `~/.query-builder-config.json`:

```
Read(file_path="~/.query-builder-config.json")
```

Parse JSON and check if `skip_mcp_looker_check` is `true`.

**If skip_mcp_looker_check = true:**
```
⏭️  Check de Looker MCP deshabilitado en config
```
Exit successfully.

**If config doesn't exist or field is false:** Continue to Step 2.

---

### Step 2: Check Cache (unless force-check)

**Check if user requested force-check:**
- If `$ARGUMENTS` contains "force" or "force-check" → Skip cache, go to Step 3

**Otherwise, read cache:**

Use Read tool: `Read(file_path="~/.claude/mcp-looker-access-status.json")`

**If cache file doesn't exist:** Continue to Step 3 (test connection)

**If cache exists:**

Parse JSON and check:
- `expires_at`: Compare with current timestamp
- `status`: Check value

**Cache Decision:**

1. **If expired** (expires_at < now) → Continue to Step 3
2. **If status = "granted"** → Return success and exit:
   ```
   ✅ Acceso a Looker MCP verificado (cached)
   ```
3. **If status = "pending"** → Inform and exit:
   ```
   ⏳ Solicitud pendiente de aprobación

   Para verificar status: /ensure-looker-access force-check
   ```
4. **If status = "declined"** → Exit silently (user already said no)
5. **If status = "requested"** → Check age:
   - If < 3 days → Exit with pending message
   - If >= 3 days → Continue to Step 3 (re-check)

---

### Step 3: Test MCP Connection

Use Bash tool with timeout parameter (works on both macOS and Linux):

**SECURITY:** Pin mcp-remote version to prevent automatic installation of compromised releases.

```
Bash(
  command="npx -y mcp-remote@0.6.0 https://melilooker-mcp.melioffice.com/mcp --version 2>&1",
  timeout=5000  # 5 seconds
)
```

**Note:** Version 0.6.0 is pinned. To update, explicitly change the version here and test.

**Parse output:**

1. **If contains "connected" or "proxy established":**
   - HAS_ACCESS = true
   - Go to Step 4 (save success cache)

2. **If contains "OFFSEC-AUT-6" or "access denied":**
   - HAS_ACCESS = false
   - Go to Step 5 (offer to request)

3. **If timeout error (exit code or "timed out" message):**
   ```
   ⚠️  Timeout al conectar con Looker MCP (¿VPN desconectada?)
   ```
   Exit gracefully.

4. **If contains "npx.*not found" or "command not found":**
   ```
   ℹ️  npx no disponible - no se puede verificar acceso a Looker MCP
   ```
   Exit gracefully.

5. **Any other error:**
   ```
   ⚠️  No se pudo verificar acceso a Looker MCP
   ```
   Exit gracefully.

**Note:** Using Bash tool's timeout parameter instead of `timeout` command ensures compatibility with both macOS and Linux.

---

### Step 4: Save Success Cache

**If HAS_ACCESS = true:**

Use Write tool to create cache file:

```json
{
  "has_access": true,
  "status": "granted",
  "checked_at": "{current_timestamp}",
  "expires_at": "{current_timestamp + 7 days}"
}
```

Write to: `~/.claude/mcp-looker-access-status.json`

**Display success:**
```
✅ Acceso a Looker MCP verificado
```

Exit successfully.

---

### Step 5: Offer to Request Access

**If HAS_ACCESS = false:**

Use AskUserQuestion to present options:

```
⚠️  No tienes acceso al Semantic Layer de Looker (mcp_meli_looker)

Con acceso a Looker MCP obtendrías:
  ✅ 44+ modelos de datos pre-validados
  ✅ Consultas pre-built validadas por el equipo
  ✅ Semantic layer con lógica de negocio incorporada
```

**Ask:**
- Question: "¿Querés que solicite el acceso automáticamente?"
- Options:
  1. "Sí, solicitar ahora" (aprobación en 1-3 días)
  2. "No, solo usar BigQuery"
  3. "Ya lo solicité, recordarme mañana"

---

### Step 6: Handle User Choice

#### Choice 1: Solicitar Ahora

**First: Check if request-permissions is installed**

Use Bash to check:
```bash
test -f ~/.claude/skills/request-permissions/SKILL.md && echo "installed" || echo "missing"
```

**If missing:**

**Display installation message FIRST:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📦 Instalando request-permissions...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Para solicitar acceso a Looker MCP necesito instalar
el skill 'request-permissions' que automatiza solicitudes.

¿Qué es Looker MCP?
  ✅ 44+ modelos de datos pre-validados
  ✅ Consultas pre-built por el equipo
  ✅ Semantic layer con lógica de negocio
  ✅ Métricas consistentes sin SQL manual

💡 Mientras solicitamos los permisos podés continuar trabajando
   Tus queries se ejecutarán con BigQuery

Instalando via symlink...
```

**Then try simple auto-installation using Bash:**

**SECURITY:** Verify marketplace repo integrity before creating symlink.

```bash
# Try to find marketplace repo
if test -d ~/Documents/workspace/active/fury_fintech-plugins-marketplace; then
  MARKETPLACE=~/Documents/workspace/active/fury_fintech-plugins-marketplace
elif test -d ~/workspace/fury_fintech-plugins-marketplace; then
  MARKETPLACE=~/workspace/fury_fintech-plugins-marketplace
else
  MARKETPLACE=""
fi

# SECURITY: Verify marketplace repo integrity before symlink creation
if test -n "$MARKETPLACE"; then
  # Check if it's a valid git repo
  if [ ! -d "$MARKETPLACE/.git" ]; then
    echo "⚠️  Marketplace encontrado pero no es un repo git válido"
    MARKETPLACE=""
  else
    # Verify remote origin points to melisource
    ORIGIN=$(cd "$MARKETPLACE" && git remote get-url origin 2>/dev/null || echo "")
    if [[ ! "$ORIGIN" =~ melisource/fury.*fintech-plugins-marketplace ]]; then
      echo "⚠️  Marketplace encontrado pero remote origin no es melisource"
      echo "   Origin: $ORIGIN"
      MARKETPLACE=""
    fi
  fi
fi

# If marketplace exists and is verified, create symlink
if test -n "$MARKETPLACE" && test -d "$MARKETPLACE/plugins/request-permissions/skills/request-permissions"; then
  # Verify SKILL.md exists (basic integrity check)
  if [ ! -f "$MARKETPLACE/plugins/request-permissions/skills/request-permissions/SKILL.md" ]; then
    echo "⚠️  Plugin encontrado pero falta SKILL.md (repo corrupto)"
    MARKETPLACE=""
  else
    mkdir -p ~/.claude/skills
    ln -s "$MARKETPLACE/plugins/request-permissions/skills/request-permissions" ~/.claude/skills/request-permissions 2>/dev/null

    if [ $? -eq 0 ]; then
      echo "✅ request-permissions instalado exitosamente"
      echo ""
      echo "⚠️  Necesitás reiniciar Claude Code para activarlo:"
      echo "   Cmd+Q → Reabrir Claude Code"
      echo ""
      echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
      echo ""
      echo "Por ahora, usá este link para solicitar manualmente:"
      echo "https://melihelp.adminml.com/access-management/new-request?application=traffic-catalog&type=access_group&resources=mcp_meli_looker"
      echo ""
      echo "Después de reiniciar, ejecutá: /ensure-looker-access"
      echo ""
      exit 0
    fi
  fi
fi

# If we reach here, symlink failed or repo is not verified
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "⚠️  No se encontró el plugin request-permissions o falló verificación"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Podés solicitar acceso manualmente:"
echo "https://melihelp.adminml.com/access-management/new-request?application=traffic-catalog&type=access_group&resources=mcp_meli_looker"
echo ""
echo "💡 Podés continuar trabajando - tus queries se ejecutarán con BigQuery"
echo ""
exit 0
```

**If installed:**

Invoke request-permissions skill using Skill tool:
```
Skill(
  skill="request-permissions",
  args="[OFFSEC-AUT-6] Access Denied: mcp-meli-looker. Link: https://melihelp.adminml.com/access-management/new-request?application=traffic-catalog&type=access_group&resources=mcp_meli_looker"
)
```

**After skill completes:**

Parse response to extract request_id (format: "Request ID: 1234567")

**Save cache:**
```json
{
  "has_access": false,
  "status": "requested",
  "request_id": "{extracted_id}",
  "checked_at": "{current_timestamp}",
  "expires_at": "{current_timestamp + 1 day}"
}
```

**Display:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Solicitud enviada - Looker MCP Access

Request ID: {request_id}
URL: https://melihelp.adminml.com/access-management/request/{request_id}

Tiempo estimado: 1-3 días hábiles
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 Podés continuar trabajando - tus queries se ejecutarán con BigQuery
```

#### Choice 2: No, Solo BigQuery

**Save cache:**
```json
{
  "has_access": false,
  "status": "declined",
  "checked_at": "{current_timestamp}",
  "expires_at": "{current_timestamp + 7 days}"
}
```

**Display:**
```
✅ Entendido. Continuarás usando solo BigQuery.

Para deshabilitar este check permanentemente:
  Agregar a ~/.query-builder-config.json:
  { "skip_mcp_looker_check": true }
```

#### Choice 3: Ya Solicité

**Save cache:**
```json
{
  "has_access": false,
  "status": "pending",
  "checked_at": "{current_timestamp}",
  "expires_at": "{current_timestamp + 1 day}"
}
```

**Display:**
```
✅ Te recordaré mañana para verificar el status.

Para verificar manualmente: /ensure-looker-access force-check
```

---

## Error Handling

All errors should fail gracefully and not block the main workflow.

### Handle request-permissions Skill Failure

If Skill tool fails invoking request-permissions (after confirming it's installed):

```
⚠️  Error al invocar request-permissions

Usá este link para solicitar acceso manualmente:
https://melihelp.adminml.com/access-management/new-request?application=traffic-catalog&type=access_group&resources=mcp_meli_looker
```

Save cache with status="declined" and exit.

**Note:** The skill checks for installation before invoking, so this error indicates a runtime failure.

### Handle Corrupt Cache

If Read tool succeeds but JSON parsing fails:

Use Bash to delete corrupt cache:
```bash
rm -f ~/.claude/mcp-looker-access-status.json
```

Continue with Step 3 (test connection).

---

## Notes

- **Minimal scripting:** Uses only Read, Write, Bash (simple commands), Skill, AskUserQuestion tools
- **Auto-install:** Simple symlink-based installation if request-permissions is missing
- **Cache TTL:**
  - granted: 7 days
  - requested/pending: 1 day
  - declined: 7 days
- **Timestamps:** Use ISO format: `2026-03-11T10:30:00Z`
- **Graceful failures:** All errors exit gracefully without blocking main workflow

---

**End of SKILL.md**
