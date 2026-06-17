@echo off
REM ============================================================================
REM OD Daily Report - Direct Execution (Test)
REM ============================================================================
REM Simple batch script to test report generation without n8n
REM Just runs the Python script directly with proper environment variables

setlocal enabledelayedexpansion

cd /d "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report"

REM Set environment variables
set SLACK_WEBHOOK_URL=REDACTED
set GROQ_API_KEY=REDACTED
set PYTHONIOENCODING=utf-8

echo ========================================
echo OD Daily Report - Test Execution
echo ========================================
echo.
echo Time: %date% %time%
echo Working Dir: %cd%
echo.

REM Run the report
echo Running Python script...
echo.

python ReporteSellersOD.py

REM Check exit code
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo SUCCESS - Report generated!
    echo ========================================
    echo.
    echo Check: latest_report.html
    echo Slack: Should have received notification
    echo.
    pause
) else (
    echo.
    echo ========================================
    echo FAILED - Check run_log.txt for details
    echo ========================================
    echo.
    echo Exit Code: %ERRORLEVEL%
    echo.
    pause
)
