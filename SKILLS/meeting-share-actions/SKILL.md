---
name: meeting-share-actions
description: >-
  Reads a Google Meet / Gemini notes document, extracts the next steps and
  action items, and posts them to a Slack channel. Uses gdrive-reader for all
  Drive access. Does NOT post summaries or transcripts — only the actionable
  items with owners. Trigger when user asks to share, post, or send meeting
  actions or next steps to Slack.
argument-hint: "<gdrive-url> [to #channel] | latest [to #channel]"
allowed-tools: Bash
---

Post meeting action items to Slack. Arguments: $ARGUMENTS

---

## Instructions

### Step 1 — Parse arguments

From `$ARGUMENTS`, extract:

- **Source**: a Google Drive URL, or `latest` (default if nothing else provided)
- **Target channel**: optional `to #channel-name` or `to <channel-id>` suffix — if omitted, ask the user which channel before posting

Examples:
- `/meeting-share-actions` → latest notes, ask for channel
- `/meeting-share-actions latest to #bkmlm-general` → latest notes, post to that channel
- `/meeting-share-actions https://docs.google.com/... to #bkmlm-general` → specific doc, specific channel

---

### Step 2 — Fetch the meeting document via gdrive-reader

**If a Drive URL was given**, read it directly:

```
/gdrive-reader <url>
```

**If `latest`**, search first:

```
/gdrive-reader search Gemini
```

Take the first row from the results table (most recently modified), then read it:

```
/gdrive-reader <url from first row>
```

Process only the notes section — stop at `# 📖 Transcripción` / `# 📖 Transcript` / `# 📖 Transcrição`.

---

### Step 3 — Extract next steps only

From the document, extract only two things:

1. **Meeting name**: the `##` heading after `# 📝 Las notas`
2. **Action items**: every checkbox line from `### Pasos siguientes recomendados`
   - Format in source: `- [ ] \[Owner Name\] Action: Description`
   - Parse owner from the `\[Name\]` prefix (may list multiple owners)
   - Keep the full action text

Also retain the document URL for linking back.

If the document has no `### Pasos siguientes recomendados` section or it is empty:
```
📭 No action items found in this meeting's notes.
```
Stop.

---

### Step 4 — Confirm before posting

If a target channel was not provided, ask the user:
```
Which Slack channel should I post to?
```

Once a channel is known, show a preview and ask for confirmation:

```
📋 Ready to post to #<channel>:

  📌 Next steps from: <Meeting Name>

  - [ ] [Owner] Action description
  - [ ] [Owner] Action description
  ...

  🔗 Full notes: <url>

Post this to Slack? (yes/no)
```

Wait for explicit confirmation. Do not post without it.

---

### Step 5 — Post to Slack

Once confirmed, format the message using **Slack mrkdwn** (not standard Markdown):

```
📌 *Next steps — <Meeting Name>*

- [ ] *<Owner>*: <Action description>
- [ ] *<Owner>*: <Action description>
...

🔗 <https://docs.google.com/...|View full notes>
```

Look up the channel ID from `~/.claude/CLAUDE.md`. If the channel is configured there, use its ID directly. If not, discover it:

```bash
python3 ~/.claude/slack-helper.py list-channels <SLACK_TOKEN> <channel-name>
```

Post using the Slack helper:
```bash
python3 ~/.claude/slack-helper.py send <SLACK_TOKEN> <CHANNEL_ID> "<message>"
```

The bot token is in `~/.claude/CLAUDE.md`.

---

### Step 6 — Confirm success

```
✅ Action items posted to #<channel-name>.
```
