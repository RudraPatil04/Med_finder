"""
AI check of an uploaded picture: is it a written scan report, or a scan image (X-ray, CT, MRI,
ultrasound)? For a scan image, Gemini (free AI Studio key, same as the prescription scanner)
describes what it sees and picks at most one possible finding from a fixed list, with a
confidence. The page then shows the matching sourced condition card (what to do, treatment,
precautions, when to get urgent care).

This is an AI aid, not a diagnosis:
- No model is trained here. Gemini is a general vision model, not a certified medical device,
  and a photo of a film or screen loses detail. A thin (hairline) crack can be missed, and
  something harmless can look like a break.
- "No obvious finding" is never shown as "normal": the page says the AI did not spot one and
  that only a doctor reading the original images can rule it out.
- Answers that diagnose, reassure, predict or name a medicine or dose are dropped.
"""

import json
import re

from backend import scan_conditions

MODALITIES = {"xray": "X-ray", "ct": "CT scan", "mri": "MRI scan", "ultrasound": "Ultrasound"}
FINDING_KEYS = sorted(scan_conditions.CONDITIONS)
CONFIDENCE = ("low", "medium", "high")
FRACTURE_TYPES = ("complete_or_displaced", "hairline_or_crack", "unclear")

PROMPT = """You look at ONE uploaded picture for a medicine information website in India. You are an assistant, not a doctor, and your answer is shown with a clear "not a diagnosis" warning.
First decide what the picture is:
- "report": a photo or scan of a WRITTEN radiology or test report (mostly text describing findings).
- "prescription": a doctor's prescription: a list of medicines with doses, timing and duration (often with "Rx").
- "scan_image": a medical image itself (X-ray film or screen, CT, MRI or ultrasound picture).
- "other": anything else.
Return ONLY a JSON object with these keys:
"kind": "report", "prescription", "scan_image" or "other".
"report_text": for "report" only, a faithful transcription of the report BODY. Leave out the letterhead, clinic or hospital name, doctor names and qualifications, lists of specialities or services, patient names, phone numbers, ID numbers, addresses and timings. Else "".
For "prescription" also fill "medicines": a list, one object per medicine, in the order written, with keys "name" (brand and strength as printed), "composition" (ingredients as printed, or ""), "dose" (as printed, for example "1-0-1"), "timing" (for example "After food", "Before breakfast"), "how_often" (for example "Daily", "Alternate day", "SOS"), "duration" (for example "10 days", "4 months"), "written_reason" (any handwritten or printed reason next to that medicine, spelled out in plain words, for example "urine infection"; else ""), "general_use" (one short plain sentence on what this medicine is commonly used for in general, not about this person; else ""), "unclear" (a list of the keys among "name", "dose", "timing", "how_often", "duration" and "written_reason" that are hard to read in the photo, so you are guessing; else []). "vitals": a list of the measurements written on the page, each {"name": "Blood pressure", "value": "130/84 mmHg"} copied as written (blood pressure, pulse, SpO2, temperature, weight, height, BMI); else []. "advice": a list of the doctor's advice and tests advised, each {"item": as written with abbreviations spelled out, for example "Ultrasound (USG) of the abdomen and pelvis", "meaning": one plain sentence on what this test or advice is and why such a test is generally done}; else []. "notes": a list of other handwritten notes in plain words (for example "Review after 10 days"), never patient details; else []. Copy only what is written; do not add medicines, doses, reasons or vitals. The rule below about not naming medicines does not apply to copying a prescription.
For "scan_image" also fill:
"modality": one of "xray", "ct", "mri", "ultrasound", or "unknown".
"body_part": short plain name, for example "left wrist", "chest", "knee", "brain".
"image_quality": "good", "fair" or "poor" (poor if blurred, cropped, glare, or a photo of a screen at an angle).
"finding": exactly one of %s, or "none_obvious" if you see no clear abnormality, or "unclear" if you cannot judge.
"fracture_type": only when finding is "fracture": "complete_or_displaced", "hairline_or_crack" or "unclear". Else "".
"confidence": "low", "medium" or "high" for the finding. Use "low" unless the sign is very clear. A photo of a film or screen should rarely be "high".
"observations": 2 to 4 short plain sentences describing what is visible and where (for example "There appears to be a thin dark line across the lower end of the forearm bone near the wrist."). Describe, do not conclude. Use words like "appears" and "may".
"why_unsure": one sentence on what limits this reading (image quality, view, missing other views, etc.).
Rules you must always follow:
- Never say the person has a condition, never say the image is normal or that nothing is wrong, never predict outcomes.
- Never name a medicine, dose or specific treatment.
- Plain text only inside strings."""

