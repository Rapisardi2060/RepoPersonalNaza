#!/usr/bin/env python3
"""
OD Strategic Reports — Weekly & Monthly
Generates McKinsey-style C-level HTML from BigQuery data via Claude CLI.

Usage:
    python run_analysis.py --mode weekly
    python run_analysis.py --mode monthly
    python run_analysis.py --mode monthly --date 2026-04-01   # reference date override
"""

import os
import sys
import json
import subprocess
import datetime
import argparse
import calendar
import requests
import traceback
from pathlib import Path
from google.cloud import bigquery

# ── Config ──────────────────────────────────────────────────────────────────
SCRIPT_DIR      = Path(__file__).parent
BILLING_PROJECT = "meli-bi-data"
SITES        = ("MLB", "MLM", "MLC")
GRID_API     = "https://grid.melioffice.com/api/v1/engine/run"
ROLLING_WEEKS  = 8   # weeks of history used as normalcy baseline
ROLLING_MONTHS = 6   # months of history used as normalcy baseline

# These are read lazily after .env is loaded (see LOG_FILE block below)
def _env(key, default=""):
    return os.environ.get(key, default)

LOG_FILE = SCRIPT_DIR / "run_log.txt"

# Load .env from project dir
_env_file = SCRIPT_DIR / ".env"
if _env_file.exists():
    for _line in _env_file.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            if _v.strip():
                os.environ.setdefault(_k.strip(), _v.strip())

# If ANTHROPIC_API_KEY not in env, extract from Claude Code config
if not os.environ.get("ANTHROPIC_API_KEY"):
    try:
        import json as _json
        _cfg = Path.home() / ".claude" / "config.json"
        _key = _json.loads(_cfg.read_text(encoding="utf-8", errors="replace")).get("primaryApiKey", "")
        if _key:
            os.environ["ANTHROPIC_API_KEY"] = _key
    except Exception:
        pass

# ── Logging ──────────────────────────────────────────────────────────────────
def log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── Period calculation ────────────────────────────────────────────────────────
def get_weekly_period(ref: datetime.date) -> dict:
    """Previous week Mon–Sun relative to ref (usually today = Monday)."""
    days_since_monday = ref.weekday()  # 0=Mon
    if days_since_monday == 0:
        # Today is Monday → previous week ended yesterday
        curr_end   = ref - datetime.timedelta(days=1)
        curr_start = curr_end - datetime.timedelta(days=6)
    else:
        # Shift to last Monday
        curr_start = ref - datetime.timedelta(days=days_since_monday + 7)
        curr_end   = curr_start + datetime.timedelta(days=6)

    prev_end   = curr_start - datetime.timedelta(days=1)
    prev_start = prev_end - datetime.timedelta(days=6)

    rolling_end   = curr_start - datetime.timedelta(days=1)
    rolling_start = rolling_end - datetime.timedelta(weeks=ROLLING_WEEKS) + datetime.timedelta(days=1)

    return {
        "mode": "weekly",
        "curr_start": curr_start,
        "curr_end":   curr_end,
        "prev_start": prev_start,
        "prev_end":   prev_end,
        "rolling_start": rolling_start,
        "rolling_end":   rolling_end,
        "rolling_n":     ROLLING_WEEKS,
        "label":      f"Semana {curr_start.strftime('%d %b')}–{curr_end.strftime('%d %b %Y')}",
        "prev_label": f"Semana {prev_start.strftime('%d %b')}–{prev_end.strftime('%d %b %Y')}",
        "period_name": f"Semana {curr_start.strftime('%d/%m')}–{curr_end.strftime('%d/%m/%Y')}",
    }

