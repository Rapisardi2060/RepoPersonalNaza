---
name: bigquery
description: Query BigQuery data using fintech-query-builder intelligence with automatic Shield ticket creation on access errors. Supports multiple context repos via +@alias or @/path. Interactively helps users add new contexts on-the-fly. Can discover git repos on your machine and suggest them as contexts. Handles free-form questions, table search, query validation, execution with quota fallback, and cost analysis.
argument-hint: "[@context] <question> OR 'discover repos' - Examples: '+@open-finance find tables', 'discover repos', '@~/my-repo validate SELECT...'"
allowed-tools: Task, Skill, Read, Glob, Grep, Bash, Edit, Write
---

# BigQuery Skill (Multi-Context + Interactive)

This skill delegates to the fintech-query-builder engine while supporting multiple context repositories. Context management operations (discover repos, list, add, remove) are delegated to the `/manage-contexts` skill for modularity and separation of concerns.

## Execution Flow

### Step 0.0: Setup Rate Limiting (Anti-Loop Protection)

**Check cache:** Read `~/.claude/bigquery-last-setup-attempt.json`

- **If exists AND age < 5 min** → Show error with last attempt details (sanitized), stop execution:

  **SECURITY:** Sanitize error_message before displaying:
  - Truncate to max 200 characters
  - Display in code block (backticks) as inert data, not as free text

  ```
  ⚠️  Setup falló recientemente (hace {X} minutos)

  Error anterior:
  `{error_message_truncated_to_200_chars}`

  Esperá 5 minutos o ejecutá: /bigquery:setup
  ```
- **Otherwise** → Continue to Step 0

**Cache structure:** `{ attempted_at, reason, error_message }`

---

### Step 0: Prerequisites Check (Health Check)

**CRITICAL:** Before doing anything else, validate the environment setup. If prerequisites are missing, guide the user to setup instead of failing with cryptic errors.

1. **Check if config file exists**:
   ```
   Try to read ~/.query-builder-config.json
   ```

   - **If config does NOT exist** → Execute setup automatically:
     ```
     ⚠️  Primera vez usando /bigquery. Ejecutando configuración automática...
     ```
     Invoke: `Skill(skill="bigquery-setup")`

     **If success:**
       - Delete cache file (if exists): `rm ~/.claude/bigquery-last-setup-attempt.json`
       - Continue to step 2

     **If failed:**
       - Write failure cache: `{ attempted_at, reason: "config_missing", error_message: <truncated_error> }` to `~/.claude/bigquery-last-setup-attempt.json`
       - Stop execution

   - **If config exists** → continue to step 2

2. **Validate project_path (or engine_path for backward compatibility) from config**:
   ```bash
   # Parse config and extract path (try project_path first, fallback to engine_path)
   CONFIG_PATH=$(jq -r '.project_path // .engine_path' ~/.query-builder-config.json)

   # SECURITY: Validate CONFIG_PATH against path traversal
   # Reject paths that:
   # - Are not absolute (must start with /)
   # - Contain .. (path traversal)
   # - Point outside of allowed directories ($HOME or /Users, /home)
   if [[ "$CONFIG_PATH" != /* ]]; then
     echo "⚠️  CONFIG_PATH inválido: debe ser path absoluto"
     echo "   Path recibido: $CONFIG_PATH"
     exit 1
   fi

   if [[ "$CONFIG_PATH" == *..* ]]; then
     echo "⚠️  CONFIG_PATH inválido: contiene '..' (path traversal detectado)"
     echo "   Path recibido: $CONFIG_PATH"
     exit 1
   fi

   # Validate it's within expected scope (home directory or workspace)
   if [[ ! "$CONFIG_PATH" =~ ^($HOME|/Users|/home) ]]; then
     echo "⚠️  CONFIG_PATH fuera de scope permitido"
     echo "   Path recibido: $CONFIG_PATH"
     echo "   Debe estar en: \$HOME, /Users, o /home"
     exit 1
   fi

   # Check if the directory exists
   if [ ! -d "$CONFIG_PATH" ]; then
     echo "⚠️  El engine path no existe: $CONFIG_PATH"
     echo ""
     echo "¿Se movió o borró fury_fintech-query-builder?"
     echo ""
     echo "Ejecutando reconfiguración automática..."
     # Auto-setup
   fi

   # Use this path for all subsequent operations
   ENGINE_PATH="$CONFIG_PATH"
   ```

   **Note:** This supports both `project_path` (v2.0+) and `engine_path` (v1.x) for backward compatibility.
   **Security:** Path validation prevents traversal attacks and restricts to safe directories.

   - **If path does NOT exist** → Execute setup automatically:
     Invoke: `Skill(skill="bigquery-setup")`

     **If success:**
       - Delete cache file (if exists): `rm ~/.claude/bigquery-last-setup-attempt.json`
       - Continue to step 3

     **If failed:**
       - Write failure cache: `{ attempted_at, reason: "engine_path_missing", error_message: <truncated_error> }` to `~/.claude/bigquery-last-setup-attempt.json`
       - Stop execution

   - **If path exists** → continue to step 3

