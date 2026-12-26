#!/usr/bin/env python3
"""
Grains Detection App
--------------------
A small learning project that classifies a grain image (rice / wheat /
maize / millet) using hand-crafted colour and texture features and a
nearest-centroid classifier.

Honest scope: this is NOT a deep-learning model and it is NOT trained on
a large real dataset. It works as a demo / learning project, especially
on the synthetic sample images it can generate. Real photos with mixed
lighting, backgrounds and grain varieties will be much harder — for that
you would collect a labelled dataset and train a CNN (e.g. with
TensorFlow/PyTorch). The train/predict structure here is ready for that.

Usage:
    python main.py --demo                      # generate synthetic samples, train, test
    python main.py train --data data/train     # train from data/train/<class>/*.jpg|png
    python main.py predict path/to/image.jpg   # predict one image (needs model.json)
"""

import argparse
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

CLASSES = ["rice", "wheat", "maize", "millet"]
MODEL_PATH = "model.json"
IMG_SIZE = 64

# Typical base colours (R, G, B) used only to generate synthetic samples.
BASE_COLOURS = {
    "rice": (232, 222, 196),    # pale cream
    "wheat": (196, 144, 74),    # golden brown
    "maize": (240, 190, 40),    # bright yellow
    "millet": (110, 78, 52),    # dark brown (ragi-like)
}
# Grain shape (width, length) in pixels on a 256x256 canvas, synthetic only.
GRAIN_SHAPES = {
    "rice": (5, 18),     # long and thin
    "wheat": (8, 16),    # oval
    "maize": (16, 20),   # big and round
    "millet": (7, 7),    # small and round
}


# ---------------------------------------------------------------- features
def extract_features(image_path=None, image=None):
    """Colour + texture features from an image.

    Returns a 1-D numpy array:
      - mean and std of R, G, B          (6 values)
      - mean saturation / brightness     (2 values)
      - colour histogram, 4 bins/channel (12 values)
      - texture: mean gradient strength  (1 value)
      - edge density                     (1 value)
    """
    if image is None:
        image = Image.open(image_path)
    img = image.convert("RGB").resize((IMG_SIZE, IMG_SIZE))
    arr = np.asarray(img, dtype=np.float64) / 255.0

    means = arr.mean(axis=(0, 1))
    stds = arr.std(axis=(0, 1))

    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    saturation = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0)
    sat_mean = saturation.mean()
    bright_mean = mx.mean()

    hist = []
    for ch in range(3):
        h, _ = np.histogram(arr[:, :, ch], bins=4, range=(0.0, 1.0))
        hist.extend((h / h.sum()).tolist())

    grey = arr.mean(axis=2)
    gx = np.abs(np.diff(grey, axis=1)).mean()
    gy = np.abs(np.diff(grey, axis=0)).mean()
    gradient = (gx + gy) / 2.0
    edge_density = float((np.abs(np.diff(grey, axis=1)) > 0.15).mean())

    return np.array(
        [*means, *stds, sat_mean, bright_mean, *hist, gradient, edge_density],
        dtype=np.float64,
    )


# ------------------------------------------------------------------- model
class NearestCentroid:
    """Simplest possible ML classifier: one mean feature vector per class."""

    def __init__(self):
        self.centroids = {}

    def fit(self, features, labels):
        for label in sorted(set(labels)):
            rows = [f for f, y in zip(features, labels) if y == label]
            self.centroids[label] = np.mean(rows, axis=0)
        return self

    def predict(self, feature):
        distances = {
            label: float(np.linalg.norm(feature - centroid))
            for label, centroid in self.centroids.items()
        }
        best = min(distances, key=distances.get)
        # Turn distances into a rough confidence score (not a probability).
        inv = {k: 1.0 / (d + 1e-9) for k, d in distances.items()}
        confidence = inv[best] / sum(inv.values())
        return best, confidence, distances

    def save(self, path=MODEL_PATH):
        data = {k: v.tolist() for k, v in self.centroids.items()}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)

    @classmethod
    def load(cls, path=MODEL_PATH):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        model = cls()
        model.centroids = {k: np.array(v) for k, v in data.items()}
        return model