def get_monthly_period(ref: datetime.date) -> dict:
    """Previous full month relative to ref (usually today = 1st of month)."""
    first_this = ref.replace(day=1)
    curr_end   = first_this - datetime.timedelta(days=1)
    curr_start = curr_end.replace(day=1)

    prev_end   = curr_start - datetime.timedelta(days=1)
    prev_start = prev_end.replace(day=1)

    # YoY: same month previous year
    yoy_start  = curr_start.replace(year=curr_start.year - 1)
    yoy_last   = calendar.monthrange(yoy_start.year, yoy_start.month)[1]
    yoy_end    = yoy_start.replace(day=yoy_last)

    rolling_end   = curr_start - datetime.timedelta(days=1)
    rm = curr_start.month - ROLLING_MONTHS
    ry = curr_start.year + (rm - 1) // 12
    rm = (rm - 1) % 12 + 1
    rolling_start = curr_start.replace(year=ry, month=rm, day=1)

    return {
        "mode": "monthly",
        "curr_start": curr_start,
        "curr_end":   curr_end,
        "prev_start": prev_start,
        "prev_end":   prev_end,
        "yoy_start":  yoy_start,
        "yoy_end":    yoy_end,
        "rolling_start": rolling_start,
        "rolling_end":   rolling_end,
        "rolling_n":     ROLLING_MONTHS,
        "label":      curr_start.strftime("%B %Y"),
        "prev_label": prev_start.strftime("%B %Y"),
        "yoy_label":  yoy_start.strftime("%B %Y"),
        "period_name": curr_start.strftime("%B %Y"),
    }

# ── BQ query ──────────────────────────────────────────────────────────────────
BQ_QUERY_TEMPLATE = """
WITH period_data AS (
  SELECT
    SIT_SITE_ID                                                          AS site,
    DATE(CRD_CREDIT_CREATION_DATE_ID)                                    AS day,
    -- Product filters
    CASE
      WHEN CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV' THEN 'CF'
      WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%'                                        THEN 'DE'
      WHEN CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA' THEN 'LS'
      ELSE NULL
    END                                                                  AS od_product,
    CUS_CUST_ID_BORROWER                                                 AS user_id,
    CRD_CREDIT_AMOUNT                                                    AS amount,
    -- BAU flag
    CASE WHEN CRD_CREDIT_SUBTYPE IN ('CF','DINERO_EXPRESS','SELLER_LINE','PPV') THEN 1 ELSE 0 END AS is_bau
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
  WHERE SIT_SITE_ID IN ('MLB','MLM','MLC')
    AND DATE(CRD_CREDIT_CREATION_DATE_ID) BETWEEN '{start}' AND '{end}'
    AND CRD_CREDIT_STATUS_ID NOT IN ('ANNULLED','CANCELLED')
)
SELECT
  site,
  -- BAU
  COUNT(DISTINCT CASE WHEN is_bau = 1 THEN user_id END)       AS bau_users,
  ROUND(SUM(CASE WHEN is_bau = 1 THEN amount ELSE 0 END)/1e6, 2) AS bau_mm,
  -- OD total
  COUNT(DISTINCT CASE WHEN od_product IS NOT NULL THEN user_id END) AS od_users,
  ROUND(SUM(CASE WHEN od_product IS NOT NULL THEN amount ELSE 0 END)/1e6, 2) AS od_mm,
  -- CF
  COUNT(DISTINCT CASE WHEN od_product='CF' THEN user_id END)  AS cf_users,
  ROUND(SUM(CASE WHEN od_product='CF' THEN amount ELSE 0 END)/1e6, 2) AS cf_mm,
  -- DE
  COUNT(DISTINCT CASE WHEN od_product='DE' THEN user_id END)  AS de_users,
  ROUND(SUM(CASE WHEN od_product='DE' THEN amount ELSE 0 END)/1e6, 2) AS de_mm,
  -- LS
  COUNT(DISTINCT CASE WHEN od_product='LS' THEN user_id END)  AS ls_users,
  ROUND(SUM(CASE WHEN od_product='LS' THEN amount ELSE 0 END)/1e6, 2) AS ls_mm
FROM period_data
GROUP BY site
ORDER BY site
"""

