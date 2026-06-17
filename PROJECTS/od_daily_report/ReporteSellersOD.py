"""
Open Data Sellers Reporting
Daily OD Report Generator for MLB, MLM, MLC
Generates reports for unique users and credit amounts
Sends via Email, Slack, and updates Google Sheets
"""

import os
import re
import zipfile

# Load .env file from project directory if present
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _k, _v = _line.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip())
from datetime import datetime, timedelta
from google.cloud import bigquery
from google.cloud import storage
import pandas as pd
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import smtplib
import requests
import json
try:
    import anthropic as _anthropic_sdk
except ImportError:
    _anthropic_sdk = None

# Cache de Chart.js inline para HTML auto-contenido
_CHARTJS_INLINE = None

def _get_chartjs_inline():
    """Descarga Chart.js una vez y lo cachea para embeber inline en el HTML."""
    global _CHARTJS_INLINE
    if _CHARTJS_INLINE is not None:
        return _CHARTJS_INLINE
    try:
        r = requests.get("https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js", timeout=15)
        r.raise_for_status()
        _CHARTJS_INLINE = r.text
        print(f"[INFO] Chart.js embebido inline ({len(_CHARTJS_INLINE):,} bytes)")
    except Exception as e:
        print(f"[WARN] No se pudo descargar Chart.js: {e}. Usando CDN.")
        _CHARTJS_INLINE = ""  # fallback: usar CDN
    return _CHARTJS_INLINE


FX_RATES_FALLBACK = {"BRL": 5.75, "MXN": 17.5, "CLP": 940.0}

def get_fx_rates():
    """
    Obtiene cotizaciones USD→BRL, USD→MXN, USD→CLP desde open.er-api.com (sin API key).
    Devuelve dict {'BRL': x, 'MXN': x, 'CLP': x}. Si falla, retorna valores de fallback.
    """
    try:
        r = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10)
        r.raise_for_status()
        rates = r.json().get("rates", {})
        fx = {k: rates[k] for k in ("BRL", "MXN", "CLP") if k in rates}
        if fx:
            print(f"[INFO] FX rates: {fx}")
            return fx
        print(f"[WARN] FX API devolvió rates vacíos, usando fallback: {FX_RATES_FALLBACK}")
        return FX_RATES_FALLBACK
    except Exception as e:
        print(f"[WARN] No se pudo obtener FX rates: {e}. Usando fallback: {FX_RATES_FALLBACK}")
        return FX_RATES_FALLBACK


def load_plan_data(csv_path, fx_rates):
    """
    Lee el plan 2026 desde el CSV y devuelve los valores de todos los meses en moneda local (MM).
    Estructura retornada:
      { 'MLB': {'cf': {'2026-01': mm, '2026-02': mm, ..., '2026-12': mm}, 'de': {...}, 'total_od': {...}},
        'MLM': {...},
        'MLC': {...} }
    Los valores del CSV están en USD. Se multiplican por fx_rate y se dividen por 1e6 para obtener MM local.
    """
    if not os.path.exists(csv_path):
        print(f"[WARN] Plan CSV no encontrado: {csv_path}")
        return None
    if not fx_rates:
        return None

    import csv as csv_module

    def parse_usd(val):
        """Parsea número europeo (38.616.336) a float."""
        try:
            return float(val.strip().replace(".", "").replace(",", "."))
        except Exception:
            return None

    site_map = {
        "MLB - USD": ("MLB", "BRL"),
        "MLM - USD": ("MLM", "MXN"),
        "MLC - USD": ("MLC", "CLP"),
    }

    plan = {}
    current_site = None
    in_originacion = False

    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv_module.reader(f)
        for row in reader:
            if not row:
                continue
            col0 = row[0].strip() if len(row) > 0 else ""
            col1 = row[1].strip() if len(row) > 1 else ""

            # Detectar sección de país
            if col0 in site_map:
                current_site, currency = site_map[col0]
                plan[current_site] = {}
                in_originacion = (col1 == "Originacion")
                continue

            if current_site is None:
                continue

            # Detectar sub-sección
            if col0 == "" and col1 == "Originacion":
                in_originacion = True
                continue
            elif col0 == "" and col1 in ("Portfolio EOP", "DC", "DC Spread %", "% site"):
                in_originacion = False
                continue

            if not in_originacion:
                continue

            # Filas de interés dentro de Originacion
            label = col1.strip().lower()
            if "cf open data" in label:
                key = "cf"
            elif "de open data" in label:
                key = "de"
            elif "total open data" in label:
                key = "total_od"
            else:
                continue

            plan[current_site].setdefault(key, {})
            fx = fx_rates.get(currency, 1)
            for m in range(1, 13):
                col = 4 + m  # 0-indexed: ene=5, feb=6, ..., dic=16
                if col < len(row):
                    usd_val = parse_usd(row[col])
                    if usd_val is not None:
                        mes_key = f"2026-{m:02d}"
                        plan[current_site][key][mes_key] = (usd_val * fx) / 1e6  # en MM local

    current_mes = datetime.now().strftime('%Y-%m')
    print(f"[INFO] Plan cargado USD×FX (mes {current_mes}): { {s: {k: f'{v.get(current_mes, 0):.1f}' for k,v in vals.items()} for s,vals in plan.items()} }")
    return plan if plan else None


def load_plan_data_lc(csv_path):
    """
    Lee el plan 2026 LC fijo desde el CSV "LC Download" (solapa Sellers LC del Excel).
    Devuelve { 'MLB': {'cf': {'2026-01': mm_lc, ...}, 'de': {...}, 'total_od': {...}},
                'MLM': {...}, 'MLC': {...} }
    Los valores ya están en moneda local fija (BRL/MXN/CLP), independientes del FX del día.
    En la solapa LC, MLC aparece bajo "MLC - USD" pero los valores están en CLP nativos.
    """
    if not os.path.exists(csv_path):
        print(f"[WARN] Plan LC CSV no encontrado: {csv_path}")
        return None

    import csv as csv_module

    def parse_num(val):
        """Parsea formato europeo (218.189.647) o decimal con coma (632796395,3)."""
        try:
            s = val.strip()
            if not s:
                return None
            return float(s.replace(".", "").replace(",", "."))
        except Exception:
            return None

    site_map_lc = {
        "MLB - LC":  "MLB",
        "MLM - LC":  "MLM",
        "MLC - USD": "MLC",  # En solapa LC, MLC se llama "MLC - USD" pero los valores están en CLP
    }

    plan_lc = {}
    current_site = None

    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv_module.reader(f)
        for row in reader:
            if not row:
                continue
            col0 = row[0].strip() if len(row) > 0 else ""
            col1 = row[1].strip() if len(row) > 1 else ""

            if col0 in site_map_lc:
                current_site = site_map_lc[col0]
                plan_lc[current_site] = {}
                continue

            if current_site is None:
                continue

            label = col1.strip().lower()
            if "cf open data" in label:
                key = "cf"
            elif "de open data" in label:
                key = "de"
            elif "total open data" in label:
                key = "total_od"
            else:
                continue

            plan_lc[current_site].setdefault(key, {})
            for m in range(1, 13):
                col = 4 + m
                if col < len(row):
                    v = parse_num(row[col])
                    if v is not None:
                        mes_key = f"2026-{m:02d}"
                        plan_lc[current_site][key][mes_key] = v / 1e6  # → MM LC

    current_mes = datetime.now().strftime('%Y-%m')
    print(f"[INFO] Plan LC nativo cargado (mes {current_mes}): "
          f"{ {s: {k: f'{v.get(current_mes, 0):.1f}' for k,v in vals.items()} for s,vals in plan_lc.items()} }")
    return plan_lc if plan_lc else None


from google.oauth2 import service_account
from googleapiclient.discovery import build
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec
import io

# Configuration
EMAIL_TO = "nazareno.rapisardi@mercadolibre.com"
SLACK_WEBHOOK    = os.environ.get('SLACK_WEBHOOK_URL')    # Webhook para el mensaje de texto
SLACK_BOT_TOKEN  = os.environ.get('SLACK_BOT_TOKEN')      # Bot token para subir el archivo HTML
SLACK_CHANNEL_ID = os.environ.get('SLACK_CHANNEL_ID')     # ID del canal (ej: C0XXXXXXX)
SPREADSHEET_ID = "18uNKmTXJe30ptBz0Xl-iC6KTvf8sIZMyHPwrPUY_-vQ"
PROJECT_ID = "meli-bi-data"  # Proyecto original con los datos
GCS_PROJECT_ID = "meli-bi-data"  # Proyecto correcto para el bucket público
GCS_BUCKET_NAME = "meli-bi-data-tmp"  # Bucket público para hospedar HTMLs
PLAN_CSV_PATH    = os.path.join(os.path.expanduser("~"), "Downloads",
                                "Plan 2026 - Cross Site [Sellers] - Sellers USD.csv")
PLAN_LC_CSV_PATH = os.path.join(os.path.expanduser("~"), "Downloads",
                                "LC Download - Hoja 1.csv")

# Sites to process
SITES = {
    'MLB': {'name': 'Brasil', 'currency': 'R$', 'currency_name': 'BRL'},
    'MLM': {'name': 'México', 'currency': '$', 'currency_name': 'MXN'},
    'MLC': {'name': 'Chile', 'currency': '$', 'currency_name': 'CLP'}
}

def get_monthly_report_query(site_id, metric_type='users'):
    """
    Generate query for monthly report
    metric_type: 'users' or 'amount'
    """

    if metric_type == 'users':
        cf_metric = "COUNT(DISTINCT CASE WHEN (CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV') THEN CUS_CUST_ID_BORROWER END)"
        de_metric = "COUNT(DISTINCT CASE WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%' THEN CUS_CUST_ID_BORROWER END)"
        ls_metric = "COUNT(DISTINCT CASE WHEN (CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA') THEN CUS_CUST_ID_BORROWER END)"
        bau_metric = "COUNT(DISTINCT CASE WHEN CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE', 'PPV') THEN CUS_CUST_ID_BORROWER END)"
        divisor = 1
    else:  # amount
        cf_metric = "SUM(CASE WHEN (CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV') THEN CRD_CREDIT_AMOUNT ELSE 0 END)"
        de_metric = "SUM(CASE WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%' THEN CRD_CREDIT_AMOUNT ELSE 0 END)"
        ls_metric = "SUM(CASE WHEN (CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA') THEN CRD_CREDIT_AMOUNT ELSE 0 END)"
        bau_metric = "SUM(CASE WHEN CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE', 'PPV') THEN CRD_CREDIT_AMOUNT ELSE 0 END)"
        divisor = 1000000  # Convert to millions

    return f"""
    WITH monthly_origination AS (
      SELECT
        DATE_TRUNC(DATE(CRD_CREDIT_CREATION_DATE_ID), MONTH) as mes,
        {cf_metric} as cuota_fija,
        {de_metric} as dinero_express,
        {ls_metric} as linea_seller,
        {bau_metric} as bau
      FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
      WHERE SIT_SITE_ID = '{site_id}'
        AND DATE(CRD_CREDIT_CREATION_DATE_ID) >= DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH)
        AND CRD_CREDIT_STATUS_ID NOT IN ('ANNULLED', 'CANCELLED')
      GROUP BY mes
    ),
    calculated_metrics AS (
      SELECT
        mes,
        ROUND(cuota_fija / {divisor}, 2) as cuota_fija,
        ROUND(dinero_express / {divisor}, 2) as dinero_express,
        ROUND(linea_seller / {divisor}, 2) as linea_seller,
        ROUND((cuota_fija + linea_seller) / {divisor}, 2) as largo_plazo,
        ROUND((cuota_fija + dinero_express + linea_seller) / {divisor}, 2) as total_od,
        ROUND(bau / {divisor}, 2) as bau,
        ROUND(SAFE_DIVIDE(cuota_fija + dinero_express + linea_seller, bau) * 100, 2) as pct_od_bau
      FROM monthly_origination
    ),
    with_lag AS (
      SELECT
        *,
        LAG(cuota_fija, 1) OVER (ORDER BY mes) as cuota_fija_prev,
        LAG(dinero_express, 1) OVER (ORDER BY mes) as dinero_express_prev,
        LAG(linea_seller, 1) OVER (ORDER BY mes) as linea_seller_prev,
        LAG(total_od, 1) OVER (ORDER BY mes) as total_od_prev,
        LAG(bau, 1) OVER (ORDER BY mes) as bau_prev,
        LAG(cuota_fija, 12) OVER (ORDER BY mes) as cuota_fija_yoy,
        LAG(dinero_express, 12) OVER (ORDER BY mes) as dinero_express_yoy,
        LAG(total_od, 12) OVER (ORDER BY mes) as total_od_yoy
      FROM calculated_metrics
    ),
    current_month_info AS (
      SELECT
        GREATEST(EXTRACT(DAY FROM CURRENT_DATE()) - 1, 1) as dias_transcurridos,
        EXTRACT(DAY FROM LAST_DAY(CURRENT_DATE())) as dias_totales
    )
    SELECT
      FORMAT_DATE('%Y-%m', mes) as mes,
      cuota_fija,
      ROUND(SAFE_DIVIDE(cuota_fija - cuota_fija_prev, cuota_fija_prev) * 100, 2) as cf_mom,
      ROUND(SAFE_DIVIDE(cuota_fija - cuota_fija_yoy, cuota_fija_yoy) * 100, 2) as cf_yoy,
      ROUND(CASE WHEN mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
        THEN cuota_fija * (SELECT dias_totales FROM current_month_info) / (SELECT dias_transcurridos FROM current_month_info)
        ELSE NULL END, 2) as cf_forecast,
      dinero_express,
      ROUND(SAFE_DIVIDE(dinero_express - dinero_express_prev, dinero_express_prev) * 100, 2) as de_mom,
      ROUND(SAFE_DIVIDE(dinero_express - dinero_express_yoy, dinero_express_yoy) * 100, 2) as de_yoy,
      ROUND(CASE WHEN mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
        THEN dinero_express * (SELECT dias_totales FROM current_month_info) / (SELECT dias_transcurridos FROM current_month_info)
        ELSE NULL END, 2) as de_forecast,
      linea_seller,
      largo_plazo,
      total_od,
      ROUND(SAFE_DIVIDE(total_od - total_od_prev, total_od_prev) * 100, 2) as od_mom,
      ROUND(SAFE_DIVIDE(total_od - total_od_yoy, total_od_yoy) * 100, 2) as od_yoy,
      ROUND(CASE WHEN mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
        THEN total_od * (SELECT dias_totales FROM current_month_info) / (SELECT dias_transcurridos FROM current_month_info)
        ELSE NULL END, 2) as od_forecast,
      bau,
      ROUND(CASE WHEN mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
        THEN bau * (SELECT dias_totales FROM current_month_info) / (SELECT dias_transcurridos FROM current_month_info)
        ELSE NULL END, 2) as bau_forecast,
      pct_od_bau
    FROM with_lag
    ORDER BY mes DESC
    LIMIT 12
    """

def get_combined_data_for_site(site_id):
    """Get both user and amount reports for a site in a single query"""
    client = bigquery.Client(project=PROJECT_ID)

    # Combined query for both users and amounts
    query = f"""
    WITH monthly_origination AS (
      SELECT
        DATE_TRUNC(DATE(CRD_CREDIT_CREATION_DATE_ID), MONTH) as mes,
        -- Users metrics
        COUNT(DISTINCT CASE WHEN (CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV') THEN CUS_CUST_ID_BORROWER END) as cf_users,
        COUNT(DISTINCT CASE WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%' THEN CUS_CUST_ID_BORROWER END) as de_users,
        COUNT(DISTINCT CASE WHEN (CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA') THEN CUS_CUST_ID_BORROWER END) as ls_users,
        COUNT(DISTINCT CASE WHEN CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE', 'PPV') THEN CUS_CUST_ID_BORROWER END) as bau_users,
        -- Amount metrics
        SUM(CASE WHEN (CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV') THEN CRD_CREDIT_AMOUNT ELSE 0 END) as cf_amount,
        SUM(CASE WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%' THEN CRD_CREDIT_AMOUNT ELSE 0 END) as de_amount,
        SUM(CASE WHEN (CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA') THEN CRD_CREDIT_AMOUNT ELSE 0 END) as ls_amount,
        SUM(CASE WHEN CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE', 'PPV') THEN CRD_CREDIT_AMOUNT ELSE 0 END) as bau_amount
      FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
      WHERE SIT_SITE_ID = '{site_id}'
        AND DATE(CRD_CREDIT_CREATION_DATE_ID) >= DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH)
        AND CRD_CREDIT_STATUS_ID NOT IN ('ANNULLED', 'CANCELLED')
      GROUP BY mes
    ),
    users_data AS (
      SELECT
        mes,
        ROUND(cf_users, 2) as cuota_fija,
        ROUND(de_users, 2) as dinero_express,
        ROUND(ls_users, 2) as linea_seller,
        ROUND((cf_users + ls_users), 2) as largo_plazo,
        ROUND((cf_users + de_users + ls_users), 2) as total_od,
        ROUND(bau_users, 2) as bau,
        ROUND(SAFE_DIVIDE(cf_users + de_users + ls_users, bau_users) * 100, 2) as pct_od_bau
      FROM monthly_origination
    ),
    amount_data AS (
      SELECT
        mes,
        ROUND(cf_amount / 1000000, 2) as cuota_fija,
        ROUND(de_amount / 1000000, 2) as dinero_express,
        ROUND(ls_amount / 1000000, 2) as linea_seller,
        ROUND((cf_amount + ls_amount) / 1000000, 2) as largo_plazo,
        ROUND((cf_amount + de_amount + ls_amount) / 1000000, 2) as total_od,
        ROUND(bau_amount / 1000000, 2) as bau,
        ROUND(SAFE_DIVIDE(cf_amount + de_amount + ls_amount, bau_amount) * 100, 2) as pct_od_bau
      FROM monthly_origination
    ),
    amount_data_with_mom AS (
      SELECT
        *,
        ROUND(SAFE_DIVIDE(cuota_fija    - LAG(cuota_fija,    1) OVER (ORDER BY mes), LAG(cuota_fija,    1) OVER (ORDER BY mes)) * 100, 2) as cf_mom,
        ROUND(SAFE_DIVIDE(dinero_express - LAG(dinero_express,1) OVER (ORDER BY mes), LAG(dinero_express,1) OVER (ORDER BY mes)) * 100, 2) as de_mom,
        ROUND(SAFE_DIVIDE(total_od       - LAG(total_od,      1) OVER (ORDER BY mes), LAG(total_od,      1) OVER (ORDER BY mes)) * 100, 2) as od_mom,
        ROUND(SAFE_DIVIDE(cuota_fija    - LAG(cuota_fija,   12) OVER (ORDER BY mes), LAG(cuota_fija,   12) OVER (ORDER BY mes)) * 100, 2) as cf_yoy,
        ROUND(SAFE_DIVIDE(dinero_express - LAG(dinero_express,12) OVER (ORDER BY mes), LAG(dinero_express,12) OVER (ORDER BY mes)) * 100, 2) as de_yoy,
        ROUND(SAFE_DIVIDE(total_od       - LAG(total_od,     12) OVER (ORDER BY mes), LAG(total_od,     12) OVER (ORDER BY mes)) * 100, 2) as od_yoy
      FROM amount_data
    ),
    users_data_with_mom AS (
      SELECT
        *,
        ROUND(SAFE_DIVIDE(cuota_fija    - LAG(cuota_fija,    1) OVER (ORDER BY mes), LAG(cuota_fija,    1) OVER (ORDER BY mes)) * 100, 2) as cf_mom,
        ROUND(SAFE_DIVIDE(dinero_express - LAG(dinero_express,1) OVER (ORDER BY mes), LAG(dinero_express,1) OVER (ORDER BY mes)) * 100, 2) as de_mom,
        ROUND(SAFE_DIVIDE(total_od       - LAG(total_od,      1) OVER (ORDER BY mes), LAG(total_od,      1) OVER (ORDER BY mes)) * 100, 2) as od_mom,
        ROUND(SAFE_DIVIDE(cuota_fija    - LAG(cuota_fija,   12) OVER (ORDER BY mes), LAG(cuota_fija,   12) OVER (ORDER BY mes)) * 100, 2) as cf_yoy,
        ROUND(SAFE_DIVIDE(dinero_express - LAG(dinero_express,12) OVER (ORDER BY mes), LAG(dinero_express,12) OVER (ORDER BY mes)) * 100, 2) as de_yoy,
        ROUND(SAFE_DIVIDE(total_od       - LAG(total_od,     12) OVER (ORDER BY mes), LAG(total_od,     12) OVER (ORDER BY mes)) * 100, 2) as od_yoy
      FROM users_data
    ),
    forecast_days AS (
      SELECT
        GREATEST(EXTRACT(DAY FROM CURRENT_DATE()) - 1, 1) AS dias_transcurridos,
        EXTRACT(DAY FROM LAST_DAY(CURRENT_DATE()))         AS dias_totales
    ),
    forecast_data AS (
      SELECT
        a.mes,
        ROUND(CASE WHEN a.mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
          THEN a.cuota_fija    * (SELECT dias_totales FROM forecast_days) / (SELECT dias_transcurridos FROM forecast_days)
          ELSE NULL END, 2) AS cf_forecast,
        ROUND(CASE WHEN a.mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
          THEN a.dinero_express * (SELECT dias_totales FROM forecast_days) / (SELECT dias_transcurridos FROM forecast_days)
          ELSE NULL END, 2) AS de_forecast,
        ROUND(CASE WHEN a.mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
          THEN a.total_od      * (SELECT dias_totales FROM forecast_days) / (SELECT dias_transcurridos FROM forecast_days)
          ELSE NULL END, 2) AS od_forecast
      FROM amount_data_with_mom a
    ),
    users_forecast_data AS (
      SELECT
        u.mes,
        ROUND(CASE WHEN u.mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
          THEN u.cuota_fija    * (SELECT dias_totales FROM forecast_days) / (SELECT dias_transcurridos FROM forecast_days)
          ELSE NULL END, 2) AS cf_forecast,
        ROUND(CASE WHEN u.mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
          THEN u.dinero_express * (SELECT dias_totales FROM forecast_days) / (SELECT dias_transcurridos FROM forecast_days)
          ELSE NULL END, 2) AS de_forecast,
        ROUND(CASE WHEN u.mes = DATE_TRUNC(CURRENT_DATE(), MONTH)
          THEN u.total_od      * (SELECT dias_totales FROM forecast_days) / (SELECT dias_transcurridos FROM forecast_days)
          ELSE NULL END, 2) AS od_forecast
      FROM users_data_with_mom u
    )
    SELECT
      FORMAT_DATE('%Y-%m', COALESCE(u.mes, a.mes)) as mes,
      -- Users data + user forecasts
      u.cuota_fija, u.dinero_express, u.linea_seller, u.largo_plazo, u.total_od, u.bau, u.pct_od_bau,
      u.cf_mom as cf_mom_users, u.de_mom as de_mom_users, u.od_mom as od_mom_users,
      u.cf_yoy as cf_yoy_users, u.de_yoy as de_yoy_users, u.od_yoy as od_yoy_users,
      uf.cf_forecast as cf_forecast_users, uf.de_forecast as de_forecast_users, uf.od_forecast as od_forecast_users,
      -- Amount data + MoM + YoY
      a.cuota_fija as cuota_fija_amount, a.dinero_express as dinero_express_amount,
      a.linea_seller as linea_seller_amount, a.largo_plazo as largo_plazo_amount,
      a.total_od as total_od_amount, a.bau as bau_amount, a.pct_od_bau as pct_od_bau_amount,
      a.cf_mom as cf_mom_amount, a.de_mom as de_mom_amount, a.od_mom as od_mom_amount,
      a.cf_yoy as cf_yoy_amount, a.de_yoy as de_yoy_amount, a.od_yoy as od_yoy_amount,
      -- Amount forecast data
      f.cf_forecast, f.de_forecast, f.od_forecast
    FROM users_data_with_mom u
    FULL OUTER JOIN amount_data_with_mom a ON u.mes = a.mes
    LEFT JOIN forecast_data f ON f.mes = COALESCE(u.mes, a.mes)
    LEFT JOIN users_forecast_data uf ON uf.mes = COALESCE(u.mes, a.mes)
    ORDER BY mes DESC
    """
    from google.cloud.bigquery import QueryJobConfig
    job = client.query(query, job_config=QueryJobConfig(job_timeout_ms=300_000))
    df = job.result(timeout=300).to_dataframe()

    # Split into users and amount dataframes
    df_users = df[['mes', 'cuota_fija', 'dinero_express', 'linea_seller', 'largo_plazo', 'total_od', 'bau', 'pct_od_bau', 'cf_mom_users', 'de_mom_users', 'od_mom_users', 'cf_yoy_users', 'de_yoy_users', 'od_yoy_users', 'cf_forecast_users', 'de_forecast_users', 'od_forecast_users']].copy()
    df_users.columns = ['mes', 'cuota_fija', 'dinero_express', 'linea_seller', 'largo_plazo', 'total_od', 'bau', 'pct_od_bau', 'cf_mom', 'de_mom', 'od_mom', 'cf_yoy', 'de_yoy', 'od_yoy', 'cf_forecast', 'de_forecast', 'od_forecast']

    df_amount = df[['mes', 'cuota_fija_amount', 'dinero_express_amount', 'linea_seller_amount', 'largo_plazo_amount', 'total_od_amount', 'bau_amount', 'pct_od_bau_amount', 'cf_mom_amount', 'de_mom_amount', 'od_mom_amount', 'cf_yoy_amount', 'de_yoy_amount', 'od_yoy_amount', 'cf_forecast', 'de_forecast', 'od_forecast']].copy()
    df_amount.columns = ['mes', 'cuota_fija', 'dinero_express', 'linea_seller', 'largo_plazo', 'total_od', 'bau', 'pct_od_bau', 'cf_mom', 'de_mom', 'od_mom', 'cf_yoy', 'de_yoy', 'od_yoy', 'cf_forecast', 'de_forecast', 'od_forecast']

    return df_users, df_amount


