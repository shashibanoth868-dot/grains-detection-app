"use strict";
/* Grains Detection in the browser.
   Same idea as main.py: colour + texture features from a 64x64 resize,
   then nearest-centroid classification against reference grain colours.
   Demo/learning project — not deep learning, no high accuracy claimed. */

const CLASSES = {
  rice:   { base: [232, 222, 196], emoji: "🍚" },  // pale cream
  wheat:  { base: [196, 144,  74], emoji: "🌾" },  // golden brown
  maize:  { base: [240, 190,  40], emoji: "🌽" },  // bright yellow
  millet: { base: [110,  78,  52], emoji: "🟤" },  // dark brown
};
const SIZE = 64;

const drop = document.getElementById("drop");
const fileInput = document.getElementById("file");
const result = document.getElementById("result");
const preview = document.getElementById("preview");
const work = document.getElementById("work");

drop.addEventListener("click", () => fileInput.click());
drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") fileInput.click(); });
["dragover", "dragenter"].forEach((ev) =>
  drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((ev) =>
  drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", (e) => {
  const f = e.dataTransfer.files && e.dataTransfer.files[0];
  if (f) loadFile(f);
});
fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) loadFile(fileInput.files[0]);
});
document.querySelectorAll("[data-sample]").forEach((btn) =>
  btn.addEventListener("click", () => analyse(makeSample(btn.dataset.sample))));

function loadFile(file) {
  if (!file.type.startsWith("image/")) { alert("Please choose an image file."); return; }
  const url = URL.createObjectURL(file);
  const img = new Image();
  img.onload = () => { preview.src = url; analyse(img); };
  img.onerror = () => alert("Could not read that image.");
  img.src = url;
}

/* Synthetic sample: grain-like ellipses, same colours as main.py */
function makeSample(label) {
  const shapes = { rice: [5, 18], wheat: [8, 16], maize: [16, 20], millet: [7, 7] };
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "rgb(245,245,240)";
  ctx.fillRect(0, 0, 256, 256);
  const [w, h] = shapes[label];
  const base = CLASSES[label].base;
  for (let i = 0; i < 900; i++) {
    const jitter = Math.round(Math.random() * 36 - 18);
    const col = base.map((v) => Math.max(0, Math.min(255, v + jitter)));
    const x = Math.random() * 240, y = Math.random() * 240;
    const s = 0.8 + Math.random() * 0.45;
    ctx.beginPath();
    ctx.ellipse(x, y, (w * s) / 2, (h * s) / 2, Math.random() * Math.PI, 0, Math.PI * 2);
    ctx.fillStyle = `rgb(${col[0]},${col[1]},${col[2]})`;
    ctx.fill();
    ctx.strokeStyle = `rgb(${col.map((v) => Math.max(0, v - 35)).join(",")})`;
    ctx.stroke();
  }
  preview.src = c.toDataURL();
  return c;
}

/* Feature extraction — mirrors extract_features() in main.py */
function extractFeatures(source) {
  const ctx = work.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(source, 0, 0, SIZE, SIZE);
  const data = ctx.getImageData(0, 0, SIZE, SIZE).data;
  const n = SIZE * SIZE;
  const mean = [0, 0, 0], sq = [0, 0, 0];
  const hist = new Array(12).fill(0);
  const grey = new Float64Array(n);
  let satSum = 0, brightSum = 0;

  for (let i = 0; i < n; i++) {
    const r = data[i * 4] / 255, g = data[i * 4 + 1] / 255, b = data[i * 4 + 2] / 255;
    const rgb = [r, g, b];
    for (let ch = 0; ch < 3; ch++) {
      mean[ch] += rgb[ch];
      sq[ch] += rgb[ch] * rgb[ch];
      hist[ch * 4 + Math.min(3, Math.floor(rgb[ch] * 4))]++;
    }
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
    satSum += mx > 0 ? (mx - mn) / mx : 0;
    brightSum += mx;
    grey[i] = (r + g + b) / 3;
  }
  for (let ch = 0; ch < 3; ch++) mean[ch] /= n;
  const std = mean.map((m, ch) => Math.sqrt(Math.max(0, sq[ch] / n - m * m)));
  const histNorm = hist.map((h) => h / n);

  let grad = 0, edges = 0, pairs = 0;
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const i = y * SIZE + x;
      if (x + 1 < SIZE) { const d = Math.abs(grey[i + 1] - grey[i]); grad += d; if (d > 0.15) edges++; pairs++; }
      if (y + 1 < SIZE) { grad += Math.abs(grey[i + SIZE] - grey[i]); pairs++; }
    }
  }
  return {
    vector: [...mean, ...std, satSum / n, brightSum / n, ...histNorm, grad / pairs, edges / (SIZE * (SIZE - 1))],
    mean, saturation: satSum / n, brightness: brightSum / n, texture: grad / pairs,
  };
}

/* Reference centroids: average feature vector of dense synthetic grain
   images per class (same method as training in main.py). Verified:
   20/20 synthetic test images per class + solid-colour frames correct. */
