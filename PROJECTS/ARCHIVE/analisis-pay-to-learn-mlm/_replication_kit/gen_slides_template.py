"""
gen_slides_template.py
======================
Template reutilizable para generar un PPTX de análisis cohort.

USO:
    python gen_slides_template.py --data mis_datos.json --out Mi_Presentacion.pptx

O editar DATA_FILE y OUT_FILE directamente abajo.

DATOS:
    Ver data_schema.json para el formato esperado.

DEPENDENCIAS:
    pip install plotly kaleido python-pptx
"""

import os, sys, json, argparse, datetime
import plotly.graph_objects as go
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# ─────────────────────────────────────────────────────────────
#  CONFIGURACION — editar aqui para uso directo sin CLI
# ─────────────────────────────────────────────────────────────
DATA_FILE = "mis_datos.json"          # archivo JSON con los datasets
OUT_FILE  = "Cohort_Analysis.pptx"   # nombre del PPTX de salida
IMG_DIR   = "_chart_imgs"            # carpeta temporal para PNGs

# Mes actual para calcular max MOB real por cohort
# Actualizar al correr el script en un mes diferente.
CURRENT_YEAR  = datetime.datetime.now().year
CURRENT_MONTH = datetime.datetime.now().month
CURRENT_YM    = CURRENT_YEAR * 12 + CURRENT_MONTH

# ─────────────────────────────────────────────────────────────
#  CLI (opcional)
# ─────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser(description="Genera PPTX de análisis cohort")
parser.add_argument("--data", default=DATA_FILE, help="JSON con los datasets")
parser.add_argument("--out",  default=OUT_FILE,  help="Nombre del PPTX de salida")
args, _ = parser.parse_known_args()
DATA_FILE = args.data
OUT_FILE  = args.out

os.makedirs(IMG_DIR, exist_ok=True)

# ─────────────────────────────────────────────────────────────
#  CARGA DE DATOS
# ─────────────────────────────────────────────────────────────
with open(DATA_FILE, encoding="utf-8") as f:
    DATA = json.load(f)

# Meta
META     = DATA.get("metadata", {})
COHORTS  = DATA["cohorts"]
MOBS     = DATA["mobs_standard"]
MOBS_EXT = DATA["mobs_extended"]
DATASETS = DATA["datasets"]

def get(key):
    """Retorna dataset[key] como dict cohort→list, ignorando _comment y _description."""
    raw = DATASETS[key]
    return {k: v for k, v in raw.items() if not k.startswith("_")}

# ─────────────────────────────────────────────────────────────
#  COLORES
# ─────────────────────────────────────────────────────────────
def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def lerp_color(c1, c2, t, a=0.65):
    """Interpolación lineal entre dos colores hex, con alpha."""
    r1,g1,b1 = hex_to_rgb(c1)
    r2,g2,b2 = hex_to_rgb(c2)
    r = round(r1 + t*(r2-r1))
    g = round(g1 + t*(g2-g1))
    b = round(b1 + t*(b2-b1))
    return f"rgba({r},{g},{b},{a})"

LIGHT_LAYOUT = dict(
    paper_bgcolor="white", plot_bgcolor="#fafafa",
    font=dict(family="Arial", size=13, color="#333"),
    xaxis=dict(gridcolor="#e8e8e8", linecolor="#ddd", zeroline=False,
               tickfont=dict(size=12, color="#666")),
    yaxis=dict(gridcolor="#e8e8e8", linecolor="#ddd", zeroline=False,
               tickfont=dict(size=12, color="#666")),
    legend=dict(bgcolor="rgba(255,255,255,0.95)", bordercolor="#ddd",
                borderwidth=1, font=dict(size=12)),
    hovermode="closest",
    margin=dict(t=40, b=60, l=80, r=30),
)

# ─────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────
def cohort_max_mob(c):
    """Último MOB con datos reales para un cohort 'YYYYMM'."""
    return CURRENT_YM - (int(c[:4]) * 12 + int(c[4:])) - 1