def get_data_for_site(site_id):
    """Get both user and amount reports for a site - now using combined query"""
    return get_combined_data_for_site(site_id)


def get_portfolio_query_all_sites():
    """
    EOP portfolio for all 3 sites in one query — validated by AVA.
    Uses DM_CRD_LOG (not DM_CRD_PORTFOLIO) to avoid timeout.
    Filters: CREDITED status, REMAINING_CAPITAL > 0, DAYS_PAST_DUE <= 180.
    Returns one row per (mes, site_id) with LP/CP split.
    """
    return """
    WITH
    od_credits AS (
      SELECT
        CAST(CRD_CREDIT_ID AS INT64) AS CRD_CREDIT_ID,
        SIT_SITE_ID,
        CASE
          WHEN CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%' THEN 'CP'
          ELSE 'LP'
        END AS plazo
      FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
      WHERE SIT_SITE_ID IN ('MLB', 'MLM', 'MLC')
        AND (
          CRD_PRODUCT_ID LIKE 'MER_%_MA'
          OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV'
          OR CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%'
          OR CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA'
          OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA'
        )
    ),
    eop_dates AS (
      SELECT DATE_TRUNC(TIM_DAY, MONTH) AS mes, MAX(TIM_DAY) AS eop_date
      FROM `meli-bi-data.WHOWNER.DM_CRD_LOG`
      WHERE TIM_DAY >= DATE_SUB(CURRENT_DATE(), INTERVAL 14 MONTH)
        AND TIM_DAY <= CURRENT_DATE()
      GROUP BY 1
    ),
    portfolio AS (
      SELECT
        e.mes,
        c.SIT_SITE_ID,
        c.plazo,
        SUM(l.REMAINING_CAPITAL) AS remaining_capital
      FROM eop_dates e
      JOIN `meli-bi-data.WHOWNER.DM_CRD_LOG` l
        ON l.TIM_DAY = e.eop_date
        AND l.CRD_STATUS_AT_PHOTO_TIME = 'CREDITED'
        AND l.REMAINING_CAPITAL > 0
        AND l.DAYS_PAST_DUE <= 180
      JOIN od_credits c
        ON CAST(l.CRD_CREDIT_ID AS INT64) = c.CRD_CREDIT_ID
      GROUP BY 1, 2, 3
    ),
    monthly AS (
      SELECT
        FORMAT_DATE('%Y-%m', mes) AS mes,
        SIT_SITE_ID AS site_id,
        ROUND(SUM(CASE WHEN plazo = 'LP' THEN remaining_capital ELSE 0 END) / 1e6, 2) AS portfolio_lp_mm,
        ROUND(SUM(CASE WHEN plazo = 'CP' THEN remaining_capital ELSE 0 END) / 1e6, 2) AS portfolio_cp_mm,
        ROUND(SUM(remaining_capital) / 1e6, 2) AS portfolio_total_mm
      FROM portfolio
      GROUP BY 1, 2
    ),
    with_lag AS (
      SELECT *,
        LAG(portfolio_total_mm, 1) OVER (PARTITION BY site_id ORDER BY mes) AS prev_total,
        LAG(portfolio_total_mm, 12) OVER (PARTITION BY site_id ORDER BY mes) AS yoy_total
      FROM monthly
    )
    SELECT
      mes, site_id, portfolio_lp_mm, portfolio_cp_mm, portfolio_total_mm,
      ROUND(SAFE_DIVIDE(portfolio_total_mm - prev_total, prev_total) * 100, 2) AS portfolio_mom,
      ROUND(SAFE_DIVIDE(portfolio_total_mm - yoy_total, yoy_total) * 100, 2) AS portfolio_yoy
    FROM with_lag
    ORDER BY site_id, mes DESC
    """


def get_portfolio_data_all_sites():
    """
    Fetch EOP portfolio for MLB, MLM, MLC in a single BQ query (validated by AVA).
    Uses DM_CRD_LOG — heavy table, 180s timeout. Returns empty dicts on timeout/error.
    NOTE: If this consistently times out, request a materialized portfolio EOP table
    from Data Engineering to replace this query.
    """
    from google.cloud.bigquery import QueryJobConfig
    client = bigquery.Client(project=PROJECT_ID)
    job = None
    try:
        job = client.query(
            get_portfolio_query_all_sites(),
            job_config=QueryJobConfig(job_timeout_ms=180_000)
        )
        df = job.result(timeout=180).to_dataframe()
        result = {}
        for site_id in ('MLB', 'MLM', 'MLC'):
            site_df = df[df['site_id'] == site_id].drop(columns='site_id').reset_index(drop=True)
            print(f"[INFO] Portfolio {site_id}: {len(site_df)} meses")
            result[site_id] = site_df
        return result
    except Exception as e:
        print(f"[WARN] Portfolio skipped ({type(e).__name__}) — reporte continúa sin portfolio. "
              f"Para activarlo, solicitar tabla materializada de portfolio EOP a Data Engineering.")
        try:
            if job:
                job.cancel()
        except Exception:
            pass
        return {sid: pd.DataFrame() for sid in ('MLB', 'MLM', 'MLC')}


def get_business_insights_query(site_id, fx_rate=1.0):
    """
    Returns a BigQuery SQL that analyses the current month in 3 dimensions:
      A: Ticket size breakdown per product (CF / DE+LS) — day-adjusted comparison
         (first N days of each month, where N = today's day-of-month).
      B: New/reactivated vs recurring sellers per product (CF, DE, LS),
         current month vs prior month (same days elapsed).
         Sellers classified as 'nuevo' if they had no credit in the same product
         in the 3 full months before the reference month.
      C: Weekly intra-month origination trend (current month).
    All results share the schema: dimension, segmento, mes, usuarios, monto_mm

    CTEs:
      base_recent  — 3 months, day-adjusted — for dimensions A and C (2 table scans saved vs original)
      base_b       — 5 months, no day filter — for dimension B lookback windows
    """
    return f"""
    WITH
    -- Single scan for dimensions A (ticket tramos) and C (weekly).
    -- Day-adjusted: only data up to the same day-of-month as today,
    -- so Mar 1-4 is compared against Feb 1-4 (not all of Feb).
    base_recent AS (
      SELECT
        CUS_CUST_ID_BORROWER,
        CRD_CREDIT_AMOUNT,
        CRD_CREDIT_SUBTYPE,
        CRD_PRODUCT_ID,
        DATE(CRD_CREDIT_CREATION_DATE_ID) AS fecha,
        FORMAT_DATE('%Y-%m', DATE(CRD_CREDIT_CREATION_DATE_ID)) AS mes,
        CASE
          WHEN CRD_CREDIT_AMOUNT / {fx_rate} < 2000 THEN 'A1_Pequeno'
          WHEN CRD_CREDIT_AMOUNT / {fx_rate} < 10000 THEN 'A2_Mediano'
          ELSE 'A3_Grande'
        END AS ticket_tramo,
        DATE_TRUNC(DATE(CRD_CREDIT_CREATION_DATE_ID), WEEK(MONDAY)) AS semana,
        CRD_PROP_ID
      FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
      WHERE SIT_SITE_ID = '{site_id}'
        AND CRD_CREDIT_STATUS_ID NOT IN ('ANNULLED', 'CANCELLED')
        AND CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE')
        AND DATE(CRD_CREDIT_CREATION_DATE_ID) >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 2 MONTH), MONTH)
        AND EXTRACT(DAY FROM DATE(CRD_CREDIT_CREATION_DATE_ID)) <= EXTRACT(DAY FROM CURRENT_DATE())
    ),
    -- Base for dimension B: 8 months of history (no day filter).
    -- Covers current + prior month (active sellers) plus historical lookback windows
    -- needed to distinguish Nuevo (never seen) / Reactivado (seen 4-7m ago) / Recurrente (seen in last 3m).
    base_b AS (
      SELECT
        CUS_CUST_ID_BORROWER,
        CRD_CREDIT_SUBTYPE,
        DATE(CRD_CREDIT_CREATION_DATE_ID) AS fecha,
        FORMAT_DATE('%Y-%m', DATE(CRD_CREDIT_CREATION_DATE_ID)) AS mes,
        EXTRACT(DAY FROM DATE(CRD_CREDIT_CREATION_DATE_ID)) AS dia,
        CRD_CREDIT_AMOUNT
      FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL`
      WHERE SIT_SITE_ID = '{site_id}'
        AND CRD_CREDIT_STATUS_ID NOT IN ('ANNULLED', 'CANCELLED')
        AND CRD_CREDIT_SUBTYPE IN ('CF', 'DINERO_EXPRESS', 'SELLER_LINE')
        AND DATE(CRD_CREDIT_CREATION_DATE_ID) >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 8 MONTH), MONTH)
    ),
    -- Active sellers THIS month, per product — day-adjusted (days 1 to today)
    b_active_curr AS (
      SELECT CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE, SUM(CRD_CREDIT_AMOUNT) AS monto
      FROM base_b
      WHERE mes = FORMAT_DATE('%Y-%m', CURRENT_DATE())
        AND dia <= EXTRACT(DAY FROM CURRENT_DATE())
      GROUP BY 1, 2
    ),
    -- Active sellers PRIOR MONTH — day-adjusted (same days 1-N as current month)
    b_active_prev_full AS (
      SELECT CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE, SUM(CRD_CREDIT_AMOUNT) AS monto
      FROM base_b
      WHERE mes = FORMAT_DATE('%Y-%m', DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH), MONTH))
        AND dia <= EXTRACT(DAY FROM CURRENT_DATE())
      GROUP BY 1, 2
    ),
    -- Recurrente lookup (current month): active in the 3 full months immediately before current month
    b_lookup_3m_curr AS (
      SELECT DISTINCT CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE
      FROM base_b
      WHERE fecha >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 3 MONTH), MONTH)
        AND fecha < DATE_TRUNC(CURRENT_DATE(), MONTH)
    ),
    -- Reactivado lookup (current month): active 4-7 months back (not in last 3 months)
    -- Sellers here but NOT in b_lookup_3m_curr = Reactivado
    b_lookup_hist_curr AS (
      SELECT DISTINCT CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE
      FROM base_b
      WHERE fecha >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 7 MONTH), MONTH)
        AND fecha < DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 3 MONTH), MONTH)
    ),
    -- Recurrente lookup (prior month): active in the 3 full months before prior month
    b_lookup_3m_prev AS (
      SELECT DISTINCT CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE
      FROM base_b
      WHERE fecha >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 4 MONTH), MONTH)
        AND fecha < DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH), MONTH)
    ),
    -- Reactivado lookup (prior month): active 5-8 months back relative to current month
    b_lookup_hist_prev AS (
      SELECT DISTINCT CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE
      FROM base_b
      WHERE fecha >= DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 8 MONTH), MONTH)
        AND fecha < DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 4 MONTH), MONTH)
    ),
    -- Join base_recent with offer tables (CF/DE/LS) via CRD_PROP_ID to get segment fields.
    -- bureau_range: CF + DE only (LS does not have BUREAU_RANGE_TAG).
    -- monthly_tpv_lc / external_tpv / person_type: all three products.
    base_with_offer AS (
      SELECT
        r.CUS_CUST_ID_BORROWER,
        r.CRD_CREDIT_AMOUNT,
        r.mes,
        COALESCE(cf.BUREAU_RANGE_TAG,    de.BUREAU_RANGE_TAG)                                         AS bureau_range,
        COALESCE(cf.PERSON_TYPE,         de.PERSON_TYPE,          ls.PERSON_TYPE)                     AS person_type,
        COALESCE(cf.TPV_LC_AVG_3M_AMT,   de.TPV_LC_AVG_3M_AMT,   ls.TPV_LC_AVG_3M_AMT)               AS monthly_tpv_lc_amt,
        COALESCE(cf.TPV_EXTERNAL_BOOST_SMOOTHED_MONTHLY_AMT,
                 de.TPV_EXTERNAL_BOOST_SMOOTHED_MONTHLY_AMT,
                 ls.TPV_EXTERNAL_LC_BOOST_SMOOTHED_MONTHLY_AMT)                                       AS ext_tpv
      FROM base_recent r
      LEFT JOIN `meli-bi-data.WHOWNER.BT_OD_NEW_OFFER_CF` cf
        ON r.CRD_PROP_ID = cf.CRD_PROP_ID AND r.CRD_CREDIT_SUBTYPE = 'CF'
      LEFT JOIN `meli-bi-data.WHOWNER.BT_OD_NEW_OFFER_DE` de
        ON r.CRD_PROP_ID = de.CRD_PROP_ID AND r.CRD_CREDIT_SUBTYPE = 'DINERO_EXPRESS'
      LEFT JOIN `meli-bi-data.WHOWNER.BT_OD_NEW_OFFER_LS` ls
        ON r.CRD_PROP_ID = ls.CRD_PROP_ID AND r.CRD_CREDIT_SUBTYPE = 'SELLER_LINE'
    )
    -- A_CF: Ticket size tramos Cuota Fija OD (product_id scope, day-adjusted)
    SELECT
      'A_CF_ticket_tramo' AS dimension,
      ticket_tramo AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_recent
    WHERE (CRD_PRODUCT_ID LIKE 'MER_%_MA' OR CRD_PRODUCT_ID LIKE 'MER_%_MA_CF_RNV')
    GROUP BY 1, 2, 3

    UNION ALL

    -- A_DE: Ticket size tramos Dinero Express + Seller Line OD (product_id scope, day-adjusted)
    SELECT
      'A_DE_ticket_tramo' AS dimension,
      ticket_tramo AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_recent
    WHERE (CRD_PRODUCT_ID LIKE 'EXPRESS_MA_%' OR CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA' OR CRD_PRODUCT_ID LIKE 'FUNDING_%_MA')
    GROUP BY 1, 2, 3

    UNION ALL

    -- B per product: current month (day-adjusted)
    -- B3_Recurrente = active in last 3m; B2_Reactivado = active 4-7m ago but not last 3m; B1_Nuevo = not seen in 7m
    SELECT
      CONCAT('B_', CASE c.CRD_CREDIT_SUBTYPE
        WHEN 'DINERO_EXPRESS' THEN 'DE'
        WHEN 'SELLER_LINE'    THEN 'LS'
        ELSE c.CRD_CREDIT_SUBTYPE
      END, '_seller_tipo') AS dimension,
      CASE
        WHEN r.CUS_CUST_ID_BORROWER IS NOT NULL THEN 'B3_Recurrente'
        WHEN h.CUS_CUST_ID_BORROWER IS NOT NULL THEN 'B2_Reactivado'
        ELSE 'B1_Nuevo'
      END AS segmento,
      FORMAT_DATE('%Y-%m', CURRENT_DATE()) AS mes,
      COUNT(DISTINCT c.CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(c.monto) / 1e6, 2) AS monto_mm
    FROM b_active_curr c
    LEFT JOIN b_lookup_3m_curr   r USING (CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE)
    LEFT JOIN b_lookup_hist_curr h USING (CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE)
    GROUP BY 1, 2, 3

    UNION ALL

    -- B per product: prior month FULL (no day filter) — stable comparison baseline
    SELECT
      CONCAT('B_', CASE p.CRD_CREDIT_SUBTYPE
        WHEN 'DINERO_EXPRESS' THEN 'DE'
        WHEN 'SELLER_LINE'    THEN 'LS'
        ELSE p.CRD_CREDIT_SUBTYPE
      END, '_seller_tipo') AS dimension,
      CASE
        WHEN r.CUS_CUST_ID_BORROWER IS NOT NULL THEN 'B3_Recurrente'
        WHEN h.CUS_CUST_ID_BORROWER IS NOT NULL THEN 'B2_Reactivado'
        ELSE 'B1_Nuevo'
      END AS segmento,
      FORMAT_DATE('%Y-%m', DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH), MONTH)) AS mes,
      COUNT(DISTINCT p.CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(p.monto) / 1e6, 2) AS monto_mm
    FROM b_active_prev_full p
    LEFT JOIN b_lookup_3m_prev   r USING (CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE)
    LEFT JOIN b_lookup_hist_prev h USING (CUS_CUST_ID_BORROWER, CRD_CREDIT_SUBTYPE)
    GROUP BY 1, 2, 3

    UNION ALL

    -- C: Weekly intra-month trend (current month)
    SELECT
      'C_weekly' AS dimension,
      FORMAT_DATE('%Y-%m-%d', semana) AS segmento,
      FORMAT_DATE('%Y-%m', CURRENT_DATE()) AS mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_recent
    WHERE mes = FORMAT_DATE('%Y-%m', CURRENT_DATE())
    GROUP BY 1, 2, 3

    UNION ALL

    -- A_bureau_range: BUREAU_RANGE_TAG de offer tables CF+DE (LS no tiene este campo)
    SELECT
      'A_bureau_range' AS dimension,
      bureau_range AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_with_offer
    WHERE bureau_range IS NOT NULL
    GROUP BY 1, 2, 3

    UNION ALL

    -- A_person_type: PERSON_TYPE de offer tables CF+DE+LS
    SELECT
      'A_person_type' AS dimension,
      person_type AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_with_offer
    WHERE person_type IS NOT NULL
    GROUP BY 1, 2, 3

    UNION ALL

    -- A_monthly_tpv_lc: MONTHLY_TPV_LC_AMT de offer tables, en tramos USD-equiv
    SELECT
      'A_monthly_tpv_lc' AS dimension,
      CASE
        WHEN monthly_tpv_lc_amt / {fx_rate} <   500  THEN 'M1_<500 USD'
        WHEN monthly_tpv_lc_amt / {fx_rate} <  1000  THEN 'M2_500-1K USD'
        WHEN monthly_tpv_lc_amt / {fx_rate} <  2000  THEN 'M3_1K-2K USD'
        WHEN monthly_tpv_lc_amt / {fx_rate} <  5000  THEN 'M4_2K-5K USD'
        WHEN monthly_tpv_lc_amt / {fx_rate} < 10000  THEN 'M5_5K-10K USD'
        ELSE                                               'M6_>10K USD'
      END AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_with_offer
    WHERE monthly_tpv_lc_amt IS NOT NULL AND monthly_tpv_lc_amt > 0
    GROUP BY 1, 2, 3

    UNION ALL

    -- A_external_tpv: TPV externo mensual en tramos USD-equiv
    -- CF/DE → TPV_EXTERNAL_BOOST_SMOOTHED_MONTHLY_AMT
    -- LS    → TPV_EXTERNAL_LC_BOOST_SMOOTHED_MONTHLY_AMT
    SELECT
      'A_external_tpv' AS dimension,
      CASE
        WHEN ext_tpv / {fx_rate} <   500  THEN 'E1_<500 USD'
        WHEN ext_tpv / {fx_rate} <  1000  THEN 'E2_500-1K USD'
        WHEN ext_tpv / {fx_rate} <  2000  THEN 'E3_1K-2K USD'
        WHEN ext_tpv / {fx_rate} <  5000  THEN 'E4_2K-5K USD'
        WHEN ext_tpv / {fx_rate} < 10000  THEN 'E5_5K-10K USD'
        ELSE                                   'E6_>10K USD'
      END AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_with_offer
    WHERE ext_tpv IS NOT NULL AND ext_tpv > 0
    GROUP BY 1, 2, 3

    UNION ALL

    -- A_tpv_total: Suma de TPV mensual LC + TPV externo en tramos USD-equiv
    SELECT
      'A_tpv_total' AS dimension,
      CASE
        WHEN (COALESCE(monthly_tpv_lc_amt, 0) + COALESCE(ext_tpv, 0)) / {fx_rate} <   500  THEN 'T1_<500 USD'
        WHEN (COALESCE(monthly_tpv_lc_amt, 0) + COALESCE(ext_tpv, 0)) / {fx_rate} <  1000  THEN 'T2_500-1K USD'
        WHEN (COALESCE(monthly_tpv_lc_amt, 0) + COALESCE(ext_tpv, 0)) / {fx_rate} <  2000  THEN 'T3_1K-2K USD'
        WHEN (COALESCE(monthly_tpv_lc_amt, 0) + COALESCE(ext_tpv, 0)) / {fx_rate} <  5000  THEN 'T4_2K-5K USD'
        WHEN (COALESCE(monthly_tpv_lc_amt, 0) + COALESCE(ext_tpv, 0)) / {fx_rate} < 10000  THEN 'T5_5K-10K USD'
        ELSE                                                                                      'T6_>10K USD'
      END AS segmento,
      mes,
      COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS usuarios,
      ROUND(SUM(CRD_CREDIT_AMOUNT) / 1e6, 2) AS monto_mm
    FROM base_with_offer
    WHERE (monthly_tpv_lc_amt IS NOT NULL OR ext_tpv IS NOT NULL)
      AND (COALESCE(monthly_tpv_lc_amt, 0) + COALESCE(ext_tpv, 0)) > 0
    GROUP BY 1, 2, 3

    ORDER BY dimension, mes, segmento
    """

