# Drive Meta-Operations Reference

This reference file documents Google Drive meta-operations: comments, delete, rename, and move.

**Token placeholder:** Use `{token}` as the Bearer token in all requests.

**HTTP response handling:** All curl commands use `-w "\n__GDRIVE_HTTP__%{http_code}"`. Extract the HTTP status code from the last line of output.

**File ID extraction:** Extract a file ID from any Google Drive/Docs/Sheets/Slides URL using one of these patterns:
- `/\/d\/([^/?#]+)/`
- `/\/file\/d\/([^/?#]+)/`
- `/id=([^&]+)/`

**401 errors:** Always redirect to Step 4b (token refresh) in the parent SKILL.md.

---

## Step 29 — List Comments

Invoked when `$ARGUMENTS` matches `comments <url>`.

**Parse:** Extract `file_id` from the URL using the regex patterns above.

```bash
curl -s -m 30 -G \
  "https://www.googleapis.com/drive/v3/files/{file_id}/comments" \
  --data-urlencode "fields=comments(id,content,author,createdTime,resolved,replies(content,author,createdTime))" \
  --data-urlencode "pageSize=50" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have access to this file.` |
| 404 | Respond: `❌ File not found.` |
| other non-200 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 200 — Format output:**

```
Comments on {file_id} ({N} total):

**[{comment_id}]** {author.displayName} — {createdTime}
{content}
  ↳ {reply_author}: {reply_content}   (for each reply)
  ✅ Resolved   (if resolved: true)

---
```

Repeat the block above for each comment. If the `comments` array is empty or missing:

```
💬 No comments on this file.
```

---

## Step 30 — Add Comment

Invoked when `$ARGUMENTS` matches `comment <url> <text>`.

**Parse:** Extract `file_id` from the URL and `text` as everything after the URL (trimmed).

Write the JSON payload safely using Python3 to avoid shell escaping issues:

```bash
python3 -c "
import json
content = {text_as_python_string}
json.dump({'content': content}, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Then POST the comment:

```bash
curl -s -m 30 -X POST \
  "https://www.googleapis.com/drive/v3/files/{file_id}/comments?fields=id,content,author,createdTime" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have write access to this file.` |
| 404 | Respond: `❌ File not found.` |
| other non-200 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 200 or 201:** Extract `id` from the response JSON.

Respond:

```
✅ Comment added!
ID: {comment_id}
Text: {text}
```

---

## Step 31 — Reply to Comment

Invoked when `$ARGUMENTS` matches `reply <url> <comment-id> <text>`.

**Parse:** Extract `file_id` from the URL, `comment_id` as the second argument, and `text` as all remaining content (trimmed).

Write the JSON payload using Python3:

```bash
python3 -c "
import json
content = {text_as_python_string}
json.dump({'content': content, 'verb': 'reply'}, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Then POST the reply:

```bash
curl -s -m 30 -X POST \
  "https://www.googleapis.com/drive/v3/files/{file_id}/comments/{comment_id}/replies?fields=id,content,author" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have write access to this file.` |
| 404 | Respond: `❌ File or comment not found.` |
| other non-200 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 200:** Respond:

```
✅ Reply added to comment {comment_id}.
```

---

## Step 32 — Resolve Comment

Invoked when `$ARGUMENTS` matches `resolve <url> <comment-id>`.

**Parse:** Extract `file_id` from the URL and `comment_id` as the second argument.

First, get the comment's current content (required by the PATCH endpoint):

```bash
curl -s -m 15 \
  "https://www.googleapis.com/drive/v3/files/{file_id}/comments/{comment_id}?fields=content" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Extract `content` from the response (needed to include in PATCH body — Drive API v3 requires it).

Build the PATCH payload with Python3:

```bash
python3 -c "
import json
current_content = {current_content_as_python_string}
json.dump({'content': current_content, 'resolved': True}, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

PATCH the comment to mark it resolved:

```bash
curl -s -m 30 -X PATCH \
  "https://www.googleapis.com/drive/v3/files/{file_id}/comments/{comment_id}?fields=id,resolved" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

> **Note:** Drive API v3 requires the `content` field in the PATCH body alongside `resolved: true`. Using `verb: "resolve"` via the replies endpoint (a Drive API v2 pattern) does **not** work in v3.

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have write access to this file.` |
| 404 | Respond: `❌ File or comment not found.` |
| other non-200 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 200:** Respond:

```
✅ Comment {comment_id} resolved.
```

---

## Step 33 — Delete File

Invoked when `$ARGUMENTS` matches `delete <url>`.

**Parse:** Extract `file_id` from the URL using the regex patterns above.

### Step 33.1 — Get file metadata

Fetch the file name and MIME type before asking for confirmation:

```bash
curl -s -m 15 \
  "https://www.googleapis.com/drive/v3/files/{file_id}?fields=name,mimeType,webViewLink&supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Extract `name`, `mimeType`, and `webViewLink` from the response.

Handle errors: 401 → Step 4b, 403 → `❌ No access to this file.`, 404 → `❌ File not found.`

### Step 33.2 — Ask for confirmation (REQUIRED — do not skip)

```
⚠️ Are you sure you want to permanently delete "{name}" ({mimeType})?
URL: {webViewLink}
This action cannot be undone. Reply "yes" to confirm.
```

Wait for the user's reply. If the reply is anything other than `yes` (case-insensitive):

```
❌ Deletion cancelled.
```

Stop here — do not proceed.

### Step 33.3 — Delete

```bash
curl -s -m 30 -X DELETE \
  "https://www.googleapis.com/drive/v3/files/{file_id}?supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have permission to delete this file.` |
| 404 | Respond: `❌ File not found.` |
| other non-204 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 204 (success):** The Drive API returns 204 No Content on a successful delete, not 200.

Respond:

```
✅ "{name}" deleted permanently.
```

---

## Step 34 — Rename File

Invoked when `$ARGUMENTS` matches `rename <url> <new-name>`.

**Parse:** Extract `file_id` from the URL and `new_name` as everything after the URL (trimmed).

Write the JSON payload using Python3:

```bash
python3 -c "
import json
name = {new_name_as_python_string}
json.dump({'name': name}, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"
```

Then PATCH the file:

```bash
curl -s -m 30 -X PATCH \
  "https://www.googleapis.com/drive/v3/files/{file_id}?fields=id,name&supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have write permission for this file.` |
| 404 | Respond: `❌ File not found.` |
| other non-200 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 200:** Extract the new `name` from the response JSON.

Respond:

```
✅ File renamed to "{new_name}".
URL: {original_url}
```

---

## Step 35 — Move File

Invoked when `$ARGUMENTS` matches `move <url> to <folder-url>`.

**Parse:**
- Extract `file_id` from the first URL using the file ID regex patterns.
- Extract `folder_id` from the folder URL using the regex `/\/folders\/([^/?#]+)/`.

### Step 35.1 — Get current parent(s)

```bash
curl -s -m 15 \
  "https://www.googleapis.com/drive/v3/files/{file_id}?fields=parents&supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Extract the `parents` array from the response. Join all values with commas → `{old_parents}`.

Handle errors: 401 → Step 4b, 403 → `❌ No access to this file.`, 404 → `❌ File not found.`

### Step 35.2 — Move

```bash
curl -s -m 30 -X PATCH \
  "https://www.googleapis.com/drive/v3/files/{file_id}?addParents={folder_id}&removeParents={old_parents}&supportsAllDrives=true&fields=id,name,parents" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{}' \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**

| HTTP Code | Action |
|-----------|--------|
| 401 | Go to Step 4b (token refresh) |
| 403 | Respond: `❌ You do not have permission on the file or target folder.` |
| 404 | Respond: `❌ File or destination folder not found.` |
| other non-200 | Respond: `❌ Unexpected error (HTTP {code}). Raw response: {body}` |

**On 200:** Respond:

```
✅ File moved successfully.
New location: {folder-url}
```
