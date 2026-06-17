# write-sheets.md — Advanced Google Sheets Write Operations

This file is a skill reference for the gdrive-reader Claude Code skill. It covers advanced write operations for Google Sheets, replacing and enhancing Steps 10b and 10c from `write-operations.md`.

**Token placeholder:** `{token}` represents the Bearer token from the current session.

**HTTP code extraction:** All curl commands use `-w "\n__GDRIVE_HTTP__%{http_code}"`. Extract the HTTP code from the last line of the response by splitting on `__GDRIVE_HTTP__`.

**401 errors:** Always route to **Step 4b** (token refresh) in SKILL.md.

---

## Tab Resolution Helper

All operations that target a specific tab must resolve the tab name to a `sheetId`. Use this helper pattern wherever "Tab Resolution Helper" is referenced below.

**Tab Resolution**: When an operation specifies `[tab <name>]`:
1. Call `GET https://sheets.googleapis.com/v4/spreadsheets/{id}?fields=sheets.properties(sheetId,title)`
2. Find the sheet with matching title → use its `sheetId`
3. If not specified, use the first visible GRID sheet's `sheetId` (same logic as Step 4a in SKILL.md)

```bash
curl -s -m 30 \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}?fields=sheets.properties(sheetId,title)" \
  -H "Authorization: Bearer {token}" \
  -o /tmp/gdrive-sheets-meta.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Parse the response with Python to find the matching `sheetId`:

```bash
python3 -c "
import json, sys
data = json.loads(open('/tmp/gdrive-sheets-meta.json').read())
target = {tab_name_as_python_string}
for s in data.get('sheets', []):
    props = s.get('properties', {})
    if props.get('title') == target:
        print(props['sheetId'])
        sys.exit(0)
