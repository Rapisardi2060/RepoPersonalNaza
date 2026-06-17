---
name: bigquery-setup
description: Setup the bigquery skill - clones the engine repo, auto-detects your BigQuery project from DME, and creates config. Run this once before using /bigquery.
argument-hint: "[workspace-path] - Optional: where to clone the engine (default: ~/workspace)"
allowed-tools: Task, Bash, Read, Write, Edit, AskUserQuestion
---

# BigQuery Setup Skill

This skill handles the complete first-time setup for `/bigquery`. Run it once and you're ready to go.

## What it does

1. Checks if already configured (safe to re-run)
2. Clones `fury_fintech-query-builder` if needed
3. Delegates to the engine's `setup_bigquery_project` prompt (auto-detects your project from DME)
4. Creates `~/.query-builder-config.json`
5. Validates the installation

## Execution Flow

### Step 1: Check Current State

Read `~/.query-builder-config.json` to see if already configured.

**If config exists:**
1. Parse JSON and extract `engine_path`
2. Check if `engine_path` directory exists using Bash: `[ -d "{engine_path}" ] && echo "exists" || echo "missing"`

**Scenarios:**
- **Config exists AND engine_path is valid** → Show summary and ask if user wants to reconfigure:
  ```
  ✅ /bigquery ya está configurado

  Config actual:
  - Engine: {engine_path}
  - Proyecto: {bigquery_project}
  - Contextos: {list context aliases}

  ¿Querés reconfigurar? (esto creará un backup del config actual)
  ```

  If user says NO → exit successfully
  If user says YES → continue with reconfiguration

- **Config exists BUT engine_path is invalid** → Warn and offer to fix:
  ```
  ⚠️  Config encontrado pero el engine path no existe: {engine_path}

  Esto puede pasar si moviste o borraste fury_fintech-query-builder.

  ¿Querés reconfigurar? (creará backup del config actual)
  ```

  If user says YES → continue with reconfiguration
  If user says NO → exit

- **Config does NOT exist** → Proceed with full setup (continue to Step 2)

---

### Step 2: Determine Workspace Path

Ask the user where to clone the engine repo:

1. Check if `$ARGUMENTS` contains a path
   - If yes → use that path as workspace
   - If no → use `~/workspace` as default

2. Validate the parent directory:
   ```bash
   Use Bash to check: [ -d "{workspace}" ] && echo "exists" || echo "missing"
   ```

3. If workspace doesn't exist → ask user:
   ```
   El workspace {workspace} no existe. ¿Querés que lo cree?
   ```

   If YES → create it: `mkdir -p {workspace}`
   If NO → ask for alternative path

4. **Result:** We have a valid workspace path (e.g., `/Users/username/workspace`)

---

### Step 3: Clone Engine Repository

The engine path will be: `{workspace}/fury_fintech-query-builder`

**Check if already exists:**
```bash
[ -d "{workspace}/fury_fintech-query-builder" ] && echo "exists" || echo "missing"
```

**If already exists:**
```
✅ Engine ya existe en {workspace}/fury_fintech-query-builder

Voy a usar este repo existente. Si querés una copia limpia, borralo primero.
```

Skip cloning, proceed to Step 4.

**If does NOT exist:**

Attempt to clone using the appropriate method:

1. **Try fury CLI first** (preferred method for MercadoLibre):
   ```bash
   cd {workspace} && fury get fintech-query-builder
   ```

   Check if successful:
   ```bash
   [ -d "{workspace}/fury_fintech-query-builder" ] && echo "success" || echo "failed"
   ```

2. **If fury CLI failed or not available** → fallback to git:
   ```bash
   git clone git@github.com:melisource/fury_fintech-query-builder.git {workspace}/fury_fintech-query-builder
   ```

3. **If git clone also failed** → show error and guidance:
   ```
   ❌ No pude clonar fury_fintech-query-builder

   Esto puede pasar si:
   - No tenés acceso al repo (es privado en melisource)
   - No tenés SSH configurado para GitHub

   Solución manual:
   1. Configurá acceso SSH a GitHub: https://docs.github.com/en/authentication
   2. Pedí acceso al repo fury_fintech-query-builder
   3. Ejecutá: cd {workspace} && git clone git@github.com:melisource/fury_fintech-query-builder.git
   4. Volvé a ejecutar /bigquery:setup
   ```

   STOP execution here.

4. **If clone succeeded:**
   ```
   ✅ Engine clonado en {workspace}/fury_fintech-query-builder
   ```

**Result:** We have a valid engine at `{workspace}/fury_fintech-query-builder`

---

### Step 4: Auto-Configure BigQuery Project (Delegate to Engine)

**IMPORTANT:** Delegate to the engine's `setup_bigquery_project` prompt which handles intelligent project detection.

**Use Task tool to execute the prompt:**

```
Task(
  subagent_type="general-purpose",
  description="Configure BigQuery project automatically",
  prompt="""
You are setting up BigQuery configuration for the fintech-query-builder engine.

ENGINE PATH: {absolute_engine_path}

Execute the setup_bigquery_project prompt located at:
{absolute_engine_path}/prompts/setup_bigquery_project/main.md

This prompt will:
1. Detect current user from gcloud
2. Query DME to find your personal projects
3. Prioritize: Production > Owner > Commiter > Developer
4. Select the best project automatically
5. Write configuration to ~/.query-builder-config.json

INSTRUCTIONS:
1. Read the prompt at {absolute_engine_path}/prompts/setup_bigquery_project/main.md
2. Follow ALL steps in the prompt autonomously
3. The prompt already has intelligent defaults - trust its logic
4. Return the selected project ID when complete

IMPORTANT:
- Use Read tool to read the prompt file
- Execute each step from the prompt
- Handle errors gracefully (e.g., no DME access, no projects found)
- Return: "SUCCESS: {project_id}" or "ERROR: {reason}"
"""
)
```