# ─────────────────────────────────────────────────────────────
#  FIGURAS PLOTLY
# ─────────────────────────────────────────────────────────────
def profit_fig(dataset, mobs, c1, c2, avg_color, avg_label, title):
    """
    Curvas de profit acumulado por cohort.
    Cada curva se trunca al último MOB con datos reales.
    """
    n = len(COHORTS)
    traces = []
    last = mobs[-1]
    traces.append(go.Scatter(
        x=[-0.5, last+0.5], y=[0, 0], mode="lines", name="Break-even",
        line=dict(color="#E08000", width=2, dash="dot"), hoverinfo="none"
    ))
    for i, c in enumerate(COHORTS):
        if c not in dataset: continue
        max_m = min(cohort_max_mob(c), last)
        xv = [m for m in mobs if m <= max_m]
        yv = [dataset[c][idx] for idx, m in enumerate(mobs) if m <= max_m]
        if not xv: continue
        traces.append(go.Scatter(
            x=xv, y=yv, mode="lines", name=c,
            line=dict(color=lerp_color(c1, c2, i/(n-1), 0.55), width=1.2),
            showlegend=False,
            hovertemplate=f"<b>{c}</b>  M%{{x}}: $%{{y:.1f}}<extra></extra>"
        ))
    # Promedio dinámico: solo cohorts con datos reales en cada MOB
    avg_x, avg_y = [], []
    for idx, m in enumerate(mobs):
        vals = [dataset[c][idx] for c in COHORTS
                if c in dataset and m <= cohort_max_mob(c)]
        if vals:
            avg_x.append(m); avg_y.append(sum(vals) / len(vals))
    traces.append(go.Scatter(
        x=avg_x, y=avg_y, mode="lines+markers", name=avg_label,
        line=dict(color=avg_color, width=3.5),
        marker=dict(size=7, color=avg_color, line=dict(color="white", width=1.5)),
        hovertemplate=f"<b>{avg_label}</b>  M%{{x}}: <b>${{%{{y:.1f}}}}</b><extra></extra>"
    ))
    step = 2 if last > 12 else 1
    tick_vals = mobs[::step]
    layout = dict(**LIGHT_LAYOUT)
    layout["xaxis"] = dict(LIGHT_LAYOUT["xaxis"],
        title=dict(text="MOB", font=dict(size=13, color="#666"), standoff=10),
        tickvals=tick_vals, ticktext=[f"M{m}" for m in tick_vals], range=[-0.5, last+0.5])
    layout["yaxis"] = dict(LIGHT_LAYOUT["yaxis"],
        title=dict(text="Profit acumulado (USD)", font=dict(size=13, color="#666"), standoff=8),
        tickformat="$,.1f", autorange=True)
    layout["title"] = dict(text=title, font=dict(size=16, color="#111"), x=0.5, xanchor="center")
    return go.Figure(data=traces, layout=layout)

