"""Train SpiceAI: classical ML on engineered image features.

Approach (stated plainly): PyTorch transfer learning was infeasible in
this environment (no GPU, ~7.8 GB RAM with very little free, torch
install too large), so this trains scikit-learn classifiers on the
rich hand-engineered features from training/features.py (RGB+HSV colour
histograms/moments, uniform LBP texture, gradient-orientation
histograms, shape/Hu moments).  Three candidate model families are
trained and the best is selected by *validation* accuracy:

  * HistGradientBoostingClassifier
  * RandomForestClassifier
  * ExtraTreesClassifier

"Epochs" / early stopping / LR schedule equivalents: each candidate is
evaluated at increasing iteration checkpoints (boosting iterations or
trees).  The checkpoint with the best validation accuracy is kept --
that is validation-based early stopping.  For gradient boosting the
learning rate is fixed at 0.08 with up to 300 iterations; shrinking the
step size and stopping on validation plays the role an LR schedule +
early stopping would play for a neural net.  The measured checkpoint
history (train/val accuracy and log-loss) is saved to
reports/training_log.json and plotted in reports/training_curves.png.
Nothing is fabricated: if the dataset is missing/empty this script
exits with an error instead of inventing a model or metrics.

Outputs:
  models/model.pkl               {model, labels, feature_config,
                                  model_version, trained_at, model_type, ...}
  models/labels.json             plain JSON list of class labels
  reports/training_log.json      candidates, history, counts, config
  reports/training_curves.png    measured train/val acc + log-loss
  reports/dataset_distribution.png

Usage:  python train.py [--dataset dataset] [--augment N] [--seed 42]
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from preprocess import (CLASSES, extract_records, ordered_labels,  # noqa: E402
                        scan_dataset)
from training.features import FEATURE_CONFIG, FEATURE_DIM  # noqa: E402

MODEL_VERSION = "spiceai-classical-1.0.0"
UNCERTAIN_THRESHOLD = 0.45
MAX_TRAIN_ROWS = 12000  # cap augmented rows: RAM is very tight here


def _candidates(seed: int, fast: bool = False):
    """name -> (factory(iterations) -> estimator, checkpoint iterations)."""
    from sklearn.ensemble import (ExtraTreesClassifier,
                                  HistGradientBoostingClassifier,
                                  RandomForestClassifier)

    def make_hgb(iterations):
        # Regularised hard: with ~35 train images/class and 257
        # features, an unregularised booster memorises train
        # (train_acc=1.0, val_acc~0.30 observed on first real run).
        kwargs = dict(max_iter=iterations, learning_rate=0.06,
                      max_leaf_nodes=15, min_samples_leaf=15,
                      l2_regularization=1.0, early_stopping=False,
                      random_state=seed)
        for extra in (dict(class_weight="balanced", max_features=0.7),
                      dict(class_weight="balanced"), dict()):
            try:
                return HistGradientBoostingClassifier(**extra, **kwargs)
            except TypeError:  # older sklearn: drop unsupported params
                continue

    def make_rf(iterations, warm_start=False):
        return RandomForestClassifier(
            n_estimators=iterations, max_depth=20, min_samples_leaf=2,
            max_features="sqrt", class_weight="balanced_subsample",
            n_jobs=2, random_state=seed, warm_start=warm_start)

    def make_et(iterations, warm_start=False):
        return ExtraTreesClassifier(
            n_estimators=iterations, max_depth=20, min_samples_leaf=2,
            max_features="sqrt", class_weight="balanced", n_jobs=2,
            random_state=seed, warm_start=warm_start)

    # (name, factory, checkpoints, supports warm_start checkpointing)
    if fast:
        # Still compares two model families, with fewer checkpoints;
        # for very tight CPU/RAM or a quick pipeline validation run.
        return [
            ("HistGradientBoosting", make_hgb, [50, 100, 200], False),
            ("ExtraTrees", make_et, [100, 200], True),
        ]
    return [
        ("HistGradientBoosting", make_hgb, [25, 50, 100, 200, 300], False),
        ("ExtraTrees", make_et, [50, 100, 200, 300], True),
        ("RandomForest", make_rf, [50, 100, 200, 300], True),
    ]


def _metrics(model, X, y_idx, n_classes):
    from sklearn.metrics import accuracy_score, log_loss
    proba = model.predict_proba(X)
    # Align columns to 0..n_classes-1 (a class could be absent from a
    # bootstrap/sample in principle; never assume column order).
    full = np.zeros((len(X), n_classes), dtype=np.float64)
    for j, cls in enumerate(model.classes_):
        full[:, int(cls)] = proba[:, j]
    pred = full.argmax(axis=1)
    acc = float(accuracy_score(y_idx, pred))
    loss = float(log_loss(y_idx, np.clip(full, 1e-12, 1.0),
                          labels=list(range(n_classes))))
    return acc, loss


def _stratified_holdout(records, fraction=0.2, seed=42):
    """Fallback validation split when dataset/val is empty."""
    rng = np.random.RandomState(seed)
    by_label = {}
    for rec in records:
        by_label.setdefault(rec.label, []).append(rec)
    train_recs, val_recs = [], []
    for label, recs in by_label.items():
        idx = rng.permutation(len(recs))
        n_val = int(round(len(recs) * fraction)) if len(recs) >= 5 else 0
        val_recs += [recs[i] for i in idx[:n_val]]
        train_recs += [recs[i] for i in idx[n_val:]]
    return train_recs, val_recs


def _plot_distribution(scan, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = ordered_labels(
        [l for s in ("train", "val", "test") for l in scan.raw_counts[s]]
        or CLASSES)
    x = np.arange(len(labels))
    width = 0.27
    fig, ax = plt.subplots(figsize=(max(10, len(labels) * 0.55), 5))
    for i, split in enumerate(("train", "val", "test")):
        counts = [scan.raw_counts[split].get(l, 0) for l in labels]
        ax.bar(x + (i - 1) * width, counts, width, label=split)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=40, ha="right")
    ax.set_ylabel("images on disk")
    ax.set_title("SpiceAI dataset distribution (raw file counts)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _plot_curves(history, iterations, model_type, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].plot(iterations, history["train_acc"], "o-", label="train")
    axes[0].plot(iterations, history["val_acc"], "o-", label="validation")
    axes[0].set_xlabel("iterations (boosting rounds / trees) at checkpoint")
    axes[0].set_ylabel("accuracy")
    axes[0].set_ylim(0, 1.02)
    axes[0].grid(alpha=0.3)
    axes[0].legend()
    axes[0].set_title(f"{model_type}: accuracy vs iterations")
    axes[1].plot(iterations, history["train_loss"], "o-", label="train")
    axes[1].plot(iterations, history["val_loss"], "o-", label="validation")
    axes[1].set_xlabel("iterations (boosting rounds / trees) at checkpoint")
    axes[1].set_ylabel("log-loss")
    axes[1].grid(alpha=0.3)
    axes[1].legend()
    axes[1].set_title(f"{model_type}: log-loss vs iterations")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def train(dataset_dir: Path, models_dir: Path, reports_dir: Path,
          augment: int = -1, seed: int = 42, fast: bool = False) -> dict:
    started = time.time()
    print("=" * 64)
    print("SpiceAI training -- classical ML on engineered features")
    print("(PyTorch transfer learning infeasible here: no GPU, tight RAM;")
    print(" see training/features.py. No metrics are fabricated.)")
    print("=" * 64)

    print(f"[1/5] Scanning dataset: {dataset_dir}")
    scan = scan_dataset(dataset_dir)
    for split in ("train", "val", "test"):
        print(f"      {split:5s} raw={scan.raw_total(split):5d} "
              f"usable={scan.total(split):5d} "
              f"classes={len(scan.counts(split))}")
    print(f"      corrupt excluded={len(scan.corrupt)} "
          f"duplicates excluded={len(scan.duplicates)} "
          f"({sum(d['cross_split'] for d in scan.duplicates)} cross-split)")

    train_records = scan.records["train"]
    val_records = scan.records["val"]
    val_source = "dataset/val"
    if not train_records:
        raise SystemExit(
            "ERROR: no usable training images under "
            f"{dataset_dir}/train/<class>/. Dataset not ready -- "
            "refusing to fabricate a model.")
    labels = ordered_labels([r.label for r in train_records])
    if len(labels) < 2:
        raise SystemExit(f"ERROR: need >=2 classes in train, found {labels}")
    missing = [c for c in CLASSES if c not in labels]
    if missing:
        print(f"      WARNING: classes missing from train (model cannot "
              f"predict them): {missing}")
    if not val_records:
        train_records, val_records = _stratified_holdout(train_records,
                                                         seed=seed)
        val_source = "stratified 20% holdout from train (dataset/val empty)"
        print(f"      WARNING: dataset/val empty; using {val_source}: "
              f"train={len(train_records)} val={len(val_records)}")
    val_records = [r for r in val_records if r.label in labels]
    if not val_records:
        raise SystemExit("ERROR: no validation images with train labels; "
                         "cannot select a model honestly.")
    label_to_idx = {label: i for i, label in enumerate(labels)}

    if augment < 0:  # auto: up to 3 extra copies, capped for RAM/time
        augment = max(0, min(3, MAX_TRAIN_ROWS // max(1, len(train_records)) - 1))
    print(f"[2/5] Extracting features (dim={FEATURE_DIM}); "
          f"augmentation x{augment} extra copies of each train image")
    cache_path = models_dir / "feature_cache.npz"
    X_train, y_train_labels, n_aug = extract_records(
        train_records, augment_copies=augment, seed=seed,
        cache_path=cache_path, progress_label="train")
    X_val, y_val_labels, _ = extract_records(
        val_records, augment_copies=0, seed=seed,
        cache_path=cache_path, progress_label="val")
    y_train = np.array([label_to_idx[l] for l in y_train_labels])
    y_val = np.array([label_to_idx[l] for l in y_val_labels])
    n_train_originals = len(train_records)
    print(f"      X_train={X_train.shape} (originals={n_train_originals}, "
          f"augmented={n_aug})  X_val={X_val.shape}")

    print("[3/5] Training candidates; selecting by validation accuracy")
    print("      (checkpoint curve = early-stopping equivalent)")
    candidate_results = []
    best = None  # (val_acc, -val_loss, name, factory, iterations, history)
    for name, factory, checkpoints, warm in _candidates(seed, fast=fast):
        history = {"train_loss": [], "val_loss": [],
                   "train_acc": [], "val_acc": []}
        cand_best = None
        model = factory(checkpoints[0], warm_start=True) if warm else None
        for iterations in checkpoints:
            if warm:
                # Grow the same forest checkpoint by checkpoint instead
                # of refitting from scratch (big saving on tight CPU).
                model.set_params(n_estimators=iterations)
            else:
                model = factory(iterations)
            model.fit(X_train, y_train)
            tr_acc, tr_loss = _metrics(model, X_train[:n_train_originals],
                                       y_train[:n_train_originals],
                                       len(labels))
            va_acc, va_loss = _metrics(model, X_val, y_val, len(labels))
            history["train_acc"].append(tr_acc)
            history["train_loss"].append(tr_loss)
            history["val_acc"].append(va_acc)
            history["val_loss"].append(va_loss)
            print(f"      [{name}] iter={iterations:4d} "
                  f"train_acc={tr_acc:.4f} val_acc={va_acc:.4f} "
                  f"val_logloss={va_loss:.4f}")
            if cand_best is None or va_acc > cand_best[0] or (
                    va_acc == cand_best[0] and va_loss < cand_best[1]):
                cand_best = (va_acc, va_loss, iterations)
            if not warm:
                del model
        if warm:
            del model
        va_acc, va_loss, iterations = cand_best
        candidate_results.append({
            "model_type": name, "best_iterations": iterations,
            "val_accuracy": va_acc, "val_log_loss": va_loss,
            "checkpoints": checkpoints, "history": history})
        print(f"      -> {name}: best val_acc={va_acc:.4f} "
              f"at iter={iterations}")
        if best is None or va_acc > best[0] or (
                va_acc == best[0] and va_loss < best[1]):
            best = (va_acc, va_loss, name, factory, iterations, history,
                    checkpoints)

    val_acc, val_loss, model_type, factory, iterations, history, \
        checkpoints = best
    print(f"[4/5] Best candidate: {model_type} iter={iterations} "
          f"val_acc={val_acc:.4f}. Refitting checkpoint model...")
    final_model = factory(iterations)
    final_model.fit(X_train, y_train)
    check_acc, _ = _metrics(final_model, X_val, y_val, len(labels))
    print(f"      refit val_acc={check_acc:.4f} "
          f"(checkpoint measured {val_acc:.4f})")

    trained_at = datetime.now(timezone.utc).isoformat()
    models_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": final_model,
        "labels": labels,
        "feature_config": FEATURE_CONFIG,
        "feature_dim": FEATURE_DIM,
        "model_version": MODEL_VERSION,
        "model_type": model_type,
        "trained_at": trained_at,
        "uncertain_threshold": UNCERTAIN_THRESHOLD,
        "best_val_accuracy": val_acc,
        "epochs": iterations,
        "history": history,
        "history_iterations": checkpoints,
        "approach": ("Classical ML (scikit-learn) on engineered image "
                     "features; PyTorch transfer learning infeasible in "
                     "this environment (no GPU, tight RAM)."),
    }
    with open(models_dir / "model.pkl", "wb") as fh:
        pickle.dump(bundle, fh)
    (models_dir / "labels.json").write_text(json.dumps(labels, indent=2))
    print(f"      saved {models_dir / 'model.pkl'}")
    print(f"      saved {models_dir / 'labels.json'} ({len(labels)} labels)")

    log = {
        "model_version": MODEL_VERSION,
        "model_type": model_type,
        "trained_at": trained_at,
        "approach": bundle["approach"],
        "feature_config": FEATURE_CONFIG,
        "feature_dim": FEATURE_DIM,
        "labels": labels,
        "classes_missing_from_train": missing,
        "val_source": val_source,
        "augment_copies_per_train_image": augment,
        "seed": seed,
        "counts_raw_on_disk": {s: scan.raw_counts[s]
                               for s in ("train", "val", "test")},
        "counts_usable_after_cleaning": {s: scan.counts(s)
                                         for s in ("train", "val", "test")},
        "train_rows_with_augmentation": int(X_train.shape[0]),
        "corrupt_excluded": scan.corrupt,
        "duplicates_excluded": scan.duplicates,
        "candidates": candidate_results,
        "best_val_accuracy": val_acc,
        "best_val_log_loss": val_loss,
        "epochs": iterations,
        "history": history,
        "history_iterations": checkpoints,
        "history_note": ("History points are measured at iteration "
                         "checkpoints (history_iterations), not every "
                         "single iteration; loss is log-loss. Train "
                         "metrics use unaugmented train originals only."),
        "early_stopping_equivalent": (
            "Validation-accuracy checkpoint selection over iteration "
            "counts; HGB learning_rate=0.08 fixed (no LR schedule in "
            "sklearn HGB -- small step size + val-based stopping is the "
            "equivalent control)."),
        "training_seconds": round(time.time() - started, 2),
    }
    (reports_dir / "training_log.json").write_text(json.dumps(log, indent=2))
    print(f"[5/5] Writing reports to {reports_dir}")
    _plot_curves(history, checkpoints, model_type,
                 reports_dir / "training_curves.png")
    _plot_distribution(scan, reports_dir / "dataset_distribution.png")
    print(f"      training_log.json, training_curves.png, "
          f"dataset_distribution.png")
    print(f"DONE in {log['training_seconds']}s -- {model_type}, "
          f"val_acc={val_acc:.4f}, labels={len(labels)}")
    print("Next: python evaluate.py  (test split only)")
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description="Train SpiceAI model")
    parser.add_argument("--dataset", default=str(BASE_DIR / "dataset"))
    parser.add_argument("--models", default=str(BASE_DIR / "models"))
    parser.add_argument("--reports", default=str(BASE_DIR / "reports"))
    parser.add_argument("--augment", type=int, default=-1,
                        help="extra augmented copies per train image "
                             "(-1 = auto, default)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--fast", action="store_true",
                        help="2 candidates, fewer checkpoints (tight CPU)")
    args = parser.parse_args()
    train(Path(args.dataset), Path(args.models), Path(args.reports),
          augment=args.augment, seed=args.seed, fast=args.fast)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
