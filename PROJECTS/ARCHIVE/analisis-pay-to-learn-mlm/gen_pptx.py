from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.5)

YELLOW = RGBColor(0xFF, 0xE6, 0x00)
BLACK  = RGBColor(0x11, 0x11, 0x11)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
GRAY   = RGBColor(0x77, 0x77, 0x77)
LGRAY  = RGBColor(0xF5, 0xF5, 0xF5)
GREEN  = RGBColor(0x1E, 0x8E, 0x3E)
RED    = RGBColor(0xC5, 0x22, 0x1F)
DKGRAY = RGBColor(0x33, 0x33, 0x33)
HDR_BG = RGBColor(0x22, 0x22, 0x22)
CTRL_BG = RGBColor(0x90, 0xCA, 0xF9)
G2_BG   = RGBColor(0xF4, 0x8F, 0xB1)
G3_BG   = RGBColor(0xFF, 0xF1, 0x76)

def blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

def add_rect(slide, l, t, w, h, fill=None, line_color=None):
    s = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    else:
        s.fill.background()
    if line_color:
        s.line.color.rgb = line_color
        s.line.width = Pt(0.5)
    else:
        s.line.fill.background()
    return s

def add_text(slide, text, l, t, w, h, size=12, bold=False,
             color=None, align=PP_ALIGN.LEFT):
    if color is None:
        color = BLACK
    txb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf  = txb.text_frame
    tf.word_wrap = True
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    return txb

def yellow_bar(slide, t=0.0, h=0.07):
    add_rect(slide, 0, t, 13.33, h, fill=YELLOW)

def cell(slide, text, l, t, w, h, bg=None, fc=None, size=10,
         bold=False, align=PP_ALIGN.CENTER):
    if fc is None:
        fc = DKGRAY
    add_rect(slide, l, t, w, h,
             fill=bg if bg else WHITE,
             line_color=RGBColor(0xCC, 0xCC, 0xCC))
    pad = 0.04
    add_text(slide, text, l+pad, t+pad, w-pad*2, h-pad*2,
             size=size, bold=bold, color=fc, align=align)

