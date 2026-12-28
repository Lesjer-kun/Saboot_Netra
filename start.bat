@echo off
rem Starts the backend only. Run from anywhere: this moves to the project folder first.
cd /d "%~dp0"

set PY=python
if exist .venv\Scripts\python.exe set PY=.venv\Scripts\python.exe

%PY% -m uvicorn backend.app.main:app --reload --port 8000
