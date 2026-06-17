"""
CC Ranking — Dashboard de uso de Claude Code para cualquier campana de MeLi
Uso: python run_cc_ranking.py [--manager LDAP]
"""
import subprocess, sys, json, re, os, time, argparse
from datetime import date

# ── Args ─────────────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser(description='CC Ranking — Dashboard Claude Code')
parser.add_argument('--manager', default='nrapisardi',
                    help='LDAP del manager raíz de la campana (default: nrapisardi)')
args = parser.parse_args()
MANAGER = args.manager.lower().strip()

BQ_DIR        = r"C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin"
TMP           = r"C:\Users\nrapisardi\AppData\Local\Temp"
DATA_FILE     = os.path.join(TMP, "cc_ranking_data.json")
TEMPLATE_FILE = os.path.join(TMP, "cc_ranking_template.html")
OUTPUT_FILE   = os.path.join(TMP, "cc_ranking_output.html")
TEMPLATE_DOC_ID = "01KNPQ8E2MKDRTTWY7BAZ63RW1"

SQL = f"""WITH RECURSIVE campana AS (
  SELECT LOWER(USERNAME) AS USERNAME, FULL_NAME, TITLE_CLASSIFICATION AS SENIORITY_LEVEL,
         LOWER(MANAGER_USERNAME) AS DIRECT_MANAGER
  FROM `meli-bi-data.WHOWNER.LK_MELI_PEOPLE`
  WHERE LOWER(MANAGER_USERNAME) = '{MANAGER}' AND STATUS = 'Active'
  UNION ALL
  SELECT LOWER(p.USERNAME), p.FULL_NAME, p.TITLE_CLASSIFICATION, LOWER(p.MANAGER_USERNAME)
  FROM `meli-bi-data.WHOWNER.LK_MELI_PEOPLE` p
  JOIN campana c ON LOWER(p.MANAGER_USERNAME) = c.USERNAME
  WHERE p.STATUS = 'Active'
),
campana_full AS (
  SELECT DISTINCT USERNAME, FULL_NAME, SENIORITY_LEVEL, DIRECT_MANAGER FROM campana
  UNION ALL
  SELECT '{MANAGER}',
    (SELECT FULL_NAME FROM `meli-bi-data.WHOWNER.LK_MELI_PEOPLE` WHERE LOWER(USERNAME) = '{MANAGER}' LIMIT 1),
    'Manager',
    CAST(NULL AS STRING)
),
date_range AS (
  SELECT FORMAT_DATE("%Y-%m-%d", d) AS DT
  FROM UNNEST(GENERATE_DATE_ARRAY(
    DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 5 MONTH),
    CURRENT_DATE() - 1
  )) AS d
),
base AS (
  SELECT c.USERNAME, c.FULL_NAME, c.SENIORITY_LEVEL, c.DIRECT_MANAGER, dr.DT
  FROM campana_full c CROSS JOIN date_range dr
),
metrics AS (
  SELECT FORMAT_DATETIME("%Y-%m-%d", INFORMATION_DATE) AS DT, LOWER(USERNAME) AS USERNAME,
    SUM(CORE_METRICS_LINES_OF_CODE_ADDED) AS LA, SUM(CORE_METRICS_LINES_OF_CODE_REMOVED) AS LR,
    SUM(CORE_METRICS_NUM_SESSIONS) AS SESSIONS, SUM(CORE_METRICS_COMMITS_BY_CLAUDE_CODE) AS COMMITS,
    SUM(TOOL_ACTIONS_EDIT_TOOL_ACCEPTED) AS EDITS, SUM(TOOL_ACTIONS_WRITE_TOOL_ACCEPTED) AS WRITES,
    STRING_AGG(DISTINCT TERMINAL_TYPE ORDER BY TERMINAL_TYPE) AS TERMINALS
  FROM `meli-bi-data.WHOWNER.BT_GENPROD_CLAUDE_CODE_USAGE_REPORT_METRICS`
  WHERE LOWER(USERNAME) IN (SELECT USERNAME FROM campana_full)
    AND INFORMATION_DATE >= DATETIME(DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 5 MONTH))
  GROUP BY 1, 2
),
cost_data AS (
  SELECT FORMAT_DATETIME("%Y-%m-%d", INFORMATION_DATE) AS DT, LOWER(USERNAME) AS USERNAME,
    SUM(MODEL_BREAKDOWN_ESTIMATED_COST_AMOUNT) / 100.0 AS COST_USD,
    SUM(MODEL_BREAKDOWN_TOKENS_INPUT) AS TOKENS_INPUT,
    SUM(MODEL_BREAKDOWN_TOKENS_OUTPUT) AS TOKENS_OUTPUT,
    SUM(COALESCE(MODEL_BREAKDOWN_TOKENS_CACHE_READ,0)+COALESCE(MODEL_BREAKDOWN_TOKENS_CACHE_CREATION,0)) AS TOKENS_CACHE,
    STRING_AGG(DISTINCT MODEL_BREAKDOWN_MODEL ORDER BY MODEL_BREAKDOWN_MODEL) AS MODELS
  FROM `meli-bi-data.WHOWNER.BT_GENPROD_CLAUDE_CODE_USAGE_REPORT_MODELS`
  WHERE LOWER(USERNAME) IN (SELECT USERNAME FROM campana_full)
    AND INFORMATION_DATE >= DATETIME(DATE_SUB(DATE_TRUNC(CURRENT_DATE(), MONTH), INTERVAL 5 MONTH))
  GROUP BY 1, 2
),
cap_ranked AS (
  SELECT LOWER(USERNAME) AS USERNAME, CAP_APPLIED, ACCUMULATED_COST_MTD AS COST_MTD, CAP_CONSUMPTION_PERC AS CAP_PCT,
    ROW_NUMBER() OVER (PARTITION BY LOWER(USERNAME) ORDER BY REF_DATE_DT DESC, CAP_APPLIED DESC) AS rn
  FROM `meli-bi-data.WHOWNER.BT_GENPROD_CODE_ASSISTANTS_CAP_ALARMS`
  WHERE LOWER(USERNAME) IN (SELECT USERNAME FROM campana_full)
    AND EXTRACT(MONTH FROM REF_DATE_DT) = EXTRACT(MONTH FROM CURRENT_DATE())
    AND EXTRACT(YEAR FROM REF_DATE_DT) = EXTRACT(YEAR FROM CURRENT_DATE())
),
cap AS (SELECT USERNAME, CAP_APPLIED, COST_MTD, CAP_PCT FROM cap_ranked WHERE rn = 1),
combined AS (
  SELECT b.DT, b.USERNAME, b.FULL_NAME, b.SENIORITY_LEVEL, b.DIRECT_MANAGER,
    COALESCE(co.COST_USD,0) AS COST_USD,
    COALESCE(m.LA,0) AS LA, COALESCE(m.LR,0) AS LR,
    COALESCE(m.SESSIONS,0) AS SESSIONS, COALESCE(m.COMMITS,0) AS COMMITS,
    COALESCE(m.EDITS,0) AS EDITS, COALESCE(m.WRITES,0) AS WRITES,
    COALESCE(co.TOKENS_INPUT,0) AS TOKENS_INPUT, COALESCE(co.TOKENS_OUTPUT,0) AS TOKENS_OUTPUT,
    COALESCE(co.TOKENS_CACHE,0) AS TOKENS_CACHE, m.TERMINALS, co.MODELS,
    cap.CAP_APPLIED, cap.COST_MTD, cap.CAP_PCT,
    ROW_NUMBER() OVER (PARTITION BY b.USERNAME ORDER BY b.DT) AS user_rn,
    (m.USERNAME IS NOT NULL OR co.USERNAME IS NOT NULL) AS has_activity
  FROM base b
  LEFT JOIN metrics m ON b.DT=m.DT AND b.USERNAME=m.USERNAME
  LEFT JOIN cost_data co ON b.DT=co.DT AND b.USERNAME=co.USERNAME
  LEFT JOIN cap ON b.USERNAME=cap.USERNAME
)
SELECT DT, USERNAME, FULL_NAME, SENIORITY_LEVEL, DIRECT_MANAGER, COST_USD,
  LA, LR, SESSIONS, COMMITS, EDITS, WRITES,
  TOKENS_INPUT, TOKENS_OUTPUT, TOKENS_CACHE, TERMINALS, MODELS, CAP_APPLIED, COST_MTD, CAP_PCT
FROM combined WHERE has_activity OR user_rn = 1
ORDER BY USERNAME, DT"""


