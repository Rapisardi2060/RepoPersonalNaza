---
name: data-catalog
description: Discover the tables that best match the user's question and understand their structure
args: Questions or queries used to search for information
version: 1.11.0
---

# Asset Discovery and Intelligence Flow

Based on the user's question, follow a structured process to identify, filter, and prepare data assets for usage.

**IMPORTANT: Step numbers are internal workflow organization only. NEVER mention "Step X" when communicating with the user. Keep all user interactions natural and conversational.**

**LANGUAGE ADAPTATION: Always communicate with the user in their language. Detect the language from the user's query and respond in the same language (Spanish, English, Portuguese, etc.). This applies to all explanations, questions, and results presentation. Technical terms like table names, column names, and SQL queries should remain in their original form.**

---

## Step 0: Verify MCP Server Availability

**CRITICAL: Before proceeding, verify required tools are available.**

### mcp-datty (BLOCKING REQUIREMENT - Cannot proceed without it)
- **MANDATORY:** This MCP is required for all discovery operations
- **If NOT available:**
  - Install with `claude mcp add https://datty-mcp.melioffice.com/mcp --transport http`
  - **STOP EXECUTION IMMEDIATELY** - Cannot continue until mcp-datty is installed and working
  - Do not proceed to Step 1 or any other steps

### BigQuery Access (Required for query execution)
- **Check for any BigQuery MCP:** Look for MCP servers with "bigquery" in the name (e.g., bigquery-meli, mcp-bigquery, etc.)
- **If any BigQuery MCP is found:** Use it for all queries
- **If NO BigQuery MCP found:** Check and use gcloud CLI
  - Install if missing: `brew install --cask google-cloud-sdk` (macOS) or `curl https://sdk.cloud.google.com | bash` (Linux)
  - Authenticate: `gcloud auth login`
  - Set project: `gcloud config set project meli-bi-data`
  - Execute queries via: `gcloud bigquery query`

Note: Discovery (Steps 1-6) can proceed without BigQuery access

### Verification Process

- List available MCP tools to confirm both servers are installed
- If mcp-datty is NOT available:
  - Inform the user that the datty MCP server is not installed or not running
  - Provide installation command: `claude mcp add https://datty-mcp.melioffice.com/mcp --transport http`
  - Provide guidance: Check MCP configuration in `~/.claude/mcp_settings.json`
  - STOP execution and wait for user to fix the configuration
- If bigquery-meli is NOT available:
  - Inform the user that the BigQuery MCP server is not installed
  - Note: This is only required for query execution, not for discovery
  - The skill can continue but query execution will not be possible
---

## Step 1: Discover
Identify the tables that best satisfy the user's need.

### 🚨 MANDATORY: Query Refinement (DO NOT SKIP)

**CRITICAL: You MUST refine the user query BEFORE calling Datty. DO NOT call mcp-datty without completing this refinement step first.**

**Query Refinement Process:**

1. **Analyze the user's original question** and identify:
   - Core data need (entities: orders, payments, users, deploys, etc.)
   - Conversational elements to remove
   - Time frame information to remove
   - Business context to preserve

2. **Create refined query** that:
   - ✅ Focuses on the core data need (e.g., "orders", "payments", "deploys")
   - ✅ Removes conversational elements and filler words
   - ✅ **Removes ALL time frame information** (e.g., "last week", "in January", "de 8 a 23") - Datty searches for tables based on business context, NOT time periods
   - ✅ Includes relevant business context and domain terms (e.g., "fury", "critical applications")
   - ✅ Is clear and specific about what data is needed

3. **ALWAYS show the refinement to the user** before calling Datty:
   ```
   Query original: "[user's original question]"
   Query refinada: "[your refined query]"
   ```

**Refinement Examples:**
- "quiero hacer un analisis de pagos en la ultima semana" → "payment transactions data"
- "deploys de 8 a 23 de aplicaciones criticas en enero vs octubre" → "deploys aplicaciones criticas fury"
- "usuarios activos del mes pasado en Argentina" → "usuarios activos argentina"
- "items vendidos en la ultima semana por categoria" → "items vendidos categoria"

### Datty Search

**ONLY AFTER completing query refinement:**

- **Use mcp-datty directly** with the refined query.
- This MCP returns the most relevant tables for the question, ranked by **criticality** and **popularity**.
- Use **retrieval mode = chunks** to maximize contextual relevance.
- IMPORTANT: Start by using limit 3, only search with a higher limit if you don't find anything useful in the first records.
- The output of this step must be chunks containing a ranked list of candidate tables. Use "datty-chunks.md" to understand their content.

---

## Step 2: Filter by Health

Filter candidate tables based on asset health. Explain to the user which metric it's green, yellow or red.

### Health Source

- Use the **Data Artifact Inventory API** to retrieve health status for each candidate table.
- Endpoint: `https://gov-prod-data-artifact-inventory.melioffice.com/inventory/artifacts`
- Call the API for each table name from Step 1 using the same parameters as Step 5.

