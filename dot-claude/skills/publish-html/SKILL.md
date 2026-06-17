---
name: publish-html
description: Generate a shareable public URL for an HTML file by uploading to Google Cloud Storage. Supports upload, listing published files, and setup verification.
argument-hint: "<path-or-gcs-url> [filename] | list [path] | setup"
allowed-tools: Bash, Read, Write, AskUserQuestion
---

# publish-html

User input: <user-input/>

Publish HTML files to a shareable URL via Google Cloud Storage. Uploads to the `meli-bi-data-tmp` bucket, sets public read access, and returns a ready-to-share link. The URL can only be accessed when connected to the MELI VPN. Remembers recently used paths for quick repeat uploads.

## Usage

`/publish-html:publish-html <path-to-html> [filename-override]` — upload an HTML file
`/publish-html:publish-html <gcs-url>` — re-upload an existing file to reset its 7-day expiration
`/publish-html:publish-html list [path]` — list published HTML files in the bucket
`/publish-html:publish-html setup` — verify prerequisites and fix any missing setup

## Instructions

When the user invokes this skill, **always run the Setup check first**. If all checks pass silently, determine the intent from the arguments:

- If the user's intent is to **set up** (the arguments contain "setup", "install", "configure", etc.), run the Setup check in **verbose mode** (print each step's result even if it passes) and then **stop**.
- If the user's intent is to **list** files (the arguments contain "list", or phrases like "show files", "what's published", etc.), follow the **List mode** steps.
- If the first argument is a **GCS URL** (starts with `https://storage.googleapis.com/meli-bi-data-tmp/` or `gs://meli-bi-data-tmp/`), follow the **Re-upload mode** steps.
- Otherwise, follow the **Upload mode** steps.

---

### Setup check

Run this every time the skill is invoked as a **single bash script**. This ensures checks run sequentially and stop at the first failure — never run these as separate commands.

Run:
```bash
# S1. Google Cloud SDK installed
if ! which gsutil >/dev/null 2>&1 || ! which gcloud >/dev/null 2>&1; then
  echo "FAIL:SDK_MISSING"
  exit 1
fi

# S2. GCP project configured
ACTIVE_PROJECT=$(gcloud config get-value project 2>/dev/null)
if [ -z "$ACTIVE_PROJECT" ] || [ "$ACTIVE_PROJECT" = "(unset)" ]; then
  echo "FAIL:NO_PROJECT"
  exit 1
fi

# S3. Quota project set in ADC
ADC_FILE="$HOME/.config/gcloud/application_default_credentials.json"
if [ -f "$ADC_FILE" ]; then
  if ! grep -q '"quota_project_id"' "$ADC_FILE"; then
    echo "FAIL:NO_QUOTA_PROJECT"
    exit 1
  fi
else
  echo "FAIL:NOT_AUTHENTICATED"
  exit 1
fi

# S4. Authenticated
if ! gcloud auth application-default print-access-token >/dev/null 2>&1; then
  echo "FAIL:NOT_AUTHENTICATED"
  exit 1
fi

# S5. Bucket access
if ! gsutil ls gs://meli-bi-data-tmp/ >/dev/null 2>&1; then
  echo "FAIL:NO_BUCKET_ACCESS"
  exit 1
fi

echo "PASS"
```

Interpret the output:

- **`FAIL:SDK_MISSING`** — **ask the user for confirmation** before installing:
  > "Google Cloud SDK is not installed. Install it with `brew install --cask google-cloud-sdk`?"

  If the user confirms, run `brew install --cask google-cloud-sdk`. After install, tell the user to restart their terminal (or run `source "$(brew --prefix)/share/google-cloud-sdk/path.zsh.inc"`) and retry. **Stop**.

- **`FAIL:NO_PROJECT`** — tell the user their `gcloud` has no active project set, and run:
  ```
  gcloud config set project meli-bi-data
  ```
  Then re-run the setup check from the top.

