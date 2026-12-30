#!/usr/bin/env sh
# Starts the backend only. Run from anywhere: this moves to the project folder first.
cd "$(dirname "$0")" || exit 1

PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
[ -x .venv/Scripts/python.exe ] && PY=.venv/Scripts/python.exe  # Git Bash on Windows

"$PY" -m uvicorn backend.app.main:app --reload --port 8000