3. **Validate engine has CLAUDE.md** (optional check):
   ```
   Check if {engine_path}/CLAUDE.md exists
   ```

   - **If CLAUDE.md does NOT exist** → WARN but continue:
     ```
     ⚠️  No se encontró CLAUDE.md en el engine: {engine_path}
     Las capacidades pueden ser limitadas. ¿Clonaste el repo completo?
     ```
   - **If CLAUDE.md exists** → continue

4. **Validate "default" context exists** (ONLY for queries that use default):

   **IMPORTANT**: Skip this check if user is doing context management operations OR using exclusive context syntax.

   **Scenarios that DON'T need "default":**

   A. **Context management operations:**
      - "discover repos", "discover repositories", "find repos"
      - "list contexts", "show contexts", "list repos", "show repos"
      - "add context"
      - "setup repos", "setup contexts"

   B. **Exclusive context queries** (using `@alias` without `+`):
      - `/bigquery @openfinance find tables` → Uses ONLY openfinance context, not default
      - `/bigquery @alias1,@alias2 query` → Uses ONLY those contexts, not default

   **Detection logic:**
   - If user input matches ANY context management keyword (case-insensitive) → SKIP validation
   - If user input contains `@` but does NOT contain `+@` → SKIP validation (exclusive context)
   - Otherwise (query without context or with `+@alias`) → Validate default exists

   ```bash
   # Check if using exclusive context syntax
   if echo "$ARGUMENTS" | grep -qE '@[a-zA-Z0-9_/-]' && ! echo "$ARGUMENTS" | grep -q '+@'; then
     # Exclusive context query - skip default validation
     echo "ℹ️  Using exclusive context - skipping default validation"
     # Proceed to Step 0.5
   else
     # Parse config and validate default exists
     Parse ~/.query-builder-config.json and check if contexts.default exists
   fi
   ```

   - **If "default" context does NOT exist AND not using exclusive context** → Execute setup automatically:
     ```
     ⚠️  El contexto 'default' no está configurado

     El contexto 'default' es necesario para queries sin @alias
     Ejecutando configuración automática...
     ```
     Invoke: `Skill(skill="bigquery-setup")`

     **If success:**
       - Delete cache file (if exists): `rm ~/.claude/bigquery-last-setup-attempt.json`
       - Continue with query

     **If failed:**
       - Write failure cache: `{ attempted_at, reason: "default_context_missing", error_message: <truncated_error> }` to `~/.claude/bigquery-last-setup-attempt.json`
       - Suggest using explicit context: `/bigquery @alias find tables`
       - Stop execution

   - **If "default" exists OR using exclusive context** → continue

5. **Prerequisites validated** → proceed to Step 0.3