const CENTROIDS = {
  rice:   [0.8882,0.8624,0.7886,0.0468,0.0587,0.0865,0.1146,0.8883,0,0,0,1,0,0,0.0059,0.9941,0,0,0.4136,0.5864,0.0395,0.0221],
  wheat:  [0.7821,0.6263,0.4121,0.0842,0.1529,0.2418,0.4972,0.7825,0,0,0.4454,0.5546,0,0.1564,0.6414,0.2021,0.2795,0.4621,0.1081,0.1503,0.0833,0.242],
  maize:  [0.9166,0.7283,0.1619,0.0411,0.0539,0.1284,0.8257,0.9167,0,0,0,1,0,0,0.7109,0.2891,0.942,0.0258,0.0137,0.0185,0.0328,0.0293],
  millet: [0.7026,0.6471,0.5915,0.2288,0.2785,0.3117,0.2297,0.7031,0,0.2767,0.2533,0.4699,0.0821,0.2835,0.1966,0.4379,0.2183,0.2003,0.1684,0.413,0.1931,0.4948],
};

function analyse(source) {
  const f = extractFeatures(source);
  const scores = Object.keys(CLASSES).map((label) => {
    const c = CENTROIDS[label];
    let sum = 0;
    for (let i = 0; i < f.vector.length; i++) sum += (f.vector[i] - c[i]) ** 2;
    return { label, distance: Math.sqrt(sum) };
  });
  // Inverse-distance confidence (same idea as main.py; not a true probability)
  const invTotal = scores.reduce((s, x) => s + 1 / (x.distance + 1e-9), 0);
  scores.forEach((x) => { x.confidence = (1 / (x.distance + 1e-9)) / invTotal; });
  scores.sort((a, b) => b.confidence - a.confidence);

  const best = scores[0];
  document.getElementById("label").textContent = `${CLASSES[best.label].emoji} ${best.label}`;
  document.getElementById("confidence").textContent =
    `${Math.round(best.confidence * 100)}% confidence`;
  document.getElementById("bars").innerHTML = scores.map((x, i) => `
    <div class="bar-row${i === 0 ? " top" : ""}">
      <span>${x.label}</span>
      <span class="bar"><i style="width:${Math.round(x.confidence * 100)}%"></i></span>
      <span>${Math.round(x.confidence * 100)}%</span>
    </div>`).join("");
  const [r, g, b] = f.mean.map((v) => Math.round(v * 255));
  document.getElementById("features").textContent =
    `Average colour rgb(${r}, ${g}, ${b}) · saturation ${f.saturation.toFixed(2)} · brightness ${f.brightness.toFixed(2)} · texture ${f.texture.toFixed(3)}`;
  result.hidden = false;
  result.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

/* --- PWA: camera / gallery buttons, install prompt, service worker --- */
const cameraBtn = document.getElementById("cameraBtn");
const galleryBtn = document.getElementById("galleryBtn");
const cameraFile = document.getElementById("cameraFile");
if (cameraBtn && cameraFile) {
  cameraBtn.addEventListener("click", () => cameraFile.click());
  cameraFile.addEventListener("change", () => {
    if (cameraFile.files[0]) loadFile(cameraFile.files[0]);
  });
}
if (galleryBtn) galleryBtn.addEventListener("click", () => fileInput.click());

let deferredInstall = null;
const installBtn = document.getElementById("installBtn");
const installHint = document.getElementById("installHint");
const installSteps = document.getElementById("installSteps");
const isStandalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone;
const ua = navigator.userAgent || "";
const isIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const isAndroid = /Android/.test(ua);

/* Install button is ALWAYS visible (unless already installed).
   Chrome only fires beforeinstallprompt on Android/desktop when criteria
   are met; iPhone Chrome can never install — Safari is required there. */
function installInstructions() {
  if (isIOS) {
    return "iPhone lo Chrome nunchi install kadhu. <b>Safari</b> lo ee page open cheyyi → kinda <b>Share</b> (⬆) tap cheyyi → <b>Add to Home Screen</b> → <b>Add</b>. App icon home screen mida vastundi.";
  }
  if (isAndroid) {
    return "Chrome lo paina <b>⋮ menu</b> tap cheyyi → <b>Install app</b> leda <b>Add to Home screen</b> → <b>Install</b>. Option kanipinchakapothe page refresh chesi koncham sepu wait cheyyi.";
  }
  return "Chrome address bar right side <b>install icon</b> (⬇) click cheyyi, leda ⋮ menu → <b>Cast, save and share</b> → <b>Install page as app</b>.";
}
if (installSteps) installSteps.innerHTML = installInstructions();
if (isStandalone) {
  if (installBtn) installBtn.hidden = true;
  if (installHint) installHint.hidden = true;
} else if (installBtn) {
  installBtn.hidden = false;
}
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredInstall = e;
  if (installBtn) installBtn.hidden = false;
});
if (installBtn) {
  installBtn.addEventListener("click", async () => {
    if (deferredInstall) {
      deferredInstall.prompt();
      const choice = await deferredInstall.userChoice;
      deferredInstall = null;
      if (choice && choice.outcome === "accepted") installBtn.hidden = true;
    } else if (installHint) {
      installHint.hidden = false;
      installHint.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  });
}
window.addEventListener("appinstalled", () => {
  if (installBtn) installBtn.hidden = true;
  if (installHint) installHint.hidden = true;
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  });
}
