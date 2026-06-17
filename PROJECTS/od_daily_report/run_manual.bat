@echo off
title OD Report Semanal
cd /d "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"

set SLACK_WEBHOOK_URL=REDACTED
set GROQ_API_KEY=REDACTED
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1

echo.
echo ================================================
echo   OD Report Semanal
echo   %date%  %time%
echo ================================================
echo.

python ReporteSellersOD.py
set EXIT_CODE=%ERRORLEVEL%

echo.
if %EXIT_CODE% EQU 0 (
    echo [OK] Reporte enviado exitosamente a Slack.
    start "" "latest_report.html"
) else (
    echo [ERROR] El reporte fallo con codigo %EXIT_CODE%.
    echo Revisar el output de arriba para ver que paso.
)

echo.
pause
