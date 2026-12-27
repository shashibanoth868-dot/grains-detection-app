"""Dataset scanning, verification, de-duplication and augmentation.

Dataset layout (collected separately, never modified by this module):

    dataset/train/<class>/*.jpg
    dataset/val/<class>/*.jpg
    dataset/test/<class>/*.jpg

"Corrupt removal" and "duplicate removal" here mean *exclusion from the
records handed to train/evaluate*, with every excluded file listed in
the report.  Files on disk are never deleted or moved: the dataset is
owned by the collection step, and silently deleting source photos
would be destructive and unauditable.

Duplicates are exact-content duplicates (SHA-256 of the file bytes).
The first copy wins, in split priority order train > val > test, so a
photo that leaked into two splits cannot inflate val/test scores: the
later-split copy is excluded and reported as cross-split leakage.
Near-duplicates (same photo re-encoded/resized) are NOT detected by a
byte hash; that limitation is stated in training/README_ML.md.

Augmentation is identity-preserving for spices: geometry (rotate /
flip / crop) and mild brightness/contrast/saturation jitter only.
There is deliberately NO hue shift -- colour *is* the identity for
turmeric vs chilli vs saffron, so shifting hue would manufacture
mislabeled training data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from training.features import extract_features  # noqa: E402

# Canonical class list, in display order.  Code is robust to classes
# being missing/empty in any split (dataset may still be collecting).
CLASSES = [
    "turmeric", "red_chilli", "black_pepper", "cumin", "coriander",
    "cardamom", "cloves", "cinnamon", "mustard_seeds", "fenugreek",
    "fennel", "ginger", "garlic", "star_anise", "nutmeg",
    "bay_leaf", "saffron", "poppy_seeds", "sesame_seeds", "dry_ginger",
]
SPLITS = ("train", "val", "test")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}


@dataclass
class ImageRecord:
    path: Path
    label: str
    split: str
    sha256: str = ""


@dataclass
class ScanResult:
    records: dict = field(default_factory=dict)      # split -> [ImageRecord]
    raw_counts: dict = field(default_factory=dict)   # split -> {label: n files}
    corrupt: list = field(default_factory=list)      # [{path, split, label, error}]
    duplicates: list = field(default_factory=list)   # [{path, split, label, duplicate_of, cross_split}]

    def counts(self, split: str) -> dict:
        out = {}
        for rec in self.records.get(split, []):
            out[rec.label] = out.get(rec.label, 0) + 1
        return out

    def total(self, split: str) -> int:
        return len(self.records.get(split, []))

    def raw_total(self, split: str) -> int:
        return sum(self.raw_counts.get(split, {}).values())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_image(path: Path) -> str | None:
    """Return None if the image fully decodes, else an error string."""
    try:
        with Image.open(path) as img:
            img.verify()          # structural check
        with Image.open(path) as img:
            img.convert("RGB").load()   # full decode (verify() alone is lax)
            if img.width < 8 or img.height < 8:
                return f"image too small: {img.width}x{img.height}"
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"
    return None


def scan_dataset(dataset_dir: Path | str = BASE_DIR / "dataset",
                 splits=SPLITS, verify: bool = True) -> ScanResult:
    """Scan dataset/<split>/<class>/, verify images, drop duplicates.

    Unknown class folders are included (label = folder name) so new
    classes work without a code change, but canonical classes keep
    their canonical order everywhere downstream.
    """
    dataset_dir = Path(dataset_dir)
    result = ScanResult(records={s: [] for s in splits},
                        raw_counts={s: {} for s in splits})
    seen_hashes: dict[str, ImageRecord] = {}

    for split in splits:  # priority order: train, then val, then test
        split_dir = dataset_dir / split
        if not split_dir.is_dir():
            continue
        class_dirs = sorted(
            (d for d in split_dir.iterdir() if d.is_dir()),
            key=lambda d: (CLASSES.index(d.name) if d.name in CLASSES
                           else len(CLASSES), d.name))
        for class_dir in class_dirs:
            label = class_dir.name
            files = sorted(p for p in class_dir.iterdir()
                           if p.is_file()
                           and p.suffix.lower() in IMAGE_EXTENSIONS)
            if files:
                result.raw_counts[split][label] = len(files)
            for path in files:
                if verify:
                    error = verify_image(path)
                    if error is not None:
                        result.corrupt.append({
                            "path": str(path), "split": split,
                            "label": label, "error": error})
                        continue
                digest = _sha256(path)
                if digest in seen_hashes:
                    first = seen_hashes[digest]
                    result.duplicates.append({
                        "path": str(path), "split": split, "label": label,
                        "duplicate_of": str(first.path),
                        "cross_split": first.split != split})
                    continue
                record = ImageRecord(path=path, label=label, split=split,
                                     sha256=digest)
                seen_hashes[digest] = record
                result.records[split].append(record)
    return result


def ordered_labels(labels) -> list:
    """Sort labels by canonical class order, unknown labels last (A-Z)."""
    return sorted(set(labels),
                  key=lambda l: (CLASSES.index(l) if l in CLASSES
                                 else len(CLASSES), l))


# ----------------------------------------------------------------------
# Augmentation (training only, identity-preserving)
# ----------------------------------------------------------------------
def augment_image(img: Image.Image, rng: random.Random) -> Image.Image:
    """One randomly augmented copy of an RGB image.

    Geometry: flip, small rotation, random crop (80-100%).
    Photometric: brightness/contrast/saturation within +/-20%.
    No hue shift (colour is the class identity for spices).
    """
    out = img
    if rng.random() < 0.5:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    if rng.random() < 0.3:
        out = out.transpose(Image.FLIP_TOP_BOTTOM)
    if rng.random() < 0.7:
        angle = rng.uniform(-25, 25)
        out = out.rotate(angle, resample=Image.BILINEAR, expand=False,
                         fillcolor=tuple(int(v) for v in
                                         np.asarray(out).reshape(-1, 3).mean(axis=0)))
    if rng.random() < 0.8:  # random crop, then caller resizes back
        w, h = out.size
        scale = rng.uniform(0.8, 1.0)
        cw, ch = max(8, int(w * scale)), max(8, int(h * scale))
        x0 = rng.randint(0, max(0, w - cw))
        y0 = rng.randint(0, max(0, h - ch))
        out = out.crop((x0, y0, x0 + cw, y0 + ch))
    out = ImageEnhance.Brightness(out).enhance(rng.uniform(0.85, 1.15))
    out = ImageEnhance.Contrast(out).enhance(rng.uniform(0.85, 1.15))
    out = ImageEnhance.Color(out).enhance(rng.uniform(0.85, 1.15))
    return out


def extract_records(records, augment_copies: int = 0, seed: int = 42,
                    cache_path: Path | None = None,
                    progress_label: str = ""):
    """Feature matrix + labels for records, optionally augmented.

    Returns (X float32 [n, FEATURE_DIM], y list[str], n_augmented).
    Originals come first, then ``augment_copies`` augmented copies of
    each training image.  A small on-disk cache (keyed by content hash)
    makes re-runs fast; augmented features are never cached because
    they are cheap and seed-dependent.  Cache failures are non-fatal.
    """
    from training.features import FEATURE_DIM, load_image

    cache: dict[str, np.ndarray] = {}
    if cache_path is not None and Path(cache_path).is_file():
        try:
            with np.load(cache_path) as data:
                hashes = [h.decode() if isinstance(h, bytes) else str(h)
                          for h in data["hashes"]]
                feats = data["features"]
                if feats.ndim == 2 and feats.shape[1] == FEATURE_DIM:
                    cache = dict(zip(hashes, feats))
        except Exception as exc:
            print(f"  [cache] ignoring unreadable cache: {exc}")
            cache = {}

    rows, labels = [], []
    new_cache_entries = {}
    for i, rec in enumerate(records):
        if rec.sha256 and rec.sha256 in cache:
            rows.append(cache[rec.sha256])
        else:
            feats = extract_features(rec.path)
            rows.append(feats)
            if rec.sha256:
                new_cache_entries[rec.sha256] = feats
        labels.append(rec.label)
        if progress_label and (i + 1) % 200 == 0:
            print(f"  [{progress_label}] features {i + 1}/{len(records)}")

    if cache_path is not None and new_cache_entries:
        try:
            merged = {**cache, **new_cache_entries}
            Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(
                cache_path,
                hashes=np.array(list(merged.keys())),
                features=np.stack(list(merged.values())).astype(np.float32))
        except Exception as exc:
            print(f"  [cache] could not write cache: {exc}")

    n_augmented = 0
    if augment_copies > 0:
        for i, rec in enumerate(records):
            base = load_image(rec.path)
            for copy_idx in range(augment_copies):
                rng = random.Random(f"{seed}:{rec.sha256 or rec.path}:{copy_idx}")
                rows.append(extract_features(augment_image(base, rng)))
                labels.append(rec.label)
                n_augmented += 1
            if progress_label and (i + 1) % 200 == 0:
                print(f"  [{progress_label}] augmented {i + 1}/{len(records)}")

    X = np.stack(rows).astype(np.float32) if rows else np.zeros(
        (0, FEATURE_DIM), dtype=np.float32)
    return X, labels, n_augmented


def dataset_counts_for_report(scan: ScanResult) -> dict:
    """Raw on-disk counts in the exact shape evaluate.py must emit."""
    per_class: dict[str, int] = {}
    for split in SPLITS:
        for label, n in scan.raw_counts.get(split, {}).items():
            per_class[label] = per_class.get(label, 0) + n
    return {
        "train": scan.raw_total("train"),
        "val": scan.raw_total("val"),
        "test": scan.raw_total("test"),
        "total": sum(scan.raw_total(s) for s in SPLITS),
        "per_class": {label: per_class[label]
                      for label in ordered_labels(per_class)},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", default=str(BASE_DIR / "dataset"))
    parser.add_argument("--report", default=str(BASE_DIR / "reports" /
                                                "preprocess_report.json"))
    args = parser.parse_args()

    scan = scan_dataset(args.dataset)
    print(f"Dataset: {args.dataset}")
    for split in SPLITS:
        print(f"  {split:5s} raw={scan.raw_total(split):5d}  "
              f"usable={scan.total(split):5d}  "
              f"classes={len(scan.counts(split))}")
        for label in ordered_labels(scan.counts(split)):
            print(f"      {label:16s} {scan.counts(split)[label]}")
    print(f"  corrupt excluded:    {len(scan.corrupt)}")
    print(f"  duplicates excluded: {len(scan.duplicates)} "
          f"({sum(d['cross_split'] for d in scan.duplicates)} cross-split)")
    report = {
        "dataset": str(args.dataset),
        "raw_counts": scan.raw_counts,
        "usable_counts": {s: scan.counts(s) for s in SPLITS},
        "corrupt": scan.corrupt,
        "duplicates": scan.duplicates,
    }
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2))
    print(f"Wrote {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
