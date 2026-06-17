---
name: starmeup-performance-review
description: Scrapes StarMeUp performance review data for each team member (feedbacks 360°, autoevaluation, leader evaluation), generates per-person Markdown reports, and then spawns parallel AI agents to produce structured analysis.md and a rich 7-chapter HTML presentation with MELI culture + Experience Maps cross-reference.
argument-hint: '[--output-dir /path/to/output]'
allowed-tools: Bash, AskUserQuestion, Agent, Write, Edit
---

# StarMeUp Performance Review Scraper

Automates extraction of performance review data from StarMeUp (`talent-mercadolibre.starmeup.com`) and generates per-person output files using Playwright with a persistent browser profile (no credentials required after first login).

## What it generates

For each team member:
- `output/{NAME}/feedbacks.md` — All 360° feedbacks (reviewer name, highlights, improvements)
- `output/{NAME}/autoevaluation.md` — Full self-evaluation text
- `output/{NAME}/evaluation.md` — Leader evaluation (Qué/Cómo verdict + full text)
- `output/{NAME}/analysis.md` — Structured intermediate analysis with Experience Map scores, MELI cultural pillar scores, and narrative per chapter
- `output/{NAME}/presentation.html` — 7-chapter AI-powered HTML presentation with MELI culture + Experience Maps cross-reference:
  - **Cap 1**: A Jornada 2025 (narrative + deliveries)
  - **Cap 2**: Como o Time Enxerga Você (360° feedback synthesis, no reviewer names)
  - **Cap 3**: A Visão da Liderança (manager assessment)
  - **Cap 4**: Experience Map radar chart + 4 dimensions
  - **Cap 5**: 6 MELI cultural pillars scored
  - **Cap 6**: Fortalezas e Oportunidades (Continue/Start)
  - **Cap 7**: Plano 2026 (Q2/Q3/Q4 roadmap)

Global output:
- `feedbacks_output.json` — All data in a single JSON file
- `feedbacks_output.csv` — CSV with all feedback rows

---

## Execution steps

### Step 1: Resolve script location

Find the skill's `scripts/` directory relative to this SKILL.md file:

```bash
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(dirname "$(dirname "$SKILL_DIR")")"
SCRIPT_PATH="$PLUGIN_ROOT/scripts/scrape_feedbacks.py"
echo "Script found at: $SCRIPT_PATH"
```

Use the Bash tool to run:
```bash
SKILL_MD_PATH=$(find ~/.claude -name "SKILL.md" -path "*/starmeup-performance-review/SKILL.md" 2>/dev/null | head -1)
SCRIPT_PATH="$(dirname "$(dirname "$(dirname "$SKILL_MD_PATH")")")/scripts/scrape_feedbacks.py"
echo "$SCRIPT_PATH"
```

### Step 2: Verify Python 3 is available

```bash
python3 --version 2>/dev/null || echo "NOT_FOUND"
```

If Python 3 is not found:

- **macOS**: Install with `brew install python3` (requires Homebrew). If Homebrew is missing, prompt the user to install it from https://brew.sh first.
- **Linux**: Install with `sudo apt-get install python3 python3-pip` (Debian/Ubuntu) or `sudo yum install python3` (RHEL/CentOS).
- **Windows (WSL)**: Install with `sudo apt-get install python3 python3-pip`.

After installing, verify again with `python3 --version` before continuing.

### Step 3: Verify pip is available

```bash
python3 -m pip --version 2>/dev/null || echo "NOT_FOUND"
```

If pip is not found, use the built-in fallback first:

```bash
python3 -m ensurepip --upgrade
```

If `ensurepip` is not available (e.g., some Linux distros without the full Python distribution), use the official bootstrap script as a last resort:

```bash
curl -sS https://bootstrap.pypa.io/get-pip.py | python3
```

### Step 4: Verify Playwright is installed

```bash
python3 -c "import playwright; print('playwright ok')" 2>/dev/null || echo "NOT_INSTALLED"
```

If Playwright is not installed, run:

```bash
pip install playwright && playwright install chromium
```

If `playwright install chromium` fails due to missing system dependencies on Linux:

```bash
playwright install-deps chromium && playwright install chromium
```