# ── SLIDE 1: Portada ──────────────────────────────────────────────────────────
s1 = blank_slide(prs)
add_rect(s1, 0, 0, 13.33, 7.5, fill=RGBColor(0x1A, 0x1A, 0x1A))
yellow_bar(s1, 7.43, 0.07)
yellow_bar(s1, 0, 0.07)
add_text(s1, "TEST JOURNEY DE TASAS OD",
         0.5, 2.2, 12.33, 1.2, size=40, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(s1, "MLM  |  Cuotas Fijas  |  Febrero 2026",
         0.5, 3.5, 12.33, 0.6, size=22, color=YELLOW, align=PP_ALIGN.CENTER)
add_text(s1, "Resultados de Originacion y Rentabilidad por Sendero de Tasas",
         0.5, 4.2, 12.33, 0.5, size=14,
         color=RGBColor(0xAA, 0xAA, 0xAA), align=PP_ALIGN.CENTER)

# ── SLIDE 2: Diseno del test ──────────────────────────────────────────────────
s2 = blank_slide(prs)
yellow_bar(s2, 0, 0.07)
add_text(s2, "Diseno del Test",
         0.4, 0.12, 12.5, 0.4, size=10, color=GRAY)
add_text(s2, "Que probamos?",
         0.4, 0.5, 12.5, 0.55, size=24, bold=True, color=BLACK)

ctx = [
    "- Cohortes Agosto y Septiembre 2025, usuarios nuevos ingresados por Mar Abierto (modalidad MxP)",
    "- Objetivo: entender como varia el comportamiento y la rentabilidad segun el camino de tasas al primer repricing",
    "- El testeo arranca en Noviembre con el primer repricing (~2-3 meses de vida del credito)",
]
for i, txt in enumerate(ctx):
    add_text(s2, txt, 0.5, 1.15 + i*0.35, 12.3, 0.32, size=11.5, color=DKGRAY)

COL_W = [3.2, 3.2, 3.2]
COL_L = [0.55, 3.9, 7.25]
T0 = 2.3
RH = 0.5

groups = ["Grupo 1  Control BAU", "Grupo 2  Tratamiento", "Grupo 3  Tratamiento"]
bgs    = [CTRL_BG, G2_BG, G3_BG]
descs  = [
    "Tasa Repeat estandar\nal primer repricing",
    "Tasa Repeat + 20 puntos\nflat por 7/12 meses",
    "Tasa de Mar Abierto\nmantenida flat 7/12 meses",
]
labels = [
    "Politica vigente sin cambios",
    "Encarece el credito en el\nprimer repricing",
    "Sin repricing: la tasa de\nentrada no sube",
]
lbgs = [RGBColor(0xE3,0xF2,0xFD), RGBColor(0xFC,0xE4,0xEC), RGBColor(0xFF,0xF9,0xC4)]

for j in range(3):
    cell(s2, groups[j], COL_L[j], T0, COL_W[j], RH*0.7,
         bg=bgs[j], fc=BLACK, size=11, bold=True)
    cell(s2, descs[j],  COL_L[j], T0+RH*0.7, COL_W[j], RH*1.15,
         bg=WHITE, fc=DKGRAY, size=11)
    cell(s2, labels[j], COL_L[j], T0+RH*1.85, COL_W[j], RH,
         bg=lbgs[j], fc=GRAY, size=10)

add_text(s2, "~56,300 usuarios totales  |  Cohorte Septiembre 2025",
         0.5, 6.8, 12.33, 0.35, size=10, color=GRAY, align=PP_ALIGN.CENTER)

# ── SLIDE 3: Resultados globales ──────────────────────────────────────────────
s3 = blank_slide(prs)
yellow_bar(s3, 0, 0.07)
add_text(s3, "Resultados Generales  -  Cohorte Septiembre 2025",
         0.4, 0.12, 12.5, 0.4, size=10, color=GRAY)
add_text(s3, "Mantener la tasa plana genera mas rentabilidad con perdida minima de volumen",
         0.4, 0.5, 12.5, 0.6, size=21, bold=True, color=BLACK)

hdrs = ["", "Volumen Originado", "vs Control", "Rentabilidad Acumulada", "vs Control"]
cws  = [2.2, 2.1, 1.9, 2.9, 1.9]
cls_ = [0.4, 2.65, 4.8, 6.75, 9.7]
T0   = 1.3
RH   = 0.56

for j, (h, cw, cl) in enumerate(zip(hdrs, cws, cls_)):
    cell(s3, h, cl, T0, cw, RH*0.72, bg=HDR_BG, fc=WHITE, size=10, bold=True)

rows3 = [
    ("Control BAU",       "15.0 M", "-",    "933 K",  "-",    CTRL_BG),
    ("Grupo 2  BAU +20",  "14.5 M", "-3%",  "878 K",  "-6%",  G2_BG),
    ("Grupo 3  OD Flat",  "14.4 M", "-4%",  "1.1 M",  "+17%", G3_BG),
]
for i, (name, vol, dv, dvc, dd, bg) in enumerate(rows3):
    rt = T0 + RH*0.72 + i*RH
    for j, (v, cw, cl) in enumerate(zip([name,vol,dv,dvc,dd], cws, cls_)):
        hl = (i==2 and j in [3,4])
        fc = GREEN if hl else (RED if v.startswith("-") and v != "-" else DKGRAY)
        cbg = bg if j==0 else (RGBColor(0xE8,0xF5,0xE9) if hl else WHITE)
        cell(s3, v, cl, rt, cw, RH, bg=cbg, fc=fc, size=11, bold=hl)

add_rect(s3, 0.4, 3.6, 12.53, 0.85,
         fill=RGBColor(0xFF,0xF8,0xE1), line_color=YELLOW)
add_text(s3,
    "Con solo -4% de volumen, la estrategia OD Flat genera +17% de rentabilidad acumulada. "
    "La elasticidad es media-baja (~-0.4): los usuarios no abandonan aunque la tasa no baje.",
    0.55, 3.67, 12.2, 0.7, size=12, color=DKGRAY)

add_text(s3, "Elasticidad (DVolumen / DTNA)   Diciembre: -0.36  |  Enero: -0.41",
         0.4, 4.6, 12.5, 0.35, size=10, color=GRAY)

# ── SLIDE 4: Por segmento ─────────────────────────────────────────────────────
s4 = blank_slide(prs)
yellow_bar(s4, 0, 0.07)
add_text(s4, "Resultados por Segmento de Riesgo  -  Grupo OD Flat vs. Control",
         0.4, 0.12, 12.5, 0.4, size=10, color=GRAY)
add_text(s4, "El efecto es mas fuerte donde mas importa: usuarios de riesgo medio y alto",
         0.4, 0.5, 12.5, 0.6, size=21, bold=True, color=BLACK)

sh = ["Segmento", "Usuarios", "Caida Volumen", "Ganancia Rentabilidad", "Calidad (mora)", "Mensaje Principal"]
scw = [1.7, 1.3, 1.7, 2.2, 1.9, 3.8]
scl = [0.35, 2.1, 3.45, 5.2, 7.45, 9.4]
T0  = 1.3
RH  = 0.95

for j, (h, cw, cl) in enumerate(zip(sh, scw, scl)):
    cell(s4, h, cl, T0, cw, RH*0.62, bg=HDR_BG, fc=WHITE, size=10, bold=True)

seg_rows = [
    ("Riesgo Bajo",  "4,200",  "+5%",  "+7%",  "Sin diferencia significativa",
     "Subir tasa a buenos usuarios no genera rentabilidad adicional y puede atraer peores perfiles",
     RGBColor(0xE8,0xF5,0xE9)),
    ("Riesgo Medio", "24,800", "-5%",  "+32%", "Mora -10% (mejor calidad)",
     "Alta oportunidad: bajo costo en volumen, gran ganancia en rentabilidad",
     RGBColor(0xFF,0xF9,0xC4)),
    ("Riesgo Alto",  "27,300", "-8%",  "+45%", "Mora -4% (mejor calidad)",
     "Maxima oportunidad: usuarios poco sensibles al precio, rentabilizacion mucho mas rapida",
     RGBColor(0xFF,0xE0,0xB2)),
]
for i, (seg, users, vol, rent, mora, msg, bg) in enumerate(seg_rows):
    rt = T0 + RH*0.62 + i*RH
    vals = [seg, users, vol, rent, mora, msg]
    for j, (v, cw, cl) in enumerate(zip(vals, scw, scl)):
        is_rent = (j==3)
        cbg = bg if j in [0,5] else WHITE
        fc = GREEN if is_rent else DKGRAY
        cell(s4, v, cl, rt, cw, RH, bg=cbg, fc=fc, size=10, bold=is_rent)

# ── SLIDE 5: Mensajes clave ───────────────────────────────────────────────────
s5 = blank_slide(prs)
yellow_bar(s5, 0, 0.07)
add_text(s5, "Mensajes Clave",
         0.4, 0.12, 12.5, 0.4, size=10, color=GRAY)
add_text(s5, "Que nos dice el test?",
         0.4, 0.5, 12.5, 0.55, size=26, bold=True, color=BLACK)

msgs = [
    ("1", "Mantener la tasa plana rentabiliza mas rapido",
     "La estrategia OD Flat genera +17% de rentabilidad acumulada con solo -4% de volumen. "
     "Para usuarios de riesgo medio y alto el efecto es mucho mas pronunciado (+32% y +45%)."),
    ("2", "Los usuarios riesgosos son poco sensibles al precio",
     "La elasticidad es baja (~-0.4): aunque la tasa no baje, los usuarios siguen originando. "
     "Esto habilita politicas de tasa mas agresivas sin sacrificar escala de originacion."),
    ("3", "La politica no aplica igual para todos los segmentos",
     "Para usuarios de riesgo bajo el efecto es marginal y puede generar seleccion adversa. "
     "El foco debe estar en riesgo medio y alto, donde el trade-off volumen/rentabilidad es claro."),
]
for i, (num, title, body) in enumerate(msgs):
    T = 1.3 + i * 1.75
    add_rect(s5, 0.35, T+0.04, 0.55, 0.55, fill=YELLOW)
    add_text(s5, num, 0.35, T+0.04, 0.55, 0.55, size=22, bold=True,
             color=BLACK, align=PP_ALIGN.CENTER)
    add_text(s5, title, 1.05, T, 12.1, 0.5, size=15, bold=True, color=BLACK)
    add_rect(s5, 1.05, T+0.52, 12.1, 0.95, fill=LGRAY,
             line_color=RGBColor(0xDD,0xDD,0xDD))
    add_text(s5, body, 1.15, T+0.57, 11.9, 0.88, size=11.5, color=DKGRAY)

yellow_bar(s5, 7.43, 0.07)

# ── SLIDE 6: Proximos pasos ───────────────────────────────────────────────────
s6 = blank_slide(prs)
yellow_bar(s6, 0, 0.07)
add_text(s6, "Proximos Pasos",
         0.4, 0.12, 12.5, 0.4, size=10, color=GRAY)
add_text(s6, "A donde vamos desde aca?",
         0.4, 0.5, 12.5, 0.55, size=26, bold=True, color=BLACK)

steps = [
    ("Politicas diferenciadas por segmento de riesgo",
     "El comportamiento asimetrico entre grupos sugiere no usar una politica unica. "
     "Disenar matrices distintas para riesgo bajo, medio y alto."),
    ("Explorar tasa intermedia en usuarios de riesgo alto",
     "Una TNA flat intermedia entre OD y Repeat (~169 para Rating H) podria capturar "
     "el upside de rentabilidad con menor impacto en volumen."),
    ("Extender el analisis a Rating Z",
     "El test abre una oportunidad clara para entender el comportamiento de Rating Z "
     "y disenar un journey de tasas especifico para ese segmento."),
    ("Journey de Lineas de Credito",
     "Aplicar los aprendizajes de elasticidad y repricing al Journey de Lineas."),
]
for i, (title, body) in enumerate(steps):
    T = 1.3 + i * 1.45
    add_rect(s6, 0.35, T+0.07, 0.07, 0.4, fill=YELLOW)
    add_text(s6, title, 0.55, T, 12.1, 0.48, size=13, bold=True, color=BLACK)
    add_text(s6, body,  0.55, T+0.49, 12.1, 0.65, size=11, color=DKGRAY)

yellow_bar(s6, 7.43, 0.07)

out = r"c:\Users\nrapisardi\od_daily_report\Test_Journey_Tasas_OD_Summary.pptx"
prs.save(out)
print("OK:", out)
