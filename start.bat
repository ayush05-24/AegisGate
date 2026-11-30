@echo off
setlocal
set ROOT_DIR=%~dp0

echo [AegisGate] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "AegisGate Backend" cmd /k "cd /d "%ROOT_DIR%backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

echo [AegisGate] Starting Mission Control UI on http://127.0.0.1:5173 ...
start "AegisGate Frontend" cmd /k "cd /d "%ROOT_DIR%frontend" && npm run dev -- --host 127.0.0.1 --port 5173"

echo [AegisGate] Launched! Open http://127.0.0.1:5173 in your browser.
