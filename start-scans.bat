@echo off
title Med Finder scans
REM Starts the Med Finder scans copy on http://127.0.0.1:5001/scans
REM Reads GEMINI_API_KEY from the Windows user environment (never stored here).
cd /d D:\MED_FINDER_scans
for /f "usebackq delims=" %%K in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')"`) do set "GEMINI_API_KEY=%%K"
set MEDFINDER_LIVE_PRICES=0
set MEDFINDER_LUNG_MODEL=
echo Med Finder scans: open http://127.0.0.1:5001/scans  (close this window to stop)
D:\MED_FINDER\venv\Scripts\python.exe -c "from backend.app import app; app.run(host='127.0.0.1', port=5001, debug=False)"
pause
