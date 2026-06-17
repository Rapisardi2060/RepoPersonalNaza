---
name: weekly-digest
description: >-
  Aggregates all Google Meet / Gemini notes from the current (or previous) week
  into a structured digest: meetings by day, key decisions, and a consolidated
  list of all open action items. Uses gdrive-reader for all Drive access.
  Trigger when the user asks for a weekly summary, week recap, weekly standup
  prep, or "what happened this week".
argument-hint: "this-week | last-week"
allowed-tools: Bash
---

Generate weekly digest from Google Meet notes. Scope: $ARGUMENTS

---

## Instructions

### Step 1 — Determine week range

Parse `$ARGUMENTS`:
- `last-week` → Previous Mon–Fri
- `this-week` or *(empty)* → Current Mon–today

Compute the date strings for each day in the range using Bash:
```bash
# macOS — Monday of current week
date -v-$(( $(date +%u) - 1 ))d +"%Y/%m/%d"

# Linux — Monday of current week
date -d "last monday" +"%Y/%m/%d"
```

Collect all `YYYY/MM/DD` strings from Monday through the end of the range (Friday or today, whichever is earlier). You will use these to filter search results.

---

### Step 2 — Search for Gemini notes via gdrive-reader

Use the `gdrive-reader` skill to search:

```
/gdrive-reader search Gemini
```

From the returned table, keep only rows whose `Name` contains any of the week's date strings in `YYYY/MM/DD` format. Sort kept rows chronologically by the date found in the file name.

If no files match:
```
📭 No meeting notes found for this week. Try `/meeting-notes latest` to see the most recent notes.
```
Stop.

---

### Step 3 — Read each document via gdrive-reader

For each matching file, in chronological order, read it using the URL from the `Link` column:

```
/gdrive-reader <url>
```

Process only the notes section — stop at `# 📖 Transcripción` / `# 📖 Transcript` / `# 📖 Transcrição`.

From each document extract:
- **Meeting name**: `##` heading after `# 📝 Las notas`
- **Date and time**: date line + time from the file name (e.g. `2026/03/12 · 15:56 GMT-03:00`)
- **Attendees**: display names from the `Invitados` line
- **Key outcome**: `### Resumen` section condensed to 1–2 key sentences
- **Next steps**: all checkbox items from `### Pasos siguientes recomendados` with owners
- **Key decisions**: scan the `### Resumen` section for sentences containing decision indicators: `se decidió`, `se optó`, `se confirmó`, `decided`, `agreed`, `confirmed` — extract as one-liners

Group the extracted data by day of the week.

---

### Step 4 — Format weekly digest

```
# 📆 Weekly Digest — <Week range, e.g. Mar 10–14, 2026>
<N> meetings · <M> open action items

---

## Monday, Mar 10
### <Meeting Name> · <time>
👥 <attendees>
**Outcome:** <1–2 sentence key outcome>
**Next steps:** <owner>: action · <owner>: action
🔗 [Notes](<url>)

## Tuesday, Mar 11
### <Meeting Name> · <time>
...

## Wednesday, Mar 12
_(no meetings)_

...

---

## 📌 All open action items this week
| Owner | Action | Meeting | Date |
|---|---|---|---|
| Name | Action description | Meeting name | Mar 11 |
...

---

## 🗝️ Key decisions this week
- **<Meeting name>**: <one-line decision>
- **<Meeting name>**: <one-line decision>

---
💡 Ask me to post this digest to Slack, or run `/daily-brief eod` for today's summary.
```

Show every weekday in the range even if it had no meetings (mark as `_(no meetings)_`).
