# manage-contexts

Manage multi-context configuration for BigQuery plugin. Discover git repositories, add/remove contexts, and validate configuration.

**argument-hint**: `[discover repos|list|add <path> <alias> <desc>|remove <alias>|show <alias>|validate <alias>]`

**allowed-tools**: Bash, Read, Write, Edit, Glob, Grep

---

## Description

This skill manages the multi-context system for the BigQuery plugin, allowing users to:
- Discover git repositories on their machine and add them as contexts interactively
- List all configured contexts
- Add new contexts manually
- Remove contexts
- Show context details
- Validate context accessibility

All context configuration is stored in `~/.query-builder-config.json`.

## Execution

When invoked, detect the command from `$ARGUMENTS`:

### Command Detection

Parse the first token(s) to determine the command:

**Detection logic:**
- `discover repos|discover repositories|find repos|add context|setup repos` → Execute `discover` command
- `list|show all|list all` → Execute `list` command
- `add <path> <alias> <description>` → Execute `add` command
- `remove <alias>|delete <alias>` → Execute `remove` command
- `show <alias>|info <alias>` → Execute `show` command
- `validate <alias>|check <alias>` → Execute `validate` command
- Empty arguments → Execute `list` command (default)

---

## Commands

### 1. `discover` - Interactive Repository Discovery

**Triggers**: `discover repos`, `find repos`, `add context`, `setup repos`

**Goal**: Help user discover git repositories on their machine and add them as contexts interactively.

#### Discovery Flow

##### 1. Find Git Repositories

Use Bash to search for git repositories in common locations:

```bash
# Search in common workspace directories (limit depth to avoid too long search)
# Check each directory exists first to avoid unnecessary searches
# Use timeout to prevent hanging on slow filesystems (NFS, network drives, etc.)
for dir in "$HOME/workspace" "$HOME/Documents" "$HOME/repos" "$HOME/projects" "$HOME/dev" "$HOME/code"; do
  [ -d "$dir" ] && timeout 30 find "$dir" -maxdepth 3 -type d -name ".git" 2>/dev/null
done | sed 's/\/.git$//' | sort -u | head -50
```

**If no repos found**: Suggest user to add custom path with "add" command

**SECURITY: Always use double quotes around paths**
- Use `"$variable"` instead of `$variable` to prevent command injection
- Validate paths before using them in commands

**Parse results:**
- Extract repository names (basename of each path)
- Get full paths (always absolute, no relative paths)
- Store in a list for later processing

##### 2. Analyze Repository Contents

For each found repository (limit to top 20 for performance):

**SECURITY VALIDATIONS FIRST:**
```bash
repo_path="/path/to/repo"  # From step 1

# 1. Validate it's a directory
[ ! -d "$repo_path" ] && continue

# 2. Validate it's a git repository
[ ! -d "$repo_path/.git" ] && continue

# 3. Validate path doesn't contain dangerous characters (basic sanity check)
# This is defense-in-depth; proper quoting is the main protection
case "$repo_path" in
  *\;*|*\|*|*\&*|*\$\(*|*\`*)
    echo "⚠️  Advertencia: Saltando repo con caracteres sospechosos: $repo_path" >&2
    continue
    ;;
esac
```

Use Bash to gather metadata (with proper quoting):
```bash
# Count files by type (using absolute paths - no cd needed)
md_count=$(find "$repo_path" -name "*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
sql_count=$(find "$repo_path" -name "*.sql" -type f 2>/dev/null | wc -l | tr -d ' ')
py_count=$(find "$repo_path" -name "*.py" -type f 2>/dev/null | wc -l | tr -d ' ')
json_count=$(find "$repo_path" -name "*.json" -type f 2>/dev/null | wc -l | tr -d ' ')

# Check for README
has_readme=$([ -f "$repo_path/README.md" ] && echo "yes" || echo "no")

# Get repo name (always use quoted variables)
repo_name=$(basename "$repo_path")

# SECURITY: Sanitize repo name for display (remove ANSI codes and control chars)
# This prevents terminal injection attacks via malicious repo names
sanitize_output() {
  # Remove ESC byte (0x1B) explicitly first (covers CSI, OSC, DCS sequences)
  # Then remove any remaining ANSI sequences
  # Finally keep only printable characters and newlines
  echo "$1" | tr -d '\033' | LC_ALL=C sed 's/\[[0-9;]*[a-zA-Z]//g' | tr -cd '[:print:]\n'
}

# Create safe display version of repo name
repo_name_display=$(sanitize_output "$repo_name")

# Suggest alias (lowercase, replace spaces/special chars with -)
# Only allow a-z, 0-9, and hyphen in alias
suggested_alias=$(echo "$repo_name" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g' | sed 's/--*/-/g' | sed 's/^-//;s/-$//')

# If alias is empty or starts with a number, prefix with 'repo-'
case "$suggested_alias" in
  ''|[0-9]*) suggested_alias="repo-${suggested_alias}" ;;
esac
```

**Score repositories** based on relevance for BigQuery contexts:
- High score: Has .sql or .md files, has README, contains "query", "data", "analytics", "bigquery" in name
- Medium score: Has .md files, has README
- Low score: Just a git repo

##### 3. Read Current Config

Use Read tool to load `~/.query-builder-config.json` and parse existing contexts:
```
Read ~/.query-builder-config.json
Parse JSON to extract contexts object
Store list of configured aliases and paths
```