FORBIDDEN = re.compile(
    r"\b(you have|you are suffering|you suffer|diagnos(?:is|ed) (?:is|with)|prognosis|is normal|"
    r"nothing (?:is )?wrong|nothing to worry|not serious|no need to see|definitely|certainly|"
    r"rules? out|take (?:a |an )?(?:tablet|medicine|painkiller)|\d+(?:\.\d+)?\s*(?:mg|mcg|ml)\b)", re.I)


EXPECTED_NOTE = ("The person uploaded this in the {name} box. Allowed findings in this box: {keys}. "
                 "If the picture is clearly a different kind of scan, still fill \"modality\" truthfully.")


def prompt(expected=None):
    """System prompt; `expected` ("xray" or "mri") narrows the allowed findings."""
    keys = scan_conditions.BY_SCAN.get(expected) or FINDING_KEYS
    text = PROMPT % ", ".join(f'"{k}"' for k in keys)
    if expected in MODALITIES:
        text += "\n" + EXPECTED_NOTE.format(name=MODALITIES[expected], keys=", ".join(keys))
    return text


def _clean(value, limit):
    return " ".join(str(value or "").split())[:limit]


def _as_list(value):
    """Gemini sometimes sends one string or one object where a list was asked for."""
    if isinstance(value, list):
        return value
    if isinstance(value, (str, dict)) and value:
        return [value]
    return []


def _with_article(name):
    """'an X-ray', 'an MRI scan', 'an Ultrasound', 'a CT scan'."""
    return ("an " if name[:1] in "AEIOUXM" else "a ") + name


def parse(text, expected=None):
    """{"kind": ...} plus checked fields, or None when the answer is unusable or breaks a rule."""
    try:
        data = json.loads(re.sub(r"^```[a-z]*\s*|\s*```$", "", (text or "").strip()))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    kind = data.get("kind")
    if kind == "report":
        return {"kind": "report", "report_text": str(data.get("report_text") or "")[:6000]}
    if kind == "prescription":
        return _prescription(data)
    if kind != "scan_image":
        return {"kind": "other"}

    finding = data.get("finding")
    allowed = scan_conditions.BY_SCAN.get(expected) or FINDING_KEYS
    if finding not in allowed and finding not in ("none_obvious", "unclear"):
        finding = "unclear"
    confidence = data.get("confidence") if data.get("confidence") in CONFIDENCE else "low"
    quality = data.get("image_quality") if data.get("image_quality") in ("good", "fair", "poor") else "fair"
    if quality == "poor" and confidence == "high":
        confidence = "medium"
    modality = data.get("modality") if data.get("modality") in MODALITIES else "unknown"
    observations = [_clean(o, 240) for o in _as_list(data.get("observations")) if str(o).strip()][:4]
    result = {
        "kind": "scan_image",
        "modality": modality,
        "modality_name": MODALITIES.get(modality, "Scan image"),
        "body_part": _clean(data.get("body_part"), 60),
        "image_quality": quality,
        "finding": finding,
        "fracture_type": (data.get("fracture_type") if finding == "fracture"
                          and data.get("fracture_type") in FRACTURE_TYPES else ""),
        "confidence": confidence,
        "observations": observations,
        "why_unsure": _clean(data.get("why_unsure"), 240),
    }
    if not observations or FORBIDDEN.search(" ".join(observations + [result["why_unsure"]])):
        print("Scan image check: AI answer broke a safety rule; not shown.")
        return None
    if expected in MODALITIES and modality in MODALITIES and modality != expected:
        result["mismatch"] = (f"This looks like {_with_article(MODALITIES[modality])}, "
                              f"not {_with_article(MODALITIES[expected])}. "
                              f"For the best reading, upload it in the {MODALITIES[modality]} box.")
    result.update(_headline(result))
    if finding in scan_conditions.CONDITIONS:
        result["condition"] = scan_conditions.card(finding)
    return result