def run_bq(start: datetime.date, end: datetime.date, label: str) -> dict:
    """Run BQ query for a date range. Returns dict keyed by site."""
    query = BQ_QUERY_TEMPLATE.format(
        start=start.isoformat(),
        end=end.isoformat()
    )
    log(f"BQ query [{label}]: {start} to {end}")

    client = bigquery.Client(project=BILLING_PROJECT)
    rows = list(client.query(query).result())

    data = {}
    for row in rows:
        site = row["site"]
        data[site] = {
            "bau_users": int(row.get("bau_users") or 0),
            "bau_mm":    float(row.get("bau_mm") or 0),
            "od_users":  int(row.get("od_users") or 0),
            "od_mm":     float(row.get("od_mm") or 0),
            "cf_users":  int(row.get("cf_users") or 0),
            "cf_mm":     float(row.get("cf_mm") or 0),
            "de_users":  int(row.get("de_users") or 0),
            "de_mm":     float(row.get("de_mm") or 0),
            "ls_users":  int(row.get("ls_users") or 0),
            "ls_mm":     float(row.get("ls_mm") or 0),
        }
    log(f"BQ [{label}]: sites={list(data.keys())}")
    return data

# ── Rolling average query ─────────────────────────────────────────────────────
BQ_ROLLING_TEMPLATE = """
WITH period_data AS (
  SELECT
    {trunc_fn}                                                               AS sub_period,
    SIT_SITE_ID                                                              AS site,
    CASE
      WHEN CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV' THEN 'CF'
      WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%'                                        THEN 'DE'
      WHEN CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA' THEN 'LS'
      ELSE NULL
    END                                                                      AS od_product,
    CUS_CUST_ID_BORROWER                                                     AS user_id,
    CRD_CREDIT_AMOUNT                                                        AS amount,
    CASE WHEN CRD_CREDIT_SUBTYPE IN ('CF','DINERO_EXPRESS','SELLER_LINE','PPV') THEN 1 ELSE 0 END AS is_bau
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
  WHERE SIT_SITE_ID IN ('MLB','MLM','MLC')
    AND DATE(CRD_CREDIT_CREATION_DATE_ID) BETWEEN '{start}' AND '{end}'
    AND CRD_CREDIT_STATUS_ID NOT IN ('ANNULLED','CANCELLED')
),
sub_agg AS (
  SELECT
    sub_period, site,
    COUNT(DISTINCT CASE WHEN is_bau=1   THEN user_id END) AS bau_users,
    SUM(CASE WHEN is_bau=1   THEN amount ELSE 0 END)/1e6  AS bau_mm,
    COUNT(DISTINCT CASE WHEN od_product IS NOT NULL THEN user_id END) AS od_users,
    SUM(CASE WHEN od_product IS NOT NULL THEN amount ELSE 0 END)/1e6 AS od_mm,
    COUNT(DISTINCT CASE WHEN od_product='CF' THEN user_id END) AS cf_users,
    SUM(CASE WHEN od_product='CF' THEN amount ELSE 0 END)/1e6  AS cf_mm,
    COUNT(DISTINCT CASE WHEN od_product='DE' THEN user_id END) AS de_users,
    SUM(CASE WHEN od_product='DE' THEN amount ELSE 0 END)/1e6  AS de_mm,
    COUNT(DISTINCT CASE WHEN od_product='LS' THEN user_id END) AS ls_users,
    SUM(CASE WHEN od_product='LS' THEN amount ELSE 0 END)/1e6  AS ls_mm
  FROM period_data
  GROUP BY sub_period, site
)
SELECT
  site,
  COUNT(DISTINCT sub_period)    AS n_periods,
  ROUND(AVG(bau_users), 0)      AS avg_bau_users,
  ROUND(AVG(bau_mm), 2)         AS avg_bau_mm,
  ROUND(AVG(od_users), 0)       AS avg_od_users,
  ROUND(AVG(od_mm), 2)          AS avg_od_mm,
  ROUND(AVG(cf_users), 0)       AS avg_cf_users,
  ROUND(AVG(cf_mm), 2)          AS avg_cf_mm,
  ROUND(AVG(de_users), 0)       AS avg_de_users,
  ROUND(AVG(de_mm), 2)          AS avg_de_mm,
  ROUND(AVG(ls_users), 0)       AS avg_ls_users,
  ROUND(AVG(ls_mm), 2)          AS avg_ls_mm
FROM sub_agg
GROUP BY site
ORDER BY site
"""

