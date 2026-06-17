#!/usr/bin/env python3
"""
OD Analyst Agent — Adaptive McKinsey-style report generator.

Uses Claude with tool_use to autonomously:
  1. Query BQ for standard metrics
  2. Identify what's interesting / anomalous
  3. Run additional investigative queries as needed
  4. Generate a McKinsey C-level HTML report adapted to THIS period's story

The agent decides what to investigate, what charts to include, and how to frame the narrative.
"""

import os
import sys
import io
import json
import datetime
import calendar
import argparse
import traceback
import requests
from pathlib import Path
from google.cloud import bigquery
import anthropic
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── Config ────────────────────────────────────────────────────────────────────
SCRIPT_DIR      = Path(__file__).parent
BILLING_PROJECT = "meli-bi-data"
BQ_TABLE        = "meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL"
LOG_FILE        = SCRIPT_DIR / "run_log.txt"
MAX_TOOL_CALLS  = 14   # safety limit on BQ queries

# ── Env loading ───────────────────────────────────────────────────────────────
def _load_env():
    env_file = SCRIPT_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip())
    if not os.environ.get("ANTHROPIC_API_KEY"):
        try:
            cfg = Path.home() / ".claude" / "config.json"
            key = json.loads(cfg.read_text(encoding="utf-8", errors="replace")).get("primaryApiKey", "")
            if key:
                os.environ["ANTHROPIC_API_KEY"] = key
        except Exception:
            pass

_load_env()

# ── Logging ───────────────────────────────────────────────────────────────────
def log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# ── Period calculation ────────────────────────────────────────────────────────
def get_weekly_period(ref: datetime.date) -> dict:
    days_since_monday = ref.weekday()
    if days_since_monday == 0:
        curr_end   = ref - datetime.timedelta(days=1)
        curr_start = curr_end - datetime.timedelta(days=6)
    else:
        curr_start = ref - datetime.timedelta(days=days_since_monday + 7)
        curr_end   = curr_start + datetime.timedelta(days=6)
    prev_end   = curr_start - datetime.timedelta(days=1)
    prev_start = prev_end - datetime.timedelta(days=6)
    return {
        "mode": "weekly",
        "curr_start": curr_start, "curr_end": curr_end,
        "prev_start": prev_start, "prev_end": prev_end,
        "label":      f"Semana {curr_start.strftime('%d %b')} - {curr_end.strftime('%d %b %Y')}",
        "prev_label": f"Semana {prev_start.strftime('%d %b')} - {prev_end.strftime('%d %b %Y')}",
        "period_name": f"Semana {curr_start.strftime('%d/%m')} - {curr_end.strftime('%d/%m/%Y')}",
        "comparison_label": "WoW",
    }

def get_monthly_period(ref: datetime.date) -> dict:
    first_this = ref.replace(day=1)
    curr_end   = first_this - datetime.timedelta(days=1)
    curr_start = curr_end.replace(day=1)
    prev_end   = curr_start - datetime.timedelta(days=1)
    prev_start = prev_end.replace(day=1)
    yoy_start  = curr_start.replace(year=curr_start.year - 1)
    yoy_last   = calendar.monthrange(yoy_start.year, yoy_start.month)[1]
    yoy_end    = yoy_start.replace(day=yoy_last)
    return {
        "mode": "monthly",
        "curr_start": curr_start, "curr_end": curr_end,
        "prev_start": prev_start, "prev_end": prev_end,
        "yoy_start":  yoy_start,  "yoy_end":  yoy_end,
        "label":      curr_start.strftime("%B %Y"),
        "prev_label": prev_start.strftime("%B %Y"),
        "yoy_label":  yoy_start.strftime("%B %Y"),
        "period_name": curr_start.strftime("%B %Y"),
        "comparison_label": "MoM",
    }

# ── BQ tool ───────────────────────────────────────────────────────────────────
_bq_client = None

