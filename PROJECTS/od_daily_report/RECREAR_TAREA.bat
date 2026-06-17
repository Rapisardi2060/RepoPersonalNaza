@echo off
REM ============================================================================
REM RECREAR_TAREA.bat
REM Crea o recrea las tareas "OD Daily Report" y "OD Daily Report - Health Check"
REM en Windows Task Scheduler.
REM
REM CUANDO USAR:
REM   - Las tareas desaparecieron del Task Scheduler
REM   - El reporte dejó de enviarse por Slack sin explicación
REM   - Luego de reinstalar Windows o cambiar de máquina
REM
REM NO necesita od_report_runner.bat — llama powershell.exe directamente.
REM NO ES NECESARIO SER ADMIN para crear estas tareas (modo interactivo).
REM ============================================================================

echo.
echo ============================================================
echo  OD Daily Report - Recrear Tasks del Scheduler
echo ============================================================
echo.

REM Verificar que existe el script principal
if not exist "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\run_scheduled.ps1" (
    echo [ERROR] No existe run_scheduled.ps1 en el proyecto.
    echo Hacer git pull del repo.
    pause
    exit /b 1
)

REM Verificar que existen los XMLs
if not exist "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\config\task_scheduler_backup.xml" (
    echo [ERROR] No existe config\task_scheduler_backup.xml.
    pause
    exit /b 1
)
if not exist "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\config\health_check_task.xml" (
    echo [ERROR] No existe config\health_check_task.xml.
    pause
    exit /b 1
)

REM --- Tarea principal ---
C:\Windows\System32\schtasks.exe /Query /TN "OD Daily Report" /FO LIST >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [INFO] Borrando tarea existente "OD Daily Report"...
    C:\Windows\System32\schtasks.exe /Delete /TN "OD Daily Report" /F >nul 2>&1
)

C:\Windows\System32\schtasks.exe /Create /TN "OD Daily Report" /XML "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\config\task_scheduler_backup.xml" /F

if %ERRORLEVEL% EQU 0 (
    echo [OK] Tarea "OD Daily Report" creada.
) else (
    echo [ERROR] No se pudo crear la tarea principal.
    pause
    exit /b 1
)

REM --- Tarea health check ---
C:\Windows\System32\schtasks.exe /Query /TN "OD Daily Report - Health Check" /FO LIST >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [INFO] Borrando tarea existente "OD Daily Report - Health Check"...
    C:\Windows\System32\schtasks.exe /Delete /TN "OD Daily Report - Health Check" /F >nul 2>&1
)

C:\Windows\System32\schtasks.exe /Create /TN "OD Daily Report - Health Check" /XML "C:\Users\nrapisardi\CLAUDE TOOLS\PROJECTS\od_daily_report\config\health_check_task.xml" /F

if %ERRORLEVEL% EQU 0 (
    echo [OK] Tarea "OD Daily Report - Health Check" creada.
) else (
    echo [ERROR] No se pudo crear la tarea de health check.
)

echo.
echo ============================================================
echo  Estado final:
echo ============================================================
C:\Windows\System32\schtasks.exe /Query /TN "OD Daily Report" /FO LIST
echo.
C:\Windows\System32\schtasks.exe /Query /TN "OD Daily Report - Health Check" /FO LIST
echo.
pause