def run_bq_rolling_avg(start: datetime.date, end: datetime.date, mode: str, label: str) -> dict:
    """Fetch rolling average across N weeks/months. Returns dict keyed by site."""
    trunc_fn = (
        "DATE_TRUNC(DATE(CRD_CREDIT_CREATION_DATE_ID), WEEK(MONDAY))"
        if mode == "weekly"
        else "DATE_TRUNC(DATE(CRD_CREDIT_CREATION_DATE_ID), MONTH)"
    )
    query = BQ_ROLLING_TEMPLATE.format(
        trunc_fn=trunc_fn,
        start=start.isoformat(),
        end=end.isoformat(),
    )
    log(f"BQ rolling [{label}]: {start} to {end}")
    client = bigquery.Client(project=BILLING_PROJECT)
    rows = list(client.query(query).result())
    data = {}
    for row in rows:
        site = row["site"]
        data[site] = {
            "n_periods":   int(row.get("n_periods") or 0),
            "bau_users":   int(row.get("avg_bau_users") or 0),
            "bau_mm":      float(row.get("avg_bau_mm") or 0),
            "od_users":    int(row.get("avg_od_users") or 0),
            "od_mm":       float(row.get("avg_od_mm") or 0),
            "cf_users":    int(row.get("avg_cf_users") or 0),
            "cf_mm":       float(row.get("avg_cf_mm") or 0),
            "de_users":    int(row.get("avg_de_users") or 0),
            "de_mm":       float(row.get("avg_de_mm") or 0),
            "ls_users":    int(row.get("avg_ls_users") or 0),
            "ls_mm":       float(row.get("avg_ls_mm") or 0),
        }
    log(f"BQ rolling [{label}]: sites={list(data.keys())}")
    return data

# ── Data formatting ───────────────────────────────────────────────────────────
def pct(curr, prev):
    if not prev:
        return "N/A"
    v = (curr - prev) / abs(prev) * 100
    sign = "+" if v >= 0 else ""
    return f"{sign}{v:.1f}%"

def fmt_mm(v, site):
    currency = {"MLB": "R$", "MLM": "MXN ", "MLC": "CLP "}
    return f"{currency.get(site,'')}{v:.2f}MM"

