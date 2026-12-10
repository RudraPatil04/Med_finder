"""
Explain a written scan report (MRI, CT, X-ray, ultrasound) in simple words.

The person pastes the report text or uploads a photo, PDF or text file of it. Two layers:

1. Offline, always: scan_guide.offline_explanation() points out common report words,
   links condition names to saved MedlinePlus topics, and flags urgent phrases.
2. Optional AI: when a Gemini key is set (GEMINI_API_KEY, the same free AI Studio key the
   prescription scanner uses) and MEDFINDER_AI_REPORTS is not "0", Gemini writes a short
   plain-language summary of what the report says, explains its terms and suggests
   questions for the doctor. It is told never to diagnose, predict, or name treatments or
   medicines. Any answer that breaks those rules is dropped, and the offline layer is shown.

Images are read by Gemini when it is available, else by local Tesseract. Uploaded files are
handled in memory and never saved.
"""

import base64
import io
import json
import os
import re
import time

from backend import lung_model, ocr_service, prescription_reader, scan_conditions, scan_guide, scan_image

AI_FLAG = "MEDFINDER_AI_REPORTS"
AI_TIMEOUT_SECONDS = 35.0
# One slow model must not use up the whole wait: each call gets at most this long,
# so the next (lighter) model still gets a turn.
PER_CALL_SECONDS = 15.0
MAX_REPORT_CHARS = 6000
MIN_REPORT_CHARS = 20
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
REPORT_MODELS = ("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.5-flash")
AI_LABEL = "Written by Gemini AI from the text of your report. It may contain mistakes."

PROMPT = """You help people in India understand the words in their own written medical imaging report (MRI, CT, X-ray or ultrasound). You are not their doctor.
Return ONLY a JSON object with these keys:
"is_scan_report": true if the text is a medical imaging report, else false.
"report_text": if the input is an image, a faithful transcription of the report text (else an empty string). Leave out names, phone numbers, ID numbers and addresses.
"scan_type": short name of the scan, for example "MRI lumbar spine". Empty if unclear.
"summary": 2 to 4 short, simple sentences restating what the report itself says, in plain words. Start with "The report says". Do not add anything the report does not say.
"terms": an array of up to 10 objects {"term": a word or phrase copied from the report, "meaning": one simple sentence explaining what the word means in general}.
"questions": an array of 3 to 5 short questions the person could ask their doctor about this report.
Rules you must always follow:
- Never diagnose, never say what the person has, never say whether it is serious, never predict outcomes, and never say what caused it.
- Never name or suggest any medicine, dose, surgery, exercise or treatment.
- Explain words in general terms ("this word means ...", "the report describes ...").
- If something in the report usually needs prompt attention (for example bleeding, an acute stroke or a suspected cancer), say only that the person should contact their doctor soon.
- Plain text only inside the strings. Simple English for a non-medical reader."""

FORBIDDEN = re.compile(
    r"\b(you have|you are suffering|you suffer|diagnos(?:is|ed) (?:is|with)|prognosis|"
    r"you will (?:need|recover|be fine)|nothing to worry|not serious|very serious|"
    r"surgery is (?:needed|required)|take (?:a |an )?(?:tablet|medicine|painkiller)|"
    r"physiotherapy exercises|\d+(?:\.\d+)?\s*(?:mg|mcg|ml)\b)", re.I)


def ai_enabled():
    if os.environ.get(AI_FLAG, "").strip().lower() in ("0", "false", "no", "off"):
        return False
    return bool(ocr_service._gemini_keys())


def _models():
    preferred = os.environ.get("GEMINI_REPORT_MODEL", "").strip()
    return ([preferred] if preferred else []) + [m for m in REPORT_MODELS if m != preferred]