Then confirm installation succeeded before proceeding.

### Step 5: Determine output directory

If `--output-dir` was passed in `$ARGUMENTS`, extract and use that path.

Otherwise, default to: `$PWD/output`

Inform the user:
> Output will be saved to: `{output_dir}`

### Step 6: Privacy confirmation

Before running the scraper, ask the user for explicit confirmation using the `AskUserQuestion` tool:

> **⚠️ Privacy notice**
>
> This script will extract and save locally the following data for each team member:
> - 360° feedbacks (reviewer names, highlights, improvements)
> - Self-evaluation and leader evaluation texts
> - Names and job titles
>
> Output will be saved to: `{output_dir}`
>
> Do you confirm you have authorization to process this data? (yes / no)

If the user answers anything other than an explicit confirmation (yes / y / sí / s), **stop immediately** — do not run the script.

### Step 7: Run the scraper

Always pass `--no-html` so the scraper only generates the markdown files — the subagents in Step 9 will create the rich `presentation.html` from `analysis.md`.

If `--output-dir` was provided (Step 5), pass it along:

```bash
python3 "$SCRIPT_PATH" --output-dir "$OUTPUT_DIR_ARG" --no-html
```

Otherwise:

```bash
python3 "$SCRIPT_PATH" --no-html
```

The script will:
1. Open a Chromium browser window using a persistent profile at `~/.playwright-starmeup-profile`
2. Navigate to `https://talent-mercadolibre.starmeup.com/myteam/performance`
3. If not logged in, **wait up to 5 minutes** for the user to log in manually (SSO/SAML)
4. Automatically extract data for all team members
5. Save output files to `./output/{NAME}/`

**Important:** The browser window will open visibly. The user must log in during the first run. On subsequent runs, the session is reused automatically.

### Step 8: Report scraper results

After the script finishes, list the generated files:

```bash
find ./output -type f | sort
```

Then report to the user:
- How many team members were processed
- Where the output files are located
- Any errors encountered (from script stdout/stderr)

### Step 9: Spawn parallel analysis agents

After the scraper finishes, discover all person directories and spawn one subagent **per person in parallel** (all Agent tool calls in a single message turn).

First, find all valid person directories (those that contain `autoevaluation.md`):

```bash
find "$OUTPUT_DIR" -mindepth 1 -maxdepth 1 -type d | sort
```

For each directory that contains `autoevaluation.md`, spawn one Agent tool call. All Agent calls must be sent in a **single message** so they run in parallel.

Also resolve `PLUGIN_ROOT` — the directory two levels above this SKILL.md:
```bash
SKILL_MD_PATH=$(find ~/.claude -name "SKILL.md" -path "*/starmeup-performance-review/SKILL.md" 2>/dev/null | head -1)
PLUGIN_ROOT="$(dirname "$(dirname "$(dirname "$SKILL_MD_PATH")")")"
echo "$PLUGIN_ROOT"
```

**For each person directory, use this exact Agent task prompt** (substituting `{PERSON_DIR}`, `{PLUGIN_ROOT}`):

---