def build_data_summary(period: dict, curr: dict, prev: dict, yoy: dict | None, rolling: dict | None) -> str:
    """Build a structured text summary of all metrics for the Claude prompt."""
    n = period.get("rolling_n", 0)
    unit = "semanas" if period["mode"] == "weekly" else "meses"
    lines = [f"PERÍODO ACTUAL: {period['label']}",
             f"PERÍODO COMPARACIÓN: {period['prev_label']}"]
    if yoy:
        lines.append(f"YoY REFERENCIA: {period.get('yoy_label','')}")
    if rolling:
        lines.append(f"ROLLING AVG (últimas {n} {unit}): referencia de normalidad histórica")
    lines.append("")

    for site in SITES:
        c = curr.get(site, {})
        p = prev.get(site, {})
        y = (yoy or {}).get(site, {})
        r = (rolling or {}).get(site, {})
        if not c:
            continue

        pen_curr = round(c["od_users"] / c["bau_users"] * 100, 2) if c["bau_users"] else 0
        pen_prev = round(p["od_users"] / p["bau_users"] * 100, 2) if p.get("bau_users") else 0
        pen_yoy  = round(y["od_users"] / y["bau_users"] * 100, 2) if y.get("bau_users") else 0
        pen_roll = round(r["od_users"] / r["bau_users"] * 100, 2) if r.get("bau_users") else 0

        ticket_curr = round(c["od_mm"] / c["od_users"] * 1e6, 0) if c["od_users"] else 0
        ticket_prev = round(p["od_mm"] / p["od_users"] * 1e6, 0) if p.get("od_users") else 0
        ticket_yoy  = round(y["od_mm"] / y["od_users"] * 1e6, 0) if y.get("od_users") else 0
        ticket_roll = round(r["od_mm"] / r["od_users"] * 1e6, 0) if r.get("od_users") else 0

        block = [
            f"=== {site} ===",
            f"  BAU Users:    {c['bau_users']:,}  vs prev {p.get('bau_users',0):,}  ({pct(c['bau_users'],p.get('bau_users',1))})  vs yoy {y.get('bau_users',0):,}  ({pct(c['bau_users'],y.get('bau_users',1))})",
            f"  BAU Amount:   {c['bau_mm']}MM  vs prev {p.get('bau_mm',0)}MM  ({pct(c['bau_mm'],p.get('bau_mm',1))})",
            f"  OD Users:     {c['od_users']:,}  vs prev {p.get('od_users',0):,}  ({pct(c['od_users'],p.get('od_users',1))})  vs yoy {y.get('od_users',0):,}  ({pct(c['od_users'],y.get('od_users',1))})",
            f"  OD Amount:    {c['od_mm']}MM  vs prev {p.get('od_mm',0)}MM  ({pct(c['od_mm'],p.get('od_mm',1))})  vs yoy {y.get('od_mm',0)}MM  ({pct(c['od_mm'],y.get('od_mm',1))})",
            f"  Penetración:  {pen_curr}%  vs prev {pen_prev}%  ({pen_curr-pen_prev:+.2f}pp)  vs yoy {pen_yoy}%  ({pen_curr-pen_yoy:+.2f}pp)",
            f"  Ticket prom:  {ticket_curr:,.0f}  vs prev {ticket_prev:,.0f}  ({pct(ticket_curr,ticket_prev)})  vs yoy {ticket_yoy:,.0f}  ({pct(ticket_curr,ticket_yoy)})",
            f"  CF: users {c['cf_users']:,} ({pct(c['cf_users'],p.get('cf_users',1))})  amount {c['cf_mm']}MM ({pct(c['cf_mm'],p.get('cf_mm',1))})",
            f"  DE: users {c['de_users']:,} ({pct(c['de_users'],p.get('de_users',1))})  amount {c['de_mm']}MM ({pct(c['de_mm'],p.get('de_mm',1))})",
            f"  LS: users {c['ls_users']:,} ({pct(c['ls_users'],p.get('ls_users',1))})  amount {c['ls_mm']}MM ({pct(c['ls_mm'],p.get('ls_mm',1))})",
        ]
        if r:
            n_p = r.get("n_periods", "?")
            block += [
                f"  --- ROLLING AVG ({n_p} períodos anteriores) ---",
                f"  OD Amount rolling: {r['od_mm']}MM  curr vs rolling: {pct(c['od_mm'], r['od_mm'])}",
                f"  OD Users  rolling: {r['od_users']:,}  curr vs rolling: {pct(c['od_users'], r['od_users'])}",
                f"  Penetración rolling: {pen_roll}%  curr vs rolling: {pen_curr-pen_roll:+.2f}pp",
                f"  Ticket rolling: {ticket_roll:,.0f}  curr vs rolling: {pct(ticket_curr, ticket_roll)}",
                f"  CF amount rolling: {r['cf_mm']}MM ({pct(c['cf_mm'],r['cf_mm'])})  DE amount rolling: {r['de_mm']}MM ({pct(c['de_mm'],r['de_mm'])})",
            ]
        block.append("")
        lines += block
    return "\n".join(lines)

