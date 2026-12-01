#!/bin/sh
# Cloud start: fetch the database, then serve with gunicorn (not the Flask dev server).
# One worker process keeps SQLite writes in a single process (no "database is locked"
# between workers) and keeps the search vocabulary and Gemini quota state in one place;
# threads handle concurrent visitors.
set -e
cd "$(dirname "$0")/.."
python deploy/fetch_database.py
exec gunicorn wsgi:app \
  --bind "0.0.0.0:${PORT:-7860}" \
  --workers 1 --threads "${MEDFINDER_THREADS:-8}" \
  --timeout 180 --graceful-timeout 30 \
  --access-logfile - --error-logfile -
