from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE_TYPE

# ─── COLORS ───────────────────────────────────────────────────────────────────
WHITE       = RGBColor(255, 255, 255)
DARK        = RGBColor(31,  31,  31 )
YELLOW      = RGBColor(255, 215, 0  )
YELLOW_DARK = RGBColor(30,  30,  30 )

S1_H = RGBColor(25,  84,  142)   # blue   – Envío
S1_B = RGBColor(227, 242, 253)
S2_H = RGBColor(175, 120, 0  )   # amber  – Revisión Inicial
S2_B = RGBColor(255, 249, 220)
S3_H = RGBColor(175, 70,  0  )   # orange – 1er Follow Up
S3_B = RGBColor(255, 243, 224)
S4_H = RGBColor(90,  30,  120)   # purple – 2do Follow Up
S4_B = RGBColor(243, 229, 255)
G_H  = RGBColor(46,  125, 50 )   # green  – Respuesta Final
G_B  = RGBColor(232, 245, 233)
G_T  = RGBColor(27,  94,  32 )

ARROW_CLR = RGBColor(140, 140, 140)
GRAY_TEXT  = RGBColor(90,  90,  90 )

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def rect(slide, l, t, w, h, fill, line=None, lw=1.0, rnd=False):
    s = slide.shapes.add_shape(
        5 if rnd else 1,
        Inches(l), Inches(t), Inches(w), Inches(h)
    )
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line: s.line.color.rgb = line; s.line.width = Pt(lw)
    else: s.line.fill.background()
    return s

def tb(slide, text, l, t, w, h, size=10, bold=False, clr=None,
       align=PP_ALIGN.LEFT, wrap=True, italic=False):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = wrap
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    if clr: r.font.color.rgb = clr
    return box

def arrow_h(slide, x1, y, x2, clr=ARROW_CLR, w=2.0):
    c = slide.shapes.add_connector(1, Inches(x1), Inches(y), Inches(x2), Inches(y))
    c.line.color.rgb = clr; c.line.width = Pt(w)

def arrow_v(slide, x, y1, y2, clr=ARROW_CLR, w=1.5):
    c = slide.shapes.add_connector(1, Inches(x), Inches(y1), Inches(x), Inches(y2))
    c.line.color.rgb = clr; c.line.width = Pt(w)

# ─── SLIDE SETUP ──────────────────────────────────────────────────────────────
prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = WHITE

# ─── TITLE BAR ────────────────────────────────────────────────────────────────
rect(slide, 0, 0, 13.33, 0.68, DARK)
rect(slide, 0, 0.68, 13.33, 0.055, YELLOW)

tb(slide,
   "Proceso de Revisión de Información Financiera",
   0.3, 0.10, 8.0, 0.46,
   size=20, bold=True, clr=WHITE)
tb(slide,
   "  |  Flujo de revisión, SLAs y outcomes por etapa",
   8.2, 0.16, 5.0, 0.38,
   size=14, bold=False, clr=RGBColor(200,200,200))

# ─── STEP LAYOUT CONSTANTS ────────────────────────────────────────────────────
BW   = 2.88   # box width
BH   = 2.00   # box height
GAP  = 0.32   # gap between boxes
BT   = 0.86   # box top Y
L0   = 0.28   # left margin

centers = [L0 + i*(BW+GAP) + BW/2 for i in range(4)]

# ─── STEP DATA ────────────────────────────────────────────────────────────────
steps = [
    dict(
        num="01", icon="📄", title="Envío de Información",
        sub="Cliente envía documentación",
        hdr=S1_H, body=S1_B, sla=None,
        lines=[
            "• Estados financieros auditados (2 años)",
            "• Proyecciones de volúmenes a procesar",
            "• Márgenes y revenue esperado",
            "• Información complementaria",
        ]
    ),
    dict(
        num="02", icon="🔍", title="Revisión Inicial",
        sub="Equipo interno  ·  SLA 72 hs",
        hdr=S2_H, body=S2_B, sla="⏱ 72 hs",
        lines=[
            "• Análisis de estados financieros",
            "• Evaluación de proyecciones",
            "• Verificación de consistencia",
        ]
    ),
    dict(
        num="03", icon="💬", title="Primer Follow Up",
        sub="Cliente responde  ·  Equipo revisa  ·  SLA 48 hs",
        hdr=S3_H, body=S3_B, sla="⏱ 48 hs",
        lines=[
            "• Posición de caja",
            "• Pasivos a corto plazo",
            "• Posición de equity / deuda",
            "• Detalles adicionales",
        ]
    ),
    dict(
        num="04", icon="✅", title="Segundo Follow Up",
        sub="Cliente responde  ·  Equipo revisa  ·  SLA 48 hs",
        hdr=S4_H, body=S4_B, sla="⏱ 48 hs",
        lines=[
            "• Aclaraciones finales",
            "• Resolución de inconsistencias",
            "• Información complementaria",
        ]
    ),
]

