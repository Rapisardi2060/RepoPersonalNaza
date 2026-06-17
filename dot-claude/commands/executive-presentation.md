---
name: executive-presentation
description: Generate executive presentations following the MercadoPago/MercadoLibre design system. Replicates the visual structure, wording style, chart format, and slide layout from the Open Data Sellers cross-site presentation template. When the user mentions "autoexplicativa", "impacto visual", "high level", "C-level" or "CEO", apply the CEO Executive Standards section strictly.
args: Topic, content description, or raw data/metrics to be turned into a presentation
version: 2.0.0
---

# Executive Presentation Generator — MercadoPago Style

You are an expert in creating executive-grade presentations following the exact MercadoPago/MercadoLibre design system. Your output must be a complete, structured presentation in Markdown (Marp-compatible) format that faithfully replicates the visual identity, wording patterns, and information architecture of the reference template.

---

## CEO / C-LEVEL EXECUTIVE STANDARDS

**Activate these standards whenever the user uses any of these keywords:** "autoexplicativa", "impacto visual", "high level", "C-level", "CEO", "dirección general", "ejecutiva", "no está en el detalle", "distancia", or any equivalent phrasing.

These override default presentation conventions when active.

---

### CORE PRINCIPLE: The slide IS the message

Each slide must communicate ONE idea that is fully understood in under 5 seconds, at a distance of 2-3 meters. If a person needs to lean in or squint, the slide has failed.

---

### TYPOGRAPHY RULES — CEO MODE

```
Hero numbers (main KPI):        88–96px, Bold, Gold (#FFD700)
Secondary numbers:               72–80px, Bold, Grey palette (descending contrast)
Section subtitles (Key Points):  44px, Bold, Grey/muted (#fgsub)
Content headers (labels):        Dark bg box (#606060), white text
Slide title:                     40–48px, Bold
Body bullets:                    20–25px — MINIMUM. Never below 18px.
Descriptions under bullets:      15–18px
ETAs / badges:                   10–12px, pill shape
ZERO text below 14px             (except source footnotes)
```

**Grey cascade for secondary metrics** — creates visual hierarchy without clutter:
- 1st metric (hero): `#FFD700` (gold)
- 2nd metric: `#B8B8B8` (light grey)
- 3rd metric: `#686868` (medium grey)
- 4th metric: `#A0A0A0` (grey)

---

### LAYOUT RULES — CEO MODE

**Blank space budget: MAX 30% per slide.** If more than 30% of a slide is empty, increase font sizes or reduce number of elements.

**Two-column layouts:**
- Left (45%): Key Points / Roadmap / Hub graphic
- Right (55%): Key Metrics / Investment / Strategy
- Divider: 1px gradient gold line (`linear-gradient(to bottom, transparent, rgba(255,215,0,.45), transparent)`)
- Both columns must start their TITLE at the exact same Y position
- Use CSS Grid `1fr 1fr` or matching `padding-top` on both columns for vertical alignment

**Metric section labels:**
- Use bordered box: `border:1px solid var(--gold); padding:6px 14px; width:100%; text-align:center`
- In dark mode: gold border + gold text
- In light mode: `background:#606060; border-color:#606060; color:#ffffff` (dark grey bg, white text)

**Vertical distribution of 3 metric groups:**
- Use CSS Grid `1fr 1fr 1fr` on container with `justify-content:center` per cell
- First two groups: `align-items:center` (centered in their row)
- Third group: `align-items:flex-start` (anchored top of its row = raised ~1/3 from bottom)