# ── Claude HTML generation ────────────────────────────────────────────────────
MCKINSEY_PROMPT = """Sos un analista senior de datos de crédito a sellers en Mercado Pago.

Tenés los siguientes datos de originaciones Open Data Sellers (MLB=Brasil BRL, MLM=México MXN, MLC=Chile CLP):

{data_summary}

Generá un reporte HTML completo, self-contained, para audiencia C-Level.

REGLAS DE ESCRITURA (obligatorias — más importantes que todo lo demás):
- Estilo directo y orientado a datos. Cada oración arranca con el dato, no con la interpretación.
  ✅ "DE: –26% amount, –24% usuarios. MLB cae –20% total."
  ❌ "La contracción de MLB no es marginal ni estacional."
- Prohibido: metáforas, personificaciones, lenguaje dramático ("colapsa", "arrastra", "destruye", "paradoja", "el crédito no la sigue", "mezcla se deteriora").
- Permitido: verbos neutros ("baja", "sube", "cae", "crece", "se mantiene") + número + contexto.
- Insight box = 2-3 oraciones máx. Formato: qué pasó (dato) → qué implica (acción concreta). Sin narrativa.
- Situation line = 1 oración con 3 datos clave. Sin adjetivos dramáticos.

REGLA DE CONTEXTO HISTÓRICO (obligatoria — evitar falsas alarmas):
- Los datos incluyen ROLLING AVG de los últimos N períodos. Usarlo como referencia de normalidad.
- SIEMPRE comparar curr vs rolling_avg antes de calificar una variación como alerta o anomalía.
- Si curr < prev pero curr ≈ rolling_avg (±10%): la semana/mes anterior fue el outlier. Decirlo explícitamente.
  ✅ "Amount cae –20% vs semana anterior pero está +0.3% sobre el promedio 8 semanas → retorno a la norma."
  ❌ Mencionar solo la variación WoW sin contexto histórico.
- Si curr > rolling_avg: destacarlo como señal positiva real.
- Si curr < rolling_avg significativamente (>–10%): ahí sí es alerta genuina.
- Cada headline y cada insight box debe reflejar si la variación es anomalía real o ruido vs baseline.

REGLAS McKINSEY (obligatorias):
1. Cada título/headline ES la conclusión — no describe, concluye.
2. Overview: situación (1 oración) + 3 takeaways. SIN gráficos en el overview.
3. Cada país: 3 KPIs + 1 gráfico + 1 insight box.
4. Los 3 KPIs deben tener peso equilibrado entre originación ($) y usuarios.
   - KPI 1: OD Amount total con comparación período anterior y YoY si aplica
   - KPI 2: OD Users o Penetración OD/BAU
   - KPI 3: Ticket promedio (amount/usuario) — conecta ambas dimensiones
5. El gráfico debe hacer irrefutable la conclusión del headline.
   - MLB: stacked CF+DE+LS en amount (tendencia del período)
   - MLM: barras OD users + línea OD amount (divergencia ticket vs usuarios)
   - MLC: stacked CF+DE en amount (muestra si CF sigue cayendo)
6. El insight box cierra con el "so what" — acción concreta para el equipo, no narrativa.
7. Cero redundancia número/visual.
8. Modo {mode}: para weekly usar variación semana anterior; para monthly usar MoM + YoY.

DISEÑO (obligatorio):
- Paleta: azul #009EE3 o #434ce4, amarillo #ffe600, gris oscuro #1a1a2e
- Font: Inter (Google Fonts CDN) con fallback sans-serif
- Sticky nav: Overview | 🇧🇷 Brasil MLB | 🇲🇽 México MLM | 🇨🇱 Chile MLC
- Cover oscuro (#1a1a2e) con eyebrow amarillo
- Situation line en fondo #ffe600
- Cards con sombra suave, border-radius 10px
- Chart.js 4.4.4 + chartjs-plugin-datalabels 2.2.0 (CDN)
- Último mes/semana resaltado en color sólido, anteriores en transparente
- Footer: "Fuente: BT_MP_CREDITS_CREDIT_DETAIL | {period_label} | Generado: {today} | Análisis automático"
- Responsive básico

ESTRUCTURA REQUERIDA:
```
<sticky nav>
<cover: título + fecha + período + audiencia>
<situation line #ffe600: 1 oración estratégica>
<overview section>
  <3 takeaways como conclusiones>
<hr>
<MLB section>
  <country header: headline = conclusión>
  <3 KPIs>
  <1 chart>
  <insight box con so-what>
<hr>
<MLM section> [misma estructura]
<hr>
<MLC section> [misma estructura]
<footer>
```

Devolvé ÚNICAMENTE el HTML completo (desde <!DOCTYPE html> hasta </html>), sin markdown, sin explicaciones, sin bloques de código. Solo el HTML.
"""