# ─── DRAW STEP BOXES ──────────────────────────────────────────────────────────
for i, s in enumerate(steps):
    l = L0 + i*(BW+GAP)

    # Shadow
    rect(slide, l+0.04, BT+0.04, BW, BH, RGBColor(210,210,210), rnd=True)
    # Body
    rect(slide, l, BT, BW, BH, s['body'], line=s['hdr'], lw=1.5, rnd=True)
    # Header strip
    rect(slide, l, BT, BW, 0.52, s['hdr'], rnd=True)
    # Header text
    tb(slide, f"{s['icon']}  {s['num']}  {s['title']}",
       l+0.12, BT+0.08, BW-0.2, 0.38,
       size=10.5, bold=True, clr=WHITE)

    # Sub-label
    tb(slide, s['sub'], l+0.12, BT+0.54, BW-0.2, 0.28,
       size=8, clr=GRAY_TEXT, italic=True)

    # Content lines
    y_start = BT + 0.86
    for j, line in enumerate(s['lines']):
        tb(slide, line, l+0.14, y_start + j*0.27, BW-0.2, 0.27,
           size=8.5, clr=RGBColor(50,50,50))

    # SLA badge
    if s['sla']:
        rect(slide, l+BW-1.05, BT+0.12, 0.96, 0.28, YELLOW, rnd=True)
        tb(slide, s['sla'], l+BW-1.04, BT+0.14, 0.95, 0.24,
           size=8.5, bold=True, clr=YELLOW_DARK, align=PP_ALIGN.CENTER)

# ─── HORIZONTAL ARROWS step→step ──────────────────────────────────────────────
arrow_mid_y = BT + BH/2
for i in range(3):
    x1 = L0 + (i+1)*(BW+GAP) - GAP + 0.03
    x2 = x1 + GAP - 0.06
    arrow_h(slide, x1, arrow_mid_y, x2, ARROW_CLR, w=2.5)

# ─── OUTCOME SECTION ──────────────────────────────────────────────────────────
OT   = BT + BH + 0.42   # outcome top Y
OH   = 0.80             # outcome box height
OFH  = 0.30             # outcome box header height

# Probability data per step index [1,2,3]
outcome_data = [
    dict(fp="10%",  fp_desc="Todo correcto → respuesta inmediata",
         cp="90%",  cp_desc="Se requiere información adicional / aclaración"),
    dict(fp="30%",  fp_desc="Información suficiente → respuesta final",
         cp="70%",  cp_desc="Se requieren nuevas aclaraciones"),
    dict(fp="100%", fp_desc="Respuesta final garantizada",
         cp=None,   cp_desc=None),
]

# Colors for "continue" outcome per step
continue_colors = [S3_H, S4_H, None]

for idx, i in enumerate([1, 2, 3]):
    l = L0 + i*(BW+GAP)
    cx = centers[i]
    od = outcome_data[idx]

    # ── vertical arrow from step box down
    arrow_v(slide, cx, BT+BH, OT, ARROW_CLR, w=1.5)

    # ── FINAL RESPONSE BOX (green) ────────────────────────────────────────────
    rect(slide, l, OT, BW, OH, G_B, line=G_H, lw=1.5, rnd=True)
    rect(slide, l, OT, BW, OFH, G_H, rnd=True)
    tb(slide, f"✅  Respuesta Final  [{od['fp']}]",
       l+0.1, OT+0.04, BW-0.15, 0.26,
       size=9, bold=True, clr=WHITE)
    tb(slide, od['fp_desc'],
       l+0.1, OT+OFH+0.04, BW-0.15, 0.44,
       size=8, clr=G_T, wrap=True)

    # ── "continue" follow-up box (if not last step) ───────────────────────────
    if od['cp']:
        FUB_TOP = OT + OH + 0.22
        FUB_H   = 0.76
        clr_h   = continue_colors[idx]

        arrow_v(slide, cx, OT+OH, FUB_TOP, ARROW_CLR, w=1.5)

        rect(slide, l, FUB_TOP, BW, FUB_H, S1_B, line=clr_h, lw=1.5, rnd=True)
        rect(slide, l, FUB_TOP, BW, OFH, clr_h, rnd=True)

        next_label = "Primer Follow Up" if idx == 0 else "Segundo Follow Up"
        tb(slide, f"❓  Follow Up  [{od['cp']}]  →  {next_label}",
           l+0.1, FUB_TOP+0.04, BW-0.15, 0.26,
           size=9, bold=True, clr=WHITE)
        tb(slide, od['cp_desc'],
           l+0.1, FUB_TOP+OFH+0.04, BW-0.15, 0.44,
           size=8, clr=GRAY_TEXT, wrap=True)

# ─── LEGEND STRIP ─────────────────────────────────────────────────────────────
LT = 7.16
rect(slide, 0, LT, 13.33, 0.34, RGBColor(245,245,245))
rect(slide, 0, LT, 13.33, 0.022, YELLOW)

legend_items = [
    (G_H, "✅ Respuesta Final: Aprobado sin condiciones  /  Aprobado con condiciones  /  Rechazado"),
    (S2_H, "⏱ SLA: 72 hs revisión inicial  ·  48 hs primer follow up  ·  48 hs segundo follow up (máx. ~168 hs totales)"),
    (S3_H, "❓ Follow Up: El equipo solicita información específica: caja, pasivos CP, equity/deuda, estados financieros, etc."),
]
for k, (clr, txt) in enumerate(legend_items):
    rect(slide, 0.28 + k*4.35, LT+0.08, 0.06, 0.18, clr)
    tb(slide, txt, 0.40 + k*4.35, LT+0.08, 4.0, 0.22,
       size=7.5, clr=RGBColor(60,60,60))


# ─── SAVE ─────────────────────────────────────────────────────────────────────
out = r"C:\Users\nrapisardi\Desktop\Proceso_Revision_Financiera.pptx"
prs.save(out)
print(f"✅  Guardado en: {out}")
