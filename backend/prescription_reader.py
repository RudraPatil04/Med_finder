"""
Plain-words view of a prescription read from a photo by the scan check (backend/scan_image.py).

What it adds to the AI's copy of the page, all with fixed rules written here:
- each vital sign (blood pressure, pulse, SpO2, temperature, BMI) read against general adult ranges;
- each dose like "1-0-1" spelled out as morning / afternoon / night;
- what each medicine is generally for: our checked ingredient table first (backend/ingredient_uses.py),
  else the AI's one-line general use, labelled as AI;
- a link to our search for every medicine, where cheaper products with the same ingredients show up.

Nothing here says what the person has or whether a medicine is right for them.
"""

import re
from urllib.parse import quote_plus

from backend import ingredient_uses

NOTE = ("General information to help you read your prescription, not medical advice. Take medicines exactly as "
        "your doctor wrote them, and ask your doctor or pharmacist before switching to another brand.")
VITALS_NOTE = "Usual ranges are for adults at rest; children, pregnancy and some illnesses differ."
USUAL = "In the usual range"

DOSE_SLOTS = {3: ("morning", "afternoon", "night"), 4: ("morning", "afternoon", "evening", "night")}
_HALF = {"½": "half", "1/2": "half", "0.5": "half", ".5": "half"}


def _number(text):
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(match.group()) if match else None


def _vital(name, value):
    """(status, tone) for one vital; tone is ok / watch / urgent / None when we have no rule."""
    key = (name or "").lower()
    if "pressure" in key or re.fullmatch(r"\s*b\.?\s*p\.?\s*", key):
        match = re.search(r"(\d{2,3})\s*/\s*(\d{2,3})", value or "")
        if not match:
            return None, None
        sys, dia = int(match.group(1)), int(match.group(2))
        if sys >= 180 or dia >= 120:
            return "Very high. Get medical care today", "urgent"
        # High is checked before low: 150/55 is high blood pressure, not low.
        if sys >= 140 or dia >= 90:
            return "High (usual is below 120/80)", "watch"
        if sys >= 130 or dia >= 80:
            return "A little high (usual is below 120/80)", "watch"
        if sys < 90 or dia < 60:
            return "Lower than usual (usual is about 90/60 to 120/80)", "watch"
        if sys >= 120:
            return "Slightly raised top number (usual is below 120/80)", "watch"
        return USUAL + " (below 120/80)", "ok"
    number = _number(value)
    if number is None:
        return None, None
    if "pulse" in key or "heart rate" in key or key.strip() in ("pr", "hr"):
        if number > 100:
            return "Faster than usual (usual is 60 to 100 a minute)", "watch"
        if number < 60:
            return "Slower than usual (usual is 60 to 100; can be normal in fit people)", "watch"
        return USUAL + " (60 to 100 a minute)", "ok"
    if "spo" in key or "oxygen" in key or "saturation" in key:
        if number <= 90:
            return "Low oxygen. Get medical care today", "urgent"
        if number < 95:
            return "Lower than usual (usual is 95% or more)", "watch"
        return USUAL + " (95% or more)", "ok"
    if "temp" in key:
        fahrenheit = number > 50
        if (fahrenheit and number >= 100.4) or (not fahrenheit and number >= 38):
            return "Fever (usual is below 99.5°F / 37.5°C)", "watch"
        if (fahrenheit and number >= 99.5) or (not fahrenheit and number >= 37.5):
            return "Slightly raised (usual is below 99.5°F / 37.5°C)", "watch"
        return USUAL, "ok"
    if "bmi" in key or "body mass" in key:  # cut-offs used for Indian adults
        if number < 18.5:
            return "Underweight (healthy for Indian adults is 18.5 to 22.9)", "watch"
        if number < 23:
            return USUAL + " (18.5 to 22.9 for Indian adults)", "ok"
        if number < 25:
            return "Overweight (healthy for Indian adults is 18.5 to 22.9)", "watch"
        return "Obese range (healthy for Indian adults is 18.5 to 22.9)", "watch"
    return None, None