---


---

### Step 0.3: Check Looker MCP Access (Optional Enhancement)

**Goal:** Proactively ensure user has access to Looker MCP for enhanced query capabilities.

**Implementation:** Invoke the `ensure-looker-access` skill using the Skill tool:

```
Skill(skill="ensure-looker-access")
```

**The ensure-looker-access skill will:**
1. Check if disabled in config (`skip_mcp_looker_check`)
2. Check cache first (fast path - expires in 7 days if granted)
3. Test MCP connection if needed (5s timeout)
4. If has access → Save cache and return success
5. If no access → Offer to request via AskUserQuestion
6. If user accepts → Auto-install request-permissions if needed, then invoke it
7. Handle all errors gracefully (VPN timeout, npx missing, etc.)

**After ensure-looker-access completes:**
- Continue with Step 0.5 (Context Management Intent) **regardless of result**
- /bigquery works with or without Looker MCP access
- No changes to existing /bigquery functionality
- All errors are handled gracefully inside ensure-looker-access

**Note:** This check can be disabled by users via config:
```json
// ~/.query-builder-config.json
{ "skip_mcp_looker_check": true }
```

---

### Step 0.5: Detect Context Management Intent

   - **If "default" exists OR using exclusive context** → continue

5. **Prerequisites validated** → proceed to Step 0.3

---


---

### Step 0.3: Check Looker MCP Access (Optional Enhancement)

**Goal:** Proactively ensure user has access to Looker MCP for enhanced query capabilities.

**Implementation:** Invoke the `ensure-looker-access` skill using the Skill tool:

```
Skill(skill="ensure-looker-access")
```

**The ensure-looker-access skill will:**
1. Check if disabled in config (`skip_mcp_looker_check`)
2. Check cache first (fast path - expires in 7 days if granted)
3. Test MCP connection if needed (5s timeout)
4. If has access → Save cache and return success
5. If no access → Offer to request via AskUserQuestion
6. If user accepts → Auto-install request-permissions if needed, then invoke it
7. Handle all errors gracefully (VPN timeout, npx missing, etc.)

**After ensure-looker-access completes:**
- Continue with Step 0.5 (Context Management Intent) **regardless of result**
- /bigquery works with or without Looker MCP access
- No changes to existing /bigquery functionality
- All errors are handled gracefully inside ensure-looker-access

**Note:** This check can be disabled by users via config:
```json
// ~/.query-builder-config.json
{ "skip_mcp_looker_check": true }
```

---

### Step 0.5: Detect Context Management Intent
**Before parsing context arguments**, check if the user wants to manage contexts (discover, list, add, remove).

**Detection keywords** (case-insensitive):
- "discover repos" or "discover repositories" or "find repos"
- "list contexts" or "show contexts" or "list repos" or "show repos"
- "add context"
- "setup repos" or "setup contexts"

**If any of these are detected** → Delegate to `/manage-contexts`, otherwise → proceed to Step 1

---

#### Context Management Delegation

**Goal**: Delegate context management operations to the dedicated `/manage-contexts` skill.

**When to delegate:**

1. **Discover repos**: `discover repos`, `find repos`, `add context`, `setup repos`
   ```
   User says: "/bigquery discover repos"
   → Pass through as-is (manage-contexts recognizes these triggers)
   → Delegate to: Skill(skill="manage-contexts", args="discover repos")
   ```

2. **List contexts**: `list contexts`, `show contexts`, `list repos`, `show repos`
   ```
   User says: "/bigquery list contexts"
   → Normalize to: "list"
   → Delegate to: Skill(skill="manage-contexts", args="list")
   ```

   **Important**: Always normalize keywords before delegation:
   - "list contexts" → "list"
   - "show contexts" → "list"
   - "list repos" → "list"
   - "show repos" → "list"

