---
name: daily-brief
description: >-
  Generates a morning or end-of-day brief by aggregating all Google Meet /
  Gemini notes from today (EOD) or yesterday (morning). Uses gdrive-reader for
  all Drive access. Morning mode surfaces yesterday's open items so you start
  with context. EOD mode consolidates all of today's outcomes and open next
  steps. Trigger when user asks for a daily brief, morning standup context,
  EOD report, or "what happened today".
argument-hint: "morning | eod"
allowed-tools: Bash
---

Generate a daily brief from Google Meet notes. Mode: $ARGUMENTS

---

## Instructions

### Step 1 — Determine mode and target date

Parse `$ARGUMENTS`:
- `morning` → target date is **yesterday**
- `eod` → target date is **today**
- *(empty)* → auto-detect from current time:
  ```bash
  hour=$(date +%H); [ "$hour" -lt 12 ] && echo "morning" || echo "eod"
  ```

Compute the target date in `YYYY/MM/DD` format:
```bash
date +"%Y/%m/%d"                   # today
date -v-1d +"%Y/%m/%d"             # yesterday (macOS)
# date -d yesterday +"%Y/%m/%d"    # yesterday (Linux)
```

---

### Step 2 — Search for Gemini notes via gdrive-reader

Use the `gdrive-reader` skill to search:

```
/gdrive-reader search Gemini
```

From the returned table, keep only rows whose `Name` contains the target date in `YYYY/MM/DD` format.

If no files match:
```
📭 No meeting notes found for <date>. Try `/meeting-notes latest` to see the most recent notes.
```
Stop.

---

### Step 3 — Read each document via gdrive-reader

For each matching file, read it using the URL from the `Link` column:

```
/gdrive-reader <url>
```

Process only the notes section — stop at `# 📖 Transcripción` / `# 📖 Transcript` / `# 📖 Transcrição`.

From each document extract:
- **Meeting name**: `##` heading after `# 📝 Las notas`
- **Time**: from the file name (e.g. `15:56 GMT-03:00`)
- **Attendees**: display names from the `Invitados` line
- **Key outcome**: `### Resumen` section condensed to 1–2 sentences (key decision or main result only)
- **Next steps**: all checkbox items from `### Pasos siguientes recomendados` with owner names

---

### Step 4 — Format brief

#### EOD format

```
# 🌆 End of Day Brief — <Today's full date>

## Meetings today (<N> meetings)

### <Meeting Name> · <time>
👥 <attendees>
**Key outcome:** <1–2 sentence summary>
**Open items:**
- [ ] [Owner] Action description
- [ ] [Owner] Action description
🔗 [Notes](<url>)

### <Meeting 2 Name> · <time>
...

---
## 📌 All open action items
| Owner | Action | Meeting |
|---|---|---|
| Name | Action | Meeting name |
...

---
💡 Ask me to post this to Slack, or run `/weekly-digest` for a full week view.
```

#### Morning format

```
# 🌅 Morning Brief — <Today's full date>

## Carrying forward from yesterday

### <Meeting Name> · <yesterday's date>
**Open items from yesterday:**
- [ ] [Owner] Action description
- [ ] [Owner] Action description
🔗 [Notes](<url>)

---
## 📌 Consolidated open items to resolve today
| Owner | Action | From meeting |
|---|---|---|
| Name | Action | Meeting name |
...

---
💡 Run `/daily-brief eod` at the end of today, or `/meeting-notes today` after your meetings.
```