##### 4. Filter and Rank Repositories

**Exclude:**
- Repos already configured (check path against existing contexts)
- Repos with very low relevance score
- Hidden/system repos (starting with .)

**Generate smart, descriptive aliases with session tracking:**
```bash
# CRITICAL: Track aliases used in this discovery session
declare -A session_aliases

# Function to generate smart alias from repo path
generate_smart_alias() {
  local repo_path="$1"
  local repo_name=$(basename "$repo_path")
  local parent_dir=$(basename "$(dirname "$repo_path")")

  # Extract parts from repo name (split by _ and -)
  # Example: "fury_payments-analytics" → ["fury", "payments", "analytics"]
  IFS='_- ' read -ra parts <<< "$repo_name"

  local proposed=""

  # Strategy 1: Use distinctive suffix + prefix for multi-part names
  # Example: fury_payments-analytics → payments-analytics
  if [ ${#parts[@]} -ge 3 ]; then
    # Use last 2 parts for descriptive alias
    proposed="${parts[-2]}-${parts[-1]}"
  elif [ ${#parts[@]} -eq 2 ]; then
    # Use both parts
    proposed="${parts[0]}-${parts[1]}"
  else
    # Single part - use as-is
    proposed="${parts[0]}"
  fi

  # Normalize: lowercase, only alphanumeric and hyphens
  proposed=$(echo "$proposed" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g' | sed 's/--*/-/g' | sed 's/^-//;s/-$//')

  # Strategy 2: If collision, incorporate parent directory
  # Example: workspace/analytics + projects/analytics → analytics-workspace, analytics-projects
  if alias_exists_in_config "$proposed" || [ -n "${session_aliases[$proposed]}" ]; then
    proposed="${parts[-1]}-${parent_dir}"
    proposed=$(echo "$proposed" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g' | sed 's/--*/-/g' | sed 's/^-//;s/-$//')
  fi

  # Strategy 3: If still collision, use first + last parts
  # Example: fury_payments-analytics → fury-analytics
  if alias_exists_in_config "$proposed" || [ -n "${session_aliases[$proposed]}" ]; then
    if [ ${#parts[@]} -ge 2 ]; then
      proposed="${parts[0]}-${parts[-1]}"
      proposed=$(echo "$proposed" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g' | sed 's/--*/-/g' | sed 's/^-//;s/-$//')
    fi
  fi

  # Strategy 4: Last resort - append counter (but at least we tried!)
  if alias_exists_in_config "$proposed" || [ -n "${session_aliases[$proposed]}" ]; then
    counter=2
    base_proposed="$proposed"
    while alias_exists_in_config "${base_proposed}${counter}" || [ -n "${session_aliases[${base_proposed}${counter}]}" ]; do
      counter=$((counter + 1))
    done
    proposed="${base_proposed}${counter}"
  fi

  # Validate final alias (must start with letter, 2-50 chars)
  if ! echo "$proposed" | grep -qE '^[a-z][a-z0-9-]{1,49}$'; then
    # Fallback: use 'repo-' prefix
    proposed="repo-$(echo "$repo_name" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g' | head -c 45)"
  fi

  echo "$proposed"
}

# Generate smart aliases for all candidate repos
declare -a final_aliases
for i in "${!candidate_repos[@]}"; do
  repo_path="${candidate_repos[$i]}"
  smart_alias=$(generate_smart_alias "$repo_path")

  # Mark as used in this session
  session_aliases[$smart_alias]=1

  # Store for display
  final_aliases[$i]="$smart_alias"
done
```

**Why this approach is better:**
- ✅ Generates **descriptive aliases** (e.g., `payments-analytics` instead of `analytics2`)
- ✅ Uses **repo structure intelligence** (parts, parent directory)
- ✅ **Session tracking** prevents duplicates within same discovery
- ✅ **Fallback strategies** ensure unique alias is always generated
- ✅ User can see what each alias means immediately

**Rank by:**
1. Relevance score (SQL/MD files, keywords in name)
2. Size (prefer repos with more content)
3. Recency (last modified date if available)

**Select top 5** unconfigured repos to suggest with guaranteed unique aliases.

##### 5. Present Interactive Menu

**CRITICAL: Output the menu DIRECTLY as text in your response. DO NOT use Bash commands (echo, cat, printf) to output this - it will be collapsed/truncated in the CLI. Output it directly as part of your message text to the user.**

Show user (output as direct text, not via bash):
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 Descubrimiento de Repos Git
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Encontré {total_found} repositorios git en tu máquina.

✅ Contextos ya configurados ({configured_count}):
  1. ✓ default - {description}
     📁 {path}

  2. ✓ openfinance - {description}
     📁 {path}

🆕 Repos disponibles para agregar (top 5):

  3. [{suggested_alias}] → {repo_name_display}
      📁 {path}
      📊 {sql_count} SQL, {md_count} MD
      {description_hint}

  4. [{suggested_alias}] → {repo_name_display}
      📁 {path}
      📊 {sql_count} SQL, {md_count} MD
      {description_hint}

  [... top 5 total]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❓ ¿Qué repos querés agregar como contextos?

Opciones:
  • Presioná ENTER para agregar todos con estos aliases
  • "3,4,5" - agregar por números de la lista
  • "checkout,analytics" - agregar por aliases específicos
  • "edit" - cambiar los aliases antes de agregar
  • "ninguno" o "cancelar" - no agregar nada

