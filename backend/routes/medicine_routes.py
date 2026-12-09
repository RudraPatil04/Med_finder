"""
============================================================
MED FINDER
MEDICINE & PLATFORM ROUTES
Version : 2.0
============================================================
"""

from flask import Blueprint, jsonify, request

from backend.services.medicine_service import (
    search_medicines,
    search_medicines_detailed,
    suggest_functional_medicines,
    get_medicine,
    search_by_brand,
    search_by_category,
    search_by_composition,
    cheapest_medicines
)
from backend.disease_service import get_disease_by_id_or_name, get_all_diseases
from backend.assistant_service import process_assistant_query
from backend.ocr_service import parse_prescription_medicines
from backend.recommendation_service import get_substitutes
from backend.services.india_medicine_api import search_live_alternatives
from backend.medicine_data import parse_composition, restricted_reason
from backend.care_notes import care_note_for_composition
from backend.ingredient_uses import USES_NOTE, buy_links, ingredient_uses
from backend.services.price_comparison_service import compare_current_prices
from backend.services.price_enrichment_service import persist_reference_price
from backend.services.form_overview import (
    add_other_form_samples, form_overview, search_generic_by_form,
)
from backend.services.enrichment_worker import request_enrichment
from backend.services.live_price_refresh import substitutes_with_live_prices, live_prices_enabled
from backend.services.image_lookup import MAX_IDS_PER_REQUEST, fill_images

from backend.services.external_api_service import pop_issues
from backend.services.search_notice_service import related_by_ingredient, build_notice
from backend.services.search_miss_log import record_miss

medicine_bp = Blueprint("medicine", __name__)


@medicine_bp.after_request
def disable_api_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# ==========================================================
# Search Medicines
# ==========================================================

@medicine_bp.route("/search", methods=["GET"])
def search():

    keyword = request.args.get("q", "").strip()

    if keyword == "":
        return jsonify({
            "success": False,
            "message": "Search keyword is required."
        }), 400

    # exact=1 searches the words as typed, without spelling correction.
    exact = request.args.get("exact", "").strip() == "1"

    # form=<family> lists one form of a salt ("amoxicillin" injections); the
    # normal results and their ranking are untouched when it is absent.
    form = request.args.get("form", "").strip().lower()
    if form:
        form_rows = search_generic_by_form(keyword, form)
        if form_rows is not None:
            return jsonify({
                "success": True,
                "count": len(form_rows),
                "data": form_rows,
                "form": form,
                "notice": None,
                "related": [],
                "corrected_query": None,
                "original_query": keyword,
            })

    pop_issues()
    result = search_medicines_detailed(keyword, allow_correction=not exact)
    rows = [dict(row) for row in result["rows"]]
    corrected = result.get("corrected_query")
    try:
        forms = form_overview(corrected or keyword)
    except Exception:
        forms = None
    ingredient, related = related_by_ingredient(rows)
    notice = build_notice(corrected or keyword, rows, pop_issues(), ingredient, related)
    if not rows:
        record_miss(keyword)
    # "diclofenac": the 20 best matches can all be tablets; show one listing of
    # each other form after the top three so injections etc. are visible.
    try:
        rows = add_other_form_samples(corrected or keyword, rows, forms)
    except Exception as error:
        print(f"Form samples skipped: {error}")

    return jsonify({
        "success": True,
        "count": len(rows),
        "data": rows,
        "notice": notice,
        "related": related,
        # Set when nothing matched the typed words and a corrected spelling was
        # searched instead; the page must say so.
        "corrected_query": corrected,
        "original_query": keyword,
        # Salt searches: how many listings exist in each form family.
        "forms": forms,
    })


# ==========================================================
# Search Suggestions
# ==========================================================

@medicine_bp.route("/search-suggestions", methods=["GET"])
def search_suggestions():

    keyword = request.args.get("q", "").strip()

    suggestions = suggest_functional_medicines(keyword)

    return jsonify({
        "success": True,
        "count": len(suggestions),
        "data": suggestions
    })


# ==========================================================
# Medicine Details
# ==========================================================

@medicine_bp.route("/medicine/<int:medicine_id>", methods=["GET"])
def medicine_details(medicine_id):

    medicine = get_medicine(medicine_id)

    if medicine is None:
        return jsonify({
            "success": False,
            "message": "Medicine not found."
        }), 404

    try:
        needs_enrichment = (
            not medicine["composition_complete"]
            or not medicine["pack_size"]
            or medicine["mrp"] is None
        )
    except IndexError:
        needs_enrichment = True
    if needs_enrichment:
        request_enrichment(medicine_id)

    data = dict(medicine)
    # Display-only extras for the detail page; matching and prices are untouched.
    data["ingredient_uses"] = ingredient_uses(data.get("composition"))
    data["ingredient_uses_note"] = USES_NOTE
    data["care_note"] = care_note_for_composition(data.get("composition"))
    data["buy_links"] = buy_links(data)
    return jsonify({
        "success": True,
        "data": data
    })


