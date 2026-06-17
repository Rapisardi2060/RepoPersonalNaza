# Rules for Understanding Datty Chunks

This document describes how **chunk specification** are composed and how to interpret them when you receive this type of content. Use these rules to parse, validate, and work with such specs without relying on concrete examples from any single file.

---

## What This Type of File Is

These files are **structured metadata specifications** for data artifacts-tables. They describe:

- The artifact’s identity and classification
- How it is partitioned and his clusters
- Description
- Who created or maintains it
- Columns: name, descriptions

They are plain text with markdown-style headings. Section titles are in **English** or **Spanish**; the rules below use the role and list both naming conventions.

---

## How the File Is Composed

### 1. Overall Structure

The content is organized in **fixed sections** in a predictable order:

| Order | Section role        | English heading (typical)   | Spanish heading (typical) | Purpose |
|-------|---------------------|-----------------------------|----------------------------|--------|
| 1     | **Name / title**    | `# NAME`                    | `# NOMBRE`                 | Canonical name of the artifact (e.g. table name). |
| 2     | **Keywords / tags** | `### KEY WORDS`             | `### PALABRAS CLAVE`       | Key-value pairs for classification (business unit, scope, criticality, etc.). |
| 3     | **Partition column**| `## PARTITION COLUMN:`      | `## PARTITION COLUMN:` / `## COLUMNA DE PARTICIÓN:` | Column(s) used for partitioning; may be empty. |
| 4     | **Description**     | `## DESCRIPTION`            | `## DESCRIPCIÓN`           | Narrative description of the artifact: what it stores, origin, refresh frequency, filters. |
| 5     | **Demography**      | `## DEMOGRAPHY`             | `## DEMOGRAPHY` / `## DEMOGRAFÍA` | Business unit, initiative, owner, sponsor (organizational context). |
| 6     | **Creator / maintenance** | `## CREATOR AND UPDATED` | `## CREADOR Y ACTUALIZACION` | Who created the artifact and (optionally) who last changed its **schema or attributes**; not when data was ingested. |
| 7     | **Columns**         | `## COLUMNS OR FIELDS`      | `## Columnas`              | List of column definitions: name plus description and optionally derivation. |

Sections are introduced by headings (e.g. `#`, `##`, `###`). Everything after a heading belongs to that section until the next heading of the same or higher level. When parsing, match section **role** by heading level and position, or by normalizing the heading text (e.g. NAME/NOMBRE, KEY WORDS/PALABRAS CLAVE).

---

### 2. Name / Title Section

- **Heading (EN):** `# NAME` — **(ES):** `# NOMBRE`
- **Format:** A top-level heading (`#`) followed by the artifact name.
- **Content:** A single identifier (e.g. table or dataset name). No extra structure; the name is the whole line (minus the heading marker).

---

### 3. Keywords / Tags Section

- **Heading (EN):** `### KEY WORDS` — **(ES):** `### PALABRAS CLAVE`
- **Format:** A subheading (e.g. `###`) then a block of key-value pairs.
- **Syntax:** Pairs are usually in the form `key=value`, separated by commas or newlines. Keys may be UPPER_SNAKE_CASE (e.g. `super_bu_business`, `bu_tech_owner_business`, `CRITICALITY`).
- **Typical keys:** Business unit (e.g. super BU, BU), scope (e.g. INTERNAL, EXTERNAL), criticality (e.g. HIGH, CRITICAL), CORE_METRICS (may be empty).
- **Interpretation:** Treat this as a flat set of tags for search, filtering, and governance. Do not assume a fixed schema; keys may vary by artifact.

---

### 4. Partition Column Section

- **Heading (EN/ES):** `## PARTITION COLUMN:`.
- **Format:** A `##`-level heading followed by one or more column names, or nothing.
- **Content:** The column(s) used to partition the artifact (e.g. by date). If the line after the heading is empty or only whitespace, the artifact has no partition column documented.
- **Interpretation:** Important for query and pipeline design; empty means “none specified” in the spec.

---

### 5. Description Section

- **Heading (EN):** `## DESCRIPTION` — **(ES):** `## DESCRIPCION`
- **Format:** A `##`-level heading then free-form text.
- **Content:** Can be long: purpose of the artifact, source system, API or job name, refresh cadence (batch, near real-time, etc.), filters or inclusion rules, and links to external docs.
- **Interpretation:** Read as a single narrative block. Links (URLs, doc references) are part of the description; do not treat them as a separate list unless the format explicitly has a “Links” section.