def explain_dose(dose):
    """'1-0-1' -> '1 in the morning and 1 at night'; '' when the dose is not in that pattern."""
    parts = [p.strip() for p in re.split(r"\s*[-–]\s*", (dose or "").strip())]
    if len(parts) not in DOSE_SLOTS or not all(re.fullmatch(r"\d+(?:\.\d+)?|½|1/2|\.5", p) for p in parts):
        return ""
    taken = []
    for amount, slot in zip(parts, DOSE_SLOTS[len(parts)]):
        if amount in ("0", "0.0"):
            continue
        amount = _HALF.get(amount, amount.removesuffix(".0"))
        taken.append(f"{amount} {'at' if slot == 'night' else 'in the'} {slot}")
    if not taken:
        return ""
    return taken[0] if len(taken) == 1 else ", ".join(taken[:-1]) + " and " + taken[-1]


# Common prescription shorthand, spelled out. Only whole words are replaced.
SHORTHAND = {
    "od": "once a day", "qd": "once a day", "bd": "twice a day", "bid": "twice a day",
    "tds": "three times a day", "tid": "three times a day", "qid": "four times a day",
    "hs": "at bedtime", "sos": "only when needed (SOS)", "prn": "only when needed",
    "stat": "once, straight away", "ac": "before food", "pc": "after food",
    "bbf": "before breakfast", "abf": "after breakfast", "qod": "every other day",
}
_UNIT_WORDS = {"d": "day", "day": "day", "days": "day", "dys": "day", "w": "week", "wk": "week", "wks": "week",
               "week": "week", "weeks": "week", "m": "month", "mo": "month", "mon": "month", "month": "month",
               "months": "month", "y": "year", "yr": "year", "year": "year", "years": "year"}
_FRACTION_UNITS = {"7": "day", "52": "week", "12": "month"}  # "1/52" = 1 week, "2/12" = 2 months
_OPEN_DURATIONS = re.compile(r"^(continue|cont\.?|to continue|long term|lifelong|till review|until review|"
                             r"as advised|sos|when needed|as needed|stat|once)$", re.I)


def plain_words(text):
    """'BD after food' -> 'twice a day after food'; '' when nothing needed spelling out."""
    words = re.split(r"(\W+)", text or "")
    changed = [SHORTHAND.get(w.lower().strip("."), w) if w.strip(".").isalpha() else w for w in words]
    out = "".join(changed)
    return out if out != (text or "") else ""


def explain_duration(duration):
    """(plain, readable): '5d' -> ('5 days', True), '1/52' -> ('1 week', True), 'x3 doys' -> ('', False)."""
    text = " ".join((duration or "").lower().replace("×", "x").split()).strip(" .")
    text = re.sub(r"^(x|for)\s*", "", text)
    if not text:
        return "", True
    if _OPEN_DURATIONS.match(text):
        return plain_words(text) or "", True
    match = re.fullmatch(r"(\d+(?:\.\d+)?|½|one|two|three|four|five|six|seven|ten)\s*/\s*(7|52|12)", text)
    if match:
        amount, unit = match.group(1), _FRACTION_UNITS[match.group(2)]
    else:
        match = re.fullmatch(r"(\d+(?:\.\d+)?|½|one|two|three|four|five|six|seven|ten)\s*([a-z]+)\.?", text)
        if not match or match.group(2) not in _UNIT_WORDS:
            return "", False
        amount, unit = match.group(1), _UNIT_WORDS[match.group(2)]
    if amount == "½":
        amount = "half a"
    plural = "" if amount in ("1", "one", "half a") else "s"
    return f"{amount} {unit}{plural}", True


FIELD_NAMES = {"name": "medicine name", "dose": "dose", "timing": "timing", "how_often": "how often",
               "duration": "number of days", "written_reason": "written reason"}


def _checks(row, dose_plain, duration_ok):
    """Plain names of the parts of one medicine to check against the paper."""
    fields = list(row.get("unclear") or [])
    if row.get("name_unclear") and "name" not in fields:
        fields.insert(0, "name")
    if not duration_ok and "duration" not in fields:
        fields.append("duration")
    dose = (row.get("dose") or "").strip()
    if dose and not dose_plain and re.search(r"\d\s*[-–]\s*\d", dose) and "dose" not in fields:
        fields.append("dose")  # looks like a 1-0-1 pattern but does not read as one
    return [FIELD_NAMES[f] for f in FIELD_NAMES if f in fields]