# ------------------------------------------------------- synthetic samples
def make_synthetic_image(label, seed):
    """Draw many grain-like ellipses of the class colour on a plain canvas."""
    rng = random.Random(seed)
    base = BASE_COLOURS[label]
    w, h = GRAIN_SHAPES[label]
    canvas = Image.new("RGB", (256, 256), (245, 245, 240))
    draw = ImageDraw.Draw(canvas)
    for _ in range(90):
        x, y = rng.randint(0, 240), rng.randint(0, 240)
        jitter = rng.randint(-18, 18)
        colour = tuple(max(0, min(255, c + jitter)) for c in base)
        scale = rng.uniform(0.8, 1.25)
        draw.ellipse(
            [x, y, x + w * scale, y + h * scale],
            fill=colour,
            outline=tuple(max(0, c - 35) for c in colour),
        )
    return canvas


def generate_samples(folder, per_class=12, seed_start=0):
    os.makedirs(folder, exist_ok=True)
    for label in CLASSES:
        class_dir = os.path.join(folder, label)
        os.makedirs(class_dir, exist_ok=True)
        for i in range(per_class):
            img = make_synthetic_image(label, seed_start + i * 7 + hash(label) % 100)
            img.save(os.path.join(class_dir, f"{label}_{i}.png"))
    return folder


# ------------------------------------------------------------------ train
def load_dataset(data_dir):
    features, labels = [], []
    for label in sorted(os.listdir(data_dir)):
        class_dir = os.path.join(data_dir, label)
        if not os.path.isdir(class_dir):
            continue
        for name in sorted(os.listdir(class_dir)):
            if name.lower().endswith((".jpg", ".jpeg", ".png")):
                features.append(extract_features(os.path.join(class_dir, name)))
                labels.append(label)
    return features, labels


def train(data_dir, model_path=MODEL_PATH):
    features, labels = load_dataset(data_dir)
    if not features:
        raise SystemExit(f"No images found in {data_dir}/<class>/ — add some first.")
    model = NearestCentroid().fit(features, labels)
    model.save(model_path)
    print(f"Trained on {len(labels)} images, classes: {sorted(set(labels))}")
    print(f"Model saved to {model_path}")
    return model


def predict(image_path, model_path=MODEL_PATH):
    if not os.path.exists(model_path):
        raise SystemExit("No model.json yet — run: python main.py --demo  (or train)")
    model = NearestCentroid.load(model_path)
    label, confidence, distances = model.predict(extract_features(image_path))
    print(f"Prediction: {label}  (confidence score: {confidence:.2f})")
    for name, dist in sorted(distances.items(), key=lambda kv: kv[1]):
        print(f"  {name:<8} distance {dist:.4f}")
    return label, confidence


def demo():
    print("Generating synthetic sample images (samples/train, samples/test)...")
    generate_samples("samples/train", per_class=12, seed_start=1000)
    generate_samples("samples/test", per_class=5, seed_start=9000)

    model = train("samples/train")

    features, labels = load_dataset("samples/test")
    correct = 0
    for feature, label in zip(features, labels):
        predicted, confidence, _ = model.predict(feature)
        ok = predicted == label
        correct += ok
        print(f"  true={label:<8} predicted={predicted:<8} "
              f"confidence={confidence:.2f} {'OK' if ok else 'WRONG'}")
    accuracy = correct / len(labels) if labels else 0.0
    print(f"\nSynthetic test accuracy: {correct}/{len(labels)} = {accuracy:.0%}")
    print("Note: synthetic images are easy. Real photos need a real dataset "
          "and a proper model — see README.")


# -------------------------------------------------------------------- main
def main(argv=None):
    parser = argparse.ArgumentParser(description="Grains Detection App")
    parser.add_argument("--demo", action="store_true",
                        help="generate synthetic samples, train and test")
    sub = parser.add_subparsers(dest="command")

    p_train = sub.add_parser("train", help="train from a folder of class subfolders")
    p_train.add_argument("--data", default="data/train")

    p_pred = sub.add_parser("predict", help="predict the grain in one image")
    p_pred.add_argument("image")

    args = parser.parse_args(argv)
    if args.demo:
        demo()
    elif args.command == "train":
        train(args.data)
    elif args.command == "predict":
        predict(args.image)
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
