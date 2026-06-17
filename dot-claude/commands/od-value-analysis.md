---
description: Skill de contexto completo para el proyecto OD Value Analysis (Open Data Long Term Analysis) — MLB v26 + MLM v1. Carga el modelo mental, definiciones de grupos G1-G4, taxonomía de productos, parámetros calibrados del simulador, lógica de queries BQ, y patrones para generar nuevas iteraciones del dashboard.
---

# OD Value Analysis — Guía Completa de Contexto e Iteración

Este skill carga todo el contexto del proyecto **Open Data Long Term Analysis** para que puedas entender el dashboard, interpretar sus datos correctamente, y generar nuevas versiones.

---

## 1. ¿Qué es este proyecto?

Análisis estratégico C-suite que responde una pregunta: **¿Qué impacto real tiene el canal Open Data (Mar Abierto) sobre el crédito de largo plazo en MercadoLibre?**

Open Data = Mar Abierto (MA) = canal donde usuarios sin historial crediticio (Usuarios Z) reciben una evaluación de crédito. Cuando son aprobados, el evento se llama **Encendido**.

La tesis central: los usuarios encendidos en OD que toman crédito contribuyen de forma significativa y creciente al portafolio de Consumer Credits (BNPL + PL), tanto en originaciones como en cartera activa.

**Hipótesis Central VALIDADA** en 5 dimensiones: adopción, incrementalidad, retención, originaciones y cartera activa.

---

## 2. Taxonomía de Productos (CRÍTICO — no usar FLAG_PERSONAL_LOAN)

Usar siempre `CRD_PRODUCT_ID` de `BT_MP_CREDITS_CREDIT_DETAIL`.

### MLB (Brasil)
| Producto | CRD_PRODUCT_ID | Clasificación |
|----------|---------------|---------------|
| Personal Loan | `PER_CON_MLB_1` | PL |
| BNPL/Open Market | `MA_CON_MLB`, `CON_MLB_1`, `MICRO_MA_CON_MLB`, `MICRO_CON_MLB` | BNPL |
| Dinero Express | `CON_MLB_DE` | **EXCLUIDO** |

### MLM (México)
| Producto | CRD_PRODUCT_ID | Clasificación |
|----------|---------------|---------------|
| Personal Loan | `PER_CON_MLM_1` | PL |
| BNPL/Open Market | `MA_CON_MLM`, `MICRO_MA_CON_MLM` | BNPL (incluir ambos) |
| Dinero Express | `CON_MLM_DE` | **EXCLUIDO** |

**Error histórico corregido en v21:** jamás filtrar `BT_MP_CREDITS_PROPOSAL_DETAIL` por fecha al hacer JOIN en `all_originators` — ese filtro descartaba el 56% de créditos.

---

## 3. Clasificación de Originadores — Grupos G1 a G4

Todo originador de crédito se clasifica en grupos mutuamente excluyentes según su historia con Mar Abierto (lookback configurable: Histórico/L24M/L12M/L6M):

| Grupo | Color | Definición | Fuente |
|-------|-------|-----------|--------|
| **G1** | Verde | MA aprobado → crédito tomado en ≤30 días | `CRD_OFFER_TYPE='OPEN MARKET'` en PROPOSAL_DETAIL |
| **G2** | Dorado | MA aprobado → crédito tomado >30 días después | Ídem, con lag >30d |
| **G3** | Naranja | Rechazado en MA + recibió PRESCORED en ≤90d | `FLAG_CC_TRAFICO=1, FLAG_CC_ENCENDIDOS_MA=0` + PS offer ≤90d |
| **G4** | Gris/Azul | Sin historia MA en la ventana de lookback | Complemento |

**Hallazgos clave (datos BQ Apr-2026):**
- **BNPL**: G1=4-6%, G2=38-47% (Histórico) → casi 1 de 2 originadores tuvo historia OD
- **PL**: G1≈0%, G2=32-43%, G4=57-68% → PL mayormente independiente del canal MA
- **G3**: <0.1% en ambos productos — aporte cuasi nulo (OD Genuino ≤D30 es la conexión real)

---

## 4. Definiciones Clave de Negocio