def generate_html_via_claude(data_summary: str, period: dict) -> str:
    mode = period["mode"]
    today = datetime.date.today().strftime("%Y-%m-%d")
    period_label = period["period_name"]

    prompt = MCKINSEY_PROMPT.format(
        data_summary=data_summary,
        mode=mode,
        period_label=period_label,
        today=today,
    )

    # Call node directly — bypasses claude.cmd's "bash -lc" which hangs in Task Scheduler context
    node_exe = r"C:\Program Files\nodejs\node.exe"
    cli_js   = str(Path.home() / ".claude" / "node_modules" / "@anthropic-ai" / "claude-code" / "dist" / "cli.js")

    log(f"Calling Claude CLI via node: {cli_js}")
    result = subprocess.run(
        [node_exe, cli_js, "--print"],
        input=prompt,
        capture_output=True, text=True, encoding="utf-8", timeout=300
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Claude CLI error (rc={result.returncode})\n"
            f"  stderr: {result.stderr[:400]}\n"
            f"  stdout: {result.stdout[:400]}"
        )

    html = result.stdout.strip()
    # Strip any accidental markdown code fences
    if html.startswith("```"):
        html = html.split("\n", 1)[1] if "\n" in html else html
        if html.endswith("```"):
            html = html.rsplit("```", 1)[0]
    if not html.startswith("<!DOCTYPE"):
        # Find the actual HTML
        idx = html.find("<!DOCTYPE")
        if idx > 0:
            html = html[idx:]
    log(f"HTML generated: {len(html):,} chars")
    return html

# ── Grid upload ───────────────────────────────────────────────────────────────
def upload_to_grid(html_path: Path, period: dict, doc_id: str | None) -> dict:
    mode = period["mode"]
    period_name = period["period_name"]
    title = f"OD Sellers — {period_name}"
    tags = ["od", "sellers", "c-level", mode, "mckinsey"]

    config = {
        "title": title,
        "tags": tags,
        "description": f"Reporte estratégico Open Data Sellers {period_name}. MLB · MLM · MLC.",
    }
    if doc_id:
        config["doc_id"] = doc_id

    import requests
    with open(html_path, "rb") as f:
        resp = requests.post(
            GRID_API,
            data={"config": json.dumps(config)},
            files={"file": (html_path.name, f, "text/html")},
            timeout=60,
        )
    result = resp.json()
    log(f"Grid upload: ok={result.get('ok')} doc_id={result.get('doc_id')} url={result.get('view_url')}")
    return result

