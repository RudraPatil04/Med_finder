"""
Optional second opinion on a CHEST X-ray from a trained lung model. Two model files are supported:
v3 (models/lung_xrv.onnx): multi-label pneumonia / TB / emphysema heads on the torchxrayvision
DenseNet trained on 7 hospital datasets; used when present. v2 (models/lung_xray.onnx): 4-class
classifier on two public Kaggle chest X-ray datasets (no disease, pneumonia, COVID-19, TB). Trained and measured outside this repo (see the .json next to the
model for the held-out test numbers); the app only runs the exported ONNX file.

On when models/lung_xray.onnx (+ .json) exists, or MEDFINDER_LUNG_MODEL points at another .onnx
file, AND onnxruntime is installed. MEDFINDER_LUNG_MODEL=0 turns it off. The model file is not in
git (16 MB, trained on the owner's laptop in D:/ml_lung); copy it into models/.
It runs only when the Gemini check says the picture is a chest X-ray, because the model was
trained on chest X-rays only and gives meaningless answers on anything else.

Rules kept from the scan check:
- Never "normal": the no-disease class is shown as "no match to the disease classes".
- Always labelled as a trained model with its measured accuracy, not a diagnosis.
"""

import json
import os
from pathlib import Path

MODEL_ENV = "MEDFINDER_LUNG_MODEL"

# model class name -> (plain name shown, condition card key or None).
# v2 (mixed-source) uses the first four; v1 names are kept so an old file still reads.
CLASS_INFO = {
    "No disease": ("No match to the disease classes", None),
    "Pneumonia": ("Pneumonia or lung infection", "pneumonia"),
    "COVID-19": ("COVID-19 lung changes", "pneumonia"),
    "Tuberculosis": ("Tuberculosis (TB)", "tuberculosis"),
    "Bacterial Pneumonia": ("Pneumonia (bacterial type)", "pneumonia"),
    "Viral Pneumonia": ("Pneumonia (viral type)", "pneumonia"),
    "Corona Virus Disease": ("COVID-19 lung changes", "pneumonia"),
    "Normal": ("No match to the disease classes", None),
}
NO_DISEASE = ("No disease", "Normal")
CHEST_WORDS = ("chest", "lung", "thorax", "thoracic")
LUNG_FINDINGS = ("pneumonia", "tuberculosis", "pleural_effusion", "collapsed_lung", "lung_mass")

_cache = {}


MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
# The multi-hospital model (v3, lung_xrv.onnx) is used when present, else the older v2 file.
DEFAULT_MODELS = (MODELS_DIR / "lung_xrv.onnx", MODELS_DIR / "lung_xray.onnx")

RELIABILITY = ("pneumonia", "tb", "emphysema")
# v3 multi-label model: key -> (plain name, condition card key, measured note, weak?)
V3_INFO = {
    "pneumonia": ("Pneumonia or lung infection", "pneumonia", None, False),
    "tb": ("Tuberculosis (TB)", "tuberculosis", None, True),
    "emphysema": ("Emphysema (a sign of COPD)", None, None, True),
}


def _paths():
    path = (os.environ.get(MODEL_ENV) or "").strip()
    if path.lower() in ("0", "off", "false", "no"):
        return None, None
    if path:
        onnx = Path(path)
    else:
        onnx = next((m for m in DEFAULT_MODELS if m.is_file()), DEFAULT_MODELS[-1])
    return onnx, onnx.with_suffix(".json")


def enabled():
    onnx, meta = _paths()
    if not onnx or not onnx.is_file() or not meta.is_file():
        return False
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return True


def _load():
    onnx, meta_path = _paths()
    key = str(onnx)
    if key not in _cache:
        import onnxruntime

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        session = onnxruntime.InferenceSession(str(onnx), providers=["CPUExecutionProvider"])
        _cache[key] = (session, meta)
    return _cache[key]


def is_chest(check):
    part = (check.get("body_part") or "").lower()
    return any(w in part for w in CHEST_WORDS) or check.get("finding") in LUNG_FINDINGS


def _is_v3(meta):
    return isinstance(meta.get("thresholds"), dict) and set(meta.get("classes") or []) <= set(V3_INFO)


def _tensor(image, meta):
    from backend import lung_preprocess, lung_xrv_preprocess

    if _is_v3(meta):
        return lung_xrv_preprocess.preprocess(image)
    if meta.get("classes") and meta["classes"][0] == "No disease":  # v2 mixed-source model
        return lung_preprocess.preprocess(image)
    raise ValueError("unknown lung model file")


def _pct(x):
    return f"{round(float(x) * 100)}%"


