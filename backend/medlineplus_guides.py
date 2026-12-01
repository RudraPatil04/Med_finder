"""
Saved MedlinePlus health topics, used by the Disease page for conditions outside the
30 curated guides. Read from backend/data/medlineplus_conditions.json (built once by
etl/import_medlineplus_topics.py), so it works offline. No doses, no diagnoses, and no
medicines are listed for these topics: related medicines stay limited to the curated
guides, which use only the local catalog.
"""

import difflib
import json
import re
import threading
from pathlib import Path

from backend.symptom_phrases import phrase_titles

DATA_FILE = Path(__file__).resolve().parent / "data" / "medlineplus_conditions.json"

EMERGENCY = ("This is general information, not a diagnosis. See a doctor about symptoms that "
             "worry you. Get emergency help (call 112 in India) for severe pain, breathing "
             "difficulty, chest pain, fainting, heavy bleeding or sudden weakness.")
from backend.disease_service import SEE_DOCTOR as MEDICINE_NOTE  # one wording everywhere

HOSPITAL_MAP_URL = "https://www.google.com/maps/search/hospital+near+me"

# Saved topics where common over-the-counter symptom relief makes sense. The keys are the same
# catalog lookups the 30 curated guides use (disease_medicines.RELIEF_PRODUCTS), so the same
# rules apply: exact ingredient set, a recorded price, never a restricted class, no dose shown.
# Anything that needs a doctor's assessment is left out on purpose.
SAVED_RELIEF = {
    "Headache": ["paracetamol", "ibuprofen"],
    "Migraine": ["paracetamol", "ibuprofen"],
    "Fever": ["paracetamol", "ors"],
    "Common Cold": ["cold_combo", "paracetamol", "cetirizine", "levocetirizine"],
    "Flu": ["paracetamol", "ors"],
    "Sore Throat": ["paracetamol"],
    "Allergy": ["cetirizine", "levocetirizine", "loratadine", "fexofenadine"],
    "Hay Fever": ["cetirizine", "levocetirizine", "loratadine", "fexofenadine"],
    "Itching": ["cetirizine", "levocetirizine"],
    "Heartburn": ["antacid_simethicone", "famotidine", "pantoprazole", "omeprazole"],
    "Indigestion": ["antacid_simethicone", "famotidine", "pantoprazole", "omeprazole"],
    "Nausea and Vomiting": ["ors"],
    "Dehydration": ["ors"],
    "Back Pain": ["diclofenac_gel", "paracetamol"],
    "Pain": ["paracetamol"],
    "Period Pain": ["paracetamol"],
    "Arthritis": ["diclofenac_gel"],
    "Athlete's Foot": ["clotrimazole_topical", "terbinafine_topical"],
    "Fungal Infections": ["clotrimazole_topical"],
    # --- Added: mild, self-limiting conditions. Only products found in the catalog are ever shown. ---
    "Cough": ["ambroxol_syrup", "dextromethorphan_syrup"],
    "Gas": ["simethicone", "antacid_simethicone"],
    "Constipation": ["bisacodyl"],
    "Motion Sickness": ["dimenhydrinate"],
    "Gastroenteritis": ["ors", "zinc_oral"],
    "Rotavirus Infections": ["ors", "zinc_oral"],
    "Norovirus Infections": ["ors"],
    "Foodborne Illness": ["ors"],
    "Sprains and Strains": ["diclofenac_gel", "paracetamol"],
    "Sports Injuries": ["diclofenac_gel", "paracetamol"],
    "Bursitis": ["diclofenac_gel", "paracetamol"],
    "Tendinitis": ["diclofenac_gel", "paracetamol"],
    "Osteoarthritis": ["diclofenac_gel", "paracetamol"],
    "Back Injuries": ["diclofenac_gel", "paracetamol"],
    "Knee Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Ankle Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Elbow Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Shoulder Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Wrist Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Hand Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Foot Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Hip Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Leg Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Arm Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Neck Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Finger Injuries and Disorders": ["paracetamol"],
    "Toe Injuries and Disorders": ["paracetamol"],
    "Heel Injuries and Disorders": ["diclofenac_gel", "paracetamol"],
    "Premenstrual Syndrome": ["paracetamol", "ibuprofen"],
    "Sinusitis": ["paracetamol", "cetirizine", "levocetirizine"],
    "Insect Bites and Stings": ["cetirizine", "levocetirizine"],
    "Mosquito Bites": ["cetirizine", "levocetirizine"],
    "Bed Bugs": ["cetirizine", "levocetirizine"],
    "Poison Ivy, Oak, and Sumac": ["cetirizine", "levocetirizine"],
    "Wounds and Injuries": ["povidone_iodine"],
    "Blisters": ["povidone_iodine"],
    "Tinea Infections": ["clotrimazole_topical", "terbinafine_topical"],
}

_lock = threading.Lock()
_state = {}


def _norm_words(text):
    """Lowercase words with a plural 's' removed, so 'kidney stone' finds 'Kidney Stones'."""
    words = re.findall(r"[a-z0-9]+", (text or "").lower().replace("'s", ""))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words]


def _norm(text):
    return " ".join(_norm_words(text))


