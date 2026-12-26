# Grains Detection App 🌾

A small machine-learning learning project that **classifies a grain image**
(rice / wheat / maize / millet) using hand-crafted **colour and texture
features** with a nearest-centroid classifier, built with Python, Pillow
and NumPy.

## Problem

Identifying grain type from a photo is a useful first step for things like
grain sorting, quality checking and inventory in agriculture. This project
explores the simplest possible approach: extract colour/texture features
from an image and compare them with the average features of each grain class.

## Honest scope ⚠️

- This is a **learning / demo project**, not a production model.
- It does **not** use deep learning and is **not** trained on a large real
  dataset, so **no high real-world accuracy is claimed**.
- The built-in demo generates **synthetic** sample images (coloured grain-like
  shapes) and tests on more synthetic images — those are easy to classify.
- Real photos (mixed lighting, backgrounds, varieties, broken grains) are
  much harder. The next step would be collecting a labelled photo dataset
  and training a CNN with TensorFlow/PyTorch; the train/predict structure
  here is ready for that upgrade.

## Features

- Colour features: mean/std of R, G, B, saturation, brightness, colour histogram
- Texture features: gradient strength and edge density
- Nearest-centroid classifier (simple, explainable ML) with a confidence score
- Train from your own photos: `data/train/<class>/*.jpg`
- Synthetic sample generator for a quick demo
- Optional OpenCV support: the code runs with Pillow + NumPy; OpenCV can be
  added later for contour/shape features (see `requirements.txt`)

## Tech

- Python 3
- Pillow (image loading/drawing)
- NumPy (feature maths)
- OpenCV (optional, for future image-processing features)
- Machine learning: feature extraction + nearest-centroid classification

## Use it in Chrome (web version) 🌐

**Live:** https://shashibanoth868-dot.github.io/grains-detection-app/

Open the link, upload a grain photo (or tap a sample), and the page
predicts rice / wheat / maize / millet with a confidence score. The
analysis runs entirely in your browser (`index.html` + `style.css` +
`script.js`, same colour/texture + nearest-centroid idea as `main.py`) —
no photo is uploaded anywhere. You can also download this repo and
double-click `index.html`.

## Install as a mobile app (PWA) 📱

The web version is a Progressive Web App (`manifest.json` + `sw.js`
service worker + icons), so it installs on a phone and works offline
after the first load:

1. Open https://shashibanoth868-dot.github.io/grains-detection-app/
   in **Chrome on Android**.
2. Tap **Install app** on the page, or Chrome **⋮ menu → Add to Home
   screen / Install app**.
3. Tap **Install**. A **Grains** icon appears on your home screen and
   opens full-screen like an app, with a **📸 Take photo** camera button
   and a gallery picker.

On iPhone: open the link in Safari → Share → **Add to Home Screen**.

## How to run (Python version)

```bash
pip install -r requirements.txt

# Quick demo: generate synthetic samples, train, and test
python main.py --demo

# Train on your own photos (one subfolder per grain class)
#   data/train/rice/*.jpg
#   data/train/wheat/*.jpg
#   data/train/maize/*.jpg
#   data/train/millet/*.jpg
python main.py train --data data/train

# Predict the grain in one image
python main.py predict path/to/image.jpg
```

## Project structure

```
grains-detection-app/
├── index.html         # web version: upload a photo in Chrome
├── style.css / script.js
├── main.py            # feature extraction, model, train / predict / demo
├── requirements.txt
├── data/train/        # put your labelled training photos here
└── tests/             # simple test for the demo pipeline
```

## What I practised

- Image feature extraction (colour histograms, texture/gradient features)
- Building a simple ML classifier from scratch with NumPy
- Train/test split and measuring accuracy honestly
- Structuring a Python ML project with a CLI

## Future improvements

- Collect a real labelled grain-photo dataset
- Train a CNN (TensorFlow/PyTorch) and compare accuracy
- Add OpenCV contour features (grain size/shape, counting grains)