---

### 6. Demography Section

- **Heading (EN/ES):** `## DEMOGRAPHY` (or `## DEMOGRAFÍA`).
- **Format:** A `##`-level heading then free-form text.
- **Content:** Organizational context: business unit, initiative name, owner (headed by), sponsor, and similar. May be in Spanish or English.
- **Interpretation:** Use for governance and ownership context; do not assume a fixed field layout unless the spec defines one.

---

### 7. Creator and Maintenance Section

- **Heading (EN):** `## CREATOR AND UPDATED` — **(ES):** `## CREADOR Y ACTUALIZACION`
- **Format:** A `##`-level heading then one or more lines of text.
- **Content:** Natural language: e.g. “Created by NAME (USERNAME/LDAP) on date. Last update by NAME (USERNAME/LDAP) on date.” May be in Spanish (e.g. “La tabla fue creada por …”).
- **Interpretation:** **ACTUALIZACION / UPDATED** refers to changes in the **schema or attributes of the table** (e.g. new columns, renamed fields, type changes), **not** to when rows were loaded or data was ingested. Use this section for ownership and contact; do not assume a fixed field layout unless the spec defines one.

---

### 8. Columns Section

- **Heading (EN):** `## COLUMNS OR FIELDS` — **(ES):** `## Columnas` (or “Columnas” as subsection label).
- **Format:** A `##`-level heading then a list of column definitions.
- **Each definition:**
  - **Starts with** `COLUMN_NAME: ` (name followed by colon and space).
  - **Continues with** the description and optionally derivation logic on the same line or following lines.

**Column entry rules:**

- **Single-line:** `COLUMN_NAME: Short or long description.`
- **Multi-line:** The description or logic can continue on the next lines. Continuation lines do **not** start with a new column name; they are part of the previous column until you see a new `NAME: ` pattern.
- **Embedded logic:** Descriptions may include:
  - SQL snippets (e.g. `SELECT`, `CASE`, `COALESCE`, `JSON_VALUE`, `UNNEST`).
  - JSON path or API field references.
  - Business rules (e.g. “if X then Y”, “null when Z”).
  - Notes like “deprecated”, “not in new source”, “calculated batch”.
- **Empty lines:** May appear between columns or inside a multi-line description; they do not start a new section.

**How to tell where one column ends and the next begins:**  
Look for the next line that matches the pattern “identifier in UPPER_SNAKE_CASE followed by colon and space”. That line starts the next column; everything between the previous such line and this one belongs to the previous column.

---

## How to Use This When You Receive Such Content

1. **Identify sections** by the heading levels and the order above, or by the heading text. Section titles may be in English (NAME, KEY WORDS, PARTITION COLUMN, DESCRIPTION, DEMOGRAPHY, CREATOR AND UPDATED, COLUMNS OR FIELDS) or Spanish (NOMBRE, PALABRAS CLAVE, DESCRIPCIÓN, CREADOR Y ACTUALIZACION, Columnas); map them by position and semantics.2. **Parse keywords** by splitting on commas and then on `=`, trimming keys and values. Do not assume a fixed set of keys.
3. **Parse columns** by scanning for `COLUMN_NAME: ` and treating everything up to the next matching line (or end of file) as that column’s definition, including multi-line text and code.
4. **Preserve structure** when quoting or transforming: keep headings, line breaks, and indentation so that code blocks and lists inside descriptions remain valid.
5. **Do not rely on examples** from a single real file; use these rules so the same logic works for any artifact spec that follows this composition.

---

## Summary

- The file is a **linear sequence of sections**: name → keywords → partition → description → demography → creator and updated → columns.
- **CREATOR AND UPDATED / CREADOR Y ACTUALIZACION** means who changed the **schema or table attributes**, not when data was ingested.
- Sections are **heading-delimited**; content is everything after the heading until the next same-/higher-level heading.
- **Keywords** are key-value pairs (e.g. `key=value`).
- **Columns** are a list of “`NAME: description [and optional logic]`” entries; multi-line and inline code are part of the column definition until the next “`NAME: `”.
- When you receive content in this format, parse it by section and by column pattern, and interpret descriptions and logic as free-form text that may contain code, links, and business rules.