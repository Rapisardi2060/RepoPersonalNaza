# ============================================================================
# OD Daily Report - Launcher para Windows Task Scheduler
# Este script es llamado por la tarea "OD Daily Report".
# NO modificar sin actualizar también la tarea del scheduler.
# ============================================================================

$ReportDir = "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"
$LogFile   = Join-Path $ReportDir "run_log.txt"
$Gsutil    = "C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin\bootstrapping\gsutil.py"
$Python    = "C:\Users\nrapisardi\AppData\Local\Programs\Python\Python313\python.exe"

Set-Location $ReportDir

$env:SLACK_WEBHOOK_URL   = "REDACTED"
$env:GROQ_API_KEY        = "REDACTED"
$env:PYTHONIOENCODING    = "utf-8"

# ---------------------------------------------------------------------------
# Prevent system sleep during execution (ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
# This keeps the machine awake even if there's no user activity.
# ---------------------------------------------------------------------------
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class SleepGuard {
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern uint SetThreadExecutionState(uint esFlags);
    private const uint ES_CONTINUOUS       = 0x80000000;
    private const uint ES_SYSTEM_REQUIRED  = 0x00000001;
    public static void Prevent() { SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED); }
    public static void Allow()   { SetThreadExecutionState(ES_CONTINUOUS); }
}
"@
[SleepGuard]::Prevent()

# Keep refreshing the sleep guard every 60 seconds in a background job
# (belt-and-suspenders: the flag should persist, but this ensures it even on Modern Standby)
$keepAliveJob = Start-Job -ScriptBlock {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class SleepGuardBg {
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern uint SetThreadExecutionState(uint esFlags);
}
"@
    while ($true) {
        [SleepGuardBg]::SetThreadExecutionState(0x80000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        Start-Sleep -Seconds 60
    }
}

$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content -Path $LogFile -Value "[$ts] [SCHEDULER] Task started (sleep guard ON)" -Encoding UTF8

# ---------------------------------------------------------------------------
# Esperar conectividad de red (hasta 3 min)
# Necesario cuando la PC despertó de sleep y la red aún no está lista.
# ---------------------------------------------------------------------------
$netOk = $false
for ($i = 1; $i -le 12; $i++) {
    try {
        [System.Net.Dns]::GetHostEntry("oauth2.googleapis.com") | Out-Null
        $netOk = $true
        break
    } catch {
        Start-Sleep -Seconds 15
    }
}
if (-not $netOk) {
    $tsWarn = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$tsWarn] [WARN] Red no disponible después de 3 min. Intentando de todas formas..." -Encoding UTF8
} else {
    $tsNet = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$tsNet] [INFO] Conectividad de red OK." -Encoding UTF8
}

# ---------------------------------------------------------------------------
# Generar reporte — con 1 reintento si falla (por errores transitorios de red/BQ)
# ---------------------------------------------------------------------------
$exitCode = 1
for ($attempt = 1; $attempt -le 2; $attempt++) {
    if ($attempt -gt 1) {
        $tsRetry = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        Add-Content -Path $LogFile -Value "[$tsRetry] [SCHEDULER] Reintento $attempt/2 (esperando 3 min...)." -Encoding UTF8
        Start-Sleep -Seconds 180
        $tsRetry2 = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        Add-Content -Path $LogFile -Value "[$tsRetry2] [SCHEDULER] Ejecutando reintento $attempt/2..." -Encoding UTF8
    }

    $env:PYTHONUNBUFFERED = "1"
    # Usar Start-Process (no pipe) para desacoplar Python del proceso PS.
    # Con pipe, si PS es matado externamente, Python recibe SIGBREAK (0xC000013A).
    # Con Start-Process -PassThru -Wait, Python corre en su propio grupo de proceso.
    $tmpOut = Join-Path $ReportDir "python_stdout.tmp"
    $tmpErr = Join-Path $ReportDir "python_stderr.tmp"
    $proc = Start-Process -FilePath $Python `
        -ArgumentList "-u", "ReporteSellersOD.py" `
        -WorkingDirectory $ReportDir `
        -RedirectStandardOutput $tmpOut `
        -RedirectStandardError  $tmpErr `
        -NoNewWindow -PassThru
    $proc.WaitForExit()
    # $proc.ExitCode puede devolver $null en PS 5.1 con Start-Process — usar HasExited como guardia
    $exitCode = if ($proc.HasExited) { [int]$proc.ExitCode } else { -1 }
    if (Test-Path $tmpOut) {
        Get-Content $tmpOut -Encoding UTF8 | ForEach-Object { Add-Content -Path $LogFile -Value $_ -Encoding UTF8 }
        Remove-Item $tmpOut -Force
    }
    if (Test-Path $tmpErr) {
        Get-Content $tmpErr -Encoding UTF8 | ForEach-Object { Add-Content -Path $LogFile -Value "[STDERR] $_" -Encoding UTF8 }
        Remove-Item $tmpErr -Force
    }

    if ($exitCode -eq 0) { break }

    $tsFail = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$tsFail] [WARN] Intento $attempt/2 falló con exit code $exitCode." -Encoding UTF8
}

# ---------------------------------------------------------------------------
# Siempre subir HTML a GCS (aunque Python haya fallado, sube el último disponible)
# Bucket usa uniform bucket-level access — NO usar gsutil acl ch (falla con 400)
# ---------------------------------------------------------------------------
& $Python $Gsutil -o "GSUtil:default_object_acl=" -h "Content-Type:text/html" cp "latest_report.html" `
    "gs://meli-bi-data-tmp/nrapisardi/od-daily-report/latest_report.html" 2>&1 |
    ForEach-Object { Add-Content -Path $LogFile -Value $_ -Encoding UTF8 }

# ---------------------------------------------------------------------------
# Release sleep guard — allow system to sleep again
# ---------------------------------------------------------------------------
Stop-Job -Job $keepAliveJob -ErrorAction SilentlyContinue
Remove-Job -Job $keepAliveJob -ErrorAction SilentlyContinue
[SleepGuard]::Allow()

$ts2 = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content -Path $LogFile -Value "[$ts2] [SCHEDULER] Task finished (sleep guard OFF). Python exit code: $exitCode" -Encoding UTF8

exit $exitCode
