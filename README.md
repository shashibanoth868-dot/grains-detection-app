# SpiceAI — Intelligent Spice Recognition & Classification System

> ## ⚠️ Mundhu idhi chaduvu — Clone vs Zip
>
> - **GitHub clone chesthe:** trained model + dataset photos repo lo levu.
>   Mundhu `python scripts/collect_dataset.py` tarvata `python train.py`
>   run cheyyali. Lekapothe app **browser mode** lo work avthundi
>   (approximate detection), backend predict "Model train cheyyali" ani chepthundi.
> - **Zip use chesthe:** trained model zip lone undi — unzip chesi
>   `pip install -r requirements.txt` tarvata direct ga `python app.py` run cheyyi.
>

SpiceAI is an AI-powered spice detection application. Upload or capture a spice
photo and the trained model predicts which of 20 supported spices it is, with a
confidence score, top-3 predictions, spice information, detection history,
feedback, reports and a model-performance dashboard.

> This project is the upgraded version of the earlier **Grains Detection** app
> (same repository). The old grains version is preserved in git history.

**Supported spices (20):** turmeric, red chilli, black pepper, cumin, coriander,
cardamom, cloves, cinnamon, mustard seeds, fenugreek, fennel, ginger, garlic,
star anise, nutmeg, bay leaf, saffron, poppy seeds, sesame seeds, dry ginger.

## Honest model note (read this)

The model in this repo is a **real trained model**, but it is **classical ML**
(scikit-learn HistGradientBoosting on engineered colour/texture/shape features),
not a PyTorch CNN. PyTorch transfer learning (ResNet/EfficientNet) was the
original plan, but the build environment had no GPU and very little free RAM,
so a CNN could not be trained there. The code is structured so a CNN feature
extractor can replace `training/features.py` later.

Measured on the held-out test set (see `reports/metrics.json`): **test accuracy
≈ 28%** across 20 classes (random guessing = 5%). That is weak, and the app
says so: low-confidence predictions show *"Unable to identify this spice
confidently. Please upload a clearer image."* instead of pretending. More data
per class and a CNN are the real fixes. No accuracy number in the app is
invented — every statistic comes from `reports/metrics.json`, produced by
`evaluate.py` on the test split.

## Problem statement

Identifying Indian spices from photos is hard for beginners: many seeds look
alike (cumin vs fennel, mustard vs poppy), and whole vs powdered forms differ.
SpiceAI gives a quick first identification plus curated information (scientific
name, Hindi/Telugu names, uses, storage) in one app.

## Objectives

- Real dataset of spice images with licences recorded.
- Actual model training + honest evaluation (accuracy/precision/recall/F1,
  confusion matrix, per-class metrics).
- Premium dark-green/gold web app: dashboard, detect (upload/webcam/batch),
  explore, history, model performance, compare, AI assistant, voice (en/hi/te),
  PDF/CSV reports, feedback.
- Beginner-friendly: runs locally on Windows from VS Code.

## Technology stack

- Frontend: HTML/CSS/JavaScript (no build step), PWA (manifest + service worker)
- Backend: Python + Flask, SQLite
- ML: Pillow + NumPy feature extraction, scikit-learn classifier, Matplotlib reports
- Dataset: Wikimedia Commons images (free licences, see `dataset/manifest.json`)

## Dataset

- Source: Wikimedia Commons (CC0 / CC BY / CC BY-SA / GFDL / public domain),
  collected by `scripts/collect_dataset.py`; per-image source URL, licence and
  author are in `dataset/manifest.json`.
- 942 images, 20 classes. 17 classes × 50 images, bay leaf 47, poppy seeds 27,
  dry ginger 18 (genuinely scarce on Commons — counts are honest, not padded).
- Split 70/15/15 train/val/test (659/150/133), seed 42, near-duplicates grouped
  into the same split to avoid leakage; exact duplicates removed.
- Raw images are **not** committed to GitHub (148 MB); rebuild them with
  `python scripts/collect_dataset.py`. Reports and labels are committed; the
  trained model binary (`models/model.pkl`) is in the local zip, and after a
  fresh clone you train it once with Step 6 below (needs the dataset).

## Preprocessing

`preprocess.py`: image verification, corrupt removal, SHA-256 duplicate
detection, resizing, and identity-preserving augmentation (flip, rotate, crop,
brightness/contrast/saturation — no hue shift, because colour identifies spices).

## Model architecture

257-dimensional engineered features (RGB+HSV colour histograms/moments, spatial
colour, LBP texture, gradient histograms, shape/Hu moments) →
scikit-learn classifier chosen by validation accuracy among candidates
(HistGradientBoosting won). Confidence threshold 0.45 → uncertain message.

## Training procedure

```bash
python train.py            # full: candidates + augmentation x3
python train.py --fast     # quicker, fewer candidates
python evaluate.py         # test-set metrics -> reports/
```

Outputs: `models/model.pkl`, `models/labels.json`, `reports/metrics.json`,
`reports/confusion_matrix.png`, `reports/training_curves.png`,
`reports/dataset_distribution.png`, `reports/classification_report.txt`.

