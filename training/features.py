"""Feature extraction for SpiceAI (classical ML backend).

WHY CLASSICAL ML, NOT A CNN
---------------------------
PyTorch/TensorFlow transfer learning was infeasible in the build
environment (no GPU, ~7.8 GB RAM total with very little free, and a
multi-hundred-MB torch install).  So SpiceAI v1 is a *real* trained
scikit-learn classifier on rich hand-engineered image features:

  * colour histograms in RGB and HSV
  * colour moments (mean / std / skewness) in RGB and HSV
  * spatial colour (2x2 grid means, centre-vs-border means)
  * texture: uniform Local Binary Patterns (LBP), implemented in NumPy
  * edge/gradient orientation histograms (HOG-lite, 2x2 cells)
  * greyscale histogram + gradient statistics
  * shape moments (Otsu foreground mask, Hu moments, extent, centroid)

No metrics are faked anywhere in this project: every number in
``reports/`` is measured on the actual dataset splits.

SWAPPING IN A CNN LATER
-----------------------
``extract_features()`` is the single seam between pixels and the
classifier.  A future CNN backend only has to provide a function with
the same signature returning a 1-D float32 embedding (e.g. the
penultimate layer of a MobileNet/EfficientNet), bump
``FEATURE_CONFIG["version"]``, and retrain with ``train.py``.  Nothing
in ``predict.py`` / ``evaluate.py`` needs to change.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image

# Bump "version" whenever the feature vector layout changes; train.py
# stores this config inside model.pkl and predict.py refuses to mix a
# model with an incompatible extractor.
FEATURE_CONFIG = {
    "version": "spice-features-v1",
    "image_size": 128,          # images are resized to 128x128
    "rgb_hist_bins": 16,        # per channel
    "hsv_hist_bins": [18, 8, 8],
    "gray_hist_bins": 16,
    "lbp_bins": 59,             # uniform LBP (58 uniform + 1 non-uniform)
    "hog_bins": 9,              # orientation bins over 0..180 degrees
    "hog_cells": [2, 2],
}

IMG_SIZE = FEATURE_CONFIG["image_size"]


# ----------------------------------------------------------------------
# Image loading
# ----------------------------------------------------------------------
def load_image(source) -> Image.Image:
    """Load an image from a path, bytes, file-like object or PIL Image.

    Returns an RGB PIL Image at native resolution (resizing happens in
    :func:`prepare_image`).  Raises ValueError for unreadable/corrupt
    input so callers can report it cleanly instead of crashing deep in
    feature code.
    """
    try:
        if isinstance(source, Image.Image):
            img = source
        elif isinstance(source, (bytes, bytearray)):
            img = Image.open(io.BytesIO(bytes(source)))
            img.load()
        elif hasattr(source, "read"):
            img = Image.open(source)
            img.load()
        else:  # path-like
            img = Image.open(Path(source))
            img.load()
    except Exception as exc:  # PIL raises many exception types
        raise ValueError(f"Could not read image {source!r}: {exc}") from exc
    if img.mode != "RGB":
        # Composite transparency onto white so RGBA spice photos on a
        # transparent background do not turn black.
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            background = Image.new("RGBA", img.size, (255, 255, 255, 255))
            img = Image.alpha_composite(background, img).convert("RGB")
        else:
            img = img.convert("RGB")
    return img


def prepare_image(img: Image.Image, size: int = IMG_SIZE) -> Image.Image:
    """Resize to the fixed square input size used by the extractor."""
    if img.size != (size, size):
        img = img.resize((size, size), Image.BILINEAR)
    return img


# ----------------------------------------------------------------------
# Feature blocks (each returns a 1-D float32 array)
# ----------------------------------------------------------------------
def _hist(channel: np.ndarray, bins: int) -> np.ndarray:
    """Normalised histogram of a 0..1 float channel."""
    counts, _ = np.histogram(channel, bins=bins, range=(0.0, 1.0))
    total = counts.sum()
    if total == 0:
        return np.zeros(bins, dtype=np.float32)
    return (counts / total).astype(np.float32)


def _moments(channel: np.ndarray) -> np.ndarray:
    """Mean, std, skewness of a 0..1 channel (skew clipped to [-2, 2]/2)."""
    mean = float(channel.mean())
    std = float(channel.std())
    if std < 1e-6:
        skew = 0.0
    else:
        skew = float((((channel - mean) / std) ** 3).mean())
    return np.array([mean, std, np.clip(skew, -2.0, 2.0) / 2.0],
                    dtype=np.float32)


def _uniform_lbp_map() -> np.ndarray:
    """Map 256 LBP codes -> 59 bins (uniform patterns get their own bin)."""
    mapping = np.full(256, 58, dtype=np.int32)  # non-uniform bucket
    next_bin = 0
    for code in range(256):
        bits = [(code >> i) & 1 for i in range(8)]
        transitions = sum(bits[i] != bits[(i + 1) % 8] for i in range(8))
        if transitions <= 2:
            mapping[code] = next_bin
            next_bin += 1
    return mapping


_LBP_MAP = _uniform_lbp_map()


def _lbp_hist(gray_u8: np.ndarray) -> np.ndarray:
    """Uniform-LBP texture histogram (8 neighbours, radius 1)."""
    centre = gray_u8[1:-1, 1:-1]
    neighbours = [
        gray_u8[:-2, :-2], gray_u8[:-2, 1:-1], gray_u8[:-2, 2:],
        gray_u8[1:-1, 2:], gray_u8[2:, 2:], gray_u8[2:, 1:-1],
        gray_u8[2:, :-2], gray_u8[1:-1, :-2],
    ]
    code = np.zeros(centre.shape, dtype=np.int32)
    for i, nb in enumerate(neighbours):
        code |= (nb >= centre).astype(np.int32) << i
    bins = _LBP_MAP[code.ravel()]
    counts = np.bincount(bins, minlength=FEATURE_CONFIG["lbp_bins"])
    return (counts / counts.sum()).astype(np.float32)


def _hog_features(gray: np.ndarray) -> np.ndarray:
    """Gradient-orientation histograms in a 2x2 grid + gradient stats."""
    gy, gx = np.gradient(gray)
    magnitude = np.sqrt(gx * gx + gy * gy)
    orientation = (np.degrees(np.arctan2(gy, gx)) % 180.0)  # unsigned
    bins = FEATURE_CONFIG["hog_bins"]
    bin_idx = np.minimum((orientation / 180.0 * bins).astype(np.int32),
                         bins - 1)
    rows, cols = FEATURE_CONFIG["hog_cells"]
    h, w = gray.shape
    feats = []
    for r in range(rows):
        for c in range(cols):
            cell_mag = magnitude[r * h // rows:(r + 1) * h // rows,
                                 c * w // cols:(c + 1) * w // cols]
            cell_bin = bin_idx[r * h // rows:(r + 1) * h // rows,
                               c * w // cols:(c + 1) * w // cols]
            hist = np.bincount(cell_bin.ravel(),
                               weights=cell_mag.ravel(),
                               minlength=bins).astype(np.float32)
            norm = hist.sum()
            feats.append(hist / norm if norm > 0 else hist)
    stats = np.array([
        magnitude.mean(),
        magnitude.std(),
        np.percentile(magnitude, 90),
        float((magnitude > 0.15).mean()),   # edge density
        float((magnitude > 0.30).mean()),   # strong-edge density
    ], dtype=np.float32)
    return np.concatenate(feats + [stats])


def _otsu_threshold(gray_u8: np.ndarray) -> int:
    hist = np.bincount(gray_u8.ravel(), minlength=256).astype(np.float64)
    prob = hist / hist.sum()
    omega = np.cumsum(prob)
    levels = np.arange(256)
    mu = np.cumsum(prob * levels)
    mu_total = mu[-1]
    denom = omega * (1.0 - omega)
    with np.errstate(divide="ignore", invalid="ignore"):
        between = np.where(denom > 0,
                           (mu_total * omega - mu) ** 2 / np.maximum(denom, 1e-12),
                           0.0)
    return int(np.argmax(between))


def _shape_features(gray_u8: np.ndarray, saturation: np.ndarray) -> np.ndarray:
    """Foreground-mask shape features (area, centroid, Hu moments...)."""
    thresh = _otsu_threshold(gray_u8)
    mask = (gray_u8 <= thresh).astype(np.float64)  # darker side = subject
    h, w = mask.shape
    area = mask.sum()
    area_frac = area / mask.size
    sat_frac = float((saturation > 0.25).mean())
    if area < 10:  # degenerate (near-uniform image)
        return np.zeros(17, dtype=np.float32)  # 10 basic + 7 Hu
    ys, xs = np.mgrid[0:h, 0:w]
    cx = float((xs * mask).sum() / area) / w
    cy = float((ys * mask).sum() / area) / h
    x = (xs - cx * w) / w
    y = (ys - cy * h) / h

    def mu(p, q):
        return float((x ** p * y ** q * mask).sum() / area)

    mu20, mu02, mu11 = mu(2, 0), mu(0, 2), mu(1, 1)
    mu30, mu12, mu21, mu03 = mu(3, 0), mu(1, 2), mu(2, 1), mu(0, 3)
    hu = [
        mu20 + mu02,
        (mu20 - mu02) ** 2 + 4 * mu11 ** 2,
        (mu30 - 3 * mu12) ** 2 + (3 * mu21 - mu03) ** 2,
        (mu30 + mu12) ** 2 + (mu21 + mu03) ** 2,
        ((mu30 - 3 * mu12) * (mu30 + mu12) *
         ((mu30 + mu12) ** 2 - 3 * (mu21 + mu03) ** 2) +
         (3 * mu21 - mu03) * (mu21 + mu03) *
         (3 * (mu30 + mu12) ** 2 - (mu21 + mu03) ** 2)),
        ((mu20 - mu02) * ((mu30 + mu12) ** 2 - (mu21 + mu03) ** 2) +
         4 * mu11 * (mu30 + mu12) * (mu21 + mu03)),
        ((3 * mu21 - mu03) * (mu30 + mu12) *
         ((mu30 + mu12) ** 2 - 3 * (mu21 + mu03) ** 2) -
         (mu30 - 3 * mu12) * (mu21 + mu03) *
         (3 * (mu30 + mu12) ** 2 - (mu21 + mu03) ** 2)),
    ]
    hu_feats = [(-np.sign(v) * np.log10(abs(v)) if abs(v) > 1e-12 else 0.0)
                for v in hu]
    hu_feats = (np.clip(hu_feats, -10, 10) / 10.0).astype(np.float32)

    rows_any = np.where(mask.any(axis=1))[0]
    cols_any = np.where(mask.any(axis=0))[0]
    bbox_h = (rows_any[-1] - rows_any[0] + 1) / h
    bbox_w = (cols_any[-1] - cols_any[0] + 1) / w
    extent = area_frac / max(bbox_h * bbox_w, 1e-6)
    basic = np.array([
        area_frac, cx, cy, bbox_w, bbox_h,
        bbox_w / max(bbox_h, 1e-6) / 4.0,   # aspect, scaled down
        min(extent, 1.0), sat_frac,
        float(saturation.mean()), float(saturation.std()),
    ], dtype=np.float32)
    # 10 basic + 7 Hu would be 17; keep the first 7 Hu -> total 17.
    return np.concatenate([basic, hu_feats]).astype(np.float32)


# ----------------------------------------------------------------------
# Main entry point (shared by train.py / evaluate.py / predict.py)
# ----------------------------------------------------------------------
def extract_features(source) -> np.ndarray:
    """Extract the fixed-length feature vector for one image.

    ``source`` may be a file path, raw bytes, a file-like object, a PIL
    Image, or a NumPy array (H x W x 3 uint8, or H x W greyscale).
    Returns a 1-D float32 array; its length is ``FEATURE_DIM``.
    """
    if isinstance(source, np.ndarray):
        arr = source
        if arr.ndim == 2:
            img = Image.fromarray(arr.astype(np.uint8), mode="L").convert("RGB")
        else:
            img = Image.fromarray(arr[:, :, :3].astype(np.uint8), mode="RGB")
    else:
        img = load_image(source)
    img = prepare_image(img)

    rgb = np.asarray(img).astype(np.float32) / 255.0          # HxWx3, 0..1
    hsv = np.asarray(img.convert("HSV")).astype(np.float32) / 255.0
    gray_u8 = np.asarray(img.convert("L"))
    gray = gray_u8.astype(np.float32) / 255.0

    blocks = []

    # Colour histograms (RGB + HSV)
    for ch in range(3):
        blocks.append(_hist(rgb[:, :, ch], FEATURE_CONFIG["rgb_hist_bins"]))
    for ch, bins in enumerate(FEATURE_CONFIG["hsv_hist_bins"]):
        blocks.append(_hist(hsv[:, :, ch], bins))

    # Colour moments (RGB + HSV)
    for ch in range(3):
        blocks.append(_moments(rgb[:, :, ch]))
    for ch in range(3):
        blocks.append(_moments(hsv[:, :, ch]))

    # Spatial colour: 2x2 grid RGB means
    h, w = gray.shape
    for r in range(2):
        for c in range(2):
            cell = rgb[r * h // 2:(r + 1) * h // 2, c * w // 2:(c + 1) * w // 2]
            blocks.append(cell.reshape(-1, 3).mean(axis=0).astype(np.float32))

    # Centre vs border colour (subject usually sits in the centre)
    centre = rgb[h // 4:3 * h // 4, w // 4:3 * w // 4].reshape(-1, 3).mean(axis=0)
    border_mask = np.ones((h, w), dtype=bool)
    border_mask[h // 4:3 * h // 4, w // 4:3 * w // 4] = False
    border = rgb[border_mask].reshape(-1, 3).mean(axis=0)
    blocks.append(centre.astype(np.float32))
    blocks.append(border.astype(np.float32))
    blocks.append((centre - border).astype(np.float32))

    # Greyscale histogram + moments
    blocks.append(_hist(gray, FEATURE_CONFIG["gray_hist_bins"]))
    blocks.append(_moments(gray))

    # Texture + edges + shape
    blocks.append(_lbp_hist(gray_u8))
    blocks.append(_hog_features(gray))
    blocks.append(_shape_features(gray_u8, hsv[:, :, 1]))

    feats = np.concatenate(blocks).astype(np.float32)
    feats = np.nan_to_num(feats, nan=0.0, posinf=0.0, neginf=0.0)
    return feats


def _feature_dim() -> int:
    dummy = Image.new("RGB", (IMG_SIZE, IMG_SIZE), (128, 96, 64))
    return int(extract_features(dummy).shape[0])


FEATURE_DIM = _feature_dim()