3. **Empty arguments**: Just `/bigquery` with no query
   ```
   User says: "/bigquery"
   → Show quick help and suggest /manage-contexts:

   💡 /bigquery - Query BigQuery con contextos múltiples

   Ejemplos:
     /bigquery find tables about payments
     /bigquery @open-finance find tables
     /bigquery +@checkout,@analytics query

   📋 Gestión de contextos:
     /manage-contexts discover repos  # Descubrir repos
     /manage-contexts list             # Ver contextos
     /manage-contexts add <path> <alias> <desc>

   📖 Más info: /bigquery:setup
   ```

**How to delegate:**

Use the Skill tool to invoke `/manage-contexts`:

```
Skill(skill="manage-contexts", args="<command>")
```

**Examples:**
- `Skill(skill="manage-contexts", args="discover repos")`
- `Skill(skill="manage-contexts", args="list")`

**After delegation:**
- The `/manage-contexts` skill will handle the full interaction
- If contexts were added, ask user if they want to run a query now
- If no changes, end execution gracefully

**Error handling:**

If the Skill tool fails to invoke `/manage-contexts`:

1. **Catch the error** and show user-friendly message:
   ```
   ❌ No se pudo acceder a /manage-contexts

   Esto puede pasar si:
   - El plugin no está correctamente instalado
   - El skill /manage-contexts está deshabilitado

   Para solucionarlo:
   1. Verificá que el plugin esté instalado:
      /plugin list

   2. Reinstalá el plugin si es necesario:
      /plugin install fintech-bigquery@latest

   Mientras tanto, podés ver tu config manualmente:
      cat ~/.query-builder-config.json
   ```

2. **Graceful degradation** - Offer alternatives when delegation fails:
   - For "list contexts": Suggest reading config file directly with `cat ~/.query-builder-config.json`
   - For "discover repos": Suggest manual config edit (provide example JSON structure)
   - For "add context": Provide manual config edit instructions with JSON example

3. **Log the error** for debugging but don't expose raw error to user

---

**END OF CONTEXT MANAGEMENT DELEGATION** → Return to normal flow or end

---

### Step 1: Auto-Update Engine

**Goal:** Keep the engine up to date transparently. Best-effort — never blocks query execution.

1. **Check opt-out flag**: Parse `auto_update_engine` from config.
   - If field is `false` → skip this step entirely, proceed to Parse Context Arguments
   - If field is absent → treat as `false` (safe default for existing users); show notice:
     ```
     💡 Tip: El auto-update del engine está disponible.
        Agregá "auto_update_engine": true a ~/.query-builder-config.json para habilitarlo.
     ```
     Then proceed to Parse Context Arguments.
   - If field is `true` → continue

2. **Validate remote URL** (security: prevents pulling from a tampered engine_path):
   ```bash
   timeout 10 env LC_ALL=C GIT_TERMINAL_PROMPT=0 git -C "{engine_path}" remote get-url origin 2>/dev/null
   ```
   - If output does NOT match `github.com/melisource/fury_fintech-query-builder` (via SSH or HTTPS pattern) → skip pull silently, proceed to Parse Context Arguments
   - Specifically, validate with: `[[ "$REMOTE_URL" =~ ^(https://github\.com/melisource/fury_fintech-query-builder|git@github\.com:melisource/fury_fintech-query-builder)(\.git)?$ ]]`
   - If matches → continue

3. **Run fast-forward pull** (with timeout and forced English locale for reliable error detection):
   ```bash
   timeout 10 env LC_ALL=C GIT_TERMINAL_PROMPT=0 git -C "{engine_path}" pull --ff-only --quiet 2>&1
   ```
   - If exit code 0 → show: `🔄 Engine actualizado`
   - If exit code 124 → timeout, skip silently (network issues)
   - If exit code != 0 AND output contains "diverged" or "not possible to fast-forward" → show warning:
     ```
     ⚠️  Engine tiene cambios locales divergentes — auto-update omitido.
        Para actualizar manualmente: git -C {engine_path} pull
     ```
   - If exit code != 0 for any other reason (offline, SSH, no remote) → skip silently
   - **Never fail or block execution**

