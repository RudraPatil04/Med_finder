@echo off
REM ============================================================
REM MED FINDER - START APPLICATION
REM Starts the current app (backend.app) with the project venv.
REM ============================================================

echo.
echo ============================================================
echo MED FINDER - STARTING APPLICATION
echo ============================================================
echo.

if not exist "database\medfinder.db" (
    echo [WARNING] Database not found: database\medfinder.db
    echo See CLAUDE.md: etl\build_database.py, then etl\repair_ingredient_prefixes.py --apply
    echo.
    pause
    exit /b 1
)

set "PY=venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [WARNING] venv not found, using the python on PATH.
    echo To set it up once: python -m venv venv ^&^& venv\Scripts\python.exe -m pip install -r requirements.txt
    set "PY=python"
)

echo Application will be available at:
echo.
echo    http://127.0.0.1:5000
echo.
echo Press Ctrl+C to stop the server
echo ============================================================
echo.

"%PY%" -m backend.app
