### Step 3 — Detect type via Drive API metadata

For generic Drive URLs, fetch metadata to determine the file type:

```bash
curl -s -m 30 -G \
  "https://www.googleapis.com/drive/v3/files/{id}" \
  --data-urlencode "fields=id,name,mimeType,size" \
  --data-urlencode "supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Extract the HTTP code from the last line (after `__GDRIVE_HTTP__`). The JSON body is everything before that line.

- **401** → Go to Step 4b (expired token)
- **403** → Respond:
  ```
  ❌ No access to the file. Verify that the active account has permission to view this document.
  ```
- **404** → Respond:
  ```
  ❌ File not found. Check the URL is correct and the file hasn't been deleted.
  ```
- **Other non-200** → Respond:
  ```
  ❌ Unexpected API response (HTTP {code}). Check the URL is valid.
  ```
- **200** → Parse the JSON body and route by `mimeType`:
  - `application/vnd.google-apps.document` → export as `md`, go to **Step 4** (then Step 4d)
  - `application/vnd.google-apps.spreadsheet` → go to **Step 4a** (with no gid)
  - `application/vnd.google-apps.presentation` → go to **Step 4c**
  - `application/pdf` → Download to `/tmp/gdrive-{id}.pdf`, then use Read tool on that file, skip to Step 7
  - `image/*` → Derive extension from mimeType: `image/png`→`.png`, `image/jpeg`→`.jpg`, `image/gif`→`.gif`, `image/webp`→`.webp`, `image/svg+xml`→`.svg`, all others→`.img`. Download and read:
    ```bash
    curl -sL -m 60 \
      "https://www.googleapis.com/drive/v3/files/{id}?alt=media&supportsAllDrives=true" \
      -H "Authorization: Bearer {token}" \
      -o "/tmp/gdrive-{id}.{ext}"
    echo "EXIT:$?"
    ```
    If exit code is non-zero → respond: `❌ Failed to download image.`
    Otherwise → use the **Read tool** on `/tmp/gdrive-{id}.{ext}` and proceed to Step 7.
  - Any other binary type → Respond:
    ```
    ❌ This file is a binary type ({mimeType}) and cannot be exported as text.
    ```

**For PDF download:**
```bash
curl -sL -m 60 \
  "https://www.googleapis.com/drive/v3/files/{id}?alt=media&supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -o "/tmp/gdrive-{id}.pdf"
echo "EXIT:$?"
```
If exit code is non-zero, respond: `❌ Failed to download PDF.`
Otherwise, use the **Read tool** on `/tmp/gdrive-{id}.pdf` and return the content.

---

### Step 4 — Export document content

Build the export URL and run with Bash:

```bash
curl -sL -m 30 \
  "https://docs.google.com/{type}/d/{file_id}/export?format={fmt}{gid_param}" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Where:
- `{type}` is `document`, `spreadsheets`, or `presentation`
- `{fmt}` is `md`, `csv`, or `txt`
- `{gid_param}` is `&gid={gid}` only for Sheets (e.g. `&gid=0` or `&gid=123456`)

Extract the HTTP code from the last line (after `__GDRIVE_HTTP__`).

- **401** → Go to Step 4b (expired token)
- **403** → Respond:
  ```
  ❌ No access to the file. Verify that the active account has permission.
  ```
- **404** → Respond:
  ```
  ❌ File not found. Check the URL is correct.
  ```
- **429** → Respond:
  ```
  ⚠️ Rate limited by Google API. Wait a moment and try again.
  ```
- **200** → Content is everything except the last `__GDRIVE_HTTP__200` line.
  - If format was `md` (Docs) → continue to **Step 4d**.
  - Otherwise → proceed to Step 7.

> ⚠️ **IMPORTANT:** Always use the direct export URL (format above), **never** the Drive API v3 endpoint (`/drive/v3/files/{id}/export`). The v3 API can return 404 on some files even with correct permissions. The direct export URL always works.

---

### Step 4a — Sheets tab discovery

Before exporting a spreadsheet, determine which tab to export.

**If the URL contained `#gid=N`** (extracted in Step 2 or Step 3): proceed directly to **Step 4** with that `gid` value. No tab listing needed.

**If no gid was found**, call the Sheets API:

```bash
curl -s -m 15 \
  "https://sheets.googleapis.com/v4/spreadsheets/{id}?fields=properties.title,sheets.properties(sheetId,title,index,sheetType,hidden)" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- **401** → Step 4b
- **Non-200** (including 403, network errors) → Fallback: prepend `⚠️ No tab ID (gid) found in URL — exporting first tab (gid=0). Use the full URL with \`#gid=N\` to export a specific tab.` and go to Step 4 with `gid=0`.

**On 200**, parse the JSON:
- Filter tabs: keep only those with `sheetType == "GRID"` and `hidden` not `true`
- If no visible GRID tabs found → fallback to Step 4 with `gid=0`
- Select `gid` = `sheetId` of the first visible GRID tab (lowest `index`)
- Count total tabs and hidden tabs for the notice

If the spreadsheet has **more than 1 tab total**, store this notice to prepend to the output:
```
⚠️ This spreadsheet has {N_visible} visible tab(s) ({N_hidden} hidden). Exporting "{first_tab_title}" (gid={gid}).

| Tab | GID | Type |
|-----|-----|------|
| {name} | {sheetId} | Grid |
...

To export another tab: /gdrive-reader <url>#gid={gid}
```
Only show visible GRID tabs in the table (max 20 rows; if more, truncate with `...and {N} more`).

Proceed to **Step 4** with the selected `gid`.

---

### Step 4b — Handle expired token (401)

If you received HTTP 401 in any call:

1. Get a fresh token:
```bash
gcloud auth print-access-token
```

2. Retry the original call with the new token.

3. If it fails again with 401 → Respond:
```
❌ Token expired and could not be renewed.
Run: gcloud auth login --enable-gdrive-access
```

---

### Step 4c — Slides structured export

First, get the gcloud project ID required by the Slides API:

```bash
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
echo "PROJECT:${PROJECT_ID}"
```

If `PROJECT_ID` is empty, set it to an empty string (the header will still be sent, just with no value — this is acceptable for personal gcloud credentials).

Call the Slides API with a fields filter:

```bash
curl -s -m 30 \
  "https://slides.googleapis.com/v1/presentations/{id}?fields=title,slides(objectId,pageElements(objectId,shape(text(textElements(textRun(content))))),slideProperties(notesPage(notesProperties(speakerNotesObjectId),pageElements(objectId,shape(text(textElements(textRun(content))))))))" \
  -H "Authorization: Bearer {token}" \
  -H "x-goog-user-project: ${PROJECT_ID}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- **401** → Step 4b
- **403** or any non-200 → Fallback to text export with warning:
  ```
  ⚠️ Slides API not accessible (HTTP {code}). Falling back to plain text export.
  ```
  Go to **Step 4** with format `txt`.
- **200** → Parse JSON. If `slides` array has **more than 50 elements** → fallback:
  ```
  ⚠️ Presentation has {N} slides (>50). Using plain text export to avoid oversized response.
  ```
  Go to **Step 4** with format `txt`.

**Format the structured output:**

For each slide (1-indexed):
1. Extract slide text: concatenate all non-null `content` values from `pageElements[].shape.text.textElements[].textRun.content`. Trim trailing whitespace but preserve internal newlines.
2. Extract speaker notes: each slide has `slideProperties.notesPage`. Find the `pageElements` entry whose `objectId` matches `slideProperties.notesPage.notesProperties.speakerNotesObjectId`. Extract its text the same way. Trim whitespace. If empty → no notes block.

Output structure:
```
# {title} ({N} slides)

---
## Slide 1

{slide_text_content}

> 📝 **Speaker Notes:** {notes_text}

---
## Slide 2

{slide_text_content}

---
```
- Omit the notes line entirely if notes are empty/whitespace for that slide.
- Omit the text body if a slide has no text content (just show the `## Slide N` header and `---`).

After building the text output, check for visual descriptions (**Step 4c-vision**):

**Primary: Slides API thumbnails (no dependencies required)**

If slide count ≤ 10, attempt to get thumbnails via the Slides API:

```bash
curl -s -m 30 \
  "https://slides.googleapis.com/v1/presentations/{id}/pages/{slide_object_id}/thumbnail?thumbnailProperties.thumbnailSize=LARGE" \
  -H "Authorization: Bearer {token}" \
  -H "x-goog-user-project: ${PROJECT_ID}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

This returns JSON with `contentUrl` (a temporary public URL to a PNG thumbnail).

For each slide N (1 to {N_slides}):
1. Use the slide's `objectId` from the Slides API response
2. Call the thumbnail API above
3. On 200: extract `contentUrl` from JSON
4. Download the thumbnail:
   ```bash
   curl -sL -m 30 \
     "{contentUrl}" \
     -o "/tmp/gdrive-thumb-{id}-{N}.png"
   echo "EXIT:$?"
   ```
5. If download succeeds → use the **Read tool** on `/tmp/gdrive-thumb-{id}-{N}.png` and insert after that slide's text block:
   ```
   🖼️ **Visual:** {Claude's description of what appears in the slide image}
   ```
6. If any thumbnail fails → skip vision for remaining slides, continue with text-only

**Fallback: pdftoppm (if thumbnails fail and pdftoppm is available)**

```bash
command -v pdftoppm >/dev/null 2>&1 && echo "PDFTOPPM_AVAILABLE" || echo "PDFTOPPM_UNAVAILABLE"
```

**If `PDFTOPPM_AVAILABLE` and thumbnails failed and slide count ≤ 10:**

1. Export the presentation as PDF:
   ```bash
   curl -sL -m 60 \
     "https://docs.google.com/presentation/d/{id}/export?format=pdf" \
     -H "Authorization: Bearer {token}" \
     -o "/tmp/gdrive-slides-{id}.pdf"
   echo "EXIT:$?"
   ```
   If exit code is non-zero → skip vision, proceed to Step 7 with text-only output.

2. Convert PDF pages to PNGs:
   ```bash
   pdftoppm -png -r 150 -l {N_slides} "/tmp/gdrive-slides-{id}.pdf" "/tmp/gdrive-slide-{id}"
   echo "EXIT:$?"
   ```
   This creates `/tmp/gdrive-slide-{id}-1.png`, `/tmp/gdrive-slide-{id}-2.png`, etc.
   If exit code is non-zero → skip vision, proceed to Step 7 with text-only output.

3. For each slide N (1 to {N_slides}), use the **Read tool** on `/tmp/gdrive-slide-{id}-{N}.png` and insert after that slide's text block:
   ```
   🖼️ **Visual:** {Claude's description of what appears in the slide image}
   ```

**If both thumbnail API and pdftoppm are unavailable or slide count > 10:** Proceed to Step 7 with text-only output (no `🖼️ Visual:` sections).

---

### Step 4d — Docs image URL enrichment + visual interpretation

After receiving the Markdown export from Step 4, check if it contains `![][image`:

**If no image placeholders found** → proceed to Step 7 directly.

**If image placeholders are present**, call the Docs API:

```bash
curl -s -m 30 \
  "https://docs.googleapis.com/v1/documents/{id}?fields=inlineObjects" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- **401** → Step 4b
- **Non-200** → Skip enrichment. Append to the markdown:
  ```

  > ⚠️ {N} image(s) could not be resolved (Docs API unavailable).
  ```
  Proceed to Step 7 with original content.

**On 200**, parse the JSON:
- The `inlineObjects` field is a map: keys are `inlineObjectId`, values contain `inlineObjectProperties.embeddedObject.imageProperties.contentUri`.
- Collect `contentUri` values in the order the keys appear in the response (they are typically alphabetical by inlineObjectId).
- Replace placeholders sequentially: `![][image1]` → `![image]({contentUri_1})`, `![][image2]` → `![image]({contentUri_2})`, etc.
- If the count of placeholders exceeds available `contentUri` values, leave the remaining placeholders as-is.

**Visual interpretation of embedded images** (up to 10 images):

After resolving `contentUri` values, download each image (up to 10) and interpret visually:

```bash
curl -sL -m 30 \
  "{contentUri}" \
  -H "Authorization: Bearer {token}" \
  -o "/tmp/gdrive-img-{doc_id}-{N}.png"
echo "EXIT:$?"
```

For each successfully downloaded image:
1. Use the **Read tool** on `/tmp/gdrive-img-{doc_id}-{N}.png`
2. After the image's markdown reference in the output, insert:
   ```
   > Image {N}: {Claude's description of the image content}
   ```

If more than 10 images → process first 10 only, add note: `> ⚠️ {N-10} additional image(s) not interpreted (limit: 10).`

Proceed to Step 7 with the enriched content including visual descriptions.

---

### Step 5 — Search files

Invoked when `$ARGUMENTS` starts with `search `.

Extract the query (everything after `"search "`).

> ⚠️ **Sanitize the query**: Before interpolating `{query}` into the curl command, replace every single quote (`'`) with `\'` to prevent Drive API query syntax errors.

Run:

```bash
curl -s -m 30 -G \
  'https://www.googleapis.com/drive/v3/files' \
  --data-urlencode "q=name contains '{query}' and trashed = false" \
  --data-urlencode "fields=files(id,name,mimeType,modifiedTime,webViewLink)" \
  --data-urlencode "pageSize=20" \
  --data-urlencode "orderBy=modifiedTime desc" \
  --data-urlencode "includeItemsFromAllDrives=true" \
  --data-urlencode "supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- **401** → Step 4b
- **429** → `⚠️ Rate limited. Wait a moment and try again.`
- **Non-200** → `❌ Search failed (HTTP {code}).`
- **200** → Parse JSON and format results.

Format output:
```
Search results for: "{query}"
⚠️ Note: Google Drive search uses prefix matching — "doc" finds "document" but not "mydoc".

| Name | Type | Modified | Link |
|------|------|----------|------|
| ...  | ...  | ...      | ...  |
```

Map mimeType to human-readable type:
- `application/vnd.google-apps.document` → Google Doc
- `application/vnd.google-apps.spreadsheet` → Google Sheet
- `application/vnd.google-apps.presentation` → Google Slides
- `application/vnd.google-apps.folder` → Folder
- `application/pdf` → PDF
- anything else → the raw mimeType

If `files` array is empty → respond: `No files found matching "{query}".`

Proceed to Step 7 with this output.

---

### Step 6 — List folder contents

Invoked when URL matches a folder URL pattern (`/folders/{id}`).

Extract `folder_id` using regex: `/\/folders\/([^/?#]+)/`

Run:

```bash
curl -s -m 30 -G \
  'https://www.googleapis.com/drive/v3/files' \
  --data-urlencode "q='{folder_id}' in parents and trashed = false" \
  --data-urlencode "fields=files(id,name,mimeType,modifiedTime,size,webViewLink)" \
  --data-urlencode "pageSize=100" \
  --data-urlencode "orderBy=name" \
  --data-urlencode "includeItemsFromAllDrives=true" \
  --data-urlencode "supportsAllDrives=true" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Handle errors:
- **401** → Step 4b
- **403** → `❌ No access to this folder.`
- **404** → `❌ Folder not found.`
- **429** → `⚠️ Rate limited. Wait a moment and try again.`
- **Non-200** → `❌ Folder listing failed (HTTP {code}).`
- **200** → Parse JSON and format results.

Format output with type icons:

| Icon | mimeType |
|------|----------|
| 📁 | `application/vnd.google-apps.folder` |
| 📄 | `application/vnd.google-apps.document` |
| 📊 | `application/vnd.google-apps.spreadsheet` |
| 🎞 | `application/vnd.google-apps.presentation` |
| 📑 | `application/pdf` |
| 📎 | everything else |

```
Folder contents (N items):

| Name | Type | Modified | Link |
|------|------|----------|------|
| 📁 Subfolder  | Folder     | 2024-01-15 | [open](...) |
| 📄 My Doc     | Google Doc | 2024-01-10 | [open](...) |
```

If `files` array is empty → respond: `📂 This folder is empty.`

Proceed to Step 7.
