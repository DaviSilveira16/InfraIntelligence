@echo off
setlocal
cd /d "%~dp0"
if not exist dist\index.html goto setup
if not exist .venv\Scripts\python.exe goto setup
.venv\Scripts\python.exe -m infra.server
if errorlevel 1 pause
exit /b
:setup
echo Execute setup.cmd antes de iniciar.
pause
exit /b 1
