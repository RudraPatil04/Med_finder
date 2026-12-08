"""Short, fixed information notes shown next to fever guidance and fever medicines.

General information only: no doses, no product advice. A doctor decides treatment.
"""

from backend.medicine_data import normalize_medication_text, parse_composition

SEVERE_FEVER_NOTE = (
    "When a fever is severe, a paracetamol tablet alone may not be enough. Very high or "
    "long-lasting fever, repeated vomiting, not drinking or passing little urine, drowsiness or "
    "confusion need a doctor. A doctor may examine you, order tests, and give treatment such as "
    "IV fluids (a saline or dextrose drip) or other medicines. Only a doctor can decide this. "
    "This is general information, not medical advice."
)

# Ingredients that are mainly taken for fever.
_FEVER_INGREDIENTS = ("paracetamol", "acetaminophen")


def care_note_for_composition(composition):
    """SEVERE_FEVER_NOTE when the recorded composition contains a fever medicine, else None."""
    for part in parse_composition(composition):
        key = normalize_medication_text(part.get("ingredient_name"))
        if any(name in key for name in _FEVER_INGREDIENTS):
            return SEVERE_FEVER_NOTE
    return None