> You are a performance review analyst for Mercado Libre. Your task is to analyze one team member's performance data and generate two files:
> 1. `analysis.md` — structured intermediate analysis
> 2. `presentation.html` — rich 7-chapter HTML presentation
>
> **Person folder:** `{PERSON_DIR}`
>
> **Files to read:**
> - `{PERSON_DIR}/autoevaluation.md` — self-evaluation
> - `{PERSON_DIR}/evaluation.md` — manager evaluation
> - `{PERSON_DIR}/feedbacks.md` — 360° feedback from peers
> - `{PLUGIN_ROOT}/scripts/culture-pt.md` — MELI cultural principles
> - `{PLUGIN_ROOT}/scripts/experience-maps.md` — Experience Map dimensions
> - `{PLUGIN_ROOT}/scripts/expectations-it.md` — Seniority expectations
>
> **Analysis steps:**
>
> 1. Detect the person's **name** and **role** from `evaluation.md`
> 2. Detect **level** from role: "Developer"→Developer/SEED, "Engineer"/"Ssr"→Engineer/SEED, "Project Leader"→PL/GARDENER, "Technical Leader"→TL/GARDENER, "Sr. Engineer"→Sr.Engineer/SEED
> 3. Detect **language** by reading the full text of `autoevaluation.md`:
>    - **Portuguese** if the text contains words like: `você`, `seu`, `sua`, `avaliação`, `desempenho`, `equipe`, `reuniões`, `também`, `minhas`, `foram`
>    - **Spanish** if the text contains words like: `yo `, `mis `, `fue `, `los `, `las `, `con `, `también`, `mi `, `trabajo`, `equipo`, `durante`
>    - When in doubt, count PT-specific vs ES-specific words and pick the dominant one. **Default to Spanish** if no clear signal.
>    - Store as `idioma: pt` or `idioma: es`
> 4. **Set all labels based on detected language.** Use this translation table for every piece of text you write:
>
>    | Concept | PT 🇧🇷 | ES 🇦🇷/🇲🇽 |
>    |---------|--------|---------|
>    | Overall verdict | Acima das Expectativas / Dentro das Expectativas / Abaixo das Expectativas | Por Encima de las Expectativas / Dentro de las Expectativas / Por Debajo de las Expectativas |
>    | Pill text | Acima / Dentro / Abaixo | Por Encima / Dentro / Por Debajo |
>    | Stage | SEED / GARDENER / NATURE | SEED / GARDENER / NATURE |
>    | Cap 1 title | A Jornada de 2025 | El Recorrido 2025 |
>    | Cap 2 title | Como o Time Enxerga Você | Cómo te Ve el Equipo |
>    | Cap 3 title | A Visão da Liderança | La Visión del Liderazgo |
>    | Cap 4 title | Onde Você Está: Experience Map | Dónde Estás: Experience Map |
>    | Cap 5 title | Princípios Culturais MELI | Principios Culturales MELI |
>    | Cap 6 title | Fortalezas e Oportunidades | Fortalezas y Oportunidades |
>    | Cap 7 title | O Próximo Andar: Plano 2026 | El Próximo Nivel: Plan 2026 |
>    | Hero subtitle | Performance Review · Ciclo 2025 | Performance Review · Ciclo 2025 |
>    | Continue section | ✅ Continue | ✅ Continúa |
>    | Start section | 🚀 Start | 🚀 Empieza |
>    | Quarter labels | Q2 2026 / Q3 2026 / Q4 2026 | Q2 2026 / Q3 2026 / Q4 2026 |
>    | EM dim 1 | Autonomia & Complexidade | Autonomía & Complejidad |
>    | EM dim 2 | Conhecimentos | Conocimientos |
>    | EM dim 3 | Escopo & Impacto | Alcance & Impacto |
>    | EM dim 4 | Network & Influência | Red & Influencia |
>    | Pillar 1 | Criamos Valor para o Usuário | Creamos Valor para el Usuario |
>    | Pillar 2 | Empreendemos Assumindo Riscos | Emprendemos Asumiendo Riesgos |
>    | Pillar 3 | Executamos com Excelência | Ejecutamos con Excelencia |
>    | Pillar 4 | Estamos Sempre em Beta | Siempre en Beta |
>    | Pillar 5 | Competimos em Equipe para Vencer | Competimos en Equipo para Ganar |
>    | Pillar 6 | Damos o Máximo e nos Divertimos | Damos lo Máximo y nos Divertimos |
>
>    **ALL prose, chapter titles, labels, pill text, radar chart labels, quarter focus text, and closing paragraph must be written in the detected language.**
>
> 5. Set **expected baseline score**: Jr=1.0, Dev=1.5, Engineer=2.0, Sr=2.5, PL/TL=2.5
> 6. Score **4 Experience Map dimensions** (0–3 scale, use decimals) using the names from the translation table above
> 7. Score **6 MELI cultural pillars** (1–3, use 3=above/2=within/1=below) using the names from the translation table above
>
> **Write `analysis.md`** to `{PERSON_DIR}/analysis.md` with this exact structure.
> **All prose, titles, veredicto values, and narrative text must be in the language detected in step 3.**
>
> ```markdown
> # Analysis: {Full Name}
>
> ## Meta
> - name: {Title Case Name}
> - cargo: {role}
> - nivel: {level}
> - etapa: {SEED/GARDENER/NATURE}
> - overall: {use translated overall verdict from step 4 table}
> - idioma: {pt/es}
>
> ## Cap 1 — A Jornada 2025
> ### narrativa
> {1-2 paragraph narrative with **bold** key phrases}
>
> ### entregas
> - {Title}: {description}
> (3-7 deliveries from autoevaluation.md)
>
> ## Cap 2 — Como o Time Enxerga Você
> [Synthesize feedbacks.md — NEVER include reviewer names]
> ### destaque
> - {Strength title}: {text}
> (3-6 recurring themes from positive feedback)
> ### mejorar
> - {Opportunity title}: {text}
> (2-4 recurring themes from improvement feedback)
>
> ## Cap 3 — A Visão da Liderança
> ### narrativa_lider
> {Summary of manager's overall assessment}
> ### destacar
> - {Highlight}: {text from evaluation.md strengths}
> ### oportunidades
> - {Opportunity}: {text from evaluation.md growth areas}
>
> ## Cap 4 — Experience Map
> ### scores
> - autonomia_complexidade: {score}
> - conhecimentos: {score}
> - escopo_impacto: {score}
> - network_influencia: {score}
> - esperado_baseline: {baseline}
> ### dimensao_autonomia
> veredicto: {use translated pill text from step 4 table}
> check: {evidence from evaluations}
> oportunidade: {growth area}
> ### dimensao_conhecimentos
> veredicto: {use translated pill text from step 4 table}
> check: {evidence from evaluations}
> oportunidade: {growth area}
> ### dimensao_escopo
> veredicto: {use translated pill text from step 4 table}
> check: {evidence from evaluations}
> oportunidade: {growth area}
> ### dimensao_network
> veredicto: {use translated pill text from step 4 table}
> check: {evidence from evaluations}
> oportunidade: {growth area}
>
> ## Cap 5 — Princípios Culturais MELI
> ### criamos_valor
> score: {1-3}
> veredicto: {use translated pill text from step 4 table}
> texto: {1-2 sentence narrative based on evidence}
> ### empreendemos
> score: {1-3}
> veredicto: {use translated pill text from step 4 table}
> texto: {1-2 sentence narrative based on evidence}
> ### executamos
> score: {1-3}
> veredicto: {use translated pill text from step 4 table}
> texto: {1-2 sentence narrative based on evidence}
> ### beta_continuo
> score: {1-3}
> veredicto: {use translated pill text from step 4 table}
> texto: {1-2 sentence narrative based on evidence}
> ### competimos_equipe
> score: {1-3}
> veredicto: {use translated pill text from step 4 table}
> texto: {1-2 sentence narrative based on evidence}
> ### damos_maximo
> score: {1-3}
> veredicto: {use translated pill text from step 4 table}
> texto: {1-2 sentence narrative based on evidence}
>
> ## Cap 6 — Fortalezas e Oportunidades
> ### continue
> 1. {Title}: {explanation}
> 2. {Title}: {explanation}
> (2-4 items total)
> ### start
> 1. {Title}: {explanation}
> 2. {Title}: {explanation}
> (2-4 items total)
>
> ## Cap 7 — Plano 2026
> ### q2
> foco: {key Q2 focus area}
> ### q3
> foco: {key Q3 focus area}
> ### q4
> foco: {key Q4 focus area}
> ### cierre
> {Closing motivational paragraph}
> ```
>
> **Write `presentation.html`** to `{PERSON_DIR}/presentation.html` using the following specification:
>
> Use these CDN links in `<head>`:
> - Google Fonts: Inter (400;500;600;700;800;900) — `https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap`
> - Tailwind CSS: `https://cdn.tailwindcss.com`
> - Chart.js: `https://cdn.jsdelivr.net/npm/chart.js`
>
> Required custom CSS (inline `<style>` tag after CDN links):
> ```css
> body { font-family: 'Inter', sans-serif; }
> .pill { display:inline-flex; align-items:center; padding:.2rem .75rem; border-radius:9999px; font-size:.7rem; font-weight:700; letter-spacing:.05em; text-transform:uppercase; }
> .pill-acima  { background:#dcfce7; color:#15803d; }
> .pill-dentro { background:#dbeafe; color:#1d4ed8; }
> .pill-abaixo { background:#fee2e2; color:#b91c1c; }
> .chapter-number { font-size:4rem; font-weight:900; line-height:1; opacity:.07; position:absolute; top:-.5rem; left:1.5rem; user-select:none; }
> .bar-bg  { background:#e2e8f0; border-radius:9999px; height:8px; overflow:hidden; }
> .bar-fill { height:100%; border-radius:9999px; }
> .quote-mark { font-size:4rem; line-height:0; vertical-align:-.75rem; opacity:.2; font-family:Georgia,serif; }
> ```
>
> HTML structure — wrap everything in `<body class="bg-slate-100 min-h-screen p-6 md:p-10"><div class="max-w-4xl mx-auto space-y-8">`:
>
> **⚠️ ALL chapter titles, labels, pill text, radar labels, and prose must be in the language detected in step 3. Use the translation table from step 4.**
>
> **Hero** (`bg-gradient-to-br from-indigo-600 via-violet-700 to-purple-800 rounded-3xl p-10 text-white`):
> - Name in `<h1 class="text-4xl md:text-5xl font-black tracking-wide uppercase">`
> - Role + "Performance Review · Ciclo 2025" in subtitle
> - 2×2 grid (`grid grid-cols-2 md:grid-cols-4 gap-4 mt-8`) with `bg-white/10 backdrop-blur rounded-2xl p-4 text-center` cards: year (2025), level, overall verdict (translated), stage
>
> **Cap 1** — title from translation table (`bg-white rounded-3xl p-8 shadow-sm relative overflow-hidden`):
> - `<div class="chapter-number">01</div>`
> - Section title (translated) + narrativa paragraph in detected language (wrap bold key phrases in `<strong>`)
> - Delivery list: each delivery as `<div class="flex items-start gap-3">` with `<div class="bg-indigo-500 rounded-full w-2.5 h-2.5 mt-2 shrink-0"></div>` dot + `<div><strong>{title}</strong> — {description}</div>`
>
> **Cap 2** — title from translation table (`bg-white rounded-3xl p-8 shadow-sm relative overflow-hidden`):
> - `<div class="chapter-number">02</div>`
> - 2-column grid (`grid md:grid-cols-2 gap-6 mt-6`): left column green-50 strength cards (`bg-green-50 border border-green-100 rounded-2xl p-4`) | right column amber-50 opportunity cards (`bg-amber-50 border border-amber-100 rounded-2xl p-4`)
> - Each card: `<strong>{title}</strong><p class="text-sm text-slate-600 mt-1">{text}</p>` — NEVER include reviewer names
>
> **Cap 3** — title from translation table (`bg-white rounded-3xl p-8 shadow-sm relative overflow-hidden`):
> - `<div class="chapter-number">03</div>`
> - Slate-50 quote box: `<div class="bg-slate-50 rounded-2xl p-6 mt-6"><span class="quote-mark">"</span><p class="text-slate-700 italic mt-2">{narrativa_lider}</p></div>`
> - 2-column: green highlight cards | amber opportunity cards (same pattern as Cap 2)
>
> **Cap 4** — title from translation table + `[{NIVEL}]` (`bg-white rounded-3xl p-8 shadow-sm relative overflow-hidden`):
> - `<div class="chapter-number">04</div>`
> - 2-column layout (`grid md:grid-cols-2 gap-8 mt-6`):
>   - Left: `<canvas id="competencyRadarChart" width="320" height="320"></canvas>`
>   - Right: 4 dimension rows using translated dimension names, each with name + `.pill` badge (translated) + `.bar-bg`/`.bar-fill` (width = score/3 * 100%) + bullet evidence text
>
> **Cap 5** — title from translation table (`bg-white rounded-3xl p-8 shadow-sm relative overflow-hidden`):
> - `<div class="chapter-number">05</div>`
> - 6 rows (`flex flex-col md:flex-row items-start gap-4 p-6 rounded-2xl mt-4`): translated pillar name + italic subtitle + body text in detected language + `.pill` badge (translated) pushed right via `ml-auto`
> - Use `bg-green-50` for above/Acima/Por Encima, `bg-slate-50` for within/Dentro, `bg-red-50` for below/Abaixo/Por Debajo
>
> **Cap 6** — title from translation table (`bg-white rounded-3xl p-8 shadow-sm relative overflow-hidden`):
> - `<div class="chapter-number">06</div>`
> - 2-column grid: left "✅ Continúa/Continue" numbered list with green circles (①②③④) | right "🚀 Empieza/Start" numbered list with amber circles
>
> **Cap 7** — title from translation table (`bg-gradient-to-br from-indigo-600 via-violet-700 to-purple-800 rounded-3xl p-10 text-white`):
> - 3 quarter blocks in a grid (`grid md:grid-cols-3 gap-6 mt-8`): each with `bg-white/10 backdrop-blur rounded-2xl p-6`, white pill badge "Q2 2026" / "Q3 2026" / "Q4 2026", and focus text in detected language
> - Closing paragraph in `<div class="bg-white/10 backdrop-blur rounded-2xl border border-white/20 p-6 mt-8 text-center">` in detected language
>
> **Radar chart script** — place at the bottom of `<body>` before `</body>`:
> ```html
> <script>
> document.addEventListener('DOMContentLoaded', function() {
>   new Chart(document.getElementById('competencyRadarChart'), {
>     type: 'radar',
>     data: {
>       labels: [/* use translated dimension names from step 4 table in ALL CAPS */],
>       datasets: [
>         {
>           label: 'Esperado {NIVEL}',
>           data: [{baseline},{baseline},{baseline},{baseline}],
>           borderColor:'rgba(100,116,139,0.5)',
>           backgroundColor:'rgba(100,116,139,0.08)',
>           borderWidth:2,
>           borderDash:[5,5],
>           pointBackgroundColor:'rgba(100,116,139,0.5)',
>           pointRadius:3
>         },
>         {
>           label: '{NAME} — 2025',
>           data: [{s_autonomia},{s_conhecimentos},{s_escopo},{s_network}],
>           borderColor:'rgba(99,102,241,1)',
>           backgroundColor:'rgba(99,102,241,0.15)',
>           borderWidth:2.5,
>           pointBackgroundColor:'rgba(99,102,241,1)',
>           pointRadius:5
>         }
>       ]
>     },
>     options: {
>       responsive: true,
>       scales: { r: { min: 0, max: 3, ticks: { stepSize: 1 } } },
>       plugins: { legend: { position: 'bottom' } }
>     }
>   });
> });
> </script>
> ```
> Replace `{baseline}`, `{s_autonomia}`, `{s_conhecimentos}`, `{s_escopo}`, `{s_network}` with the actual numeric scores from `analysis.md`. Replace `{NIVEL}` and `{NAME}` with the person's level and name.

