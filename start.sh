#!/bin/bash
############################################################
# MED FINDER - START APPLICATION
# Starts the current app (backend.app) with the project venv.
############################################################

echo ""
echo "============================================================"
echo "MED FINDER - STARTING APPLICATION"
echo "============================================================"
echo ""

if [ ! -f "database/medfinder.db" ]; then
    echo "[WARNING] Database not found: database/medfinder.db"
    echo "See CLAUDE.md: etl/build_database.py, then etl/repair_ingredient_prefixes.py --apply"
    echo ""
    exit 1
fi

PY="venv/bin/python"
[ -x "$PY" ] || PY=".venv/bin/python"
if [ ! -x "$PY" ]; then
    echo "[WARNING] venv not found, using python3 on PATH."
    echo "To set it up once: python3 -m venv venv && venv/bin/python -m pip install -r requirements.txt"
    PY="python3"
fi

echo "Application will be available at: http://127.0.0.1:5000"
echo "Press Ctrl+C to stop the server"
echo "============================================================"
echo ""

exec "$PY" -m backend.app
