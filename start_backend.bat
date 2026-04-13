@echo off
echo ========================================
echo   Starting AI Drawing Validation Backend
echo ========================================
cd /d "%~dp0backend"
echo Working directory: %CD%
echo.
echo Starting server on http://127.0.0.1:8001...
python -c "import uvicorn; from app.main import app; uvicorn.run(app, host='127.0.0.1', port=8001)"
pause