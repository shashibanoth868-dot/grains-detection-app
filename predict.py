"""SpiceAI prediction: load the trained model and classify one image.

    from predict import predict_image
    result = predict_image("photo.jpg")
    # {"predicted": "turmeric", "confidence": 0.87,
    #  "top3": [{"label": "turmeric", "confidence": 0.87}, ...],
    #  "processing_ms": 42.1, "uncertain": False,
    #  "model_version": "spiceai-classical-1.0.0"}

    CLI:  python predict.py <image> [--model models/model.pkl]

Confidence is the classifier's predict_proba probability for the top
class.  ``uncertain`` is True when that confidence is below
UNCERTAIN_THRESHOLD (0.45, overridable per-model in model.pkl); the
top-3 list is always returned so the UI can show alternatives instead
of pretending certainty.  The model is classical ML on engineered
features (see training/features.py for why, honestly stated).
"""

from __future__ import annotations

import argparse
import json
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from training.features import FEATURE_CONFIG, extract_features  # noqa: E402

UNCERTAIN_THRESHOLD = 0.45
DEFAULT_MODEL_PATH = Path(os.environ.get(
    "SPICEAI_MODEL", BASE_DIR / "models" / "model.pkl"))

_cache: dict = {"path": None, "bundle": None}


def load_model(model_path: Path | str | None = None) -> dict:
    """Load (and cache) the model bundle saved by train.py."""
    path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    if _cache["bundle"] is not None and _cache["path"] == str(path):
        return _cache["bundle"]
    if not path.is_file():
        # GitHub snapshot pushes are text-only, so the repo also carries
        # models/model.pkl.b64; decode it on first use after a clone/pull.
        b64_path = path.with_suffix(path.suffix + ".b64")
        if b64_path.is_file():
            import base64
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(base64.b64decode(b64_path.read_bytes()))
        else:
            raise FileNotFoundError(
                f"No trained model at {path}. Run `python train.py` first "
                "(needs dataset/train/<class>/ images).")
    with open(path, "rb") as fh:
        bundle = pickle.load(fh)
    saved_cfg = bundle.get("feature_config", {})
    if saved_cfg.get("version") != FEATURE_CONFIG["version"]:
        raise RuntimeError(
            f"Model was trained with feature extractor "
            f"{saved_cfg.get('version')!r} but current code is "
            f"{FEATURE_CONFIG['version']!r}. Retrain with train.py.")
    _cache.update(path=str(path), bundle=bundle)
    return bundle


def predict_image(source, model_path: Path | str | None = None) -> dict:
    """Classify one image (path, bytes, file-like, PIL Image or ndarray)."""
    bundle = load_model(model_path)
    model, labels = bundle["model"], bundle["labels"]
    threshold = float(bundle.get("uncertain_threshold",
                                 UNCERTAIN_THRESHOLD))

    started = time.perf_counter()
    features = extract_features(source).reshape(1, -1)
    proba = model.predict_proba(features)[0]
    # Align probability columns to the label list order.
    aligned = np.zeros(len(labels), dtype=np.float64)
    for j, cls in enumerate(model.classes_):
        aligned[int(cls)] = proba[j]
    total = aligned.sum()
    if total > 0:
        aligned /= total
    order = np.argsort(aligned)[::-1]
    top3 = [{"label": labels[i], "confidence": round(float(aligned[i]), 4)}
            for i in order[:3]]
    confidence = float(aligned[order[0]])
    return {
        "predicted": labels[order[0]],
        "confidence": round(confidence, 4),
        "top3": top3,
        "processing_ms": round((time.perf_counter() - started) * 1000, 2),
        "uncertain": bool(confidence < threshold),
        "model_version": bundle.get("model_version", "unknown"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Predict spice in an image")
    parser.add_argument("image", help="path to the image file")
    parser.add_argument("--model", default=None,
                        help="path to model.pkl (default models/model.pkl)")
    args = parser.parse_args()
    try:
        result = predict_image(args.image, model_path=args.model)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