- **OD Genuino**: crédito tomado en ≤D30 post-encendido (G1). >D30 = atribución dudosa (posible Prescored).
- **Encendido** (FLAG_CC_ENCENDIDOS_MA=1): usuario aprobado en OD. Diferente de tráfico (FLAG_CC_TRAFICO=1).
- **Adopción D30**: % de encendidos que toman su primer crédito en ≤30 días del encendido.
- **Usuario Z**: sin score crediticio previo (Rating=SD en tablas de scoring). Son el target de inclusión financiera.
- **Prescored (PS)**: oferta proactiva que llega a usuarios vía push/app, sin pasar por OD.
- **Incrementalidad**: si Prescored "recupera" a los rechazados en OD. La evidencia dice que NO en ≤30d (solo 2-3% se recupera inmediatamente; el 24% a 12M es recuperación tardía que ya pasó por otras vías).

---

## 5. Tablas BQ Principales

| Tabla | Uso |
|-------|-----|
| `BT_MP_CREDITS_CREDIT_DETAIL` | Clasificación PL/BNPL (CRD_PRODUCT_ID), cartera activa (CRD_CREDIT_FINISH_DATE_ID) |
| `BT_MP_CREDITS_PROPOSAL_DETAIL` | Historia MA — tipo oferta (OPEN MARKET/PRESCORED), aprobaciones/rechazos |
| `DM_MP_CRD_OPEN_DATA_DASHBOARD` | Funnel OD user-level (FLAG_CC_TRAFICO, FLAG_CC_ENCENDIDOS_MA) |
| `DM_MP_OPEN_DATA_GROUPED` | Funnel CC agregado |

**Billing:** `meli-bi-data` · **Timeout Python:** 1800s

---

## 6. Parámetros del Simulador (calibrados en BQ)

### MLB (Brasil) — parámetros base
```
Evaluaciones/mes:  ~960K
Approval rate:     ~50.3%  → ~483K encendidos/mes (Mar-26)
Adopción D30:      ~28-30% (cohortes recientes muestran desaceleración)
Originadores/mes:  ~136-145K
CC_TICKET:         $74 USD (primer crédito)
CC_RECURRENCE:     M12 = 12.4x, M24 = 18.3x
PL cross-sell:     adopción M12=11.5%, ticket=$250, 3.8 créditos/user a 12M
Sliders:           ±15pp de adopción y aprobación
Ventanas:          3M / 6M / 12M / 24M × $ o Users
```

### MLM (México) — parámetros base (calibrados Mayo 2026)
```
Evaluaciones/mes:  ~720K
Approval rate:     ~37.5%  → ~270K encendidos/mes
Adopción D30:      ~27% (Feb-26: 29-30%, convergiendo con MLB)
Originadores/mes:  ~73K
CC_TICKET:         $34.12 USD
CC_RECURRENCE:     M12 = 10.27x, M24 = 15.19x
PL cross-sell:     adopción M12=12.81%, M24=23.23%, ticket=$85.03, 5.19 créditos/user a 12M
Productos BNPL:    MA_CON_MLM (activo) + MICRO_MA_CON_MLM (legacy, incluir)
```

**Valor de +1pp de adopción:**
- MLB: ~4.800 originadores incrementales/mes
- MLM: ~2.700 originadores incrementales/mes

---

## 7. Estructura del Dashboard (v26 MLB / v1 MLM)

```
Navbar → versión + fecha
SideNav → 8 secciones navegables

01 · Executive Summary
    4 KPIs + Hipótesis Central + 5 argumentos de cadena de evidencia

02 · Incrementalidad (sec. 05)
    Retención Post-Rechazo (visible)
    + Análisis incremental PS (desplegable)
    + Tabla comparativa 12M vs 30d (desplegable)
    + Adopción+Retención D0-D30 (desplegable)

03 · Máquina de Conversión (sec. 03, cohorts)
    Heatmap cohortes (desplegable)
    cohSplit (desplegable)

04 · Originaciones por Universo (sec. 04)
    Chart A — % stacked G1/G2/G3/G4 (visible)
    Chart A2 — valores absolutos (desplegable)
    Chart C — Cartera Activa (visible)

05 · Simulador de Impacto (sec. 07)
    Sliders adopción/aprobación ±15pp
    Toggle PL cross-sell
    Matriz de sensibilidad −10/+10pp

06 · Efecto Compuesto (sec. 06, todo desplegable)
    Recurrencia, portfolio, layering

07 · Escala/PMF
    firstTimeMLB visible, resto desplegable

08 · Usuarios Z
    Completamente desplegable
```