def retention_fig(dataset, mobs, c1, c2, avg_color, avg_label, ymax, title):
    """
    Curvas de retención por cohort.
    Los None se respetan (connectgaps=False), las curvas terminan naturalmente.
    """
    n = len(COHORTS)
    traces = []
    for i, c in enumerate(COHORTS):
        if c not in dataset: continue
        xv, yv = [], []
        for idx, m in enumerate(mobs):
            v = dataset[c][idx]
            if v is not None:
                xv.append(m); yv.append(v)
        if not xv: continue
        traces.append(go.Scatter(
            x=xv, y=yv, mode="lines", name=c,
            line=dict(color=lerp_color(c1, c2, i/(n-1), 0.55), width=1.2),
            showlegend=False, connectgaps=False,
            hovertemplate=f"<b>{c}</b>  M%{{x}}: %{{y:.0f}}%<extra></extra>"
        ))
    avg_x, avg_y = [], []
    for idx, m in enumerate(mobs):
        vals = [dataset[c][idx] for c in COHORTS
                if c in dataset and dataset[c][idx] is not None]
        if vals:
            avg_x.append(m); avg_y.append(sum(vals) / len(vals))
    traces.append(go.Scatter(
        x=avg_x, y=avg_y, mode="lines+markers", name=avg_label,
        line=dict(color=avg_color, width=3.5),
        marker=dict(size=7, color=avg_color, line=dict(color="white", width=1.5)),
        hovertemplate=f"<b>{avg_label}</b>  M%{{x}}: <b>%{{y:.1f}}%</b><extra></extra>"
    ))
    layout = dict(**LIGHT_LAYOUT)
    layout["xaxis"] = dict(LIGHT_LAYOUT["xaxis"],
        title=dict(text="MOB", font=dict(size=13, color="#666"), standoff=10),
        tickvals=mobs, ticktext=[f"M{m}" for m in mobs], range=[-0.5, mobs[-1]+0.5])
    layout["yaxis"] = dict(LIGHT_LAYOUT["yaxis"],
        title=dict(text="% Retención", font=dict(size=13, color="#666"), standoff=8),
        range=[0, ymax], ticksuffix="%")
    layout["title"] = dict(text=title, font=dict(size=16, color="#111"), x=0.5, xanchor="center")
    return go.Figure(data=traces, layout=layout)

# ─────────────────────────────────────────────────────────────
#  DEFINICION DE GRAFICOS
#  *** PERSONALIZAR AQUI para cada nuevo análisis ***
# ─────────────────────────────────────────────────────────────

# Paletas de color: (color_inicio_gradiente, color_fin_gradiente, color_promedio)
# Ajustar según la narrativa del análisis (ej: rojo=rechazados, azul=aprobados)

figs_solo = {
    't1': profit_fig(get("T1_profit_total"),    MOBS, '#7B6000', '#FFD54F', '#E6A800',
                     'Promedio Total',      'Profit Acumulado — Total · MOB 0-12'),
    't2': profit_fig(get("T2_profit_approved"), MOBS, '#0D47A1', '#4FC3F7', '#1565C0',
                     'Promedio Aprobados',  'Profit Acumulado — Aprobados · MOB 0-12'),
    't3': profit_fig(get("T3_profit_rejected"), MOBS, '#BF360C', '#FFAB76', '#D84315',
                     'Promedio Rechazados', 'Profit Acumulado — Rechazados · MOB 0-12'),
}

figs_cmp = {
    't4': profit_fig(get("T4_profit_rejected_z"),  MOBS, '#7f0000', '#e53935', '#C62828',
                     'Promedio Rechazo Z', 'Rechazados Z · MOB 0-12'),
    't5': profit_fig(get("T5_profit_approved_z"),  MOBS, '#003f5c', '#00838f', '#006064',
                     'Promedio Aprob. Z',  'Aprobados Z · MOB 0-12'),
    'r4': retention_fig(get("R4_retention_rejected_z"), MOBS, '#7f0000', '#e53935', '#C62828',
                        'Promedio Rechazo Z', 55, 'Retención Rechazados Z · MOB 0-12'),
    'r5': retention_fig(get("R5_retention_approved_z"), MOBS, '#003f5c', '#00838f', '#006064',
                        'Promedio Aprob. Z',  80, 'Retención Aprobados Z · MOB 0-12'),
    'r3': profit_fig(get("R3_retention_rejected_z_ext"), MOBS_EXT, '#7f0000', '#e53935', '#C62828',
                     'Promedio Rechazo Z', 'Rechazados Z · MOB 0-25'),
    'r2': profit_fig(get("R2_retention_approved_z_ext"), MOBS_EXT, '#003f5c', '#00838f', '#006064',
                     'Promedio Aprob. Z',  'Aprobados Z · MOB 0-25'),
}

