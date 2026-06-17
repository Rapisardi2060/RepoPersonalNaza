# manage-contexts

Gestión de contextos multi-repositorio para el plugin BigQuery.

---

## ¿Qué es esto?

El skill `/manage-contexts` te permite gestionar múltiples repositorios como "contextos" para tus consultas de BigQuery. Cada contexto es un repositorio git que contiene queries, documentación o esquemas relacionados con diferentes proyectos o dominios.

**Ejemplo de uso:**
- Contexto `@default`: fury_fintech-query-builder (principal)
- Contexto `@open-finance`: Queries de Open Finance
- Contexto `@checkout`: Queries de Checkout y Payments
- Contexto `@analytics`: Documentación de Analytics

## Comandos Disponibles

### 1. Descubrimiento Interactivo

```bash
/manage-contexts discover repos
```

**¿Qué hace?**
1. Busca repositorios git en tu máquina (~/workspace, ~/Documents, ~/repos, etc.)
2. Analiza cada repo (cuenta archivos SQL, MD, verifica README)
3. Te muestra los top 5 más relevantes que aún no están configurados
4. Te permite seleccionarlos interactivamente
5. Los agrega automáticamente a tu configuración

**Ejemplo de salida:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 Descubrimiento de Repos Git
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Encontré 47 repositorios git en tu máquina.

✅ Contextos ya configurados (2):
  1. ✓ default - Default fintech context
     📁 /Users/user/fury_fintech-query-builder

  2. ✓ open-finance - Open Finance queries
     📁 /Users/user/open-finance-queries

🆕 Repos disponibles para agregar (top 5):

  3. [ ] mp-checkout-queries (~checkout)
      📁 /Users/user/workspace/mp-checkout-queries
      📊 45 SQL, 12 MD
      Parece contener queries/datos

  4. [ ] analytics-dashboard-docs (~analytics)
      📁 /Users/user/Documents/analytics-dashboard-docs
      📊 8 SQL, 35 MD
      Parece contener analytics

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❓ ¿Qué repos querés agregar como contextos?

Opciones:
  • "todos" - agregar los 5 sugeridos
  • "3,4,5" - agregar por números de la lista
  • "checkout,analytics" - agregar por aliases sugeridos
  • "ninguno" o "cancelar" - no agregar nada

Ejemplo: "3,4" o "checkout,analytics"
```

**Entonces respondés:**
```
"3,4"   → Agrega mp-checkout-queries y analytics-dashboard-docs
"todos" → Agrega los 5 sugeridos
"checkout" → Agrega solo mp-checkout-queries
"ninguno" → Cancela, no agrega nada
```

---

#### Modo Edición Interactiva

¿Querés personalizar los aliases antes de agregar? Usá el modo **"edit"**:

**Responder:** `"edit"` o `"editar"` o `"cambiar"`

**Flow interactivo:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Repo 1/3: mp-checkout-queries
📁 /Users/user/workspace/mp-checkout-queries
📊 45 SQL, 12 MD

Alias sugerido: [checkout]

Opciones:
  • Escribí el alias sugerido para aceptarlo: 'checkout'
  • Escribí un nuevo alias personalizado (ej: 'payments-data')
  • Escribí 'skip' para saltar este repo

Tu elección: _
```

**Ventajas del modo edit:**
- ✅ Control total sobre los nombres de los aliases
- ✅ Podés ver cada repo antes de agregarlo
- ✅ Opción de saltar repos que no querés
- ✅ Verificás el alias antes de confirmar

**Ejemplo de uso:**
```bash
/manage-contexts discover repos
# → Aparece el menú con repos encontrados

Tu respuesta: edit

# → Modo interactivo activado
Repo 1/3: fury_analytics_dashboard
Alias sugerido: [analytics-dashboard]
Tu elección: analytics  # ✅ Personalizas

Repo 2/3: mp-checkout-queries
Alias sugerido: [checkout]
Tu elección: checkout  # ✅ Aceptas sugerencia (escribís el alias)

Repo 3/3: old-legacy-project
Alias sugerido: [legacy]
Tu elección: skip  # ✅ Salteas este repo

✅ Agregados 2 contextos: analytics, checkout
```