def get_business_insights_for_site(site_id, fx_rate=1.0):
    """Run the business insights query for a site. Returns DataFrame or None on error."""
    try:
        from google.cloud.bigquery import QueryJobConfig
        client = bigquery.Client(project=PROJECT_ID)
        query = get_business_insights_query(site_id, fx_rate=fx_rate)
        job = client.query(query, job_config=QueryJobConfig(job_timeout_ms=300_000))
        df = job.result(timeout=300).to_dataframe()
        print(f"[INFO] Business insights for {site_id}: {len(df)} rows")
        return df
    except Exception as e:
        print(f"[WARN] Business insights query failed for {site_id}: {e}")
        return None

def fmt_mes(mes_str):
    """Convert '2026-03' → "Marzo '26" for display in tables and headers."""
    MESES = {
        '01': 'Enero', '02': 'Febrero', '03': 'Marzo', '04': 'Abril',
        '05': 'Mayo',  '06': 'Junio',   '07': 'Julio', '08': 'Agosto',
        '09': 'Sep.',  '10': 'Oct.',    '11': 'Nov.',  '12': 'Dic.'
    }
    try:
        year, month = mes_str.split('-')
        return f"{MESES.get(month, month)} '{year[2:]}"
    except Exception:
        return mes_str

def analyze_business_insights(df_insights, currency):
    """
    Interprets the DataFrame returned by get_business_insights_for_site.

    Structure:
      TABLE A  — Distribución por ticket (CF y DE): always shown as dashboard table.
      TABLE B  — Mix Nuevo / Reactivado / Recurrente por producto: always shown as dashboard table.
      INSIGHTS — Solo hallazgos ocasionales/excepcionales (tendencia intramensual, etc.)
    """
    if df_insights is None or df_insights.empty:
        return [], []

    result = []
    current_mes = datetime.now().strftime('%Y-%m')
    first_of_month = datetime.now().replace(day=1)
    prev_mes = (first_of_month - timedelta(days=1)).strftime('%Y-%m')
    today_day = datetime.now().day

    curr_label = f"{fmt_mes(current_mes)} (días 1-{today_day})"
    prev_label = f"{fmt_mes(prev_mes)} (días 1-{today_day})"

    th = 'style="text-align:left; padding:6px 8px; border-bottom:2px solid #444; background:#FFD700; color:#000;"'
    thc = 'style="text-align:center; padding:6px 8px; border-bottom:2px solid #444; background:#FFD700; color:#000;"'

    # ─── TABLE A: Distribución por Ticket ────────────────────────────────────
    for dim_key, prod_label in [('A_CF_ticket_tramo', 'CF'), ('A_DE_ticket_tramo', 'DE')]:
        df_A = df_insights[df_insights['dimension'] == dim_key].copy()
        if df_A.empty:
            continue
        df_Ac = df_A[df_A['mes'] == current_mes].set_index('segmento')
        df_Ap = df_A[df_A['mes'] == prev_mes].set_index('segmento')
        if df_Ac.empty or df_Ap.empty:
            continue

        total_c = float(df_Ac['monto_mm'].sum())
        total_p = float(df_Ap['monto_mm'].sum())
        total_uc = float(df_Ac['usuarios'].sum()) if 'usuarios' in df_Ac.columns else 0
        total_up = float(df_Ap['usuarios'].sum()) if 'usuarios' in df_Ap.columns else 0

        tramos = [
            ('A1_Pequeno', '&lt;$2K USD'),
            ('A2_Mediano', '$2K-$10K USD'),
            ('A3_Grande',  '&gt;$10K USD'),
        ]
        rows_html = []
        for seg, seg_label in tramos:
            cv  = float(df_Ac.loc[seg, 'monto_mm']) if seg in df_Ac.index else 0.0
            pv  = float(df_Ap.loc[seg, 'monto_mm']) if seg in df_Ap.index else 0.0
            cus = int(df_Ac.loc[seg, 'usuarios'])   if seg in df_Ac.index and 'usuarios' in df_Ac.columns else 0
            pus = int(df_Ap.loc[seg, 'usuarios'])   if seg in df_Ap.index and 'usuarios' in df_Ap.columns else 0
            sc_pct = cv / total_c * 100 if total_c > 0 else 0
            sp_pct = pv / total_p * 100 if total_p > 0 else 0
            sc = f"{sc_pct:.0f}%"
            sp = f"{sp_pct:.0f}%"
            # Δ Monto
            if pv > 0:
                d = (cv - pv) / pv * 100
                sign = '+' if d > 0 else ''
                d_str = f"{sign}{d:.0f}%"
                d_col = '#FF5555' if d < -10 else '#FFD700' if d > 10 else '#888'
            else:
                d_str, d_col = '—', '#888'
            # Δ Sellers
            if pus > 0:
                du = (cus - pus) / pus * 100
                sign_u = '+' if du > 0 else ''
                du_str = f"{sign_u}{du:.0f}%"
                du_col = '#FF5555' if du < -10 else '#FFD700' if du > 10 else '#888'
            else:
                du_str, du_col = '—', '#888'
            # Δ % mix (pp)
            dmix = sc_pct - sp_pct
            sign_m = '+' if dmix > 0 else ''
            dmix_str = f"{sign_m}{dmix:.1f}pp"
            dmix_col = '#FFD700' if abs(dmix) >= 2 else '#888'

            rows_html.append(
                f'<tr style="border-bottom:1px solid #333;">'
                f'<td style="padding:5px 8px; color:#fff;">{seg_label}</td>'
                f'<td style="text-align:right; padding:5px 8px; color:#fff;">{currency} {cv:.1f} MM</td>'
                f'<td style="text-align:right; padding:5px 8px; color:#fff;">{cus:,}</td>'
                f'<td style="text-align:center; padding:5px 8px; color:#fff;">{sc}</td>'
                f'<td style="text-align:right; padding:5px 8px; color:#aaa;">{currency} {pv:.1f} MM</td>'
                f'<td style="text-align:right; padding:5px 8px; color:#aaa;">{pus:,}</td>'
                f'<td style="text-align:center; padding:5px 8px; color:#aaa;">{sp}</td>'
                f'<td style="text-align:center; padding:5px 8px; color:{d_col}; font-weight:600;">{d_str}</td>'
                f'<td style="text-align:center; padding:5px 8px; color:{du_col}; font-weight:600;">{du_str}</td>'
                f'<td style="text-align:center; padding:5px 8px; color:{dmix_col}; font-weight:600;">{dmix_str}</td>'
                f'</tr>'
            )
        # Total row
        if total_p > 0:
            dt = (total_c - total_p) / total_p * 100
            sign = '+' if dt > 0 else ''
            dt_str = f"{sign}{dt:.0f}%"
            dt_col = '#FF5555' if dt < -10 else '#FFD700' if dt > 10 else '#ccc'
        else:
            dt_str, dt_col = '—', '#ccc'
        if total_up > 0:
            dtu = (total_uc - total_up) / total_up * 100
            sign_u = '+' if dtu > 0 else ''
            dtu_str = f"{sign_u}{dtu:.0f}%"
            dtu_col = '#FF5555' if dtu < -10 else '#FFD700' if dtu > 10 else '#ccc'
        else:
            dtu_str, dtu_col = '—', '#ccc'
        rows_html.append(
            f'<tr style="background:#1a1a1a; font-weight:600; border-top:2px solid #444;">'
            f'<td style="padding:5px 8px; color:#FFD700;">Total {prod_label}</td>'
            f'<td style="text-align:right; padding:5px 8px; color:#FFD700;">{currency} {total_c:.1f} MM</td>'
            f'<td style="text-align:right; padding:5px 8px; color:#FFD700;">{int(total_uc):,}</td>'
            f'<td style="text-align:center; padding:5px 8px; color:#FFD700;">100%</td>'
            f'<td style="text-align:right; padding:5px 8px; color:#999;">{currency} {total_p:.1f} MM</td>'
            f'<td style="text-align:right; padding:5px 8px; color:#999;">{int(total_up):,}</td>'
            f'<td style="text-align:center; padding:5px 8px; color:#999;">100%</td>'
            f'<td style="text-align:center; padding:5px 8px; color:{dt_col};">{dt_str}</td>'
            f'<td style="text-align:center; padding:5px 8px; color:{dtu_col};">{dtu_str}</td>'
            f'<td style="text-align:center; padding:5px 8px; color:#888;">—</td>'
            f'</tr>'
        )
        result.append(
            f'📊 <strong>Distribución por Ticket — {prod_label}</strong><br>'
            f'<table style="width:100%; border-collapse:collapse; font-size:11px; margin-top:4px;">'
            f'<thead><tr>'
            f'<th {th}>Tramo</th>'
            f'<th {thc}>{curr_label} Monto</th>'
            f'<th {thc}>Sellers</th>'
            f'<th {thc}>% mix</th>'
            f'<th {thc}>{prev_label} Monto</th>'
            f'<th {thc}>Sellers</th>'
            f'<th {thc}>% mix</th>'
            f'<th {thc}>Δ Monto</th>'
            f'<th {thc}>Δ Sellers</th>'
            f'<th {thc}>Δ % mix</th>'
            f'</tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody>'
            f'</table>'
        )

    # ─── TABLE B: Mix Nuevo / Reactivado / Recurrente por producto ───────────
    # B1_Nuevo      = sin actividad en los últimos 7 meses (primer crédito o muy inactivo)
    # B2_Reactivado = activo hace 4-7 meses, inactivo en los últimos 3 (volvió)
    # B3_Recurrente = activo en los últimos 3 meses (regular)
    b_products = [
        ('B_CF_seller_tipo', 'CF'),
        ('B_DE_seller_tipo', 'DE'),
        ('B_LS_seller_tipo', 'LS'),
    ]
    b_rows_data = []
    for dim_key, prod_label in b_products:
        df_Bp = df_insights[df_insights['dimension'] == dim_key].copy()
        if df_Bp.empty:
            continue
        row = {'producto': prod_label}
        # Current month (days 1 to today)
        df_curr = df_Bp[df_Bp['mes'] == current_mes].set_index('segmento')
        nuevo_n  = float(df_curr.loc['B1_Nuevo',      'usuarios']) if 'B1_Nuevo'      in df_curr.index else 0.0
        react_n  = float(df_curr.loc['B2_Reactivado', 'usuarios']) if 'B2_Reactivado' in df_curr.index else 0.0
        rec_n    = float(df_curr.loc['B3_Recurrente', 'usuarios']) if 'B3_Recurrente' in df_curr.index else 0.0
        tc = nuevo_n + react_n + rec_n
        row.update({
            'curr_nuevo_pct': nuevo_n / tc * 100 if tc > 0 else None,
            'curr_react_pct': react_n / tc * 100 if tc > 0 else None,
            'curr_rec_pct':   rec_n   / tc * 100 if tc > 0 else None,
            'curr_nr_pct':    (nuevo_n + react_n) / tc * 100 if tc > 0 else None,
            'curr_nuevo_n':   int(nuevo_n), 'curr_react_n': int(react_n), 'curr_total_n': int(tc),
        })
        # Prior month (full month, stable baseline)
        df_prev = df_Bp[df_Bp['mes'] == prev_mes].set_index('segmento')
        pnuevo_n = float(df_prev.loc['B1_Nuevo',      'usuarios']) if 'B1_Nuevo'      in df_prev.index else 0.0
        preact_n = float(df_prev.loc['B2_Reactivado', 'usuarios']) if 'B2_Reactivado' in df_prev.index else 0.0
        prec_n   = float(df_prev.loc['B3_Recurrente', 'usuarios']) if 'B3_Recurrente' in df_prev.index else 0.0
        tp = pnuevo_n + preact_n + prec_n
        row.update({
            'prev_nuevo_pct': pnuevo_n / tp * 100 if tp > 0 else None,
            'prev_react_pct': preact_n / tp * 100 if tp > 0 else None,
            'prev_rec_pct':   prec_n   / tp * 100 if tp > 0 else None,
            'prev_nr_pct':    (pnuevo_n + preact_n) / tp * 100 if tp > 0 else None,
            'prev_nuevo_n':   int(pnuevo_n), 'prev_react_n': int(preact_n), 'prev_total_n': int(tp),
        })
        b_rows_data.append(row)

    if b_rows_data:
        def fp(v): return f"{v:.0f}%" if v is not None else '—'
        def fn(v): return f"{v:,}" if v else '—'
        def dpp(c, p):
            if c is None or p is None: return '—', '#888'
            d = c - p
            s = '+' if d > 0 else ''
            return f"{s}{d:.0f}pp", ('#FF5555' if d < -3 else '#FFD700' if d > 3 else '#888')

        prod_rows = []
        for i, row in enumerate(b_rows_data):
            prod = row['producto']
            last_prod = (i == len(b_rows_data) - 1)
            prod_sep = '' if last_prod else 'border-bottom:2px solid #555;'

            segs = [
                ('🆕 Nuevo',      'curr_nuevo_pct','prev_nuevo_pct','curr_nuevo_n','prev_nuevo_n', False),
                ('🔁 Reactivado', 'curr_react_pct','prev_react_pct','curr_react_n','prev_react_n', False),
                ('N+R total',     'curr_nr_pct',   'prev_nr_pct',   None,          None,           True),
            ]
            for j, (slabel, ck, pk, cnk, pnk, is_total) in enumerate(segs):
                is_last_sub = (j == 2)
                sub_sep  = prod_sep if is_last_sub else 'border-bottom:1px dotted #444;'
                row_bg   = 'background:#1a1a1a;' if is_total else ''
                seg_style= 'font-style:italic; color:#aaa;' if is_total else 'color:#fff;'

                cv = row.get(ck); pv = row.get(pk)
                cn = row.get(cnk); pn = row.get(pnk)

                # For N+R total row: compute counts from parts
                if is_total:
                    cn_val = row.get('curr_nuevo_n', 0) + row.get('curr_react_n', 0)
                    pn_val = row.get('prev_nuevo_n', 0) + row.get('prev_react_n', 0)
                    cn_str = f'{fp(cv)} <span style="color:#aaa;font-size:11px;">({cn_val:,})</span>'
                    pn_str = f'{fp(pv)} <span style="color:#aaa;font-size:11px;">({pn_val:,})</span>'
                else:
                    cn_str = f'{fp(cv)} <span style="color:#aaa;font-size:11px;">({fn(cn)})</span>'
                    pn_str = f'{fp(pv)} <span style="color:#aaa;font-size:11px;">({fn(pn)})</span>'

                d_str, d_col = dpp(cv, pv)
                fw = 'font-weight:600;' if is_total else ''

                if j == 0:
                    prod_rows.append(
                        f'<tr style="{row_bg} {sub_sep}">'
                        f'<td rowspan="3" style="padding:5px 10px; font-weight:700; color:#fff; vertical-align:middle; '
                        f'border-right:1px solid #444; {prod_sep}">{prod}</td>'
                        f'<td style="padding:4px 8px; {seg_style}">{slabel}</td>'
                        f'<td style="text-align:center; padding:4px 8px; color:#fff; {fw}">{cn_str}</td>'
                        f'<td style="text-align:center; padding:4px 8px; color:#aaa; {fw}">{pn_str}</td>'
                        f'<td style="text-align:center; padding:4px 8px; color:{d_col}; font-weight:600;">{d_str}</td>'
                        f'</tr>'
                    )
                else:
                    prod_rows.append(
                        f'<tr style="{row_bg} {sub_sep}">'
                        f'<td style="padding:4px 8px; {seg_style}">{slabel}</td>'
                        f'<td style="text-align:center; padding:4px 8px; color:#fff; {fw}">{cn_str}</td>'
                        f'<td style="text-align:center; padding:4px 8px; color:#aaa; {fw}">{pn_str}</td>'
                        f'<td style="text-align:center; padding:4px 8px; color:{d_col}; font-weight:600;">{d_str}</td>'
                        f'</tr>'
                    )

        result.append(
            f'🔄 <strong>Mix de Sellers por Producto</strong><br>'
            f'<span style="color:#bbb; font-size:12px;">'
            f'🆕 <strong>Nuevo</strong>: sin actividad en 7 meses &nbsp;|&nbsp; '
            f'🔁 <strong>Reactivado</strong>: activo hace 4-7 meses, inactivo en los últimos 3 &nbsp;|&nbsp; '
            f'⭐ <strong>Recurrente</strong>: activo en los últimos 3 meses'
            f'</span><br><br>'
            f'<table style="width:100%; border-collapse:collapse; font-size:11px; margin-top:4px;">'
            f'<thead><tr>'
            f'<th {th}>Producto</th>'
            f'<th {th}>Segmento</th>'
            f'<th {thc}>{curr_label}</th>'
            f'<th {thc}>{prev_label}</th>'
            f'<th {thc}>Δ (pp)</th>'
            f'</tr></thead>'
            f'<tbody>{"".join(prod_rows)}</tbody>'
            f'</table>'
        )

    # ─── INSIGHTS: Solo hallazgos ocasionales / excepcionales ────────────────
    # Tendencia intramensual (Dimension C) — solo se muestra si hay aceleración/desaceleración notable
    df_C = df_insights[df_insights['dimension'] == 'C_weekly'].copy()
    if not df_C.empty and len(df_C) >= 2:
        df_C_sorted = df_C.sort_values('segmento').reset_index(drop=True)
        all_weeks = df_C_sorted.to_dict('records')
        # Exclude the current (possibly incomplete) week — use only complete weeks
        complete_weeks = all_weeks[:-1]
        if len(complete_weeks) >= 2:
            first_week = complete_weeks[0]
            last_week  = complete_weeks[-1]
            if float(first_week['monto_mm']) > 0 and last_week['segmento'] != first_week['segmento']:
                trend = (float(last_week['monto_mm']) - float(first_week['monto_mm'])) / float(first_week['monto_mm']) * 100
                if trend > 20:
                    result.append(
                        f"🚀 <strong>Aceleración intramensual</strong>: última semana completa ({last_week['segmento']}) "
                        f"fue {trend:.0f}% mayor que la primera semana del mes"
                    )
                elif trend < -20:
                    result.append(
                        f"⚠️ <strong>Desaceleración intramensual</strong>: última semana completa ({last_week['segmento']}) "
                        f"fue {abs(trend):.0f}% menor que la primera semana del mes"
                    )
            best = max(complete_weeks, key=lambda x: float(x['monto_mm']))
            if best['segmento'] != first_week['segmento']:
                result.append(
                    f"📅 <strong>Mejor semana completa</strong>: {best['segmento']} "
                    f"con {currency} {float(best['monto_mm']):.1f} MM originados"
                )

    # ─── ANOMALY DETECTOR: Segmentos extendidos (±5pp threshold) ─────────────
    # Applies to: A_bureau_range, A_person_type, A_monthly_tpv_lc, A_external_tpv
    # Reports only segments with share or ticket_avg changes >= ANOMALY_THRESHOLD_PP
    ANOMALY_DIMENSIONS = ['A_bureau_range', 'A_person_type', 'A_monthly_tpv_lc', 'A_external_tpv']
    ANOMALY_THRESHOLD_PP = 5.0
    MAX_ANOMALIES = 5

    DIM_LABELS = {
        'A_bureau_range':   'risk_rating',
        'A_person_type':    'user_type',
        'A_monthly_tpv_lc': 'tpv_interno',
        'A_external_tpv':   'tpv_externo',
    }

    anomalies = []
    for dim in ANOMALY_DIMENSIONS:
        df_dim = df_insights[df_insights['dimension'] == dim].copy()
        if df_dim.empty:
            continue
        df_c = df_dim[df_dim['mes'] == current_mes]
        df_p = df_dim[df_dim['mes'] == prev_mes]
        if df_c.empty or df_p.empty:
            continue
        total_c = float(df_c['monto_mm'].sum())
        total_p = float(df_p['monto_mm'].sum())
        if total_c <= 0 or total_p <= 0:
            continue
        df_p_idx = df_p.set_index('segmento')
        for _, row_c in df_c.iterrows():
            seg = row_c['segmento']
            if seg not in df_p_idx.index:
                continue
            row_p = df_p_idx.loc[seg]
            share_c = float(row_c['monto_mm']) / total_c * 100
            share_p = float(row_p['monto_mm']) / total_p * 100
            delta_share = share_c - share_p

            uc = float(row_c['usuarios']) if float(row_c['usuarios']) > 0 else None
            up = float(row_p['usuarios']) if float(row_p['usuarios']) > 0 else None
            ticket_c = float(row_c['monto_mm']) / uc if uc else None
            ticket_p = float(row_p['monto_mm']) / up if up else None
            delta_ticket_pct = (ticket_c - ticket_p) / ticket_p * 100 if (ticket_c and ticket_p) else None

            dim_label = DIM_LABELS.get(dim, dim)
            if abs(delta_share) >= ANOMALY_THRESHOLD_PP:
                sign = '+' if delta_share > 0 else ''
                anomalies.append({
                    'magnitude': abs(delta_share),
                    'text': (f'🚨 <strong>{dim_label}={seg}</strong>: share {sign}{delta_share:.1f}pp '
                             f'vs mes anterior (ahora {share_c:.0f}% del monto total)')
                })
            if delta_ticket_pct is not None and abs(delta_ticket_pct) >= ANOMALY_THRESHOLD_PP:
                sign = '+' if delta_ticket_pct > 0 else ''
                anomalies.append({
                    'magnitude': abs(delta_ticket_pct),
                    'text': (f'🚨 <strong>{dim_label}={seg}</strong>: ticket promedio '
                             f'{sign}{delta_ticket_pct:.0f}% vs mes anterior')
                })

    # Return anomalies as a separate list (rendered inside analyst section, not here)
    anomaly_items = []
    if anomalies:
        anomalies.sort(key=lambda x: x['magnitude'], reverse=True)
        anomaly_items = [a['text'] for a in anomalies[:MAX_ANOMALIES]]

    return result, anomaly_items