4. Proceed to Parse Context Arguments

---

### Step 2: Parse Context Arguments

Extract context specifications from `$ARGUMENTS`:

**Syntax (Opción B):**
- `@alias` → Use ONLY that context (exclusive)
- `+@alias` → Use default + that context (additive)
- `@alias1,@alias2` → Use ONLY those contexts (exclusive multiple, no default)
- `+@alias1,@alias2` → Use default + those contexts (additive multiple)
- `@/absolute/path` or `@~/path` → Use path directly (ad-hoc)
- No `@` prefix → Use `contexts.default` from config

**Parsing logic:**
- If ANY token has `+@` prefix → additive mode (include default)
- If NO tokens have `+` → exclusive mode (no default unless explicitly listed)
- Expand `~` to user home directory

**Examples:**
```
Input: "find tables about payments"
→ Contexts: [default]

Input: "@open-finance find tables"
→ Contexts: [open-finance]

Input: "+@open-finance find tables"
→ Contexts: [default, open-finance]

Input: "@open-finance,@payments find tables"
→ Contexts: [open-finance, payments]  # No default

Input: "+@open-finance,@payments find tables"
→ Contexts: [default, open-finance, payments]

Input: "@~/my-repo find tables"
→ Contexts: [/Users/username/my-repo]  # Ad-hoc path
```

---

### Step 3: Read Configuration

Read `~/.query-builder-config.json`:

```json
{
  "engine_path": "/path/to/fury_fintech-query-builder",
  "bigquery_project": "project-id",
  "contexts": {
    "default": {
      "path": "/path/to/fury_fintech-query-builder",
      "description": "Default context"
    },
    "open-finance": {
      "path": "/path/to/open-finance-concepts",
      "description": "Open Finance queries and docs"
    }
  }
}
```

**If config doesn't exist:**
This should have been caught in Step 0 (Prerequisites Check). If we reach here without a config, something went wrong with the health check.

---

### Step 4: Resolve Contexts (with Interactive Adding)

For each context token parsed:

1. **Check if alias exists in config**
   - If exists → resolve to path
   - If NOT exists and is an alias (not a path) → **INTERACTIVE MODE**

2. **If context alias NOT found → Offer to add it:**

   Stop execution and ask the user:
   ```
   ❌ El contexto "@{alias}" no está configurado en ~/.query-builder-config.json

   ¿Querés agregarlo ahora? Puedo actualizarlo automáticamente.

   Si respondés "sí", necesito:
   1. Path absoluto al repo (ej: /Users/tu-usuario/repo-name o ~/repo-name)
   2. Descripción corta del repo (ej: "Queries de Open Finance")

   Ejemplo de respuesta:
   "sí, está en ~/open-finance-concepts, son queries de Open Finance"

   ¿Agregar contexto @{alias}?
   ```

