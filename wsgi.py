"""Production entry point: gunicorn wsgi:app (used by the cloud deploy in deploy/).

The laptop keeps using `python -m backend.app`; this file only adds the same
background warm-ups that backend/app.py starts under __main__.
"""

import threading

from backend.app import app  # noqa: F401  (gunicorn looks up "app")
from backend.disease_service import get_all_guides_enriched
from backend.services.search_ranking import warm_up

threading.Thread(target=warm_up, daemon=True).start()
threading.Thread(target=get_all_guides_enriched, daemon=True).start()
