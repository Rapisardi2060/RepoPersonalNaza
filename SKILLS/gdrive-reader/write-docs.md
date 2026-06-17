# write-docs.md — Google Docs Write Operations Reference

This file is a skill reference for the `gdrive-reader` Claude Code skill. It covers Steps 9–13 for Google Docs write operations (creating, writing, appending, find/replace, image insertion, and table insertion).

**Context**: Steps 1–7 and the token flow are defined in `SKILL.md`. Steps 8 (create doc), 9 (write doc), and 10a (append doc) were previously in `write-operations.md`. This file **replaces and enhances** those doc-specific steps with Markdown formatting support.

**Scope**: This file covers **Docs only**. Sheet operations are in `write-sheets.md`.

**Conventions used throughout this file**:
- `{token}` — Bearer token obtained via the auth flow (Step 4 in SKILL.md)
- All curl commands include `-w "\n__GDRIVE_HTTP__%{http_code}"` and extract the HTTP status from the last line of output
- All JSON payloads are generated via `python3` — never via raw `curl -d` with inline JSON
- Payload files are written to `/tmp/gdrive-payload.json` or `/tmp/gdrive-md-payload.json`

---

## Step 8 — Create document or sheet

Invoked when `$ARGUMENTS` starts with `create `.

**Parse arguments:** `create <type> <title> [in <folder-url>]`
- `type`: the word immediately after `create ` — must be `doc` or `sheet`
- Check if the string (after type) contains ` in ` (space + "in" + space): if so, `folder-url` is everything after ` in ` and `title` is everything between type and ` in `
- If no ` in `, `title` is everything after the type word (trim whitespace)
- Extract `folder_id` from `folder-url` using regex `/\/folders\/([^/?#]+)/`

If `type` is neither `doc` nor `sheet` → Respond and **stop**:
```
❌ Unknown type. Use:
  /gdrive-reader create doc <title>
  /gdrive-reader create sheet <title>
```

**Create the document:**

Use Python to write the JSON payload to `/tmp/gdrive-create-payload.json` (handles title escaping):

For `doc`:
```bash
python3 -c "
import json
title = {title_as_python_string}
json.dump({'title': title}, open('/tmp/gdrive-create-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

POST to Docs API:
```bash
curl -s -m 30 -X POST \
  "https://docs.googleapis.com/v1/documents" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-create-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

For `sheet`:
```bash
python3 -c "
import json
title = {title_as_python_string}
json.dump({'properties': {'title': title}}, open('/tmp/gdrive-create-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

POST to Sheets API:
```bash
curl -s -m 30 -X POST \
  "https://sheets.googleapis.com/v4/spreadsheets" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-create-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- **401** → Step 4b
- **Non-200/201** → `❌ Failed to create document (HTTP {code}).`

On success (**200** or **201**):
- For `doc`: extract `documentId` from JSON. URL = `https://docs.google.com/document/d/{documentId}/edit`
- For `sheet`: extract `spreadsheetId` from JSON. URL = `https://docs.google.com/spreadsheets/d/{spreadsheetId}/edit`
- Store the new file's ID as `{file_id}`

**If folder was specified, move the file:**

1. Get current parent(s):
```bash
curl -s -m 15 \
  "https://www.googleapis.com/drive/v3/files/{file_id}?fields=parents&supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```
Extract the `parents` array values (join with commas → `{old_parents}`).

2. Move to target folder:
```bash
curl -s -m 15 -X PATCH \
  "https://www.googleapis.com/drive/v3/files/{file_id}?addParents={folder_id}&removeParents={old_parents}&supportsAllDrives=true&fields=id,parents" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{}' \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```
If move fails (non-200) → still show the file URL but add: `⚠️ Could not move to requested folder — file is in My Drive.`

**Respond:**
```
✅ Document created!
Title:    {title}
Type:     Google {Doc|Sheet}
URL:      {url}
Location: {folder-url}
```
Omit `Location:` line if no folder was specified.

---

## Step 9 — Write Doc (with Markdown formatting)

**Trigger**: `$ARGUMENTS` starts with `write ` and the URL points to a Google Docs document (not a Sheet).

