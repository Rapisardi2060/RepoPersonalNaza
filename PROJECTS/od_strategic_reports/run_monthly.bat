@echo off
cd /d "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_strategic_reports"

:: Load env vars
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
    if not "%%A"=="" if not "%%B"=="" (
        set "%%A=%%B"
    )
)

set PYTHONIOENCODING=utf-8
echo [%DATE% %TIME%] Manual run: monthly
python run_analysis.py --mode monthly