Ejemplo: "3,4" | "payments,shipping" | "edit"
```

**SECURITY: Always use sanitized repo names for display**
- Use `{repo_name_display}` in all user-facing output
- NEVER display raw `{repo_name}` (could contain ANSI codes or control chars)
- The `sanitize_output()` function removes malicious sequences

**Format hints for description_hint:**
- If name contains "query|bigquery|sql|data": "Parece contener queries/datos"
- If name contains "analytics|metrics|dashboard": "Parece contener analytics"
- If name contains "fintech|payment|wallet|open-finance": "Parece ser de dominio Fintech"
- Otherwise: "Repo con {md_count} docs"

##### 6. Parse User Response

**Wait for user input** (regular conversation flow)

Parse the response to extract selection. Use the following parsing logic:

**PARSING ALGORITHM:**

1. **Normalize input**: Convert to lowercase, trim whitespace
   ```bash
   user_input=$(echo "$raw_input" | tr '[:upper:]' '[:lower:]' | xargs)
   ```

2. **Check for cancellation first**:
   - Match: `ninguno|cancelar|no|skip|cancel`
   - Action: Cancel operation immediately

2b. **Check for "edit" mode (alias editing)**:
   - Match: `edit|editar|cambiar`
   - Action: Enter interactive alias editing flow

   **Interactive Alias Editing Flow:**
   ```
   For each candidate repo (in menu order):
     1. Show current repo info:
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        Repo {i}/{total}: {repo_name_display}
        📁 {path}
        📊 {sql_count} SQL, {md_count} MD

     2. Ask user for alias:
        Alias sugerido: [{current_suggested_alias}]

        Opciones:
          • Presioná ENTER para usar '{current_suggested_alias}'
          • Escribí un nuevo alias (ej: 'payments', 'my-data')
          • Escribí 'skip' para no agregar este repo

        →

     3. Validate user input:
        - If ENTER (empty): Use suggested alias
        - If "skip": Mark repo as skipped, continue to next
        - If custom alias:
          * Validate format: ^[a-z][a-z0-9-]{1,49}$
          * Check not duplicate (config + session)
          * If invalid: Show error, ask again
          * If duplicate: Ask to choose different one
          * If valid: Use custom alias, mark as used in session

     4. Update tracking:
        session_aliases[$chosen_alias]=1
        final_aliases[$i]="$chosen_alias"

     5. Show confirmation:
        ✓ Usando '{chosen_alias}' para {repo_name_display}

   After editing all repos:
     Show summary:
     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
     📋 Resumen de repos a agregar:

       1. [{alias1}] → {repo_name1_display}
       2. [{alias2}] → {repo_name2_display}
       3. [skip] → {repo_name3_display} (saltado)
       4. [{alias4}] → {repo_name4_display}

     ✅ Se agregarán 3 contextos
     ❓ Continuar? [Y/n]

     If user confirms (Y or ENTER): Proceed to add contexts
     If user cancels (n): Cancel operation
   ```

   **Validation rules for custom aliases:**
   - Must start with letter
   - Only lowercase letters, numbers, and hyphens
   - Length: 2-50 characters
   - Cannot be duplicate (check against config + session_aliases)
   - Cannot be reserved words: default, test, if, then, else, etc.

   **Example interaction:**
   ```
   Repo 1/3: fury_payments-analytics
   📁 ~/workspace/fury_payments-analytics
   📊 45 SQL, 12 MD

   Alias sugerido: [payments-analytics]
   → payments

   ✓ Usando 'payments' para fury_payments-analytics

   Repo 2/3: fury_shipping-analytics
   📁 ~/projects/fury_shipping-analytics
   📊 32 SQL, 8 MD

   Alias sugerido: [shipping-analytics]
   → [ENTER pressed]

   ✓ Usando 'shipping-analytics' para fury_shipping-analytics

   Repo 3/3: fury_old-backups
   📁 ~/dev/fury_old-backups
   📊 0 SQL, 3 MD

   Alias sugerido: [old-backups]
   → skip

   ⊘ Saltando fury_old-backups
   ```

3. **Check for "todos" (all repos)**:
   - Match: `todos|all|todo`
   - Action: Add all 5 suggested repos from the menu

4. **Check for number selection** (e.g., "3,4,5" or "3, 4, 5" or "3 4 5"):
   - Regex pattern: `^[0-9 ,]+$`
   - Parse: Extract all digits, split by comma/space
   - Validation:
     * Each number must be valid (within menu range 1-N)
     * Duplicate numbers are deduplicated
   - Example: "3, 4, 5" → repos at positions 3, 4, 5
   - Example: "3 4" → repos at positions 3, 4

5. **Check for alias selection** (e.g., "checkout,analytics" or "checkout, analytics"):
   - Match: Contains letters and commas, looks like aliases
   - Regex pattern: `^[a-z0-9,-]+(,[a-z0-9-]+)*$`
   - Parse: Split by comma, trim whitespace
   - Validation:
     * Match each alias against suggested_alias from menu
     * Warn if alias not found in suggestions
   - Example: "checkout,analytics" → repos with those aliases

**AMBIGUITY HANDLING:**
- If input matches multiple patterns, prioritize in this order:
  1. Cancellation (`ninguno`, `cancelar`, `no`, `skip`, `cancel`)
  2. Edit mode (`edit`, `editar`, `cambiar`, `customize`)
  3. "todos" (`todos`, `all`, `todo`)
  4. Numbers (if all tokens are numeric)
  5. Aliases (if matches suggested aliases)
  6. Custom path (if contains path trigger words: `otro`, `add`, `custom`, `new`)

**EXAMPLES:**
- `"todos"` → All 5 suggested repos
- `"3,4,5"` → Repos at positions 3, 4, 5 (handles spaces: "3, 4, 5" or "3 4 5")
- `"checkout,analytics"` → Repos with aliases "checkout" and "analytics"
- `"ninguno"` → Cancel

##### 7. Add Selected Contexts

For each selected repository:

a. **Validate path exists (with proper quoting):**
   ```bash
   repo_path="/path/to/repo"

   # SECURITY: Always use quoted variables
   if [ ! -d "$repo_path" ]; then
     echo "❌ Path does not exist: $repo_path"
     continue
   fi

   # Validate it's a git repo (recommended but not required)
   if [ ! -d "$repo_path/.git" ]; then
     echo "⚠️  Advertencia: $repo_path no es un repositorio git"
   fi

   # Validate read permissions
   if [ ! -r "$repo_path" ]; then
     echo "❌ Sin acceso de lectura a: $repo_path"
     continue
   fi
   ```

b. **Use final alias from discovery/editing:**
   - Alias: Use the alias from `final_aliases[$i]` (already validated and unique)
   - Path: Full absolute path (always use realpath)
   - Description: Auto-generated from repo analysis

   **IMPORTANT: Aliases are already unique (from session tracking):**
   ```bash
   # Get the index of this repo in candidate_repos
   repo_index="$i"  # From loop iteration

   # Use the final alias that was generated (and possibly edited by user)
   final_alias="${final_aliases[$repo_index]}"

   # This alias is ALREADY validated and unique because:
   # 1. generate_smart_alias() checked against config + session_aliases
   # 2. If user edited via "edit" mode, validation was done there too
   # 3. session_aliases tracking prevents duplicates within this discovery

   # No need to re-check for duplicates - just use it!
   ```

   **Generate auto-description from repo analysis:**
   ```bash
   # Based on file counts and keywords from discovery
   if [ "$sql_count" -gt 10 ]; then
     description="Repo con $sql_count queries SQL"
   elif [ "$md_count" -gt 5 ]; then
     description="Repo con $md_count documentos"
   else
     description="Repositorio: $repo_name"
   fi

   # Enhance with keywords if present
   case "$repo_name" in
     *query*|*bigquery*|*sql*|*data*)
       description="$description (queries/datos)" ;;
     *analytics*|*metrics*|*dashboard*)
       description="$description (analytics)" ;;
     *fintech*|*payment*|*wallet*|*open-finance*)
       description="$description (dominio Fintech)" ;;
   esac
   ```

c. **Create backup (with proper quoting and unique name):**
   ```bash
   config_file="$HOME/.query-builder-config.json"
   backup_file="${config_file}.backup.$(date +%Y%m%d_%H%M%S).$$"

   # Collision detection (ensure unique backup filename)
   counter=0
   while [ -f "$backup_file" ] && [ $counter -lt 100 ]; do
     backup_file="${config_file}.backup.$(date +%Y%m%d_%H%M%S).$$.${counter}"
     counter=$((counter + 1))
   done

   # Check if we hit the limit (extremely unlikely)
   if [ $counter -ge 100 ]; then
     echo "❌ CRITICAL: Could not generate unique backup filename after 100 attempts"
     echo "   This is extremely unusual - please check your filesystem"
     exit 1
   fi

   # SECURITY: Use quoted variables to prevent path injection
   if [ -f "$config_file" ]; then
     if cp "$config_file" "$backup_file"; then
       echo "💾 Backup created: $backup_file"
     else
       echo "❌ CRITICAL: Failed to create backup!"
       echo "   Cannot proceed without backup (data safety)"
       exit 1
     fi
   else
     echo "❌ Config file not found: $config_file"
     exit 1
   fi
   ```

d. **Update config file:**
   - Read current config with Read tool
   - Parse JSON (validate it's valid JSON first)
   - Add new entry to contexts map with unique alias
   - Write back with Write tool (rewrite entire file)
   - **IMPORTANT**: Do all modifications in memory, write once at the end

e. **Validate JSON after write:**
   ```bash
   config_file="$HOME/.query-builder-config.json"
   backup_file="$most_recent_backup"

   # Validate JSON syntax
   if ! jq empty "$config_file" 2>&1; then
     echo "❌ JSON validation failed! Restoring from backup..."

     # CRITICAL: Verify backup exists
     if [ ! -f "$backup_file" ]; then
       echo "❌ CRITICAL: Backup file not found: $backup_file"
       echo "   Config is corrupted and backup is missing!"
       echo "   You may need to run: /bigquery:setup"
       exit 1
     fi

     # Restore from backup
     if cp "$backup_file" "$config_file"; then
       echo "✅ Config restored from: $backup_file"
     else
       echo "❌ CRITICAL: Failed to restore from backup!"
       exit 1
     fi

     exit 1
   fi

   echo "✅ JSON validation passed"
   ```

   **If validation fails:** Automatically restore from backup and notify user

##### 8. Confirm and Show Results

After adding contexts:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Contextos agregados exitosamente
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 Agregados ({count}):

  • checkout
    📁 /Users/user/mp-checkout-queries
    📝 Queries de checkout y payments

  • analytics
    📁 /Users/user/analytics-dashboard-docs
    📝 Documentación y queries de analytics

💾 Backup creado:
   ~/.query-builder-config.json.backup.20260225_143022

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 Ya podés usar estos contextos:

  /bigquery @checkout find tables
  /bigquery +@analytics,@checkout find queries
  /bigquery @analytics validate SELECT...

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**If no repos were added:**
```
✓ No se agregaron nuevos contextos.

