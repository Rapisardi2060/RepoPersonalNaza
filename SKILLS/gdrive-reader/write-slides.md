# Google Slides Write Operations

This reference covers write operations for Google Slides via the Slides API (`slides.googleapis.com`).

**Token placeholder:** `{token}` — Bearer token from parent SKILL.md.
**401 errors:** Always go to Step 4b (token refresh) in the parent SKILL.md.
**Presentation ID:** Extract from URL using regex `/\/d\/([^/?#]+)/`.
**HTTP status extraction:** All curl commands use `-w "\n__GDRIVE_HTTP__%{http_code}"` — extract HTTP code from the last line of the response.

---

## Step 21 — Create Presentation

Invoked when `$ARGUMENTS` matches `create slides <title> [in <folder-url>]`.

**Parse:**
- Extract `title` from arguments.
- Extract optional `folder-url` (pattern: ` in https://...`).

```bash
python3 -c "
import json
title = {title_as_python_string}
payload = {'title': title}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to create presentation (HTTP {code}).`

**On success (200):**
- Extract `presentationId` from the response body.
- Construct URL: `https://docs.google.com/presentation/d/{presentationId}/edit`

**If folder specified:** Move the file using the same pattern as Step 8 in `write-docs.md` — get current parent, then PATCH with `addParents`/`removeParents` via the Drive API.

**Respond:**
```
✅ Presentation created!
Title: {title}
URL:   {url}
Location: {folder-url}   (only if folder was specified)
```

---

## Step 22 — Add Slide

Invoked when `$ARGUMENTS` matches `add slide <url> [after <N>] [layout blank|title|section|titleAndBody|titleOnly]`.

**Parse:**
- Extract `presentation_id` from URL using regex `/\/d\/([^/?#]+)/`.
- Optional `after <N>`: integer slide position (1-based). If omitted, append to end.
- Optional `layout`: defaults to `BLANK`.

**Layout name mapping:**

| User input         | API value         |
|--------------------|-------------------|
| `blank`            | `BLANK`           |
| `title`            | `TITLE`           |
| `section`          | `SECTION_HEADER`  |
| `titleAndBody` or `body` | `TITLE_AND_BODY` |
| `titleOnly`        | `TITLE_ONLY`      |

**Step 22.1 — Get current slide count:**

