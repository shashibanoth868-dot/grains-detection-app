"""Evaluate the trained SpiceAI model on dataset/test ONLY.

Writes:
  reports/metrics.json             exact schema below
  reports/confusion_matrix.png     annotated confusion matrix
  reports/classification_report.txt

metrics.json schema (exact keys, nothing extra):
  {accuracy, precision_macro, recall_macro, f1_macro,
   per_class: {label: {precision, recall, f1, support, accuracy}},
   confusion_matrix: {labels, matrix},
   dataset_counts: {train, val, test, total, per_class: {label: total}},
   training: {epochs, history: {train_loss, val_loss, train_acc,
              val_acc}, best_val_accuracy, model_type, trained_at}}

Notes on honesty:
  * Test images are never used in training or model selection.
  * dataset_counts are raw file counts on disk; corrupt/duplicate
    files excluded from scoring are listed in the text report (and in
    reports/training_log.json), so the scored support may be smaller.
  * per_class.accuracy is per-class recall-equivalent accuracy
    (correct / support for that true class).
  * training.history comes from reports/training_log.json (measured
    at iteration checkpoints; loss = log-loss).  If the log is
    missing, history arrays are empty rather than invented.
  * If there is no usable test set, this exits with an error instead
    of writing fabricated metrics.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from predict import load_model  # noqa: E402
from preprocess import (dataset_counts_for_report, extract_records,  # noqa: E402
                        ordered_labels, scan_dataset)


def _plot_confusion(labels, matrix, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(labels)
    fig, ax = plt.subplots(figsize=(max(7, n * 0.62), max(6, n * 0.55)))
    image = ax.imshow(matrix, cmap="Blues")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(labels, rotation=40, ha="right")
    ax.set_yticklabels(labels)
    ax.set_xlabel("predicted")
    ax.set_ylabel("true")
    ax.set_title("SpiceAI confusion matrix (test split)")
    threshold = matrix.max() / 2 if matrix.size and matrix.max() else 0
    for i in range(n):
        for j in range(n):
            if matrix[i, j]:
                ax.text(j, i, str(matrix[i, j]), ha="center", va="center",
                        fontsize=8,
                        color="white" if matrix[i, j] > threshold else "black")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def evaluate(dataset_dir: Path, models_dir: Path, reports_dir: Path) -> dict:
    from sklearn.metrics import (accuracy_score, classification_report,
                                 confusion_matrix,
                                 precision_recall_fscore_support)

    print("=" * 64)
    print("SpiceAI evaluation -- TEST split only (never used in training)")
    print("=" * 64)
    bundle = load_model(models_dir / "model.pkl")
    model, model_labels = bundle["model"], bundle["labels"]
    print(f"Model: {bundle.get('model_type')} "
          f"version={bundle.get('model_version')} "
          f"trained_at={bundle.get('trained_at')}")

    scan = scan_dataset(dataset_dir)
    test_records = scan.records["test"]
    print(f"Test split: raw={scan.raw_total('test')} "
          f"usable={len(test_records)} "
          f"(corrupt/duplicates excluded across all splits: "
          f"{len(scan.corrupt)}/{len(scan.duplicates)})")
    if not test_records:
        raise SystemExit(
            f"ERROR: no usable test images under {dataset_dir}/test/"
            "<class>/. Refusing to fabricate metrics.")

    X_test, y_true_labels, _ = extract_records(
        test_records, augment_copies=0,
        cache_path=models_dir / "feature_cache.npz", progress_label="test")
    proba = model.predict_proba(X_test)
    aligned = np.zeros((len(test_records), len(model_labels)))
    for j, cls in enumerate(model.classes_):
        aligned[:, int(cls)] = proba[:, j]
    y_pred_labels = [model_labels[i] for i in aligned.argmax(axis=1)]

    # Union of model labels + true test labels (a test class the model
    # never saw must still show up with recall 0, not vanish).
    labels = ordered_labels(list(model_labels) + list(y_true_labels))
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true_labels, y_pred_labels, labels=labels,
        average=None, zero_division=0)
    p_macro, r_macro, f_macro, _ = precision_recall_fscore_support(
        y_true_labels, y_pred_labels, labels=labels,
        average="macro", zero_division=0)
    matrix = confusion_matrix(y_true_labels, y_pred_labels, labels=labels)
    accuracy = float(accuracy_score(y_true_labels, y_pred_labels))

    per_class = {}
    for i, label in enumerate(labels):
        per_class[label] = {
            "precision": round(float(precision[i]), 4),
            "recall": round(float(recall[i]), 4),
            "f1": round(float(f1[i]), 4),
            "support": int(support[i]),
            "accuracy": round(float(matrix[i, i] / support[i]), 4)
            if support[i] else 0.0,
        }

    # Training history: prefer the log file, fall back to the bundle.
    history = {"train_loss": [], "val_loss": [], "train_acc": [],
               "val_acc": []}
    epochs = int(bundle.get("epochs", 0))
    best_val = float(bundle.get("best_val_accuracy", 0.0))
    log_path = reports_dir / "training_log.json"
    if log_path.is_file():
        try:
            log = json.loads(log_path.read_text())
            for key in history:
                history[key] = [round(float(v), 4)
                                for v in log.get("history", {}).get(key, [])]
            epochs = int(log.get("epochs", epochs))
            best_val = float(log.get("best_val_accuracy", best_val))
        except Exception as exc:
            print(f"WARNING: could not read {log_path}: {exc}")
    elif bundle.get("history"):
        for key in history:
            history[key] = [round(float(v), 4)
                            for v in bundle["history"].get(key, [])]

    metrics = {
        "accuracy": round(accuracy, 4),
        "precision_macro": round(float(p_macro), 4),
        "recall_macro": round(float(r_macro), 4),
        "f1_macro": round(float(f_macro), 4),
        "per_class": per_class,
        "confusion_matrix": {
            "labels": labels,
            "matrix": matrix.astype(int).tolist(),
        },
        "dataset_counts": dataset_counts_for_report(scan),
        "training": {
            "epochs": epochs,
            "history": history,
            "best_val_accuracy": round(best_val, 4),
            "model_type": bundle.get("model_type", "unknown"),
            "trained_at": bundle.get("trained_at", "unknown"),
        },
    }

    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    _plot_confusion(labels, matrix, reports_dir / "confusion_matrix.png")

    uncertain = float((aligned.max(axis=1) <
                       float(bundle.get("uncertain_threshold", 0.45))).mean())
    report_text = "\n".join([
        "SpiceAI classification report (TEST split only)",
        "=" * 60,
        f"Model type:        {bundle.get('model_type')}",
        f"Model version:     {bundle.get('model_version')}",
        f"Trained at (UTC):  {bundle.get('trained_at')}",
        "Approach:          classical ML (scikit-learn) on engineered "
        "image features;",
        "                   PyTorch transfer learning was infeasible in "
        "this environment",
        "                   (no GPU, tight RAM). See training/features.py.",
        f"Test images scored: {len(test_records)} "
        f"(raw on disk: {scan.raw_total('test')}; corrupt/duplicate "
        "files excluded",
        "                   from scoring are listed in "
        "reports/training_log.json)",
        f"Uncertain rate (top confidence < "
        f"{bundle.get('uncertain_threshold', 0.45)}): {uncertain:.2%}",
        "",
        classification_report(y_true_labels, y_pred_labels, labels=labels,
                              zero_division=0),
        "History note: training.history points in metrics.json were "
        "measured at",
        "iteration checkpoints during train.py (see history_iterations in",
        "reports/training_log.json); loss is log-loss. epochs = final "
        "iteration",
        "count (boosting rounds / trees) of the selected checkpoint.",
    ])
    (reports_dir / "classification_report.txt").write_text(report_text)

    print(f"\nTest accuracy:      {accuracy:.4f}  "
          f"({int(matrix.trace())}/{len(test_records)})")
    print(f"Precision (macro):  {p_macro:.4f}")
    print(f"Recall (macro):     {r_macro:.4f}")
    print(f"F1 (macro):         {f_macro:.4f}")
    worst = sorted(per_class.items(), key=lambda kv: kv[1]["f1"])[:5]
    print("Weakest classes (F1): " +
          ", ".join(f"{k}={v['f1']:.2f} (n={v['support']})"
                    for k, v in worst))
    print(f"Wrote {reports_dir / 'metrics.json'}")
    print(f"Wrote {reports_dir / 'confusion_matrix.png'}")
    print(f"Wrote {reports_dir / 'classification_report.txt'}")
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate SpiceAI on test")
    parser.add_argument("--dataset", default=str(BASE_DIR / "dataset"))
    parser.add_argument("--models", default=str(BASE_DIR / "models"))
    parser.add_argument("--reports", default=str(BASE_DIR / "reports"))
    args = parser.parse_args()
    evaluate(Path(args.dataset), Path(args.models), Path(args.reports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