# ── Filtros JS a inyectar en el HTML ─────────────────────────────────────────
# Se inyecta como <script> al final del body para no interferir con render().
# Usa MutationObserver sobre #tbody — sin parchear window.render.
FILTER_JS = """
<script>
(function(){
  var _fl = '', _fn = '';

  function subtree(root) {
    var s = new Set([root]), q = [root];
    while (q.length) {
      var m = q.shift();
      __csvRows.forEach(function(r) {
        if ((r.DIRECT_MANAGER || '') === m && !s.has(r.USERNAME)) {
          s.add(r.USERNAME); q.push(r.USERNAME);
        }
      });
    }
    return s;
  }

  function applyFilters() {
    if (!_fl && !_fn) {
      document.querySelectorAll('#tbody tr').forEach(function(tr){ tr.style.display = ''; });
      return;
    }
    var allowed = _fl ? subtree(_fl) : null;
    var vis = 0;
    document.querySelectorAll('#tbody tr').forEach(function(tr) {
      var u = tr.getAttribute('data-u');
      var show = true;
      if (u) {
        if (allowed && !allowed.has(u)) show = false;
        if (_fn && show) {
          var r = __csvRows.find(function(x){ return x.USERNAME === u; });
          var fn2 = ((r && r.FULL_NAME) || '').toLowerCase();
          if (!fn2.includes(_fn) && !u.toLowerCase().includes(_fn)) show = false;
        }
      } else if (allowed || _fn) {
        show = false;
      }
      tr.style.display = show ? '' : 'none';
      if (show) vis++;
    });
    var ac = document.getElementById('active-count');
    if (ac) ac.textContent = vis;
  }

  // Taggear TRs con data-u usando MutationObserver sobre #tbody
  function setupObserver() {
    var tbody = document.getElementById('tbody');
    if (!tbody) return;
    var obs = new MutationObserver(function() {
      tbody.querySelectorAll('tr').forEach(function(tr) {
        if (!tr.hasAttribute('data-u')) {
          var el = tr.querySelector('.uname');
          if (el) tr.setAttribute('data-u', el.textContent.trim());
        }
      });
      if (_fl || _fn) applyFilters();
    });
    obs.observe(tbody, { childList: true });
  }

  window.ccFilter = function() {
    _fl = (document.getElementById('cc-fl') || {}).value || '';
    _fn = ((document.getElementById('cc-fn') || {}).value || '').toLowerCase().trim();
    applyFilters();
  };
  window.ccClear = function() {
    _fl = ''; _fn = '';
    var fl = document.getElementById('cc-fl'); if (fl) fl.value = '';
    var fn = document.getElementById('cc-fn'); if (fn) fn.value = '';
    document.querySelectorAll('#tbody tr').forEach(function(tr){ tr.style.display = ''; });
    var ac = document.getElementById('active-count');
    // refrescar contador con valor original del KPI
    if (ac && window._ccActiveCount !== undefined) ac.textContent = window._ccActiveCount;
  };

  // Inyectar barra de filtros + arrancar observer
  document.addEventListener('DOMContentLoaded', function() {
    setupObserver();

    var fb = document.querySelector('#page-ranking .filter-bar');
    if (!fb || document.getElementById('cc-f2')) return;

    var mgrSet = {};
    __csvRows.forEach(function(r){ if (r.DIRECT_MANAGER) mgrSet[r.DIRECT_MANAGER] = true; });
    var leaders = Object.keys(mgrSet)
      .filter(function(m){ return __csvRows.some(function(r){ return r.USERNAME === m; }); })
      .sort(function(a, b) {
        var na = (__csvRows.find(function(r){ return r.USERNAME === a; }) || {}).FULL_NAME || a;
        var nb = (__csvRows.find(function(r){ return r.USERNAME === b; }) || {}).FULL_NAME || b;
        return na.localeCompare(nb, 'es');
      });
    var opts = leaders.map(function(l) {
      var nr = __csvRows.find(function(r){ return r.USERNAME === l; });
      var name = (nr && nr.FULL_NAME) ? nr.FULL_NAME : l;
      return '<option value="' + l + '">' + name + ' (' + l + ')</option>';
    }).join('');

    var div = document.createElement('div');
    div.id = 'cc-f2';
    div.className = 'filter-bar';
    div.style.cssText = 'gap:10px;flex-wrap:wrap;';
    div.innerHTML =
      '<span class="filter-label">Líder:</span>' +
      '<select id="cc-fl" class="evo-select" style="min-width:210px" onchange="ccFilter()">' +
        '<option value="">— Todos los líderes —</option>' + opts +
      '</select>' +
      '<span class="filter-label" style="margin-left:6px">Persona:</span>' +
      '<input id="cc-fn" type="text" placeholder="Nombre o LDAP…"' +
        ' style="padding:5px 12px;font-size:12px;border:1.5px solid var(--g200);border-radius:20px;' +
               'font-family:inherit;color:var(--g900);min-width:180px;outline:none"' +
        ' oninput="ccFilter()">' +
      '<button onclick="ccClear()"' +
        ' style="padding:5px 14px;font-size:11px;font-weight:600;border-radius:20px;' +
               'border:1.5px solid var(--g200);background:#fff;color:var(--g500);cursor:pointer"' +
        ' onmouseover="this.style.borderColor=\'var(--md)\';this.style.color=\'var(--md)\'"' +
        ' onmouseout="this.style.borderColor=\'var(--g200)\';this.style.color=\'var(--g500)\'">' +
        '✕ Limpiar' +
      '</button>';
    fb.insertAdjacentElement('afterend', div);
  });
})();
</script>
"""


