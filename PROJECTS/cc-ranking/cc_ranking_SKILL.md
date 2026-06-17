---
name: cc-ranking
description: Genera el dashboard de uso de Claude Code para cualquier campana de MeLi. Corre la query BQ directo, embebe los datos en el HTML y sube a Grid. Activar cuando el usuario diga "armame el CC Ranking para la campana de X" o "generá el dashboard de Claude Code para [manager]".
version: "1.0.0"
author: joanovoa
---

# CC Ranking — Dashboard Claude Code Usage

## Qué hace este skill

Genera un dashboard HTML con métricas de uso de Claude Code para cualquier campana de MeLi y lo publica en Grid.

**Flujo:**
```
BQ (query directa) → JSON embebido en HTML → Grid doc nuevo
```

Sin SBOX, sin Verdi Flow, sin Apps Script. Todo en un solo comando desde Claude Code.

---

## Prerequisitos

- VPN MeLi activa
- `bq` CLI autenticado (`gcloud auth login`)
- `fury` CLI (`fury get-token`)
- Python 3

---

## Instrucciones de ejecución

Cuando el usuario invoque este skill:

### Paso 1 — Obtener el manager LDAP

Si el usuario no lo especificó, preguntarle:
> "¿Cuál es el LDAP del manager raíz de la campana? (ej: `nrapisardi`)"

También pedirle su email MeLi para la notificación Slack final.

### Paso 2 — Correr la query BQ

Ejecutar con `bq query`:

```bash
cd "C:/Users/nrapisardi/CLAUDE TOOLS/TOOLS/google-cloud-sdk/bin" && ./bq query --project_id=meli-bi-data --use_legacy_sql=false --format=json --max_rows=10000 \
'WITH RECURSIVE campana AS (
  SELECT LOWER(USERNAME) AS USERNAME, FULL_NAME, TITLE_CLASSIFICATION AS SENIORITY_LEVEL
  FROM `meli-bi-data.WHOWNER.LK_MELI_PEOPLE`
  WHERE LOWER(MANAGER_USERNAME) = '"'"'__MANAGER_LDAP__'"'"' AND STATUS = '"'"'Active'"'"'
  UNION ALL
  SELECT LOWER(p.USERNAME), p.FULL_NAME, p.TITLE_CLASSIFICATION
  FROM `meli-bi-data.WHOWNER.LK_MELI_PEOPLE` p
  JOIN campana c ON LOWER(p.MANAGER_USERNAME) = c.USERNAME
  WHERE p.STATUS = '"'"'Active'"'"'
),
campana_full AS (
  SELECT DISTINCT USERNAME, FULL_NAME, SENIORITY_LEVEL FROM campana
  UNION ALL
  SELECT '"'"'__MANAGER_LDAP__'"'"', (SELECT FULL_NAME FROM `meli-bi-data.WHOWNER.LK_MELI_PEOPLE` WHERE LOWER(USERNAME) = '"'"'__MANAGER_LDAP__'"'"' LIMIT 1), '"'"'Manager'"'"'
),
date_range AS (
  SELECT FORMAT_DATE("%Y-%m-%d", d) AS DT
  FROM UNNEST(GENERATE_DATE_ARRAY(
    DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 1 MONTH),
    CURRENT_DATE() - 1
  )) AS d
),
base AS (
  SELECT c.USERNAME, c.FULL_NAME, c.SENIORITY_LEVEL, dr.DT
  FROM campana_full c CROSS JOIN date_range dr
),
metrics AS (
  SELECT FORMAT_DATETIME("%Y-%m-%d", INFORMATION_DATE) AS DT, LOWER(USERNAME) AS USERNAME,
    SUM(CORE_METRICS_LINES_OF_CODE_ADDED) AS LA, SUM(CORE_METRICS_LINES_OF_CODE_REMOVED) AS LR,
    SUM(CORE_METRICS_NUM_SESSIONS) AS SESSIONS, SUM(CORE_METRICS_COMMITS_BY_CLAUDE_CODE) AS COMMITS,
    SUM(TOOL_ACTIONS_EDIT_TOOL_ACCEPTED) AS EDITS, SUM(TOOL_ACTIONS_WRITE_TOOL_ACCEPTED) AS WRITES,
    STRING_AGG(DISTINCT TERMINAL_TYPE ORDER BY TERMINAL_TYPE) AS TERMINALS
  FROM `meli-bi-data.WHOWNER.BT_GENPROD_CLAUDE_CODE_USAGE_REPORT_METRICS`
  WHERE LOWER(USERNAME) IN (SELECT USERNAME FROM campana_full)
    AND INFORMATION_DATE >= DATETIME(DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 1 MONTH))
  GROUP BY 1, 2
),
cost_data AS (
  SELECT FORMAT_DATETIME("%Y-%m-%d", INFORMATION_DATE) AS DT, LOWER(USERNAME) AS USERNAME,
    SUM(MODEL_BREAKDOWN_ESTIMATED_COST_AMOUNT) / 100.0 AS COST_USD,
    SUM(MODEL_BREAKDOWN_TOKENS_INPUT) AS TOKENS_INPUT,
    SUM(MODEL_BREAKDOWN_TOKENS_OUTPUT) AS TOKENS_OUTPUT,
    SUM(COALESCE(MODEL_BREAKDOWN_TOKENS_CACHE_READ,0)+COALESCE(MODEL_BREAKDOWN_TOKENS_CACHE_CREATION,0)) AS TOKENS_CACHE,
    STRING_AGG(DISTINCT MODEL_BREAKDOWN_MODEL ORDER BY MODEL_BREAKDOWN_MODEL) AS MODELS
  FROM `meli-bi-data.WHOWNER.BT_GENPROD_CLAUDE_CODE_USAGE_REPORT_MODELS`
  WHERE LOWER(USERNAME) IN (SELECT USERNAME FROM campana_full)
    AND INFORMATION_DATE >= DATETIME(DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 1 MONTH))
  GROUP BY 1, 2
),
cap_ranked AS (
  SELECT LOWER(USERNAME) AS USERNAME, CAP_APPLIED, ACCUMULATED_COST_MTD AS COST_MTD, CAP_CONSUMPTION_PERC AS CAP_PCT,
    ROW_NUMBER() OVER (PARTITION BY LOWER(USERNAME) ORDER BY REF_DATE_DT DESC, CAP_APPLIED DESC) AS rn
  FROM `meli-bi-data.WHOWNER.BT_GENPROD_CODE_ASSISTANTS_CAP_ALARMS`
  WHERE LOWER(USERNAME) IN (SELECT USERNAME FROM campana_full)
    AND EXTRACT(MONTH FROM REF_DATE_DT) = EXTRACT(MONTH FROM CURRENT_DATE())
    AND EXTRACT(YEAR FROM REF_DATE_DT) = EXTRACT(YEAR FROM CURRENT_DATE())
),
cap AS (SELECT USERNAME, CAP_APPLIED, COST_MTD, CAP_PCT FROM cap_ranked WHERE rn = 1),
combined AS (
  SELECT b.DT, b.USERNAME, b.FULL_NAME, b.SENIORITY_LEVEL,
    COALESCE(co.COST_USD,0) AS COST_USD,
    COALESCE(m.LA,0) AS LA, COALESCE(m.LR,0) AS LR,
    COALESCE(m.SESSIONS,0) AS SESSIONS, COALESCE(m.COMMITS,0) AS COMMITS,
    COALESCE(m.EDITS,0) AS EDITS, COALESCE(m.WRITES,0) AS WRITES,
    COALESCE(co.TOKENS_INPUT,0) AS TOKENS_INPUT, COALESCE(co.TOKENS_OUTPUT,0) AS TOKENS_OUTPUT,
    COALESCE(co.TOKENS_CACHE,0) AS TOKENS_CACHE, m.TERMINALS, co.MODELS,
    cap.CAP_APPLIED, cap.COST_MTD, cap.CAP_PCT,
    ROW_NUMBER() OVER (PARTITION BY b.USERNAME ORDER BY b.DT) AS user_rn,
    (m.USERNAME IS NOT NULL OR co.USERNAME IS NOT NULL) AS has_activity
  FROM base b
  LEFT JOIN metrics m ON b.DT=m.DT AND b.USERNAME=m.USERNAME
  LEFT JOIN cost_data co ON b.DT=co.DT AND b.USERNAME=co.USERNAME
  LEFT JOIN cap ON b.USERNAME=cap.USERNAME
)
SELECT DT, USERNAME, FULL_NAME, SENIORITY_LEVEL, COST_USD,
  LA, LR, SESSIONS, COMMITS, EDITS, WRITES,
  TOKENS_INPUT, TOKENS_OUTPUT, TOKENS_CACHE, TERMINALS, MODELS, CAP_APPLIED, COST_MTD, CAP_PCT
FROM combined WHERE has_activity OR user_rn = 1
ORDER BY USERNAME, DT' > /tmp/cc_ranking_data.json
```