def get_bq_client():
    global _bq_client
    if _bq_client is None:
        _bq_client = bigquery.Client(project=BILLING_PROJECT)
    return _bq_client

def execute_bq_query(sql: str) -> dict:
    """Execute SQL and return {columns, rows, row_count}. Rows are list of dicts."""
    try:
        client = get_bq_client()
        rows = list(client.query(sql).result())
        if not rows:
            return {"columns": [], "rows": [], "row_count": 0}
        columns = list(rows[0].keys())
        data = [dict(zip(columns, [row[c] for c in columns])) for row in rows]
        # Convert non-serializable types
        for r in data:
            for k, v in r.items():
                if hasattr(v, 'isoformat'):
                    r[k] = v.isoformat()
                elif v is None:
                    r[k] = None
                else:
                    try:
                        json.dumps(v)
                    except TypeError:
                        r[k] = str(v)
        return {"columns": columns, "rows": data, "row_count": len(data)}
    except Exception as e:
        return {"error": str(e), "columns": [], "rows": [], "row_count": 0}

# ── Tool definitions for Claude ───────────────────────────────────────────────
TOOLS = [
    {
        "name": "run_bq_query",
        "description": (
            "Execute a BigQuery SQL query against the OD Sellers data. "
            "Table: meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL. "
            "Partition column: CRD_CREDIT_CREATION_DATE_ID (always filter on DATE(CRD_CREDIT_CREATION_DATE_ID)). "
            "Always exclude ANNULLED/CANCELLED statuses. "
            "Use this tool to explore trends, investigate anomalies, get historical data, or drill into specific findings. "
            "You can run up to 14 queries total — use them wisely to build the narrative."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql":         {"type": "string", "description": "Valid BigQuery Standard SQL"},
                "description": {"type": "string", "description": "What you're investigating with this query and why"},
            },
            "required": ["sql", "description"]
        }
    },
    {
        "name": "write_html_report",
        "description": (
            "Write the final McKinsey-style HTML report. Call this once when your analysis is complete. "
            "The HTML must be complete, self-contained, and follow the McKinsey C-level format exactly. "
            "Do NOT call this until you have enough data to tell a compelling, data-backed story."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "html":             {"type": "string",  "description": "Complete self-contained HTML (<!DOCTYPE html> to </html>)"},
                "executive_summary": {"type": "string", "description": "2-3 sentence plain-text summary of the key findings for the Slack message"},
            },
            "required": ["html", "executive_summary"]
        }
    }
]