def _v3_note(key, h):
    """One plain line of measured numbers for a disease, from the model's .json."""
    if not h:
        return ""
    sens, spec = h.get("sensitivity"), h.get("specificity")
    where = {"pneumonia": "a children's hospital it never trained on",
             "tb": "a US hospital it never trained on",
             "emphysema": "new patients from a hospital set it did train on"}[key]
    text = f"Tested on {where}: caught {_pct(sens)} of cases, wrongly flagged {_pct(1 - spec)} of others."
    if key == "tb":
        text += " Weak: it misses most TB at a new hospital."
    if key == "emphysema":
        text += " Weak: an X-ray alone is a poor test for COPD (a breathing test is used), and children's X-rays are often flagged."
    return text


def _check_v3(probs, meta):
    thresholds = meta["thresholds"]
    headline_metrics = meta.get("headline") or {}
    rows, flagged = [], []
    for key, p in zip(meta["classes"], [float(v) for v in probs]):
        name, card_key, _, weak = V3_INFO[key]
        hit = p >= float(thresholds[key])
        rows.append({"class": key, "name": name, "percent": round(p * 100), "flagged": hit, "weak": weak,
                     "alert_percent": round(float(thresholds[key]) * 100),
                     "note": _v3_note(key, headline_metrics.get(key))})
        if hit:
            flagged.append((RELIABILITY.index(key), key))
    # flagged first (most reliable head first), then the rest; each bar is read against its own alert level
    rows.sort(key=lambda r: (not r["flagged"], RELIABILITY.index(r["class"])))
    flagged.sort()  # most reliable head first: pneumonia, then TB, then emphysema
    if flagged:
        names = [V3_INFO[k][0] for _, k in flagged]
        headline = "The trained lung model may see signs of: " + ", ".join(names)
        advice = "A pattern match, not a diagnosis. Show the original X-ray and report to your doctor."
        card_key = next((V3_INFO[k][1] for _, k in flagged if V3_INFO[k][1]), None)
        top_key = flagged[0][1]
    else:
        headline = "The trained lung model did not flag pneumonia, TB or emphysema"
        advice = ("This does not mean the X-ray is normal: the model only checks for these 3 and can miss them, "
                  "most of all TB. A doctor reading the original film decides that.")
        card_key, top_key = None, None
    label = ("Trained lung model: built on a model trained on X-rays from 7 hospital datasets, then taught "
             "pneumonia, TB and emphysema with open data from China, the USA, Belarus and NIH. Not a diagnosis.")
    caution = (f"Healthy adults from a hospital it never saw were flagged {_pct(headline_metrics.get('montgomery_healthy_flagged_any_disease', 0.25))} "
               "of the time. Phone photos of films are harder than the test images.")
    return {"label": label, "headline": headline, "advice": advice, "top_class": top_key,
            "top_percent": next((r["percent"] for r in rows if r["class"] == top_key), None), "card_key": card_key, "classes": rows,
            "external_note": caution, "version": 3}


def _softmax(values):
    import numpy as np

    v = np.asarray(values, dtype=np.float64)
    e = np.exp(v - v.max())
    return e / e.sum()


def check(image):
    """{"top": ..., "classes": [...], ...} for one PIL image, or None if the model is off or fails."""
    if not enabled():
        return None
    try:
        session, meta = _load()
        name = session.get_inputs()[0].name
        out = session.run(None, {name: _tensor(image, meta)})[0][0]
        if _is_v3(meta):
            return _check_v3(out, meta)
        probs = out if meta.get("output") == "probabilities" else _softmax(out)
    except Exception as error:  # a broken model file must never break the page
        print(f"Lung model: not used ({error})")
        return None

    classes = meta["classes"]
    recall = (meta.get("test") or {}).get("recall") or {}
    ranked = sorted(zip(classes, [float(p) for p in probs]), key=lambda x: -x[1])
    rows = [{"class": c, "name": CLASS_INFO.get(c, (c, None))[0], "percent": round(p * 100),
             "test_recall": recall.get(c)} for c, p in ranked]
    top_class, top_p = ranked[0]
    top_name, card_key = CLASS_INFO.get(top_class, (top_class, None))
    accuracy = (meta.get("test") or {}).get("accuracy")
    if top_class in NO_DISEASE:
        headline = "The trained lung model did not match this X-ray to any of its disease classes"
        advice = ("It only knows a few lung diseases and was trained on clean hospital images, so this does not "
                  "mean the X-ray is normal. A doctor reading the original film decides that.")
    else:
        headline = f"The trained lung model's closest match: {top_name} ({round(top_p * 100)}%)"
        advice = "A pattern match, not a diagnosis. Show the original X-ray and report to your doctor."
    label = ("Trained lung model (two public Kaggle chest X-ray datasets"
             + (f", {accuracy:.1f}% accurate on held-out images from them" if accuracy else "")
             + "). Not a diagnosis.")
    caution = ("Known weakness: on X-rays from hospitals outside its training data it often says pneumonia "
               "when the lungs are healthy. Phone photos of films are harder still.")
    return {"label": label, "headline": headline, "advice": advice, "top_class": top_class,
            "top_percent": round(top_p * 100), "card_key": card_key, "classes": rows,
            "external_note": caution}
