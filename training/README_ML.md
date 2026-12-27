# SpiceAI ML pipeline — honest notes

## Approach (and why it is not a CNN)

This is **classical machine learning on engineered image features**, not
deep learning. PyTorch/TensorFlow transfer learning was infeasible in
the build environment: no GPU, ~7.8 GB RAM total with very little free,
and a torch install of several hundred MB. Rather than fake a CNN or
fake metrics, SpiceAI v1 trains a real scikit-learn classifier on rich
hand-engineered features and reports only measured numbers.

Features (`training/features.py`, ~260-dim float32, image resized 128×128):

- Colour histograms in RGB (16 bins/channel) and HSV (18/8/8)
- Colour moments (mean/std/skewness) in RGB and HSV
- Spatial colour: 2×2 grid RGB means, centre-vs-border means
- Texture: uniform Local Binary Patterns (59 bins, NumPy implementation)
- Edge/gradient orientation histograms (HOG-lite, 2×2 cells × 9 bins)
  plus gradient/edge-density statistics
- Greyscale histogram + moments
- Shape: Otsu foreground mask area/centroid/bounding box/extent,
  saturation stats, 7 Hu moments

Candidate classifiers (`train.py`): HistGradientBoosting, ExtraTrees,
RandomForest — each evaluated at increasing iteration checkpoints, best
checkpoint chosen by **validation** accuracy (early-stopping
equivalent), best family wins. Training images are augmented
(flip/rotate/crop/brightness/contrast/saturation; **no hue shift** —
colour is the identity for spices).

## Commands

```bash
./venv/bin/python preprocess.py   # dataset counts, corrupt/duplicate report
./venv/bin/python train.py        # -> models/model.pkl, models/labels.json,
                                  #    reports/training_log.json + graphs
./venv/bin/python evaluate.py     # test split only -> reports/metrics.json,
                                  #    confusion_matrix.png, classification_report.txt
./venv/bin/python predict.py path/to/image.jpg
```

Dataset layout: `dataset/train|val|test/<class>/*.jpg` for the 20
classes in `preprocess.CLASSES`. Code is robust to missing/empty
classes or an empty val split (falls back to a stratified holdout from
train, and says so in the log). If train/test is empty, the scripts
exit with an error instead of inventing results.

## Dependencies (for requirements.txt)

```
numpy
Pillow
scikit-learn
matplotlib
```

(plus Flask for the web app, owned by the coordinator.)

## Limitations — read before quoting accuracy

- Hand-engineered colour/texture features are much weaker than a CNN on
  real photos: background, lighting, container, grind size (whole vs
  powder) and camera white-balance all shift the features.
- Expected confusion pairs: **cumin ↔ fennel** (similar elongated
  seeds), **ginger ↔ dry_ginger** (same plant, different form/colour),
  **coriander ↔ black_pepper / mustard_seeds** (small round seeds),
  **poppy_seeds ↔ sesame_seeds / mustard_seeds** (tiny pale/dark
  seeds), **turmeric ↔ saffron / red_chilli** in powder form under warm
  lighting, **bay_leaf ↔ other leaves/green spices**, **cinnamon ↔
  cloves/star_anise** (dark brown woody pieces).
- Duplicate detection is exact-byte SHA-256 only; near-duplicates
  (same photo resized/re-encoded) across splits would inflate scores
  and are not detected.
- Confidence is `predict_proba` output, not a calibrated probability;
  `uncertain` (top confidence < 0.45) is a heuristic flag, and the
  top-3 list should be shown to users when it fires.
- Accuracy numbers only mean something for photos similar to the
  collected dataset. Do not present them as real-world accuracy.

## Swapping in a CNN later

`training/features.py: extract_features()` is the single seam between
pixels and classifier. A CNN backend provides the same signature
returning an embedding vector, bumps `FEATURE_CONFIG["version"]`, and
`train.py` / `evaluate.py` / `predict.py` work unchanged
(`predict.py` refuses to load a model whose feature version differs
from the current extractor, so stale models cannot silently mispredict).