- **`FAIL:NO_QUOTA_PROJECT`** — tell the user their Application Default Credentials don't have a quota project, which causes "Anonymous caller" errors. Run these two commands in sequence:
  ```
  gcloud auth application-default set-quota-project meli-bi-data
  gcloud auth application-default login
  ```
  The second command re-authenticates so the new ADC file includes the quota project. This will open the browser — the user should log in with their `@mercadolibre.com` / `@mercadolivre.com` / `@mercadopago.com.br` account. After login, re-run the setup check from the top. If it still fails, **stop**.

- **`FAIL:NOT_AUTHENTICATED`** — tell the user they need to authenticate. Run these commands in sequence:
  ```
  gcloud config set project meli-bi-data
  gcloud auth application-default set-quota-project meli-bi-data
  gcloud auth application-default login
  ```
  This sets the project context first so the generated credentials include the quota project. The last command will open the browser — the user should log in with their `@mercadolibre.com` / `@mercadolivre.com` / `@mercadopago.com.br` account. After login, re-run the setup check from the top. If it still fails, **stop**.

- **`FAIL:NO_BUCKET_ACCESS`** — tell the user:
  > "Couldn't access the `meli-bi-data-tmp` bucket. This is usually caused by a missing quota project in your credentials. Try running:"
  > ```
  > gcloud config set project meli-bi-data
  > gcloud auth application-default set-quota-project meli-bi-data
  > gcloud auth application-default login
  > ```
  > "If the issue persists after re-authenticating, you may need the `storage.objects.create` permission on the `meli-bi-data` GCP project — ask your GCP project admin to grant it."

  And **stop**.

- **`PASS`** — In normal mode, continue silently. In verbose/setup mode, print "All good — you're ready to publish!" and **stop**.

---

### List mode

#### L1. Determine path & list files

- If the user provided a specific subdirectory (e.g. `maxwell-reports`), use it as `FILTER_PATH` (strip leading/trailing slashes).
- If no path was given, read `~/.claude/skills/publish-html/.recent-paths` and use **all paths listed there** as filters. If the file doesn't exist or is empty, tell the user: "No recent paths found. Specify a path with: `list <path>`" and **stop**.
- Ignore extra words that are not paths (like "all", "files", "published", "by me").

For each `FILTER_PATH`, run:
```bash
gsutil ls "gs://meli-bi-data-tmp/$FILTER_PATH/**/*.html"
```

If no files found, tell the user: "No HTML files found in that path." and **stop**.

#### L2. Format & display

For each returned GCS URI, strip the `gs://meli-bi-data-tmp/` prefix. Group by directory and display with **clickable markdown links**:

```
📂 maxwell-reports/
   [report-jan.html](https://storage.googleapis.com/meli-bi-data-tmp/maxwell-reports/report-jan.html)
   [report-feb.html](https://storage.googleapis.com/meli-bi-data-tmp/maxwell-reports/report-feb.html)

📂 ceo-decks/2026/
   [q1-review.html](https://storage.googleapis.com/meli-bi-data-tmp/ceo-decks/2026/q1-review.html)
```

Then **stop**.

---

### Re-upload mode

When the user provides a GCS URL, the intent is to **re-upload** an existing file to reset its 7-day expiration timer. This should happen automatically without asking for path or confirmation.

#### R1. Parse the URL

Extract the GCS object path from the URL:
- If it starts with `https://storage.googleapis.com/meli-bi-data-tmp/`, strip that prefix to get `GCS_OBJECT_PATH` (e.g. `maxwell-reports/MyFile.html`).
- If it starts with `gs://meli-bi-data-tmp/`, strip that prefix.
- Extract `GCS_PATH` = directory portion and `FILENAME` = basename.

#### R2. Download

Download the file to a temp location:
```bash
gsutil cp "gs://meli-bi-data-tmp/$GCS_OBJECT_PATH" "/tmp/$FILENAME"
```

