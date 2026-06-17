# Replication Kit — Cohort Analysis Dashboard & PPTX

Carpeta con todo lo necesario para replicar este tipo de análisis cohort con nuevos datos.

---

## Archivos del kit

| Archivo | Descripción |
|---|---|
| `README.md` | Este archivo |
| `data_schema.json` | Esquema y ejemplo mínimo del formato de datos esperado |
| `gen_slides_template.py` | Script para generar el PPTX (carga datos desde JSON) |
| `cohort_analysis_template.html` | Dashboard HTML interactivo (Plotly.js, light mode) |

Los scripts de producción actuales están en el nivel superior de la carpeta `Analisis Pay To Learn MLM/`.

---

## Pipeline completo

```
datos_nuevos.json
      │
      ▼
gen_slides_template.py   →  Cohort_Analysis_XXXXX.pptx  (para Google Slides)
      │
      └─ (usa Plotly + kaleido para renderizar charts como PNG)

cohort_analysis_template.html  →  abrir en browser  (dashboard interactivo)
```

---

## Cómo adaptar para un nuevo análisis

### 1. Preparar los datos

Crear un archivo `datos_nuevos.json` siguiendo el esquema en `data_schema.json`.

Estructura clave:
- **Cohorts**: strings `"YYYYMM"` (ej: `"202501"`)
- **MOB**: Month on Book, índice de posición (0 = mes de originación)
- **Profit datasets**: valor numérico por cada MOB (USD acumulado por usuario)
- **Retention datasets**: porcentaje (0–100) o `null` si no hay dato aún

### 2. Generar el PPTX

```bash
python gen_slides_template.py --data datos_nuevos.json --out Mi_Presentacion.pptx
```

O editar directamente la variable `DATA_FILE` al inicio del script.

### 3. Ajustar comparaciones

En `gen_slides_template.py`, la sección `## SLIDES` define qué slides se generan.
Cada slide es un llamado a `solo_slide()` o `comparison_slide()`.

Cambiar los `key` de cada figura para que apunten a los datasets del nuevo JSON.

### 4. Dashboard HTML

Reemplazar los bloques de datos en `cohort_analysis_template.html` (marcados con
`// ── DATA: reemplazar con nuevos valores ──`) con los nuevos arrays.

---

## Convenciones de diseño

### Colores base
| Rol | Hex |
|---|---|
| Fondo slides | `#1A1A2E` (dark) |
| Acento principal | `#FFE600` (amarillo MeLi) |
| Break-even line | `#E08000` (amber, visible en fondo blanco) |
| Grid charts | `#e8e8e8` |
| Chart background | `#fafafa` |

### Paletas de cohorts (profit)
Cada dataset usa un gradiente de dos colores via `lerp_color(c1, c2, t, alpha)`.
Los pares usados en este análisis:
- Todos: `#4A90E2` → `#E24A4A`
- Aprobados Z: `#27AE60` → `#2ECC71`
- Rechazados Z: `#E74C3C` → `#E8967A`

### Tamaño de imágenes exportadas
- Slide solo (full): 1600×680 px
- Slide comparativo (half): 900×640 px

---

## Dependencias

```
plotly
kaleido
python-pptx
```

Instalar con:
```bash
pip install plotly kaleido python-pptx
```

---

## Cálculos importantes

### Max MOB por cohort
Para saber hasta qué MOB tiene datos reales un cohort dado el mes actual:
```python
CURRENT_YM = current_year * 12 + current_month   # ej: 2026*12 + 2 = Feb 2026
max_mob = CURRENT_YM - (int(cohort[:4]) * 12 + int(cohort[4:])) - 1
```
Esto evita que las curvas muestren colas planas con el último valor repetido.

### Forecast (para métricas de negocio)
```python
forecast = acumulado_real * (dias_totales_mes / dias_transcurridos)
```

### MoM
```python
mom = (forecast_mes_actual - total_mes_anterior) / total_mes_anterior * 100
```