print('NOT_FOUND')
"
```

If result is `NOT_FOUND`:
```
❌ Tab "{name}" not found. Use /gdrive-reader <sheet-url> to see available tabs.
```

---

## Step 10b — Append Sheet (tab-aware)

Invoked when `$ARGUMENTS` starts with `append sheet `.

### Parse arguments

Format: `append sheet <sheet-url> <data> [tab <name>]`

- Extract `spreadsheet_id` from URL using regex `/\/d\/([^/?#]+)/`
- Check for optional `tab <name>` at the end of the arguments
- `data` = everything after the URL, before ` tab ` if present

```bash
python3 -c "
import re, sys

args = {arguments_as_python_string}
# Remove leading 'append sheet '
args = args[len('append sheet '):]

# Extract spreadsheet_id from URL
url_match = re.search(r'https?://[^\s]+', args)
if not url_match:
    print('ERROR:no_url')
    sys.exit(1)
url = url_match.group(0)
id_match = re.search(r'/d/([^/?#]+)', url)
if not id_match:
    print('ERROR:no_id')
    sys.exit(1)
spreadsheet_id = id_match.group(1)

# Remove URL from args to get remaining
rest = args[url_match.end():].strip()

# Extract optional tab name
tab_name = None
tab_match = re.search(r'\s+tab\s+(.+)$', rest)
if tab_match:
    tab_name = tab_match.group(1).strip()
    rest = rest[:tab_match.start()].strip()

data = rest
print(f'SPREADSHEET_ID:{spreadsheet_id}')
print(f'TAB_NAME:{tab_name or \"\"}')
print(f'DATA:{data}')
"
```

### Resolve tab

Use the Tab Resolution Helper above. If no `tab <name>` specified, use the first visible GRID sheet.

### Build payload

```bash
python3 -c "
import json

raw_data = {data_as_python_string}
rows = []
for line in raw_data.strip().split('\n'):
    if '\t' in line:
        cells = line.split('\t')
    else:
        cells = line.split(',')
    rows.append([c.strip() for c in cells])
payload = {'values': rows}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print(f'PAYLOAD_WRITTEN:{len(rows)}')
"
```

### URL-encode tab name

Replace spaces with `%20` in the tab name for use in the URL.

### POST request

```bash
curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{tab_name_url_encoded}:append?valueInputOption=USER_ENTERED&insertDataOption=INSERT_ROWS" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Error handling

| HTTP code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | `❌ No access to this spreadsheet.` |
| 404 | `❌ Spreadsheet not found.` |
| other non-200 | `❌ Append failed (HTTP {code}): {error message}` |

### Success response (200)

```
✅ {N} row(s) appended to "{tab_name}".
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 10c — Update Sheet (tab-aware)

Invoked when `$ARGUMENTS` starts with `update sheet `.

### Parse arguments

Format: `update sheet <sheet-url> <range> <data> [tab <name>]`

- Extract `spreadsheet_id` from URL using regex `/\/d\/([^/?#]+)/`
- `range` = next word after the URL (A1 notation, e.g. `A1:C3` or `Sheet2!B5`)
- If `range` contains `!`, the part before `!` is the tab name — ignore any `[tab <name>]` suffix
- `data` = everything after range, before ` tab ` if present

```bash
python3 -c "
import re, sys

args = {arguments_as_python_string}
args = args[len('update sheet '):]

url_match = re.search(r'https?://[^\s]+', args)
if not url_match:
    print('ERROR:no_url')
    sys.exit(1)
url = url_match.group(0)
id_match = re.search(r'/d/([^/?#]+)', url)
if not id_match:
    print('ERROR:no_id')
    sys.exit(1)
spreadsheet_id = id_match.group(1)

rest = args[url_match.end():].strip()
parts = rest.split(None, 1)
range_str = parts[0] if parts else ''
rest2 = parts[1] if len(parts) > 1 else ''

tab_name = None
if '!' in range_str:
    tab_name = range_str.split('!')[0]
else:
    tab_match = re.search(r'\s+tab\s+(.+)$', rest2)
    if tab_match:
        tab_name = tab_match.group(1).strip()
        rest2 = rest2[:tab_match.start()].strip()

data = rest2

print(f'SPREADSHEET_ID:{spreadsheet_id}')
print(f'RANGE:{range_str}')
print(f'TAB_NAME:{tab_name or \"\"}')
print(f'DATA:{data}')
"
```

### Build payload

Same as Step 10b:

```bash
python3 -c "
import json

raw_data = {data_as_python_string}
rows = []
for line in raw_data.strip().split('\n'):
    if '\t' in line:
        cells = line.split('\t')
    else:
        cells = line.split(',')
    rows.append([c.strip() for c in cells])
payload = {'values': rows}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print(f'PAYLOAD_WRITTEN:{len(rows)}')
"
```

### URL-encode range

Replace `!` with `%21` and spaces with `%20`.

### PUT request

```bash
curl -s -m 30 -X PUT \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{url_encoded_range}?valueInputOption=USER_ENTERED" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Error handling

| HTTP code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | `❌ No access to this spreadsheet.` |
| 404 | `❌ Spreadsheet not found.` |
| other non-200 | `❌ Update failed (HTTP {code}): {error message}` |

### Success response (200)

```
✅ Cells updated!
Range: {range}
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 10d — Read Sheet Range

Invoked when `$ARGUMENTS` matches `read <sheet-url> <range>` or `read <sheet-url> <range1>,<range2>`.

### Parse arguments

- Extract `spreadsheet_id` from URL using regex `/\/d\/([^/?#]+)/`
- Everything after the URL = range string (may contain commas for multiple ranges)
- Split by comma to get list of ranges

```bash
python3 -c "
import re, sys, json

args = {arguments_as_python_string}
args = args[len('read '):].strip()

url_match = re.search(r'https?://[^\s]+', args)
if not url_match:
    print('ERROR:no_url')
    sys.exit(1)
url = url_match.group(0)
id_match = re.search(r'/d/([^/?#]+)', url)
spreadsheet_id = id_match.group(1)

rest = args[url_match.end():].strip()
ranges = [r.strip() for r in rest.split(',') if r.strip()]

print(f'SPREADSHEET_ID:{spreadsheet_id}')
print(f'RANGES:{json.dumps(ranges)}')
print(f'COUNT:{len(ranges)}')
" 2>/dev/null || python3 -c "import json; ..."
```

### Single range

```bash
curl -s -m 30 \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{url_encoded_range}" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Multiple ranges (batchGet)

```bash
curl -s -m 30 -G \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values:batchGet" \
  --data-urlencode "ranges={range1}" \
  --data-urlencode "ranges={range2}" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Error handling

| HTTP code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 400 | `❌ Invalid range: {range}. Use A1 notation (e.g. A1:C10).` |
| 403 | `❌ No access to this spreadsheet.` |
| 404 | `❌ Spreadsheet not found.` |

### Format output

For each range, render a markdown table:

```
**{range}:**
| col1 | col2 | col3 |
|------|------|------|
| val  | val  | val  |
```

If a cell is empty, render it as an empty string. Pad rows to the same width as the header row.

---

## Step 14 — Clear Sheet Cells

Invoked when `$ARGUMENTS` matches `clear sheet <url> <range>`.

### Parse arguments

Extract `spreadsheet_id` from URL and `range` from the remainder.

```bash
python3 -c "
import re, sys

args = {arguments_as_python_string}
args = args[len('clear sheet '):].strip()

url_match = re.search(r'https?://[^\s]+', args)
url = url_match.group(0)
id_match = re.search(r'/d/([^/?#]+)', url)
spreadsheet_id = id_match.group(1)
range_str = args[url_match.end():].strip()

print(f'SPREADSHEET_ID:{spreadsheet_id}')
print(f'RANGE:{range_str}')
"
```

### POST request

```bash
curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{url_encoded_range}:clear" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{}' \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Error handling

| HTTP code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | `❌ No access to this spreadsheet.` |
| 404 | `❌ Spreadsheet not found.` |
| other non-200 | `❌ Clear failed (HTTP {code}): {error message}` |

### Success response (200)

```
✅ Cleared range {range}.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 15 — Tab Management

### Step 15a — Add Tab

Invoked when `$ARGUMENTS` matches `add tab <url> <name>`.

```bash
python3 -c "
import json
title = {name_as_python_string}
payload = {'requests': [{'addSheet': {'properties': {'title': title}}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Tab "{name}" added.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

### Step 15b — Delete Tab

Invoked when `$ARGUMENTS` matches `delete tab <url> <name>`.

**Ask for confirmation first:**
```
⚠️ Delete tab "{name}" from {spreadsheet_id}? This cannot be undone. Confirm with yes to proceed.
```

Only proceed if the user confirms. Resolve `sheetId` from name using the Tab Resolution Helper.

```bash
python3 -c "
import json
sheet_id = {sheet_id}
payload = {'requests': [{'deleteSheet': {'sheetId': sheet_id}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Tab "{name}" deleted.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

### Step 15c — Rename Tab

Invoked when `$ARGUMENTS` matches `rename tab <url> <old> to <new>`.

Resolve `sheetId` from the old name using the Tab Resolution Helper.

```bash
python3 -c "
import json
sheet_id = {sheet_id}
new_title = {new_name_as_python_string}
payload = {'requests': [{'updateSheetProperties': {
    'properties': {'sheetId': sheet_id, 'title': new_title},
    'fields': 'title'
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Tab renamed to "{new_name}".
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 16 — Format Sheet Cells

Invoked when `$ARGUMENTS` matches `format sheet <url> <range> <format-spec>`.

### Format spec tokens

`<format-spec>` is one or more space-separated tokens:

| Token | Effect |
|-------|--------|
| `bold` | Bold text |
| `italic` | Italic text |
| `bg:red` / `bg:#FF0000` | Background color (named or hex) |
| `color:blue` / `color:#0000FF` | Foreground/text color (named or hex) |
| `size:14` | Font size 14pt |
| `align:center` / `align:left` / `align:right` | Horizontal alignment |
| `numfmt:#,##0.00` | Number format pattern |

Supported named colors: `red`, `green`, `blue`, `yellow`, `white`, `black`, `gray`, `orange`.

### A1 to GridRange helper

```python
def a1_to_grid_range(range_str, sheet_id):
    """Convert A1:C3 notation to GridRange. Handles single cells and full ranges."""
    import re
    # Remove sheet name prefix if present
    if '!' in range_str:
        range_str = range_str.split('!')[1]

    def col_to_index(col):
        result = 0
        for c in col.upper():
            result = result * 26 + (ord(c) - ord('A') + 1)
        return result - 1

    def parse_cell(cell):
        m = re.match(r'^([A-Z]+)(\d+)$', cell.upper())
        if m:
            return col_to_index(m.group(1)), int(m.group(2)) - 1
        return None, None

    parts = range_str.split(':')
    start_col, start_row = parse_cell(parts[0])
    if len(parts) == 1:
        end_col, end_row = start_col + 1, start_row + 1
    else:
        end_col_raw, end_row_raw = parse_cell(parts[1])
        end_col = end_col_raw + 1 if end_col_raw is not None else start_col + 1
        end_row = end_row_raw + 1 if end_row_raw is not None else start_row + 1

    return {
        'sheetId': sheet_id,
        'startRowIndex': start_row,
        'endRowIndex': end_row,
        'startColumnIndex': start_col,
        'endColumnIndex': end_col
    }
```

### Build format payload

```bash
python3 << 'PYEOF'
import json, re

sheet_id = {sheet_id}
range_str = {range_as_python_string}
format_spec = {format_spec_as_python_string}

def a1_to_grid_range(range_str, sheet_id):
    import re
    if '!' in range_str:
        range_str = range_str.split('!')[1]
    def col_to_index(col):
        result = 0
        for c in col.upper():
            result = result * 26 + (ord(c) - ord('A') + 1)
        return result - 1
    def parse_cell(cell):
        m = re.match(r'^([A-Z]+)(\d+)$', cell.upper())
        if m:
            return col_to_index(m.group(1)), int(m.group(2)) - 1
        return None, None
    parts = range_str.split(':')
    start_col, start_row = parse_cell(parts[0])
    if len(parts) == 1:
        end_col, end_row = start_col + 1, start_row + 1
    else:
        end_col_raw, end_row_raw = parse_cell(parts[1])
        end_col = end_col_raw + 1 if end_col_raw is not None else start_col + 1
        end_row = end_row_raw + 1 if end_row_raw is not None else start_row + 1
    return {
        'sheetId': sheet_id,
        'startRowIndex': start_row,
        'endRowIndex': end_row,
        'startColumnIndex': start_col,
        'endColumnIndex': end_col
    }

grid_range = a1_to_grid_range(range_str, sheet_id)

cell_format = {}
text_format = {}
color_map = {
    'red':    {'red': 1,   'green': 0,   'blue': 0},
    'green':  {'red': 0,   'green': 0.8, 'blue': 0},
    'blue':   {'red': 0,   'green': 0,   'blue': 1},
    'yellow': {'red': 1,   'green': 1,   'blue': 0},
    'white':  {'red': 1,   'green': 1,   'blue': 1},
    'black':  {'red': 0,   'green': 0,   'blue': 0},
    'gray':   {'red': 0.7, 'green': 0.7, 'blue': 0.7},
    'orange': {'red': 1,   'green': 0.6, 'blue': 0},
}

def hex_to_rgb(hex_str):
    h = hex_str.lstrip('#')
    return {
        'red':   int(h[0:2], 16) / 255,
        'green': int(h[2:4], 16) / 255,
        'blue':  int(h[4:6], 16) / 255
    }

for spec in format_spec.split():
    if spec == 'bold':
        text_format['bold'] = True
    elif spec == 'italic':
        text_format['italic'] = True
    elif spec.startswith('size:'):
        text_format['fontSize'] = int(spec.split(':')[1])
    elif spec.startswith('color:'):
        val = spec.split(':', 1)[1]
        text_format['foregroundColor'] = hex_to_rgb(val) if val.startswith('#') else color_map.get(val, {'red': 0, 'green': 0, 'blue': 0})
    elif spec.startswith('bg:'):
        val = spec.split(':', 1)[1]
        cell_format['backgroundColor'] = hex_to_rgb(val) if val.startswith('#') else color_map.get(val, {'red': 1, 'green': 1, 'blue': 1})
    elif spec.startswith('align:'):
        cell_format['horizontalAlignment'] = spec.split(':')[1].upper()
    elif spec.startswith('numfmt:'):
        cell_format['numberFormat'] = {'type': 'NUMBER', 'pattern': spec.split(':', 1)[1]}

if text_format:
    cell_format['textFormat'] = text_format

fields = ','.join(f'userEnteredFormat.{k}' for k in cell_format.keys())
if 'textFormat' in cell_format:
    text_fields = ','.join(f'userEnteredFormat.textFormat.{k}' for k in text_format.keys())
    fields = fields.replace('userEnteredFormat.textFormat', text_fields)

payload = {
    'requests': [{
        'repeatCell': {
            'range': grid_range,
            'cell': {'userEnteredFormat': cell_format},
            'fields': fields
        }
    }]
}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print(f'FORMAT_OK:{fields}')
PYEOF
```

### POST request

```bash
curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Success response (200)

```
✅ Formatting applied to {range}.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 17 — Insert/Delete Rows or Columns

All sub-steps POST to `batchUpdate` and require a resolved `sheetId` (use Tab Resolution Helper or `#gid` from URL).

### Step 17a — Insert Rows

Invoked when `$ARGUMENTS` matches `insert rows <url> <start> <count>`.

`start` = 1-based row number where insertion begins. Convert to 0-based index: `start_index = start - 1`.

```bash
python3 -c "
import json
sheet_id = {sheet_id}
start = {start_0based}
count = {count}
payload = {'requests': [{'insertDimension': {
    'range': {
        'sheetId': sheet_id,
        'dimension': 'ROWS',
        'startIndex': start,
        'endIndex': start + count
    },
    'inheritFromBefore': False
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ {count} row(s) inserted at row {start}.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

### Step 17b — Delete Rows

Invoked when `$ARGUMENTS` matches `delete rows <url> <start> <end>`.

`start` and `end` are 1-based row numbers. Convert to 0-based for API: `startIndex = start - 1`, `endIndex = end`.

```bash
python3 -c "
import json
sheet_id = {sheet_id}
start = {start_0based}   # start - 1
end = {end_exclusive}    # end (1-based end is already the exclusive 0-based endIndex)
payload = {'requests': [{'deleteDimension': {
    'range': {
        'sheetId': sheet_id,
        'dimension': 'ROWS',
        'startIndex': start,
        'endIndex': end
    }
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Rows {start}–{end} deleted.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

### Step 17c — Insert Columns

Invoked when `$ARGUMENTS` matches `insert cols <url> <start> <count>`.

Same as Step 17a but with `dimension: 'COLUMNS'`. `start` = 1-based column number; convert to 0-based.

```bash
python3 -c "
import json
sheet_id = {sheet_id}
start = {start_0based}
count = {count}
payload = {'requests': [{'insertDimension': {
    'range': {
        'sheetId': sheet_id,
        'dimension': 'COLUMNS',
        'startIndex': start,
        'endIndex': start + count
    },
    'inheritFromBefore': False
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ {count} column(s) inserted at column {start}.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

### Step 17d — Delete Columns

Invoked when `$ARGUMENTS` matches `delete cols <url> <start> <end>`.

Same as Step 17b but with `dimension: 'COLUMNS'`. `start` and `end` are 1-based column numbers.

```bash
python3 -c "
import json
sheet_id = {sheet_id}
start = {start_0based}
end = {end_exclusive}
payload = {'requests': [{'deleteDimension': {
    'range': {
        'sheetId': sheet_id,
        'dimension': 'COLUMNS',
        'startIndex': start,
        'endIndex': end
    }
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Columns {start}–{end} deleted.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 18 — Sort Range

Invoked when `$ARGUMENTS` matches `sort sheet <url> <range> by <col> [desc]`.

- `<col>` is a column letter (e.g. `A`, `B`, `C`) or a 1-based number. Convert to 0-based index.
- `[desc]` is optional; if present, sort order is `DESCENDING`, otherwise `ASCENDING`.

**Resolve `sheetId`** from URL's `#gid` parameter or via Tab Resolution Helper.

```bash
python3 << 'PYEOF'
import json, re

sheet_id = {sheet_id}
range_str = {range_as_python_string}
col_str = {col_as_python_string}
is_desc = {is_desc}   # True or False
sort_order = 'DESCENDING' if is_desc else 'ASCENDING'

def a1_to_grid_range(range_str, sheet_id):
    if '!' in range_str:
        range_str = range_str.split('!')[1]
    def col_to_index(col):
        result = 0
        for c in col.upper():
            result = result * 26 + (ord(c) - ord('A') + 1)
        return result - 1
    def parse_cell(cell):
        m = re.match(r'^([A-Z]+)(\d+)$', cell.upper())
        if m:
            return col_to_index(m.group(1)), int(m.group(2)) - 1
        return None, None
    parts = range_str.split(':')
    start_col, start_row = parse_cell(parts[0])
    if len(parts) == 1:
        end_col, end_row = start_col + 1, start_row + 1
    else:
        end_col_raw, end_row_raw = parse_cell(parts[1])
        end_col = end_col_raw + 1 if end_col_raw is not None else start_col + 1
        end_row = end_row_raw + 1 if end_row_raw is not None else start_row + 1
    return {
        'sheetId': sheet_id,
        'startRowIndex': start_row,
        'endRowIndex': end_row,
        'startColumnIndex': start_col,
        'endColumnIndex': end_col
    }

grid_range = a1_to_grid_range(range_str, sheet_id)

if col_str.isdigit():
    col_index = int(col_str) - 1
else:
    col_index = sum(
        (ord(c) - ord('A') + 1) * (26 ** i)
        for i, c in enumerate(reversed(col_str.upper()))
    ) - 1

payload = {'requests': [{'sortRange': {
    'range': grid_range,
    'sortSpecs': [{'dimensionIndex': col_index, 'sortOrder': sort_order}]
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
PYEOF

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Range {range} sorted by column {col} ({ascending/descending}).
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 19 — Merge/Unmerge Cells

Both operations use the `a1_to_grid_range` helper and POST to `batchUpdate`.

### Step 19a — Merge

Invoked when `$ARGUMENTS` matches `merge sheet <url> <range>`.

```bash
python3 -c "
import json, re

def a1_to_grid_range(range_str, sheet_id):
    if '!' in range_str:
        range_str = range_str.split('!')[1]
    def col_to_index(col):
        result = 0
        for c in col.upper():
            result = result * 26 + (ord(c) - ord('A') + 1)
        return result - 1
    def parse_cell(cell):
        m = re.match(r'^([A-Z]+)(\d+)$', cell.upper())
        if m:
            return col_to_index(m.group(1)), int(m.group(2)) - 1
        return None, None
    parts = range_str.split(':')
    start_col, start_row = parse_cell(parts[0])
    if len(parts) == 1:
        end_col, end_row = start_col + 1, start_row + 1
    else:
        end_col_raw, end_row_raw = parse_cell(parts[1])
        end_col = end_col_raw + 1 if end_col_raw is not None else start_col + 1
        end_row = end_row_raw + 1 if end_row_raw is not None else start_row + 1
    return {
        'sheetId': sheet_id,
        'startRowIndex': start_row,
        'endRowIndex': end_row,
        'startColumnIndex': start_col,
        'endColumnIndex': end_col
    }

sheet_id = {sheet_id}
grid_range = a1_to_grid_range({range_as_python_string}, sheet_id)
payload = {'requests': [{'mergeCells': {'range': grid_range, 'mergeType': 'MERGE_ALL'}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Cells {range} merged.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

### Step 19b — Unmerge

Invoked when `$ARGUMENTS` matches `unmerge sheet <url> <range>`.

Same as Step 19a but use `unmergeCells` instead of `mergeCells`:

```python
payload = {'requests': [{'unmergeCells': {'range': grid_range}}]}
```

**Success response (200):**
```
✅ Cells {range} unmerged.
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Step 20 — Freeze Rows/Columns

Invoked when `$ARGUMENTS` matches:
- `freeze sheet <url> rows <n>` — freeze the first N rows
- `freeze sheet <url> cols <n>` — freeze the first N columns

**Resolve `sheetId`** using the Tab Resolution Helper (use the first visible GRID sheet if no tab is specified).

To **unfreeze**, pass `n = 0`.

```bash
python3 -c "
import json

sheet_id = {sheet_id}
freeze_rows = {n_rows}   # n if freezing rows, else 0
freeze_cols = {n_cols}   # n if freezing cols, else 0

payload = {'requests': [{'updateSheetProperties': {
    'properties': {
        'sheetId': sheet_id,
        'gridProperties': {
            'frozenRowCount': freeze_rows,
            'frozenColumnCount': freeze_cols
        }
    },
    'fields': 'gridProperties.frozenRowCount,gridProperties.frozenColumnCount'
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Success response (200):**
```
✅ Frozen {n} row(s)/col(s).
URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit
```

---

## Error Handling Reference

All batchUpdate and values API calls share the same error handling pattern:

| HTTP code | Action |
|-----------|--------|
| 200 | Success — show operation-specific success message |
| 401 | Go to Step 4b (token refresh), then retry the operation |
| 403 | `❌ No access to this spreadsheet. Check sharing settings.` |
| 404 | `❌ Spreadsheet not found. Check the URL.` |
| 400 | `❌ Bad request: {error.message from response JSON}` |
| 429 | `❌ Rate limit exceeded. Wait a moment and retry.` |
| 5xx | `❌ Google Sheets API error (HTTP {code}). Try again later.` |
| other | `❌ Operation failed (HTTP {code}): {error message}` |

To extract the error message from a non-200 response body:

```bash
python3 -c "
import json, sys
body = open('/tmp/gdrive-response.json').read()
try:
    data = json.loads(body)
    msg = data.get('error', {}).get('message', body[:200])
except Exception:
    msg = body[:200]
print(msg)
"
```