Reemplazar `__MANAGER_LDAP__` con el LDAP real. Si el BQ devuelve error de quota, reintentar hasta 3 veces con `sleep 60`.

### Paso 3 — Descargar el template HTML

El template base está en Grid. Descargarlo con:

```bash
TIGER_TOKEN=$(fury get-token 2>/dev/null | tail -1)
curl -s "https://grid.melioffice.com/d/01KNPQ8E2MKDRTTWY7BAZ63RW1?dl=1" \
  -H "X-Tiger-Token: $TIGER_TOKEN" \
  -o /tmp/cc_ranking_template.html
```

### Paso 4 — Embeber los datos en el HTML

```python
import json, re

TMP = r'C:\Users\nrapisardi\AppData\Local\Temp'

with open(f'{TMP}\\cc_ranking_data.json') as f:
    rows = json.load(f)

with open(f'{TMP}\\cc_ranking_template.html', encoding='utf-8') as f:
    html = f.read()

html = re.sub(
    r'const __csvRows = .*?;',
    f'const __csvRows = {json.dumps(rows, ensure_ascii=False)};',
    html, flags=re.DOTALL
)

with open(f'{TMP}\\cc_ranking_output.html', 'w', encoding='utf-8') as f:
    f.write(html)

print(f"HTML generado: {len(rows)} rows, {len(set(r['USERNAME'] for r in rows))} usuarios")
```

### Paso 5 — Subir a Grid como nuevo doc

```bash
TIGER_TOKEN=$(fury get-token 2>/dev/null | tail -1)
MANAGER="__MANAGER_LDAP__"
DATE=$(date +%Y-%m-%d)

RESULT=$(curl -s -X POST "https://grid.melioffice.com/api/v1/documents" \
  -H "X-Tiger-Token: $TIGER_TOKEN" \
  -F "file=@/tmp/cc_ranking_output.html" \
  --form-string "title=CC Ranking — campana $MANAGER ($DATE)" \
  -F "visibility=private")

VIEW_URL=$(echo "$RESULT" | python -c "import sys,json; print(json.load(sys.stdin).get('view_url','ERROR'))")
echo "Grid doc: $VIEW_URL"
```

### Paso 6 — Confirmar al usuario

Mostrar:
```
✔ CC Ranking generado para la campana de __MANAGER_LDAP__
👥 N usuarios · M rows
🔗 [Ver dashboard](__VIEW_URL__)

Para actualizar los datos: volvé a correr este skill con el mismo manager.
Para compartir: el doc está en modo private, podés cambiarlo desde Grid o compartirlo con /publish-html share.
```

---

## Notas importantes

- **Quota BQ**: si falla con "Quota exceeded", esperar 60s y reintentar (máx 3 veces)
- **Datos embebidos**: la sustitución busca `const __csvRows = ` — no modificar esa línea en el template
- **Visibility**: el doc se crea como `private` por defecto — el usuario puede compartirlo después
- **Actualización**: correr el skill de nuevo sobre el mismo `doc_id` si quiere versionar en vez de crear uno nuevo (pasar el `view_url` anterior como contexto)
- **Windows gotchas**: usar `python` (no `python3`), y para paths en Python usar `C:\Users\nrapisardi\AppData\Local\Temp\` en vez de `/tmp/`