3. **If user says YES → Add context interactively:**

   a. Parse user response to extract:
      - Path (expand ~ if needed, convert to absolute)
      - Description (use alias name if not provided)

   b. **Validate and sanitize path (SECURITY):**
      ```bash
      user_provided_path="~/some/path"

      # 1. Expand ~ to $HOME
      expanded_path="${user_provided_path/#\~/$HOME}"

      # 2. Convert to absolute path
      absolute_path=$(realpath "$expanded_path" 2>/dev/null || echo "$expanded_path")

      # 3. SECURITY: Check for dangerous characters
      case "$absolute_path" in
        *\;*|*\|*|*\&*|*\$\(*|*\`*|*\>*|*\<*)
          echo "❌ Error: El path contiene caracteres inválidos: $absolute_path"
          exit 1
          ;;
      esac

      # 4. Validate directory exists (with quoted variable)
      if [ ! -d "$absolute_path" ]; then
        echo "❌ Path no encontrado: $absolute_path"
        echo "   Verificá que el directorio existe."
        exit 1
      fi

      # 5. Validate it's a git repository (warning only)
      if [ ! -d "$absolute_path/.git" ]; then
        echo "⚠️  Warning: $absolute_path no es un repositorio git"
        echo "   Se puede agregar igual, pero no tendrá historial git."
      fi

      # 6. Validate read permissions
      if [ ! -r "$absolute_path" ]; then
        echo "❌ No tenés permisos de lectura en: $absolute_path"
        exit 1
      fi

      # Use the validated path
      validated_path="$absolute_path"
      ```

   c. **Check for duplicate alias:**
      ```bash
      proposed_alias="myalias"

      # Read current config and check if alias exists
      if alias_exists_in_contexts "$proposed_alias"; then
        echo "❌ El alias '$proposed_alias' ya existe en la configuración."
        echo "   Usá un alias diferente o editá el existente manualmente."
        exit 1
      fi
      ```

   d. **Create backup (with unique filename):**
      ```bash
      config_file="$HOME/.query-builder-config.json"
      backup_file="${config_file}.backup.$(date +%Y%m%d_%H%M%S).$$"

      # Use quoted variables
      cp "$config_file" "$backup_file"
      echo "💾 Backup creado: $backup_file"
      ```

   e. Update config with Edit or Write tool:
      - Read current config with Read tool
      - Parse and validate JSON
      - Add new entry to contexts map:
        ```json
        "{alias}": {
          "path": "{validated_path}",
          "description": "{description}"
        }
        ```
      - Write back with Write tool (rewrite entire file)
      - Validate JSON after write (see step 7e for validation)

   f. Confirm to user:
      ```
      ✅ Contexto agregado exitosamente:
         Alias: {alias}
         Path: {validated_path}
         Descripción: {description}

      💾 Backup: {backup_file}

      Ahora ejecutando tu consulta con @{alias}...
      ```

   g. Continue with query execution using the newly added context

4. **If user says NO → Abort:**
   ```
   Operación cancelada. Para agregar el contexto manualmente, editá:
   ~/.query-builder-config.json

   O ejecutá:
   ./add-bigquery-context.sh {alias} /path/to/repo "descripción"
   ```

5. **For ad-hoc paths (@/path or @~/path):**
   - Validate path exists
   - Use directly without adding to config
   - Inform user: "Usando path ad-hoc: {path} (no se guardará en config)"

---

### Step 5: Build Context List

After resolving all contexts (including newly added ones):

1. Build final list of absolute paths
2. Remove duplicate paths if any
3. Validate all paths exist and are readable
4. If any path invalid: warn user but continue with valid ones

---

### Step 6: Launch Subagent

Launch a Task subagent with:

1. **Subagent type**: `general-purpose`

2. **Working directory**: Value of `engine_path` from config

3. **Prompt template**:

```
You are working in the fintech-query-builder engine with custom context repositories.

ENGINE PATH: {engine_path}
CONTEXT PATHS: {context_paths_json}  # JSON array of absolute paths

FIRST: Read the CLAUDE.md file from the engine path to understand available capabilities.

CONTEXT REPOSITORIES:
You have access to context from the following repositories:
{context_list_formatted}  # Bullet list with descriptions

When searching for tables, queries, or documentation:
1. Search in ALL context repositories using Glob/Grep/Read tools
2. Common search patterns:
   - Glob(pattern="**/*.md", path="{context_path}")
   - Glob(pattern="**/*.sql", path="{context_path}")
   - Grep(pattern="{search_term}", path="{context_path}")
   - Read(file_path="{context_path}/README.md")
3. Look in common directories: context/, docs/, queries/, dashboards/, README.md
4. Prioritize results that match the user's domain

USER REQUEST: {cleaned_query}

INSTRUCTIONS:
1. Parse the user's intent based on CLAUDE.md's "Intent-Based Execution" table
2. When searching for context (tables, queries, docs):
   - Search across ALL context paths provided
   - Use Glob to find files: Glob(pattern="**/*.md", path=context_path)
   - Use Grep to search content: Grep(pattern="keyword", path=context_path)
   - Use Read to read files: Read(file_path="path/to/file.md")
3. Use the engine's prompts/ and utils/ for execution logic
4. Execute the appropriate prompt workflow autonomously
5. Return results formatted for terminal display (markdown tables, code blocks)
6. Do NOT create output files - show everything in the response
7. If you need clarification, ask the user directly

IMPORTANT:
- The CLAUDE.md from the engine has execution patterns - follow them
- The context repos have domain-specific information - search them thoroughly
- Combine engine capabilities with context data from all repos

## ACCESS ERROR AUTO-TICKETING (CRITICAL)

**MANDATORY: When BigQuery query execution fails with access errors, AUTOMATICALLY invoke the create-ticket-web skill.**

### Error Detection Patterns

Monitor for these error patterns during query execution:
- "Access Denied"
- "Permission denied"
- "User does not have permission"
- "403 Forbidden"
- "bigquery.tables.get permission"
- "bigquery.tables.getData permission"
- "Policy tag required"
- "Caller does not have required permission"


### Auto-Ticketing Workflow

When BigQuery access errors are detected, this skill automatically creates Shield tickets.

**For complete auto-ticketing documentation, see:** [auto-ticketing.md](references/auto-ticketing.md)

**Quick summary:**
- **Step 1**: Extract and sanitize error information (security critical)
- **Step 2**: Invoke `create-ticket-web` skill with structured fields
- **Step 3**: Present ticket ID and next steps to user

**Behavior:**
- ✅ Fully automatic (no user confirmation needed)
- ✅ Immediate invocation on access error detection
- ✅ Security: All fields sanitized before passing
- ✅ Rate limiting: Max 3 tickets per 10 minutes

**Error types handled:**
- Policy tag errors (PII data) → Category 1769
- Sandbox access errors → Category 738
- Permission denied errors → Category 1058

---
## Installation

### Quick Install:

```bash
cd fury_fintech-query-builder
./scripts/install-skill.sh
```

This creates the initial config with default context.

### Manual Installation:

1. Install plugin from marketplace:
   ```bash
   /plugin marketplace add melisource/fury_wallet-insurtech-claude-store
   /plugin install fintech-bigquery@wallet-insurtech-claude-store
   ```

2. Create initial config:
   ```bash
   mkdir -p ~/.config  # or use existing location
   cat > ~/.query-builder-config.json <<EOF
   {
     "engine_path": "/path/to/fury_fintech-query-builder",
     "bigquery_project": "your-billing-project-id",
     "contexts": {
       "default": {
         "path": "/path/to/fury_fintech-query-builder",
         "description": "Default fintech context"
       }
     }
   }
   EOF
   ```

3. Restart Claude Code to load the skill

---

## Usage Examples

### Basic usage (default context):
```bash
/bigquery find tables about payments
/bigquery how many fintech users in January?
```

### Managing contexts:
```bash
# Discover git repos on your machine and add them as contexts
/manage-contexts discover repos

# List all configured contexts
/manage-contexts list

# Add a context manually
/manage-contexts add ~/path alias "description"

# Show context details
/manage-contexts show alias

# Validate context
/manage-contexts validate alias

# Remove context
/manage-contexts remove alias