def _post(parts, deadline, system_prompt=None):
    """One JSON answer from Gemini, trying each key and model until the deadline."""
    import requests

    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt or PROMPT}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 4096,
                             "responseMimeType": "application/json"},
    }
    failures = []
    for name, key in ocr_service._gemini_keys():
        quota_hit = False
        for model in _models():
            remaining = deadline - time.monotonic()
            if remaining <= 0.5:
                raise TimeoutError("Gemini took too long (" + "; ".join(failures or ["no answer"]) + ")")
            try:
                response = requests.post(ocr_service.GEMINI_URL.format(model=model),
                                         headers={"x-goog-api-key": key}, json=payload,
                                         timeout=min(remaining, PER_CALL_SECONDS))
            except requests.RequestException as error:
                failures.append(f"{model}: {type(error).__name__}")
                continue
            if response.status_code == 200:
                data = response.json()
                content = ((data.get("candidates") or [{}])[0].get("content") or {})
                text = "\n".join(p.get("text", "") for p in content.get("parts") or [] if not p.get("thought")).strip()
                if text:
                    ocr_service._gemini_rest_until.pop(name, None)
                    return text
                failures.append(f"{model}: empty answer")
                continue
            failures.append(f"{name} {model}: {response.status_code} {_google_message(response)}".strip())
            if response.status_code == 429:
                quota_hit = True
            if response.status_code not in ocr_service.GEMINI_RETRY_NEXT_MODEL:
                break
        if quota_hit:
            ocr_service._gemini_rest_until[name] = time.monotonic() + ocr_service.GEMINI_KEY_COOLDOWN_SECONDS
    raise RuntimeError("Gemini returned no answer (" + "; ".join(failures or ["no key"]) + ")")


_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_\-]{10,}")


def _google_message(response):
    """Google's short error text (never contains the key; masked anyway to be safe)."""
    try:
        detail = (response.json().get("error") or {}).get("message", "")
    except Exception:
        detail = response.text[:200]
    return _KEY_PATTERN.sub("[key]", " ".join(str(detail or "").split()))[:160]


def safe_error(error):
    """The AI failure reason to show on the page: Google's own words, never a key."""
    return _KEY_PATTERN.sub("[key]", " ".join(str(error or "").split()))[:600]


def _clean(value, limit):
    return " ".join(str(value or "").split())[:limit]


def _text_of(value):
    """Gemini sometimes returns {"question": "..."} instead of a plain string."""
    if isinstance(value, dict):
        for key in ("question", "text", "q"):
            if isinstance(value.get(key), str):
                return value[key]
        return next((v for v in value.values() if isinstance(v, str)), "")
    return value if isinstance(value, str) else ""


def parse_ai_answer(text):
    """The checked AI explanation as a dict, or None if it is unusable or breaks a rule."""
    try:
        data = json.loads(re.sub(r"^```[a-z]*\s*|\s*```$", "", (text or "").strip()))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if not data.get("is_scan_report"):
        return {"is_scan_report": False}
    terms = []
    for item in scan_image._as_list(data.get("terms")):
        if isinstance(item, dict) and item.get("term") and item.get("meaning"):
            terms.append({"term": _clean(item["term"], 80), "meaning": _clean(item["meaning"], 300)})
    answer = {
        "is_scan_report": True,
        "scan_type": _clean(data.get("scan_type"), 80),
        "summary": _clean(data.get("summary"), 900),
        "terms": terms[:10],
        "questions": [q for q in (_clean(_text_of(q), 200) for q in scan_image._as_list(data.get("questions"))) if q][:5],
        "report_text": str(data.get("report_text") or "")[:MAX_REPORT_CHARS],
    }
    checked = " ".join([answer["summary"]] + [t["meaning"] for t in terms] + answer["questions"])
    if not answer["summary"] or FORBIDDEN.search(checked):
        print("Report explainer: AI answer broke a safety rule; not shown.")
        return None
    return answer


def _image_part(image):
    image = image.convert("RGB")
    image.thumbnail((2000, 2000))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return {"inline_data": {"mime_type": "image/jpeg",
                            "data": base64.b64encode(buffer.getvalue()).decode("ascii")}}


def _pdf_pages(data):
    """(text, [PIL images of pages without a text layer]) for up to 3 pages."""
    import fitz
    from PIL import Image

    texts, images = [], []
    with fitz.open(stream=data, filetype="pdf") as document:
        for page in list(document)[:ocr_service.MAX_PAGES]:
            text = page.get_text("text").strip()
            if len(text) >= ocr_service.MIN_READABLE_CHARS:
                texts.append(text)
            else:
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
                images.append(Image.open(io.BytesIO(pixmap.tobytes("png"))))
    return "\n".join(texts), images