## Application architecture

```
index.html / style.css / script.js   Frontend SPA (also GitHub Pages shell)
app.py                               Flask backend + REST APIs
spice_data.py                        Curated info for 20 spices
predict.py                           Loads models/model.pkl, predict_image()
preprocess.py / train.py / evaluate.py  ML pipeline
training/features.py                 Shared feature extraction
scripts/collect_dataset.py           Dataset builder (Wikimedia Commons)
dataset/                             manifest.json + README (images rebuilt locally)
models/                              Trained model + labels
reports/                             Real evaluation metrics + graphs
database/                            SQLite (auto-created)
uploads/                             User uploads (local only)
.vscode/                             VS Code run/debug configs
```

APIs: `POST /api/predict`, `POST /api/predict/batch`, `GET /api/spices`,
`GET /api/spices/<id>`, `GET /api/history`, `DELETE /api/history/<id>`,
`GET /api/model-performance`, `POST /api/feedback`, `GET /api/health`, plus dashboard, PDF report
and CSV export endpoints.

> **GitHub Pages / browser mode:** Pages cannot run Python, so when the
> Flask backend is offline the app automatically switches to **browser
> mode**: detection runs in the browser with colour/texture kNN matching
> against feature profiles from the training images (measured test
> accuracy ~22%, top-3 ~41% — approximate, and labelled as such in the
> app). Explore/Compare/Assistant work from bundled data, and history /
> feedback are saved in localStorage. Start `python app.py` locally and
> the page auto-connects to the full backend model (27.9% test accuracy)
> via `GET /api/health` polling.

---

# Beginner setup — Windows + VS Code (step by step)

## Step 0: Install tools (one time)

1. **Browser:** install [VS Code](https://code.visualstudio.com/) and
   [Python 3.12](https://www.python.org/downloads/) — tick
   **"Add python.exe to PATH"** during Python install.
2. **VS Code:** open it, go to Extensions (left sidebar), install **Python**
   (by Microsoft). This repo's `.vscode/extensions.json` also recommends it.

## Step 1: Get the code

**Option A — clone (first time), Terminal/PowerShell:**

```powershell
git clone https://github.com/shashibanoth868-dot/grains-detection-app.git
cd grains-detection-app
code .
```

**Option B — pull (you already cloned), VS Code terminal:**

```powershell
git pull
```

**Option C — zip:** unzip the SpiceAI zip, then in VS Code
**File → Open Folder…** and select the unzipped folder.

## Step 2: Create the virtual environment (VS Code terminal)

Open the terminal in VS Code with **Terminal → New Terminal** (PowerShell), then:

```powershell
py -m venv venv
venv\Scripts\activate
```

You should see `(venv)` at the start of the prompt. If PowerShell blocks the
activate script, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` and try again.

## Step 3: Select the interpreter (VS Code)

Press **Ctrl+Shift+P** → **Python: Select Interpreter** → choose
`venv\Scripts\python.exe`. (`.vscode/settings.json` already points there.)

## Step 4: Install dependencies (VS Code terminal)

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Expected: Flask, Pillow, NumPy, scikit-learn, Matplotlib install without errors.

## Step 5: Run the app

Either press **F5** (uses `.vscode/launch.json` → "SpiceAI: Run Flask App"),
or in the VS Code terminal:

```powershell
python app.py
```

Expected output: `Running on http://127.0.0.1:5000`.
Open that address in your **browser**. Stop the server with **Ctrl+C**.

## Step 6 (optional): Rebuild dataset + retrain

```powershell
python scripts/collect_dataset.py   # downloads ~942 images from Wikimedia Commons
python train.py                     # trains model -> models/model.pkl
python evaluate.py                  # test metrics -> reports/
python predict.py path\to\photo.jpg # quick CLI prediction test
```

## Common errors

- **`python` not recognised** → reinstall Python with "Add to PATH", or use `py`.
- **Port 5000 in use** → close the other app, or run
  `$env:PORT=5001; python app.py` and open `http://127.0.0.1:5001`.
- **"Model not trained yet"** → `models/model.pkl` missing; run Step 6 training,
  then restart `python app.py`.
- **Webcam blocked** → allow camera permission in the browser; camera needs
  `localhost` or HTTPS.
- **Wrong predictions / low confidence** → expected at current accuracy; use a
  clear, close-up photo of one spice on a plain background.

## Future improvements

- PyTorch CNN transfer learning (ResNet/EfficientNet) when a GPU/Colab is
  available; swap in at `training/features.py`.
- More images per class, especially dry ginger and poppy seeds.
- Whole vs powder as separate classes; YOLO for multi-spice detection.
- Verified feedback loop: user corrections reviewed before retraining.
- Authentication and per-user history.

## Licence / data credit

Code: personal project by Banoth Shashikanth. Dataset images: Wikimedia Commons
contributors under their recorded free licences — see `dataset/manifest.json`.
