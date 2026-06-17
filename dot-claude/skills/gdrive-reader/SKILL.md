---
name: gdrive-reader
description: Read and write Google Drive documents — create, edit, and append to Docs/Sheets/Slides, search files, list folders, manage comments using gcloud OAuth.
argument-hint: "<url> | search <query> | create doc|sheet|slides <title> [in <folder-url>] | write <doc-url> <content> | append <doc-url> <content> | append sheet <sheet-url> <data> [tab <name>] | update sheet <sheet-url> <range> <data> [tab <name>] | read <sheet-url> <range> | replace <doc-url> <find> with <replace> | insert image <doc-url> <image-url> | insert table <doc-url> <rows>x<cols> | clear sheet <url> <range> | add tab <url> <name> | delete tab <url> <name> | rename tab <url> <old> to <new> | format sheet <url> <range> <spec> | insert rows <url> <start> <count> | delete rows <url> <start> <end> | insert cols <url> <start> <count> | delete cols <url> <start> <end> | sort sheet <url> <range> by <col> [desc] | merge sheet <url> <range> | unmerge sheet <url> <range> | freeze sheet <url> rows|cols <n> | add slide <url> [after <N>] [layout <type>] | delete slide <url> <N> | move slide <url> <N> to <pos> | write slide <url> <N> <text> | insert slide image <url> <N> <image-url> | insert slide textbox <url> <N> <text> | format slide <url> <N> <spec> | comments <url> | comment <url> <text> | reply <url> <comment-id> <text> | resolve <url> <comment-id> | delete <url> | rename <url> <new-name> | move <url> to <folder-url> | help"
allowed-tools: Bash, Read
---

PREFLIGHT: !`command -v gcloud &>/dev/null || { echo "GCLOUD_NOT_FOUND"; exit 0; }; A=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null | head -1); [ -z "$A" ] && { echo "GCLOUD_NO_AUTH"; exit 0; }; T=$(gcloud auth print-access-token 2>/dev/null); ([ -z "$T" ] || [ ${#T} -lt 50 ]) && { echo "GCLOUD_NO_TOKEN"; exit 0; }; H=$(curl -s -m 5 -o /dev/null -w "%{http_code}" "https://www.googleapis.com/drive/v3/about?fields=user" -H "Authorization: Bearer $T" 2>/dev/null); [ $? -ne 0 ] && { echo "GCLOUD_NETWORK_ERROR"; exit 0; }; [ "$H" != "200" ] && { echo "GCLOUD_NO_DRIVE_SCOPE"; exit 0; }; echo "OK:$T"`

Read Google Drive: $ARGUMENTS

---

## Execution Instructions

### Step 1 — Check preflight

Read the PREFLIGHT value at the start of this prompt. Act on the result:

- **`GCLOUD_NOT_FOUND`** → Offer to install gcloud. Follow these steps:
  1. Detect OS by running: `uname -s` (Darwin = macOS, Linux = Linux)
  2. On macOS, check if Homebrew is available: `command -v brew`
  3. Present options and ask the user if they want to install:
     - If macOS + Homebrew available: offer `brew install --cask google-cloud-sdk`
     - Otherwise: direct them to https://cloud.google.com/sdk/docs/install
  4. If the user confirms Homebrew installation:
     - Run `brew info --cask google-cloud-sdk` and show the output (source, version, size) so the user can review before proceeding
     - Ask the user to confirm they want to continue
     - Run: `brew install --cask google-cloud-sdk`
     - Verify install succeeded: run `command -v gcloud`
       - If found: inform the user to run `gcloud auth login` next, then retry `/gdrive-reader`
       - If not found: warn that install may have failed or gcloud is not in PATH, and direct to https://cloud.google.com/sdk/docs/install
  5. **Stop** after the install (or if the user declines).

- **`GCLOUD_NO_AUTH`** → Respond exactly and **stop**:
  ```
  ❌ No active account in gcloud.
  Run: gcloud auth login
  ```

