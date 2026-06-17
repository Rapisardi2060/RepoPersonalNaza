---
name: auto-publish-html
description: Manage the auto-publish list for HTML files. Registered files get automatically re-uploaded to GCS every 6 days so their public link never expires. Supports add, remove, list, and run-now operations.
argument-hint: "add <html-path> <gcs-path> | remove <gcs-path> | list | run-now"
allowed-tools: Bash, Read, Write, Edit
---

# auto-publish-html

User input: <user-input/>

Manage the list of HTML files that are automatically re-uploaded to GCS every 6 days via Windows Task Scheduler, keeping their public links alive indefinitely.

## Paths

- **List file:** `C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\auto-publish-html.list`
- **Script:** `C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\auto-publish-html.cmd`
- **Log:** `C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\auto-publish-html.log`
- **Bucket:** `gs://meli-bi-data-tmp/`
- **GSUTIL:** `C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin\gsutil.cmd`
- **Task name:** `Claude Auto-Publish HTML`

## List file format

Each line: `<local-path>|<gcs-object-path>`

Example:
```
C:\Users\nrapisardi\CLAUDE TOOLS\HTML_REPO\estrategia_tc_usuarios_z.html|nrapisardi/analisis_individuals/estrategia_tc_usuarios_z.html
```

## Usage

`/auto-publish-html add <html-path> <gcs-path>` — register a new HTML file
`/auto-publish-html remove <gcs-path>` — unregister a file
`/auto-publish-html list` — show all registered files with their public URLs
`/auto-publish-html run-now` — immediately re-upload all registered files
`/auto-publish-html log` — show the last 30 lines of the log

## Instructions

Determine intent from the arguments and follow the corresponding mode.

---

### ADD mode

Triggered when arguments contain "add" or the user provides a local path + gcs path.

#### A1. Parse arguments
- `LOCAL_PATH` = local file path (first non-"add" argument)
- `GCS_OBJECT_PATH` = GCS object path, e.g. `nrapisardi/analisis_individuals/archivo.html` (second argument)
- If `GCS_OBJECT_PATH` doesn't end in `.html`, append the filename from `LOCAL_PATH`

#### A2. Validate
- Check the local file exists. If not, show error and stop.
- Check it has `.html` or `.htm` extension. If not, show error and stop.

#### A3. Check for duplicates
Read the list file. If `LOCAL_PATH` already appears, tell the user it's already registered and show its current GCS path. Stop.

#### A4. Upload immediately
Run using PowerShell (handles spaces in paths on Windows):
```
powershell.exe -Command "
cd 'C:\Users\nrapisardi\CLAUDE TOOLS'
& 'TOOLS\google-cloud-sdk\bin\gsutil.cmd' -h 'Content-Type:text/html' cp '<LOCAL_PATH>' 'gs://meli-bi-data-tmp/<GCS_OBJECT_PATH>'
& 'TOOLS\google-cloud-sdk\bin\gsutil.cmd' acl ch -u AllUsers:R 'gs://meli-bi-data-tmp/<GCS_OBJECT_PATH>'
"
```

If upload fails, show error and stop.

#### A5. Register in list
Append a new line to the list file:
```
<LOCAL_PATH>|<GCS_OBJECT_PATH>
```

#### A6. Confirm
Print:
```
Registrado. Se re-subirá automáticamente cada 6 días.

[https://storage.googleapis.com/meli-bi-data-tmp/<GCS_OBJECT_PATH>](https://storage.googleapis.com/meli-bi-data-tmp/<GCS_OBJECT_PATH>)

Archivos registrados: <N> en total
```

---

### REMOVE mode

Triggered when arguments contain "remove" or "unregister" or "borrar" or "eliminar".

#### R1. Parse
- `GCS_OBJECT_PATH` = the GCS path provided (or partial match)

#### R2. Find match
Read the list file. Find lines containing `GCS_OBJECT_PATH`. If no match, tell user and stop. If multiple matches, list them and ask which one to remove.

#### R3. Remove
Rewrite the list file excluding the matched line.

#### R4. Confirm
Print the removed entry and the remaining count.

---

### LIST mode

Triggered when arguments contain "list", "listar", "show", "ver", or no arguments at all.

#### L1. Read list file
If the file is empty or doesn't exist, say "No hay archivos registrados." and stop.

#### L2. Display
For each line `LOCAL_PATH|GCS_OBJECT_PATH`, format as:

```
📄 <filename>
   Local: <LOCAL_PATH>
   URL: [https://storage.googleapis.com/meli-bi-data-tmp/<GCS_OBJECT_PATH>](https://storage.googleapis.com/meli-bi-data-tmp/<GCS_OBJECT_PATH>)
```

Also show: "Se re-suben automáticamente cada 6 días (Task Scheduler: `Claude Auto-Publish HTML`)"

---

### RUN-NOW mode

Triggered when arguments contain "run", "now", "ahora", "forzar", "subir ahora", or "re-upload".

#### RN1. Read list file
If empty, say "No hay archivos registrados." and stop.

#### RN2. Upload each file
For each line, run (using PowerShell for Windows path compatibility):
```
powershell.exe -Command "
cd 'C:\Users\nrapisardi\CLAUDE TOOLS'
& 'TOOLS\google-cloud-sdk\bin\gsutil.cmd' -h 'Content-Type:text/html' cp '<LOCAL_PATH>' 'gs://meli-bi-data-tmp/<GCS_OBJECT_PATH>'
& 'TOOLS\google-cloud-sdk\bin\gsutil.cmd' acl ch -u AllUsers:R 'gs://meli-bi-data-tmp/<GCS_OBJECT_PATH>'
"
```

Show progress per file (OK / FAIL).

#### RN3. Summary
Print count of successful uploads and any failures.

---

### LOG mode

Triggered when arguments contain "log", "logs", "historial".

Read the last 30 lines of the log file and display them. If file doesn't exist, say "No hay logs aún."

---

## Notes

- The Windows Task Scheduler task (`Claude Auto-Publish HTML`) runs every 6 days at 08:00 AM.
- GCS objects in `meli-bi-data-tmp` expire after 7 days — the 6-day interval ensures they're always renewed before expiration.
- URLs are only accessible on the MELI VPN.
- To modify the schedule, use Task Scheduler or re-run the setup with `update-config`.
