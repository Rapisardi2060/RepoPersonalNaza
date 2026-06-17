---
name: html-builder
description: >-
  Generate beautiful, standalone HTML files using MercadoPago's design tokens.
  Use for reports, dashboards, presentations, landing pages, or any visual document.
  Works naturally with /publish-html to share the generated file. Triggers on:
  "create html", "generate html", "make a page", "build a dashboard", "html report",
  "mp design", "mp style", "presentación", "reporte html".
argument-hint: '"<description of what to build>" [--light|--dark] [--output path/to/file.html]'
allowed-tools: Write, Read, Bash, AskUserQuestion
---

# html-builder

User input: $ARGUMENTS

Generate a complete, polished, self-contained HTML file using MercadoPago's design language.

## Step 1: Parse input

- `DESCRIPTION` = everything in `$ARGUMENTS` except recognized flags.
- `OUTPUT_PATH` = value of `--output <path>` if provided. Otherwise derive a kebab-case filename from the description (e.g. `payment-dashboard.html`) and save to the current working directory.
- `COLOR_MODE` = `--dark` → dark mode · `--light` → light mode · absent → ask the user (see below).
- If `$ARGUMENTS` is empty **or** `DESCRIPTION` is empty after removing flags, ask: "¿Qué querés que contenga el archivo HTML?"
- If `COLOR_MODE` was not specified in the arguments, ask the user before continuing:
  > "¿Preferís light mode o dark mode?"
  > Options: **Light** / **Dark**
- If `OUTPUT_PATH` was provided, validate it: resolve to an absolute path and confirm it stays within the current working directory. Reject absolute paths outside the project root and any path with `..` segments that escape it. If invalid, abort and show an error.

## Step 2: Load assets

1. Read `references/design-system.md` — it contains the Andes X color tokens, typography scale, and UX patterns for reports.
2. Embed the MP logo: `base64 < <skill-base-dir>/assets/mp-logo.png` and use the output as the `src` attribute of `<img>` tags (e.g. `<img src="data:image/png;base64,...">`). If unreadable, use `<span style="font-weight:800">MercadoPago</span>`.

## Step 3: Generate

Build a creative, visually impressive, fully self-contained HTML file. All CSS in one `<style>` tag, all JS (if any) in one `<script>` at end of `<body>`. Fonts may use a CDN `@import` — note that font loading requires internet access; the system font stack (`-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif`) is used as fallback when offline.

Use the design tokens from `design-system.md` as your color and type palette. Beyond that, design freely — layout, visual hierarchy, animations, gradients, whitespace, iconography, chart rendering via `<canvas>` — all decisions are yours. Make something that looks exceptional.

Apply the `COLOR_MODE` selected in Step 1:
- **Light mode**: use the token values as defined in `design-system.md`.
- **Dark mode**: invert the surface/background tokens (page bg → `#181a1f`, card bg → `#1f2228`, borders → `#30333b`), use light text (`#f4f5f5` primary, `#83868d` secondary), shift interactive and feedback colors to lighter stops (blue `#5c70fa`/`#7a95ff`, green `#50d853`, orange `#ff9d47`, red `#fb5067`) for contrast on dark backgrounds. Badge borders use semi-transparent color. Footer logo uses `filter: invert(1)`.

The navbar background is always yellow (`#FFE600`) regardless of mode, with the MP logo embedded as base64. Footer is minimal: logo + "Generado con html-builder · {date}".

**Security:** HTML-encode all user-supplied text before embedding it in the generated markup (`<` → `&lt;`, `>` → `&gt;`, `&` → `&amp;`, `"` → `&quot;`, `'` → `&#39;`). Never insert raw user content into `<script>` blocks or event handler attributes.

## Step 4: Write & suggest

Write to `OUTPUT_PATH` (create any missing directories first). Confirm with the absolute path and file size, then suggest:

> "Para compartirlo: `/publish-html <path>`"