def _use(medicine):
    uses = []
    for part in re.split(r"\s*(?:\+|,|&|\band\b)\s*", medicine.get("composition") or ""):
        name = re.sub(r"\(?\s*\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|iu|%)\b\)?|\bw/w\b|\bw/v\b|\bip\b|\bbp\b", " ", part, flags=re.I)
        name = " ".join(name.split())
        use = ingredient_uses.ingredient_use(name) if name else None
        if use and all(u["use"] != use for u in uses):
            uses.append({"ingredient": name.title(), "use": use})
    if uses:
        text = " ".join(u["use"] if len(uses) == 1 else f"{u['ingredient']}: {u['use']}" for u in uses)
        return text, "checked"
    if medicine.get("general_use"):
        return medicine["general_use"], "ai"
    return "", None


def search_query(medicine):
    """Search by brand name only (strength words like '500' stay, pack words go)."""
    name = re.sub(r"\b(tab(let)?s?|cap(sule)?s?|syr(up)?|inj(ection)?|susp(ension)?)\b\.?", " ",
                  medicine.get("name") or "", flags=re.I)
    return " ".join(name.split()) or (medicine.get("name") or "")


def build(checked):
    """The response block for a prescription the AI copied."""
    medicines = []
    for row in checked["medicines"]:
        use, use_source = _use(row)
        query = search_query(row)
        dose_plain = explain_dose(row.get("dose"))
        duration_plain, duration_ok = explain_duration(row.get("duration"))
        medicines.append({**row, "dose_plain": dose_plain, "duration_plain": duration_plain,
                          "timing_plain": plain_words(row.get("timing")),
                          "how_often_plain": plain_words(row.get("how_often")),
                          "check": _checks(row, dose_plain, duration_ok), "use": use,
                          "use_source": use_source, "search_url": "/search?q=" + quote_plus(query)})
    vitals = []
    for row in checked.get("vitals") or []:
        status, tone = _vital(row["name"], row["value"])
        vitals.append({**row, "status": status or "", "tone": tone})
    reasons = []
    for row in medicines:
        reason = row.get("written_reason")
        if reason and reason.lower() not in (r.lower() for r in reasons):
            reasons.append(reason)
    return {"summary": _summary(medicines, vitals, checked), "medicines": medicines, "vitals": vitals, "vitals_note": VITALS_NOTE if vitals else "",
            "advice": checked.get("advice") or [], "notes": checked.get("notes") or [],
            "reasons": reasons, "note": NOTE}


def _count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"


def _summary(medicines, vitals, checked):
    """Short lines at the top: what was read, and what to check against the paper."""
    parts = [_count(len(medicines), "medicine")]
    if vitals:
        parts.append(_count(len(vitals), "measurement"))
    advice = len(checked.get("advice") or [])
    if advice:
        parts.append(_count(advice, "test or advice item"))
    lines = ["We read " + (", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]) + " on the page."]
    unclear = sum(1 for m in medicines if m["check"])
    if unclear:
        lines.append(f"{_count(unclear, 'medicine')} {'has' if unclear == 1 else 'have'} handwriting that may be "
                     "misread. They are marked “Check on the paper”.")
    outside = sum(1 for v in vitals if v["tone"] in ("watch", "urgent"))
    if outside:
        lines.append(f"{_count(outside, 'measurement')} {'is' if outside == 1 else 'are'} outside the usual adult range.")
    return lines


_DOSE_LINE = re.compile(r"\b(tab|tablet|cap|capsule|syp|syrup|inj|drops?|ointment|cream)\b|\b\d\s*-\s*\d\s*-\s*\d\b", re.I)


def looks_like_prescription(text):
    """True for text that reads like a medicine list (Rx, several tablet lines or 1-0-1 doses)."""
    lines = [line for line in (text or "").splitlines() if _DOSE_LINE.search(line)]
    return len(lines) >= 3 or (bool(re.search(r"(^|\s)(rx|℞)\b", text or "", re.I)) and len(lines) >= 2)