# ── Agent system prompt ───────────────────────────────────────────────────────
def build_system_prompt(period: dict) -> str:
    mode       = period["mode"]
    curr_start = period["curr_start"].isoformat()
    curr_end   = period["curr_end"].isoformat()
    prev_start = period["prev_start"].isoformat()
    prev_end   = period["prev_end"].isoformat()
    label      = period["label"]
    prev_label = period["prev_label"]
    cmp_label  = period["comparison_label"]
    today      = datetime.date.today().strftime("%Y-%m-%d")

    yoy_block = ""
    if mode == "monthly":
        yoy_start = period["yoy_start"].isoformat()
        yoy_end   = period["yoy_end"].isoformat()
        yoy_label = period["yoy_label"]
        yoy_block = f"""
- YoY reference period: {yoy_label} ({yoy_start} to {yoy_end})"""

    return f"""You are a senior McKinsey partner specializing in fintech and marketplace lending.
Your task: produce a C-level strategic report for Open Data Sellers credit origination.

## Context
- Report period: {label} ({curr_start} to {curr_end})
- Comparison: {prev_label} ({prev_start} to {prev_end}) [{cmp_label}]{yoy_block}
- Markets: MLB (Brazil, BRL), MLM (Mexico, MXN), MLC (Chile, CLP)
- Report date: {today}

## Data source
Table: `{BQ_TABLE}`
Key columns:
- SIT_SITE_ID: market (MLB/MLM/MLC)
- CRD_CREDIT_CREATION_DATE_ID: origination date (always filter with DATE(...))
- CUS_CUST_ID_BORROWER: seller/borrower ID
- CRD_CREDIT_AMOUNT: origination amount in local currency
- CRD_CREDIT_STATUS_ID: always exclude 'ANNULLED' and 'CANCELLED'
- CRD_PRODUCT_ID: product identifier
- CRD_CREDIT_SUBTYPE: credit subtype

Product filters:
- CF (Capital de Giro/Credito Flexible): CRD_PRODUCT_ID LIKE 'MER_%_MA' OR LIKE 'MER_%_MA_CF_RNV'
- DE (Dinero Express): CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%'
- LS (Linea de Credito/Seller Line): CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR LIKE 'FUNDING_%_MA'
- BAU (all products via subtype): CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE', 'PPV')
- OD users = unique sellers with at least one CF, DE, or LS origination
- Penetration = OD users / BAU users * 100

## Your analytical process

### Step 1 — Mandatory baseline
Always run these queries first. They define the foundation of any report:
1. Current period: BAU users/amount + OD users/amount + CF/DE/LS breakdown per site
2. Comparison period: same metrics
3. YoY if monthly mode

### Step 2 — Read the data like an analyst
After the baseline, YOU decide what deserves further investigation. There is no fixed checklist.
Think like a partner reviewing these numbers for the first time:
- What moved significantly? What didn't move when it should have?
- Where does amount and users tell different stories?
- Is there a product or market that breaks from the others?
- Is a trend accelerating, reversing, or plateauing?
- What would a skeptical CFO ask after seeing these numbers?

### Step 3 — Investigate what matters
Run whatever queries help you understand the WHY behind what you found.
You are not limited to specific metrics or time windows — query anything that adds clarity:
historical trends, daily patterns, ticket evolution, cohort comparisons, product mix shifts.
Use all 14 queries if the data warrants it. Use 3 if the story is already clear.

### Step 4 — Structure the report around the findings
The report structure should emerge from the data, not the other way around.
You decide:
- How many country sections to include (and how much depth each gets)
- How many KPIs per section (and which ones — pick the ones that best tell the story)
- How many charts (1 per section minimum if there's a visual worth making; more if needed)
- Whether to add a cross-country comparison section if you find a pattern that spans markets

The only invariant: the report must give equal narrative weight to origination amounts ($) and users.
Both dimensions matter equally to C-level.

### Step 5 — Write the report
Call write_html_report once when the analysis is complete and the narrative is clear.

## McKinsey principles (non-negotiable)

1. **Every title IS the conclusion** — "CF lidera el rebote" not "Análisis de CF"
2. **Overview: situation + key takeaways, no charts** — the executive reads this and gets the full picture
3. **Charts only when the visual pattern IS the argument** — a chart that requires explanation is the wrong chart
4. **Insight boxes = strategic implication** — what should the C-level DO with this information?
5. **No redundancy** — if a number is in the chart, don't repeat it in a KPI badge
6. **Conclusions first** — bottom-line up front in every section, every paragraph

## Design
- Fonts: Inter (Google Fonts CDN), fallback sans-serif
- Colors: dark #1a1a2e, blue #434ce4 / #009EE3, yellow #ffe600 (situation line background)
- Sticky navigation between sections
- Chart.js 4.4.4 + chartjs-plugin-datalabels 2.2.0 (CDN)
- Current period highlighted in solid color; historical periods in transparent/muted
- Footer: source table + period + generation date

Output HTML only via write_html_report. Never output raw HTML in text responses.
"""