def run_bq(sql, retries=3):
    bq_exe = os.path.join(BQ_DIR, "bq")
    cmd = [bq_exe, "query", "--project_id=meli-bi-data", "--use_legacy_sql=false",
           "--format=json", "--max_rows=10000"]
    for attempt in range(1, retries + 1):
        print(f"[BQ] Intento {attempt}/{retries}...")
        result = subprocess.run(cmd, input=sql, capture_output=True, text=True, shell=True, cwd=BQ_DIR)
        if result.returncode == 0:
            rows = json.loads(result.stdout)
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False)
            print(f"[BQ] OK — {len(rows)} rows guardados en {DATA_FILE}")
            return True
        else:
            print(f"[BQ] Error: {result.stderr[:500]}")
            if attempt < retries:
                print("[BQ] Reintentando en 60s...")
                time.sleep(60)
    return False


def get_fury_token():
    result = subprocess.run(["fury", "get-token"], capture_output=True, text=True, shell=True)
    token = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else ""
    if not token:
        print("[Fury] No se pudo obtener token:", result.stderr[:200])
        sys.exit(1)
    print(f"[Fury] Token obtenido ({len(token)} chars)")
    return token


def download_template(token):
    import urllib.request
    url = f"https://grid.melioffice.com/d/{TEMPLATE_DOC_ID}?dl=1"
    req = urllib.request.Request(url, headers={"X-Tiger-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            content = resp.read()
        with open(TEMPLATE_FILE, "wb") as f:
            f.write(content)
        print(f"[Template] Descargado — {len(content)} bytes")
    except Exception as e:
        if os.path.exists(TEMPLATE_FILE):
            print(f"[Template] Red no disponible ({e.__class__.__name__}), usando caché: {TEMPLATE_FILE}")
        else:
            raise


def embed_data():
    with open(DATA_FILE, encoding="utf-8") as f:
        rows = json.load(f)
    with open(TEMPLATE_FILE, encoding="utf-8") as f:
        html = f.read()

    # 1. Embed data rows
    html = re.sub(
        r'const __csvRows = .*?;',
        f'const __csvRows = {json.dumps(rows, ensure_ascii=False)};',
        html, flags=re.DOTALL
    )

    # 1b. Fix TDZ: _MES_NAMES y _MES_SHORT se declaran DESPUÉS de render() en el template,
    #     causando ReferenceError. Moverlos antes del init block.
    anchor = "document.getElementById('loading-overlay').style.display = 'none';"
    for var_name in ('_MES_NAMES', '_MES_SHORT'):
        m = re.search(rf'const {var_name}\s*=\s*\{{[^}}]+\}};', html)
        if m:
            decl = m.group(0)
            html = html.replace(decl, '', 1)          # sacar del lugar original
            html = html.replace(anchor, decl + '\n' + anchor, 1)  # insertar antes del init

    # 2. Fix initial render call: usar mes más reciente de los datos
    months_in_data = sorted(set(int(r['DT'][5:7]) for r in rows if r.get('DT')))
    init_mes = months_in_data[-1] if months_in_data else 4
    # Reemplazar SOLO la llamada de init (no las del interior de funciones)
    html = re.sub(r'\nrender\(4\);', f'\nrender({init_mes});', html, count=1)

    # 3. Inyectar filtros como <script> independiente antes de </body>
    if '</body>' in html:
        html = html.replace('</body>', FILTER_JS + '</body>', 1)
    else:
        html += FILTER_JS

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    n_users = len(set(r.get("USERNAME", "") for r in rows))
    print(f"[Embed] {len(rows)} rows, {n_users} usuarios -> {OUTPUT_FILE}")
    return rows, n_users


def upload_to_grid(token, n_users, n_rows):
    import urllib.request
    title = f"CC Ranking — campana {MANAGER} ({date.today().isoformat()})"
    boundary = "----CC_RANKING_BOUNDARY"
    with open(OUTPUT_FILE, "rb") as f:
        file_bytes = f.read()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="title"\r\n\r\n'
        f"{title}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="visibility"\r\n\r\nprivate\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="cc_ranking.html"\r\n'
        f'Content-Type: text/html\r\n\r\n'
    ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(
        "https://grid.melioffice.com/api/v1/documents",
        data=body,
        headers={
            "X-Tiger-Token": token,
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read())

    view_url = result.get("view_url") or result.get("url") or str(result)
    print(f"\n{'='*60}")
    print(f"CC Ranking generado — campana de {MANAGER}")
    print(f"Usuarios: {n_users}  |  Rows: {n_rows}")
    print(f"Ver dashboard: {view_url}")
    print(f"{'='*60}")
    return view_url


if __name__ == "__main__":
    print(f"=== CC Ranking — campana de {MANAGER} ===\n")

    if not run_bq(SQL):
        print("ERROR: BQ falló después de 3 intentos.")
        sys.exit(1)

    token = get_fury_token()
    download_template(token)
    rows, n_users = embed_data()
    upload_to_grid(token, n_users, len(rows))