def _local_ocr(images):
    text = []
    for image in images:
        text.append(ocr_service._ocr_image(image))
    return "\n".join(text)


def read_upload(file_storage):
    """(text, images, error) from an uploaded report. Nothing is written to disk."""
    from PIL import Image

    name = (file_storage.filename or "").lower()
    data = file_storage.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        return "", [], "The file is larger than 10 MB."
    suffix = os.path.splitext(name)[1]
    try:
        if suffix in (".txt", ".text"):
            return data.decode("utf-8", errors="ignore"), [], None
        if suffix == ocr_service.PDF_SUFFIX:
            text, images = _pdf_pages(data)
            return text, images, None
        if suffix in ocr_service.IMAGE_SUFFIXES or (file_storage.mimetype or "").startswith("image/"):
            image = Image.open(io.BytesIO(data))
            image.load()
            return "", [image], None
    except Exception as error:
        print(f"Report explainer: could not open upload ({error})")
        return "", [], "This file could not be opened. Try a clear photo (JPG or PNG), a PDF, or paste the text."
    return "", [], "Please upload a JPG, PNG or PDF of the report, or paste the text."


# Report words that point to one condition card when the report does not say "no ...".
TERM_TO_KEY = {"fracture": "fracture", "disc herniation": "herniated_disk", "disc bulge": "herniated_disk",
               "consolidation": "pneumonia", "fibroid": "uterine_fibroids"}


def _conditions_for(topics, terms=None):
    """Condition cards for conditions the report names as present (not after "no ...")."""
    keys = []
    for term in terms or []:
        key = TERM_TO_KEY.get(term["term"])
        if key and not term.get("not_seen") and key not in keys:
            keys.append(key)
    for topic in topics or []:
        key = scan_conditions.TOPIC_TO_KEY.get(topic["name"])
        if key and not topic.get("not_seen") and key not in keys:
            keys.append(key)
    return [scan_conditions.card(k) for k in keys[:3]]


def _ai_busy(ai_error):
    """True when Google was only overloaded or slow (503 / timeout), so a retry soon may work."""
    return "429" not in ai_error and ("503" in ai_error or "Timeout" in ai_error or "took too long" in ai_error)


def _scan_unchecked_message(expected, ai_error=""):
    """What to tell someone whose X-ray or MRI photo could not be checked by the AI."""
    name = "MRI" if expected == "mri" else "X-ray"
    if "429" in ai_error:
        reason = "the free AI service has used up its limit for now"
    elif _ai_busy(ai_error):
        reason = "Google's free AI is very busy right now"
    elif not ai_error:
        reason = "the AI did not give a usable answer"
    else:
        reason = "the AI service could not be reached"
    return (f"Your {name} photo was received, but it could not be checked because {reason}. "
            "Please try again in a few minutes. If you have the written report, you can upload it "
            "or paste its text in the Report box instead.")