PRESCRIPTION_FIELDS = (("name", 80), ("composition", 160), ("dose", 30), ("timing", 60),
                       ("how_often", 40), ("duration", 40), ("written_reason", 80), ("general_use", 200))
UNCLEAR_FIELDS = ("name", "dose", "timing", "how_often", "duration", "written_reason")
# AI-written explanations must not diagnose or reassure; such lines are dropped, not shown.
UNSAFE_TEXT = re.compile(
    r"\b(you have|you are suffering|you suffer|diagnos(?:is|ed) (?:is|with)|prognosis|is normal|"
    r"nothing (?:is )?wrong|nothing to worry|not serious|no need to see|definitely|certainly|rules? out)", re.I)


def _safe(text):
    return "" if UNSAFE_TEXT.search(text) else text


def _pairs(items, first, second, limit=8):
    rows = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict):
            row = {first: _clean(item.get(first), 100), second: _clean(item.get(second), 240)}
        else:
            row = {first: _clean(item, 100), second: ""}
        if row[first]:
            rows.append(row)
    return rows[:limit]


def _medicine_name(name):
    """Keep Latin letters, digits and dose punctuation; drop stray characters a misread adds."""
    return " ".join(re.sub(r"[^A-Za-z0-9 .,/()%+\-]", "", name).split())


def _prescription(data):
    """Medicines, vitals, advice and notes copied from a prescription photo; cleaned and capped."""
    medicines = []
    for item in _as_list(data.get("medicines")):
        if not isinstance(item, dict):
            continue
        row = {key: _clean(item.get(key), limit) for key, limit in PRESCRIPTION_FIELDS}
        row["general_use"] = _safe(row["general_use"])
        clean = _medicine_name(row["name"])
        row["name_unclear"] = clean != " ".join(row["name"].split())
        row["name"] = clean
        flagged = " ".join(str(f).lower() for f in _as_list(item.get("unclear")))
        row["unclear"] = [k for k in UNCLEAR_FIELDS if k in flagged.replace(" ", "_")]
        has_detail = any(row[k] for k in ("composition", "dose", "timing", "how_often", "duration"))
        if len(re.sub(r"[^A-Za-z]", "", row["name"])) >= 3 and has_detail:
            medicines.append(row)
    if not medicines:
        return {"kind": "other"}
    advice = _pairs(data.get("advice"), "item", "meaning")
    for row in advice:
        row["meaning"] = _safe(row["meaning"])
    for test in data.get("tests_advised") or []:  # older answer shape
        if str(test).strip() and len(advice) < 8:
            advice.append({"item": _clean(test, 100), "meaning": ""})
    notes = [_clean(n, 160) for n in (data.get("notes") or []) if isinstance(n, str) and n.strip()][:6]
    return {"kind": "prescription", "medicines": medicines[:20],
            "vitals": _pairs(data.get("vitals"), "name", "value"), "advice": advice, "notes": notes}


def _headline(r):
    """The status line the page shows. Wording is fixed here, never taken from the AI."""
    where = f" in the {r['body_part']}" if r["body_part"] else ""
    if r["finding"] == "fracture":
        kind = {"complete_or_displaced": "a possible break",
                "hairline_or_crack": "a possible hairline crack"}.get(r["fracture_type"], "a possible fracture")
        return {"headline": f"The AI may see {kind}{where}", "tone": "alert",
                "advice": "Keep the part still and see a doctor today. Only a doctor reading the original images can confirm it."}
    if r["finding"] in scan_conditions.CONDITIONS:
        name = scan_conditions.CONDITIONS[r["finding"]]["name"]
        return {"headline": f"The AI may see signs that can go with: {name}", "tone": "alert",
                "advice": "This is only a possibility. Show the original images and report to your doctor."}
    if r["finding"] == "none_obvious":
        return {"headline": f"The AI did not spot an obvious problem{where}", "tone": "neutral",
                "advice": ("This does not mean the scan is normal. Small or hairline problems are easy to miss on a photo. "
                           "If you have pain, swelling or other symptoms, see a doctor.")}
    return {"headline": "The AI could not judge this image", "tone": "neutral",
            "advice": "Try a sharper, straight photo of the whole film, or ask the doctor or radiologist to explain it."}
