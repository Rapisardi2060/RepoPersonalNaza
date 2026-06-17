@echo off
cd /d "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"
set SLACK_WEBHOOK_URL=REDACTED
set GROQ_API_KEY=REDACTED
set PYTHONIOENCODING=utf-8

:: Generar reporte
python ReporteSellersOD.py >> run_log.txt 2>&1
set PYTHON_EXIT=%ERRORLEVEL%

:: Subir reporte a GCS (siempre, incluso si el Python falló con HTML viejo)
:: Nota: bucket usa uniform bucket-level access — NO usar gsutil acl ch (falla con 400)
python "C:\Users\nrapisardi\CLAUDE TOOLS\TOOLS\google-cloud-sdk\bin\bootstrapping\gsutil.py" -h "Content-Type:text/html" cp "latest_report.html" "gs://meli-bi-data-tmp/nrapisardi/od-daily-report/latest_report.html" >> run_log.txt 2>&1

:: Si el Python falló y no notificó Slack, el try/except en ReporteSellersOD.py lo hace
:: Pero si falló MUY temprano (antes de importar os/datetime), notificar acá como fallback
if %PYTHON_EXIT% NEQ 0 (
    echo [ERROR] Python script exited with code %PYTHON_EXIT% - Slack error was sent from script >> run_log.txt
)

:: Abrir el HTML directamente en el browser
start "" "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\latest_report.html"