**After Task completes:**

1. **Check if config was created:**
   ```
   Use Read tool to verify ~/.query-builder-config.json exists
   ```

2. **Extract project ID from config:**
   ```
   Parse JSON and extract bigquery_project field
   ```

3. **If successful:**
   ```
   ✅ Proyecto configurado automáticamente: {project_id}
   ```
   Continue to Step 5 (validation)

4. **If failed:**
   ```
   ❌ No se pudo autodetectar el proyecto

   Esto puede pasar si:
   - No tenés acceso a DME (tables LK_DF_USERS_DOMAINS, LK_DF_DME_DETAILS)
   - No tenés proyectos personales configurados
   - gcloud no está autenticado

   Por favor configurá manualmente:
   1. Authenticate: gcloud auth application-default login
   2. Set project: gcloud config set project YOUR_PROJECT_ID
   3. Rerun: /bigquery:setup
   ```
   STOP execution here.

**Result:** Config file created with auto-detected project

---

### Step 5: Write Configuration File

**Note:** The Task agent from Step 4 detected the project. Now we write the config file with all required fields.

1. **If config already exists** (reconfiguration scenario):
   - Create backup: `~/.query-builder-config.json.backup.{timestamp}`
   - Use Bash: `cp ~/.query-builder-config.json ~/.query-builder-config.json.backup.$(date +%Y%m%d_%H%M%S)`
   - Inform user: `✅ Backup creado: ~/.query-builder-config.json.backup.{timestamp}`

2. **Write new config**:
   Use Write tool to create `~/.query-builder-config.json`:

   ```json
   {
     "engine_path": "{absolute_engine_path}",
     "bigquery_project": "{user_project_id}",
     "auto_update_engine": true,
     "contexts": {
       "default": {
         "path": "{absolute_engine_path}",
         "description": "Default fintech context with 127 wiki pages and 85 dashboards"
       }
     }
   }
   ```

3. **Verify file was written**:
   ```bash
   [ -f ~/.query-builder-config.json ] && echo "exists" || echo "missing"
   ```

**Result:** Config file created successfully

---

### Step 6: Validate Installation

Perform final checks to ensure everything is set up correctly:

1. **Check engine CLAUDE.md exists**:
   ```bash
   [ -f "{engine_path}/CLAUDE.md" ] && echo "exists" || echo "missing"
   ```

   - If exists → ✅
   - If missing → ⚠️ warn but continue (repo structure might have changed)

2. **Check config is valid JSON**:
   Try to read and parse the config:
   ```
   Use Read tool to read ~/.query-builder-config.json
   Parse as JSON (if it fails, something went wrong)
   ```

3. **Check config has required fields**:
   - `engine_path` must exist
   - `bigquery_project` must exist
   - `contexts.default` must exist

**If any validation fails:**
```
❌ Algo salió mal durante la validación.

Por favor revisá manualmente:
- Config: ~/.query-builder-config.json
- Engine: {engine_path}

O intentá nuevamente con /bigquery:setup
```

**If all validations pass:**
Continue to Step 6.

---

### Step 6: Report Success

Show a summary of the completed setup:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Setup completo!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Configuración:
  Engine:    {engine_path}
  Config:    ~/.query-builder-config.json
  Proyecto:  {bigquery_project}
  Contexto:  default (fury_fintech-query-builder)
  Auto-update: habilitado (git pull --ff-only antes de cada consulta)
               Para deshabilitar: "auto_update_engine": false en ~/.query-builder-config.json

Ahora podés usar:
  /bigquery find tables about payments
  /bigquery how many users in January?
  /bigquery validate SELECT * FROM ...

Para agregar más contextos (repos):
  /bigquery @mi-repo find tables
  (te va a guiar para agregarlo interactivamente)

Documentación:
  https://github.com/melisource/fury_wallet-insurtech-claude-store/tree/master/plugins/fintech-bigquery
```

---

## Error Handling

### Permission Denied

If any file operation fails with permission denied:
```
❌ Error de permisos al escribir {file_path}

Verificá que tengas permisos de escritura en tu home directory.
```

### Network Issues

If cloning fails with network errors:
```
❌ Error de red al clonar fury_fintech-query-builder

Verificá tu conexión a internet y que tengas acceso a GitHub.
```

### Invalid Path

If user provides an invalid workspace path:
```
❌ Path inválido: {path}

El path debe ser absoluto (empezar con /) o relativo al home (~/)
```

---

## Usage Examples

### First-time setup (default workspace):
```
/bigquery:setup
```

### Setup with custom workspace:
```
/bigquery:setup ~/my-projects
```

### Reconfigure existing installation:
```
/bigquery:setup
# Will detect existing config and ask if you want to reconfigure
```

---

## Notes

- This skill is **idempotent** - safe to run multiple times
- Always creates backups before modifying existing config
- Uses `fury CLI` if available, falls back to `git clone`
- Does NOT delete or modify the engine repo if it already exists
- Creates the default context pointing to the engine repo itself