def _load():
    with _lock:
        if "topics" in _state:
            return _state
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"MedlinePlus topics unavailable ({error})")
            data = {"topics": []}
        topics = data.get("topics") or []
        names = []
        for topic in topics:
            labels = [topic["name"]] + list(topic.get("also_called") or [])
            names.append([(_norm(label), set(_norm_words(label))) for label in labels])
        _state.update(meta={k: v for k, v in data.items() if k != "topics"},
                      topics=topics, names=names,
                      by_id={t["id"]: t for t in topics})
        return _state


def topic_count():
    return len(_load()["topics"])


def _tier(labels, q, q_words):
    best = None
    for i, (label, words) in enumerate(labels):
        if label == q:
            tier = 0 if i == 0 else 1          # exact title, then exact synonym
        elif q_words and q_words <= words:
            tier = 2
        elif label.startswith(q):
            tier = 3
        elif re.search(r"\b" + re.escape(q), label):
            tier = 4
        else:
            continue
        # Shorter labels are closer matches ("Asthma" before "Asthma in Children").
        key = (tier, len(label))
        best = key if best is None or key < best else best
    return best


def search_topics(query, limit=10):
    """MedlinePlus topics matching the query, best first: [(tier, topic)].

    Everyday phrases ("heart pain", "tooth pain") are mapped first, with tier -1.
    """
    q = _norm(query)
    if not q:
        return []
    state = _load()
    by_title = {t["name"].lower(): t for t in state["topics"]}
    mapped = [by_title[t.lower()] for t in phrase_titles(query) if t.lower() in by_title]
    if mapped:
        rest = [(tier, topic) for tier, topic in _search_titles(q, state, limit + len(mapped))
                if topic not in mapped]
        return ([(-1, topic) for topic in mapped] + rest)[:limit]
    return _search_titles(q, state, limit)


def _search_titles(q, state, limit):
    q_words = set(q.split())
    scored = []
    for index, labels in enumerate(state["names"]):
        key = _tier(labels, q, q_words)
        if key is not None:
            scored.append((key, index))
    scored.sort()
    results = [(key[0], state["topics"][index]) for key, index in scored[:limit]]
    if len(results) < limit:
        seen = {topic["id"] for _t, topic in results}
        results += [(5, topic) for topic in _related(q, state, limit - len(results)) if topic["id"] not in seen]
    return results


# Words too common in topic titles to show that two topics are related.
_GENERIC = {"pain", "disease", "disorder", "problem", "injury", "infection", "and", "of", "in", "the",
            "for", "or", "other", "care", "health", "test", "syndrome", "cancer", "children", "women", "men"}


def _related(q, state, limit):
    """Topics that share a meaningful word with the query, or have a near-spelling (typos)."""
    q_words = [w for w in q.split() if w not in _GENERIC and len(w) > 2] or [w for w in q.split() if len(w) > 2]
    scored = []
    n = max(len(q_words), 1)
    for index, labels in enumerate(state["names"]):
        best = 0.0
        for i, (label, words) in enumerate(labels):
            total = 0.0
            for w in q_words:
                if w in words:
                    total += 1.0
                else:       # near-spelling (typos): "kidny" ~ "kidney"
                    ratio = max((difflib.SequenceMatcher(None, w, lw).ratio()
                                 for lw in words if len(lw) > 3 and abs(len(lw) - len(w)) <= 3), default=0)
                    total += ratio if ratio >= 0.82 else 0
            score = total / n - (0.05 if i else 0)     # a synonym is a weaker signal than the title
            best = max(best, score)
        if best > 0.4:
            scored.append((-best, len(labels[0][0]), index))
    scored.sort()
    return [state["topics"][index] for _s, _l, index in scored[:limit]]


def source_info():
    meta = _load()["meta"]
    return {"name": "MedlinePlus, U.S. National Library of Medicine",
            "edition": meta.get("edition"), "license": meta.get("license")}


def guide(topic):
    """A Disease-page guide for one saved topic."""
    src = source_info()
    groups = topic.get("groups") or []
    relief = list(SAVED_RELIEF.get(topic["name"], []))
    credit = topic.get("credit")
    if topic.get("emergency_number_adapted"):
        credit = ((credit + " ") if credit else "") + "Emergency number changed from 911 to India's 112."
    return {
        "id": topic["id"],
        "name": topic["name"],
        "category": topic.get("category") or "Health topic",
        "severity": "General information",
        "emergency": EMERGENCY,
        "summary": None,
        "symptoms": [], "causes": [], "lifestyle": [], "diet": [],
        "keywords": list(topic.get("also_called") or []),
        "also_called": list(topic.get("also_called") or [])[:6],
        "groups": groups,
        "sections": topic.get("sections") or [],
        "relief": relief,
        "medicine_note": None if relief else MEDICINE_NOTE,
        "prevention": topic.get("prevention") or [],
        "see_doctor": topic.get("see_doctor") or [],
        "hospital_map": {"url": HOSPITAL_MAP_URL},
        "source": {
            "name": src["name"],
            "url": topic.get("url"),
            "edition": src["edition"],
            "credit": credit,
        },
    }


def guide_by_id(topic_id):
    topic = _load()["by_id"].get(topic_id)
    return guide(topic) if topic else None


def topic_for(names):
    """The saved topic for the first of these names that is a saved title or synonym, or None."""
    for name in names:
        for tier, topic in search_topics(name, limit=1):
            if 0 <= tier <= 1:
                return topic
    return None


def topic_url_for(names):
    topic = topic_for(names)
    return (topic.get("url"), topic["name"]) if topic else None
