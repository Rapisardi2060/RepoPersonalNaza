---
name: project-mlm-tc-trafico-landings
description: Presentación C-Level estrategia tráfico TC México — análisis Plata + gaps + canales. Dos versiones en Grid: operativa (11 slides) y CEO Summary (5 slides).
metadata: 
  node_type: memory
  type: project
  originSessionId: 0aec780d-f1c7-47c0-b99b-f10bbc841246
---

Proyecto: **[MLM-TC] Trafico Landings (Plata Model)**

Carpeta local: `C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\[MLM-TC] - Trafico Landings (Plata Model)\`

## Versión operativa (11 slides)
Archivo HTML: `estrategia-tc-q4.html`
Grid doc_id: `01KSWWM5EP9C0AM7JMQT90MT49`
Grid URL: https://grid.adminml.com/d/01KSWWM5EP9C0AM7JMQT90MT49/view

## Versión CEO Executive Summary (5 slides) — 2026-06-08
Archivo HTML: `estrategia-tc-ceo.html`
Grid doc_id: `01KTHF980XBY9SG38YYTBMWWB6`
Grid URL: https://grid.adminml.com/d/01KTHF980XBY9SG38YYTBMWWB6/view
Grid name: "Open Data TC MLM - Executive Summary"

**Slides CEO (5):** Cover · Plata Modelo+Métricas · Gaps vs Plata · Roadmap Capabilities+Políticas de Riesgo · Estrategia de Canal
**Features:** dark/light mode toggle, hub-and-spoke (5 satélites), CSS grid alignment, ETAs en badges, CSS variables para paleta

**Scripts de build/patch (en C:\Temp\):**
- `build_ceo*.py` — reconstrucción completa desde cero (usar cuando hay cambios estructurales)
- `patch_*.py` — ediciones quirúrgicas targetizadas (usar para cambios de texto/CSS puntuales)
- `mp_logo_b64.txt` — logo MP en base64 (extraído del HTML original)

**Why:** Reunión estratégica C-Level sobre estrategia de comunicación a Mar Abierto para TC/BNPL MLM — análisis competitivo vs Plata, gaps de capabilities/políticas/lead-gen, y plan táctico.

**Estructura actual (v9 — 11 slides — 2026-06-03):**
1. Cover — "TC México — Open Data"
2. Mercado MX + Objetivos (MERGED) — izquierda: mosaico 7+6 competidores sin fondo, Plata 62px+432×132px; derecha: 4 objetivos (01-04), fuentes +15%
3. Plata Modelo de negocio — 6 cards 3×2 con franja "Lo que no dicen"
4. Plata Métricas — 6 stats: +3.5M clientes, +200K tarjetas/mes, 8% aprobación, +2.5M solicitudes, ~12% no bancarizados, 30% affluent
5. Gaps vs Plata (macro) — 3 bloques cuadrados (aspect-ratio:1/1) en escalera descendente, fuentes +20%: Capabilities (verde), Políticas y Modelos (amarillo), Lead generation a Mar Abierto (azul)
6. Gaps a nivel capabilities + Pipeline (MERGED) — arriba: gap-list 6 items con badges; abajo: pipeline HTML table con colspan, sección headers Fuera/Dentro del eco, Zs/Navigation/Only buyers. Títulos en amarillo sobre fondo gris.
7. CARATULA SECCIÓN — "¿Qué hace Plata en materia de comunicación a Mar Abierto para evaluación crediticia?" con wave dorado (mismo estilo cover)
8. Canales Plata — hub & spoke pentagonal (5 satélites r=275px): Redes Sociales, TV Abierta, Referidos, Influencers, POM
9. Mapa de canales — 10 canales con barras por tier, badges CONFIRMADO/INFERIDO/PARCIAL
10. Análisis Competitivo — Plata vs MP|Nu|Klar|Stori|Ualá, 8 filas con gap badges rojo/verde
11. Estado actual — "Lo que estamos construyendo" vs "Resta definir"

**Técnica de edición:**
- Usar scripts Python en `C:/Users/nrapisardi/AppData/Local/Temp/patchN.py`
- **NUNCA curl Bash** para upload — los brackets `[MLM-TC]` en el path rompen el globbing (exit code 6)
- Upload Grid: **Python urllib** multipart — ver patrón en patches anteriores
- Logos base64 en los slides: extraídos del HTML original — no tocar directamente
- DOM: usar `re.sub` con `re.DOTALL` para reemplazar secciones completas; regex `.*?</div>` puede cortar mal → preferir reemplazar secciones enteras

**How to apply:** Al retomar, leer el HTML actual con offset/limit antes de editar. Los patches se numeran secuencialmente (patch_tc1.py → patch_tc7.py). Upload siempre con Python urllib.