@medicine_bp.route("/medicine-images", methods=["GET"])
def medicine_images():
    """Verified product photos for rows that have none (looked up once, then cached in the DB)."""
    ids = []
    for part in (request.args.get("ids") or "").split(","):
        if part.strip().isdigit() and int(part) not in ids:
            ids.append(int(part))
    ids = ids[:MAX_IDS_PER_REQUEST]
    if not ids or not live_prices_enabled():
        return jsonify({"success": True, "images": {}})
    try:
        rows = [dict(row) for row in (get_medicine(i) for i in ids) if row is not None]
        found = fill_images(rows)
    except Exception:
        found = {}
    return jsonify({"success": True, "images": {str(k): v for k, v in found.items()}})


# ==========================================================
# Generic / Cheaper Substitutes
# ==========================================================

@medicine_bp.route("/substitutes/<int:medicine_id>", methods=["GET"])
def medicine_substitutes(medicine_id):

    limit = request.args.get("limit", 5, type=int)
    # live=0 skips the price lookups and answers from stored prices only.
    if request.args.get("live", "1") == "0":
        result = get_substitutes(medicine_id, limit=limit)
    else:
        result = substitutes_with_live_prices(medicine_id, limit=limit)

    return jsonify(result)


def _restricted_live_response(medicine):
    """Restricted classes get no live listings either, same as /api/substitutes."""
    medicine = dict(medicine)
    names = [row["ingredient_name"] for row in parse_composition(medicine.get("composition"))]
    reason = restricted_reason(medicine, names)
    if not reason:
        return None
    return {"success": True, "restricted": True, "comparison_available": False, "reference": None,
            "count": 0, "matches": [],
            "message": f"Other products are not listed because {reason}. Ask your doctor or pharmacist."}


@medicine_bp.route("/live-alternatives/<int:medicine_id>", methods=["GET"])
def live_medicine_alternatives(medicine_id):
    """Query the India drug information API at request time, without caching results."""
    medicine = get_medicine(medicine_id)
    if medicine is None:
        return jsonify({"success": False, "message": "Medicine not found.", "matches": []}), 404
    blocked = _restricted_live_response(medicine)
    if blocked:
        return jsonify(blocked)
    limit = request.args.get("limit", 10, type=int)
    return jsonify(search_live_alternatives(medicine, limit=limit))


@medicine_bp.route("/price-alternatives/<int:medicine_id>", methods=["GET"])
def live_price_alternatives(medicine_id):
    """Fetch current same-composition pharmacy listings and compare matching packs."""
    medicine = get_medicine(medicine_id)
    if medicine is None:
        return jsonify({"success": False, "message": "Medicine not found.", "matches": []}), 404
    blocked = _restricted_live_response(medicine)
    if blocked:
        return jsonify(blocked)
    limit = request.args.get("limit", 10, type=int)
    result = compare_current_prices(medicine, limit=limit)
    if result.get("reference") and float(medicine["price"] or 0) <= 0:
        persist_reference_price(medicine_id, result["reference"], result.get("reference_pack"))
    return jsonify(result)


# ==========================================================
# Search by Brand
# ==========================================================

@medicine_bp.route("/brand/<brand>", methods=["GET"])
def brand_search(brand):

    medicines = search_by_brand(brand)

    return jsonify({
        "success": True,
        "count": len(medicines),
        "data": [dict(row) for row in medicines]
    })


# ==========================================================
# Search by Category
# ==========================================================

@medicine_bp.route("/category/<category>", methods=["GET"])
def category_search(category):

    medicines = search_by_category(category)

    return jsonify({
        "success": True,
        "count": len(medicines),
        "data": [dict(row) for row in medicines]
    })


# ==========================================================
# Search by Composition
# ==========================================================

@medicine_bp.route("/composition/<composition>", methods=["GET"])
def composition_search(composition):

    medicines = search_by_composition(composition)

    return jsonify({
        "success": True,
        "count": len(medicines),
        "data": [dict(row) for row in medicines]
    })


# ==========================================================
# Cheapest Medicines
# ==========================================================

@medicine_bp.route("/cheapest", methods=["GET"])
def cheapest():

    medicines = cheapest_medicines()

    return jsonify({
        "success": True,
        "count": len(medicines),
        "data": [dict(row) for row in medicines]
    })


# ==========================================================
# Disease Guidance API
# ==========================================================

def _with_emergency(disease, query=""):
    """Add the emergency-numbers block when the guide or the searched words are urgent."""
    from backend.emergency import emergency_for

    from backend.medlineplus_guides import HOSPITAL_MAP_URL

    block = emergency_for(disease, query)
    if block:
        disease = dict(disease, emergency_contacts=block)
    if not disease.get("hospital_map"):
        disease = dict(disease, hospital_map={"url": HOSPITAL_MAP_URL})
    return disease


