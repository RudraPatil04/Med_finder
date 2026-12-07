"""
Fixed-rule helpers for the Report box that need no AI:

- impression(text): the report's own conclusion ("Impression", "Conclusion", "Opinion"), copied
  word for word, so the person sees first what the radiologist wrote as the main point.
- measurements(text): lines where the report prints a value AND its own normal range, for example
  "Liver: 16.4 cm (normal up to 15 cm)" or "Haemoglobin 11.2 g/dL 13.0 - 17.0". Each is compared
  only with the range printed next to it. No range from us, and nothing about what it means.
"""

import re

HEADING = re.compile(r"^\s*(?:clinical\s+)?(impression|conclusion|opinion|final\s+impression|summary)\s*[:\-]*\s*(.*)$", re.I)
STOP_HEADING = re.compile(r"^\s*(advice|recommendation|note|dr\.?|consultant|radiologist|signature|electronically signed)\b", re.I)
MAX_IMPRESSION_LINES = 8

_NUM = r"(\d+(?:\.\d+)?)"
_UNIT = r"([a-zµμ%]+(?:/[a-z0-9µμ]+)?\.?)?"
# "(normal up to 15 cm)", "normal < 3 mm", "(normal 8 - 13 cm)", "ref: 13-17", "upto 6 mm"
RANGE = re.compile(
    r"(?:\(|\[|\b)(?:normal|ref(?:erence)?(?:\s*range)?|range|n)?\s*[:=]?\s*"
    r"(?:(?P<lo>\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(?P<hi>\d+(?:\.\d+)?)"
    r"|(?:up\s*to|upto|<|less than|below)\s*(?P<max>\d+(?:\.\d+)?)"
    r"|(?:>|more than|above|at least)\s*(?P<min>\d+(?:\.\d+)?))",
    re.I)
LINE = re.compile(r"^\s*(?P<name>[A-Za-z][A-Za-z ()/.,'-]{1,40}?)\s*[:\-]?\s*(?:measures\s*|is\s*)?"
                  r"(?P<value>\d+(?:\.\d+)?)(?!\s*[x×*]\s*\d)(?![\d.])\s*" + _UNIT.replace("(", "(?P<unit>", 1) + r"(?P<rest>.*)$", re.I)


def impression(text):
    """The report's own conclusion lines, word for word ([] when it has no such heading)."""
    lines = (text or "").splitlines()
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if not match or (match.group(1).lower() == "summary" and index < len(lines) // 2):
            continue
        found = [match.group(2).strip()] if match.group(2).strip() else []
        for following in lines[index + 1:]:
            if STOP_HEADING.match(following):
                break
            if following.strip():
                found.append(following.strip(" -•*\t"))
            if len(found) >= MAX_IMPRESSION_LINES:
                break
        return [line for line in found if len(line) >= 3]
    return []


def _status(value, lo, hi):
    if lo is not None and value < lo:
        return "Below the normal range printed on the report", "watch"
    if hi is not None and value > hi:
        return "Above the normal range printed on the report", "watch"
    return "Within the normal range printed on the report", "ok"


def measurements(text, limit=12):
    """[{name, value, range, status, tone}] for lines that print their own normal range."""
    rows = []
    for raw in (text or "").splitlines():
        line = " ".join(raw.split())
        match = LINE.match(line)
        if not match:
            continue
        rest = match.group("rest")
        found = RANGE.search(rest)
        if not found:
            continue
        before = rest[:found.start()]
        # The range must be the next thing on the line, or be marked "normal"/"ref", so that
        # "4 mm stone, 2 cm from the hilum" is never read as a range.
        marked = re.search(r"normal|ref|range", rest[max(0, found.start() - 12):found.end()], re.I)
        if not marked and before.strip(" ,;:(["):
            continue
        value = float(match.group("value"))
        lo = hi = None
        if found.group("lo") is not None:
            lo, hi = float(found.group("lo")), float(found.group("hi"))
            if lo > hi:
                continue
            printed = f"{found.group('lo')} to {found.group('hi')}"
        elif found.group("max") is not None:
            hi = float(found.group("max"))
            printed = f"up to {found.group('max')}"
        else:
            lo = float(found.group("min"))
            printed = f"at least {found.group('min')}"
        unit = (match.group("unit") or "").strip()
        status, tone = _status(value, lo, hi)
        name = match.group("name").strip(" :-,").strip()
        if not re.search(r"[A-Za-z]{2}", name):
            continue
        rows.append({"name": name, "value": f"{match.group('value')} {unit}".strip(),
                     "range": f"{printed} {unit}".strip(), "status": status, "tone": tone})
        if len(rows) >= limit:
            break
    return rows
