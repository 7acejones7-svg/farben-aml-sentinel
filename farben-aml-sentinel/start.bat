@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Project environment is missing. Run: python -m venv .venv ^&^& .venv\Scripts\python -m pip install -r requirements.txt
  exit /b 1
)
".venv\Scripts\python.exe" main.py