@medicine_bp.route("/disease", methods=["GET"])
def disease_guidance_api():
    """Curated guides first, then saved MedlinePlus topics, then the optional Gemini guide."""
    from backend.disease_service import find_guides, guide_by_id
    from backend.medlineplus_guides import source_info, topic_count

    query = request.args.get("q", "").strip()
    guide_id = request.args.get("id", "").strip()

    if guide_id:
        disease = guide_by_id(guide_id)
        if disease is None:
            return jsonify({"success": False, "data": None, "message": "Unknown condition."}), 404
        return jsonify({"success": True, "data": _with_emergency(disease), "matches": []})

    if not query:
        from backend.disease_service import get_all_guides_enriched

        everything = [_with_emergency(d) for d in get_all_guides_enriched()]
        return jsonify({
            "success": True,
            "data": everything[0],
            "all": everything,
            "saved_topics": {"count": topic_count(), "source": source_info()},
        })

    disease, matches = find_guides(query)

    if disease is None:
        # Optional Gemini guide (off unless MEDFINDER_AI_ASSISTANT=1); None on any failure.
        from backend.ai_assistant import ai_disease_guide
        disease = ai_disease_guide(query)

    if disease is None:
        return jsonify({
            "success": False,
            "data": None,
            "message": "We don't have a guide for that yet. Please choose one of the conditions listed, "
                       "or consult a doctor for symptoms that worry you.",
            "available": [{"id": d["id"], "name": d["name"]} for d in get_all_diseases()],
        }), 404

    return jsonify({
        "success": True,
        "data": _with_emergency(disease, query),
        "matches": matches,
    })


@medicine_bp.route("/disease/search", methods=["GET"])
def disease_search_api():
    """Names of curated guides and saved MedlinePlus topics that match a query (for the list)."""
    from backend.disease_service import find_guides

    query = request.args.get("q", "").strip()[:80]
    if not query:
        return jsonify({"success": True, "data": []})
    best, others = find_guides(query, limit=15)
    items = []
    if best is not None:
        items.append({"id": best["id"], "name": best["name"], "category": best["category"],
                      "source": "MedlinePlus" if best["id"].startswith("mp_") else "MED FINDER"})
    return jsonify({"success": True, "data": items + others})


@medicine_bp.route("/disease/medicines", methods=["GET"])
def disease_medicines_api():
    """Related catalog products for a curated condition (?id=) or AI guide relief keys (?keys=)."""
    from backend.disease_medicines import AI_RELIEF_KEYS, related_medicines

    from backend.disease_service import guide_by_id
    from backend.emergency import emergency_for

    disease_id = request.args.get("id", "").strip()
    if disease_id:
        disease = guide_by_id(disease_id)
        if disease is not None and emergency_for(disease):
            disease = dict(disease, relief=[], medicine_note=None)
        if disease is None:
            return jsonify({"success": False, "message": "Unknown condition."}), 404
    else:
        # Keys come from an AI-written guide, so only the AI allowlist is honoured.
        keys = [k.strip() for k in request.args.get("keys", "").split(",")
                if k.strip() in AI_RELIEF_KEYS][:5]
        disease = {"relief": keys, "medicine_note": None}
    return jsonify({"success": True, "data": related_medicines(disease)})


# ==========================================================
# AI Health Assistant API
# ==========================================================

@medicine_bp.route("/assistant", methods=["POST"])
def assistant_chat_api():

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({
            "success": False,
            "message": "Message is required."
        }), 400

    reply = process_assistant_query(user_message)

    return jsonify({
        "success": True,
        "reply": reply
    })


# ==========================================================
# Prescription OCR API
# ==========================================================

@medicine_bp.route("/ocr", methods=["POST"])
def prescription_ocr_api():

    if "file" not in request.files:
        return jsonify({
            "success": False,
            "message": "No prescription file uploaded."
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "success": False,
            "message": "Empty file."
        }), 400

    result = parse_prescription_medicines(file)

    return jsonify(result)


# ==========================================================
# Scans and reports guide (MRI, CT, X-ray, ultrasound)
# ==========================================================

@medicine_bp.route("/scans", methods=["GET"])
def scan_guide_api():
    from backend.scan_guide import get_guide

    return jsonify({"success": True, "data": get_guide()})


@medicine_bp.route("/scan-report", methods=["POST"])
def scan_report_api():
    """Explain a written scan report in simple words. Accepts JSON {"text": ...}, a form
    field "text", or an uploaded file "file" (JPG, PNG, PDF or TXT). Never diagnoses."""
    from backend import report_explainer

    text = ""
    images = []
    if request.is_json:
        text = str((request.get_json(silent=True) or {}).get("text") or "")
    else:
        text = request.form.get("text", "")
        upload = request.files.get("file")
        if upload is not None and upload.filename:
            file_text, images, error = report_explainer.read_upload(upload)
            if error:
                return jsonify({"success": False, "message": error}), 400
            text = (text + "\n" + file_text).strip()
    if not text.strip() and not images:
        return jsonify({"success": False,
                        "message": "Paste the text of your report or upload a photo or PDF of it."}), 400
    expected = request.form.get("scan_type") if not request.is_json else None
    expected = expected if expected in ("xray", "mri") else None
    return jsonify(report_explainer.explain(text, images, expected))