Los contextos actuales ({count}):
  • default - {description}
  • openfinance - {description}

Para agregar contextos manualmente:
  - Usá: /manage-contexts add <path> <alias> <descripción>
  - O editá ~/.query-builder-config.json
```

---

### 2. `list` - List All Contexts

**Triggers**: `list`, `show all`, `list all`, empty arguments

**Goal**: Display all configured contexts with their paths and descriptions.

#### Execution:

1. Read config file: `~/.query-builder-config.json`
2. Parse JSON and extract `contexts` object
3. Display formatted list:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 Contextos Configurados ({count})
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  • default
    📁 /Users/user/fury_fintech-query-builder
    📝 Default fintech context

  • open-finance
    📁 /Users/user/open-finance-queries
    📝 Queries de Open Finance

  • checkout
    📁 /Users/user/mp-checkout-queries
    📝 Checkout y payments

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 Uso:
   /bigquery @open-finance find tables
   /bigquery +@checkout,@open-finance query
   /manage-contexts show open-finance
   /manage-contexts validate open-finance

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

4. **Validate "default" context exists:**

After displaying the list, check if "default" context is present:

```bash
# Check if "default" alias exists in contexts
if ! alias_exists_in_config "default"; then
  echo ""
  echo "⚠️  ADVERTENCIA: El contexto 'default' no está configurado"
  echo "   Este es el contexto principal del plugin"
  echo "   Sin él, /bigquery no funcionará correctamente"
  echo ""
  echo "   Para repararlo:"
  echo "   /bigquery:setup"
  echo ""
