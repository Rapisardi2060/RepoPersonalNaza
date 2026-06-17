### Auto-Ticketing Workflow

When access error is detected:

**Step 1: Extract and Sanitize Error Information**

🚨 **SECURITY CRITICAL**: NEVER pass raw error messages directly to create-ticket-web.
Extract structured fields and sanitize BEFORE invoking the skill.

Use this bash script to extract structured fields:

```bash
#!/bin/bash

# Input: Raw error message from BigQuery
ERROR_MESSAGE="<full_bigquery_error>"
DATASET_PARAM="<dataset_from_query_or_error>"
SQL_QUERY="<failed_query>"

# Step 1: Sanitize error message FIRST (Security - Roger's requirement)
# Truncate to 500 chars, remove dangerous shell metacharacters
SANITIZED_ERROR=$(echo "$ERROR_MESSAGE" | head -c 500 | sed 's/[`$();|&<>]//g')

# Step 2: Determine error type from sanitized error
if echo "$SANITIZED_ERROR" | grep -qi "policy tag"; then
    ERROR_TYPE="policy_tag"
elif echo "$SANITIZED_ERROR" | grep -qi "meli-sbox"; then
    ERROR_TYPE="sandbox_access"
elif echo "$SANITIZED_ERROR" | grep -qi "Caller does not have required permission"; then
    ERROR_TYPE="permission_denied"
else
    ERROR_TYPE="access_denied"
fi

# Step 3: Extract project ID with sanitization
if echo "$SANITIZED_ERROR" | grep -qi "Data Protection"; then
    # From policy tag error: "Data Protection - pdme000105-ehaa69rofcj-furyid"
    PROJECT_ID=$(echo "$SANITIZED_ERROR" | grep -oE 'Data Protection - [a-z0-9_-]+' | awk '{print $4}')
elif echo "$SANITIZED_ERROR" | grep -qi "use project"; then
    # From permission error: "permission to use project meli-bi-data"
    PROJECT_ID=$(echo "$SANITIZED_ERROR" | grep -oE 'use project [a-z0-9_-]+' | awk '{print $3}')
else
    # Extract from dataset parameter
    PROJECT_ID=$(echo "$DATASET_PARAM" | cut -d':' -f1 | cut -d'.' -f1)
fi
PROJECT_ID=$(echo "$PROJECT_ID" | tr -cd 'a-z0-9_-')  # Sanitize

# Step 4: Extract dataset name
if echo "$DATASET_PARAM" | grep -qE '[.:]'; then
    DATASET_NAME=$(echo "$DATASET_PARAM" | sed 's/^[^:.]*[:.]//' | cut -d'.' -f1)
else
    DATASET_NAME="$DATASET_PARAM"
fi
DATASET_NAME=$(echo "$DATASET_NAME" | tr -cd 'a-zA-Z0-9_-')  # Sanitize

# Step 5: Extract table name
if echo "$SANITIZED_ERROR" | grep -qi "\-TBL\-"; then
    # From policy tag: "-TBL-LK_KYC_VAULT_USER-"
    TABLE_NAME=$(echo "$SANITIZED_ERROR" | grep -oE '\-TBL\-[A-Z0-9_]+' | sed 's/-TBL-//')
else
    # From dataset parameter
    TABLE_NAME=$(echo "$DATASET_PARAM" | grep -oE '\.[^.]+$' | sed 's/^\.//')
fi
TABLE_NAME=$(echo "$TABLE_NAME" | tr -cd 'a-zA-Z0-9_-')  # Sanitize

# Step 6: Extract column name (only for policy tag errors)
if [ "$ERROR_TYPE" = "policy_tag" ]; then
    # From error: "...personal_id-TBL-LK_KYC_VAULT_USER-KYC_IDENTIFICATION_NUMBER"
    COLUMN_NAME=$(echo "$SANITIZED_ERROR" | grep -oE '\-[A-Z0-9_]+$' | sed 's/^-//')
    COLUMN_NAME=$(echo "$COLUMN_NAME" | tr -cd 'a-zA-Z0-9_-')  # Sanitize