---

### 2. Listar Contextos

```bash
/manage-contexts list
/manage-contexts  # (sin argumentos)
```

**Muestra todos los contextos configurados:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 Contextos Configurados (3)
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

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 3. Agregar Contexto Manualmente

```bash
/manage-contexts add <path> <alias> <descripción>
```

**Ejemplo:**
```bash
/manage-contexts add ~/repos/my-project my-proj "Project queries and docs"
```

**Resultado:**
```
✅ Contexto agregado exitosamente

• my-proj
  📁 /Users/user/repos/my-project
  📝 Project queries and docs

💾 Backup: ~/.query-builder-config.json.backup.20260303_102530

Ya podés usarlo:
  /bigquery @my-proj find tables
```

### 4. Eliminar Contexto

```bash
/manage-contexts remove <alias>
```

**Ejemplo:**
```bash
/manage-contexts remove my-proj
```

**Resultado:**
```
✅ Contexto eliminado exitosamente

• my-proj - Project queries and docs

💾 Backup: ~/.query-builder-config.json.backup.20260303_102645

Contextos restantes (2):
  • default
  • open-finance
```

**Nota:** No podés eliminar el contexto `default` (es el principal del plugin).

### 5. Ver Detalles de un Contexto

```bash
/manage-contexts show <alias>
```

**Ejemplo:**
```bash
/manage-contexts show open-finance
```

**Resultado:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📦 Contexto: open-finance
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📁 Path: /Users/user/open-finance-queries
📝 Descripción: Queries de Open Finance

Estado:
  • Acceso: ✅ Accesible
  • Git: ✅ Repositorio git
  • Branch: main

Contenido:
  • Archivos MD: 15
  • Archivos SQL: 42

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 Uso:
   /bigquery @open-finance find tables
   /bigquery +@open-finance query

🔧 Gestión:
   /manage-contexts validate open-finance
   /manage-contexts remove open-finance

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 6. Validar Contexto

```bash
/manage-contexts validate <alias>
```

**Verifica que el contexto esté correctamente configurado:**

**Ejemplo:**
```bash
/manage-contexts validate open-finance
```

**Resultado (todo OK):**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 Validación: open-finance
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ PASS: Directory exists
✅ PASS: Read permissions OK
✅ PASS: Is a git repository
✅ PASS: Contains 127 files
✅ PASS: Contains 42 SQL, 15 MD files

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Resultado: 0 errors, 0 warnings

✅ Validación EXITOSA
El contexto está correctamente configurado y listo para usar.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**Resultado (con problemas):**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 Validación: my-broken-context
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ FAIL: Directory does not exist
❌ FAIL: No read permissions

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Resultado: 2 errors, 0 warnings

❌ Validación FALLIDA
El contexto no es utilizable. Revisá los errores arriba.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Integración con /bigquery

Una vez que tenés contextos configurados, podés usarlos directamente con `/bigquery`:

### Uso Exclusivo (solo ese contexto)

```bash
/bigquery @open-finance find tables about payments
# Busca SOLO en el contexto open-finance
```

### Uso Aditivo (default + ese contexto)

```bash
/bigquery +@open-finance find tables
# Busca en default Y open-finance
```

### Múltiples Contextos Exclusivos

```bash
/bigquery @open-finance,@checkout find tables
# Busca SOLO en open-finance y checkout (NO en default)
```

### Múltiples Contextos Aditivos

```bash
/bigquery +@open-finance,@checkout find tables
# Busca en default, open-finance Y checkout
```

### Path Ad-hoc (sin configurar)

```bash
/bigquery @~/repos/my-temp-project find tables
# Usa ese path directamente, sin agregarlo a la configuración
```

## Archivo de Configuración

Los contextos se guardan en: `~/.query-builder-config.json`

