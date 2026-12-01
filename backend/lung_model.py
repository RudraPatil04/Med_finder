"""
Optional second opinion on a CHEST X-ray from a small classifier trained on a public Kaggle
dataset (lungs-disease-dataset-4-types: bacterial pneumonia, viral pneumonia, COVID-19,
tuberculosis, no-disease). Trained and measured outside this repo (see the .json next to the
model for the held-out test numbers); the app only runs the exported ONNX file.

Off unless MEDFINDER_LUNG_MODEL points at the .onnx file AND onnxruntime is installed.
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

# model class name -> (plain name shown, condition card key or None)
CLASS_INFO = {
    "Bacterial Pneumonia": ("Pneumonia (bacterial type)", "pneumonia"),
    "Viral Pneumonia": ("Pneumonia (viral type)", "pneumonia"),
    "Corona Virus Disease": ("COVID-19 lung changes", "pneumonia"),
    "Tuberculosis": ("Tuberculosis (TB)", "tuberculosis"),
    "Normal": ("No match to the disease classes", None),
}
CHEST_WORDS = ("chest", "lung", "thorax", "thoracic")
LUNG_FINDINGS = ("pneumonia", "tuberculosis", "pleural_effusion", "collapsed_lung", "lung_mass")

_cache = {}


def _paths():
    path = (os.environ.get(MODEL_ENV) or "").strip()
    if not path:
        return None, None
    onnx = Path(path)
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


def _tensor(image, meta):
    import numpy as np

    pre = meta.get("preprocess") or {}
    size = int(pre.get("size", 224))
    mean = np.array(pre.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
    std = np.array(pre.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)
    gray = image.convert("L").resize((size, size))
    arr = np.asarray(gray.convert("RGB"), dtype=np.float32) / 255.0
    arr = (arr - mean) / std
    return arr.transpose(2, 0, 1)[None].astype(np.float32)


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
    if top_class == "Normal":
        headline = "The trained lung model did not match this X-ray to any of its 4 disease classes"
        advice = ("It only knows 4 lung diseases and was trained on clean hospital images, so this does not "
                  "mean the X-ray is normal. A doctor reading the original film decides that.")
    else:
        headline = f"The trained lung model's closest match: {top_name} ({round(top_p * 100)}%)"
        advice = "A pattern match, not a diagnosis. Show the original X-ray and report to your doctor."
    label = ("Trained lung model (public Kaggle chest X-ray dataset"
             + (f", {accuracy:.1f}% accurate on its own held-out test images" if accuracy else "")
             + "). Photos of films are harder than those images. Not a diagnosis.")
    return {"label": label, "headline": headline, "advice": advice, "top_class": top_class,
            "top_percent": round(top_p * 100), "card_key": card_key, "classes": rows,
            "external_note": meta.get("external_note", "")}