def build_analyst_context(site_id, site_name, currency, df_users, df_amount, df_insights, plan_data):
    """
    Builds a structured text summary of all available data for the business analyst sub-agent.
    Includes main metrics, ticket distribution, seller mix, plan pace, and MoM comparisons.
    """
    today = datetime.now()
    days_elapsed = today.day
    current_mes = today.strftime('%Y-%m')
    lines = [
        f"=== REPORTE DIARIO OD — {site_name} ===",
        f"Fecha: {today.strftime('%Y-%m-%d')} | Día {days_elapsed} del mes | Moneda: {currency}",
    ]

    # Main origination metrics
    if df_amount is not None and not df_amount.empty:
        curr = df_amount.iloc[0]
        prev = df_amount.iloc[1] if len(df_amount) > 1 else None
        lines.append("\n--- ORIGINACIÓN (Monto MM) ---")
        lines.append(f"CF real acumulado: {currency} {float(curr.get('cuota_fija', 0)):.1f} MM")
        lines.append(f"DE real acumulado: {currency} {float(curr.get('dinero_express', 0)):.1f} MM")
        lines.append(f"OD total real:     {currency} {float(curr.get('total_od', 0)):.1f} MM")
        lines.append(f"CF forecast mes:   {currency} {float(curr.get('cf_forecast', 0)):.1f} MM")
        lines.append(f"DE forecast mes:   {currency} {float(curr.get('de_forecast', 0)):.1f} MM")
        lines.append(f"OD forecast mes:   {currency} {float(curr.get('od_forecast', 0)):.1f} MM")
        if prev is not None:
            def mom(a, b): return f"{(a - b) / b * 100:+.1f}%" if b > 0 else "N/D"
            lines.append(f"MoM CF (fcst vs prev mes completo): {mom(float(curr.get('cf_forecast',0)), float(prev.get('cuota_fija',0)))}")
            lines.append(f"MoM DE (fcst vs prev mes completo): {mom(float(curr.get('de_forecast',0)), float(prev.get('dinero_express',0)))}")
            lines.append(f"MoM OD (fcst vs prev mes completo): {mom(float(curr.get('od_forecast',0)), float(prev.get('total_od',0)))}")
        # YoY (forecast vs same month last year)
        same_mes_ly = f"{int(current_mes[:4])-1}-{current_mes[5:]}"
        df_ly = df_amount[df_amount['mes'] == same_mes_ly]
        if not df_ly.empty:
            ly = df_ly.iloc[0]
            lines.append(f"YoY CF (fcst vs {same_mes_ly}): {mom(float(curr.get('cf_forecast',0)), float(ly['cuota_fija']))}")
            lines.append(f"YoY DE (fcst vs {same_mes_ly}): {mom(float(curr.get('de_forecast',0)), float(ly['dinero_express']))}")
            lines.append(f"YoY OD (fcst vs {same_mes_ly}): {mom(float(curr.get('od_forecast',0)), float(ly['total_od']))}")

    # vs Plan
    if plan_data and site_id in plan_data:
        site_plan = plan_data[site_id]
        lines.append("\n--- VS PLAN (Monto) ---")
        curr_amt = df_amount.iloc[0] if df_amount is not None and not df_amount.empty else None
        for key, label in [('cf', 'CF'), ('de', 'DE'), ('total_od', 'OD total')]:
            plan_val = site_plan.get(key, {}).get(current_mes)
            if plan_val and curr_amt is not None:
                col_map = {'cf': 'cf_forecast', 'de': 'de_forecast', 'total_od': 'od_forecast'}
                fcst = float(curr_amt.get(col_map[key], 0))
                vsp = (fcst - float(plan_val)) / float(plan_val) * 100
                lines.append(f"  {label}: forecast {currency} {fcst:.1f} MM vs plan {currency} {float(plan_val):.1f} MM → {vsp:+.1f}%")

    # Seller counts
    if df_users is not None and not df_users.empty:
        curr_u = df_users.iloc[0]
        prev_u = df_users.iloc[1] if len(df_users) > 1 else None
        lines.append("\n--- SELLERS (Usuarios únicos) ---")
        lines.append(f"OD sellers activos: {float(curr_u.get('total_od', 0)):,.0f}")
        lines.append(f"CF sellers: {float(curr_u.get('cf_sellers', 0)):,.0f}")
        lines.append(f"DE sellers: {float(curr_u.get('de_sellers', 0)):,.0f}")
        if curr_u.get('od_forecast'):
            lines.append(f"Forecast sellers OD: {float(curr_u['od_forecast']):,.0f}")
        if prev_u is not None and float(prev_u.get('total_od', 0)) > 0 and curr_u.get('od_forecast'):
            mom_u = (float(curr_u['od_forecast']) - float(prev_u.get('total_od', 0))) / float(prev_u.get('total_od', 0)) * 100
            lines.append(f"MoM sellers OD (fcst vs prev mes completo): {mom_u:+.1f}%")

    # Business insights data: ticket distribution & seller mix
    if df_insights is not None and not df_insights.empty:
        lines.append(f"\n--- DISTRIBUCIÓN POR TICKET (días 1-{days_elapsed}) ---")
        for prod_key, dim_key in [('CF', 'A_CF_ticket_tramo'), ('DE', 'A_DE_ticket_tramo')]:
            df_A = df_insights[df_insights['dimension'] == dim_key]
            df_Ac = df_A[df_A['mes'] == current_mes].set_index('segmento')
            if not df_Ac.empty:
                total_mm = df_Ac['monto_mm'].sum()
                lines.append(f"  {prod_key} (total {currency} {total_mm:.1f} MM):")
                for seg, slabel in [('A1_Pequeno','<10K'), ('A2_Mediano','10K-50K'), ('A3_Grande','>50K')]:
                    if seg in df_Ac.index:
                        v = df_Ac.loc[seg, 'monto_mm']
                        u = df_Ac.loc[seg, 'usuarios']
                        pct = v / total_mm * 100 if total_mm > 0 else 0
                        lines.append(f"    {slabel}: {currency} {v:.1f} MM ({pct:.0f}%) — {u:,.0f} sellers")

        lines.append(f"\n--- MIX DE SELLERS por producto (días 1-{days_elapsed} vs mes anterior completo) ---")
        prev_mes = (today.replace(day=1) - timedelta(days=1)).strftime('%Y-%m')
        for dim_key, prod_label in [('B_CF_seller_tipo','CF'),('B_DE_seller_tipo','DE'),('B_LS_seller_tipo','LS')]:
            df_B = df_insights[df_insights['dimension'] == dim_key]
            df_Bc = df_B[df_B['mes'] == current_mes].set_index('segmento')
            df_Bp = df_B[df_B['mes'] == prev_mes].set_index('segmento')
            if not df_Bc.empty:
                tc = sum(float(df_Bc.loc[s,'usuarios']) for s in ['B1_Nuevo','B2_Reactivado','B3_Recurrente'] if s in df_Bc.index)
                tp = sum(float(df_Bp.loc[s,'usuarios']) for s in ['B1_Nuevo','B2_Reactivado','B3_Recurrente'] if s in df_Bp.index) if not df_Bp.empty else 0
                lines.append(f"  {prod_label} (actual: {tc:,.0f} sellers | prev mes: {tp:,.0f} sellers):")
                for seg, slabel in [('B1_Nuevo','Nuevo'),('B2_Reactivado','Reactivado'),('B3_Recurrente','Recurrente')]:
                    vc = float(df_Bc.loc[seg,'usuarios']) if seg in df_Bc.index else 0
                    vp = float(df_Bp.loc[seg,'usuarios']) if not df_Bp.empty and seg in df_Bp.index else 0
                    pc = vc / tc * 100 if tc > 0 else 0
                    pp = vp / tp * 100 if tp > 0 else 0
                    lines.append(f"    {slabel}: {vc:,.0f} ({pc:.0f}%) actual | {vp:,.0f} ({pp:.0f}%) prev")

    # Extended segment dimensions: bureau_range, person_type, monthly_tpv_lc, external_tpv
    if df_insights is not None and not df_insights.empty:
        prev_mes = (today.replace(day=1) - timedelta(days=1)).strftime('%Y-%m')
        seg_dims = [
            ('A_bureau_range',   'BUREAU RANGE (risk rating)'),
            ('A_person_type',    'TIPO DE PERSONA'),
            ('A_monthly_tpv_lc', 'TPV MENSUAL LC (tramos)'),
            ('A_external_tpv',   'TPV EXTERNO (tramos)'),
        ]
        for dim_key, dim_label in seg_dims:
            df_dim = df_insights[df_insights['dimension'] == dim_key]
            df_c = df_dim[df_dim['mes'] == current_mes].set_index('segmento')
            df_p = df_dim[df_dim['mes'] == prev_mes].set_index('segmento')
            if df_c.empty:
                continue
            total_c = float(df_c['monto_mm'].sum())
            total_p = float(df_p['monto_mm'].sum()) if not df_p.empty else 0
            lines.append(f"\n--- {dim_label} (días 1-{days_elapsed}) ---")
            for seg in sorted(df_c.index):
                vc = float(df_c.loc[seg, 'monto_mm'])
                uc = int(df_c.loc[seg, 'usuarios'])
                pc = vc / total_c * 100 if total_c > 0 else 0
                if not df_p.empty and seg in df_p.index:
                    vp = float(df_p.loc[seg, 'monto_mm'])
                    pp = vp / total_p * 100 if total_p > 0 else 0
                    delta = pc - pp
                    lines.append(f"  {seg}: {currency} {vc:.1f} MM | {uc:,} sellers | {pc:.0f}% mix ({delta:+.1f}pp vs mes ant.)")
                else:
                    lines.append(f"  {seg}: {currency} {vc:.1f} MM | {uc:,} sellers | {pc:.0f}% mix")

    return "\n".join(lines)


def run_business_analyst_agent(context_str, site_name):
    """
    Calls Groq API (llama-3.3-70b) acting as a senior business/risk analyst specialized in OD credit growth.
    Uses GROQ_API_KEY from environment.
    Returns [] if key is not set or if the call fails.
    """
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        return []
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        prompt = f"""Sos un analista senior de growth y riesgo de crédito en MercadoPago, especializado en el producto Open Data (OD): originación de crédito Cuota Fija (CF), Dinero Express (DE) y Seller Line (LS) para sellers de Mercado Libre.

Analizá los datos del reporte diario de {site_name} y generá entre 3 y 5 insights específicos y accionables. Actuá como si estuvieras escribiendo el párrafo de "análisis del día" para el equipo de negocio.

Pautas:
- Usá los números concretos del reporte para sustentar cada insight
- Identificá anomalías, aceleraciones/desaceleraciones o cambios en la composición de la base
- Evaluá si el ritmo de originación (pace) es consistente con el forecast mensual
- Detectá señales en el mix nuevo/reactivado/recurrente que indiquen riesgo u oportunidad
- Señalá si algún producto o tramo de ticket tiene comportamiento inusual vs el patrón típico
- Analizá los segmentos extendidos (bureau range, tipo de persona, TPV mensual LC, TPV externo): si algún segmento ganó o perdió share significativo (>5pp) o tiene un comportamiento diferencial en monto/sellers, mencionalo
- NO repitas métricas que ya son obvias en las tablas del reporte
- Máximo 2 oraciones por insight, lenguaje de negocio (no técnico)
- Comenzá cada insight con un emoji relevante (📈 📉 ⚠️ ✅ 🎯 🔍 💡 🚨)

Datos:
{context_str}

Respondé SOLO con la lista de insights, uno por línea. Sin encabezados ni conclusiones generales."""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=700,
            temperature=0.3,
        )
        raw = response.choices[0].message.content.strip()
        print(f"[INFO] Analyst agent OK for {site_name}")
        return [line.strip() for line in raw.split('\n') if line.strip() and len(line.strip()) > 15]
    except Exception as e:
        print(f"[WARN] Business analyst agent failed for {site_name}: {e}")
        return []


