"""Preprocessing for the multi-hospital lung model (lung_xrv.onnx), numpy + Pillow only.

Copied exactly from the training code (D:/ml_lung/lung_xrv_preprocess.py on the owner's laptop).
Mirrors the torchxrayvision pipeline: normalize(img, 255) -> single channel -> XRayCenterCrop ->
resize 224. Do not change it without retraining.

preprocess(path_or_PIL) -> float32 [1, 1, 224, 224] in the torchxrayvision range [-1024, 1024].
"""
import numpy as np
from PIL import Image

SIZE = 224


def to_gray_u8(im):
    """PIL image -> 2-D uint8. 16-bit modes are scaled by 255/65535; colour images use Pillow 'L' luma."""
    if im.mode in ("I;16", "I;16B", "I;16L", "I"):
        a = np.asarray(im, dtype=np.float64)
        mx = 65535.0 if a.max() > 255 else 255.0
        return np.clip(np.round(a * 255.0 / mx), 0, 255).astype(np.uint8)
    if im.mode == "F":
        a = np.asarray(im, dtype=np.float64)
        lo, hi = a.min(), a.max()
        return np.zeros(a.shape, np.uint8) if hi <= lo else np.round((a - lo) * 255 / (hi - lo)).astype(np.uint8)
    if im.mode in ("RGBA", "LA", "P", "PA"):
        im = im.convert("RGB")
    return np.asarray(im.convert("L"), dtype=np.uint8)


def centre_square(g):
    """Same as xrv.datasets.XRayCenterCrop: the centred square of side min(h, w)."""
    h, w = g.shape
    s = min(h, w)
    top, left = (h - s) // 2, (w - s) // 2
    return g[top:top + s, left:left + s]


def prepared_u8(im):
    """Load -> grayscale uint8 -> centre square -> Pillow BILINEAR resize to 224x224 (uint8)."""
    if not isinstance(im, Image.Image):
        im = Image.open(im)
        im.load()
    g = centre_square(to_gray_u8(im))
    return np.asarray(Image.fromarray(g).resize((SIZE, SIZE), Image.BILINEAR), dtype=np.uint8)


def to_input(g224):
    """uint8 -> xrv range (same as xrv.datasets.normalize(img, 255)): x / 255 * 2048 - 1024, shape [1, 1, 224, 224]."""
    return (g224.astype(np.float32) / 255.0 * 2048.0 - 1024.0)[None, None]


def preprocess(im):
    return to_input(prepared_u8(im))
