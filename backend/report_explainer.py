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

from backend import ocr_service, scan_guide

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


def _post(parts, deadline):
    """One JSON answer from Gemini, trying each key and model until the deadline."""
    import requests

    payload = {
        "systemInstruction": {"parts": [{"text": PROMPT}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1500,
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
            failures.append(f"{model}: {response.status_code}")
            if response.status_code == 429:
                quota_hit = True
            if response.status_code not in ocr_service.GEMINI_RETRY_NEXT_MODEL:
                break
        if quota_hit:
            ocr_service._gemini_rest_until[name] = time.monotonic() + ocr_service.GEMINI_KEY_COOLDOWN_SECONDS
    raise RuntimeError("Gemini returned no answer (" + "; ".join(failures or ["no key"]) + ")")


def _clean(value, limit):
    return " ".join(str(value or "").split())[:limit]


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
    for item in data.get("terms") or []:
        if isinstance(item, dict) and item.get("term") and item.get("meaning"):
            terms.append({"term": _clean(item["term"], 80), "meaning": _clean(item["meaning"], 300)})
    answer = {
        "is_scan_report": True,
        "scan_type": _clean(data.get("scan_type"), 80),
        "summary": _clean(data.get("summary"), 900),
        "terms": terms[:10],
        "questions": [_clean(q, 200) for q in (data.get("questions") or []) if str(q).strip()][:5],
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


def explain(text="", images=None):
    """The full explanation for a report given as text and/or page images."""
    images = images or []
    text = (text or "").strip()[:MAX_REPORT_CHARS]
    result = {"success": True, "disclaimer": scan_guide.DISCLAIMER, "urgent_note": scan_guide.URGENT_NOTE,
              "ai": None, "ai_status": "off", "read_by": "pasted text" if text else None}

    if ai_enabled() and (text or images):
        parts = [_image_part(image) for image in images[:3]]
        parts.append({"text": ("Report text:\n" + text) if text else "The report is in the image(s) above."})
        try:
            answer = parse_ai_answer(_post(parts, time.monotonic() + AI_TIMEOUT_SECONDS))
        except Exception as error:
            print(f"Report explainer: AI unavailable ({error})")
            answer = None
        if answer is None:
            result["ai_status"] = "unavailable"
        elif not answer.get("is_scan_report"):
            result["ai_status"] = "not_a_report"
        else:
            result["ai_status"] = "ok"
            if images and not text and answer.get("report_text"):
                text = answer["report_text"].strip()
                result["read_by"] = "Gemini AI"
            answer.pop("report_text", None)
            answer["label"] = AI_LABEL
            result["ai"] = answer

    if images and not text:
        try:
            text = _local_ocr(images).strip()[:MAX_REPORT_CHARS]
            result["read_by"] = "local OCR (Tesseract)"
        except Exception as error:
            print(f"Report explainer: local OCR failed ({error})")

    if len(text) < MIN_REPORT_CHARS and result["ai"] is None:
        result.update(success=False, message=(
            "The report text could not be read. Please paste the text of the report, "
            "or upload a clearer, straight photo of the printed page."))
        return result

    result["report_text"] = text
    result.update(scan_guide.offline_explanation(text))
    if result["ai"] is None:
        result["offline_message"] = (
            "AI explanation is not available right now, so only the built-in word list is shown below."
            if result["ai_status"] in ("off", "unavailable") else
            "This does not look like a scan report, so only the built-in word list is shown below.")
    return result