# ─────────────────────────────────────────────────────────────
#  EXPORTAR IMAGENES
# ─────────────────────────────────────────────────────────────
print("Exportando imágenes...")
for key, fig in figs_solo.items():
    path = os.path.join(IMG_DIR, f'{key}_full.png')
    fig.write_image(path, width=1600, height=680, scale=2)
    print(f"  {key}_full.png OK")

for key, fig in figs_cmp.items():
    path = os.path.join(IMG_DIR, f'{key}_half.png')
    fig.write_image(path, width=900, height=640, scale=2)
    print(f"  {key}_half.png OK")

# ─────────────────────────────────────────────────────────────
#  CONSTRUCCION DEL PPTX
# ─────────────────────────────────────────────────────────────
YELLOW   = RGBColor(0xFF, 0xE6, 0x00)
BLACK    = RGBColor(0x11, 0x11, 0x11)
WHITE    = RGBColor(0xFF, 0xFF, 0xFF)
GRAY     = RGBColor(0x77, 0x77, 0x77)
RED_LBL  = RGBColor(0xC6, 0x28, 0x28)
TEAL_LBL = RGBColor(0x00, 0x60, 0x64)
DARK_BG  = RGBColor(0x1A, 0x1A, 0x1A)
LIGHT_GR = RGBColor(0xDD, 0xDD, 0xDD)
SLIDE_AA = RGBColor(0xAA, 0xAA, 0xAA)

prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.5)

def blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

def add_rect(slide, l, t, w, h, fill=None, line_color=None):
    s = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    if fill:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    else:
        s.fill.background()
    if line_color:
        s.line.color.rgb = line_color; s.line.width = Pt(0.5)
    else:
        s.line.fill.background()
    return s

def add_text(slide, text, l, t, w, h, size=12, bold=False, color=None, align=PP_ALIGN.LEFT):
    if color is None: color = BLACK
    txb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf  = txb.text_frame; tf.word_wrap = True
    p   = tf.paragraphs[0]; p.alignment = align
    run = p.add_run(); run.text = text
    run.font.size = Pt(size); run.font.bold = bold
    run.font.color.rgb = color
    return txb

def solo_slide(prs, num, total, section, title, subtitle, img_key):
    """Slide con un único gráfico a pantalla completa."""
    sl = blank_slide(prs)
    add_rect(sl, 0, 0,    13.33, 0.07, fill=YELLOW)
    add_rect(sl, 0, 7.43, 13.33, 0.07, fill=YELLOW)
    add_text(sl, f'{section}  -  {num}/{total}', 0.4, 0.1,  8.0,  0.35, size=10, color=GRAY)
    add_text(sl, title,    0.4, 0.43, 12.5, 0.52, size=20, bold=True, color=BLACK)
    add_text(sl, subtitle, 0.4, 0.93, 12.5, 0.33, size=11, color=GRAY)
    img = os.path.join(IMG_DIR, f'{img_key}_full.png')
    sl.shapes.add_picture(img, Inches(0.25), Inches(1.28), Inches(12.83), Inches(5.72))

def comparison_slide(prs, num, total, section, title,
                     left_key, left_label, left_color,
                     right_key, right_label, right_color):
    """Slide comparativo con dos gráficos lado a lado."""
    sl = blank_slide(prs)
    add_rect(sl, 0, 0,    13.33, 0.07, fill=YELLOW)
    add_rect(sl, 0, 7.43, 13.33, 0.07, fill=YELLOW)
    add_text(sl, f'{section}  -  {num}/{total}', 0.4, 0.1, 8.0, 0.35, size=10, color=GRAY)
    add_text(sl, title, 0.4, 0.43, 12.5, 0.52, size=18, bold=True, color=BLACK)
    add_rect(sl, 6.665, 1.0, 0.003, 6.4, fill=LIGHT_GR)  # divisor
    add_rect(sl, 0.4,  0.94, 2.1, 0.27, fill=left_color)
    add_text(sl, left_label,  0.4,  0.94, 2.1, 0.27, size=10, bold=True,
             color=WHITE, align=PP_ALIGN.CENTER)
    add_rect(sl, 6.88, 0.94, 2.1, 0.27, fill=right_color)
    add_text(sl, right_label, 6.88, 0.94, 2.1, 0.27, size=10, bold=True,
             color=WHITE, align=PP_ALIGN.CENTER)
    img_l = os.path.join(IMG_DIR, f'{left_key}_half.png')
    img_r = os.path.join(IMG_DIR, f'{right_key}_half.png')
    sl.shapes.add_picture(img_l, Inches(0.15), Inches(1.3), Inches(6.45), Inches(5.75))
    sl.shapes.add_picture(img_r, Inches(6.73), Inches(1.3), Inches(6.45), Inches(5.75))

