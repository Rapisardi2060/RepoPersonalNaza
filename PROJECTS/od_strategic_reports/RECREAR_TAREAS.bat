@echo off
echo Recreando tareas OD Strategic Reports...

:: Borrar si existen (ignorar error si no existen)
schtasks /Delete /TN "OD Strategic Report Weekly"  /F 2>nul
schtasks /Delete /TN "OD Strategic Report Monthly" /F 2>nul

:: Recrear desde XML
schtasks /Create /XML "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_strategic_reports\config\weekly_task.xml"  /TN "OD Strategic Report Weekly"
schtasks /Create /XML "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_strategic_reports\config\monthly_task.xml" /TN "OD Strategic Report Monthly"

echo.
echo Verificando tareas:
schtasks /Query /TN "OD Strategic Report Weekly"  /FO LIST
schtasks /Query /TN "OD Strategic Report Monthly" /FO LIST
pause