# ── Tool execution ────────────────────────────────────────────────────────────
def execute_tool(tool_name: str, tool_input: dict, tool_calls_made: int) -> str:
    if tool_name == "run_bq_query":
        sql  = tool_input["sql"]
        desc = tool_input.get("description", "")
        log(f"BQ query #{tool_calls_made}: {desc[:80]}")
        result = execute_bq_query(sql)
        if "error" in result:
            log(f"BQ error: {result['error'][:100]}")
            return json.dumps({"error": result["error"]})
        log(f"BQ result: {result['row_count']} rows, cols={result['columns']}")
        return json.dumps(result, ensure_ascii=False)

    elif tool_name == "write_html_report":
        log("Agent writing HTML report...")
        return json.dumps({"status": "received", "html_length": len(tool_input.get("html", ""))})

    return json.dumps({"error": f"Unknown tool: {tool_name}"})

# ── Agent loop ────────────────────────────────────────────────────────────────
def run_agent(period: dict) -> tuple[str, str]:
    """
    Run the analyst agent. Returns (html, executive_summary).
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    system = build_system_prompt(period)

    messages = [
        {
            "role": "user",
            "content": (
                f"Analyze {period['label']} for MLB, MLM, and MLC. "
                f"Start with the baseline queries, find the most important stories in the data, "
                f"investigate them further as needed, and generate the McKinsey C-level HTML report. "
                f"The report should reflect what actually happened this period — not a generic template."
            )
        }
    ]

    html_result         = None
    executive_summary   = None
    tool_calls_made     = 0
    iterations          = 0
    max_iterations      = 20  # hard safety limit

    model = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")
    log(f"Agent starting | period={period['label']} | model={model}")

    while iterations < max_iterations:
        iterations += 1
        log(f"Agent iteration {iterations} (tool_calls={tool_calls_made})")

        # Call API with retry on rate limit
        for attempt in range(4):
            try:
                response = client.messages.create(
                    model=model,
                    max_tokens=8000,
                    system=system,
                    tools=TOOLS,
                    messages=messages,
                )
                break
            except anthropic.RateLimitError:
                wait = 30 * (2 ** attempt)
                log(f"Rate limit hit — waiting {wait}s (attempt {attempt+1}/4)")
                time.sleep(wait)
                if attempt == 3:
                    raise

        # Add assistant response to messages
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            log("Agent finished (end_turn)")
            break

        if response.stop_reason == "tool_use":
            tool_results = []

            for block in response.content:
                if block.type != "tool_use":
                    continue

                tool_name  = block.name
                tool_input = block.input
                tool_id    = block.id

                # Check query limit
                if tool_name == "run_bq_query" and tool_calls_made >= MAX_TOOL_CALLS:
                    result_text = json.dumps({
                        "error": f"Query limit reached ({MAX_TOOL_CALLS}). Please write the report with data collected so far."
                    })
                else:
                    tool_calls_made += 1 if tool_name == "run_bq_query" else 0
                    result_text = execute_tool(tool_name, tool_input, tool_calls_made)

                    # Capture HTML result
                    if tool_name == "write_html_report":
                        html_result       = tool_input.get("html", "")
                        executive_summary = tool_input.get("executive_summary", "")
                        log(f"HTML captured: {len(html_result):,} chars")

                tool_results.append({
                    "type":        "tool_result",
                    "tool_use_id": tool_id,
                    "content":     result_text,
                })

            messages.append({"role": "user", "content": tool_results})

            # If HTML was written, we're done
            if html_result:
                log("Report written — stopping agent loop")
                break

        else:
            log(f"Unexpected stop_reason: {response.stop_reason}")
            break

    if not html_result:
        raise RuntimeError(f"Agent did not produce HTML after {iterations} iterations")

    log(f"Agent completed | iterations={iterations} | bq_queries={tool_calls_made} | html={len(html_result):,} chars")
    return html_result, executive_summary or ""

# ── Grid upload ───────────────────────────────────────────────────────────────
def upload_to_grid(html_path: Path, period: dict) -> dict:
    mode    = period["mode"]
    doc_id  = os.environ.get(f"GRID_{'WEEKLY' if mode == 'weekly' else 'MONTHLY'}_DOC_ID", "")
    config  = {
        "title":       f"OD Sellers — {period['period_name']}",
        "tags":        ["od", "sellers", "c-level", mode, "mckinsey", "agent"],
        "description": f"Reporte estratégico adaptativo {period['period_name']}. MLB · MLM · MLC.",
    }
    if doc_id:
        config["doc_id"] = doc_id

    with open(html_path, "rb") as f:
        resp = requests.post(
            "https://grid.melioffice.com/api/v1/engine/run",
            data={"config": json.dumps(config)},
            files={"file": (html_path.name, f, "text/html")},
            timeout=60,
        )
    result = resp.json()
    log(f"Grid: ok={result.get('ok')} doc_id={result.get('doc_id')} url={result.get('view_url')}")

    # Persist doc_id on first run
    new_id  = result.get("doc_id", "")
    env_key = f"GRID_{'WEEKLY' if mode == 'weekly' else 'MONTHLY'}_DOC_ID"
    if not doc_id and new_id:
        log(f"First run: persisting {env_key}={new_id}")
        env_path = SCRIPT_DIR / ".env"
        with open(env_path, "a", encoding="utf-8") as ef:
            ef.write(f"\n{env_key}={new_id}\n")
        os.environ[env_key] = new_id

    return result

# ── Slack notification ────────────────────────────────────────────────────────
def slack_notify(period: dict, grid_result: dict, executive_summary: str):
    webhook = os.environ.get("SLACK_WEBHOOK_URL", "")
    if not webhook:
        log("Slack: no webhook, skipping")
        return

    mode       = period["mode"]
    label      = period["label"]
    view_url   = grid_result.get("view_url", "")
    type_emoji = "📅" if mode == "weekly" else "📊"
    type_label = "Semanal" if mode == "weekly" else "Mensual"

    message = {
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{type_emoji} *Reporte Estratégico OD Sellers — {type_label}*\n{label}"
                }
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": executive_summary}
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<{view_url}|Ver análisis completo (McKinsey · adaptativo) →>"
                }
            }
        ]
    }
    resp = requests.post(webhook, json=message, timeout=15)
    log(f"Slack: status={resp.status_code}")

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode",  choices=["weekly", "monthly"], required=True)
    parser.add_argument("--date",  help="Reference date YYYY-MM-DD (default: today)")
    args = parser.parse_args()

    ref_date = (datetime.date.fromisoformat(args.date)
                if args.date else datetime.date.today())

    log(f"=== OD Analyst Agent START | mode={args.mode} | ref={ref_date} ===")

    try:
        period = (get_weekly_period(ref_date) if args.mode == "weekly"
                  else get_monthly_period(ref_date))
        log(f"Period: {period['label']}")

        # Run agent
        html, executive_summary = run_agent(period)

        # Save locally
        html_name    = f"report_{args.mode}_{period['curr_start'].isoformat()}.html"
        html_path    = SCRIPT_DIR / html_name
        latest_path  = SCRIPT_DIR / f"latest_{args.mode}.html"
        html_path.write_text(html,   encoding="utf-8")
        latest_path.write_text(html, encoding="utf-8")
        log(f"HTML saved: {html_path}")

        # Upload to Grid
        grid_result = upload_to_grid(html_path, period)

        # Notify Slack
        slack_notify(period, grid_result, executive_summary)

        log(f"=== OD Analyst Agent DONE | {grid_result.get('view_url')} ===")

    except Exception as e:
        log(f"[ERROR] {e}")
        log(traceback.format_exc())
        webhook = os.environ.get("SLACK_WEBHOOK_URL", "")
        if webhook:
            try:
                requests.post(webhook, json={
                    "text": f":x: *OD Analyst Agent ({args.mode}) FAILED*\n```{str(e)[:400]}```"
                }, timeout=10)
            except Exception:
                pass
        sys.exit(1)

if __name__ == "__main__":
    main()
