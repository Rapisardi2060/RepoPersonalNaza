@echo off
:: Slack Digest Runner
:: Uso: run_digest.cmd daily   |   run_digest.cmd weekly

set SCRIPT_DIR=%~dp0

:: El .env lo carga slack_digest.py directamente (no hace falta parsearlo aca)
C:\Users\nrapisardi\AppData\Local\Programs\Python\Python313\python.exe "%SCRIPT_DIR%slack_digest.py" --mode %1
