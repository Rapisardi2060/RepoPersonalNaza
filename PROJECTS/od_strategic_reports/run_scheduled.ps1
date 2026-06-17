# OD Strategic Reports — Scheduled launcher
# Called by Task Scheduler via od_strategic_runner_weekly.bat / _monthly.bat
# Args: -Mode weekly | monthly

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("weekly","monthly")]
    [string]$Mode
)

$ErrorActionPreference = "Continue"
$ScriptDir = "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_strategic_reports"
$LogFile   = Join-Path $ScriptDir "run_log.txt"

function Write-Log {
    param([string]$Msg)
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$ts] [SCHEDULER-$($Mode.ToUpper())] $Msg"
    Write-Host $line
    try { Add-Content -Path $LogFile -Value $line -Encoding UTF8 } catch { Write-Warning "Log write failed: $_" }
}

function Send-SlackAlert {
    param([string]$Text)
    try {
        $webhook = [System.Environment]::GetEnvironmentVariable("SLACK_WEBHOOK", "Process")
        if (-not $webhook) { return }
        $body = @{ text = $Text } | ConvertTo-Json -Compress
        Invoke-WebRequest -Uri $webhook -Method Post -Body $body -ContentType "application/json" -UseBasicParsing -TimeoutSec 10 | Out-Null
    } catch { Write-Warning "Slack alert failed: $_" }
}

Write-Log "Task started (mode=$Mode)"

# ── Wait for network (up to 3 min, poll every 15s) ──────────────────────────
$maxWait = 180
$elapsed = 0
while ($elapsed -lt $maxWait) {
    try {
        Invoke-WebRequest -Uri "https://www.google.com" -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop | Out-Null
        Write-Log "Network OK"
        break
    } catch {
        Write-Log "Network not ready, waiting 15s... ($elapsed s elapsed)"
        Start-Sleep -Seconds 15
        $elapsed += 15
    }
}
if ($elapsed -ge $maxWait) {
    Write-Log "ERROR: No network after $maxWait s. Aborting."
    exit 1
}

# Load .env
$envFile = Join-Path $ScriptDir ".env"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match "^\s*([^#=\s]+)\s*=\s*(.*)$") {
            $key = $matches[1]; $val = $matches[2].Trim()
            if ($val -ne "") { [System.Environment]::SetEnvironmentVariable($key, $val, "Process") }
        }
    }
    Write-Log ".env loaded"
}

Set-Location $ScriptDir
$env:PYTHONIOENCODING = "utf-8"

# ── Run with 1 retry ─────────────────────────────────────────────────────────
$maxAttempts = 2
for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
    Write-Log "Python attempt $attempt/$maxAttempts"
    python run_analysis.py --mode $Mode
    $exitCode = $LASTEXITCODE
    if ($exitCode -eq 0) {
        Write-Log "Python OK (exit 0)"
        break
    }
    Write-Log "Python FAILED (exit $exitCode)"
    if ($attempt -lt $maxAttempts) {
        Write-Log "Retrying in 3 minutes..."
        Start-Sleep -Seconds 180
    }
}

Write-Log "Task finished (exit $exitCode)"
if ($exitCode -ne 0) {
    Send-SlackAlert ":rotating_light: *OD Strategic Reports* scheduler FAILED (mode=$Mode, exit=$exitCode). Correr manualmente: run_$($Mode).bat"
}
exit $exitCode