fi
```

This warning is shown AFTER the context list, making it visible but not blocking the list display.

**If no contexts configured:**
```
⚠️  No hay contextos configurados.

Para agregar contextos:
  • /manage-contexts discover repos  (búsqueda interactiva)
  • /manage-contexts add <path> <alias> <desc>  (manual)
```

---

### 3. `add` - Add Context Manually

**Triggers**: `add <path> <alias> <description>`

**Goal**: Add a new context manually without interactive discovery.

#### Arguments:
- `path`: Absolute or relative path to repository (required)
- `alias`: Short name for the context (required)
- `description`: Human-readable description (required)

#### Execution:

1. **Parse arguments:**
   ```bash
   # Extract from $ARGUMENTS
   # Format: add <path> <alias> <description>
   path="$1"
   alias="$2"
   description="${@:3}"  # Everything after alias
   ```

2. **Validate description:**
   ```bash
   # Check not empty
   if [ -z "$description" ]; then
     echo "❌ Error: La descripción no puede estar vacía"
     echo "   Ejemplo: /manage-contexts add ~/repo alias \"Mi repo de queries\""
     exit 1
   fi

   # Limit length (200 chars is reasonable for a description)
   if [ "${#description}" -gt 200 ]; then
     echo "❌ Error: Descripción demasiado larga (max 200 caracteres)"
     echo "   Tu descripción tiene: ${#description} caracteres"
     exit 1
   fi

   # SECURITY: Remove control characters (NULL, newlines, tabs, etc.)
   # Keep only printable characters and spaces
   description=$(echo "$description" | tr -d '\000-\037' | tr -d '\177-\237')

   # Also remove ANSI escape codes (same sanitization as repo names)
   description=$(echo "$description" | LC_ALL=C sed 's/\x1b\[[0-9;]*[a-zA-Z]//g')
   ```

3. **Validate path:**
   ```bash
   # Expand ~ to home
   path="${path/#\~/$HOME}"

   # Save original for error messages
   original_path="$path"

   # Convert to absolute (resolves symlinks)
   path=$(realpath "$path" 2>/dev/null)

   # Check if realpath failed (path doesn't exist or broken symlink)
   if [ -z "$path" ]; then
     echo "❌ Error: Path no existe o es symlink roto: $original_path"
     exit 1
   fi

   # SECURITY: Validate path is within user's home directory (prevent symlink path traversal)
   if [[ "$path" != "$HOME"/* ]]; then
     echo "❌ Error: El path debe estar dentro de tu home directory"
     echo "   Path resuelto: $path"
     echo "   Path original: $original_path"
     exit 1
   fi

   # SECURITY: Validate path safety
   case "$path" in
     *\;*|*\|*|*\&*|*\$\(*|*\`*|*\>*|*\<*)
       echo "❌ Error: El path contiene caracteres inválidos"
       exit 1
       ;;
   esac

   # Check directory exists
   if [ ! -d "$path" ]; then
     echo "❌ Error: El directorio no existe: $path"
     exit 1
   fi

   # Check read permissions
   if [ ! -r "$path" ]; then
     echo "❌ Error: Sin permisos de lectura en: $path"
     exit 1
   fi
   ```

4. **Validate alias:**
   ```bash
   # Check not empty
   if [ -z "$alias" ]; then
     echo "❌ Error: Alias no puede estar vacío"
     exit 1
   fi

   # Check length (2-50 chars)
   if [ "${#alias}" -lt 2 ] || [ "${#alias}" -gt 50 ]; then
     echo "❌ Error: Alias debe tener entre 2 y 50 caracteres"
     exit 1
   fi

   # Check format (starts with letter, only lowercase letters/numbers/hyphens)
   if ! echo "$alias" | grep -qE '^[a-z][a-z0-9-]*$'; then
     echo "❌ Error: Alias debe empezar con letra, solo letras/números/guiones"
     exit 1
   fi

   # Check reserved keywords (bash reserved words, excluding 'default' which is the required main context)
   case "$alias" in
     test|if|then|else|fi|for|while|do|done|case|esac|function)
       echo "❌ Error: '$alias' es palabra reservada"
       exit 1
       ;;
   esac

   # Check if alias already exists
   # (Read config and parse JSON)
   if alias_exists_in_config "$alias"; then
     echo "❌ Error: El alias '$alias' ya existe"
     echo "   Usá otro alias o eliminá el existente con: /manage-contexts remove $alias"
     exit 1
   fi
   ```

5. **Create backup and update config** (same as discovery flow step 7)

6. **Confirm:**
   ```
   ✅ Contexto agregado exitosamente

   • $alias
     📁 $path
     📝 $description

   💾 Backup: ~/.query-builder-config.json.backup.{timestamp}

   Ya podés usarlo:
     /bigquery @$alias find tables
   ```

---

### 4. `remove` - Remove Context

**Triggers**: `remove <alias>`, `delete <alias>`

**Goal**: Remove a configured context from config file.

#### Arguments:
- `alias`: Name of the context to remove (required)

#### Execution:

1. **Parse arguments:**
   ```bash
   alias="$1"
   ```

2. **Prevent removing default** (check this first):
   ```bash
   if [ "$alias" = "default" ]; then
     echo "❌ Error: No podés eliminar el contexto 'default'"
     echo "   Es el contexto principal del plugin"
     exit 1
   fi
   ```

3. **Validate alias exists:**
   ```bash
   # Read config and check if alias exists
   if ! alias_exists_in_config "$alias"; then
     echo "❌ Error: El contexto '$alias' no existe"
     echo "   Contextos disponibles:"
     # List all aliases
     exit 1
   fi
   ```

4. **Create backup and update config:**
   - Create backup (same as other commands)
   - Read config, parse JSON
   - Remove the alias key from contexts object
   - Write back to file
   - Validate JSON

5. **Confirm:**
   ```
   ✅ Contexto eliminado exitosamente

   • $alias - {description}

   💾 Backup: ~/.query-builder-config.json.backup.{timestamp}

   Contextos restantes ({count}):
     • default
     • open-finance
   ```

---

### 5. `show` - Show Context Details

**Triggers**: `show <alias>`, `info <alias>`

**Goal**: Display detailed information about a specific context.

#### Arguments:
- `alias`: Name of the context to show (required)

#### Execution:

1. **Parse arguments:**
   ```bash
   alias="$1"
   ```

2. **Validate alias exists:**
   ```bash
   if ! alias_exists_in_config "$alias"; then
     echo "❌ Error: El contexto '$alias' no existe"
     exit 1
   fi
   ```

3. **Read context details from config**

4. **Gather additional info:**
   ```bash
   context_path="/path/from/config"

   # Check if path exists
   if [ -d "$context_path" ]; then
     path_status="✅ Accesible"
   else
     path_status="❌ No encontrado"
   fi

   # Check if it's a git repo
   if [ -d "$context_path/.git" ]; then
     is_git="✅ Repositorio git"
     # Get current branch
     branch=$(cd "$context_path" && git branch --show-current 2>/dev/null || echo "desconocido")
   else
     is_git="⚠️  No es repositorio git"
     branch="N/A"
   fi

   # Count files
   if [ -d "$context_path" ]; then
     md_count=$(find "$context_path" -name "*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
     sql_count=$(find "$context_path" -name "*.sql" -type f 2>/dev/null | wc -l | tr -d ' ')
   else
     md_count="N/A"
     sql_count="N/A"
   fi
   ```

5. **Display details:**
   ```
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   📦 Contexto: $alias
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

   📁 Path: $context_path
   📝 Descripción: {description}

   Estado:
     • Acceso: $path_status
     • Git: $is_git
     • Branch: $branch

   Contenido:
     • Archivos MD: $md_count
     • Archivos SQL: $sql_count

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

   💡 Uso:
      /bigquery @$alias find tables
      /bigquery +@$alias query

   🔧 Gestión:
      /manage-contexts validate $alias
      /manage-contexts remove $alias

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   ```

---

### 6. `validate` - Validate Context

**Triggers**: `validate <alias>`, `check <alias>`

**Goal**: Verify that a context is properly configured and accessible.

#### Arguments:
- `alias`: Name of the context to validate (required)

#### Execution:

1. **Parse arguments:**
   ```bash
   alias="$1"
   ```

2. **Run validation checks:**
   ```bash
   context_path="/path/from/config"
   errors=0
   warnings=0

   # Check 1: Path exists
   if [ ! -d "$context_path" ]; then
     echo "❌ FAIL: Directory does not exist"
     errors=$((errors + 1))
   else
     echo "✅ PASS: Directory exists"
   fi

   # Check 2: Read permissions
   if [ ! -r "$context_path" ]; then
     echo "❌ FAIL: No read permissions"
     errors=$((errors + 1))
   else
     echo "✅ PASS: Read permissions OK"
   fi

   # Check 3: Is git repo (warning only)
   if [ ! -d "$context_path/.git" ]; then
     echo "⚠️  WARN: Not a git repository"
     warnings=$((warnings + 1))
   else
     echo "✅ PASS: Is a git repository"
   fi

   # Check 4: Has content
   if [ -d "$context_path" ]; then
     file_count=$(find "$context_path" -type f 2>/dev/null | wc -l | tr -d ' ')
     if [ "$file_count" -eq 0 ]; then
       echo "⚠️  WARN: Directory is empty"
       warnings=$((warnings + 1))
     else
       echo "✅ PASS: Contains $file_count files"
     fi
   fi

   # Check 5: Has relevant files (SQL/MD)
   if [ -d "$context_path" ]; then
     md_count=$(find "$context_path" -name "*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
     sql_count=$(find "$context_path" -name "*.sql" -type f 2>/dev/null | wc -l | tr -d ' ')

     if [ "$md_count" -eq 0 ] && [ "$sql_count" -eq 0 ]; then
       echo "⚠️  WARN: No SQL or MD files found"
       warnings=$((warnings + 1))
     else
       echo "✅ PASS: Contains $sql_count SQL, $md_count MD files"
     fi
   fi
   ```

3. **Display summary:**
   ```
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   🔍 Validación: $alias
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

   [Validation checks above]

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

   Resultado: {$errors errors, $warnings warnings}

   [If errors > 0:]
   ❌ Validación FALLIDA
   El contexto no es utilizable. Revisá los errores arriba.

   [If errors == 0 and warnings > 0:]
   ⚠️  Validación OK con advertencias
   El contexto es utilizable pero tiene algunos issues menores.

   [If errors == 0 and warnings == 0:]
   ✅ Validación EXITOSA
   El contexto está correctamente configurado y listo para usar.

   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   ```

---

## Context Resolution for BigQuery Skill

This section documents how `/bigquery` skill should resolve context aliases to paths.

**When `/bigquery` receives arguments with `@alias` syntax:**

1. Parse arguments to extract context specifiers:
   - `@alias` → exclusive mode
   - `+@alias` → additive mode (include default)
   - `@alias1,@alias2` → multiple exclusive
   - `+@alias1,@alias2` → multiple additive
   - `@/path` or `@~/path` → ad-hoc path (bypass resolution)

2. For each `@alias` (not ad-hoc paths):
   - Read `~/.query-builder-config.json`
   - Look up alias in `contexts` object
   - Extract `path` field
   - Validate path exists (warn if not found)
   - Return resolved path

3. If alias not found:
   - Show error: "❌ El contexto '@alias' no está configurado"
   - Suggest: "Usá /manage-contexts list para ver contextos disponibles"
   - Suggest: "O agregalo con: /manage-contexts add <path> alias <descripción>"

4. Return list of resolved paths to bigquery skill for processing

**Syntax reference:**
```
@alias          → Use ONLY that context (exclusive)
+@alias         → Use default + that context (additive)
@alias1,@alias2 → Use ONLY those contexts (exclusive multiple)
+@alias1,@alias2→ Use default + those contexts (additive multiple)
@/path or @~/path→ Use path directly (ad-hoc, no resolution needed)
No @ prefix     → Use contexts.default from config
```

**Examples:**
```
/bigquery @open-finance find tables
→ Resolve "open-finance" → /path/to/open-finance-repo

/bigquery +@open-finance,@payments find tables
→ Resolve "default" → /path/to/default
→ Resolve "open-finance" → /path/to/open-finance-repo
→ Resolve "payments" → /path/to/payments-repo

/bigquery @~/my-custom-repo find tables
→ No resolution needed, use ~/my-custom-repo directly
```

---

## Usage Examples

```bash
# Discover git repos and add them interactively
/manage-contexts discover repos

# List all configured contexts
/manage-contexts list
/manage-contexts

# Add a context manually
/manage-contexts add ~/repos/my-project my-proj "Project queries"

# Remove a context
/manage-contexts remove my-proj

# Show details of a context
/manage-contexts show open-finance

# Validate a context
/manage-contexts validate open-finance
```

---

## Error Handling

**Config file not found:**
```
❌ Error: Archivo de configuración no encontrado

No existe: ~/.query-builder-config.json

Para crear la configuración, ejecutá:
  /bigquery:setup
```

**Invalid JSON in config:**
```
❌ Error: Configuración inválida

El archivo ~/.query-builder-config.json contiene JSON inválido.

Opciones:
  1. Restaurá desde backup: ~/.query-builder-config.json.backup.*
  2. Re-ejecutá setup: /bigquery:setup
```

**No contexts configured:**
```
⚠️  No hay contextos configurados.

Para agregar contextos:
  • /manage-contexts discover repos  (búsqueda interactiva)
  • /manage-contexts add <path> <alias> <desc>  (manual)
  • /bigquery:setup  (configuración inicial)
```

---

## Security Notes

**Path Validation:**
- Always use double-quoted variables: `"$path"`
- Validate paths before use (check for dangerous characters)
- Expand `~` to `$HOME` explicitly
- Convert relative paths to absolute with `realpath`
- Check directory exists and has read permissions

**Config Backup:**
- Always create backup before modifying config
- Use unique backup names with timestamp and PID: `.backup.YYYYMMDD_HHMMSS.PID`
- Validate JSON after write
- Auto-restore from backup on validation failure

**Alias Validation:**
- Only allow alphanumeric characters and hyphens
- Must start with a letter (not a number)
- Check for duplicates before adding
- Prevent removing "default" context

---

## Integration with BigQuery Skill

The `/bigquery` skill should delegate context management operations to this skill:

**Delegation rules:**
- `/bigquery discover repos` → delegate to `/manage-contexts discover repos`
- `/bigquery list contexts` → delegate to `/manage-contexts list`
- `/bigquery @alias ...` → resolve alias via this skill's resolution logic

**This maintains backward compatibility** while keeping skills focused and modular.

---

## Error Recovery Procedures

This section provides step-by-step recovery procedures for common errors.

### Error: "Skill invocation failed"

**Symptoms:**
- `/bigquery` commands fail with "Skill invocation failed"
- Error mentions `/manage-contexts` not found
- Delegation from `/bigquery` to `/manage-contexts` doesn't work

**Root Cause:**
- `/manage-contexts` skill is not available or not properly installed
- Plugin installation is incomplete or corrupted

**Recovery Steps:**

1. **Check if skill is available:**
   ```bash
   /plugin list
   ```
   Look for `fintech-bigquery` in the list and verify both `/bigquery` and `/manage-contexts` skills are present.

2. **Reinstall the plugin:**
   ```bash
   /plugin update fintech-bigquery
   ```
   Or force reinstall:
   ```bash
   /plugin uninstall fintech-bigquery
   /plugin install fintech-bigquery@latest
   ```

3. **Verify installation:**
   ```bash
   /manage-contexts list
   ```
   Should show your configured contexts.

4. **If problem persists:**
   - Check Claude Code version: Skill delegation requires recent versions
   - Try manual config edit (see "Manual Config Editing" below)
   - Report issue with error logs

---

### Error: "Config corrupted"

**Symptoms:**
- Commands fail with "JSON validation failed"
- Error mentions "Config is corrupted"
- Config restored from backup automatically but issue recurs

**Root Cause:**
- Multiple concurrent write failures
- Filesystem corruption or disk full
- Manual edit with invalid JSON syntax

**Recovery Steps:**

1. **First, run setup to recreate clean config:**
   ```bash
   /bigquery:setup
   ```
   This will detect the corrupted config and guide you through recreation.

2. **Check if backups exist:**
   ```bash
   ls -lht ~/.query-builder-config.json.backup.* | head -5
   ```
   Shows the 5 most recent backups.

3. **Manually restore from a known-good backup:**
   ```bash
   cp ~/.query-builder-config.json.backup.YYYYMMDD_HHMMSS.PID ~/.query-builder-config.json
   ```

4. **Verify the restored config:**
   ```bash
   jq . ~/.query-builder-config.json
   ```
   Should display valid JSON without errors.

5. **Re-add contexts one by one:**
   ```bash
   /manage-contexts add ~/path/to/repo alias "description"
   ```
   Add your contexts back gradually to avoid losing all configuration.

---

### Error: "Default context not found"

**Symptoms:**
- `/bigquery` commands fail with "default context not configured"
- Queries don't work even though config file exists
- `/manage-contexts list` shows no "default" context

**Root Cause:**
- "default" context was manually removed from config
- Setup was interrupted before completion
- Config was manually edited incorrectly

**Recovery Steps:**

1. **Run setup to recreate default context:**
   ```bash
   /bigquery:setup
   ```
   This will detect missing "default" and recreate it.

2. **Or manually add default context:**
   Edit `~/.query-builder-config.json` to ensure it has:
   ```json
   {
     "project_path": "/path/to/fury_fintech-query-builder",
     "bigquery_project": "your-project-id",
     "contexts": {
       "default": {
         "path": "/path/to/fury_fintech-query-builder",
         "description": "Default fintech context"
       }
     }
   }
   ```

3. **Verify default is present:**
   ```bash
   /manage-contexts show default
   ```

---

### Manual Config Editing

If automated recovery fails, you can manually edit the config file.

**Config location:** `~/.query-builder-config.json`

**Safe editing procedure:**

1. **Create backup first:**
   ```bash
   cp ~/.query-builder-config.json ~/.query-builder-config.json.manual-backup
   ```

2. **Edit with a JSON-aware editor:**
   ```bash
   # Use VS Code, vim, or any text editor
   code ~/.query-builder-config.json
   ```

3. **Validate JSON syntax:**
   ```bash
   jq . ~/.query-builder-config.json
   ```
   Should show no errors.

4. **Expected structure:**
   ```json
   {
     "project_path": "/absolute/path/to/fury_fintech-query-builder",
     "bigquery_project": "your-billing-project-id",
     "contexts": {
       "default": {
         "path": "/absolute/path/to/fury_fintech-query-builder",
         "description": "Default fintech context"
       },
       "alias1": {
         "path": "/absolute/path/to/other-repo",
         "description": "Description of this context"
       }
     }
   }
   ```

5. **Test after editing:**
   ```bash
   /manage-contexts list
   /bigquery @default find tables
   ```

---

### Getting Help

If none of these recovery procedures work:

1. **Check logs:** Look for detailed error messages in Claude Code output
2. **Report issue:** Create GitHub issue with error details and steps to reproduce
3. **Temporary workaround:** Use `/bigquery:setup` to start fresh (you'll need to re-add custom contexts)

**GitHub Issues:** https://github.com/melisource/fury_fintech-plugins-marketplace/issues