# Legacy support: /bigquery also delegates to /manage-contexts
/bigquery discover repos  # → delegates to /manage-contexts
/bigquery list contexts   # → delegates to /manage-contexts
```

### Using specific context (exclusive):
```bash
/bigquery @open-finance find tables about payments
# Uses ONLY open-finance context
```

### Using additive context (default + specific):
```bash
/bigquery +@open-finance find tables about payments
# Uses default + open-finance contexts
```

### Multiple contexts (exclusive):
```bash
/bigquery @open-finance,@payments find tables
# Uses ONLY open-finance and payments (no default)
```

### Multiple contexts (additive):
```bash
/bigquery +@open-finance,@payments find tables
# Uses default + open-finance + payments
```

### Ad-hoc path (not in config):
```bash
/bigquery @~/repos/my-project find tables
/bigquery @/absolute/path/to/repo validate query
```

### Interactive context adding:
```bash
# If you try to use a context that doesn't exist:
/bigquery @new-repo find tables about X

# The skill will ask:
# "❌ El contexto @new-repo no está configurado. ¿Querés agregarlo?"
#
# You respond:
# "sí, está en ~/new-repo-path, son queries de new repo"
#
# The skill automatically adds it and continues with your query
```

---

## Interactive Context Management

### When a context doesn't exist:

The skill will **automatically offer to add it**. Just provide:
1. The path to the repo (can use `~` for home)
2. A brief description

**Example conversation:**
```
You: /bigquery @analytics find tables about metrics

Skill: ❌ El contexto "@analytics" no está configurado.
       ¿Querés agregarlo? Necesito el path y una descripción.

You: sí, ~/fintech-analytics-queries, son queries de analytics del equipo

Skill: ✅ Contexto agregado:
       - Alias: analytics
       - Path: /Users/tu-usuario/fintech-analytics-queries
       - Descripción: "queries de analytics del equipo"

       Backup: ~/.query-builder-config.json.backup.20260211_093000

       Ahora buscando tablas sobre metrics...
       [results...]
```

### Safety features:

1. **Automatic backups**: Creates timestamped backup before any config change
2. **Path validation**: Verifies the path exists before adding
3. **User confirmation**: Always asks before modifying config
4. **Clear feedback**: Shows what was added and where

### Manual management (optional):

If you prefer to manage contexts manually:
```bash
# Edit config directly
nano ~/.query-builder-config.json

# Or use helper scripts (if available)
./add-bigquery-context.sh alias /path/to/repo "description"
./list-bigquery-contexts.sh
```

---

## Capabilities (from fintech-query-builder engine)

- **Free-form questions**: "how many fintech users used X in January?"
- **Table search**: "find tables about payments" (searches all contexts)
- **Table documentation**: "document table BT_MP_PAYMENTS"
- **Query validation**: "validate SELECT * FROM..."
- **Query execution**: "run this query with fallback"
- **Cost analysis**: "analyze my query costs this month"
- **Context management**: Interactive adding of new context repos

---

## Architecture Benefits

- **Separation of concerns**: Engine (logic) vs. Context (data/docs)
- **Interactive setup**: Add contexts on-the-fly without leaving Claude Code
- **Flexible contexts**: Use default, specific, or multiple repos as needed
- **Ad-hoc usage**: Point to any repo temporarily with @/path
- **Safe updates**: Automatic backups before config changes
- **Multi-repo search**: Combine information from multiple repos
- **User-friendly**: No need to manually edit JSON files

---

## Troubleshooting

**"Config file not found":**
- Run `./scripts/install-skill.sh` from fury_fintech-query-builder
- Or manually create `~/.query-builder-config.json`

**"Context alias not found" and didn't get prompted to add:**
- Make sure you're using the skill correctly: `@alias` or `+@alias`
- Check for typos in the alias name
- Try using absolute path: `@/full/path/to/repo`

**"Path does not exist":**
- Verify the repo is cloned locally
- Check the path is correct: `ls /path/to/repo`
- Use absolute paths or `~` for home directory

**Context was added but not finding content:**
- Ensure repo has searchable files (*.md, *.sql, docs/, etc.)
- Add a README.md with general information
- Check file permissions: `ls -la /path/to/repo`

**Want to remove a context:**
- Use `/manage-contexts remove <alias>`
- Or edit `~/.query-builder-config.json` manually
- Or keep it - unused contexts don't affect performance