---

## 8. Cómo Generar una Nueva Iteración

### Actualizar datos existentes
Los datos del Chart A (Originaciones) están como objetos JS hardcodeados en el HTML. Buscar los objetos de datos y reemplazar arrays `g1[]`, `g2[]`, `g3[]`, `g4[]` con los nuevos valores de BQ.

### Agregar un nuevo mes de datos
1. Correr query de originaciones (ver sección 9) con rango actualizado
2. Modificar el array de `labels` (meses) y los arrays `g1/g2/g3/g4` en el HTML
3. Actualizar el navbar-badge con la nueva fecha y versión (`vXX`)
4. Subir con `/grid-sharing:grid` para generar URL compartible

### Agregar una nueva sección
Patrón del HTML:
```html
<section id="nueva-seccion" class="section">
  <div class="section-header">
    <div class="section-tag">Seccion XX · Nombre</div>
    <div class="section-title">Título</div>
    <div class="section-subtitle">Subtítulo</div>
  </div>
  <!-- contenido -->
</section>
```
Y agregar en el `sidenav`:
```html
<a href="#nueva-seccion">XX · Nombre</a>
```

### Para contenido desplegable
```html
<button class="collapsible-btn" onclick="toggleCollapsible(this,['chartId'])">
  <span class="collapsible-arrow">▶</span> Texto del botón
</button>
<div class="collapsible-content" id="chartId" style="display:none">
  <!-- contenido -->
</div>
```

---

## 9. Query de Clasificación (Originaciones — patrón base)