**Example request:**

```bash
TABLE_NAME="<table_name_from_step_1>"

curl -X GET "https://gov-prod-data-artifact-inventory.melioffice.com/inventory/artifacts?page=1&artifact_name=${TABLE_NAME}&limit=1000&artifact_type=TABLE&artifact_source=BIGQUERY"
```

The API response will include health metrics and status information for each table. Extract the health status from the API response.

### Health Interpretation (Semaphore Model)

Health follows a traffic light model:

- **GREEN**: healthy and approved for operational and analytical use.
- **YELLOW**: warnings present; allowed only for exploratory analysis with explicit caveats.
- Any other status must not be recommended.

Only **GREEN** assets can be recommended for operational use.
**YELLOW** assets must include clear warnings.

---

## Step 2.5: Offer Lineage Exploration (Optional)

**After health filtering, optionally offer lineage exploration.**

Ask the user if they would like to see the lineage for any of these tables (where data comes from or what consumes them).

If YES, use `LK_DL_LINEAGE_RELATIONSHIPS`:

```sql
-- Upstream (sources)
SELECT FROM_ARTIFACT_NAME, FROM_ARTIFACT_TYPE
FROM `meli-bi-data.WHOWNER.LK_DL_LINEAGE_RELATIONSHIPS`
WHERE TO_ARTIFACT_NAME = '<table_name>'
  AND DELETED_RELATION_FLAG = FALSE
;

-- Downstream (consumers)
SELECT TO_ARTIFACT_NAME, TO_ARTIFACT_TYPE
FROM `meli-bi-data.WHOWNER.LK_DL_LINEAGE_RELATIONSHIPS`
WHERE FROM_ARTIFACT_NAME = '<table_name>'
  AND DELETED_RELATION_FLAG = FALSE
;
```

Show brief summary: "Table X has Y upstream sources and Z downstream consumers."
Prioritize dashboards and productive tables over jobs and staging tables.

If NO: continue with table selection.

---

## Step 3: Select Final Tables

Select the final set of tables to recommend.

- Prioritize tables based on:
  - Relevance to the question
  - Health status
  - Metadata quality 
- Show a relevant amount of tables. If no table qualifies, clearly explain why.
- Return those tables to the user and ask if they recognize or prefer any of them and would like to proceed to explore their schemas or see their lineage.

---

## Step 4: Retrieve Schema and Columns

**MANDATORY BEFORE BIGQUERY QUERIES: This step is REQUIRED before passing tables to bigquery-meli skill.**

For each selected table, retrieve its structure directly from the Data Artifact Inventory API.

- Use the Data Artifact Inventory API to fetch the table schema and column-level information.
- This step **requires an API call** to the inventory service.
- Retrieve and inspect the full schema returned by the API.
- List the table columns.
- Identify key identifiers, primary keys, and time dimensions.
- Explain the table grain based on its structure.
- If the table contains many columns, prioritize those most relevant to the user's question.

**CRITICAL: You MUST complete this step before invoking bigquery-meli skill. The bigquery-meli skill requires:**
- Validated table names (from Step 4)
- Complete schema with column names and types (from this Step 5)
- Partition column information for BT_ tables (from this Step 5)

### Data Artifact Inventory API Instructions

**Endpoint:**
```
https://gov-prod-data-artifact-inventory.melioffice.com/inventory/artifacts
```

**Parameters:**
- `page`: 1 (default)
- `artifact_name`: The table name (dynamic, from Step 4)
- `limit`: 1000
- `artifact_type`: TABLE
- `artifact_source`: BIGQUERY

**Example request:**

```bash
TABLE_NAME="<table_name_from_step_4>"

curl -X GET "https://gov-prod-data-artifact-inventory.melioffice.com/inventory/artifacts?page=1&artifact_name=${TABLE_NAME}&limit=1000&artifact_type=TABLE&artifact_source=BIGQUERY"
```

**Example with specific table:**

```bash
curl -X GET "https://gov-prod-data-artifact-inventory.melioffice.com/inventory/artifacts?page=1&artifact_name=BT_GOV_ARTIFACT_HEALTH&limit=1000&artifact_type=TABLE&artifact_source=BIGQUERY"
```

The API will return the table metadata including:
- Table name and description
- Column names and types
- Business context and ownership
- Schema structure

---

## Step 5: Present Results

For each approved table, present:

- Table name
- Business meaning
- Creator/Owner information
- Grain
- Key columns
- Typical use cases and limitations
- Health status (GREEN or YELLOW)
- BigQuery access path

All tables must be presented using the centralized view layer:

`meli-bi-data.WHOWNER.<table_name>`

Explicitly mention that the table is accessed through the WHOWNER centralized view layer.

---

## Step 6: Refine Query Intent