```bash
curl -s -m 15 \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}?fields=slides.objectId" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Parse the `slides` array length as `slide_count`.

**Determine insertion index:**
- If `after <N>` specified: `insertion_index = N` (0-based; inserts after slide N).
- If not specified: `insertion_index = slide_count` (append to end).

**Step 22.2 — Create slide:**

```bash
python3 -c "
import json
insertion_index = {insertion_index}
layout = {layout_as_python_string}
payload = {'requests': [{'createSlide': {
    'insertionIndex': insertion_index,
    'slideLayoutReference': {'predefinedLayout': layout}
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to add slide (HTTP {code}).`

**On 200:** Extract the new slide's `objectId` from `replies[0].createSlide.objectId`.

**Respond:**
```
✅ Slide added at position {insertion_index + 1}.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```

---

## Step 23 — Delete Slide

Invoked when `$ARGUMENTS` matches `delete slide <url> <N>`.

**Parse:**
- Extract `presentation_id` from URL.
- `N` is 1-based slide number.

**Step 23.1 — Get slide objectId:**

```bash
curl -s -m 15 \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}?fields=slides.objectId" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Extract `slides[N-1].objectId` as `slide_object_id`.

**Step 23.2 — Ask for confirmation:**

```
⚠️ Delete slide {N} from "{presentation_id}"? This cannot be undone. Confirm with yes to proceed.
```

Wait for user confirmation before proceeding.

**Step 23.3 — Delete slide:**

```bash
python3 -c "
import json
slide_object_id = {slide_object_id_as_python_string}
payload = {'requests': [{'deleteObject': {'objectId': slide_object_id}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to delete slide (HTTP {code}).`

**On 200 — Respond:**
```
✅ Slide {N} deleted.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```

---

## Step 24 — Move Slide

Invoked when `$ARGUMENTS` matches `move slide <url> <N> to <position>`.

**Parse:**
- Extract `presentation_id` from URL.
- `N` is the current 1-based slide number.
- `position` is the target 1-based position.

**Step 24.1 — Get slide objectId** (same pattern as Step 23.1).

**Step 24.2 — Move slide:**

```bash
python3 -c "
import json
slide_object_id = {slide_object_id_as_python_string}
new_position = {position} - 1  # Convert to 0-based
payload = {'requests': [{'updateSlidesPosition': {
    'slideObjectIds': [slide_object_id],
    'insertionIndex': new_position
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to move slide (HTTP {code}).`

**On 200 — Respond:**
```
✅ Slide moved to position {position}.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```

---

## Step 25 — Write Text to Slide

Invoked when `$ARGUMENTS` matches `write slide <url> <N> <text>`.

**Parse:**
- Extract `presentation_id` from URL using regex `/\/d\/([^/?#]+)/`.
- Extract slide number `N` (1-based).
- Extract `text` (remainder of arguments after N).

### Step 25.1 — Get slide structure

```bash
curl -s -m 15 \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}?fields=slides(objectId,pageElements(objectId,shape(shapeType,placeholder)))" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Find slide at `slides[N-1]`. To also get the current text length (needed for Step 25.2), use a richer fields query:

```bash
curl -s -m 15 \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}?fields=slides(objectId,pageElements(objectId,shape(shapeType,placeholder,text(textElements(textRun(content))))))" \
  -H "Authorization: Bearer {token}" \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

Scan `slides[N-1].pageElements` for a shape with `shape.placeholder.type` equal to `BODY` or `CENTERED_TEXT`.

- If found: `text_element_id = pageElement.objectId`. Compute `current_text_length` = total length of all `textRun.content` strings in that element (0 if none).
- If not found: create a new text box using the pattern in Step 27, then use the new `objectId` as `text_element_id` and set `current_text_length = 0`.

### Step 25.2 — Insert text

Clears existing text first, then inserts new content:

```bash
python3 -c "
import json
element_id = {element_id_as_python_string}
text = {text_as_python_string}
current_text_length = {current_text_length}  # From Step 25.1: length of existing text (0 if empty)
requests = []
# Only deleteText if there is existing content — empty placeholders have length 0
# and deleteText with startIndex==endIndex==0 returns 400
if current_text_length > 0:
    requests.append({'deleteText': {'objectId': element_id, 'textRange': {'type': 'ALL'}}})
requests.append({'insertText': {'objectId': element_id, 'insertionIndex': 0, 'text': text}})
payload = {'requests': requests}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to write text to slide (HTTP {code}).`

**On 200 — Respond:**
```
✅ Text written to slide {N}.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```

---

## Step 26 — Insert Image to Slide

Invoked when `$ARGUMENTS` matches `insert slide image <url> <N> <image-url>`.

**Parse:**
- Extract `presentation_id` from the presentation URL.
- Extract slide number `N` (1-based).
- Extract `image_url` (the image to embed).

**Step 26.1 — Get slide objectId** (same pattern as Step 23.1, use `slides[N-1].objectId` as `slide_object_id`).

**Step 26.2 — Create image:**

```bash
python3 -c "
import json
slide_id = {slide_object_id_as_python_string}
image_url = {image_url_as_python_string}
# Default position: centered, reasonable size
payload = {'requests': [{'createImage': {
    'url': image_url,
    'elementProperties': {
        'pageObjectId': slide_id,
        'size': {
            'height': {'magnitude': 2000000, 'unit': 'EMU'},
            'width': {'magnitude': 3000000, 'unit': 'EMU'}
        },
        'transform': {
            'scaleX': 1,
            'scaleY': 1,
            'translateX': 1500000,
            'translateY': 1500000,
            'unit': 'EMU'
        }
    }
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- `400` → `❌ Invalid image URL. Must be publicly accessible PNG/JPEG.`
- `403` → `❌ No write access to presentation.`
- Non-`200` → `❌ Failed to insert image (HTTP {code}).`

**On 200 — Respond:**
```
✅ Image inserted on slide {N}.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```

---

## Step 27 — Insert Text Box to Slide

Invoked when `$ARGUMENTS` matches `insert slide textbox <url> <N> <text>`.

**Parse:**
- Extract `presentation_id` from URL.
- Extract slide number `N` (1-based).
- Extract `text` (remainder of arguments after N).

**Step 27.1 — Get slide objectId** (same pattern as Step 23.1, use `slides[N-1].objectId` as `slide_object_id`).

**Step 27.2 — Create text box and insert text:**

```bash
python3 -c "
import json
import uuid
slide_id = {slide_object_id_as_python_string}
text = {text_as_python_string}
box_id = 'textbox_' + str(uuid.uuid4()).replace('-', '')[:8]
payload = {'requests': [
    {'createShape': {
        'objectId': box_id,
        'shapeType': 'TEXT_BOX',
        'elementProperties': {
            'pageObjectId': slide_id,
            'size': {
                'height': {'magnitude': 1000000, 'unit': 'EMU'},
                'width': {'magnitude': 4000000, 'unit': 'EMU'}
            },
            'transform': {
                'scaleX': 1,
                'scaleY': 1,
                'translateX': 1000000,
                'translateY': 2000000,
                'unit': 'EMU'
            }
        }
    }},
    {'insertText': {
        'objectId': box_id,
        'insertionIndex': 0,
        'text': text
    }}
]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print('PAYLOAD_WRITTEN')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to insert text box (HTTP {code}).`

**On 200 — Respond:**
```
✅ Text box added to slide {N}.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```

---

## Step 28 — Format Slide Text

Invoked when `$ARGUMENTS` matches `format slide <url> <N> <format-spec>`.

**Parse:**
- Extract `presentation_id` from URL.
- Extract slide number `N` (1-based).
- Extract `format-spec`: one or more space-separated tokens from: `bold`, `italic`, `size:N`, `color:#RRGGBB`.

**Supported format tokens:**

| Token          | Effect                              |
|----------------|-------------------------------------|
| `bold`         | Bold text                           |
| `italic`       | Italic text                         |
| `size:N`       | Font size in points (e.g. `size:24`) |
| `color:#RRGGBB`| Hex foreground color (e.g. `color:#FF0000`) |

**Step 28.1 — Get slide text element objectId** (same as Step 25.1 — find `BODY` or `CENTERED_TEXT` placeholder).

**Step 28.2 — Apply formatting:**

```bash
python3 -c "
import json
element_id = {element_id_as_python_string}
format_spec = {format_spec_as_python_string}

style = {}
for spec in format_spec.split():
    if spec == 'bold':
        style['bold'] = True
    elif spec == 'italic':
        style['italic'] = True
    elif spec.startswith('size:'):
        style['fontSize'] = {'magnitude': int(spec.split(':')[1]), 'unit': 'PT'}
    elif spec.startswith('color:'):
        hex_color = spec.split(':', 1)[1].lstrip('#')
        style['foregroundColor'] = {'opaqueColor': {'rgbColor': {
            'red': int(hex_color[0:2], 16) / 255,
            'green': int(hex_color[2:4], 16) / 255,
            'blue': int(hex_color[4:6], 16) / 255
        }}}

fields = ','.join(style.keys())
payload = {'requests': [{'updateTextStyle': {
    'objectId': element_id,
    'style': style,
    'fields': fields,
    'textRange': {'type': 'ALL'}
}}]}
json.dump(payload, open('/tmp/gdrive-payload.json', 'w'))
print(f'FORMAT_OK:{fields}')
"

curl -s -m 30 -X POST \
  "https://slides.googleapis.com/v1/presentations/{presentation_id}:batchUpdate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @/tmp/gdrive-payload.json \
  -w "\n__GDRIVE_HTTP__%{http_code}"
```

**Error handling:**
- `401` → Step 4b
- Non-`200` → `❌ Failed to apply formatting (HTTP {code}).`

**On 200 — Respond:**
```
✅ Text formatting applied to slide {N}.
URL: https://docs.google.com/presentation/d/{presentation_id}/edit
```
