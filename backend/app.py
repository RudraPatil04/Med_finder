"""
============================================================
MED FINDER
FLASK APPLICATION - Web & API Server
Version : 2.0
Author : Naman (with AI assistance)
============================================================
"""

import os
import sys
from pathlib import Path
from flask import Flask, jsonify, render_template, request

# Add root project path to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from backend import ocr_service
from backend.routes.medicine_routes import medicine_bp


# ============================================================
# Create Flask App with Templates & Static Assets
# ============================================================

app = Flask(
    __name__,
    template_folder=str(ROOT_DIR / "templates"),
    static_folder=str(ROOT_DIR / "static")
)

app.config["JSON_SORT_KEYS"] = False
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload


# ============================================================
# Register Blueprints
# ============================================================

app.register_blueprint(
    medicine_bp,
    url_prefix="/api"
)


# ============================================================
# Frontend Web Routes (HTML Views)
# ============================================================

@app.route("/")
def home_page():
    """Render home landing page."""
    return render_template("index.html")


@app.route("/search")
def search_page():
    """Render medicine search and results page."""
    query = request.args.get("q", "")
    return render_template("results.html", query=query)


@app.route("/medicine/<int:medicine_id>")
def medicine_detail_page(medicine_id):
    """Render single medicine detail page."""
    return render_template("medicine_detail.html", medicine_id=medicine_id)


@app.route("/scanner")
@app.route("/scan")
def scanner_page():
    """Render prescription and medicine label OCR scanner."""
    return render_template(
        "scan_medicine.html",
        cloud_ocr=bool(os.environ.get("GOOGLE_VISION_API_KEY", "").strip()),
        gemini_ocr=bool(ocr_service._gemini_keys()),
    )


@app.route("/disease")
@app.route("/disease-guidance")
def disease_page():
    """Render disease and symptom guidance page."""
    return render_template("disease_guidance.html")


@app.route("/scans")
@app.route("/mri")
@app.route("/scan-reports")
def scans_page():
    """Simple X-ray and MRI upload page, plus a paste-a-report explainer."""
    from backend.report_explainer import ai_enabled
    from backend.scan_guide import get_guide

    looks_for = {
        "xray": "Looks for signs of a broken or cracked bone, and lung problems: pneumonia, TB, "
                "fluid around the lung, collapsed lung, a spot in the lung. Also joint wear.",
        "mri": "Looks for signs of a slipped disc, narrowing of the spinal canal, knee ligament tear, "
               "multiple sclerosis, brain tumour or stroke.",
    }
    boxes = [
        {"id": "xray", "title": "X-ray", "short": "X-ray", "icon": "icon-zap", "looks_for": looks_for["xray"]},
        {"id": "mri", "title": "MRI scan", "short": "MRI", "icon": "icon-activity", "looks_for": looks_for["mri"]},
        {"id": "report", "title": "Scan report", "short": "report", "icon": "icon-file",
         "looks_for": "The written report from the radiologist (X-ray, CT, MRI or ultrasound). We explain it in plain "
                      "words, list the key findings and say what to ask your doctor.",
         "add_label": "Add report photo or PDF", "button": "Explain report", "paste": True},
    ]
    return render_template("scan_guide.html", guide=get_guide(), ai_reports=ai_enabled(), upload_boxes=boxes)


@app.route("/assistant")
def assistant_page():
    """Render AI health assistant chat interface."""
    return render_template("assistant.html")


# ============================================================
# Health & Status Routes
# ============================================================

@app.route("/health")
@app.route("/api/health")
def health():
    return jsonify({
        "status": "Healthy",
        "service": "MED_FINDER",
        "version": "2.0"
    })


@app.route("/api/info")
def info():
    return jsonify({
        "application": "MED FINDER",
        "version": "2.0",
        "status": "Running",
        "database": "SQLite",
        "features": [
            "Medicine Search & Autocomplete",
            "RxNorm Global API Fallback",
            "PharmEasy Real-time Price Scraping",
            "Prescription OCR Scanner",
            "Disease & Symptom Guidance",
            "AI Health Assistant"
        ]
    })


# ============================================================
# Run Server
# ============================================================

if __name__ == "__main__":
    # Build the spelling/ranking vocabulary (~1 s) before the first search
    # needs it. Debug mode's reloader runs this in its watcher process too,
    # which is harmless.
    import threading
    from backend.services.search_ranking import warm_up
    threading.Thread(target=warm_up, daemon=True).start()
    from backend.disease_service import get_all_guides_enriched
    threading.Thread(target=get_all_guides_enriched, daemon=True).start()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