- **`GCLOUD_NO_TOKEN`** → Respond exactly and **stop**:
  ```
  ❌ Invalid or expired token.
  Run: gcloud auth application-default login
  Then try again.
  ```

- **`GCLOUD_NO_DRIVE_SCOPE`** → Respond exactly and **stop**:
  ```
  ❌ gcloud token lacks Google Drive permissions.
  Run: gcloud auth login --enable-gdrive-access
  ```

- **`GCLOUD_NETWORK_ERROR`** → Respond exactly and **stop**:
  ```
  ❌ Network error while checking Drive access.
  Check your internet connection and try again.
  ```

- **`OK:<token>`** → Extract the token from the rest of the line and continue to Step 2.

---

### Step 2 — Route by arguments

Parse `$ARGUMENTS` and route to the appropriate reference file. Load the reference file with:
```bash
find ~/.claude -path '*/gdrive-reader/{filename}' 2>/dev/null | head -1 | xargs cat
```
Then follow the loaded instructions.

**Route table** (check in order):

1. **Empty** → Respond and **stop**:
   ```
   ❌ Missing argument. Run: /gdrive-reader help
   ```

2. **`help`** → Show help (Step 2-help below). **Do not load a reference file.**

3. **Starts with `search `** → Load `read-operations.md`, go to **Step 5** (Search).

4. **URL matches `drive.google.com/drive/folders/` or `drive.google.com/drive/u/N/folders/`** → Extract `folder_id` using regex `/\/folders\/([^/?#]+)/`, load `read-operations.md`, go to **Step 6** (List folder).

5. **URL matches `docs.google.com/document/d/{id}`** → Extract `document_id`, export as `md`, load `read-operations.md`, go to **Step 4** (then Step 4d).

6. **URL matches `docs.google.com/spreadsheets/d/{id}`** → Extract `#gid=N` from URL if present, load `read-operations.md`, go to **Step 4a**.

7. **URL matches `docs.google.com/presentation/d/{id}`** → Load `read-operations.md`, go to **Step 4c**.

8. **URL matches `drive.google.com/file/d/{id}` or `drive.google.com/open?id={id}`** → Detect type via Drive API metadata, load `read-operations.md`, go to **Step 3**.

9. **Starts with `create slides `** → Load `write-slides.md`, go to **Step 21** (Create Presentation).

10. **Starts with `create `** → Load `write-docs.md`, go to **Step 8** (Create document or sheet — kept for backward compatibility; also creates sheets).

11. **Starts with `write slide `** → Load `write-slides.md`, go to **Step 25** (Write text to slide).

12. **Starts with `write `** (and does NOT start with `write slide`) → Load `write-docs.md`, go to **Step 9** (Write Doc).

13. **Starts with `replace `** → Load `write-docs.md`, go to **Step 11** (Find/Replace in Doc).

14. **Starts with `insert image `** → Load `write-docs.md`, go to **Step 12** (Insert Image in Doc).

15. **Starts with `insert table `** → Load `write-docs.md`, go to **Step 13** (Insert Table in Doc).

16. **Starts with `insert slide image `** → Load `write-slides.md`, go to **Step 26** (Insert Image to Slide).

17. **Starts with `insert slide textbox `** → Load `write-slides.md`, go to **Step 27** (Insert Text Box to Slide).

18. **Starts with `append sheet `** → Load `write-sheets.md`, go to **Step 10b** (Append rows to Sheet). *(Check BEFORE `append ` to avoid misrouting.)*

19. **Starts with `append `** (and does NOT start with `append sheet `) → Load `write-docs.md`, go to **Step 10a** (Append text to Doc).

20. **Starts with `update sheet `** → Load `write-sheets.md`, go to **Step 10c** (Update Sheet cells).

21. **Starts with `read `** followed by a URL and a range → Load `write-sheets.md`, go to **Step 10d** (Read Sheet Range).

