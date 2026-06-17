# OD Daily Report — CLAUDE.md

Instrucciones específicas del proyecto. Actualizar después de cada intervención significativa.

---

## Qué es este proyecto

Reporte diario automatizado de originación Open Data Sellers para Brasil (MLB),
México (MLM) y Chile (MLC). Genera HTML con gráficos, forecast y variación MoM
por producto (CF, DE, LS). Se distribuye por Slack y GCS.

---

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `ReporteSellersOD.py` | Script principal (2800+ líneas) |
| `run_scheduled.ps1` | **Launcher del Task Scheduler** — NO renombrar |
| `run_report.bat` | Ejecución manual desde terminal |
| `RECREAR_TAREA.bat` | **Recrear Task Scheduler si desaparece** |
| `latest_report.html` | Output activo (se sobreescribe en cada ejecución) |
| `run_log.txt` | Log completo (Python + gsutil) |
| `config/task_scheduler_backup.xml` | XML de backup de la tarea |
| `.env` | API keys — NO commitear, NO leer innecesariamente |

**Sin wrapper externo** — el scheduler llama `powershell.exe` directamente:
- `Command: powershell.exe`
- `Arguments: -NonInteractive -ExecutionPolicy Bypass -File "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\run_scheduled.ps1"`
- **No existe ni se necesita `od_report_runner.bat`** — eliminada esa dependencia frágil.

**Flujo completo de ejecución:**
1. Task Scheduler dispara `od_report_runner.bat` → llama a `run_scheduled.ps1`
2. PS1 espera red (hasta 3 min, poll DNS cada 15 seg)
3. PS1 ejecuta Python con **1 reintento automático** si falla (espera 3 min entre intentos)
4. Python notifica Slack en caso de error (try/except global en `__main__`)
5. PS1 sube HTML a GCS al final (siempre, aunque Python haya fallado)

---

## Task Scheduler — Estado definitivo

**Tareas activas:**
| Tarea | Horario | Propósito |
|-------|---------|-----------|
| `OD Daily Report` | 13:00 SP | Genera y distribuye el reporte |
| `OD Daily Report - Health Check` | 13:30 SP | Verifica que el reporte corrió OK — alerta Slack si falló |

**Cómo corre:** `powershell.exe` (directo) → `run_scheduled.ps1` → `python ReporteSellersOD.py`

### ⚠️ Por qué la tarea desaparece recurrentemente

Hay DOS causas identificadas:

1. **Acumulación de duplicados**: Cada vez que alguien "configura" el scheduler sin
   verificar primero, crea una nueva tarea con nombre diferente
   (`OD_Daily_Report_Automation`, `OD_Daily_Report`, `OD Daily Report`).
   El problema parece que la tarea "no funciona" cuando en realidad hay 3 compitiendo.

2. **AV/GPO corporativo mata el proceso**: El antivirus o MDM de MELI termina
   el proceso `cmd.exe → python.exe` con exit code `3221225786` (STATUS_CONTROL_C_EXIT).
   Para mitigarlo se cambió a `powershell.exe` en el launcher, que es más confiable
   en entornos corporativos.

### Si la tarea desaparece: correr `RECREAR_TAREA.bat` (NO crear desde cero)

```
cd "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"
RECREAR_TAREA.bat
```

### Si alguien pregunta si el scheduler está configurado, verificar así:

```powershell
C:\Windows\System32\schtasks.exe /Query /TN "OD Daily Report" /FO LIST
```

**Solo debe existir UNA tarea** llamada `OD Daily Report`. Si hay otras
(`OD_Daily_Report`, `OD_Daily_Report_Automation`, etc.) borrarlas:
```powershell
schtasks /Delete /TN "OD_Daily_Report" /F
schtasks /Delete /TN "OD_Daily_Report_Automation" /F
```

---

## Cómo correr manualmente

```bat
cd "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"
run_report.bat
```

O para test con output visible:
```bat
test_report_direct.bat
```

---

## Distribución del reporte

- **Slack**: webhook hardcodeado en `run_scheduled.ps1` y `run_report.bat`
- **GRID** (link permanente): `https://grid.adminml.com/d/01KN00VWYR1MH0A4DHPY30JH7N/view`
  - doc_id: `01KN00VWYR1MH0A4DHPY30JH7N`
  - Upload API: `POST https://grid.melioffice.com/api/v1/engine/run` (VPN-auth, sin tokens)
  - El script actualiza este doc en cada ejecución (nueva versión, misma URL)
- **GCS** (backup, no siempre accesible): `gs://meli-bi-data-tmp/nrapisardi/od-daily-report/latest_report.html`
- **Local**: `latest_report.html` (siempre se guarda)

---

## Diagnóstico de fallas

