"""Chest X-ray preprocessing for the optional lung model (numpy + Pillow only).

Copied exactly from the training code (D:\\ml_lung\\lung_preprocess.py on the owner's laptop) so the
app feeds the model the same input it was trained on. Do not change it without retraining.

preprocess(path_or_PIL) -> float32 array [1, 3, 224, 224] ready for lung_xray.onnx
"""
import numpy as np
from PIL import Image

INVERT_THRESHOLD = 40.0   # invert when border_mean - centre_mean > this (0-255 scale)
LUNG_THRESHOLD = 20.0     # ...and lung fields brighter than the mediastinum by more than this
CROP_FRACTION = 0.90      # side of the centred square crop, as a fraction of min(width, height)
SIZE = 224
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def to_gray(im):
    """PIL image -> 2-D uint8 grayscale. 16-bit/int images are min-max scaled to 0-255."""
    if im.mode in ("I", "I;16", "I;16B", "I;16L", "F"):
        a = np.asarray(im, dtype=np.float64)
        lo, hi = float(a.min()), float(a.max())
        a = np.zeros_like(a) if hi <= lo else (a - lo) * 255.0 / (hi - lo)
        return np.round(a).astype(np.uint8)
    if im.mode in ("RGBA", "LA", "P", "PA"):
        im = im.convert("RGB")
    return np.asarray(im.convert("L"), dtype=np.uint8)


def _thumb(g):
    return np.asarray(Image.fromarray(g).resize((64, 64), Image.BILINEAR), dtype=np.float32)


def border_minus_centre(g):
    """On a 64x64 bilinear thumbnail: mean of the 6-px outer frame minus mean of the central 32x32."""
    s = _thumb(g)
    frame = np.ones((64, 64), bool)
    frame[6:58, 6:58] = False
    return float(s[frame].mean() - s[16:48, 16:48].mean())


def lungs_minus_mediastinum(g):
    """On the 64x64 thumbnail: mean of lung patches rows 16-39 x cols 12-23 and 40-51, minus rows 16-39 x cols 28-35."""
    s = _thumb(g)
    lungs = np.concatenate([s[16:40, 12:24].ravel(), s[16:40, 40:52].ravel()]).mean()
    return float(lungs - s[16:40, 28:36].mean())


def auto_invert(g):
    """Inverted X-rays: border much brighter than centre AND lungs brighter than mediastinum."""
    if border_minus_centre(g) > INVERT_THRESHOLD and lungs_minus_mediastinum(g) > LUNG_THRESHOLD:
        return 255 - g, True
    return g, False


def centre_crop(g, frac=CROP_FRACTION):
    h, w = g.shape
    s = max(1, int(round(frac * min(w, h))))
    top, left = (h - s) // 2, (w - s) // 2
    return g[top:top + s, left:left + s]


def equalize(g):
    """Plain global histogram equalization: lut = round((cdf - cdf_min) * 255 / (N - cdf_min))."""
    hist = np.bincount(g.ravel(), minlength=256)
    cdf = hist.cumsum()
    cdf_min = cdf[np.nonzero(hist)[0][0]]
    n = g.size
    if n == cdf_min:  # constant image
        return g.copy()
    lut = np.clip(np.round((cdf - cdf_min) * 255.0 / (n - cdf_min)), 0, 255).astype(np.uint8)
    return lut[g]


def prepared_gray(im, size=SIZE):
    """gray -> auto-invert -> centre crop -> equalize -> resize (uint8, size x size)."""
    if not isinstance(im, Image.Image):
        im = Image.open(im)
        im.load()
    g = to_gray(im)
    g, _ = auto_invert(g)
    g = equalize(centre_crop(g))
    return np.asarray(Image.fromarray(g).resize((size, size), Image.BILINEAR), dtype=np.uint8)


def to_input(g224):
    """uint8 224x224 -> float32 [1,3,224,224]: /255, copy to 3 channels, ImageNet mean/std."""
    x = g224.astype(np.float32) / 255.0
    x = np.stack([(x - MEAN[c]) / STD[c] for c in range(3)])
    return x[None].astype(np.float32)


def preprocess(im):
    return to_input(prepared_gray(im))
