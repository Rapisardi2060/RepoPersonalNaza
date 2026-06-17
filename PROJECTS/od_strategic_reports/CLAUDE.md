# OD Strategic Reports — CLAUDE.md

Reporte estratégico automático Open Data Sellers. Genera análisis McKinsey C-level para
audiencia ejecutiva. Completamente independiente de `od_daily_report`.

---

## Qué hace este proyecto

Genera un reporte HTML de análisis estratégico con enfoque McKinsey para C-level usando:
- Datos frescos de BigQuery (BT_MP_CREDITS_CREDIT_DETAIL)
- Claude CLI (`claude --print`) para análisis inteligente y generación de HTML
- Grid para distribución con link permanente
- Slack para notificación con métricas clave

**Cadencia:**
- **Weekly**: Lunes 08:00 → análisis de la semana anterior (Lun–Dom)
- **Monthly**: Día 1 de cada mes 08:00 → análisis del mes anterior con YoY

---

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `run_analysis.py` | Script principal — BQ + Claude + Grid + Slack |
| `run_scheduled.ps1` | Launcher del Task Scheduler (con network wait + retry) |
| `run_weekly.bat` | Ejecución manual semanal |
| `run_monthly.bat` | Ejecución manual mensual |
| `RECREAR_TAREAS.bat` | Recrear ambas tareas si desaparecen |
| `.env` | Slack webhook + Grid doc IDs |
| `config/weekly_task.xml` | XML Task Scheduler semanal |
| `config/monthly_task.xml` | XML Task Scheduler mensual |
| `latest_weekly.html` | Último reporte semanal generado |
| `latest_monthly.html` | Último reporte mensual generado |

**Wrappers sin espacios** (requerido por schtasks.exe):
- `C:\Users\nrapisardi\od_strategic_weekly.bat`
- `C:\Users\nrapisardi\od_strategic_monthly.bat`

---

## Cómo correr manualmente

```bat
cd "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_strategic_reports"
run_weekly.bat      :: analiza semana anterior
run_monthly.bat     :: analiza mes anterior
```

Con fecha específica (override):
```bat
python run_analysis.py --mode monthly --date 2026-04-01
python run_analysis.py --mode weekly  --date 2026-04-07
```

---

## Task Scheduler

**Tareas:** `OD Strategic Report Weekly` y `OD Strategic Report Monthly`

Verificar:
```powershell
schtasks /Query /TN "OD Strategic Report Weekly"  /FO LIST
schtasks /Query /TN "OD Strategic Report Monthly" /FO LIST
```

Si desaparecen: correr `RECREAR_TAREAS.bat`

---

## Grid (links permanentes)

Los doc_id se populan automáticamente en `.env` en la primera ejecución de cada modo.
Después, cada ejecución sube una nueva versión al mismo doc (misma URL).

- Weekly:  `GRID_WEEKLY_DOC_ID`  en `.env`
- Monthly: `GRID_MONTHLY_DOC_ID` en `.env`

---

## Flujo interno de run_analysis.py

1. Calcular período (weekly: Mon–Dom anterior / monthly: mes anterior)
2. Ejecutar BQ query para período actual + comparación + YoY (solo monthly)
3. Formatear datos como texto estructurado
4. Llamar `claude --print` con los datos + prompt McKinsey → genera HTML
5. Guardar HTML localmente (`latest_weekly.html` o `latest_monthly.html`)
6. Upload a Grid (crea doc en primera ejecución, actualiza versión en siguientes)
7. Slack: notificación con métricas por país + link Grid

---

## Diseño McKinsey (reglas del prompt)

- **Overview**: situación + 3 takeaways (sin gráficos)
- **Por país**: 3 KPIs + 1 gráfico + insight box
- **KPIs balanceados**: amount ($$) y usuarios con igual peso
  - KPI 1: OD Amount total
  - KPI 2: OD Users / Penetración
  - KPI 3: Ticket promedio (conecta ambas dimensiones)
- **Gráfico** = hace irrefutable la conclusión del headline
- **Insight box** = cierra con el "so what" estratégico
- **Títulos** = conclusiones, no descripciones

---

## Dependencias

```
anthropic    (instalado — no usado directo, Claude via CLI)
google-cloud-bigquery
requests
```

Claude CLI: `claude --print` (autenticado vía Claude Code)

---

## Diagnóstico

- Log: `run_log.txt`
- Si Claude genera HTML malformado: revisar `latest_weekly.html` o `latest_monthly.html`
- Si BQ falla: verificar VPN MELI activa
- Si Grid falla: verificar VPN MELI activa
- Si Slack falla: verificar webhook en `.env`

---

## Historial de cambios

| Fecha | Cambio |
|-------|--------|
| 2026-04-06 | Proyecto creado. Claude CLI (`claude --print`) para generación dinámica de HTML McKinsey. |
