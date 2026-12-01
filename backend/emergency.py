"""
Emergency detection and India emergency numbers, shared by the Disease page and the
AI Assistant. Detection uses whole-word patterns (so "keystroke" is not a stroke, while
"heatstroke" and "heat stroke" are treated as the emergency they are). It never says what
a person has: it only tells them to call for help when the words describe an emergency.
"""

import re

NUMBERS = [
    {"number": "112", "label": "National emergency number (police, fire, ambulance)"},
    {"number": "108", "label": "Ambulance (available in many states)"},
    {"number": "102", "label": "Ambulance for mothers and children (available in many states)"},
]
MENTAL_HEALTH = {"number": "14416", "label": "Tele-MANAS, free mental health helpline"}

CALL_NOW = "Call now. Do not wait, and do not drive yourself."
NOTE = ("Ambulance numbers vary by state. If 108 or 102 does not connect, call 112.")

_PHRASES = [
    r"heart attack", r"cardiac arrest", r"heart pain", r"pain in (?:my |the )?(?:heart|chest)",
    r"chest (?:pain|tightness|pressure|ache)", r"crushing chest", r"stroke", r"heat ?stroke",
    r"sudden (?:weakness|numbness|paralysis|confusion)", r"face drooping", r"slurred speech",
    r"severe bleeding", r"bleeding (?:heavily|badly|a lot|too much|won'?t stop|that won'?t stop)",
    r"heavy bleeding", r"vomiting blood", r"vomit(?:ing)? blood", r"blood in vomit",
    r"coughing (?:up )?blood", r"(?:can'?t|cannot|can not|unable to) breathe",
    r"(?:difficulty|trouble|struggling) (?:in )?breathing", r"short(?:ness)? of breath",
    r"not breathing", r"choking", r"poisoning", r"poisoned", r"swallowed (?:poison|acid|kerosene)",
    r"overdose", r"seizures?", r"having (?:a )?fit", r"convulsions?", r"unconscious",
    r"passed out", r"not responding", r"anaphylaxis", r"severe allergic", r"snake ?bite",
    r"electric shock", r"electrocuted", r"drowning", r"severe burn", r"head injury",
    r"sepsis", r"meningitis", r"pulmonary embolism", r"aneurysm",
]
_SELF_HARM = [r"suicide", r"suicidal", r"kill myself", r"end my life", r"self harm", r"hurt myself"]

_EMERGENCY = re.compile(r"\b(?:" + "|".join(_PHRASES) + r")\b", re.IGNORECASE)
_SELF = re.compile(r"\b(?:" + "|".join(_SELF_HARM) + r")\b", re.IGNORECASE)

# Saved MedlinePlus topics and curated guides that are urgent by nature.
URGENT_TOPICS = {
    "heart attack", "sudden cardiac arrest", "chest pain", "angina", "stroke", "ischemic stroke",
    "hemorrhagic stroke", "anaphylaxis", "choking", "poisoning", "carbon monoxide poisoning",
    "opioid overdose", "seizures", "sepsis", "meningitis", "pulmonary embolism", "shock",
    "bleeding", "gastrointestinal bleeding", "heat illness", "burns", "electrical injuries",
    "head injuries", "traumatic brain injury", "concussion", "breathing problems", "fainting",
    "aneurysms", "brain aneurysm", "aortic aneurysm", "animal bites",
    "drowning", "appendicitis", "suicide",
}


def _clean(text):
    return " ".join((text or "").replace("’", "'").split())


def is_emergency_text(text):
    """True if the words describe an emergency (heart attack, can't breathe, poisoning, ...)."""
    text = _clean(text)
    return bool(_EMERGENCY.search(text) or _SELF.search(text))


def is_self_harm_text(text):
    return bool(_SELF.search(_clean(text)))


def contacts(self_harm=False):
    """The block the UI shows: numbers, the call-now line and the state note."""
    numbers = list(NUMBERS)
    if self_harm:
        numbers.append(MENTAL_HEALTH)
    return {"numbers": numbers, "call_now": CALL_NOW, "note": NOTE,
            "title": "This may be an emergency"}


def emergency_for(guide, query=""):
    """Contacts for a guide payload (or for a query alone), or None when not urgent."""
    names = []
    if guide:
        names = [guide.get("name") or "", guide.get("id") or ""] + list(guide.get("also_called") or [])
    urgent = is_emergency_text(query) or any(
        n.lower() in URGENT_TOPICS or is_emergency_text(n) for n in names if n)
    if not urgent:
        return None
    self_harm = is_self_harm_text(query) or any("suicide" in n.lower() for n in names)
    return contacts(self_harm)


def assistant_reply(self_harm=False):
    """Assistant text for an emergency. Links use the tel: scheme so a phone can dial."""
    lines = [
        "🚨 **EMERGENCY WARNING**: Based on what you described, please get emergency medical "
        "help right away. " + CALL_NOW,
        "• [Call 112](tel:112): national emergency number",
        "• [Call 108](tel:108): ambulance (many states)",
        "• [Call 102](tel:102): ambulance for mothers and children (many states)",
    ]
    if self_harm:
        lines.append("• [Call 14416](tel:14416): Tele-MANAS, free mental health helpline")
    lines.append("Ambulance numbers vary by state; if one does not connect, call 112. "
                 "Do not delay hospital care, and do not wait for this chat to answer.")
    return "\n".join(lines)