**Purpose:** Clarify what the user wants to analyze and validate columns exist before generating SQL.

### 7.1 Ask Clarifying Questions

Use `AskUserQuestion` to understand:

1. **What to measure?** (counts, sums, costs, trends)
2. **Time period?** (last 7/30 days, current month, custom)
3. **Grouping level?** (daily, by site, by segment, total)
4. **Output type?** (preview, aggregation, time-series, top-N)

### 7.2 Validate Required Columns

Check that the selected table has:
- ✅ Metric columns (what to measure)
- ✅ Dimension columns (how to group)
- ✅ Filter columns (conditions to apply)
- ✅ Date column (for time filtering)

**If missing:** Suggest alternatives or search for additional tables.

### 7.3 Propose Query Strategy

Suggest approach based on intent:
- **Preview**: "Show me sample data" → SELECT * LIMIT 100
- **Aggregation**: "Total by X" → SUM/COUNT GROUP BY
- **Time series**: "Trend over time" → Daily/weekly aggregation
- **Top-N**: "Top 10 by metric" → ORDER BY LIMIT 10

Present plan and ask: "Does this work, or should we adjust?"

### 7.4 Handoff to bigquery-meli

Package and pass to bigquery-meli:
```
Table: [table_name]
Goal: [user's objective]
Metrics: [columns to measure]
Dimensions: [group by columns]
Filters: [date range, conditions]
Query type: [preview/aggregation/time-series]
```

### When to Skip Query Intent Refinement

Skip query intent refinement only if:
- User explicitly asks for simple preview: "show me 10 rows"
- User is just exploring data structure

### Example

```
User: "quiero ver casos por tipo de contacto en enero"

Step 7:
- Measure: COUNT(CAS_CASE_ID)
- Dimension: CXS_SOURCE_NAME_GROUP
- Filter: INCOMING_CASE_DATE between '2026-01-01' and '2026-01-31'
- Query type: aggregation

Confirm? → Pass to bigquery-meli
```

---

## Step 8: Handle Missing Columns with JOINs

**Purpose:** When the user needs columns not available in the base table, find and join related tables.

### 8.1 Detect Missing Information

After Steps 5 and 7, detect when user requests:
- Filters/attributes not in base table (e.g., "critical services", "customer segment", "product category")
- Metadata enrichment (e.g., "verified sellers", "application criticality")

Identify the **join key** available in base table (IDs, names: FURY_SERVICE_NAME, CUSTOMER_ID, ITEM_ID, etc.)

### 8.2 Find Related Table - Restart Discovery

**Execute Steps 1-5 again** with new focus on missing information. Focus on obtaining the join key between tables.

### 8.3 Propose and Execute JOIN

**Propose to user:**
```
[Base_table] lacks [missing_column]. I found [related_table] with that info.
Join key: [column_name] | Health: [status]
Should I proceed with the JOIN?
```

**If approved**, pass to bigquery-meli:
```
Tables: [base_table] + [related_table]
Join: [base_table].[key] = [related_table].[key]
Filter: [related_table].[attribute] = '[value]'
```

---
## Step 9: Optional - Organizational Info Lookup

**Purpose:** Retrieve employee Business Unit and department information.

**USAGE:** This MCP server is OPTIONAL. Only use it when:
- The user explicitly asks about the Business Unit, Area, or Division of a table creator/owner
- The user wants to understand the organizational context of who created an artifact
- Example: "What BU does rdematteo belong to?" or "Who is the manager of the person who created this table?"
- LDAP to use for the MCP is obtained from artifacts owner.

**MCP Server:** meli-directory-mcp
**Endpoint:** `https://meli-directory-mcp.melioffice.com/mcp`

**Configuration:**
claude mcp add people-mcp -- mcp-remote-proxy https://meli-directory-mcp.melioffice.com/mcp --transport http

---

## Usage Examples

```bash
/data-catalog Which table contains information about Point?
/data-catalog Which are MercadoPago's products?
/data-catalog In which table can I find item_id and category_id?
/data-catalog In which table can I see CX interactions? 
/data-catalog In the BT_ORD_ORDERS table, which column represents the price at which an item is sold?

# Follow-up (maintains context)
/data-catalog Give me more details about the first table

# Reset conversation
/data-catalog new conversation
```

---

## Skill Interaction Rules

**CRITICAL: Complete schema retrieval and query intent refinement BEFORE invoking bigquery-meli skill.**

The bigquery-meli skill requires:
- Validated table names
- Complete schemas with column names and types
- Partition info for BT_ tables
- Refined query intent and validated columns

**Recommended flow:**
1. Discover, filter, validate, and present tables
2. Retrieve complete schemas
3. Refine user's analytical intent and validate columns
4. Pass structured query intent to bigquery-meli

**Skip query intent refinement only when:** User explicitly requests simple preview queries ("show me 10 rows")

---

Last updated: 2026-02-06