# ─────────────────────────────────────────────────────────────
#  SLIDES
#  *** PERSONALIZAR AQUI: titulo, secciones, comparaciones ***
# ─────────────────────────────────────────────────────────────
TOTAL = 6  # número de slides de contenido (sin portada)
analysis_name = META.get("analysis_name", "Cohort Analysis")
country       = META.get("country", "")
date_str      = META.get("date", datetime.date.today().isoformat())

# Portada
s0 = blank_slide(prs)
add_rect(s0, 0, 0,    13.33, 7.5, fill=DARK_BG)
add_rect(s0, 0, 0,    13.33, 0.07, fill=YELLOW)
add_rect(s0, 0, 7.43, 13.33, 0.07, fill=YELLOW)
add_text(s0, analysis_name.upper(),
         0.5, 1.9, 12.33, 1.1, size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(s0, 'Curvas de Profit y Retención — Rating Z — Cohortes 2024-2025',
         0.5, 3.1, 12.33, 0.55, size=18, color=YELLOW, align=PP_ALIGN.CENTER)
add_text(s0, f'9 gráficos · MOB 0-12 y MOB 0-25  |  Mercado Pago {country}  |  {date_str}',
         0.5, 3.8, 12.33, 0.45, size=13, color=SLIDE_AA, align=PP_ALIGN.CENTER)

solo_slide(prs, 1, TOTAL, 'Profit - MOB 0-12',
           'Profit Acumulado - Total',
           'Todos los usuarios - 24 cohortes + promedio', 't1')

solo_slide(prs, 2, TOTAL, 'Profit - MOB 0-12',
           'Profit Acumulado - Aprobados (Todos)',
           'Segmento aprobado completo - sin distinción de rating', 't2')

solo_slide(prs, 3, TOTAL, 'Profit - MOB 0-12',
           'Profit Acumulado - Rechazados (Todos)',
           'Segmento rechazado completo - sin distinción de rating', 't3')

comparison_slide(prs, 4, TOTAL,
    'Profit - MOB 0-12  |  Comparativo Rating Z',
    'Profit Acumulado - Rechazados Z  vs  Aprobados Z - MOB 0-12',
    left_key='t4',  left_label='Rechazados Z',  left_color=RED_LBL,
    right_key='t5', right_label='Aprobados Z',  right_color=TEAL_LBL)

comparison_slide(prs, 5, TOTAL,
    'Retención - MOB 0-12  |  Comparativo Rating Z',
    'Retención de Usuarios - Rechazados Z  vs  Aprobados Z - MOB 0-12',
    left_key='r4',  left_label='Rechazados Z',  left_color=RED_LBL,
    right_key='r5', right_label='Aprobados Z',  right_color=TEAL_LBL)

comparison_slide(prs, 6, TOTAL,
    'Profit - MOB 0-25  |  Ciclo Completo - Comparativo Rating Z',
    'Profit Acumulado - Rechazados Z  vs  Aprobados Z - Ciclo Completo MOB 0-25',
    left_key='r3',  left_label='Rechazados Z',  left_color=RED_LBL,
    right_key='r2', right_label='Aprobados Z',  right_color=TEAL_LBL)

# ─────────────────────────────────────────────────────────────
prs.save(OUT_FILE)
print(f"Listo: {OUT_FILE}")
