@echo off
setlocal
cd /d "%~dp0"
if not exist .graph-env\Scripts\python.exe python -m venv .graph-env
if not exist .graph-env\Scripts\graphify.exe .graph-env\Scripts\python.exe -m pip install "graphifyy[sql]==0.9.130"
if errorlevel 1 exit /b 1
if "%~1"=="" (
 .graph-env\Scripts\python.exe scripts\graph.py
) else (
 .graph-env\Scripts\python.exe -m graphify %*
)