fi

# Step 7: Construct sanitized dataset path
if [ -n "$PROJECT_ID" ] && [ -n "$DATASET_NAME" ] && [ -n "$TABLE_NAME" ]; then
    DATASET_PATH="${PROJECT_ID}.${DATASET_NAME}.${TABLE_NAME}"
elif [ -n "$PROJECT_ID" ] && [ -n "$DATASET_NAME" ]; then
    DATASET_PATH="${PROJECT_ID}.${DATASET_NAME}"
else
    # Fallback: sanitize original dataset parameter
    DATASET_PATH=$(echo "$DATASET_PARAM" | sed 's/[^a-zA-Z0-9.:_-]//g')
fi

echo "✅ Extracted and sanitized fields:"
echo "  • Error Type: $ERROR_TYPE"
echo "  • Project: $PROJECT_ID"
echo "  • Dataset: $DATASET_NAME"
echo "  • Table: $TABLE_NAME"
echo "  • Column: ${COLUMN_NAME:-N/A}"
echo "  • Full Path: $DATASET_PATH"
```

**Step 2: Invoke create-ticket-web with Structured Fields**

🚨 **IMPORTANT**: Pass ONLY structured sanitized fields. DO NOT pass raw error_message.

```
Use the Skill tool with:
- skill: "create-ticket-web"
- args: 'dataset="<DATASET_PATH>" error_type="<ERROR_TYPE>" project="<PROJECT_ID>" table="<TABLE_NAME>" column="<COLUMN_NAME>" query="<SQL_QUERY>"'
```

Example invocation:
```
Skill tool invocation:
skill: "create-ticket-web"
args: 'dataset="meli-sbox.SHIPPING_BI.AGENT_RULES" error_type="sandbox_access" project="meli-sbox" table="AGENT_RULES" query="SELECT * FROM meli-sbox:SHIPPING_BI.AGENT_RULES LIMIT 10"'
```

Example with policy tag (PII):
```
Skill tool invocation:
skill: "create-ticket-web"
args: 'dataset="pdme000105-ehaa69rofcj-furyid.KYC.LK_KYC_VAULT_USER" error_type="policy_tag" project="pdme000105-ehaa69rofcj-furyid" table="LK_KYC_VAULT_USER" column="KYC_IDENTIFICATION_NUMBER" query="SELECT KYC_IDENTIFICATION_NUMBER FROM dataset.table"'
```

**Step 3: Present Results to User**

After the create-ticket-web skill completes, show:
```
❌ Access Error Detected: <dataset>

📋 Error: <error_message>

✅ Shield Ticket Created Automatically

   Ticket ID: SHIELD-12345
   URL: https://shield.adminml.com/requests/12345

   The ticket was created and submitted automatically. You'll receive:
   - Email confirmation shortly
   - Approval notifications (typically 1-3 business days)

💡 While you wait:
- I can search for alternative tables with similar data
- Or suggest query modifications (if policy tag error)

What would you like to do?
```

### Important Notes

🚨 **CRITICAL BEHAVIOR:**

1. **IMMEDIATE Invocation**: The MOMENT you detect an access error, invoke create-ticket-web
   - DO NOT wait for user confirmation
   - DO NOT ask "do you want me to create a ticket?"
   - IMMEDIATELY call the Skill tool

2. **Fully Automatic**: The create-ticket-web skill:
   - Opens browser automatically
   - Fills ALL fields automatically
   - Submits ticket automatically
   - Returns ticket ID
   - NO user intervention needed

3. **Error Detection**: Monitor for these DURING query execution:
   - Any response containing "Access Denied"
   - Any response containing "Permission denied"
   - Any response containing "Policy tag"
   - HTTP 403 errors
   - BigQuery permission errors

4. **If Query Hangs**: If the query takes >30 seconds without response:
   - Assume it's an access error
   - Invoke create-ticket-web
   - Better to create ticket than wait indefinitely

5. **Report Results**: After create-ticket-web returns:
   - Show ticket ID prominently
   - Provide ticket URL
   - Explain approval process
   - Offer next steps
```

---
