---
name: od_daily_report — arquitectura actual (manual shortcut + toast)
description: Arquitectura post-2026-05-11: Task Scheduler abolido, shortcut desktop + toast reminder lunes 13:00
type: project
originSessionId: 05986235-7e0f-480c-a5cd-ba46290a70fa
---
## Arquitectura actual (desde 2026-05-11)

**Causa raíz de fallas recurrentes identificada:** cuando el laptop despierta tarde, Task Scheduler dispara todas las tareas OD simultáneamente. El antivirus/MDM corporativo detecta múltiples PowerShell arrancando juntos y los mata con SIGBREAK (0xC000013A). Todos los fixes anteriores actuaban dentro del proceso; el proceso era matado antes de llegar a esa lógica.

**Decisión final:** eliminar el scheduler complejo. Reemplazar con shortcut manual + toast reminder mínimo.

---

## Componentes activos

| Componente | Path / Nombre | Detalle |
|---|---|---|
| Script de ejecución | `run_manual.bat` | Output visible en terminal, pausa al final, abre HTML si OK |
| Shortcut desktop | `C:\Users\nrapisardi\Desktop\OD Report Semanal.lnk` | Doble-click → terminal → reporte → Slack |
| Toast reminder | `config\toast_reminder.ps1` | PowerShell nativo, sin dependencias |
| Tarea Task Scheduler | `OD Report - Recordatorio Lunes` | Solo muestra toast lunes 13:00, timeout 1 min, sin Python |

## Tareas deshabilitadas (no borradas)
- `OD Daily Report` — deshabilitada
- `OD Daily Report - Health Check` — deshabilitada

## Grid y distribución
- **Grid doc_id:** `01KN00VWYR1MH0A4DHPY30JH7N` (link permanente, mismo siempre)
- **GCS:** `gs://meli-bi-data-tmp/nrapisardi/od-daily-report/latest_report.html`
- **Slack:** notificación automática desde `ReporteSellersOD.py`

## Flujo de ejecución manual
1. Lunes 13:00 → toast Windows aparece en pantalla
2. Usuario va al desktop → doble-click en `OD Report Semanal`
3. Terminal abre → Python corre con output visible en tiempo real
4. Al terminar: `[OK] Reporte enviado exitosamente a Slack.` → HTML se abre automáticamente
5. Terminal queda abierta hasta que el usuario presione Enter

## Para correr ad hoc
Doble-click en `OD Report Semanal` en el desktop, o desde terminal:
```
cd "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"
python ReporteSellersOD.py
```

## Toggle Plan basis (vigente)
Botón **"Plan: USD×FX"** ↔ **"Plan: LC fijo"** aparece en DOS lugares por site:
1. Sección VS PLAN (header)
2. Header de "Detalle Mensual - Monto" (agregado 2026-06-01)

Ambos botones están sincronizados (clase `plan-toggle-{site_id}`): un click alterna los dos a la vez.
- Aparece cuando `plan_data` (CSV USD) está cargado
- Si también hay `plan_data_lc_native` (CSV LC), las celdas vs Plan muestran el valor alternativo
- CSVs requeridos en `~/Downloads/`: `Plan 2026 - Cross Site [Sellers] - Sellers USD.csv` y `LC Download - Hoja 1.csv`