```sql
-- Clasificación G1/G2/G3/G4 para originadores
WITH lookback_approvals AS (
  SELECT DISTINCT
    p.CUS_CUST_ID_BORROWER,
    MIN(p.CRD_PROP_CREATION_DATE_ID) AS first_approval_date
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_PROPOSAL_DETAIL` p
  WHERE p.CRD_OFFER_TYPE = 'OPEN MARKET'
    AND p.CRD_PROP_ANSWER = 'APPROVED'
    AND p.LOC_SITE_ID IN ('MLB')  -- o 'MLM'
    -- NO filtrar por fecha aquí (error histórico v21)
  GROUP BY 1
),
lookback_rejected AS (
  SELECT DISTINCT CUS_CUST_ID
  FROM `meli-bi-data.WHOWNER.DM_MP_CRD_OPEN_DATA_DASHBOARD`
  WHERE FLAG_CC_TRAFICO = 1
    AND FLAG_CC_ENCENDIDOS_MA = 0
    AND LOC_SITE_ID = 'MLB'
),
ps_after_rejection AS (
  SELECT DISTINCT
    r.CUS_CUST_ID,
    MIN(p.CRD_PROP_CREATION_DATE_ID) AS ps_date
  FROM lookback_rejected r
  JOIN `meli-bi-data.WHOWNER.BT_MP_CREDITS_PROPOSAL_DETAIL` p
    ON r.CUS_CUST_ID = p.CUS_CUST_ID_BORROWER
  WHERE p.CRD_OFFER_TYPE = 'PRESCORED'
  GROUP BY 1
),
originators AS (
  SELECT
    c.CUS_CUST_ID_BORROWER,
    c.CRD_CREDIT_CREATION_DT_ID AS credit_date,
    CASE
      WHEN c.CRD_PRODUCT_ID = 'PER_CON_MLB_1' THEN 'PL'
      WHEN c.CRD_PRODUCT_ID IN ('CON_MLB_DE') THEN 'EXCLUDED'
      ELSE 'BNPL'
    END AS product_type
  FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL` c
  WHERE c.CRD_CREDIT_CREATION_DT_ID BETWEEN DATE('2025-04-01') AND DATE('2026-03-31')
    AND c.LOC_SITE_ID = 'MLB'
    AND c.CRD_CREDIT_TYPE = 'CONSUMER'
),
classified AS (
  SELECT
    o.*,
    CASE
      WHEN a.CUS_CUST_ID_BORROWER IS NOT NULL
           AND DATE_DIFF(o.credit_date, a.first_approval_date, DAY) BETWEEN 0 AND 30
        THEN 'G1'
      WHEN a.CUS_CUST_ID_BORROWER IS NOT NULL
        THEN 'G2'
      WHEN r.CUS_CUST_ID IS NOT NULL
           AND ps.CUS_CUST_ID IS NOT NULL
           AND DATE_DIFF(ps.ps_date, o.credit_date, DAY) <= 90
        THEN 'G3'
      ELSE 'G4'
    END AS grupo
  FROM originators o
  LEFT JOIN lookback_approvals a ON o.CUS_CUST_ID_BORROWER = a.CUS_CUST_ID_BORROWER
  LEFT JOIN lookback_rejected r ON o.CUS_CUST_ID_BORROWER = r.CUS_CUST_ID
  LEFT JOIN ps_after_rejection ps ON o.CUS_CUST_ID_BORROWER = ps.CUS_CUST_ID
  WHERE o.product_type != 'EXCLUDED'
)
SELECT
  FORMAT_DATE('%Y-%m', credit_date) AS month,
  product_type,
  grupo,
  COUNT(DISTINCT CUS_CUST_ID_BORROWER) AS originators
FROM classified
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

---

## 10. Archivos del Proyecto

| Archivo | Descripción |
|---------|-------------|
| `open_data_value_analysis.html` | Dashboard MLB (Brasil) — v26, abr-2026 |
| `open_data_value_analysis_mlm.html` | Dashboard MLM (México) — v1, abr-2026 |
| `bnpl-cha-vs-z-mlm.html` | Análisis CHA vs Usuario Z para MLM |
| `z-share-mlm-6m.html` | Share análisis OD MLM a 6 meses |

**Links Grid (URL permanente):**
- MLB: `https://grid.adminml.com/d/01KP6DW5R1ZS4SV7Q6T341S1Y7/view`
- MLM: `https://grid.adminml.com/d/01KQW467T47AS0TWPC8ZTSW3QP/view`

---

## 11. Flujo de Trabajo para Iteraciones

1. **Obtener datos frescos** → `/data-catalog` para validar tablas + `/bigquery-meli` para correr queries
2. **Actualizar HTML** → editar objetos JS de datos (buscar `g1:`, `g2:`, `g3:`, `g4:`)
3. **Actualizar versión** → cambiar `navbar-badge` con nueva fecha y `vXX`
4. **Publicar** → `/grid-sharing:grid` para subir y obtener URL permanente

**Para análisis adicionales:**
- Consultar AVA (`mcp__ava__consultar_ava`) para métricas de portfolio, TPV, MABs/MASs
- Los parámetros del simulador son calibrables — los actuales son observados de BQ, no supuestos

---

## 12. Errores Comunes a Evitar

| Error | Correcto |
|-------|---------|
| Usar `FLAG_PERSONAL_LOAN` para clasificar PL | Usar `CRD_PRODUCT_ID = 'PER_CON_MLB_1'` |
| Filtrar PROPOSAL_DETAIL por fecha al clasificar originadores | Sin filtro de fecha en el JOIN de historia MA |
| Incluir `CON_MLB_DE` / `CON_MLM_DE` en BNPL | Excluirlos explícitamente |
| Llamar "MA" a Mercado Adelanto | MA = Mar Abierto = Open Data |
| OPF (Open Finance) en MLM | OPF no existe en México, solo en Brasil |
| Usar `CRD_PROP_MODALITY_ID` para filtrar LS | Usar `CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA'` |

---

Tenés el contexto completo del proyecto. Podés pedirme:
- Actualizar datos en el HTML con resultados de BQ
- Agregar nuevas secciones o visualizaciones
- Generar queries para análisis específicos
- Interpretar números del dashboard
- Crear una versión nueva del simulador con parámetros actualizados