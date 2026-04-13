@echo off
echo ========================================
echo   Starting AI Drawing Validation System
echo ========================================
echo.

echo [1/2] Starting Backend on port 8001...
cd /d "%~dp0backend"
start "Backend" cmd /k "python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload"

echo [2/2] Starting Frontend...
cd /d "%~dp0frontend"
start "Frontend" cmd /k "npm run dev"

echo.
echo ========================================
echo   System Started!
echo   Backend: http://127.0.0.1:8001
echo   Frontend: http://localhost:5173 (or 5174)
echo.
echo   Press any key to exit this window...
echo ========================================
pause >nul