def explain(text="", images=None, expected=None):
    """The full explanation for a report given as text and/or images.

    An uploaded picture is first checked by the AI: a written report is transcribed and
    explained; a scan image (X-ray, CT, MRI, ultrasound) gets the image check instead."""
    images = images or []
    text = (text or "").strip()[:MAX_REPORT_CHARS]
    result = {"success": True, "disclaimer": scan_guide.DISCLAIMER, "urgent_note": scan_guide.URGENT_NOTE,
              "ai": None, "ai_status": "off", "read_by": "pasted text" if text else None}
    use_ai = ai_enabled()
    deadline = time.monotonic() + AI_TIMEOUT_SECONDS

    if use_ai and images and not text:
        parts = [_image_part(image) for image in images[:3]]
        parts.append({"text": "Check the picture above."})
        ai_error = ""
        try:
            checked = scan_image.parse(_post(parts, deadline, scan_image.prompt(expected)), expected)
        except Exception as error:
            ai_error = safe_error(error)
            print(f"Scan image check: AI unavailable ({ai_error})")
            checked = None
        if checked is None:
            result["ai_status"] = "unavailable"
            result["ai_error"] = ai_error or "the AI answer could not be read"
            if expected in ("xray", "mri"):
                # A photo of the scan itself has no report text, so local OCR cannot help:
                # say plainly that the AI check did not run, instead of "no report text".
                result.update(success=False, kind="scan_unchecked", retryable=_ai_busy(ai_error),
                              message=_scan_unchecked_message(expected, ai_error))
                return result
        elif checked["kind"] == "scan_image":
            result.update(kind="scan_image", ai_status="ok", image_check=checked,
                          image_label=("AI aid from Gemini, not a diagnosis. Gemini is a general AI, not trained "
                                       "on scans; it can miss problems or see ones that are not there."))
            if expected in (None, "xray") and checked["modality"] in ("xray", "unknown") \
                    and lung_model.is_chest(checked):
                second = lung_model.check(images[0])
                if second:
                    if second["card_key"] and "condition" not in checked:
                        second["condition"] = scan_conditions.card(second["card_key"])
                    result["lung_model"] = second
            return result
        elif checked["kind"] == "prescription":
            result.update(kind="prescription", ai_status="ok", read_by="Gemini AI",
                          prescription=prescription_reader.build(checked),
                          image_label=("Read by Gemini AI from your photo. AI can misread handwriting: check every "
                                       "medicine name and dose against the paper prescription."))
            return result
        elif checked["kind"] == "report" and len(checked["report_text"].strip()) >= MIN_REPORT_CHARS:
            text = checked["report_text"].strip()[:MAX_REPORT_CHARS]
            result["read_by"] = "Gemini AI"
        elif checked["kind"] == "other":
            result.update(success=False, ai_status="not_a_report", message=(
                "This picture does not look like a scan or a scan report. Upload a photo of the X-ray, CT, MRI "
                "or ultrasound image, or of the written report."))
            return result

    if images and not text:
        try:
            text = _local_ocr(images).strip()[:MAX_REPORT_CHARS]
            result["read_by"] = "local OCR (Tesseract)"
        except Exception as error:
            print(f"Report explainer: local OCR failed ({error})")

    if len(text) < MIN_REPORT_CHARS:
        if images and not use_ai:
            message = ("No report text was found in this picture. If it is a picture of the scan itself (X-ray, CT, MRI "
                       "or ultrasound), the AI image check needs a Gemini key and an internet connection. "
                       "For a written report, paste the text or upload a clearer, straight photo.")
        elif images and result["ai_status"] == "unavailable":
            message = ("The AI could not be reached to read this picture, and no report text was found in it. "
                       "Please try again in a minute, or paste the report text.")
        else:
            message = ("The report text could not be read. Please paste the text of the report, "
                       "or upload a clearer, straight photo of the printed page.")
        result.update(success=False, message=message)
        return result

    if prescription_reader.looks_like_prescription(text):
        result.update(success=False, kind="prescription_text", message=(
            "This looks like a prescription (a list of medicines), not a scan report. Upload a clear photo of it "
            "here with the AI on to see each medicine explained, or use the prescription scanner to find cheaper "
            "options with the same ingredients."), scanner_url="/scanner")
        return result

    result["kind"] = "report"
    if use_ai:
        try:
            answer = parse_ai_answer(_post([{"text": "Report text:\n" + text}], deadline))
        except Exception as error:
            result["ai_error"] = safe_error(error)
            print(f"Report explainer: AI unavailable ({result['ai_error']})")
            answer = None
        if answer is None:
            result["ai_status"] = "unavailable"
        elif not answer.get("is_scan_report"):
            result["ai_status"] = "not_a_report"
        else:
            result["ai_status"] = "ok"
            answer.pop("report_text", None)
            answer["label"] = AI_LABEL
            result["ai"] = answer

    result["report_text"] = text
    result.update(scan_guide.offline_explanation(text))
    result["conditions"] = _conditions_for(result.get("topics"), result.get("terms"))
    if result["ai"] is None:
        result["offline_message"] = (
            "AI explanation is not available right now, so only the built-in word list is shown below."
            if result["ai_status"] in ("off", "unavailable") else
            "This does not look like a scan report, so only the built-in word list is shown below.")
    return result