### Parse arguments

Pattern: `write <doc-url> <content>`

- Extract `document_id` from the URL using the regex `/\/d\/([^/?#]+)/`
- `content` = everything after the URL (trim exactly one leading space)

Example:
```
write https://docs.google.com/document/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms/edit Hello world
```
- `document_id` = `1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms`
- `content` = `Hello world`

### Detect Markdown in content

Check whether `content` contains any of the following patterns:
- `# ` (heading prefix, with space after `#`)
- `## ` (level-2+ heading)
- `**` (bold markers)
- `*` (italic or list marker)
- `` ` `` (inline code backtick)
- `[` (potential link)
- `- ` (unordered list item)
- `1. ` (ordered list item)

If **none** of these are found → use the **plain text path** (Step 9.2, backward compatible with v2).

If **any** are found → use the **Markdown path** (Step 9.3).

---

### Step 9.1 — Get current document length

Fetch the document body to determine the current content range. This is required before overwriting.

```bash
curl -s -m 15 \
  "https://docs.googleapis.com/v1/documents/{document_id}?fields=body.content" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Parse response**:
- Split output on `\n__GDRIVE_HTTP__` — last part is the HTTP code, first part is the JSON body.
- HTTP 401 → Re-run token refresh (Step 4b in SKILL.md), then retry this step once.
- HTTP 403 → Stop and respond: `❌ You do not have access to this document.`
- HTTP 404 → Stop and respond: `❌ Document not found. Verify the URL is correct.`
- Any other non-200 → Stop and respond: `❌ Failed to fetch document metadata (HTTP {code}).`

**On HTTP 200**:
- Parse `body.content` as a JSON array of structural elements.
- Find the maximum `endIndex` value across all elements (the last element's `endIndex` is the total document length).
- Compute: `end_minus_1 = endIndex - 1`
- If `end_minus_1 < 1`, treat as empty document (set `end_minus_1 = 1`).

---

### Step 9.2 — Replace content (plain text path)

Used when no Markdown was detected in `content`.

**Before running the script**, write the content to a temp file to avoid shell injection:
```bash
printf '%s' "CONTENT" > /tmp/gdrive-content.txt
```
Replace `CONTENT` with the actual content, properly shell-quoted.

Generate the payload using Python3:

```bash
python3 -c "
import json
content = open('/tmp/gdrive-content.txt').read()
end_minus_1 = END_MINUS_1_PLACEHOLDER
if end_minus_1 > 1:
    payload = {'requests': [
        {'deleteContentRange': {'range': {'startIndex': 1, 'endIndex': end_minus_1}}},
        {'insertText': {'location': {'index': 1}, 'text': content}}
    ]}
else:
    payload = {'requests': [
        {'insertText': {'location': {'index': 1}, 'text': content}}
    ]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

> Replace `END_MINUS_1_PLACEHOLDER` with the integer value computed in Step 9.1.

Verify output is `PAYLOAD_WRITTEN` before proceeding.

POST the payload to the batchUpdate endpoint:

```bash
curl -s -m 30 \
  -X POST \
  "https://docs.googleapis.com/v1/documents/{document_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Handle errors**:
- HTTP 401 → Token refresh (Step 4b), retry once.
- HTTP 403 → `❌ No write access to this document.`
- HTTP 404 → `❌ Document not found.`
- Non-200 → `❌ Failed to write document (HTTP {code}).`

**On HTTP 200**, respond to the user:
```
✅ Document updated!
URL: https://docs.google.com/document/d/{document_id}/edit
```

---

### Step 9.3 — Replace content (Markdown path)

Used when Markdown was detected in `content`.

**Sub-step 9.3.1 — Delete existing content**

If `end_minus_1 > 1`, first delete all existing content in a separate batchUpdate:

```bash
python3 -c "
import json
end_minus_1 = END_MINUS_1_PLACEHOLDER
payload = {'requests': [
    {'deleteContentRange': {'range': {'startIndex': 1, 'endIndex': end_minus_1}}}
]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

POST to batchUpdate. Handle errors the same way as Step 9.2. After deletion, `insert_index = 1`.

If `end_minus_1 == 1` (document is empty), skip the delete step and set `insert_index = 1`.

**Sub-step 9.3.2 — Run the Markdown Engine**

Call **Step 9M** (see below) with `content` and `insert_index = 1`.

**Sub-step 9.3.3 — POST formatting results**

After Step 9M writes `/tmp/gdrive-md-payload.json`:

1. Read `insert_requests` from the JSON file and POST to batchUpdate (first call).
2. Read `formatting_requests` from the same JSON file. If the list is non-empty, POST in a second batchUpdate call.
3. Handle errors for both calls using the standard pattern (401/403/404/non-200).

**On success**, respond:
```
✅ Document written (with markdown formatting)!
URL: https://docs.google.com/document/d/{document_id}/edit
```

---

## Step 9M — Markdown Engine

The Markdown Engine is invoked by Step 9.3 (write with markdown) and Step 10a.4 (append with markdown). It parses the content and produces two batchUpdate request lists: one for inserting plain text, and one for applying formatting.

**Strategy**:
1. Parse the content into segments: each segment is `(plain_text, style_dict)`.
2. Build a single `insertText` request for all plain text concatenated.
3. Walk the segments and compute character positions to build formatting requests.
4. Write both lists to `/tmp/gdrive-md-payload.json`.

**Input placeholders**:
- Content is read from `/tmp/gdrive-content.txt` — write the content there before invoking (same as Step 9.2)
- `INSERT_INDEX_PLACEHOLDER` — integer, the Google Docs index at which to start inserting (1 for write, `end_minus_1` for append)

```bash
python3 << 'PYEOF'
import json, re, sys

content = open('/tmp/gdrive-content.txt').read()
insert_index = INSERT_INDEX_PLACEHOLDER

# Parse markdown into segments: list of (plain_text, style_dict)
# style_dict keys: heading (int 1-6), bullet (bool), numbered (bool)
# Inline styles (bold, italic, code) are handled per-segment below.

lines = content.split('\n')
plain_parts = []  # list of (text_with_newline, style_dict)

for line in lines:
    stripped = line.rstrip()

    # Detect ATX headings: # H1, ## H2, ... ###### H6
    heading_match = re.match(r'^(#{1,6})\s+(.+)$', stripped)
    if heading_match:
        level = len(heading_match.group(1))
        text = heading_match.group(2) + '\n'
        plain_parts.append((text, {'heading': level}))
        continue

    # Detect unordered list items: - item or * item
    bullet_match = re.match(r'^[-*]\s+(.+)$', stripped)
    if bullet_match:
        text = bullet_match.group(1) + '\n'
        plain_parts.append((text, {'bullet': True}))
        continue

    # Detect ordered list items: 1. item, 2. item, etc.
    numbered_match = re.match(r'^\d+\.\s+(.+)$', stripped)
    if numbered_match:
        text = numbered_match.group(1) + '\n'
        plain_parts.append((text, {'numbered': True}))
        continue

    # Regular line (may contain inline formatting)
    # Strip inline markers and record span positions in the stripped text
    plain_parts.append((stripped + '\n', {}))

def strip_inline_and_collect_spans(raw_text):
    """
    Strips **bold**, *italic*, `code` markers from raw_text.
    Returns (clean_text, spans) where spans is a list of
    (style_type, start_in_clean, end_in_clean).
    """
    inline_pattern = re.compile(
        r'\*\*(.+?)\*\*'                           # bold
        r'|(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)'   # italic
        r'|`(.+?)`'                                 # code
    )
    clean = []
    spans = []
    last = 0
    clean_pos = 0

    for m in inline_pattern.finditer(raw_text):
        # Text before this match
        before = raw_text[last:m.start()]
        clean.append(before)
        clean_pos += len(before)

        full = m.group(0)
        if full.startswith('**'):
            inner = m.group(1)
            spans.append(('bold', clean_pos, clean_pos + len(inner)))
        elif full.startswith('`'):
            inner = m.group(3)
            spans.append(('code', clean_pos, clean_pos + len(inner)))
        else:
            inner = m.group(2)
            spans.append(('italic', clean_pos, clean_pos + len(inner)))

        clean.append(inner)
        clean_pos += len(inner)
        last = m.end()

    clean.append(raw_text[last:])
    return ''.join(clean), spans

# Build final segments: (clean_text_with_newline, paragraph_styles, inline_spans)
final_parts = []
for raw_text, para_styles in plain_parts:
    # raw_text ends with '\n' — strip it for inline processing, add back after
    text_body = raw_text[:-1]  # remove trailing \n
    clean_body, spans = strip_inline_and_collect_spans(text_body)
    final_parts.append((clean_body + '\n', para_styles, spans))

# Build the clean plain text (no markdown markers)
plain_text = ''.join(p[0] for p in final_parts)

# First batchUpdate: insert all plain text at once
insert_requests = [
    {
        'insertText': {
            'location': {'index': insert_index},
            'text': plain_text
        }
    }
]

# Second pass: compute formatting requests by tracking character positions
formatting_requests = []
current_pos = insert_index

for clean_text, styles, inline_spans in final_parts:
    start = current_pos
    end = current_pos + len(clean_text)

    # Paragraph-level styles
    if 'heading' in styles:
        level = styles['heading']
        style_name = f'HEADING_{level}'
        formatting_requests.append({
            'updateParagraphStyle': {
                'range': {'startIndex': start, 'endIndex': end},
                'paragraphStyle': {'namedStyleType': style_name},
                'fields': 'namedStyleType'
            }
        })

    if styles.get('bullet'):
        formatting_requests.append({
            'createParagraphBullets': {
                'range': {'startIndex': start, 'endIndex': end - 1},
                'bulletPreset': 'BULLET_DISC_CIRCLE_SQUARE'
            }
        })

    if styles.get('numbered'):
        formatting_requests.append({
            'createParagraphBullets': {
                'range': {'startIndex': start, 'endIndex': end - 1},
                'bulletPreset': 'NUMBERED_DECIMAL_ALPHA_ROMAN'
            }
        })

    # Inline formatting — positions are relative to start of this segment
    for style_type, span_start, span_end in inline_spans:
        abs_start = start + span_start
        abs_end = start + span_end
        if abs_end <= abs_start:
            continue
        if style_type == 'bold':
            formatting_requests.append({
                'updateTextStyle': {
                    'range': {'startIndex': abs_start, 'endIndex': abs_end},
                    'textStyle': {'bold': True},
                    'fields': 'bold'
                }
            })
        elif style_type == 'italic':
            formatting_requests.append({
                'updateTextStyle': {
                    'range': {'startIndex': abs_start, 'endIndex': abs_end},
                    'textStyle': {'italic': True},
                    'fields': 'italic'
                }
            })
        elif style_type == 'code':
            formatting_requests.append({
                'updateTextStyle': {
                    'range': {'startIndex': abs_start, 'endIndex': abs_end},
                    'textStyle': {'weightedFontFamily': {'fontFamily': 'Courier New'}},
                    'fields': 'weightedFontFamily'
                }
            })

    current_pos = end

# Write both request lists to the payload file
output = {
    'insert_requests': insert_requests,
    'formatting_requests': formatting_requests
}
json.dump(output, open('/tmp/gdrive-md-payload.json', 'w'))
print(f'MD_ENGINE_OK:{len(plain_text)}:{len(formatting_requests)}')
PYEOF
```

**Verify output**: The last line of stdout must start with `MD_ENGINE_OK:`. Parse the colon-separated values for diagnostics (total characters inserted, number of formatting requests).

> **Implementation note**: The engine correctly handles inline formatting. The `strip_inline_and_collect_spans` function strips `**`, `*`, and `` ` `` markers from the inserted text and tracks exact character positions for formatting requests. The result is clean text in the document with bold, italic, and code formatting applied at the correct positions. Structural formatting (headings, bullets) is also handled correctly.

> **Link support**: Markdown links `[text](url)` require the `updateTextStyle` request with a `link` field. The implementation should strip the `[`, `]`, `(`, `)` characters from the plain text, keep only the display text, and apply `{'link': {'url': url}}` to the display text range. This is omitted from the reference implementation above for brevity but must be handled in production.

---

## Step 10a — Append Doc (with Markdown formatting)

**Trigger**: `$ARGUMENTS` starts with `append ` and does **not** start with `append sheet ` (sheet appends are handled in `write-sheets.md`). The URL must point to a Google Docs document.

### Parse arguments

Pattern: `append <doc-url> <content>`

- Extract `document_id` from URL using regex `/\/d\/([^/?#]+)/`
- `content` = everything after the URL (trim one leading space)

---

### Step 10a.1 — Get insert position

Same as Step 9.1. Fetch document body and find the maximum `endIndex`.

```bash
curl -s -m 15 \
  "https://docs.googleapis.com/v1/documents/{document_id}?fields=body.content" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors identically to Step 9.1 (401/403/404/non-200).

**On HTTP 200**: Compute `insert_index = endIndex - 1`. This is where new content will be appended. If `insert_index < 1`, set `insert_index = 1`.

---

### Step 10a.2 — Detect Markdown

Apply the same Markdown detection logic as Step 9:

Check `content` for: `# `, `## `, `**`, `*`, `` ` ``, `[`, `- `, `1. `

- None found → plain text path (Step 10a.3)
- Any found → Markdown path (Step 10a.4)

---

### Step 10a.3 — Append plain text

**Before running the script**, write the content to a temp file to avoid shell injection:
```bash
printf '%s' "CONTENT" > /tmp/gdrive-content.txt
```
Replace `CONTENT` with the actual content, properly shell-quoted.

Prepend a newline to `content` so the appended text starts on a new line:

```bash
python3 -c "
import json
content = '\n' + open('/tmp/gdrive-content.txt').read()
insert_index = INSERT_INDEX_PLACEHOLDER
payload = {'requests': [
    {'insertText': {'location': {'index': insert_index}, 'text': content}}
]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Verify output is `PAYLOAD_WRITTEN`.

POST to batchUpdate:

```bash
curl -s -m 30 \
  -X POST \
  "https://docs.googleapis.com/v1/documents/{document_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- HTTP 401 → Token refresh (Step 4b), retry once.
- HTTP 403 → `❌ No write access to this document.`
- HTTP 404 → `❌ Document not found.`
- Non-200 → `❌ Failed to append to document (HTTP {code}).`

**On HTTP 200**, respond:
```
✅ Content appended!
URL: https://docs.google.com/document/d/{document_id}/edit
```

---

### Step 10a.4 — Append with Markdown

**No delete step** — this is an append, not a replace.

Set `insert_index` to the value computed in Step 10a.1.

Prepend `\n` to `content` before passing to the Markdown Engine so the appended block starts on a new line.

Call **Step 9M** (Markdown Engine) with:
- `content` = `'\n' + original_content`
- `insert_index` = value from Step 10a.1

After Step 9M completes:

1. Read `insert_requests` from `/tmp/gdrive-md-payload.json` and POST to batchUpdate.
2. Read `formatting_requests` from the same file. If non-empty, POST in a second batchUpdate call.
3. Handle errors for both calls with the standard pattern.

**On success**, respond:
```
✅ Content appended (with markdown formatting)!
URL: https://docs.google.com/document/d/{document_id}/edit
```

---

## Step 11 — Find/Replace in Doc

**Trigger**: `$ARGUMENTS` matches the pattern `replace <doc-url> <find-text> with <replace-text>`.

### Parse arguments

- Extract `document_id` from the URL using regex `/\/d\/([^/?#]+)/`
- `find_text` = substring between the URL and ` with ` (trim surrounding whitespace)
- `replace_text` = everything after ` with ` (trim leading whitespace)

Example:
```
replace https://docs.google.com/document/d/1BxiMVs.../edit Hello with World
```
- `find_text` = `Hello`
- `replace_text` = `World`

**Edge cases**:
- If ` with ` does not appear in the arguments after the URL, respond: `❌ Invalid syntax. Use: replace <doc-url> <find> with <replace>`
- If `find_text` is empty, respond: `❌ Find text cannot be empty.`

### Generate payload

```bash
python3 -c "
import json
find_text = '''FIND_PLACEHOLDER'''
replace_text = '''REPLACE_PLACEHOLDER'''
payload = {
    'requests': [{
        'replaceAllText': {
            'containsText': {'text': find_text, 'matchCase': True},
            'replaceText': replace_text
        }
    }]
}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Verify output is `PAYLOAD_WRITTEN`.

### POST to batchUpdate

```bash
curl -s -m 30 \
  -X POST \
  "https://docs.googleapis.com/v1/documents/{document_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Handle errors

- HTTP 401 → Token refresh (Step 4b), retry once.
- HTTP 403 → `❌ No write access to this document.`
- HTTP 404 → `❌ Document not found.`
- Non-200 → `❌ Find/replace failed (HTTP {code}).`

### Parse success response

On HTTP 200, parse the response JSON body. Extract:

```
replies[0].replaceAllText.occurrencesChanged
```

If the field is absent or `null`, treat occurrences as `0`.

**Respond**:
```
✅ Find/replace complete!
Found and replaced: {N} occurrence(s)
Find:    "{find_text}"
Replace: "{replace_text}"
URL: https://docs.google.com/document/d/{document_id}/edit
```

If `N == 0`, add a note: `(The search text was not found in the document.)`

---

## Step 12 — Insert Image in Doc

**Trigger**: `$ARGUMENTS` matches `insert image <doc-url> <image-url>`.

### Parse arguments

- Extract `document_id` from `doc-url` using regex `/\/d\/([^/?#]+)/`
- `image_url` = the last whitespace-delimited token in `$ARGUMENTS`

**Validate image URL**:
- Must start with `http://` or `https://`
- Must appear to be a URL (contains a domain)
- Supported formats: PNG, JPEG, GIF (the Google Docs API enforces this server-side)
- Maximum image size: 50 MB (enforced server-side)
- The URL must be publicly accessible — Google's servers fetch the image, not the user's browser

If the URL is invalid, respond: `❌ Invalid image URL. Provide a publicly accessible https:// URL to a PNG, JPEG, or GIF image.`

### Get document end index

Run Step 9.1 to fetch `end_minus_1`. This is used as the insert location so the image is added at the end of the document.

### Generate payload

```bash
python3 -c "
import json
image_url = '''IMAGE_URL_PLACEHOLDER'''
end_index = END_INDEX_PLACEHOLDER
payload = {
    'requests': [{
        'insertInlineImage': {
            'location': {'index': end_index},
            'uri': image_url,
            'objectSize': {
                'height': {'magnitude': 300, 'unit': 'PT'},
                'width': {'magnitude': 400, 'unit': 'PT'}
            }
        }
    }]
}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Verify output is `PAYLOAD_WRITTEN`.

### POST to batchUpdate

```bash
curl -s -m 60 \
  -X POST \
  "https://docs.googleapis.com/v1/documents/{document_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Note: use a 60-second timeout (`-m 60`) as image fetching can take longer than text operations.

### Handle errors

- HTTP 401 → Token refresh (Step 4b), retry once.
- HTTP 403 → `❌ No write access to this document.`
- HTTP 400 → `❌ Invalid image URL or format. The URL must be publicly accessible and the image must be PNG, JPEG, or GIF under 50 MB.`
- HTTP 404 → `❌ Document not found.`
- Non-200 → `❌ Failed to insert image (HTTP {code}).`

### On HTTP 200

Respond:
```
✅ Image inserted!
URL: https://docs.google.com/document/d/{document_id}/edit
```

---

## Step 13 — Insert Table in Doc

**Trigger**: `$ARGUMENTS` matches `insert table <doc-url> <rows>x<cols>` (e.g. `insert table https://... 3x4`).

### Parse arguments

- Extract `document_id` from URL using regex `/\/d\/([^/?#]+)/`
- Find the `<rows>x<cols>` token using regex `(\d+)x(\d+)` (case-insensitive `x`)
- Parse `rows` and `cols` as integers

**Validate**:
- Both `rows` and `cols` must be integers.
- `rows` must be between 1 and 100 (inclusive).
- `cols` must be between 1 and 100 (inclusive).

If validation fails:
- Not integers → `❌ Invalid table dimensions. Use format: <rows>x<cols> (e.g. 3x4)`
- Out of range → `❌ Table dimensions must be between 1 and 100 for both rows and columns.`

If `<rows>x<cols>` token is missing from arguments → `❌ Missing table dimensions. Use: insert table <doc-url> <rows>x<cols>`

### Get document end index

Run Step 9.1 to fetch `end_minus_1`. The table will be inserted at this position (end of document).

### Generate payload

```bash
python3 -c "
import json
rows = ROWS_PLACEHOLDER
cols = COLS_PLACEHOLDER
end_index = END_INDEX_PLACEHOLDER
payload = {
    'requests': [{
        'insertTable': {
            'rows': rows,
            'columns': cols,
            'location': {'index': end_index}
        }
    }]
}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Verify output is `PAYLOAD_WRITTEN`.

### POST to batchUpdate

```bash
curl -s -m 30 \
  -X POST \
  "https://docs.googleapis.com/v1/documents/{document_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

### Handle errors

- HTTP 401 → Token refresh (Step 4b), retry once.
- HTTP 403 → `❌ No write access to this document.`
- HTTP 404 → `❌ Document not found.`
- Non-200 → `❌ Failed to insert table (HTTP {code}).`

### On HTTP 200

Respond:
```
✅ Table inserted ({rows}×{cols})!
URL: https://docs.google.com/document/d/{document_id}/edit
```

---

## Error Handling Reference

The following standard error handling applies to all batchUpdate calls in this file. Always extract the HTTP code from the `__GDRIVE_HTTP__` suffix before parsing the JSON body.

| HTTP Code | Action |
|-----------|--------|
| 200 | Success — parse response and respond to user |
| 401 | Run token refresh (Step 4b in SKILL.md), retry the request once. If still 401, respond: `❌ Authentication failed. Run: /gdrive-reader auth` |
| 403 | `❌ No write access to this document. Check sharing settings.` |
| 404 | `❌ Document not found. Verify the URL is correct.` |
| 400 | Parse the error message from the response JSON (`error.message`) and include it in the user-facing error. |
| 429 | `❌ Google API rate limit hit. Wait 60 seconds and try again.` |
| 5xx | `❌ Google API server error (HTTP {code}). Try again in a moment.` |
| Other | `❌ Unexpected error (HTTP {code}). Check the document URL and your permissions.` |

---

## Payload File Conventions

| File | Used by |
|------|---------|
| `/tmp/gdrive-payload.json` | All simple (non-markdown) batchUpdate payloads |
| `/tmp/gdrive-md-payload.json` | Markdown Engine output (insert_requests + formatting_requests) |

These files are temporary and may be overwritten between operations. Do not rely on their contents persisting across steps.

---

## Summary of Steps in This File

| Step | Operation | Trigger |
|------|-----------|---------|
| 9 | Write Doc (overwrite) | `write <doc-url> <content>` |
| 9.1 | Get document length | (internal, called by 9 and 10a) |
| 9.2 | Overwrite with plain text | (internal, no markdown detected) |
| 9.3 | Overwrite with markdown | (internal, markdown detected) |
| 9M | Markdown Engine | (internal, called by 9.3 and 10a.4) |
| 10a | Append Doc | `append <doc-url> <content>` |
| 10a.1 | Get insert position | (internal, called by 10a) |
| 10a.2 | Detect markdown | (internal) |
| 10a.3 | Append plain text | (internal, no markdown detected) |
| 10a.4 | Append with markdown | (internal, markdown detected) |
| 11 | Find/Replace in Doc | `replace <doc-url> <find> with <replace>` |
| 12 | Insert Image | `insert image <doc-url> <image-url>` |
| 13 | Insert Table | `insert table <doc-url> <rows>x<cols>` |