---

### Step 10: Report analysis results

After all parallel agents complete:

1. List all generated `analysis.md` and `presentation.html` files:
```bash
find "$OUTPUT_DIR" -name "analysis.md" -o -name "presentation.html" | sort
```

2. For each person directory, check whether both files exist and report:
   - ✅ Person name — `analysis.md` and `presentation.html` generated
   - ❌ Person name — analysis failed (file missing)

3. Suggest to the user:
> Open the HTML files in your browser to review. You can do so with:
> ```
> open {OUTPUT_DIR}/{NAME}/presentation.html
> ```

---

## Notes

- **First run**: Browser opens and waits for manual SSO login. Subsequent runs reuse the session.
- **Script location**: The scraper is in `scripts/scrape_feedbacks.py` within this plugin.
- **No credentials stored**: Uses Playwright's persistent context — the browser profile stores cookies.
- **Selector resilience**: The script uses class-name partial matching (`[class*='...']`) to handle StarMeUp's dynamic class names.
- **React SPA loading**: The script uses multiple wait strategies (`networkidle` + explicit `wait_for_selector`) to handle StarMeUp's async rendering.

---

## Usage examples

**Basic run from your project directory:**
```
/starmeup-performance-review
```
→ Runs the scraper, saves output to `./output/`

**With custom output directory:**
```
/starmeup-performance-review --output-dir /Users/me/reviews/2025
```
→ Saves output to `/Users/me/reviews/2025/`
