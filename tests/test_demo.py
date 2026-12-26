"""Simple test: synthetic samples should mostly classify correctly.

Run with:  python -m pytest tests/   (or just python tests/test_demo.py)
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from main import NearestCentroid, extract_features, make_synthetic_image, CLASSES


def test_synthetic_classification():
    train_f, train_y = [], []
    for label in CLASSES:
        for i in range(8):
            img = make_synthetic_image(label, seed=100 + i)
            train_f.append(extract_features(image=img))
            train_y.append(label)
    model = NearestCentroid().fit(train_f, train_y)

    correct = total = 0
    for label in CLASSES:
        for i in range(4):
            img = make_synthetic_image(label, seed=5000 + i)
            predicted, _, _ = model.predict(extract_features(image=img))
            correct += predicted == label
            total += 1
    assert correct / total >= 0.75, f"only {correct}/{total} correct"


if __name__ == "__main__":
    test_synthetic_classification()
    print("test passed")