def generate_insights(df_users, df_amount, site_name, currency, df_insights=None):
    """Generate automatic insights for current month"""
    current_month = df_users.iloc[0]
    prev_month = df_users.iloc[1] if len(df_users) > 1 else None

    insights = {
        'site': site_name,
        'current_month': current_month['mes'],
        'days_elapsed': None,
        'total_days': None,
        'performance': {},
        'alerts': [],
        'opportunities': [],
        'business_insights': []
    }

    # Calculate pace
    if current_month['od_forecast'] and prev_month is not None:
        insights['performance']['od_forecast_users'] = f"{current_month['od_forecast']:,.0f}"
        insights['performance']['od_forecast_amount'] = f"{currency} {df_amount.iloc[0]['od_forecast']:.1f} MM"

        # Calculate MoM based on FORECAST vs previous month (full month comparison)
        # For AMOUNT (originación) - used for display in key metrics
        current_month_amount = df_amount.iloc[0]
        prev_month_amount = df_amount.iloc[1] if len(df_amount) > 1 else None

        forecast_od_mom_amount = ((current_month_amount['od_forecast'] - prev_month_amount['total_od']) / prev_month_amount['total_od'] * 100) if prev_month_amount is not None and prev_month_amount['total_od'] > 0 else 0
        forecast_cf_mom_amount = ((current_month_amount['cf_forecast'] - prev_month_amount['cuota_fija']) / prev_month_amount['cuota_fija'] * 100) if prev_month_amount is not None and prev_month_amount['cuota_fija'] > 0 else 0
        forecast_de_mom_amount = ((current_month_amount['de_forecast'] - prev_month_amount['dinero_express']) / prev_month_amount['dinero_express'] * 100) if prev_month_amount is not None and prev_month_amount['dinero_express'] > 0 else 0

        # For USERS - used for alerts
        forecast_od_mom_users = ((current_month['od_forecast'] - prev_month['total_od']) / prev_month['total_od'] * 100) if prev_month['total_od'] > 0 else 0
        forecast_cf_mom_users = ((current_month['cf_forecast'] - prev_month['cuota_fija']) / prev_month['cuota_fija'] * 100) if prev_month['cuota_fija'] > 0 else 0
        forecast_de_mom_users = ((current_month['de_forecast'] - prev_month['dinero_express']) / prev_month['dinero_express'] * 100) if prev_month['dinero_express'] > 0 else 0

        # Use AMOUNT MoM for display (key metrics)
        insights['performance']['od_mom'] = f"{forecast_od_mom_amount:.1f}%"
        insights['performance']['cf_mom'] = f"{forecast_cf_mom_amount:.1f}%"
        insights['performance']['de_mom'] = f"{forecast_de_mom_amount:.1f}%"

        # YoY: forecast vs same month last year full actual
        same_month_ly_amount = df_amount[df_amount['mes'] == (datetime(int(current_month_amount['mes'][:4])-1, int(current_month_amount['mes'][5:7]), 1)).strftime('%Y-%m')]
        if not same_month_ly_amount.empty:
            ly = same_month_ly_amount.iloc[0]
            def _yoy_pct(fcst, base): return (float(fcst) - float(base)) / float(base) * 100 if float(base) > 0 else 0
            insights['performance']['od_yoy'] = f"{_yoy_pct(current_month_amount['od_forecast'], float(ly['total_od'])):.1f}%"
            insights['performance']['cf_yoy'] = f"{_yoy_pct(current_month_amount['cf_forecast'], float(ly['cuota_fija'])):.1f}%"
            insights['performance']['de_yoy'] = f"{_yoy_pct(current_month_amount['de_forecast'], float(ly['dinero_express'])):.1f}%"

        # Alerts based on FORECAST MoM (using AMOUNT for business relevance)
        if forecast_od_mom_amount < -20:
            insights['alerts'].append(f"⚠️ Total OD proyectado caerá {abs(forecast_od_mom_amount):.1f}% vs mes anterior (forecast: {currency} {current_month_amount['od_forecast']:.1f} MM)")

        if forecast_cf_mom_amount < -30:
            insights['alerts'].append(f"⚠️ Cuota Fija proyectada caerá {abs(forecast_cf_mom_amount):.1f}% - revisar estrategia (forecast: {currency} {current_month_amount['cf_forecast']:.1f} MM)")

        if forecast_de_mom_amount < -25:
            insights['alerts'].append(f"⚠️ Dinero Express proyectado caerá {abs(forecast_de_mom_amount):.1f}% vs mes anterior (forecast: {currency} {current_month_amount['de_forecast']:.1f} MM)")

        # Opportunities (based on forecast growth in AMOUNT)
        if forecast_od_mom_amount > 5:
            insights['opportunities'].append(f"✅ Total OD proyectado crecerá {forecast_od_mom_amount:.1f}% vs mes anterior (forecast: {currency} {current_month_amount['od_forecast']:.1f} MM)")

        if forecast_cf_mom_amount > 5:
            insights['opportunities'].append(f"✅ Cuota Fija proyectada crecerá {forecast_cf_mom_amount:.1f}% (forecast: {currency} {current_month_amount['cf_forecast']:.1f} MM)")

        if current_month['linea_seller'] > 0 and prev_month['linea_seller'] > 0:
            # For Línea Seller, we don't have forecast in the original data, so we keep using actual
            ls_growth = ((current_month['linea_seller'] - prev_month['linea_seller']) / prev_month['linea_seller'] * 100)
            if ls_growth > 5:
                insights['opportunities'].append(f"✅ Línea Seller creciendo {ls_growth:.1f}%: {current_month['linea_seller']:,.0f} usuarios")

        if 54 <= current_month['pct_od_bau'] <= 60:
            insights['opportunities'].append(f"✅ Mix saludable de productos ({current_month['pct_od_bau']:.1f}% OD/BAU)")

    bi_result, extended_anomalies = analyze_business_insights(df_insights, currency)
    insights['business_insights'] = bi_result
    insights['extended_anomalies'] = extended_anomalies
    return insights

