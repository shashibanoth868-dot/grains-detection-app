#!/usr/bin/env python3
"""Build browser-mode spice colour profiles from the training dataset.

Extracts the exact same features the frontend computes on a <canvas>
(64x64 resize, hue histogram, weighted mean colour, saturation/value,
luminance spread, edge/texture strength, dark/light fractions), takes the
per-class median over train+val images, and evaluates the nearest-profile
classifier on the held-out test split. Output: tools/browser_profiles.json
(embedded into script.js between BROWSER_PROFILES markers).

Browser mode is an approximate fallback for when the Flask backend is
offline; its measured test accuracy is printed and stored honestly.
"""
import colorsys
import json
import math
import os
import statistics

from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 64
# Feature weights for the distance metric (hue bins first 12).
WEIGHTS = [2.2] * 12 + [1.6, 1.6, 1.6, 0.9, 0.9, 0.7, 1.1, 0.8, 0.8]


def features(img):
    img = img.convert("RGB")
    w, h = img.size
    m = int(min(w, h) * 0.15)  # centre crop: spice is usually centred
    img = img.crop((m, m, w - m, h - m)).resize((SIZE, SIZE))
    px = list(img.getdata())
    hue = [0.0] * 12
    sr = sg = sb = ss = sv = sw = 0.0
    lums = []
    dark = light = 0
    for r8, g8, b8 in px:
        r, g, b = r8 / 255, g8 / 255, b8 / 255
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        w = 0.15 + s
        if v > 0.92 and s < 0.12:  # near-white background counts less
            w *= 0.15
        hue[int(h * 12) % 12] += w * s
        sr += r * w; sg += g * w; sb += b * w
        ss += s * w; sv += v * w; sw += w
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        lums.append(lum)
        if v < 0.25:
            dark += 1
        if v > 0.8:
            light += 1
    total_hue = sum(hue) or 1.0
    hue = [x / total_hue for x in hue]
    mean_lum = sum(lums) / len(lums)
    std_lum = math.sqrt(sum((x - mean_lum) ** 2 for x in lums) / len(lums))
    edge = 0.0
    for y in range(SIZE):
        for x in range(SIZE):
            i = y * SIZE + x
            if x + 1 < SIZE:
                edge += abs(lums[i] - lums[i + 1])
            if y + 1 < SIZE:
                edge += abs(lums[i] - lums[i + SIZE])
    edge /= (2 * SIZE * (SIZE - 1))
    n = len(px)
    return hue + [sr / sw, sg / sw, sb / sw, ss / sw, sv / sw,
                  std_lum, edge, dark / n, light / n]


def class_images(split, label):
    folder = os.path.join(BASE, "dataset", split, label)
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, f) for f in sorted(os.listdir(folder))
            if f.lower().endswith((".jpg", ".jpeg", ".png"))]


def distance(a, b):
    return math.sqrt(sum(w * (x - y) ** 2 for w, x, y in zip(WEIGHTS, a, b)))


def main():
    labels = json.load(open(os.path.join(BASE, "models", "labels.json")))
    profiles, counts, bank = {}, {}, []
    for li, label in enumerate(labels):
        feats = []
        for split in ("train", "val"):
            for path in class_images(split, label):
                try:
                    f = features(Image.open(path))
                except Exception:
                    continue
                feats.append(f)
                bank.append([li] + [round(x, 3) for x in f])
        counts[label] = len(feats)
        profiles[label] = [round(statistics.median(col), 4)
                           for col in zip(*feats)] if feats else None

    def knn(f, k=5):
        ranked = sorted(bank, key=lambda row: distance(f, row[1:]))[:k]
        votes = {}
        for row in ranked:
            lab = labels[row[0]]
            votes[lab] = votes.get(lab, 0) + 1.0 / (0.05 + distance(f, row[1:]))
        total_vote = sum(votes.values())
        order = sorted(votes, key=votes.get, reverse=True)
        return [(lab, votes[lab] / total_vote) for lab in order]

    # Held-out test evaluation of the exact browser algorithm (kNN k=5).
    correct = total = top3_hits = 0
    conf_sum = 0.0
    for label in labels:
        for path in class_images("test", label):
            try:
                f = features(Image.open(path))
            except Exception:
                continue
            ranked = knn(f)
            total += 1
            correct += ranked[0][0] == label
            top3_hits += label in [lab for lab, _ in ranked[:3]]
            conf_sum += ranked[0][1]
    result = {
        "labels": labels,
        "bank": bank,
        "profiles": profiles,
        "weights": WEIGHTS,
        "profile_image_counts": counts,
        "browser_mode_test": {
            "images": total,
            "accuracy": round(correct / total, 4) if total else None,
            "top3_accuracy": round(top3_hits / total, 4) if total else None,
            "mean_top_confidence": round(conf_sum / total, 4) if total else None,
        },
    }
    out = os.path.join(BASE, "tools", "browser_profiles.json")
    json.dump(result, open(out, "w"), indent=1)
    print(json.dumps(result["browser_mode_test"], indent=1))
    print("counts:", counts)
    print("wrote", out)


if __name__ == "__main__":
    main()
