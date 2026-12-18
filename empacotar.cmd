@echo off
setlocal
cd /d "%~dp0"
call npm.cmd run build
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --noupx --name InfraIntelligence --distpath release --workpath .build --specpath . --onedir --add-data "dist:dist" --add-data "infra/*.sql:infra" --add-data "examples:examples" --collect-all ifcopenshell --collect-data ifctester --collect-data xmlschema --collect-all moocore desktop.py