# ── Slack notification ────────────────────────────────────────────────────────
def slack_notify(period: dict, curr: dict, grid_result: dict):
    SLACK_WEBHOOK = _env("SLACK_WEBHOOK_URL")
    if not SLACK_WEBHOOK:
        log("Slack: no webhook configured, skipping")
        return

    mode    = period["mode"]
    label   = period["label"]
    view_url = grid_result.get("view_url", "")

    type_emoji = "📅" if mode == "weekly" else "📊"
    type_label = "Semanal" if mode == "weekly" else "Mensual"

    # Build brief metrics summary per site
    lines = []
    for site in SITES:
        c = curr.get(site, {})
        if not c:
            continue
        pen = round(c["od_users"] / c["bau_users"] * 100, 1) if c["bau_users"] else 0
        currency = {"MLB": "R$", "MLM": "MXN ", "MLC": "CLP "}[site]
        flag = {"MLB": "🇧🇷", "MLM": "🇲🇽", "MLC": "🇨🇱"}[site]
        lines.append(f"{flag} *{site}*: OD {currency}{c['od_mm']:.0f}MM · {c['od_users']:,} users · penetración {pen}%")

    metrics_text = "\n".join(lines)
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
                "text": {"type": "mrkdwn", "text": metrics_text}
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<{view_url}|Ver análisis completo →>"
                }
            }
        ]
    }

    resp = requests.post(SLACK_WEBHOOK, json=message, timeout=15)
    log(f"Slack: status={resp.status_code}")

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["weekly", "monthly"], required=True)
    parser.add_argument("--date", help="Reference date YYYY-MM-DD (default: today)")
    args = parser.parse_args()

    ref_date = (datetime.date.fromisoformat(args.date)
                if args.date else datetime.date.today())

    log(f"=== OD Strategic Report START | mode={args.mode} | ref={ref_date} ===")

    try:
        # 1. Calculate periods
        period = (get_weekly_period(ref_date) if args.mode == "weekly"
                  else get_monthly_period(ref_date))
        log(f"Period: {period['label']} | Comparison: {period['prev_label']}")

        # 2. Query BQ
        curr_data    = run_bq(period["curr_start"], period["curr_end"], "current")
        prev_data    = run_bq(period["prev_start"], period["prev_end"], "comparison")
        rolling_data = run_bq_rolling_avg(
            period["rolling_start"], period["rolling_end"], args.mode, "rolling"
        )
        yoy_data  = None
        if args.mode == "monthly":
            yoy_data = run_bq(period["yoy_start"], period["yoy_end"], "yoy")

        # 3. Format data summary
        data_summary = build_data_summary(period, curr_data, prev_data, yoy_data, rolling_data)
        log("Data summary built")

        # 4. Generate HTML via Claude
        html = generate_html_via_claude(data_summary, period)

        # 5. Save HTML locally
        html_name = f"report_{args.mode}_{period['curr_start'].isoformat()}.html"
        html_path = SCRIPT_DIR / html_name
        html_path.write_text(html, encoding="utf-8")
        log(f"HTML saved: {html_path}")
        # Also save as latest
        latest_path = SCRIPT_DIR / f"latest_{args.mode}.html"
        latest_path.write_text(html, encoding="utf-8")

        # 6. Upload to Grid
        doc_id = (_env("GRID_WEEKLY_DOC_ID") if args.mode == "weekly" else _env("GRID_MONTHLY_DOC_ID"))
        grid_result = upload_to_grid(html_path, period, doc_id or None)

        # Persist the doc_id if it was auto-created (first run)
        if not doc_id and grid_result.get("doc_id"):
            new_id = grid_result["doc_id"]
            env_key = "GRID_WEEKLY_DOC_ID" if args.mode == "weekly" else "GRID_MONTHLY_DOC_ID"
            log(f"FIRST RUN: save {env_key}={new_id} in .env to reuse this doc permanently")
            # Append to .env
            env_path = SCRIPT_DIR / ".env"
            with open(env_path, "a", encoding="utf-8") as ef:
                ef.write(f"\n{env_key}={new_id}\n")

        # 7. Slack notification
        slack_notify(period, curr_data, grid_result)

        log(f"=== OD Strategic Report DONE | {grid_result.get('view_url')} ===")

    except Exception as e:
        log(f"[ERROR] {e}")
        log(traceback.format_exc())
        # Slack error notification
        if SLACK_WEBHOOK:
            try:
                requests.post(_env("SLACK_WEBHOOK_URL"), json={
                    "text": f"❌ *OD Strategic Report ({args.mode}) FAILED*\n```{str(e)[:400]}```"
                }, timeout=10)
            except Exception:
                pass
        sys.exit(1)

if __name__ == "__main__":
    main()
