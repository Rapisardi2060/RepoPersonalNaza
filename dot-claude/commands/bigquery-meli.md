---
name: bigquery-meli
description: Given validated tables and columns (from data-catalog), generate safe, cost-aware BigQuery SQL queries, request user approval, and optionally execute them using the billing project specified
args: Natural language question about BigQuery data. Optionally prefix with "project:<project_id>" to set billing project (e.g., "project:my-analytics Get revenue data")
version: 1.10.0
---

# BigQuery Meli

Skill that receives validated table names and schemas (as provided by the data-catalog skill), generates safe and efficient BigQuery SQL, interacts with the user for parameters and approval, and can execute queries under an explicit billing project.

**Critical constraint**: This Skill MUST only accept table names and column lists that were validated by the `data-catalog` skill. Do not attempt to discover metadata internally (INFORMATION_SCHEMA is forbidden). If metadata is missing, invoke `data-catalog` instead.

**Default Billing Project**: meli-bi-data (override ONLY if user specifies `project:<project_id>` or confirms a different billing project interactively)

---

## Core Purpose

Given:
- One or more validated table names (e.g., BT_MP_PAY_PAYMENTS)
- The corresponding schema/column list (as returned by data-catalog)
- A clear analytical intent (e.g., "total GMV per day")

Produce:
- Safe, parameterized SQL using `meli-bi-data.WHOWNER.<table_name>`
- A small preview/validation query
- Execution guidance and cost warnings
- Interactive confirmation before any execution
- Optional execution with `bq` CLI in the selected billing project (only after user approval)

---

## Principles (short)

- Do not execute without explicit user approval.
- Always show WHOWNER access paths before SQL.
- Never use INFORMATION_SCHEMA for metadata.
- Prefer minimal scanning: project only needed columns and use partitions/filters when present.
- If BT_ tables are involved, require a date partition filter (interactive selection).
- If any needed input (tables, columns, partition column) is missing, ask concise clarifying questions.

---

## Minimal Operating Flow

1. **Verify prerequisites**: Check that you have validated table names AND complete schemas from data-catalog.
   - If missing: STOP and invoke `data-catalog` skill first (complete all 5 steps).
   - Do NOT attempt to query tables without validated schemas.
2. Confirm inputs: tables, columns, intent, optional billing project.
3. Map intent to query pattern and generate parameterized SQL.
4. Auto-validate: no SELECT *, partition filter for BT_ tables, LIMIT, join keys present for joins.
5. Present SQL + validation summary; ask user to Approve / Modify / Cancel.
6. If Approve: optionally run dry-run and then execute using `bq query --project_id="<billing_project>"`.
7. Present results in a readable format.

---

## Input Requirements (must be provided or resolved via data-catalog)

- `tables`: list of table names (catalog artifact_name)
- `schemas`: mapping of table_name -> list of columns (name, type, optional: partition_column)
- `intent`: user natural language intent (aggregations, time-series, preview, join, top-N, etc.)
- Optional: `billing_project` (if omitted, use session billing project or default `meli-bi-data`)

---

## BT_ Table Rule (MANDATORY)

- If any table name starts with `BT_`, the SQL MUST include a partition/date filter.
- If the partition column is not provided in the schema, request it from data-catalog.
- Interaction options for date selection: Last Day, Current Month, Last 30 Days (recommended), Custom Range.

---

## SQL Generation Guidelines

- Use fully qualified WHOWNER path: `meli-bi-data.WHOWNER.<table_name>`
- Project only the needed columns
- Use partition filters first in WHERE
- Use LIMIT for previews (default 100)
- For joins, require explicit join keys; if missing, ask the user or data-catalog
- Include a short comment header with intent and cost notes
- **TIMEZONE: All tables use UTC-4 by default.** When filtering by dates/times, adjust user's local time to UTC-4 or use explicit timezone conversions

Example template:

```sql
-- Intent: [intent summary]
-- Tables: [list]
-- Generated at: [timestamp]

SELECT
  [columns]
FROM `meli-bi-data.WHOWNER.[table_name]`
WHERE [partition_filter_if_BT_]
[GROUP BY ...]
ORDER BY ...
LIMIT @limit;
```

---

## Validation Checklist (applied automatically)

- [ ] WHOWNER path used
- [ ] No SELECT *
- [ ] LIMIT present when needed
- [ ] BT_ tables have partition/date filter
- [ ] Join keys provided for multi-table joins
- [ ] Columns used exist in provided schema

If any check fails, either auto-fix (e.g., replace SELECT *) or ask a single concise clarifying question.

---

## Interactive Steps & Tools

- Use `AskUserQuestion` for:
  - Date range selection for BT_ tables
  - Query execution approval (Approve / Modify / Cancel)
- If user requests modifications, accept one modification instruction and re-generate (repeat validation and approval).

---

## Execution (optional, requires approval)

When user approves execution, run via `bq` CLI using the confirmed billing project:

```bash
bq query \
  --use_legacy_sql=false \
  --format=json \
  --max_rows=1000 \
  --project_id="${BILLING_PROJECT_ID}" \
  --label=origin:bigquery-meli \
  "$(cat <<'EOF'
[GENERATED_SQL]
EOF
)"
```

- Include dry-run option if user requests cost estimate.
- Always preserve table references to `meli-bi-data.WHOWNER.*` regardless of billing project.

---

## Result Presentation

- If rows <= 20: show Markdown table.
- If rows > 20: show top 20 rows and offer CSV/JSON download option.
- Present summary: rows returned, execution time, bytes processed (if available), approximate cost.

---

## Error Handling

- Missing schema/table info -> invoke data-catalog and retry.
- Missing partition on BT_ -> interactive date prompt (must select).
- Access Denied -> inform user and suggest contacting data owner.
- Query timeout / Too many bytes -> suggest narrower date range or dry-run.

---

## Example Interaction (end-to-end)

User supplies:
- tables: ["BT_MP_PAY_PAYMENTS"]
- schemas: { "BT_MP_PAY_PAYMENTS": ["payment_id","order_id","amount","payment_date","status"] }
- intent: "total GMV per day for the last 30 days"
- billing_project: omitted

Flow:
1. Detect BT_ -> require date selection -> user selects Last 30 Days
2. Generate preview and aggregation queries (preview LIMIT 10; aggregation SUM(amount) grouped by DATE(payment_date))
3. Present queries and validation summary -> user approves
4. Execute with bq query --project_id="meli-bi-data" -> return formatted results

---

## Examples & Templates

- Preview, top-N, time-series, aggregation-with-join templates included (kept concise)

---

## Security & Governance Notes

- Do not attempt to discover metadata via INFORMATION_SCHEMA
- All metadata MUST come from data-catalog
- Label all executions with `origin:bigquery-meli` for auditability

---

Version: 1.10.0
Last updated: 2026-02-01