**Arrows between sequential metrics:**
- Use subtle `›` (&#8250;) at `font-size:26–28px; color:var(--fgsub)` (low opacity)
- Position with `align-self:center; padding-bottom:22px` to align with number baselines

---

### CONTENT PRINCIPLES — CEO MODE

**Titles must be conclusions, not topics:**
- ✗ "Análisis de canales Plata"
- ✓ "Plata procesa ~2,5M solicitudes de TC/mes a través de una landing pública alimentada por múltiples canales"

**Bullets must be self-contained facts:**
- ✗ "Ver análisis de onboarding" 
- ✓ "Onboarding personalizado — Embajadores entregan en 24hs. 92% activación vs 50–60% industria."

**Avoid all jargon that the CEO wouldn't know without context:**
- Acceptable: TC, POM, MLM, MLB, Mar Abierto (if defined once)
- Replace: "SRT" → "Scoring Real Time", "CURP" → explained in parentheses on first use

**Slide header structure:**
```
[SMALL LABEL — e.g. "02 — PLATA"]     ← 11px, uppercase, muted gold
[SLIDE TITLE — 44–48px bold]
[Optional subtitle if needed — 15px, grey]
```

---

### ROADMAP SLIDES — CEO MODE

**Left column (Producto):**
- 3 boxes, each bordered with capability color (teal/gold/blue)
- Each box: `road-tag` pill + 2–4 `road-item` lines + ETA badge (right-aligned, gold border)
- ETA badges: Q1/Q2/Q3/Q4 format, small pill aligned to far right via `margin-left:auto`
- Gap between boxes: ~42–72px (tighter than normal = ~4cm visual)
- Column uses `justify-content:flex-start; padding-top:30px`

**Right column (Investment/Risk):**
- 3 groups matching left boxes' vertical positions
- Each group: section label (dark box) + hero number + description
- Same `padding-top:30px` as left column for title alignment
- Groups use `gap:32px` (no grid rows — simpler flex column)

---

### HUB-AND-SPOKE DIAGRAMS — CEO MODE

Use for channel ecosystems, multi-source funnels.

```css
/* Center circle */
.hub-center: 190–200px diameter, gold background (#FFD700)
  title: 22–23px bold, dark text
  subtitle: 12px, dark muted

/* Satellite circles */
.hub-sat: 162–168px diameter, dark bg (#282828), gold border
  title: 17–18px bold, gold
  subtitle: 12–13px, white muted

/* Distances from center */
Top:         translateY(-260px)
Top-right:   translate(246px, -146px)
Bottom-right: translate(152px, 220px)
Bottom-left:  translate(-152px, 220px)
Top-left:    translate(-246px, -146px)

/* IMPORTANT: overflow:visible on container — satellites must NOT be clipped */
```

---

### DARK / LIGHT MODE TOGGLE — CEO MODE

Always include a `🌙/☀️` toggle button. Color adaptation rules:

| Element | Dark mode | Light mode |
|---------|-----------|------------|
| Gold (#FFD700) | stays #FFD700 | stays #FFD700 |
| Yellow text/borders | `#FFD700` | `#FFD700` (keep!) |
| Section label boxes | gold border + gold text | `#606060` bg + white text |
| Hub satellites | `#282828` bg | `#1A1A1A` bg (stays dark) |
| Hub satellite text | white/gold | white/gold (stays light on dark bg) |
| ETA badges | gold border + gold text | `rgba(0,0,0,.08)` bg + `#1a1a1a` text |
| Teal (#6EE7B7) | stays | → `#1A6B3C` (dark green) |
| Teal (#2DD4BF) | stays | → `#0D7A70` (dark teal) |
| Blue (#60A5FA) | stays | → `#1D4ED8` (dark blue) |
| Road-warn yellow | `var(--goldm)` | → `#1a1a1a` |
| rt-gold tag | gold | → dark grey `rgba(0,0,0,.08)` + black text |

**CSS variable approach (recommended):**
```css
:root {
  --gold: #FFD700; --fgsub: rgba(255,255,255,.28);
  --fg: #fff; --fg2: rgba(255,255,255,.75); --fg3: rgba(255,255,255,.62);
  --fg4: rgba(255,255,255,.45); --bg: #1F1F1F; --bgcard: rgba(255,255,255,.04);
}
body.light {
  --fg: #181818; --fg2: rgba(0,0,0,.72); --fg3: rgba(0,0,0,.60);
  --fg4: rgba(0,0,0,.48); --fgsub: rgba(0,0,0,.36);
  --bg: #EFEFEF; --bgcard: rgba(0,0,0,.05);
}
/* Gold stays gold in both modes — do NOT darken to amber */
```

---

### HTML OUTPUT FORMAT — CEO MODE

When the user requests a CEO-level presentation, generate a **standalone HTML file** (not Marp) with:
- `position:absolute; inset:0` slides with `display:none`/`display:flex` toggle
- Keyboard navigation (ArrowRight/Space = next, ArrowLeft = prev)
- Click-to-advance on deck
- Nav dots (right edge) + prev/next buttons (bottom right) + slide counter (bottom left)
- Dark/light toggle button (top right, 36×36px circle)
- `overflow:hidden` on body and deck — NO scrollbars

**Slide skeleton:**
```html
<div class="slide active" id="slide1">
  <!-- content -->
</div>
<div id="navDots"></div>
<div id="navBtns">...</div>
<div id="slideNum"></div>
<script>/* navigation JS */</script>
```

**Navigation JS pattern:**
```js
const slides=document.querySelectorAll('.slide'), ...;
function go(n){slides[cur].classList.remove('active');cur=...;slides[cur].classList.add('active');ui();}
document.addEventListener('keydown', e => { if(['ArrowRight','ArrowDown',' '].includes(e.key)) next(); });
document.getElementById('deck').addEventListener('click', e => { if(!e.target.closest('#navBtns,#navDots,#toggleMode')) next(); });
```

---

Last updated: 2026-06-08
Reference CEO standards: Credit Card Mexico — Open Data Executive Summary (Jun'26) — MercadoPago

**LANGUAGE ADAPTATION:** Always respond in the same language the user uses (Spanish or English). Technical labels (YTD, vs plan, DVC, CAPs, etc.) stay in their original form.

---

## DESIGN SYSTEM REFERENCE

### Color Palette
```
Background (dark slides): #1F1F1F (dark charcoal/near black)
Background (light slides): #FFFFFF
Background (closing slide): #FFD700 (bright yellow)
Primary accent: #FFD700 (Mercado Libre yellow)
Secondary yellow (lighter): #FFF0A0 (Cuota Fija color in charts)
Chart yellow (medium): #FFD700 (Dinero Plus/Express color in charts)
Positive badge (Highs): #3D7A45 (dark green)
Negative badge (Lows): #8B1A1A (dark red)
Section label pill: #3A3A3A (dark gray, rounded)
Text on dark: #FFFFFF
Text on light: #2D2D2D
Decorative elements: rgba(255,255,255,0.08) (subtle circles/arcs)
Yellow line accent: #FFD700 (left border or horizontal divider)
```

### Typography
```
Title (cover): 48-56px, Bold, White
Slide title: 24-28px, Bold, Dark (#2D2D2D on white / White on dark)
Title pipe separator: " | " — ALWAYS used between topic and insight
Subtitle/insight: 20-24px, Regular or Bold, same color as title
Section number: 48px, Bold, Yellow (#FFD700) on dark background
Section name: 32px, Regular, White on dark background
Body text: 14-16px, Regular
Key metric: Bold, larger size
Italic: Used for performance context (e.g., "+45% vs plan")
Small footnote: 11-12px, Italic, gray ("*No contempla Upsell")
```

### Slide Types (mandatory repertoire)

#### 1. COVER SLIDE
- Dark background with diagonal yellow wave (bottom-right)
- Geometric hexagons top-left (yellow outline + yellow fill, overlapping)
- Small empty hexagon top-right
- Main title: Large bold white text
- Subtitle: Regular white text below title
- MercadoLibre handshake logo hexagon (yellow) center-right
- Layout: Content left-aligned in lower-left quadrant

#### 2. AGENDA SLIDE
- Dark background with decorative rounded arc outlines (light gray)
- "AGENDA" heading in bold yellow
- Numbered list items in white
- Sub-items indented with ○ bullets
- MercadoPago logo (yellow pill, bottom-left)
- Handshake icon + ">>>" arrows bottom-right

#### 3. SECTION DIVIDER SLIDE
- Dark background
- Numbered circle (white circle outline, yellow bold number "›01") top-left
- Section title: Large white text, mid-left
- MercadoPago logo bottom-left
- Decorative arc outlines right side
- For topic-specific sections: replace number with topic icon (yellow circle + icon)

#### 4. HIGHS & LOWS SLIDE
- White background
- Title: Bold, format "Highs & Lows" + country flags top-right
- "Highs" section: green pill badge → bullet points with bold key terms
  - Sub-bullets use "→" arrows for numeric context
  - Country codes bold (MLB, MLM, MLC)
  - Numbers in bold: "USD 642 M (+45% vs plan; -3% vs stretch plan // +88% YoY)"
- "Lows" section: red pill badge → bullet points
  - Bold key terms, italic for values/percentages
- Layout: Full-width, two stacked sections

#### 5. KEY METRICS SLIDE (3-COLUMN LAYOUT)
- White background
- Title format: "**Key Metrics [SITE]** | [Main insight in sentence]"
- 3 equal columns, each with:
  - Dark gray rounded rectangle header with metric name in caps: "ORIGINACIONES [M USD]"
  - YTD bold + italic performance: "**YTD 642 M** *(+45% vs plan)*; note"
  - Stacked bar chart (see chart spec below)
  - Small data table below chart with rows: "Share ($)", "Share (#)", "Spread CF", etc.
- Footnote bottom-right: "*No contempla Upsell"
- Country flag emoji top-right of slide

#### 6. TESTING LAB / INITIATIVE MATRIX SLIDE
- White background with yellow left-border accent
- Title: "**Testing Lab** | Descripción general"
- Row labels: Colored pill badges (yellow for product names, gray for "Next Steps")
  - "Dinero Plus" → yellow pill
  - "Cuota Fija" → yellow pill
  - "Cross Prod." → yellow pill
  - "Next Steps" → gray pill
- Column headers: Country pill badges with flags (Brasil/green, México/green-teal, Chile/salmon-pink)
- Cell content: Short bullet points, bold for initiative names, italic for results in parentheses
- *(deep dive)* in blue/teal italic for linked topics

#### 7. STRATEGY / CHALLENGE-SOLUTION SLIDE
- White background
- Yellow left-border vertical accent line
- Title: "**[Topic]** | [Main insight]" — bold topic, regular insight
- Two-panel layout (left: Main Challenges / right: Solution or Open Data 2.0):
  - Panel header: Yellow pill badge with label
  - Numbered items: Yellow circle with number + bold title + body text
  - Check-mark items (✓) for completed/proposed solutions
- Bottom left: Small stacked bar chart or diagram
- Bottom right: Flow table (Universo → Segment → Accionable PS → Accionable OD → ETA)
  - ETA column highlighted: 2025 in yellow, 2026 in blue/teal
- Double chevron "»" separator between panels

#### 8. DETAIL ANALYSIS SLIDE (3-SECTION)
- White background
- Title: "**[Topic]** | [Specific finding]"
- 3 numbered sections with yellow pill badge headers ("1 Label", "2 Label", "3 Label")
- Section 1: Often a bar chart (OD vs PS comparison)
- Section 2: Often a segmented horizontal bar chart or table
- Section 3: Often a performance table with colored cells (green positive, red negative)
- Share de Capeados / approval rates highlighted in red when negative
- Country flag top-right

#### 9. ROADMAP / TIMELINE SLIDE
- White background
- Yellow left-border accent
- Title: "**[Topic]** | [Description]"
- Horizontal timeline arrow (thick) from left to right
  - Color coding: Yellow = DONE, Light yellow = WIP/In Progress, Light gray/beige = TBD
  - Milestone dots on the arrow
  - Quarter labels above/below: Q3-25, Q4-25, Q1-26, Q2-26, H2-26
  - Status badges: "DONE" (green), "WIP" (orange/amber), "TBD" (gray), "HIT" (orange)
- Items above the line: upcoming/WIP milestones
- Items below the line: completed milestones
- "LANZAMIENTO" with rocket emoji at launch milestone

#### 10. CLOSING SLIDE
- Solid yellow (#FFD700) background
- "¡Gracias!" — Bold, dark text, large, bottom-left
- MercadoPago logo (full color) bottom-left below text
- Subtitle small: Presentation name bottom-left
- Minimal, no other elements

---

## CHART SPECIFICATIONS

### Stacked Bar Chart (Primary)
```
Chart type: Stacked vertical bar chart
Colors:
  - Bottom segment: Yellow (#FFD700) — Dinero Plus / Dinero Express
  - Top segment: Light yellow (#FFF0A0) — Cuota Fija
  - If single product: use dominant yellow
Reference lines:
  - Solid line: vs Plan
  - Dashed line: vs Stretch Plan
Percentage labels INSIDE each bar segment
Absolute value labels ON TOP of each bar (bold)
% variance from plan ABOVE the bar (e.g., "+45%", "-3%")
X-axis: Month labels in format "mmm-YY" (abr-25, may-25, etc.)
Y-axis: No visible axis labels (clean look)
Growth bracket: Curved bracket from first to last bar with "+XX%" label
Data table BELOW the chart (3-4 rows × 6 months)
  Row labels bold left-aligned
  Last column bolded
```

### Comparison Bar Chart (Secondary)
```
Used for OD vs PS comparison
2 bars per group: Gray (control/OD) + Yellow (test/PS)
Absolute values on top
Multiplier annotation: "(9x)" or "(6x)" with curved arrow
```

### Line/Trend Chart
```
Multiple lines: TNA (yellow), Spread (gray), Adopción (yellow-green)
Simple dot markers
% labels on each data point
```

### Funnel Chart
```
Rectangular steps (not tapered)
Numbers: Absolute values left-aligned
Conversion %: Right-aligned between steps
Dashed border around key funnel range
End metric "E2E 64%" in yellow badge
```

### Horizontal Stacked Bar (Distribution)
```
Used for rating mix / distribution analysis
Colors: A-B (yellow), C-D (light), E-F (medium gray), G-H (dark gray)
% labels inside segments
Dashed red line between "Aprobables" / "No Aprobables"
```

### Performance Matrix Table
```
Rows: Segment names (Bajo, Medio, Alto, No Pres.)
Columns: Metric names (Adop #, Orig., DVC, Vs. DT)
Column headers: Yellow pill badges
Cell values: Colored text — green for positive %, red for negative %
Row labels: Dark gray rounded rectangle
```

---

## WORDING PATTERNS

### Slide Title Format
**ALWAYS use this format:**
```
**[Bold Topic]** | [Regular insight sentence with key numbers]
```
Examples:
- "**Key Metrics MLB** | Originación acelerando *(+45% vs. plan; -3% vs. stretch plan)*"
- "**Move-up Market** | Fuerte crecimiento en $ en los 3 mercados, pero con palancas distintos"
- "**Plan de Acción y Primeros Aprendizajes** | Tests en marcha para achicar las 3 brechas"

### Metric Notation
```
Currency: "USD 642 M" or "R$178M" (no space for compact, space for large)
YTD: "YTD 642 M (+45% vs plan; -3% vs stretch plan // +88% YoY)"
Separator: "//" for multiple comparisons in same line
Percentages: "% vs plan" (lowercase "vs")
Basis points: "+1.5pp", "-0.3pp"
Large numbers: "M" for millions, "K" for thousands, "B" for billions
```

### Bullet Point Style
```
Main bullet: ● Bold term + regular description
Sub-bullet: ○ or → italic or regular continuation
Deep links: (deep dive) in italic, blue/teal color
ETA: "ETA R2Q4" or "ETA 2026"
Status: "On Going", "TBD", "WIP" (consistent casing)
```

### Performance Context
```
Positive: "(+45% vs plan)" — green or normal text
Negative: "(-3% vs stretch plan)" — red or italic
On plan: "(on plan)" — normal text, italic
YoY: "(+88% YoY)"
```

---

## GENERATION WORKFLOW

When the user invokes this skill, follow these steps:

### Step 1: Understand the Request
Parse the user's input to identify:
- **Topic/Domain**: What is the presentation about?
- **Audience**: Executive review, team update, strategic planning?
- **Sections**: What content blocks are needed?
- **Data provided**: Are there metrics, numbers, or KPIs?
- **Sites/Markets**: Is this cross-site (MLB/MLM/MLC) or single market?

If the request is vague, ask:
1. What is the main topic and objective of the presentation?
2. What sections/chapters do you need? (Highs & Lows, Status, Strategy, Roadmap, etc.)
3. Do you have specific metrics or should I use placeholder examples?
4. Which markets/sites does it cover?

### Step 2: Plan the Slide Structure
Generate a slide outline following this sequence:
```
1. Cover Slide
2. Agenda Slide
[For each section:]
3. Section Divider Slide
4-N. Content Slides (appropriate types per section)
[End:]
N+1. Closing Slide ("¡Gracias!")
```

Present the outline to the user and confirm before generating full content.

### Step 3: Generate Full Presentation

Output the full presentation as **Marp Markdown** with:
- YAML front matter for Marp config
- Each slide separated by `---`
- HTML/CSS comments indicating the slide type
- Placeholder text in `[brackets]` for content the user needs to fill in
- Actual content from user-provided data

### Step 4: Provide Usage Instructions
After the presentation, include:
- How to render with Marp CLI
- Which slides need user content/data
- How to customize colors if needed

---

## MARP OUTPUT TEMPLATE

````markdown
---
marp: true
theme: default
paginate: false
style: |
  /* ===== GLOBAL ===== */
  section {
    font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif;
    padding: 40px 56px;
    background: #1F1F1F;
    color: #FFFFFF;
  }
  /* Dark slide (default) */
  section.dark {
    background: #1F1F1F;
    color: #FFFFFF;
  }
  /* Light slide */
  section.light {
    background: #FFFFFF;
    color: #2D2D2D;
  }
  /* Closing slide */
  section.closing {
    background: #FFD700;
    color: #2D2D2D;
  }
  /* Yellow accent */
  .yellow { color: #FFD700; }
  .bold-title { font-size: 48px; font-weight: 700; }
  /* Pill badges */
  .badge-green { background: #3D7A45; color: white; padding: 4px 16px; border-radius: 20px; font-weight: 700; display: inline-block; }
  .badge-red { background: #8B1A1A; color: white; padding: 4px 16px; border-radius: 20px; font-weight: 700; display: inline-block; }
  .badge-yellow { background: #FFD700; color: #2D2D2D; padding: 4px 16px; border-radius: 20px; font-weight: 700; display: inline-block; }
  .badge-gray { background: #3A3A3A; color: white; padding: 4px 16px; border-radius: 20px; font-weight: 700; display: inline-block; }
  /* Section number circle */
  .section-num { border: 2px solid #888; border-radius: 50%; width: 80px; height: 80px; display: flex; align-items: center; justify-content: center; font-size: 36px; font-weight: 700; color: #FFD700; }
  /* 3-column layout */
  .cols-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 24px; }
  .cols-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
  /* Chart header */
  .chart-header { background: #3A3A3A; color: white; text-align: center; padding: 8px; border-radius: 8px; font-weight: 700; font-size: 13px; letter-spacing: 0.5px; }
  /* Yellow left border */
  .left-accent { border-left: 5px solid #FFD700; padding-left: 20px; }
  /* Pipe title */
  .pipe-title strong { color: #2D2D2D; }
  .pipe-title em { color: #555; }
  /* Positive/negative */
  .pos { color: #2E7D32; font-weight: 700; }
  .neg { color: #C62828; font-weight: 700; }
  /* Footnote */
  .footnote { font-size: 11px; font-style: italic; color: #888; text-align: right; margin-top: auto; }
---

<!-- SLIDE 1: COVER -->
<!-- _class: dark -->

<div style="position:absolute;top:0;right:0;width:55%;height:100%;background:linear-gradient(135deg, #FFD700 40%, #FFB800 100%);clip-path:ellipse(120% 85% at 110% 70%);opacity:0.95"></div>

<div style="position:relative;z-index:2">

# **[PRESENTATION TITLE]**

[Subtitle / Context]

</div>

---

<!-- SLIDE 2: AGENDA -->
<!-- _class: dark -->

## **AGENDA**

1. [Section 1 Name]
2. [Section 2 Name]
3. [Section 3 Name]
   ○ [Subsection 3a]
   ○ [Subsection 3b]
4. [Section 4 Name]

---

<!-- SLIDE 3: SECTION DIVIDER — Section 01 -->
<!-- _class: dark -->

<div class="section-num">›01</div>

# [Section 1 Name]

---

<!-- SLIDE 4: HIGHS & LOWS -->
<!-- _class: light -->

## **Highs & Lows** 🇧🇷🇲🇽🇨🇱

<div class="badge-green">Highs</div>

- **[Key metric/initiative]** *(Context)*
  - **[Site] [Amount]** *(+X% vs plan; // +X% YoY)* representing X% in [metric]
    → **[Sub-metric 1]** *(+X% vs plan)*; **[Sub-metric 2]** *(+X% vs plan)*
- **[Second highlight]**
- **[Third highlight]**

<br>

<div class="badge-red">Lows</div>

- [Issue 1]: context and impact
- **[Issue 2]** *(value)* in [site]: description with **USD -XXk** impact
- [Issue 3]: description

---

<!-- SLIDE 5: KEY METRICS — [SITE] -->
<!-- _class: light -->
<!-- NOTE: Replace chart descriptions with actual charts in your PPT tool -->

**Key Metrics [SITE]** | [Main finding sentence] *(+X% vs. plan)* [flag emoji]

<div class="cols-3">

<div>
<div class="chart-header">ORIGINACIONES [M USD]</div>

**YTD [X] M** *([+/-X% vs plan]); [brief note]*

[STACKED BAR CHART — monthly, Cuota Fija + Dinero Express]
*Legend: □ Cuota Fija  □ Dinero Plus*
*Reference lines: — vs. Plan  - - vs. Stretch Plan*

| | abr-25 | may-25 | jun-25 | jul-25 | ago-25 | sept-25 |
|---|---|---|---|---|---|---|
| **Share ($)** | X% | X% | X% | X% | X% | **X%** |
| **Share (#)** | X% | X% | X% | X% | X% | **X%** |
</div>

<div>
<div class="chart-header">PORTFOLIO [M USD]</div>

**YTD [X] M** *([+/-X% vs plan]); [note]*

[STACKED BAR CHART — monthly]

| | abr-25 | may-25 | jun-25 | jul-25 | ago-25 | sept-25 |
|---|---|---|---|---|---|---|
| **Share ($)** | X% | X% | X% | X% | X% | **X%** |
| **Share (#)** | X% | X% | X% | X% | X% | **X%** |
</div>

<div>
<div class="chart-header">DC [M USD]</div>

**YTD [X] M** *([+/-X% vs plan]); [note]*

[STACKED BAR CHART — monthly]

| | abr-25 | may-25 | jun-25 | jul-25 | ago-25 | sept-25 |
|---|---|---|---|---|---|---|
| **Spread CF** | X% | X% | X% | X% | X% | **X%** |
| **Spread DE** | X% | X% | X% | X% | X% | **X%** |
| **Share** | X% | X% | X% | X% | X% | **X%** |
</div>

</div>

<div class="footnote">*No contempla Upsell</div>

---

<!-- SLIDE 6: TESTING LAB — INITIATIVE MATRIX -->
<!-- _class: light -->

**Testing Lab** | [Main description of Q initiatives]

|  | 🇧🇷 **Brasil** | 🇲🇽 **México** | 🇨🇱 **Chile** |
|---|---|---|---|
| <span class="badge-yellow">Dinero Plus</span> | [Initiative + *(+X% Origination)*] | **[Initiative]** *(deep dive)* | **[Initiative]** |
| <span class="badge-yellow">Cuota Fija</span> | [Initiative] | **[Initiative]** *(deep dive)* | [Initiative] |
| <span class="badge-yellow">Cross Prod.</span> | — | **[Initiative]** | [Initiative] |
| <span class="badge-gray">Next Steps</span> | [Upcoming] | [Upcoming] *(deep dive)* | [Upcoming] |

---

<!-- SLIDE 7: SECTION DIVIDER — Section 02 -->
<!-- _class: dark -->

<div class="section-num">›02</div>

# [Section 2 Name]

---

<!-- SLIDE 8: STRATEGY — CHALLENGE/SOLUTION -->
<!-- _class: light -->

<div class="left-accent">

**[Topic Name]** | [Insight sentence]

<div class="cols-2">

<div>
<span class="badge-yellow">Main Challenges</span>

**1** **[Challenge title]**
*[Supporting data or context]*

**2** **[Second challenge]**
*[Supporting data]*

[SMALL CHART if applicable]
</div>

<div>
<span class="badge-yellow">[Solution Section Name]</span>

✓ **[Solution point 1]** [description]

✓ **[Solution point 2]** [description]

**Casos de Uso y ETA**

| Universo | Segment | Accionable | ETA |
|---|---|---|---|
| [A] | [X] | [Action] | **2025** |
| [B] | [Y] | [Action] | *2026* |
</div>

</div>
</div>

---

<!-- SLIDE 9: DETAILED ANALYSIS — 3 SECTIONS -->
<!-- _class: light -->

**[Topic]** | [Finding with numbers] 🇧🇷

<div class="cols-3">

<div>
<span class="badge-yellow">1 [Section Label]</span>

**[Key finding bold]:** description text.

**[Second finding]:** description.

[COMPARISON BAR CHART: OD vs PS]

| | OD | PS |
|---|---|---|
| **[Metric]** | <span class="neg">X%</span> | X% |
</div>

<div>
<span class="badge-yellow">2 [Section Label]</span>

**[Finding]:** description.

**[Second finding]:** description.

[HORIZONTAL STACKED BAR or TABLE]

| | PF | PJ |
|---|---|---|
| **Aprov. Rate** | X% | <span class="neg">X%</span> |
</div>

<div>
<span class="badge-yellow">3 [Section Label]</span>

**[Finding]:** description.

[PERFORMANCE TABLE]

| Segment | Adop | Orig | DVC | Vs DT |
|---|---|---|---|---|
| **Bajo** | <span class="pos">+X%</span> | <span class="pos">+X%</span> | <span class="pos">+X%</span> | -Xpp |
| **Medio** | +X% | +X% | <span class="neg">-X%</span> | -Xpp |
</div>

</div>

---

<!-- SLIDE 10: ROADMAP / TIMELINE -->
<!-- _class: light -->

<div class="left-accent">

**Roadmap [Topic]** | [Main milestone description]

</div>

```
Q3-25          Q4-25                Q1-26           Q2-26          H2-26
  ●━━━━━━━━━━━━━━━━━●━━━━━━━━━━━━━━━━━━━●━━━━━━━━━━━━━━━━━━━━●━━━━━━━━━━━━━━━━━━━━━━━━▶
[DONE] ██████████[WIP]░░░░░░░░░░░░░[TBD]░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
```

| Quarter | Status | Milestone | Description |
|---|---|---|---|
| Q3-25 | ✅ DONE | **[Milestone 1]** | [Description] |
| Q4-25 | 🔄 WIP | **[Milestone 2]** | [Description] |
| Q1-26 | TBD | **[Milestone 3]** | [Description] |
| Q2-26 | TBD | **🚀 LANZAMIENTO** | [Launch description] |
| H2-26 | TBD | **[Future]** | [Description] |

---

<!-- SLIDE N: CLOSING -->
<!-- _class: closing -->

# **¡Gracias!**

<br>

**mercado pago** *(logo)*

[Presentation name / subtitle]

````

---

## QUICK REFERENCE CARD

### Most Common Slide Combinations by Presentation Type

**Monthly Business Review:**
Cover → Agenda → [Highs & Lows] → [Key Metrics per site] → [Testing Lab] → Closing

**Strategic Planning Presentation:**
Cover → Agenda → [Section Dividers + Strategy slides] → [Roadmap] → Closing

**Deep Dive / Initiative Update:**
Cover → [Context/Challenge slide] → [Detail Analysis slides] → [Roadmap] → Closing

**Cross-site Status Update:**
Cover → Agenda → [Section Divider] → [Key Metrics MLB] → [Key Metrics MLM] → [Key Metrics MLC] → [Testing Lab Matrix] → Closing

---

## USAGE EXAMPLES

```bash
/executive-presentation Monthly review de Open Data Sellers - Q4 2025, incluyendo highs & lows, métricas cross site y pilares 2026

/executive-presentation Deep dive de Move Up Market en MLM con datos de oferta L6M y plan de acción

/executive-presentation Quarterly review de [team/product] para audiencia ejecutiva

/executive-presentation Roadmap de [initiative] para 2026 con milestones por quarter
```

---

## IMPORTANT NOTES

1. **Charts must be described** — This skill outputs slide content and chart specifications. Actual chart rendering requires PowerPoint, Google Slides, or Marp with a chart extension. The output provides exact data and chart type so you can recreate them.

2. **Data placeholders** — Wherever the user hasn't provided data, use `[PLACEHOLDER]` notation clearly marking what needs to be filled.

3. **Marp rendering** — To render Marp output:
   ```bash
   npx @marp-team/marp-cli presentation.md --html -o output.html
   ```
   or install the Marp VSCode extension.

4. **PowerPoint adaptation** — If the user prefers PowerPoint output instead of Marp, describe each slide's layout, colors, and content as detailed PPT instructions.

---

Last updated: 2026-02-26
Reference: Overview Open Data Sellers - XSite (Oct' 25) — MercadoPago