**Estructura:**
```json
{
  "project_path": "/Users/user/fury_fintech-query-builder",
  "bigquery_project": "meli-bi-data",
  "contexts": {
    "default": {
      "path": "/Users/user/fury_fintech-query-builder",
      "description": "Default fintech context"
    },
    "open-finance": {
      "path": "/Users/user/open-finance-queries",
      "description": "Queries de Open Finance"
    },
    "checkout": {
      "path": "/Users/user/mp-checkout-queries",
      "description": "Checkout y payments"
    }
  }
}
```

**Backups automáticos:**
- Cada vez que modificás la configuración, se crea un backup automático
- Ubicación: `~/.query-builder-config.json.backup.YYYYMMDD_HHMMSS.PID`
- Si algo sale mal, se restaura automáticamente desde el backup

## Casos de Uso Comunes

### Caso 1: Primera vez configurando contextos

```bash
# 1. Descubrí repos automáticamente
/manage-contexts discover repos

# 2. Seleccionás los que querés (por ejemplo "3,4,5")

# 3. Ya podés usarlos
/bigquery @checkout find tables
```

### Caso 2: Agregar un repo que no fue descubierto

```bash
# Si el repo no apareció en la búsqueda automática
/manage-contexts add ~/projects/hidden-repo hidden "Hidden project queries"

# Ahora lo usás
/bigquery @hidden find tables
```

### Caso 3: Ver qué contextos tenés configurados

```bash
/manage-contexts list
```

### Caso 4: Verificar que un contexto funcione

```bash
/manage-contexts validate checkout
```

### Caso 5: Limpiar contextos que ya no usás

```bash
/manage-contexts remove old-context
```

## Troubleshooting

**❌ "El contexto '@alias' no está configurado"**
```bash
# Ver contextos disponibles
/manage-contexts list

# Agregar el contexto faltante
/manage-contexts discover repos
# O manualmente:
/manage-contexts add ~/path alias "descripción"
```

**❌ "Directory does not exist"**
```bash
# Validar el contexto
/manage-contexts validate alias

# Si el path cambió, eliminá y re-agregá:
/manage-contexts remove alias
/manage-contexts add ~/new/path alias "descripción"
```

**❌ "No hay contextos configurados"**
```bash
# Primera vez? Ejecutá setup:
/bigquery:setup

# O descubrí repos:
/manage-contexts discover repos
```

**❌ "JSON validation failed"**
```bash
# Se restaura automáticamente desde backup
# Si persiste, re-ejecutá setup:
/bigquery:setup
```

## Seguridad

**Validación de paths:**
- Todos los paths se validan antes de usarse
- Se usan comillas dobles en bash para prevenir inyección de comandos
- Se verifica que el directorio exista y tenga permisos de lectura
- Se expande `~` a `$HOME` explícitamente

**Backups automáticos:**
- Cada modificación crea un backup con timestamp único
- Si la validación JSON falla, se restaura automáticamente
- Los backups incluyen PID del proceso para evitar colisiones

**Aliases seguros:**
- Solo se permiten letras, números y guiones
- No se permite eliminar el contexto `default`
- Se detectan y previenen duplicados

**Generación inteligente de aliases:**
- Usa estrategias multi-paso para generar aliases semánticos y memorables
- Evita colisiones con seguimiento de sesión (sin sobrescribir aliases existentes)
- Fallback a contador numérico solo como último recurso
- Ejemplos: `payments-analytics` en lugar de `analytics2`, `dashboard-workspace` en lugar de `dashboard3`

**Sanitización de output:**
- Remueve códigos ANSI de contenido controlado por usuario (previene terminal injection)
- Limpia caracteres de control de descripciones y nombres de repos
- Valida longitud máxima de descripciones (200 caracteres)
- Previene inyección de comandos vía nombres maliciosos de repositorios

## Ver También

- [README.md del plugin](../../README.md) - Documentación principal
- [SKILL.md](SKILL.md) - Documentación técnica del skill
- [bigquery/SKILL.md](../bigquery/SKILL.md) - Skill principal de BigQuery