def generate_html_report(reports_data, plan_data=None, plan_data_lc_native=None, fx_rates=None):
    """Generate interactive dashboard with tabs and charts"""

    # Chart.js inline para que el HTML sea auto-contenido (funciona sin CDN)
    chartjs_js = _get_chartjs_inline()

    # Prepare data for charts
    country_data = {}
    for site_id, site_info in SITES.items():
        df_users, df_amount, insights = reports_data[site_id]

        # Get last 6 months for charts
        users_6m = df_users.head(6).iloc[::-1]  # Reverse to show oldest first
        amount_6m = df_amount.head(6).iloc[::-1]

        # Helper: convert BQ value to float, return None if NaN/NULL (e.g. first days of month)
        def _safe_float(val):
            try:
                f = float(val)
                return None if (f != f) else f  # NaN check: NaN != NaN is True
            except (TypeError, ValueError):
                return None

        # Prepare forecast data (only for current month - last in the reversed list)
        chart_forecast_users = []
        chart_forecast_amount = []
        for idx, (_, row) in enumerate(users_6m.iterrows()):
            if idx == len(users_6m) - 1:  # Last item = current month
                chart_forecast_users.append(_safe_float(df_users.iloc[0]['od_forecast']))
            else:
                chart_forecast_users.append(None)

        for idx, (_, row) in enumerate(amount_6m.iterrows()):
            if idx == len(amount_6m) - 1:  # Last item = current month
                chart_forecast_amount.append(_safe_float(df_amount.iloc[0]['od_forecast']))
            else:
                chart_forecast_amount.append(None)

        # Segment distribution charts (from df_insights for current month)
        seg_charts = {}
        df_ins = insights.get('_df_insights_raw')
        current_mes_str = df_users.iloc[0]['mes']
        if df_ins is not None and not df_ins.empty:
            _first_of_month = datetime(int(current_mes_str[:4]), int(current_mes_str[5:7]), 1)
            _prev_mes_str = (_first_of_month - timedelta(days=1)).strftime('%Y-%m')
            for _dim in ['A_bureau_range', 'A_person_type', 'A_monthly_tpv_lc', 'A_external_tpv', 'A_tpv_total']:
                _df_curr = df_ins[(df_ins['dimension'] == _dim) & (df_ins['mes'] == current_mes_str)]
                if _df_curr.empty:
                    continue
                _total_c = float(_df_curr['monto_mm'].sum())
                if _total_c <= 0:
                    continue
                _df_prev = df_ins[(df_ins['dimension'] == _dim) & (df_ins['mes'] == _prev_mes_str)]
                _total_p = float(_df_prev['monto_mm'].sum()) if not _df_prev.empty else 0
                _prev_idx = _df_prev.set_index('segmento')['monto_mm'].to_dict() if not _df_prev.empty else {}
                _df_s = _df_curr.sort_values('segmento')
                _labels = _df_s['segmento'].tolist()
                _pct = [round(float(v) / _total_c * 100, 1) for v in _df_s['monto_mm']]
                _delta = []
                for _seg, _pc in zip(_labels, _pct):
                    if _total_p > 0 and _seg in _prev_idx:
                        _delta.append(round(_pc - float(_prev_idx[_seg]) / _total_p * 100, 1))
                    else:
                        _delta.append(None)
                seg_charts[_dim] = {
                    'labels': _labels,
                    'monto_pct': _pct,
                    'users': [int(float(v)) for v in _df_s['usuarios']],
                    'delta_pp': _delta,
                }

        # Per-product forecast: only populate the last (current) month point
        n_months = len(amount_6m)
        chart_forecast_cf     = [None] * (n_months - 1) + [_safe_float(df_amount.iloc[0]['cf_forecast'])]
        chart_forecast_de     = [None] * (n_months - 1) + [_safe_float(df_amount.iloc[0]['de_forecast'])]
        chart_forecast_cf_u   = [None] * (n_months - 1) + [_safe_float(df_users.iloc[0]['cf_forecast'])]
        chart_forecast_de_u   = [None] * (n_months - 1) + [_safe_float(df_users.iloc[0]['de_forecast'])]

        country_data[site_id] = {
            'name': site_info['name'],
            'currency': site_info['currency'],
            'currency_name': site_info['currency_name'],
            'df_users': df_users,
            'df_amount': df_amount,
            'insights': insights,
            'chart_labels': [row['mes'] for _, row in users_6m.iterrows()],
            'chart_total_users': [float(row['total_od']) for _, row in users_6m.iterrows()],
            'chart_total_amount': [float(row['total_od']) for _, row in amount_6m.iterrows()],
            'chart_forecast_users': chart_forecast_users,
            'chart_forecast_amount': chart_forecast_amount,
            # Per-product amount series
            'chart_cf': [float(row['cuota_fija']) for _, row in amount_6m.iterrows()],
            'chart_de': [float(row['dinero_express']) for _, row in amount_6m.iterrows()],
            'chart_ls': [float(row['linea_seller']) for _, row in amount_6m.iterrows()],
            'chart_forecast_cf': chart_forecast_cf,
            'chart_forecast_de': chart_forecast_de,
            # Per-product user series
            'chart_cf_users': [float(row['cuota_fija']) for _, row in users_6m.iterrows()],
            'chart_de_users': [float(row['dinero_express']) for _, row in users_6m.iterrows()],
            'chart_ls_users': [float(row['linea_seller']) for _, row in users_6m.iterrows()],
            'chart_forecast_cf_u': chart_forecast_cf_u,
            'chart_forecast_de_u': chart_forecast_de_u,
            'chart_share_users': [_safe_float(row['pct_od_bau']) for _, row in users_6m.iterrows()],
            'chart_share_amount': [_safe_float(row['pct_od_bau']) for _, row in amount_6m.iterrows()],
            'seg_charts': seg_charts,
        }
        # Portfolio data for charts and summary cards
        df_ptf = insights.get('portfolio_data', pd.DataFrame())
        if not df_ptf.empty:
            ptf_6m = df_ptf.head(6).iloc[::-1]
            country_data[site_id]['portfolio_current'] = df_ptf.iloc[0]
            country_data[site_id]['chart_portfolio_labels'] = [row['mes'] for _, row in ptf_6m.iterrows()]
            country_data[site_id]['chart_portfolio_lp'] = [float(row['portfolio_lp_mm']) for _, row in ptf_6m.iterrows()]
            country_data[site_id]['chart_portfolio_cp'] = [float(row['portfolio_cp_mm']) for _, row in ptf_6m.iterrows()]
        else:
            country_data[site_id]['portfolio_current'] = None

    html = f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>OD Daily Report - {datetime.now().strftime('%d/%m/%Y')}</title>
    <script>{chartjs_js}</script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: linear-gradient(135deg, #000000 0%, #1a1a1a 100%); color: #ffffff; padding: 20px; }}
        .container {{ max-width: 1400px; margin: 0 auto; background: #000000; border-radius: 15px; border: 3px solid #FFE600; box-shadow: 0 10px 40px rgba(255, 230, 0, 0.3); overflow: hidden; }}
        .header {{ background: #FFE600; padding: 30px; text-align: center; }}
        .header h1 {{ color: #000000; font-size: 2em; margin: 0; }}
        .header .date {{ color: #333; margin-top: 5px; }}

        /* TABS */
        .tabs {{ display: flex; background: #1a1a1a; border-bottom: 3px solid #FFE600; }}
        .tab {{ flex: 1; padding: 20px; text-align: center; cursor: pointer; transition: all 0.3s; border-right: 1px solid #333; font-size: 1.2em; font-weight: bold; }}
        .tab:last-child {{ border-right: none; }}
        .tab:hover {{ background: #2a2a2a; }}
        .tab.active {{ background: #FFE600; color: #000000; }}
        .tab .flag {{ font-size: 1.5em; margin-right: 10px; }}

        /* CONTENT */
        .tab-content {{ display: none; padding: 30px; animation: fadeIn 0.5s; }}
        .tab-content.active {{ display: block; }}
        @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}

        /* METRICS CARDS */
        .metrics-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 30px; }}
        .metric-card {{ background: linear-gradient(135deg, #2a2a2a 0%, #1a1a1a 100%); padding: 20px; border-radius: 10px; border: 2px solid #FFE600; text-align: center; }}
        .metric-card.highlight {{ background: linear-gradient(135deg, #FFE600 0%, #ccb800 100%); color: #000000; }}
        .metric-card .label {{ font-size: 0.9em; opacity: 0.8; margin-bottom: 10px; }}
        .metric-card.highlight .label {{ opacity: 1; font-weight: bold; }}
        .metric-card .value {{ font-size: 2em; font-weight: bold; }}
        .metric-card .change {{ margin-top: 10px; font-size: 1.1em; }}
        .metric-card .change.positive {{ color: #44ff44; }}
        .metric-card .change.negative {{ color: #ff4444; }}

        /* CHARTS */
        .charts-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(500px, 1fr)); gap: 30px; margin-bottom: 30px; }}
        .chart-container {{ background: #1a1a1a; padding: 20px; border-radius: 10px; border: 2px solid #333; }}
        .chart-container h3 {{ color: #FFE600; margin-bottom: 15px; text-align: center; }}
        .chart-wrapper {{ position: relative; height: 220px; }}

        /* ALERTS */
        .alerts {{ background: #2a1a1a; border-left: 4px solid #ff4444; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
        .alerts h4 {{ color: #ff4444; margin-bottom: 10px; }}
        .opportunities {{ background: #1a2a1a; border-left: 4px solid #44ff44; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
        .opportunities h4 {{ color: #44ff44; margin-bottom: 10px; }}

        /* TABLE */
        .table-section {{ margin-top: 30px; }}
        .table-section h3 {{ color: #FFE600; margin-bottom: 15px; border-bottom: 2px solid #FFE600; padding-bottom: 10px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 0.8em; }}
        th {{ background: #FFE600; color: #000000; padding: 12px 8px; text-align: right; font-weight: bold; }}
        th:first-child {{ text-align: left; }}
        td {{ padding: 10px 8px; border-bottom: 1px solid #333; text-align: right; }}
        td:first-child {{ text-align: left; font-weight: bold; color: #FFE600; }}
        tr:hover {{ background: #1a1a1a; }}
        .positive {{ color: #44ff44; }}
        .negative {{ color: #ff4444; }}
        .current-month {{ background: #2a2a00; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Open Data Sellers Reporting</h1>
            <div class="date">Reporte Diario - {datetime.now().strftime('%d/%m/%Y')}</div>
        </div>

        <div class="tabs">
            <div class="tab active" onclick="showCountry('MLB')">
                <span class="flag">🇧🇷</span> Brasil
            </div>
            <div class="tab" onclick="showCountry('MLM')">
                <span class="flag">🇲🇽</span> México
            </div>
            <div class="tab" onclick="showCountry('MLC')">
                <span class="flag">🇨🇱</span> Chile
            </div>
        </div>
"""

    # Generate content for each country
    for site_id, data in country_data.items():
        current = data['df_users'].iloc[0]
        current_amount = data['df_amount'].iloc[0]
        insights = data['insights']

        # Get MoM values (already calculated based on forecast)
        mom_value = insights['performance'].get('od_mom', '0%').replace('%', '')
        mom_class = 'negative' if float(mom_value) < 0 else 'positive'

        # vs Plan calculation for HTML
        site_plan = plan_data.get(site_id, {}) if plan_data else {}
        current_mes = datetime.now().strftime('%Y-%m')
        def calc_vsp(fcst, key):
            p = site_plan.get(key, {}).get(current_mes)
            if p is None or p == 0:
                return None
            return (fcst - p) / p * 100
        cf_vsp_html  = calc_vsp(float(current_amount['cf_forecast']),  'cf')
        de_vsp_html  = calc_vsp(float(current_amount['de_forecast']),  'de')
        od_vsp_html  = calc_vsp(float(current_amount['od_forecast']),  'total_od')

        def fmt_vsp_html(val):
            if val is None:
                return '<span style="color:#888">N/D</span>'
            color = '#44FF44' if val >= 0 else '#FF4444'
            sign  = '+' if val >= 0 else ''
            return f'<span style="color:{color};font-weight:bold">{sign}{val:.1f}%</span>'

        currency = data['currency_name']
        cur_sym  = data['df_amount'].iloc[0].name  # fallback
        # build vs plan table only if plan available
        vsp_section = ""
        if site_plan:
            import html as _html_mod
            cf_plan_mm  = site_plan.get('cf',       {}).get(current_mes, 0)  # USD × FX → MM LC
            de_plan_mm  = site_plan.get('de',       {}).get(current_mes, 0)
            od_plan_mm  = site_plan.get('total_od', {}).get(current_mes, 0)
            cf_fcst_mm  = float(current_amount['cf_forecast'])
            de_fcst_mm  = float(current_amount['de_forecast'])
            od_fcst_mm  = float(current_amount['od_forecast'])
            cur_s = SITES[site_id]['currency']

            # Plan LC nativo (fijo, sin FX) — base alternativa para el toggle
            _plc = (plan_data_lc_native or {}).get(site_id, {})
            cf_plan_lc = _plc.get('cf',       {}).get(current_mes, 0)
            de_plan_lc = _plc.get('de',       {}).get(current_mes, 0)
            od_plan_lc = _plc.get('total_od', {}).get(current_mes, 0)

            def _pv(fx_val, lc_val):
                """Plan amount cell. data-fx = USD×FX (default), data-lc = LC fijo."""
                return (f'<span class="pv-{site_id}" '
                        f'data-fx="{cur_s} {fx_val:,.1f} MM" '
                        f'data-lc="{cur_s} {lc_val:,.1f} MM">'
                        f'{cur_s} {fx_val:,.1f} MM</span>')

            def _pct(fx_pct, lc_pct):
                """% vs plan cell con dos modos. Embebe HTML formateado en data attrs."""
                fx_h = fmt_vsp_html(fx_pct)
                lc_h = fmt_vsp_html(lc_pct)
                return (f'<span class="pv-{site_id}" '
                        f'data-fx="{_html_mod.escape(fx_h, quote=True)}" '
                        f'data-lc="{_html_mod.escape(lc_h, quote=True)}">'
                        f'{fx_h}</span>')

            def _calc_vsp(fcst, plan_v):
                if plan_v is None or plan_v == 0:
                    return None
                return (fcst - plan_v) / plan_v * 100

            # vs plan (mes) — dos versiones para el toggle
            cf_vsp_lc = _calc_vsp(cf_fcst_mm, cf_plan_lc)
            de_vsp_lc = _calc_vsp(de_fcst_mm, de_plan_lc)
            od_vsp_lc = _calc_vsp(od_fcst_mm, od_plan_lc)

            # YoY: forecast vs same month last year (df row at index ~12)
            df_amt = data['df_amount']
            same_month_ly = df_amt[df_amt['mes'] == (datetime(int(current_mes[:4])-1, int(current_mes[5:7]), 1)).strftime('%Y-%m')]
            def _yoy(fcst, col):
                if same_month_ly.empty or float(same_month_ly.iloc[0][col]) == 0:
                    return None
                return (fcst - float(same_month_ly.iloc[0][col])) / float(same_month_ly.iloc[0][col]) * 100
            cf_yoy_html = _yoy(cf_fcst_mm, 'cuota_fija')
            de_yoy_html = _yoy(de_fcst_mm, 'dinero_express')
            od_yoy_html = _yoy(od_fcst_mm, 'total_od')

            # YTD calculation: closed months actual + current month forecast vs plan
            year_prefix = current_mes[:4]  # e.g. '2026'
            prev_year_prefix = str(int(year_prefix) - 1)  # e.g. '2025'
            cur_month_num = int(current_mes[5:7])  # month number for YTD cutoff
            ytd_cf_real = ytd_de_real = ytd_od_real = 0.0
            ytd_cf_plan = ytd_de_plan = ytd_od_plan = 0.0          # USD×FX
            ytd_cf_plan_lc = ytd_de_plan_lc = ytd_od_plan_lc = 0.0  # LC fijo
            ytd_cf_ly = ytd_de_ly = ytd_od_ly = 0.0  # same months last year (actual)
            for _, r in data['df_amount'].iterrows():
                m = r['mes']
                if m.startswith(year_prefix) and m <= current_mes:
                    if m == current_mes:
                        ytd_cf_real += float(r['cf_forecast']) if pd.notna(r['cf_forecast']) else 0.0
                        ytd_de_real += float(r['de_forecast']) if pd.notna(r['de_forecast']) else 0.0
                        ytd_od_real += float(r['od_forecast']) if pd.notna(r['od_forecast']) else 0.0
                    else:
                        ytd_cf_real += float(r['cuota_fija'])
                        ytd_de_real += float(r['dinero_express'])
                        ytd_od_real += float(r['total_od'])
                    ytd_cf_plan += site_plan.get('cf',       {}).get(m, 0)
                    ytd_de_plan += site_plan.get('de',       {}).get(m, 0)
                    ytd_od_plan += site_plan.get('total_od', {}).get(m, 0)
                    ytd_cf_plan_lc += _plc.get('cf',       {}).get(m, 0)
                    ytd_de_plan_lc += _plc.get('de',       {}).get(m, 0)
                    ytd_od_plan_lc += _plc.get('total_od', {}).get(m, 0)
                elif m.startswith(prev_year_prefix) and int(m[5:7]) <= cur_month_num:
                    # Same months last year → for YTD YoY
                    ytd_cf_ly += float(r['cuota_fija'])
                    ytd_de_ly += float(r['dinero_express'])
                    ytd_od_ly += float(r['total_od'])

            def calc_ytd_vsp(real, plan):
                if plan == 0:
                    return None
                return (real - plan) / plan * 100

            vsp_section = f"""
            <div style="margin:16px 0;padding:16px;background:#1a1a1a;border-radius:8px;border:1px solid #333;">
                <h4 style="color:#FFE600;margin:0 0 12px 0;font-size:0.95em;letter-spacing:1px;display:flex;align-items:center;gap:12px;">
                    📋 VS PLAN — {datetime.now().strftime('%B %Y').upper()}
                    <button onclick="togglePlanView('{site_id}')" class="plan-toggle-{site_id}" data-mode="fx"
                            style="padding:2px 10px;background:#333;color:#ccc;border:1px solid #555;border-radius:4px;font-size:0.78em;cursor:pointer;letter-spacing:0;font-weight:normal;">
                        Plan: USD×FX
                    </button>
                    <span style="color:#666;font-size:0.7em;font-weight:normal;letter-spacing:0;">(click para alternar a Plan LC fijo)</span>
                </h4>
                <table style="width:100%;border-collapse:collapse;font-size:0.8em;">
                    <thead>
                        <tr style="color:#888;border-bottom:1px solid #333;">
                            <th style="text-align:left;padding:6px 8px;">Producto</th>
                            <th style="text-align:right;padding:6px 8px;">Forecast</th>
                            <th style="text-align:right;padding:6px 8px;">Plan Mes</th>
                            <th style="text-align:right;padding:6px 8px;">vs Plan</th>
                            <th style="text-align:right;padding:6px 8px;">YoY</th>
                            <th style="text-align:right;padding:6px 8px;border-left:1px solid #333;">YTD Real</th>
                            <th style="text-align:right;padding:6px 8px;">Plan YTD</th>
                            <th style="text-align:right;padding:6px 8px;">vs Plan YTD</th>
                            <th style="text-align:right;padding:6px 8px;">YoY YTD</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr style="border-bottom:1px solid #222;">
                            <td style="padding:7px 8px;color:#ccc;">Largo Plazo (CF)</td>
                            <td style="text-align:right;padding:7px 8px;">{cur_s} {cf_fcst_mm:,.1f} MM</td>
                            <td style="text-align:right;padding:7px 8px;color:#888;">{_pv(cf_plan_mm, cf_plan_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{_pct(cf_vsp_html, cf_vsp_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{fmt_vsp_html(cf_yoy_html)}</td>
                            <td style="text-align:right;padding:7px 8px;border-left:1px solid #333;">{cur_s} {ytd_cf_real:,.1f} MM</td>
                            <td style="text-align:right;padding:7px 8px;color:#888;">{_pv(ytd_cf_plan, ytd_cf_plan_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{_pct(calc_ytd_vsp(ytd_cf_real, ytd_cf_plan), calc_ytd_vsp(ytd_cf_real, ytd_cf_plan_lc))}</td>
                            <td style="text-align:right;padding:7px 8px;">{fmt_vsp_html(calc_ytd_vsp(ytd_cf_real, ytd_cf_ly) if ytd_cf_ly > 0 else None)}</td>
                        </tr>
                        <tr style="border-bottom:1px solid #222;">
                            <td style="padding:7px 8px;color:#ccc;">Corto Plazo (DE)</td>
                            <td style="text-align:right;padding:7px 8px;">{cur_s} {de_fcst_mm:,.1f} MM</td>
                            <td style="text-align:right;padding:7px 8px;color:#888;">{_pv(de_plan_mm, de_plan_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{_pct(de_vsp_html, de_vsp_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{fmt_vsp_html(de_yoy_html)}</td>
                            <td style="text-align:right;padding:7px 8px;border-left:1px solid #333;">{cur_s} {ytd_de_real:,.1f} MM</td>
                            <td style="text-align:right;padding:7px 8px;color:#888;">{_pv(ytd_de_plan, ytd_de_plan_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{_pct(calc_ytd_vsp(ytd_de_real, ytd_de_plan), calc_ytd_vsp(ytd_de_real, ytd_de_plan_lc))}</td>
                            <td style="text-align:right;padding:7px 8px;">{fmt_vsp_html(calc_ytd_vsp(ytd_de_real, ytd_de_ly) if ytd_de_ly > 0 else None)}</td>
                        </tr>
                        <tr>
                            <td style="padding:7px 8px;color:#FFE600;font-weight:bold;">Total OD</td>
                            <td style="text-align:right;padding:7px 8px;font-weight:bold;">{cur_s} {od_fcst_mm:,.1f} MM</td>
                            <td style="text-align:right;padding:7px 8px;color:#888;">{_pv(od_plan_mm, od_plan_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{_pct(od_vsp_html, od_vsp_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{fmt_vsp_html(od_yoy_html)}</td>
                            <td style="text-align:right;padding:7px 8px;border-left:1px solid #333;font-weight:bold;">{cur_s} {ytd_od_real:,.1f} MM</td>
                            <td style="text-align:right;padding:7px 8px;color:#888;">{_pv(ytd_od_plan, ytd_od_plan_lc)}</td>
                            <td style="text-align:right;padding:7px 8px;">{_pct(calc_ytd_vsp(ytd_od_real, ytd_od_plan), calc_ytd_vsp(ytd_od_real, ytd_od_plan_lc))}</td>
                            <td style="text-align:right;padding:7px 8px;font-weight:bold;">{fmt_vsp_html(calc_ytd_vsp(ytd_od_real, ytd_od_ly) if ytd_od_ly > 0 else None)}</td>
                        </tr>
                    </tbody>
                </table>
            </div>"""

        # Portfolio summary cards
        ptf_curr = data.get('portfolio_current')
        def _safe_pct(v):
            try:
                f = float(v)
                return None if f != f else f
            except (TypeError, ValueError):
                return None
        if ptf_curr is not None:
            ptf_val = _safe_pct(ptf_curr.get('portfolio_total_mm')) or 0.0
            ptf_mom = _safe_pct(ptf_curr.get('portfolio_mom'))
            ptf_yoy = _safe_pct(ptf_curr.get('portfolio_yoy'))
            cur_s_ptf = SITES[site_id]['currency']
            ptf_mom_cls = 'negative' if ptf_mom is not None and ptf_mom < 0 else 'positive'
            ptf_yoy_cls = 'negative' if ptf_yoy is not None and ptf_yoy < 0 else 'positive'
            ptf_mom_str = f'{ptf_mom:+.1f}%' if ptf_mom is not None else 'N/D'
            ptf_yoy_str = f'{ptf_yoy:+.1f}%' if ptf_yoy is not None else 'N/D'
            portfolio_cards_html = (
                f'<div style="margin-top:16px" class="metrics-grid">'
                f'<div class="metric-card highlight"><div class="label">Portfolio EOP</div>'
                f'<div class="value">{cur_s_ptf} {ptf_val:,.1f} MM</div></div>'
                f'<div class="metric-card"><div class="label">Portfolio MoM</div>'
                f'<div class="value change {ptf_mom_cls}">{ptf_mom_str}</div></div>'
                f'<div class="metric-card"><div class="label">Portfolio YoY</div>'
                f'<div class="value change {ptf_yoy_cls}">{ptf_yoy_str}</div></div>'
                f'</div>'
            )
        else:
            portfolio_cards_html = ''

        html += f"""
        <div id="{site_id}" class="tab-content {'active' if site_id == 'MLB' else ''}">
            <div class="metrics-grid">
                <div class="metric-card highlight">
                    <div class="label">Forecast Usuarios</div>
                    <div class="value">{insights['performance'].get('od_forecast_users', 'N/A')}</div>
                </div>
                <div class="metric-card highlight">
                    <div class="label">Forecast Monto</div>
                    <div class="value">{insights['performance'].get('od_forecast_amount', 'N/A')}</div>
                </div>
                <div class="metric-card">
                    <div class="label">Variación MoM (vs Forecast)</div>
                    <div class="value change {mom_class}">{insights['performance'].get('od_mom', 'N/A')}</div>
                </div>
                <div class="metric-card">
                    <div class="label">% OD/BAU (Usuarios)</div>
                    <div class="value">{current['pct_od_bau']:.1f}%</div>
                </div>
                <div class="metric-card">
                    <div class="label">% OD/BAU (Monto)</div>
                    <div class="value">{current_amount['pct_od_bau']:.1f}%</div>
                </div>
            </div>
            {portfolio_cards_html}
            {vsp_section}
"""

        # Business Insights (tables: ticket distribution + seller mix)
        business_insights = insights.get('business_insights', [])
        if business_insights:
            html += '<div style="margin:16px 0;padding:16px;background:#111;border-radius:8px;border-left:4px solid #FFD700;">'
            html += '<h4 style="color:#FFD700;margin:0 0 12px 0;font-size:0.95em;letter-spacing:1px;">📊 ANÁLISIS DE NEGOCIO</h4>'
            for insight in business_insights:
                html += f'<div style="margin:10px 0;font-size:0.88em;color:#e0e0e0;">{insight}</div>'
            html += '</div>'

        # Analyst Agent Insights (AI-generated narrative insights + extended anomalies)
        analyst_insights = insights.get('analyst_insights', [])
        extended_anomalies = insights.get('extended_anomalies', [])
        if analyst_insights or extended_anomalies:
            html += '<div style="margin:16px 0;padding:16px;background:#0d0d00;border-radius:8px;border-left:4px solid #FFD700;border:1px solid #333;">'
            html += '<h4 style="color:#FFD700;margin:0 0 12px 0;font-size:0.95em;letter-spacing:1px;">🤖 ANALISTA IA — Hallazgos del día</h4>'
            for insight in analyst_insights:
                html += f'<p style="margin:6px 0;font-size:0.9em;color:#e8e8d0;">• {insight}</p>'
            if extended_anomalies:
                html += '<div style="margin-top:12px;padding-top:10px;border-top:1px solid #333;">'
                html += f'<p style="margin:4px 0;font-size:0.85em;color:#FFD700;font-weight:bold;">🔍 Cambios en segmentos extendidos (±5pp vs mes anterior)</p>'
                html += '<ul style="margin:6px 0;padding-left:18px;font-size:0.85em;color:#e0e0c0;">'
                for anomaly in extended_anomalies:
                    html += f'<li style="margin-bottom:4px;">{anomaly}</li>'
                html += '</ul></div>'
            html += '</div>'

        # Alerts
        if insights['alerts']:
            html += '<div class="alerts"><h4>⚠️ Alertas</h4>'
            for alert in insights['alerts']:
                html += f'<p>• {alert}</p>'
            html += '</div>'

        # Opportunities
        if insights['opportunities']:
            html += '<div class="opportunities"><h4>✅ Oportunidades</h4>'
            for opp in insights['opportunities']:
                html += f'<p>• {opp}</p>'
            html += '</div>'

        # Charts
        html += f"""
            <div class="charts-grid">
                <div class="chart-container">
                    <h3>📈 Tendencia Usuarios (6 meses)</h3>
                    <div class="chart-wrapper">
                        <canvas id="chart{site_id}Usuarios"></canvas>
                    </div>
                </div>
                <div class="chart-container">
                    <h3>💰 Tendencia Monto (6 meses)</h3>
                    <div class="chart-wrapper">
                        <canvas id="chart{site_id}Monto"></canvas>
                    </div>
                </div>
            </div>

            <div class="charts-grid">
                <div class="chart-container">
                    <h3>📊 Comparación por Producto - Monto ({data['currency_name']})</h3>
                    <div class="chart-wrapper">
                        <canvas id="chart{site_id}Productos"></canvas>
                    </div>
                </div>
                <div class="chart-container">
                    <h3>📉 Variación MoM por Producto (vs Forecast)</h3>
                    <div class="chart-wrapper">
                        <canvas id="chart{site_id}MoM"></canvas>
                    </div>
                </div>
            </div>
"""

        # Share OD/Total chart
        html += f"""
            <div class="charts-grid">
                <div class="chart-container">
                    <h3>📊 Share OD / Total (Usuarios y Monto)</h3>
                    <div class="chart-wrapper">
                        <canvas id="chart{site_id}Share"></canvas>
                    </div>
                </div>
            </div>
"""

        # Portfolio chart container
        if data.get('portfolio_current') is not None:
            html += f"""
            <div class="charts-grid">
                <div class="chart-container">
                    <h3>🏦 Portfolio EOP por Producto ({data['currency_name']})</h3>
                    <div class="chart-wrapper">
                        <canvas id="chart{site_id}Portfolio"></canvas>
                    </div>
                </div>
            </div>
"""

        # Segment distribution charts
        seg = data['seg_charts']
        if seg:
            seg_html = '<div style="margin:20px 0;">'
            seg_html += '<h3 style="color:#FFD700;margin-bottom:14px;font-size:0.95em;letter-spacing:1px;">📐 DISTRIBUCIÓN POR SEGMENTOS EXTENDIDOS</h3>'
            seg_html += '<div class="charts-grid">'
            _sw = 'style="height:160px"'
            if 'A_person_type' in seg:
                seg_html += f'<div class="chart-container"><h3>👤 Tipo de Persona (% monto)</h3><div class="chart-wrapper" {_sw}><canvas id="chart{site_id}SegPersonType"></canvas></div></div>'
            if 'A_monthly_tpv_lc' in seg:
                seg_html += f'<div class="chart-container"><h3>💰 TPV Mensual LC (% monto)</h3><div class="chart-wrapper" {_sw}><canvas id="chart{site_id}SegTpvLc"></canvas></div></div>'
            seg_html += '</div>'
            if 'A_external_tpv' in seg or ('A_bureau_range' in seg and site_id == 'MLB'):
                seg_html += '<div class="charts-grid">'
                if 'A_external_tpv' in seg:
                    seg_html += f'<div class="chart-container"><h3>🌐 TPV Externo (% monto)</h3><div class="chart-wrapper" {_sw}><canvas id="chart{site_id}SegExtTpv"></canvas></div></div>'
                if 'A_bureau_range' in seg and site_id == 'MLB':
                    seg_html += f'<div class="chart-container"><h3>📊 Bureau Range / Risk Rating (% monto)</h3><div class="chart-wrapper" {_sw}><canvas id="chart{site_id}SegBureau"></canvas></div></div>'
                seg_html += '</div>'
            if 'A_tpv_total' in seg:
                seg_html += '<div class="charts-grid">'
                seg_html += f'<div class="chart-container"><h3>📦 TPV Total LC + Externo (% monto)</h3><div class="chart-wrapper" {_sw}><canvas id="chart{site_id}SegTpvTotal"></canvas></div></div>'
                seg_html += '</div>'
            seg_html += '</div>'
            html += seg_html

        # Tables
        _lc_toggle_btn = (
            f'<button onclick="togglePlanView(\'{site_id}\')" class="plan-toggle-{site_id}" data-mode="fx"'
            f' style="padding:2px 10px;background:#333;color:#ccc;border:1px solid #555;'
            f'border-radius:4px;font-size:0.75em;cursor:pointer;margin-left:10px;'
            f'vertical-align:middle;font-weight:normal;">Plan: USD×FX</button>'
        ) if plan_data else ''
        html += f"""
            <div class="table-section">
                <h3>📋 Detalle Mensual - Monto en Millones ({data['currency_name']}) {_lc_toggle_btn}</h3>
                {generate_table_html(data['df_amount'].head(6), is_current_month=True, metric_type='amount', plan_data=plan_data, site_id=site_id, plan_data_lc=plan_data_lc_native)}
            </div>

            <div class="table-section">
                <h3>📋 Detalle Mensual - Usuarios</h3>
                {generate_table_html(data['df_users'].head(6), is_current_month=True, metric_type='users')}
            </div>
        </div>
"""

    html += """
    </div>

    <script>
        function showCountry(countryId) {
            document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
            document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
            document.getElementById(countryId).classList.add('active');
            event.target.closest('.tab').classList.add('active');
        }

        function togglePlanView(siteId) {
            var btns = document.querySelectorAll('.plan-toggle-' + siteId);
            var cur  = btns[0] ? btns[0].getAttribute('data-mode') : 'fx';
            var next = cur === 'fx' ? 'lc' : 'fx';
            btns.forEach(function(b) {
                b.setAttribute('data-mode', next);
                b.textContent = next === 'fx' ? 'Plan: USD×FX' : 'Plan: LC fijo';
            });
            document.querySelectorAll('.pv-' + siteId).forEach(function(el) {
                el.innerHTML = el.getAttribute('data-' + next);
            });
        }

        const colors = {
            primary: '#FFE600',
            cf: '#00a650',
            de: '#3483fa',
            ls: '#ff6600'
        };

        Chart.defaults.color = '#fff';
        Chart.defaults.borderColor = '#333';
"""

    # Generate charts for each country
    for site_id, data in country_data.items():
        current = data['df_amount'].iloc[0]
        prev = data['df_amount'].iloc[1] if len(data['df_amount']) > 1 else None

        # Calculate MoM for each product (based on forecast)
        if prev is not None:
            cf_mom = ((current['cf_forecast'] - prev['cuota_fija']) / prev['cuota_fija'] * 100) if prev['cuota_fija'] > 0 else 0
            de_mom = ((current['de_forecast'] - prev['dinero_express']) / prev['dinero_express'] * 100) if prev['dinero_express'] > 0 else 0
            od_mom = ((current['od_forecast'] - prev['total_od']) / prev['total_od'] * 100) if prev['total_od'] > 0 else 0
        else:
            cf_mom = de_mom = od_mom = 0

        html += f"""
        // {data['name']} - Usuarios por producto
        new Chart(document.getElementById('chart{site_id}Usuarios'), {{
            type: 'line',
            data: {{
                labels: {data['chart_labels']},
                datasets: [{{
                    label: 'Cuota Fija',
                    data: {data['chart_cf_users']},
                    borderColor: colors.cf,
                    backgroundColor: 'rgba(0,166,80,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }}, {{
                    label: 'Dinero Express',
                    data: {data['chart_de_users']},
                    borderColor: colors.de,
                    backgroundColor: 'rgba(52,131,250,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }}, {{
                    label: 'Línea Seller',
                    data: {data['chart_ls_users']},
                    borderColor: colors.ls,
                    backgroundColor: 'rgba(255,102,0,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }}, {{
                    label: 'Fcst CF',
                    data: {json.dumps(data['chart_forecast_cf_u'])},
                    borderColor: colors.cf,
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.3,
                    fill: false,
                    pointRadius: 5,
                    pointBackgroundColor: colors.cf
                }}, {{
                    label: 'Fcst DE',
                    data: {json.dumps(data['chart_forecast_de_u'])},
                    borderColor: colors.de,
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.3,
                    fill: false,
                    pointRadius: 5,
                    pointBackgroundColor: colors.de
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: true, labels: {{ color: '#fff', boxWidth: 12 }} }} }},
                scales: {{
                    y: {{ ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }},
                    x: {{ ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }}
                }}
            }}
        }});

        // {data['name']} - Monto por producto
        new Chart(document.getElementById('chart{site_id}Monto'), {{
            type: 'line',
            data: {{
                labels: {data['chart_labels']},
                datasets: [{{
                    label: 'Cuota Fija',
                    data: {data['chart_cf']},
                    borderColor: colors.cf,
                    backgroundColor: 'rgba(0,166,80,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }}, {{
                    label: 'Dinero Express',
                    data: {data['chart_de']},
                    borderColor: colors.de,
                    backgroundColor: 'rgba(52,131,250,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }}, {{
                    label: 'Línea Seller',
                    data: {data['chart_ls']},
                    borderColor: colors.ls,
                    backgroundColor: 'rgba(255,102,0,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false
                }}, {{
                    label: 'Fcst CF',
                    data: {json.dumps(data['chart_forecast_cf'])},
                    borderColor: colors.cf,
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.3,
                    fill: false,
                    pointRadius: 5,
                    pointBackgroundColor: colors.cf
                }}, {{
                    label: 'Fcst DE',
                    data: {json.dumps(data['chart_forecast_de'])},
                    borderColor: colors.de,
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.3,
                    fill: false,
                    pointRadius: 5,
                    pointBackgroundColor: colors.de
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: true, labels: {{ color: '#fff', boxWidth: 12 }} }} }},
                scales: {{
                    y: {{ ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }},
                    x: {{ ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }}
                }}
            }}
        }});

        // {data['name']} - Productos
        new Chart(document.getElementById('chart{site_id}Productos'), {{
            type: 'bar',
            data: {{
                labels: ['Cuota Fija', 'Dinero Express', 'Línea Seller'],
                datasets: [{{
                    label: 'Monto (MM)',
                    data: [{current['cf_forecast']:.1f}, {current['de_forecast']:.1f}, {current['linea_seller']:.1f}],
                    backgroundColor: [colors.cf, colors.de, colors.ls]
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{ ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }},
                    x: {{ ticks: {{ color: '#fff' }}, grid: {{ display: false }} }}
                }}
            }}
        }});

        // {data['name']} - MoM (basado en Forecast)
        new Chart(document.getElementById('chart{site_id}MoM'), {{
            type: 'bar',
            data: {{
                labels: ['Cuota Fija', 'Dinero Express', 'Total OD'],
                datasets: [{{
                    label: 'MoM %',
                    data: [{cf_mom:.1f}, {de_mom:.1f}, {od_mom:.1f}],
                    backgroundColor: function(context) {{
                        return context.parsed.y < 0 ? '#ff4444' : '#44ff44';
                    }}
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{
                        ticks: {{
                            color: '#fff',
                            callback: value => value + '%'
                        }},
                        grid: {{ color: '#333' }}
                    }},
                    x: {{ ticks: {{ color: '#fff' }}, grid: {{ display: false }} }}
                }}
            }}
        }});

        // {data['name']} - Share OD/Total (Usuarios y Monto)
        new Chart(document.getElementById('chart{site_id}Share'), {{
            type: 'line',
            data: {{
                labels: {data['chart_labels']},
                datasets: [{{
                    label: 'Share Usuarios (%)',
                    data: {json.dumps(data['chart_share_users'])},
                    borderColor: '#FFE600',
                    backgroundColor: 'rgba(255,230,0,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false,
                    pointRadius: 4,
                    pointBackgroundColor: '#FFE600'
                }}, {{
                    label: 'Share Monto (%)',
                    data: {json.dumps(data['chart_share_amount'])},
                    borderColor: '#ff6600',
                    backgroundColor: 'rgba(255,102,0,0.08)',
                    borderWidth: 2,
                    tension: 0.3,
                    fill: false,
                    pointRadius: 4,
                    pointBackgroundColor: '#ff6600'
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: true, labels: {{ color: '#fff', boxWidth: 12 }} }} }},
                scales: {{
                    y: {{
                        ticks: {{
                            color: '#fff',
                            callback: value => value.toFixed(1) + '%'
                        }},
                        grid: {{ color: '#333' }},
                        title: {{ display: true, text: 'Share OD / Total (%)', color: '#aaa' }}
                    }},
                    x: {{ ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }}
                }}
            }}
        }});
"""

        # Portfolio chart JS
        if data.get('chart_portfolio_labels'):
            html += f"""
        // {data['name']} - Portfolio EOP por producto
        new Chart(document.getElementById('chart{site_id}Portfolio'), {{
            type: 'bar',
            data: {{
                labels: {json.dumps(data['chart_portfolio_labels'])},
                datasets: [{{
                    label: 'Largo Plazo (CF+LS)',
                    data: {json.dumps(data['chart_portfolio_lp'])},
                    backgroundColor: 'rgba(0,166,80,0.85)',
                    stack: 'portfolio'
                }}, {{
                    label: 'Corto Plazo (DE)',
                    data: {json.dumps(data['chart_portfolio_cp'])},
                    backgroundColor: 'rgba(52,131,250,0.85)',
                    stack: 'portfolio'
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: true, labels: {{ color: '#fff', boxWidth: 12 }} }} }},
                scales: {{
                    x: {{ stacked: true, ticks: {{ color: '#fff' }}, grid: {{ display: false }} }},
                    y: {{ stacked: true, ticks: {{ color: '#fff' }}, grid: {{ color: '#333' }} }}
                }}
            }}
        }});
"""

        # Segment distribution chart JS
        seg = data['seg_charts']
        SEG_COLORS = ['#3483fa','#00a650','#ff6600','#e040fb','#ffb300','#00bcd4','#f44336','#8bc34a']
        seg_dim_cfg = [
            ('A_person_type',    f'chart{site_id}SegPersonType'),
            ('A_monthly_tpv_lc', f'chart{site_id}SegTpvLc'),
            ('A_external_tpv',   f'chart{site_id}SegExtTpv'),
            ('A_tpv_total',      f'chart{site_id}SegTpvTotal'),
        ]
        if site_id == 'MLB':
            seg_dim_cfg.append(('A_bureau_range', f'chart{site_id}SegBureau'))

        for dim_key, canvas_id in seg_dim_cfg:
            if dim_key not in seg:
                continue
            s = seg[dim_key]
            labels_js  = json.dumps(s['labels'])
            pct_js     = json.dumps(s['monto_pct'])
            delta_js   = json.dumps(s['delta_pp'])
            colors_js  = json.dumps([SEG_COLORS[i % len(SEG_COLORS)] for i in range(len(s['labels']))])
            html += f"""
        (function() {{
            const _deltas_{canvas_id} = {delta_js};
            const _deltaPlugin_{canvas_id} = {{
                id: 'deltaLabels',
                afterDatasetsDraw(chart) {{
                    const {{ctx, scales: {{x, y}}}} = chart;
                    const meta = chart.getDatasetMeta(0);
                    ctx.save();
                    meta.data.forEach((bar, i) => {{
                        const d = _deltas_{canvas_id}[i];
                        if (d === null || d === undefined) return;
                        const sign = d > 0 ? '+' : '';
                        ctx.fillStyle = d > 0 ? '#44ff44' : d < 0 ? '#ff6666' : '#aaaaaa';
                        ctx.font = 'bold 10px sans-serif';
                        ctx.textAlign = 'center';
                        ctx.fillText(sign + d.toFixed(1) + 'pp', bar.x, bar.y - 4);
                    }});
                    ctx.restore();
                }}
            }};
            new Chart(document.getElementById('{canvas_id}'), {{
                type: 'bar',
                data: {{
                    labels: {labels_js},
                    datasets: [{{
                        label: '% monto',
                        data: {pct_js},
                        backgroundColor: {colors_js}
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    layout: {{ padding: {{ top: 18 }} }},
                    plugins: {{
                        legend: {{ display: false }},
                        tooltip: {{ callbacks: {{ label: ctx => ctx.parsed.y.toFixed(1) + '%' }} }}
                    }},
                    scales: {{
                        y: {{
                            ticks: {{ color: '#fff', callback: v => v + '%' }},
                            grid: {{ color: '#333' }}
                        }},
                        x: {{ ticks: {{ color: '#fff', font: {{ size: 10 }} }}, grid: {{ display: false }} }}
                    }}
                }},
                plugins: [_deltaPlugin_{canvas_id}]
            }});
        }})();
"""

    html += """
    </script>
</body>
</html>
"""

    return html

def generate_table_html(df, is_current_month=False, metric_type='users', plan_data=None, site_id=None, plan_data_lc=None):
    """Generate HTML table from dataframe"""
    import html as _html_tbl
    suffix = '' if metric_type == 'users' else ' MM'
    show_plan = (metric_type == 'amount' and plan_data is not None and site_id is not None)
    site_plan = plan_data.get(site_id, {}) if show_plan else {}
    site_plan_lc = (plan_data_lc or {}).get(site_id, {}) if (plan_data_lc and site_id) else {}
    show_lc = show_plan and bool(site_plan_lc)

    def vsp_cell(actual_or_fcst, plan_val, plan_val_lc=None):
        if plan_val is None or plan_val == 0:
            return '<td>-</td>'
        vsp = (actual_or_fcst - plan_val) / plan_val * 100
        css = 'positive' if vsp >= 0 else 'negative'
        sign = '+' if vsp >= 0 else ''
        fx_inner = f'<span class="{css}">{sign}{vsp:.1f}%</span>'
        if show_lc and plan_val_lc is not None and plan_val_lc != 0:
            vsp_lc = (actual_or_fcst - plan_val_lc) / plan_val_lc * 100
            css_lc = 'positive' if vsp_lc >= 0 else 'negative'
            sign_lc = '+' if vsp_lc >= 0 else ''
            lc_inner = f'<span class="{css_lc}">{sign_lc}{vsp_lc:.1f}%</span>'
            return (f'<td><span class="pv-{site_id}" '
                    f'data-fx="{_html_tbl.escape(fx_inner, quote=True)}" '
                    f'data-lc="{_html_tbl.escape(lc_inner, quote=True)}">'
                    f'{fx_inner}</span></td>')
        return f'<td>{fx_inner}</td>'

    # Color palette per group (bg for header cells)
    _cf   = 'style="background:#1e3a5f;color:#fff;border-left:3px solid #0d1f3c;"'
    _cf_f = 'style="background:#1a6fa8;color:#fff;"'
    _cf_p = 'style="background:#c8860a;color:#fff;"'
    _de   = 'style="background:#1a4d2e;color:#fff;border-left:3px solid #0a2e18;"'
    _de_f = 'style="background:#1e8a50;color:#fff;"'
    _de_p = 'style="background:#c8860a;color:#fff;"'
    _ls   = 'style="background:#5b2d8e;color:#fff;border-left:3px solid #3a1a5c;"'
    _lp   = 'style="background:#3d3d8f;color:#fff;border-left:3px solid #252565;"'
    _od   = 'style="background:#7a3800;color:#fff;border-left:3px solid #4a2000;"'
    _od_f = 'style="background:#d4700a;color:#fff;"'
    _od_p = 'style="background:#c8860a;color:#fff;"'
    _bau  = 'style="background:#3a3a3a;color:#fff;border-left:3px solid #1a1a1a;"'
    _bau2 = 'style="background:#555;color:#fff;"'
    # Unified MoM/YoY color across all products
    _mom  = 'style="background:#2d3748;color:#94a3b8;"'

    # Column spans per group (vary with show_plan)
    cf_span = 5 if show_plan else 4
    de_span = 5 if show_plan else 4
    od_span = 5 if show_plan else 4

    # Group header styles (darker, centered)
    _g = lambda bg, bl, c='#fff': f'style="background:{bg};color:{c};text-align:center;border-left:3px solid {bl};font-size:11px;letter-spacing:.5px;padding:4px 6px;"'

    html = '<table><thead>'
    # Row 1: product group labels
    html += '<tr>'
    html += f'<th rowspan="2" class="month" style="vertical-align:middle;background:#111;color:#94a3b8;">Mes</th>'
    html += f'<th colspan="{cf_span}" {_g("#0d1f3c","#0d1f3c","#93bbde")}>CF</th>'
    html += f'<th colspan="{de_span}" {_g("#0a2e18","#0a2e18","#86c99a")}>DE</th>'
    html += f'<th {_g("#3a1a5c","#3a1a5c","#d4b3f5")}>LS</th>'
    html += f'<th {_g("#252565","#252565","#b3b3f5")}>LP</th>'
    html += f'<th colspan="{od_span}" {_g("#4a2000","#4a2000","#f5c070")}>Total OD</th>'
    html += f'<th colspan="2" {_g("#1a1a1a","#1a1a1a","#aaa")}>BAU</th>'
    html += '</tr>'
    # Row 2: column detail labels
    html += '<tr>'
    html += f'<th {_cf}>{suffix.strip() or "Usuarios"}</th><th {_mom}>MoM</th><th {_mom}>YoY</th><th {_cf_f}>Fcst</th>'
    if show_plan:
        html += f'<th {_cf_p}>vs Plan</th>'
    html += f'<th {_de}>{suffix.strip() or "Usuarios"}</th><th {_mom}>MoM</th><th {_mom}>YoY</th><th {_de_f}>Fcst</th>'
    if show_plan:
        html += f'<th {_de_p}>vs Plan</th>'
    html += f'<th {_ls}>{suffix.strip() or "Usuarios"}</th>'
    html += f'<th {_lp}>{suffix.strip() or "Usuarios"}</th>'
    html += f'<th {_od}>{suffix.strip() or "Usuarios"}</th><th {_mom}>MoM</th><th {_mom}>YoY</th><th {_od_f}>Fcst</th>'
    if show_plan:
        html += f'<th {_od_p}>vs Plan</th>'
    html += f'<th {_bau}>{suffix.strip() or "Usuarios"}</th><th {_bau2}>% OD/BAU</th>'
    html += '</tr></thead><tbody>'

    for idx, row in df.iterrows():
        row_class = 'current-month' if idx == 0 and is_current_month else ''
        html += f'<tr class="{row_class}">'
        html += f'<td class="month">{fmt_mes(row["mes"])}</td>'

        is_curr_row = (idx == 0 and is_current_month)
        row_mes_key = row['mes']  # 'YYYY-MM' format matches plan keys

        def pct_cell(val):
            if not pd.notna(val):
                return '<td>-</td>'
            css = 'positive' if float(val) > 0 else 'negative'
            return f'<td class="{css}">{float(val):.1f}%</td>'

        # Cuota Fija
        html += f'<td>{row["cuota_fija"]:,.0f}</td>'
        html += pct_cell(row["cf_mom"])
        html += pct_cell(row["cf_yoy"])
        html += f'<td><strong>{row["cf_forecast"]:,.0f}</strong></td>' if pd.notna(row["cf_forecast"]) else '<td>-</td>'
        if show_plan:
            cf_plan = site_plan.get('cf', {}).get(row_mes_key)
            cf_plan_lc_val = site_plan_lc.get('cf', {}).get(row_mes_key) if site_plan_lc else None
            cf_val = float(row['cf_forecast']) if (is_curr_row and pd.notna(row['cf_forecast'])) else float(row['cuota_fija'])
            html += vsp_cell(cf_val, cf_plan, cf_plan_lc_val)

        # Dinero Express
        html += f'<td>{row["dinero_express"]:,.0f}</td>'
        html += pct_cell(row["de_mom"])
        html += pct_cell(row["de_yoy"])
        html += f'<td><strong>{row["de_forecast"]:,.0f}</strong></td>' if pd.notna(row["de_forecast"]) else '<td>-</td>'
        if show_plan:
            de_plan = site_plan.get('de', {}).get(row_mes_key)
            de_plan_lc_val = site_plan_lc.get('de', {}).get(row_mes_key) if site_plan_lc else None
            de_val = float(row['de_forecast']) if (is_curr_row and pd.notna(row['de_forecast'])) else float(row['dinero_express'])
            html += vsp_cell(de_val, de_plan, de_plan_lc_val)

        # Línea Seller
        html += f'<td>{row["linea_seller"]:,.0f}</td>'

        # Largo Plazo (Cuota Fija + Línea Seller)
        html += f'<td>{row["largo_plazo"]:,.0f}</td>'

        # Total OD
        html += f'<td>{row["total_od"]:,.0f}</td>'
        html += pct_cell(row["od_mom"])
        html += pct_cell(row["od_yoy"])
        html += f'<td><strong>{row["od_forecast"]:,.0f}</strong></td>' if pd.notna(row["od_forecast"]) else '<td>-</td>'
        if show_plan:
            od_plan = site_plan.get('total_od', {}).get(row_mes_key)
            od_plan_lc_val = site_plan_lc.get('total_od', {}).get(row_mes_key) if site_plan_lc else None
            od_val = float(row['od_forecast']) if (is_curr_row and pd.notna(row['od_forecast'])) else float(row['total_od'])
            html += vsp_cell(od_val, od_plan, od_plan_lc_val)

        # BAU
        html += f'<td>{row["bau"]:,.0f}</td>'
        html += f'<td>{row["pct_od_bau"]:.1f}%</td>'

        html += '</tr>'

    html += '</tbody></table>'
    return html

def send_email(html_content):
    """Send email via SMTP (Gmail or SendGrid)"""
    msg = MIMEMultipart('alternative')
    msg['Subject'] = f"📊 Open Data Sellers Reporting - {datetime.now().strftime('%d/%m/%Y')}"
    msg['From'] = os.environ.get('EMAIL_FROM', 'nazareno.rapisardi@mercadolibre.com')
    msg['To'] = EMAIL_TO

    html_part = MIMEText(html_content, 'html')
    msg.attach(html_part)

    # Try SendGrid first (recommended for production)
    sendgrid_api_key = os.environ.get('SENDGRID_API_KEY')
    if sendgrid_api_key:
        try:
            import sendgrid
            from sendgrid.helpers.mail import Mail, Email, To, Content

            sg = sendgrid.SendGridAPIClient(api_key=sendgrid_api_key)
            from_email = Email(msg['From'])
            to_email = To(msg['To'])
            subject = msg['Subject']
            content = Content("text/html", html_content)
            mail = Mail(from_email, to_email, subject, content)

            response = sg.client.mail.send.post(request_body=mail.get())
            print(f"[OK] Email sent via SendGrid - Status: {response.status_code}")
            return
        except Exception as e:
            print(f"[WARN] SendGrid failed: {e}, trying Gmail SMTP...")

    # Fallback to Gmail SMTP
    gmail_password = os.environ.get('GMAIL_APP_PASSWORD')
    gmail_user = os.environ.get('GMAIL_USER', EMAIL_TO)

    if gmail_password:
        try:
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(gmail_user, gmail_password)
            server.send_message(msg)
            server.quit()
            print(f"[OK] Email sent via Gmail SMTP to: {EMAIL_TO}")
            return
        except Exception as e:
            print(f"[WARN] Gmail SMTP failed: {e}")
            raise

    # If no credentials configured, just log
    print(f"[WARN] No email credentials configured. Would send to: {EMAIL_TO}")
    print(f"[INFO] Set SENDGRID_API_KEY or GMAIL_APP_PASSWORD environment variable")

def upload_html_to_drive(html_content):
    """Upload HTML report to Google Drive and return shareable link"""
    try:
        import google.auth
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaInMemoryUpload

        DRIVE_FOLDER_ID = os.environ.get('DRIVE_FOLDER_ID')  # optional: upload to specific folder

        creds, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/drive.file'])
        service = build('drive', 'v3', credentials=creds)

        filename = f"OD_Sellers_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        file_metadata = {'name': filename}
        if DRIVE_FOLDER_ID:
            file_metadata['parents'] = [DRIVE_FOLDER_ID]

        media = MediaInMemoryUpload(html_content.encode('utf-8'), mimetype='text/html')
        file = service.files().create(body=file_metadata, media_body=media, fields='id,webViewLink').execute()
        file_id = file.get('id')

        # Set permission: anyone at mercadolibre.com can view
        service.permissions().create(
            fileId=file_id,
            body={'type': 'domain', 'role': 'reader', 'domain': 'mercadolibre.com'},
        ).execute()

        link = file.get('webViewLink')
        print(f"[OK] HTML uploaded to Google Drive: {link}")
        return link

    except Exception as e:
        print(f"[WARN] Failed to upload HTML to Google Drive: {e}")
        return None


def cleanup_old_reports(max_age_hours=48):
    """Delete od_report_*.html files older than max_age_hours"""
    import glob as _glob
    cutoff = datetime.now().timestamp() - max_age_hours * 3600
    deleted = 0
    for path in _glob.glob("od_report_*.html") + _glob.glob("od_report_*.png"):
        if os.path.getmtime(path) < cutoff:
            os.remove(path)
            deleted += 1
    if deleted:
        print(f"[INFO] Cleaned up {deleted} report file(s) older than {max_age_hours}h")

def upload_to_grid(html_content):
    """Upload HTML to GRID (grid.adminml.com) — permanent link, VPN-auth, no tokens needed.
    Updates the existing OD Daily Report document (same doc_id → same URL forever).
    """
    import json as _json

    GRID_DOC_ID  = "01KN00VWYR1MH0A4DHPY30JH7N"
    GRID_URL     = f"https://grid.adminml.com/d/{GRID_DOC_ID}/view"
    GRID_ENDPOINT = "https://grid.melioffice.com/api/v1/engine/run"

    config = {
        "doc_id": GRID_DOC_ID,
        "title":  "OD Daily Report",
    }

    try:
        resp = requests.post(
            GRID_ENDPOINT,
            files={"file": ("latest_report.html", html_content.encode("utf-8"), "text/html")},
            data={"config": _json.dumps(config)},
            timeout=60,
        )
        body = resp.json()
        if body.get("ok"):
            print(f"[OK] HTML uploaded to GRID: {GRID_URL}")
            return GRID_URL
        else:
            steps = body.get("steps", [])
            print(f"[WARN] GRID upload failed: {steps}")
            return None
    except Exception as e:
        print(f"[WARN] GRID upload failed: {e}")
        return None

def upload_html_to_gcs(html_content):
    """Save HTML locally and upload to GCS"""
    # Clean up old report files before saving new one
    cleanup_old_reports(max_age_hours=48)

    # Always save locally
    filename = f"od_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"[INFO] HTML saved locally: {filename}")

    latest_filename = "latest_report.html"
    with open(latest_filename, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"[INFO] Latest report saved: {latest_filename}")

    # Upload to GCS (public bucket)
    blob_name = "nrapisardi/od-daily-report/latest_report.html"
    gcs_url = f"https://storage.googleapis.com/{GCS_BUCKET_NAME}/{blob_name}"
    try:
        from google.cloud import storage
        gcs_client = storage.Client(project='meli-bi-data')
        bucket = gcs_client.bucket(GCS_BUCKET_NAME)

        # Bucket uses uniform bucket-level access — no per-object ACL operations
        blob = bucket.blob(blob_name)
        blob.upload_from_string(html_content.encode('utf-8'), content_type='text/html')

        print(f"[OK] HTML uploaded to GCS (public): {gcs_url}")
        return gcs_url

    except Exception as e:
        err_str = str(e)
        # Uniform bucket-level access raises an ACL error after a successful upload.
        # The file is already in GCS — return the known URL instead of None.
        if 'uniform bucket-level access' in err_str or 'Cannot get legacy ACL' in err_str:
            print(f"[OK] HTML uploaded to GCS (public): {gcs_url}")
            print(f"[INFO] ACL check suppressed (uniform bucket-level access is enabled)")
            return gcs_url
        print(f"[WARN] Failed to upload HTML to GCS: {e}")
        return None

def format_slack_table(df_users, df_amount, site_info, num_months=6):
    """Format data as ASCII table for Slack"""
    # Get last N months
    users_data = df_users.head(num_months)
    amount_data = df_amount.head(num_months)

    # Build ASCII table for Users
    table_users = "```\n"
    table_users += "USUARIOS ÚNICOS (últimos 6 meses)\n"
    table_users += "─" * 95 + "\n"
    table_users += f"{'Mes':<8} {'CF':>8} {'Fcst':>9} {'MoM':>6} {'DE':>8} {'Fcst':>9} {'LS':>8} {'Total':>9} {'Fcst':>9}\n"
    table_users += "─" * 95 + "\n"

    for _, row in users_data.iterrows():
        mes = row['mes']
        cf = f"{row['cuota_fija']:,.0f}"
        cf_fcst = f"{row['cf_forecast']:,.0f}" if pd.notna(row['cf_forecast']) else "-"
        cf_mom = f"{row['cf_mom']:+.1f}%" if pd.notna(row['cf_mom']) else "-"
        de = f"{row['dinero_express']:,.0f}"
        de_fcst = f"{row['de_forecast']:,.0f}" if pd.notna(row['de_forecast']) else "-"
        ls = f"{row['linea_seller']:,.0f}"
        total = f"{row['total_od']:,.0f}"
        od_fcst = f"{row['od_forecast']:,.0f}" if pd.notna(row['od_forecast']) else "-"

        table_users += f"{mes:<8} {cf:>8} {cf_fcst:>9} {cf_mom:>6} {de:>8} {de_fcst:>9} {ls:>8} {total:>9} {od_fcst:>9}\n"

    table_users += "─" * 95 + "\n"
    table_users += "CF=Cuota Fija | DE=Dinero Express | LS=Línea Seller | Fcst=Forecast\n"
    table_users += "```"

    # Build ASCII table for Amount
    currency = site_info['currency']
    table_amount = "```\n"
    table_amount += f"MONTO EN MILLONES ({site_info['currency_name']}) (últimos 3 meses)\n"
    table_amount += "─" * 95 + "\n"
    table_amount += f"{'Mes':<8} {'CF':>8} {'Fcst':>9} {'MoM':>6} {'DE':>8} {'Fcst':>9} {'LS':>8} {'Total':>9} {'Fcst':>9}\n"
    table_amount += "─" * 95 + "\n"

    for _, row in amount_data.iterrows():
        mes = row['mes']
        cf = f"{row['cuota_fija']:,.1f}"
        cf_fcst = f"{row['cf_forecast']:,.1f}" if pd.notna(row['cf_forecast']) else "-"
        cf_mom = f"{row['cf_mom']:+.1f}%" if pd.notna(row['cf_mom']) else "-"
        de = f"{row['dinero_express']:,.1f}"
        de_fcst = f"{row['de_forecast']:,.1f}" if pd.notna(row['de_forecast']) else "-"
        ls = f"{row['linea_seller']:,.1f}"
        total = f"{row['total_od']:,.1f}"
        od_fcst = f"{row['od_forecast']:,.1f}" if pd.notna(row['od_forecast']) else "-"

        table_amount += f"{mes:<8} {cf:>8} {cf_fcst:>9} {cf_mom:>6} {de:>8} {de_fcst:>9} {ls:>8} {total:>9} {od_fcst:>9}\n"

    table_amount += "─" * 95 + "\n"
    table_amount += f"Valores en millones de {site_info['currency_name']} | Fcst=Forecast\n"
    table_amount += "```"

    return table_users, table_amount

def generate_report_image(reports_data):
    """Generate a visual PNG report with charts and tables"""
    # Set up matplotlib for dark theme (MercadoLibre colors)
    plt.style.use('dark_background')

    # Create figure with appropriate size
    fig = plt.figure(figsize=(16, 12), facecolor='#000000')

    # Title
    fig.suptitle(f'📊 Open Data Sellers - Reporte Diario {datetime.now().strftime("%d/%m/%Y")}',
                 fontsize=24, color='#FFE600', fontweight='bold', y=0.98)

    # Create grid layout
    gs = GridSpec(3, 2, figure=fig, hspace=0.4, wspace=0.3,
                  left=0.08, right=0.95, top=0.93, bottom=0.05)

    row = 0
    for site_id, site_info in SITES.items():
        df_users, df_amount, insights = reports_data[site_id]
        current_users = df_users.iloc[0]
        current_amount = df_amount.iloc[0]

        # Left: Metrics and bar chart
        ax_left = fig.add_subplot(gs[row, 0])
        ax_left.axis('off')

        # Country flag and name
        flag_emoji = {'MLB': '🇧🇷', 'MLM': '🇲🇽', 'MLC': '🇨🇱'}[site_id]
        country_text = f"{flag_emoji} {site_info['name'].upper()}"
        ax_left.text(0.05, 0.95, country_text, fontsize=18, fontweight='bold',
                     color='#FFE600', transform=ax_left.transAxes)

        # Key metrics
        forecast_users = f"{current_users['od_forecast']:,.0f}"
        forecast_amount_value = current_amount['od_forecast']
        forecast_amount = f"{site_info['currency']} {forecast_amount_value:,.1f}M"
        mom = f"{insights['performance']['od_mom']}"
        mom_color = '#ff4444' if '-' in mom else '#44ff44'

        metrics_text = f"""
Forecast Usuarios: {forecast_users}
Forecast Monto: {forecast_amount}
Variación MoM: {mom}
        """.strip()

        y_pos = 0.75
        for line in metrics_text.split('\n'):
            if 'MoM' in line:
                ax_left.text(0.05, y_pos, line, fontsize=12, color=mom_color,
                            transform=ax_left.transAxes, fontweight='bold')
            else:
                ax_left.text(0.05, y_pos, line, fontsize=12, color='white',
                            transform=ax_left.transAxes)
            y_pos -= 0.12

        # Bar chart - Products by Amount
        products = ['CF', 'DE', 'LS']
        values = [
            float(current_amount['cf_forecast']),
            float(current_amount['de_forecast']),
            float(current_amount['linea_seller'])
        ]
        colors_bars = ['#00a650', '#3483fa', '#ff6600']

        ax_chart = fig.add_axes([0.12 + (0 if row < 3 else 0.5), 0.72 - row * 0.3, 0.25, 0.15])
        bars = ax_chart.bar(products, values, color=colors_bars, alpha=0.8)
        ax_chart.set_ylabel('Monto (MM)', color='#FFE600', fontsize=10)
        ax_chart.set_title('Forecast por Producto', color='#FFE600', fontsize=11, pad=10)
        ax_chart.tick_params(colors='white', labelsize=9)
        ax_chart.spines['bottom'].set_color('#FFE600')
        ax_chart.spines['left'].set_color('#FFE600')
        ax_chart.spines['top'].set_visible(False)
        ax_chart.spines['right'].set_visible(False)
        ax_chart.set_facecolor('#1a1a1a')

        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax_chart.text(bar.get_x() + bar.get_width()/2., height,
                         f'{height:.1f}M',
                         ha='center', va='bottom', color='white', fontsize=9)

        # Right: Data table
        ax_right = fig.add_subplot(gs[row, 1])
        ax_right.axis('off')

        # Table title
        ax_right.text(0.05, 0.95, 'Últimos 3 Meses - Monto', fontsize=12,
                     fontweight='bold', color='#FFE600', transform=ax_right.transAxes)

        # Table data
        table_data = []
        table_data.append(['Mes', 'CF', 'DE', 'LS', 'Total', 'MoM'])

        for idx, (_, row_data) in enumerate(df_amount.head(3).iterrows()):
            mes = row_data['mes']
            cf = f"{row_data['cuota_fija']:.1f}M" if pd.notna(row_data['cuota_fija']) else '-'
            de = f"{row_data['dinero_express']:.1f}M" if pd.notna(row_data['dinero_express']) else '-'
            ls = f"{row_data['linea_seller']:.1f}M" if pd.notna(row_data['linea_seller']) else '-'
            total = f"{row_data['total_od']:.1f}M" if pd.notna(row_data['total_od']) else '-'
            mom_val = f"{row_data['od_mom']:+.1f}%" if pd.notna(row_data['od_mom']) and idx == 0 else '-'
            table_data.append([mes, cf, de, ls, total, mom_val])

        # Draw table
        cell_height = 0.08
        cell_width = [0.15, 0.13, 0.13, 0.13, 0.13, 0.13]
        start_y = 0.80

        for i, row_data in enumerate(table_data):
            y = start_y - i * cell_height
            x = 0.05

            for j, cell in enumerate(row_data):
                # Header row
                if i == 0:
                    rect = patches.Rectangle((x, y), cell_width[j], cell_height,
                                            linewidth=1, edgecolor='#FFE600',
                                            facecolor='#FFE600', transform=ax_right.transAxes)
                    ax_right.add_patch(rect)
                    ax_right.text(x + cell_width[j]/2, y + cell_height/2, str(cell),
                                ha='center', va='center', fontsize=9, fontweight='bold',
                                color='#000000', transform=ax_right.transAxes)
                else:
                    # Data rows
                    rect = patches.Rectangle((x, y), cell_width[j], cell_height,
                                            linewidth=1, edgecolor='#333333',
                                            facecolor='#1a1a1a', transform=ax_right.transAxes)
                    ax_right.add_patch(rect)

                    # Color for MoM
                    text_color = 'white'
                    if j == 5 and cell != '-':  # MoM column
                        text_color = '#ff4444' if '-' in cell else '#44ff44'

                    ax_right.text(x + cell_width[j]/2, y + cell_height/2, str(cell),
                                ha='center', va='center', fontsize=9,
                                color=text_color, transform=ax_right.transAxes)

                x += cell_width[j]

        row += 1

    # Save to bytes
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, facecolor='#000000', bbox_inches='tight')
    buf.seek(0)
    plt.close()

    return buf

def send_slack(reports_data, html_url=None, plan_data=None, plan_data_lc=None):
    """Send OD report to Slack with originacion metrics per country"""
    if not SLACK_WEBHOOK:
        print("Slack webhook not configured")
        return

    flags = {'MLB': 'Brasil', 'MLM': 'Mexico', 'MLC': 'Chile'}

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"Reporte Diario OD - {datetime.now().strftime('%d/%m/%Y')}",
                "emoji": True
            }
        }
    ]

    for site_id, site_info in SITES.items():
        df_users, df_amount, insights = reports_data[site_id]

        current  = df_amount.iloc[0]
        prev     = df_amount.iloc[1] if len(df_amount) > 1 else None
        currency = site_info['currency']
        country  = site_info['name']

        # Calculate MoM: (forecast_current - total_previous) / total_previous * 100
        def mom(fcst, prev_val):
            if prev is None or prev_val == 0:
                return None
            return (fcst - prev_val) / prev_val * 100

        # Helper: NaN-safe float conversion (BQ NULL → None, pandas NaN → None)
        def _sf(val):
            try:
                f = float(val)
                return None if (f != f) else f
            except (TypeError, ValueError):
                return None

        # Real accumulated values for current month
        cf_real = _sf(current['cuota_fija']) or 0.0
        de_real = _sf(current['dinero_express']) or 0.0
        od_real = _sf(current['total_od']) or 0.0

        # Forecast values (None when BQ has no data yet for current month)
        cf_fcst = _sf(current['cf_forecast'])
        de_fcst = _sf(current['de_forecast'])
        od_fcst = _sf(current['od_forecast'])

        # MoM: (forecast_current - total_previous) / total_previous * 100
        cf_mom = mom(cf_fcst, float(prev['cuota_fija']))     if prev is not None and cf_fcst is not None else None
        de_mom = mom(de_fcst, float(prev['dinero_express']))  if prev is not None and de_fcst is not None else None
        od_mom = mom(od_fcst, float(prev['total_od']))        if prev is not None and od_fcst is not None else None

        # vs Plan: usar LC nativo si está disponible, fallback a USD×FX
        current_mes = datetime.now().strftime('%Y-%m')
        site_plan_lc = (plan_data_lc or {}).get(site_id, {}) if plan_data_lc else {}
        site_plan_fx = (plan_data or {}).get(site_id, {}) if plan_data else {}
        site_plan = site_plan_lc if site_plan_lc else site_plan_fx
        def vs_plan(fcst, plan_key):
            if fcst is None:
                return None
            p = site_plan.get(plan_key, {}).get(current_mes)
            if p is None or p == 0:
                return None
            return (fcst - p) / p * 100

        cf_vsp = vs_plan(cf_fcst, 'cf')
        de_vsp = vs_plan(de_fcst, 'de')
        od_vsp = vs_plan(od_fcst, 'total_od')

        def fmt_pct(val, label=""):
            if val is None:
                return ""
            arrow = "+" if val >= 0 else ""
            emoji = ":large_green_circle:" if val >= 0 else ":red_circle:"
            return f"  |  {label}: {emoji} {arrow}{val:.1f}%"

        def fmt_amt(val):
            if val is None:
                return "—"
            return f"{currency} {val:,.1f} MM"

        text = (
            f"*{country}*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"*Cuota Fija*\n"
            f">Orig. mes corriente: *{fmt_amt(cf_real)}*\n"
            f">Forecast: *{fmt_amt(cf_fcst)}*{fmt_pct(cf_mom, 'MoM')}{fmt_pct(cf_vsp, 'vs Plan')}\n"
            f"*Dinero Express*\n"
            f">Orig. mes corriente: *{fmt_amt(de_real)}*\n"
            f">Forecast: *{fmt_amt(de_fcst)}*{fmt_pct(de_mom, 'MoM')}{fmt_pct(de_vsp, 'vs Plan')}\n"
            f"*Total OD*\n"
            f">Orig. mes corriente: *{fmt_amt(od_real)}*\n"
            f">Forecast: *{fmt_amt(od_fcst)}*{fmt_pct(od_mom, 'MoM')}{fmt_pct(od_vsp, 'vs Plan')}"
        )

        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": text}
        })

        # Analyst AI insights for this country
        analyst_insights = insights.get('analyst_insights', [])
        if analyst_insights:
            analyst_text = "*🤖 Analista IA — Hallazgos del día:*\n" + "\n".join(f"• {i}" for i in analyst_insights)
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": analyst_text}
            })

        blocks.append({"type": "divider"})

    # Dashboard link (solo si está hosteado, no localhost)
    if html_url and "localhost" not in html_url:
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"<{html_url}|:bar_chart: Ver Dashboard Completo>"
            }
        })

    # Footer
    blocks.append({
        "type": "context",
        "elements": [{
            "type": "mrkdwn",
            "text": "MoM = Forecast mes corriente vs mes anterior completo"
        }]
    })

    payload = {"blocks": blocks}
    response = requests.post(SLACK_WEBHOOK, json=payload)

    if response.status_code == 200:
        print("[OK] Slack notification sent successfully")
    else:
        print(f"[WARN] Slack notification failed: {response.status_code}")
        print(f"Response: {response.text}")

def update_google_sheets(reports_data):
    """Update Google Sheets with latest data"""
    # You'll need to set up service account credentials
    # For now, print what would be updated
    print(f"Would update Google Sheets: {SPREADSHEET_ID}")

    # Implementation example:
    # creds = service_account.Credentials.from_service_account_file('credentials.json')
    # service = build('sheets', 'v4', credentials=creds)
    #
    # For each country, update its respective sheet
    # service.spreadsheets().values().update(...).execute()

def _fetch_site_data(site_id, site_info, fx_rates):
    """Fetch origination + business insights for a single site. Runs in thread pool."""
    fx_rate = fx_rates.get(site_info['currency_name'], 1.0)
    print(f"[{site_id}] Fetching data...")
    df_users, df_amount = get_data_for_site(site_id)
    print(f"[{site_id}] Fetching business insights...")
    df_insights_biz = get_business_insights_for_site(site_id, fx_rate=fx_rate)
    insights = generate_insights(df_users, df_amount, site_info['name'], site_info['currency'], df_insights_biz)
    insights['_df_insights_raw'] = df_insights_biz
    print(f"[{site_id}] Done.")
    return site_id, df_users, df_amount, insights


def main(request=None):
    """Main function - Cloud Function entry point"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    print(f"Starting Open Data Sellers Reporting generation at {datetime.now()}")

    fx_rates            = get_fx_rates()
    plan_data           = load_plan_data(PLAN_CSV_PATH, fx_rates)
    plan_data_lc_native = load_plan_data_lc(PLAN_LC_CSV_PATH)

    # Fetch originations + business insights for all 3 countries sequentially
    # (parallel caused max_queued_jobs quota exceeded on BigQuery)
    reports_data = {}
    with ThreadPoolExecutor(max_workers=1) as pool:
        futures = {
            pool.submit(_fetch_site_data, sid, sinfo, fx_rates): sid
            for sid, sinfo in SITES.items()
        }
        for future in as_completed(futures):
            site_id, df_users, df_amount, insights = future.result()
            reports_data[site_id] = (df_users, df_amount, insights)

    # Portfolio: single query for all 3 sites (validated by AVA — uses DM_CRD_LOG)
    print("[INFO] Fetching portfolio (all sites)...")
    portfolio_by_site = get_portfolio_data_all_sites()
    for site_id in SITES:
        df_users, df_amount, insights = reports_data[site_id]
        insights['portfolio_data'] = portfolio_by_site.get(site_id, pd.DataFrame())
        reports_data[site_id] = (df_users, df_amount, insights)

    # Run business analyst sub-agent for each site (requires plan_data → runs after loading it)
    if os.environ.get('GROQ_API_KEY'):
        import time as _time
        for site_id, site_info in SITES.items():
            df_users, df_amount, insights = reports_data[site_id]
            df_insights_raw = insights.get('_df_insights_raw')
            print(f"[INFO] Running business analyst agent for {site_info['name']}...")
            ctx = build_analyst_context(
                site_id, site_info['name'], site_info['currency'],
                df_users, df_amount, df_insights_raw, plan_data
            )
            insights['analyst_insights'] = run_business_analyst_agent(ctx, site_info['name'])
            _time.sleep(5)  # small buffer between AI calls
    else:
        print("[INFO] GROQ_API_KEY not set — skipping business analyst agent")

    # Generate and send reports
    html_report = generate_html_report(reports_data, plan_data=plan_data, plan_data_lc_native=plan_data_lc_native, fx_rates=fx_rates)

    # Guardar localmente (y subir a GCS como backup)
    upload_html_to_gcs(html_report)

    # Subir a GRID — link permanente (misma URL siempre)
    html_url = upload_to_grid(html_report)

    # Send via different channels
    send_email(html_report)
    send_slack(reports_data, html_url, plan_data=plan_data, plan_data_lc=plan_data_lc_native)
    update_google_sheets(reports_data)

    print("[OK] Report generation completed successfully")
    return {"status": "success", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    try:
        main()
    except BaseException as e:
        import traceback
        error_msg = traceback.format_exc()
        print(f"[ERROR] main() failed: {type(e).__name__}: {e}")
        print(error_msg)
        # Always notify Slack even when the script crashes before send_slack()
        webhook = os.environ.get('SLACK_WEBHOOK_URL')
        if webhook:
            try:
                import urllib.request, json as _json
                payload = {
                    "attachments": [{
                        "color": "#cc0000",
                        "title": f"\u274c OD Daily Report - ERROR ({datetime.now().strftime('%d/%m/%Y %H:%M')})",
                        "text": f"El script fall\u00f3 antes de generar el reporte.\n\n*Error:* `{type(e).__name__}: {str(e)[:300]}`\n\nRevisar `run_log.txt` para el traceback completo.",
                        "footer": "ReporteSellersOD.py"
                    }]
                }
                req = urllib.request.Request(
                    webhook,
                    data=_json.dumps(payload).encode('utf-8'),
                    headers={'Content-Type': 'application/json'}
                )
                urllib.request.urlopen(req, timeout=10)
                print("[OK] Error notification sent to Slack")
            except Exception as slack_err:
                print(f"[WARN] Could not send error to Slack: {slack_err}")
        raise