If the download fails, tell the user the file may no longer exist in the bucket and **stop**.

#### R3. Re-upload & set ACL

Run these commands in sequence:
```bash
gsutil -h "Content-Type:text/html" cp "/tmp/$FILENAME" "gs://meli-bi-data-tmp/$GCS_OBJECT_PATH"
gsutil acl ch -u AllUsers:R "gs://meli-bi-data-tmp/$GCS_OBJECT_PATH"
curl -s -o /dev/null -w "%{http_code}" "https://storage.googleapis.com/meli-bi-data-tmp/$GCS_OBJECT_PATH"
```

- If the upload fails, show the error and **stop**.
- If the ACL command fails, warn: "File was re-uploaded but could not be made public."
- If curl does not return `200`, warn that the file may not be publicly accessible yet.

#### R4. Finish

1. Update `~/.claude/skills/publish-html/.recent-paths`: add `GCS_PATH` to the top (or move it there if it already exists), keep max 10 entries.
2. Compute the new expiration date: **today + 7 days**. Use `date -v+7d "+%B %d, %Y"` (macOS) or equivalent.
3. Print the result:

```
Re-uploaded successfully! The 7-day timer has been reset.

[https://storage.googleapis.com/meli-bi-data-tmp/$GCS_OBJECT_PATH](https://storage.googleapis.com/meli-bi-data-tmp/$GCS_OBJECT_PATH)

**Expires:** <expiration_date>
```

Then **stop**.

---

### Upload mode

#### 1. Parse & validate

- `FILE_PATH` = first argument. Strip `file://` prefix if present. If missing, guide the user interactively: explain the skill uploads HTML to GCS for a public URL, ask for the file path (suggest drag-and-drop), and wait for their response.
- `FILENAME` = second argument if provided, otherwise `basename "$FILE_PATH"`.
- Verify the file exists and has an `.html` or `.htm` extension. If not, fail with a clear error and **stop**.

#### 2. Choose GCS path

This step is **required** — never skip it.

1. Read `~/.claude/skills/publish-html/.recent-paths`. If it has entries, show them as a numbered list.
2. Ask the user to pick a number **or** type a new path (relative to `gs://meli-bi-data-tmp/`).
3. Set `GCS_PATH` to the chosen value. Strip leading/trailing slashes.

#### 3. Upload & make public

**Before uploading**, if this is the user's first upload in this session, warn them:
> "This will publish the file to a URL accessible to anyone on the **MELI VPN**. Proceed?"

Only continue if the user confirms.

Run these commands in sequence:
```bash
gsutil -h "Content-Type:text/html" cp "$FILE_PATH" "gs://meli-bi-data-tmp/$GCS_PATH/$FILENAME"
gsutil acl ch -u AllUsers:R "gs://meli-bi-data-tmp/$GCS_PATH/$FILENAME"
curl -s -o /dev/null -w "%{http_code}" "https://storage.googleapis.com/meli-bi-data-tmp/$GCS_PATH/$FILENAME"
```

- If the upload fails, show the error and **stop**.
- If the ACL command fails, warn: "File was uploaded but could not be made public."
- If curl does not return `200`, warn that the file may not be publicly accessible yet.

#### 4. Finish

1. Update `~/.claude/skills/publish-html/.recent-paths`: add `GCS_PATH` to the top (or move it there if it already exists), keep max 10 entries.
2. Compute the expiration date: **today + 7 days**. Use `date -v+7d "+%B %d, %Y"` (macOS) or equivalent.
3. Print the public URL as a clickable markdown link:

```
[https://storage.googleapis.com/meli-bi-data-tmp/$GCS_PATH/$FILENAME](https://storage.googleapis.com/meli-bi-data-tmp/$GCS_PATH/$FILENAME)
```

4. Print the storage notice with the expiration date:
> **Expires:** <expiration_date>. To keep it alive, re-upload it with the same command before then.