### "No llegó el reporte por Slack"
1. Verificar `run_log.txt` — buscar el timestamp de hoy
2. Si hay `[SCHEDULER] Task started` pero no `[SCHEDULER] Task finished` → proceso fue matado (AV)
3. Si no hay ninguna línea de hoy → la tarea no corrió
   - Verificar con: `powershell Get-ScheduledTaskInfo -TaskName "OD Daily Report"`
   - Si el Event Log muestra ID 153 ("no se realizó la programación") → la PC estaba en sleep, re-correr RECREAR_TAREA.bat o triggear manualmente
   - **IMPORTANTE**: la tarea debe tener `StartWhenAvailable=True`. Si es False, recorrió con RECREAR_TAREA.bat
4. Desde 2026-03-26: cualquier excepción en Python envía Slack con el error. Si no llegó nada, la tarea no corrió.

### "El link de GCS da 403/404"
- Verificar que la tarea corrió exitosamente
- Correr manualmente el `gsutil acl ch` del bloque anterior

---

## Stack técnico

- Python 3.13 + Google BigQuery + Chart.js (embebido inline)
- Distribución: Slack webhook + GCS
- Entorno virtual: `Pythonn/.venv` (legacy — trabajar siempre en la raíz)

---

## Reglas al trabajar en este proyecto

- **No tocar** archivos `od_report_*.html` — son outputs históricos, no fuente
- La carpeta `Pythonn/` es una copia legacy — ignorar
- Si falla por quota de BQ, es comportamiento esperado — esperar y reintentar
- Para agregar métricas: editar `ReporteSellersOD.py` y testear con `test_report_direct.bat`
- Dependencias en `requirements.txt`
- **Actualizar este CLAUDE.md** después de cada cambio significativo al scheduler

---

## Historial de cambios relevantes

| Fecha | Cambio |
|-------|--------|
| 2026-03-26 | Fix: try/except global en main() → siempre notifica Slack en fallos |
| 2026-03-26 | Fix: gsutil en run_report.bat corre aunque Python falle |
| 2026-03-26 | Fix: launcher cambiado a powershell.exe (evitar kill AV) |
| 2026-03-26 | Limpieza: borradas 2 tareas duplicadas, queda solo "OD Daily Report" |
| 2026-03-26 | Creado RECREAR_TAREA.bat + config/task_scheduler_backup.xml |
| 2026-03-31 | Fix: RECREAR_TAREA.bat ahora importa desde XML (StartWhenAvailable=true, DisallowStartIfOnBatteries=false). Bug: el bat anterior usaba schtasks /Create simple que no preserva esas opciones, causando que la tarea no corriera si la PC estaba en sleep a las 13:00 |
| 2026-03-31 | Fix: run_scheduled.ps1 ahora espera red (hasta 3 min, DNS poll) antes de llamar Python, y reintenta 1 vez si Python falla. ExecutionTimeLimit subido a PT2H en XML. run_report.bat: eliminado gsutil acl ch (falla con 400 en buckets con uniform access). |
| 2026-04-06 | Migración: upload_to_grid() reemplaza GCS como fuente del link en Slack. Endpoint: grid.melioffice.com/api/v1/engine/run, doc_id fijo (01KN00VWYR1MH0A4DHPY30JH7N), link permanente. GCS sigue corriendo como backup local. |
| 2026-04-06 | Fix estructural: scheduler ahora llama powershell.exe directamente — eliminado od_report_runner.bat (archivo externo frágil que causó falla de hoy). Agregada tarea "OD Daily Report - Health Check" a las 13:30 que alerta Slack si el run de las 13:00 falló. |

---

## 🤖 AGENTE REVISOR — ACTIVACIÓN AUTOMÁTICA EN od-daily-report

Después de CUALQUIER cambio de código en este proyecto, ejecuta automáticamente
el siguiente checklist de revisión antes de dar la tarea por terminada:

### ✅ CHECKLIST POST-CAMBIO OBLIGATORIO

**1. Verificación de regresión**
- [ ] ¿El cambio afecta alguna funcionalidad existente? Lista cuáles.
- [ ] ¿El envío automático diario sigue funcionando con el cambio?
- [ ] ¿El envío manual sigue funcionando con el cambio?

**2. Verificación de integridad**
- [ ] ¿El HTML del dashboard se genera correctamente?
- [ ] ¿El mensaje de Slack tiene el formato correcto?
- [ ] ¿No hay variables undefined, null o vacías en el flujo crítico?

**3. Verificación de logs y errores**
- [ ] ¿El código falla silenciosamente en algún punto?
- [ ] ¿Hay try/catch que oculten errores sin registrarlos?
- [ ] ¿Existe logging suficiente para diagnosticar fallos futuros?

**4. Criterio de DONE**
Un fix solo está COMPLETO cuando:
- El problema original ya no puede reproducirse (explicar por qué)
- Ningún test o flujo existente fue roto
- El cambio tiene al menos un mecanismo de verificación real

### 🔁 PROTOCOLO ANTE BUGS PERSISTENTES EN od-daily-report
Si un bug fue "corregido" en una sesión anterior y persiste:
1. Asumir que la corrección anterior NO funcionó realmente
2. Hacer diagnóstico desde cero leyendo todos los archivos del proyecto
3. NO aplicar el mismo fix de nuevo sin entender por qué falló antes
4. Documentar en este archivo qué fue intentado y por qué no funcionó
