# ============================================================================
# OD Daily Report - Health Check
# Corre a las 9:30 para verificar que el reporte de las 9:00 exitó OK.
# Si detecta falla: re-ejecuta el reporte automáticamente + alerta Slack.
# ============================================================================

$SLACK_WEBHOOK = "REDACTED"
$TASK_NAME     = "OD Daily Report"
$SCHED_RUNNING = 267009  # 0x41301 — Task Scheduler: tarea actualmente en ejecución

function Send-SlackAlert($msg) {
    $body = @{ text = $msg } | ConvertTo-Json
    try {
        Invoke-RestMethod -Uri $SLACK_WEBHOOK -Method Post -Body $body -ContentType "application/json" | Out-Null
    } catch {
        Write-Host "[WARN] No se pudo enviar alerta Slack: $_"
    }
}

try {
    $info = Get-ScheduledTaskInfo -TaskName $TASK_NAME -ErrorAction Stop
} catch {
    Send-SlackAlert ":rotating_light: *OD Daily Report - Health Check FAILED*`nNo se encontró la tarea '$TASK_NAME' en el scheduler. Correr RECREAR_TAREA.bat."
    exit 1
}

$today    = (Get-Date).Date
$lastRun  = $info.LastRunTime.Date
$lastCode = $info.LastTaskResult

# Tarea aún corriendo — esperar hasta que termine (máx 90 min) antes de evaluar
if ($lastCode -eq $SCHED_RUNNING) {
    Write-Host "[INFO] OD Daily Report está corriendo. Esperando hasta que termine (máx 90 min)..."
    $waitedSec = 0
    while ($lastCode -eq $SCHED_RUNNING -and $waitedSec -lt 5400) {
        Start-Sleep -Seconds 60
        $waitedSec += 60
        $info     = Get-ScheduledTaskInfo -TaskName $TASK_NAME -ErrorAction Stop
        $lastRun  = $info.LastRunTime.Date
        $lastCode = $info.LastTaskResult
        Write-Host "[INFO] Esperando... ($waitedSec s). Estado: $lastCode"
    }
    if ($lastCode -eq $SCHED_RUNNING) {
        Send-SlackAlert ":rotating_light: *OD Daily Report - TIMEOUT (>90 min)*`nLa tarea lleva más de 90 min corriendo sin terminar."
        exit 1
    }
    Write-Host "[INFO] Tarea terminó. Evaluando resultado..."
}

# No corrió hoy
if ($lastRun -ne $today) {
    Send-SlackAlert ":rotating_light: *OD Daily Report - NO CORRIÓ HOY*`nÚltima ejecución: $($info.LastRunTime.ToString('dd/MM/yyyy HH:mm'))`nRe-ejecutando ahora..."
    Start-ScheduledTask -TaskName $TASK_NAME
    Write-Host "[INFO] Tarea re-ejecutada."
    exit 0
}

# Corrió hoy pero falló
if ($lastCode -ne 0) {
    Send-SlackAlert ":rotating_light: *OD Daily Report - FALLÓ HOY (exit $lastCode)*`nFecha: $($info.LastRunTime.ToString('dd/MM/yyyy HH:mm'))`nRe-ejecutando ahora..."
    Start-ScheduledTask -TaskName $TASK_NAME
    Write-Host "[INFO] Tarea re-ejecutada después de falla (exit $lastCode)."
    exit 0
}

Write-Host "[OK] OD Daily Report corrió exitosamente hoy. Exit code: $lastCode"
exit 0
