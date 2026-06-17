---
name: meeting-notes
description: >-
  Reads Google Meet / Gemini notes from Google Drive and extracts a structured
  summary with key decisions, outcomes, and next steps. Uses gdrive-reader for
  all Drive access. Composable primitive — daily-brief and weekly-digest build
  on top of it. Trigger when the user asks about meeting notes, what was
  discussed, outcomes, action items, or next steps from a specific meeting or
  topic.
argument-hint: "latest | today | yesterday | week | <gdrive-url> | <topic keyword>"
allowed-tools: Bash
---

Extract meeting outcomes and next steps from Gemini notes. Arguments: $ARGUMENTS

---

## Instructions

### Step 1 — Parse arguments

Determine the scope from `$ARGUMENTS`:

| Argument | Scope |
|---|---|
| Empty or `latest` | Most recent Gemini notes file |
| `today` | Files with today's date in the file name |
| `yesterday` | Files with yesterday's date in the file name |
| `week` | Files with dates from Mon–today in the file name |
| Google Drive URL | Read that specific document directly (skip to Step 3) |
| Any other text | Filter by topic keyword in file name |

If the scope requires date filtering, compute the target dates with Bash:
```bash
date +"%Y/%m/%d"                   # today
date -v-1d +"%Y/%m/%d"             # yesterday (macOS)
# date -d yesterday +"%Y/%m/%d"    # yesterday (Linux)
date -v-$(( $(date +%u) - 1 ))d +"%Y/%m/%d"   # Monday of current week (macOS)
# date -d "last monday" +"%Y/%m/%d"             # Monday of current week (Linux)
```

---

### Step 2 — Search for Gemini notes via gdrive-reader

Skip this step if a direct Google Drive URL was provided in `$ARGUMENTS`.

Use the `gdrive-reader` skill to search for Gemini meeting notes:

```
/gdrive-reader search Gemini
```

This returns a table of matching files (Name, Type, Modified, Link). Gemini notes from Google Meet always have "Gemini" in their file name regardless of language ("Notas de Gemini", "Anotações do Gemini", "Notes from Gemini").

**Filter the results based on scope:**

- **`latest`** → Take the first row in the results table (already sorted by most recently modified).
- **`today`** → Keep rows whose `Name` contains today's date in `YYYY/MM/DD` format.
- **`yesterday`** → Keep rows whose `Name` contains yesterday's date in `YYYY/MM/DD` format.
- **`week`** → Keep rows whose `Name` contains any date from Monday through today in `YYYY/MM/DD` format.
- **Keyword** → Keep rows whose `Name` contains the keyword (case-insensitive).

If no rows match after filtering:
```
📭 No meeting notes found for: $ARGUMENTS
```
Stop.

If multiple rows match, process all of them — one summary per meeting.

---

### Step 3 — Read each document via gdrive-reader

For each matching file, use the `gdrive-reader` skill with the document URL from the `Link` column:

```
/gdrive-reader <url>
```

gdrive-reader returns the full document content as markdown. The document has two major sections:
1. **Notes section** — starts at `# 📝 Las notas` (or `# 📝 Notes`)
2. **Transcript section** — starts at `# 📖 Transcripción` (or `# 📖 Transcript` / `# 📖 Transcrição`)

**Only process the notes section.** Ignore everything from the transcript heading onwards.

---

### Step 4 — Extract key sections

From the notes section of each document, extract:

**A. Metadata** (document header):
- **Meeting name**: the `##` heading immediately after `# 📝 Las notas`
- **Date**: the plain date line right below `# 📝 Las notas`
- **Attendees**: the `Invitados` line — extract just the display names from the `[Name](mailto:...)` links

**B. Summary** (`### Resumen` section):
- Everything between `### Resumen` and the next `###` heading
- Keep the **bold** subsection titles and their paragraph text
- Condense to the essential: main topic, key decision, key finding (3–5 short paragraphs max)

**C. Next steps** (`### Pasos siguientes recomendados` section):
- All checkbox items: `- [ ] [Person Name] Action: Details`
- Parse the owner from the `\[Name\]` prefix (may list multiple owners separated by `,`)
- Preserve the full action description

---

### Step 5 — Format output

For each meeting, produce this structure:

```
## 📋 <Meeting Name>
📅 <Date> · 👥 <Attendee1, Attendee2, Attendee3...>

### Summary
<Resumen content — subsections with bold headers, concise paragraphs>

### Next Steps
| Owner | Action |
|---|---|
| Name | Action description |
| Name | Action description |

🔗 [View full notes](<url>)
```

Separate multiple meetings with `---`.

---

### Step 6 — Composability footer

If there are open next steps, append:

```
---
💡 **Tip:** Ask me to post these next steps to Slack with `/meeting-share-actions`, or use `/daily-brief` / `/weekly-digest` to aggregate across multiple meetings.
```