22. **Starts with `clear sheet `** → Load `write-sheets.md`, go to **Step 14** (Clear Sheet Cells).

23. **Starts with `add tab `** → Load `write-sheets.md`, go to **Step 15a** (Add Tab).

24. **Starts with `delete tab `** → Load `write-sheets.md`, go to **Step 15b** (Delete Tab).

25. **Starts with `rename tab `** → Load `write-sheets.md`, go to **Step 15c** (Rename Tab).

26. **Starts with `format sheet `** → Load `write-sheets.md`, go to **Step 16** (Format Sheet Cells).

27. **Starts with `insert rows `** → Load `write-sheets.md`, go to **Step 17a** (Insert Rows).

28. **Starts with `delete rows `** → Load `write-sheets.md`, go to **Step 17b** (Delete Rows).

29. **Starts with `insert cols `** → Load `write-sheets.md`, go to **Step 17c** (Insert Columns).

30. **Starts with `delete cols `** → Load `write-sheets.md`, go to **Step 17d** (Delete Columns).

31. **Starts with `sort sheet `** → Load `write-sheets.md`, go to **Step 18** (Sort Range).

32. **Starts with `merge sheet `** → Load `write-sheets.md`, go to **Step 19a** (Merge Cells).

33. **Starts with `unmerge sheet `** → Load `write-sheets.md`, go to **Step 19b** (Unmerge Cells).

34. **Starts with `freeze sheet `** → Load `write-sheets.md`, go to **Step 20** (Freeze Rows/Columns).

35. **Starts with `add slide `** → Load `write-slides.md`, go to **Step 22** (Add Slide).

36. **Starts with `delete slide `** → Load `write-slides.md`, go to **Step 23** (Delete Slide).

37. **Starts with `move slide `** → Load `write-slides.md`, go to **Step 24** (Move Slide).

38. **Starts with `format slide `** → Load `write-slides.md`, go to **Step 28** (Format Slide Text).

39. **Starts with `comments `** → Load `drive-operations.md`, go to **Step 29** (List Comments).

40. **Starts with `comment `** (and does NOT start with `comments`) → Load `drive-operations.md`, go to **Step 30** (Add Comment).

41. **Starts with `reply `** → Load `drive-operations.md`, go to **Step 31** (Reply to Comment).

42. **Starts with `resolve `** → Load `drive-operations.md`, go to **Step 32** (Resolve Comment).

43. **Starts with `delete `** (and does NOT start with `delete tab `, `delete rows `, `delete cols `, `delete slide `) → Load `drive-operations.md`, go to **Step 33** (Delete File).

44. **Starts with `rename `** (and does NOT start with `rename tab `) → Load `drive-operations.md`, go to **Step 34** (Rename File).

45. **Starts with `move `** (and does NOT start with `move slide `) → Load `drive-operations.md`, go to **Step 35** (Move File).

46. **None of the above** → Respond and **stop**:
   ```
   ❌ Unrecognized argument. Run: /gdrive-reader help
   ```

---

### Step 2-help — Show help

Respond with the full command reference:

```
gdrive-reader v2.1.0 — Google Drive for Claude Code

📖 READ
  /gdrive-reader <doc-url>                          Export Google Doc as markdown (images resolved + described)
  /gdrive-reader <sheet-url>                        Export first tab of Sheet as CSV
  /gdrive-reader <sheet-url>#gid=N                  Export specific Sheet tab
  /gdrive-reader <slides-url>                       Export Slides with per-slide text + visual descriptions
  /gdrive-reader <drive-url>                        Auto-detect type (Doc, Sheet, Slides, PDF, image)
  /gdrive-reader search <query>                     Search files by name
  /gdrive-reader <folder-url>                       List folder contents
  /gdrive-reader read <sheet-url> <range>           Read specific cell range (e.g. A1:C10)
  /gdrive-reader read <sheet-url> <r1>,<r2>         Read multiple ranges

✏️ WRITE — DOCS
  /gdrive-reader create doc <title> [in <folder>]   Create new Google Doc
  /gdrive-reader write <doc-url> <content>          Replace Doc content (markdown auto-formatted)
  /gdrive-reader append <doc-url> <content>         Append to Doc (markdown auto-formatted)
  /gdrive-reader replace <doc-url> <find> with <r>  Find and replace text in Doc
  /gdrive-reader insert image <doc-url> <img-url>   Insert image into Doc
  /gdrive-reader insert table <doc-url> <r>x<c>     Insert table into Doc

📊 WRITE — SHEETS
  /gdrive-reader create sheet <title> [in <folder>] Create new Google Sheet
  /gdrive-reader append sheet <url> <data> [tab <n>] Append rows (comma or tab separated)
  /gdrive-reader update sheet <url> <range> <data>  Update cells (A1 notation)
  /gdrive-reader clear sheet <url> <range>          Clear cell range
  /gdrive-reader add tab <url> <name>               Add new sheet tab
  /gdrive-reader delete tab <url> <name>            Delete sheet tab
  /gdrive-reader rename tab <url> <old> to <new>    Rename sheet tab
  /gdrive-reader format sheet <url> <range> <spec>  Format cells (bold, italic, bg:red, size:14, ...)
  /gdrive-reader insert rows <url> <start> <count>  Insert rows
  /gdrive-reader delete rows <url> <start> <end>    Delete rows
  /gdrive-reader insert cols <url> <start> <count>  Insert columns
  /gdrive-reader delete cols <url> <start> <end>    Delete columns
  /gdrive-reader sort sheet <url> <range> by <col>  Sort range by column [desc]
  /gdrive-reader merge sheet <url> <range>          Merge cells
  /gdrive-reader unmerge sheet <url> <range>        Unmerge cells
  /gdrive-reader freeze sheet <url> rows <n>        Freeze N rows
  /gdrive-reader freeze sheet <url> cols <n>        Freeze N columns

🎞️ WRITE — SLIDES
  /gdrive-reader create slides <title> [in <folder>] Create new presentation
  /gdrive-reader add slide <url> [after <N>] [layout <type>] Add slide
  /gdrive-reader delete slide <url> <N>             Delete slide N
  /gdrive-reader move slide <url> <N> to <pos>      Move slide to position
  /gdrive-reader write slide <url> <N> <text>       Write text to slide
  /gdrive-reader insert slide image <url> <N> <img> Insert image to slide
  /gdrive-reader insert slide textbox <url> <N> <t> Add text box to slide
  /gdrive-reader format slide <url> <N> <spec>      Format slide text (bold, italic, size:N, color:#hex)

💬 DRIVE OPERATIONS
  /gdrive-reader comments <url>                     List comments on file
  /gdrive-reader comment <url> <text>               Add comment to file
  /gdrive-reader reply <url> <comment-id> <text>    Reply to comment
  /gdrive-reader resolve <url> <comment-id>         Resolve comment
  /gdrive-reader delete <url>                       Delete file (asks for confirmation)
  /gdrive-reader rename <url> <new-name>            Rename file
  /gdrive-reader move <url> to <folder-url>         Move file to folder
```

---

### Step 7 — Return results

Return the full content from the previous step without modification.

If the content exceeds 5000 lines, add a note:
```
⚠️ Long document ({N} lines). Showing complete — ask me to read a specific section if you need to find something.
```

---

### Steps 8–10c — Create / Write Docs (backward compatible)

Load the write-docs.md reference file for create, write, and append operations:

```bash
find ~/.claude -path '*/gdrive-reader/write-docs.md' 2>/dev/null | head -1 | xargs cat
```

**Step 8 — Create document or sheet** is also included in write-docs.md for backward compatibility with the `create doc` and `create sheet` commands.
