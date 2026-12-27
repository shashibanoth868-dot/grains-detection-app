#!/usr/bin/env python3
"""
Collect a real spice-image dataset from Wikimedia Commons (SpiceAI).

- No credentials needed. Uses the public Commons API with a descriptive
  User-Agent, small delays between requests, and retries with backoff.
- Only freely licensed Commons files are used; the licence, author and
  source page of every kept image are recorded in dataset/manifest.json.
- Downloads are capped at ~800 px wide, converted to JPEG, deduplicated
  by SHA-256 and by perceptual hash (dHash), and split 70/15/15 into
  train/val/test with seed 42. Near-duplicates (dHash Hamming distance
  <= 5) are grouped into the same split to avoid train/test leakage.

Usage:
    python3 scripts/collect_dataset.py [--target 55] [--min-images 30]

Dependencies: Python standard library + Pillow (PIL). Uses `requests`
when available, otherwise falls back to urllib.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import random
import re
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

try:
    import requests
except ImportError:  # pragma: no cover - requests is normally present
    requests = None
    import urllib.request
    import urllib.parse

API_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = (
    "SpiceAI-dataset-collector/1.0 "
    "(educational spice image classification dataset; "
    "Wikimedia Commons API; python-requests)"
)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"
SEED = 42
MAX_WIDTH = 800
MIN_DIMENSION = 280          # ~300 px minimum on the shorter side
TARGET_DEFAULT = 50          # aim 40-60 usable images per class
API_DELAY = 1.5             # polite pause between API calls (seconds)
DOWNLOAD_DELAY = 0.1        # polite pause between image downloads

# ---------------------------------------------------------------------------
# Class definitions: search queries, title keywords that MUST appear (this
# keeps search hits on-topic), and class-specific title exclusions.
# German/alternate names are included because many Commons titles use them.
# ---------------------------------------------------------------------------
CLASSES: dict[str, dict] = {
    "turmeric": {
        "queries": ["turmeric powder", "Curcuma longa rhizome",
                    "turmeric rhizome dried", "Kurkuma Gewürz", "haldi turmeric"],
        "require": ["turmeric", "curcuma", "kurkuma", "haldi"],
        "exclude": [],
    },
    "red_chilli": {
        "queries": ["dried red chillies", "red chili pepper dried",
                    "red chilli powder", "dried red peppers spice",
                    "getrocknete Chilischoten"],
        "require": ["chili", "chilli", "capsicum", "chilischote", "peperoncino"],
        "exclude": ["black pepper", "bell pepper", "sweet pepper", "plant",
                    "flower", "seedling", "green", "yellow", "orange",
                    "purple", "cultivation", "garden", "in the plant"],
    },
    "black_pepper": {
        "queries": ["black peppercorns", "Piper nigrum peppercorns",
                    "black pepper spice", "schwarzer Pfeffer Körner", "peppercorns bowl spice"],
        "require": ["peppercorn", "piper nigrum", "black pepper",
                    "schwarzer pfeffer", "pfefferkörner"],
        "exclude": ["chili", "chilli", "capsicum", "bell pepper"],
    },
    "cumin": {
        "queries": ["cumin seeds", "Cuminum cyminum seeds",
                    "jeera cumin spice", "Kreuzkümmel Samen"],
        "require": ["cumin", "cuminum", "jeera", "kreuzkümmel"],
        "exclude": ["black cumin", "nigella", "caraway"],
    },
    "coriander": {
        "queries": ["coriander seeds", "Coriandrum sativum seeds",
                    "coriander powder spice", "Koriandersamen", "dhania seeds"],
        "require": ["coriander", "coriandrum", "koriander", "dhania"],
        "exclude": ["leaf", "leaves", "cilantro", "flower", "plant"],
    },
    "cardamom": {
        "queries": ["cardamom pods", "green cardamom spice",
                    "Elettaria cardamomum pods", "Kardamom Kapseln"],
        "require": ["cardamom", "elettaria", "kardamom"],
        "exclude": ["black cardamom", "flower", "plant"],
    },
    "cloves": {
        "queries": ["cloves spice dried", "Syzygium aromaticum cloves",
                    "dried cloves buds", "Gewürznelken"],
        "require": ["clove", "syzygium aromaticum", "gewürznelke", "nelken"],
        "exclude": ["garlic"],
    },
    "cinnamon": {
        "queries": ["cinnamon sticks", "cinnamon quills spice",
                    "Cinnamomum verum bark", "Zimtstangen"],
        "require": ["cinnamon", "cinnamomum", "zimt"],
        "exclude": ["tree", "flower", "leaf", "leaves", "roll", "bun", "bread"],
    },
    "mustard_seeds": {
        "queries": ["mustard seeds spice", "black mustard seeds",
                    "yellow mustard seeds", "Brassica juncea seeds",
                    "Senfkörner"],
        "require": ["mustard", "senfkörner", "senfsamen"],
        "exclude": ["sauce", "flower", "plant", "field", "greens", "leaf",
                    "leaves", "oil bottle"],
    },
    "fenugreek": {
        "queries": ["fenugreek seeds", "Trigonella foenum-graecum seeds",
                    "methi seeds spice", "Bockshornklee Samen", "fenugreek seeds bowl"],
        "require": ["fenugreek", "trigonella", "methi", "bockshornklee"],
        "exclude": ["leaf", "leaves", "flower", "plant", "sprout"],
    },
    "fennel": {
        "queries": ["fennel seeds spice", "Foeniculum vulgare seeds",
                    "Fenchelsamen", "saunf fennel", "fennel seeds bowl"],
        "require": ["fennel", "foeniculum", "fenchel", "saunf"],
        "exclude": ["bulb", "flower", "plant", "leaf", "leaves", "vegetable"],
    },
    "ginger": {  # fresh ginger only; dried/powder goes to dry_ginger
        "queries": ["fresh ginger root", "ginger rhizome fresh",
                    "Zingiber officinale rhizome", "frischer Ingwer", "ginger root spice"],
        "require": ["ginger", "zingiber", "ingwer"],
        "exclude": ["dried", "dry", "powder", "sonth", "tea", "jar",
                    "beverage", "candy", "flower",
                    "plant", "candied", "pickled", "beer", "ale", "bread",
                    "cookie", "cake"],
    },
    "garlic": {
        "queries": ["garlic bulb", "garlic cloves bulb",
                    "Allium sativum bulb", "Knoblauch Knolle"],
        "require": ["garlic", "allium sativum", "knoblauch"],
        "exclude": ["flower", "plant", "field", "bread", "sauce", "powder",
                    "scape", "chives"],
    },
    "star_anise": {
        "queries": ["star anise spice", "Illicium verum star anise",
                    "Sternanis Gewürz", "star anise pods"],
        "require": ["star anise", "illicium", "sternanis", "anise star"],
        "exclude": ["tree", "flower"],
    },
    "nutmeg": {
        "queries": ["nutmeg spice whole", "Myristica fragrans nutmeg",
                    "grated nutmeg", "Muskatnuss"],
        "require": ["nutmeg", "myristica", "muskat"],
        "exclude": ["tree", "flower", "mace"],
    },
    "bay_leaf": {
        "queries": ["dried bay leaves", "Laurus nobilis bay leaves",
                    "bay leaf spice", "Lorbeerblätter", "tej patta"],
        "require": ["bay leaf", "bay leaves", "laurus", "lorbeer", "tej patta"],
        "exclude": ["tree", "flower", "berry", "berries"],
    },
    "saffron": {
        "queries": ["saffron threads spice", "dried saffron stigmas",
                    "Crocus sativus saffron", "Safran Gewürz", "saffron spice bowl"],
        "require": ["saffron", "crocus sativus", "safran"],
        "exclude": ["flower", "field", "crocus flower", "harvest", "picker"],
    },
    "poppy_seeds": {
        "queries": ["poppy seeds spice", "Papaver somniferum seeds",
                    "Mohnsamen", "khus khus poppy seeds"],
        "require": ["poppy", "papaver", "mohnsamen", "mohn"],
        "exclude": ["flower", "field", "opium", "pod", "pods", "cake",
                    "bread", "bagel", "muffin"],
    },
    "sesame_seeds": {
        "queries": ["sesame seeds", "Sesamum indicum seeds",
                    "white sesame seeds", "Sesamsamen", "til sesame"],
        "require": ["sesame", "sesamum", "sesam"],
        "exclude": ["oil", "flower", "plant", "field", "tahini", "halva",
                    "candy", "bar"],
    },
    "dry_ginger": {  # dried ginger / sonth, distinct from fresh ginger
        "queries": ["dried ginger spice", "dry ginger sonth",
                    "ginger powder spice", "getrockneter Ingwer",
                    "Ingwerpulver"],
        "require": ["ginger", "sonth", "ingwer"],
        "require_any": ["dry", "dried", "powder", "sonth", "getrocknet",
                        "pulver", "ground"],
        "exclude": ["fresh", "tea", "beer", "ale", "bread", "cookie", "cake",
                    "candied", "pickled"],
    },
}


# Commons categories per class. Category membership is human curation, so
# category files do not need the spice name in their title. Full-text
# search (queries above) is used as a supplement when a class is short.
CATEGORIES: dict[str, list[str]] = {
    "turmeric": ["Curcuma longa (rhizomes)", "Curcuma longa"],
    "red_chilli": ["Chillies drying", "Chili peppers"],
    "black_pepper": ["Black pepper", "Piper nigrum dried fruits"],
    "cumin": ["Cumin", "Cumin powder"],
    "coriander": ["Coriandrum sativum", "Coriander seeds"],
    "cardamom": ["Elettaria cardamomum (fruit)", "Elettaria cardamomum"],
    "cloves": ["Clove", "Syzygium aromaticum"],
    "cinnamon": ["Cinnamon spice", "Cinnamomum verum"],
    "mustard_seeds": ["Mustard seeds"],
    "fenugreek": ["Fenugreek as food", "Trigonella foenum-graecum (fruit)",
                  "Trigonella foenum-graecum"],
    "fennel": ["Foeniculum vulgare (fruit)", "Foeniculum vulgare"],
    "ginger": ["Assorted ginger roots", "Zingiber officinale (root)", "Ginger"],
    "garlic": ["Garlic", "Allium sativum"],
    "star_anise": ["Star anise"],
    "nutmeg": ["Myristica fragrans"],
    "bay_leaf": ["Bay leaves", "Laurus nobilis"],
    "saffron": ["Saffron"],
    "poppy_seeds": ["Poppy seeds"],
    "sesame_seeds": ["Sesame seeds", "Sesamum indicum"],
    "dry_ginger": ["Dried ginger", "Ginger powder"],
}

# Title keywords that almost always mean "not a usable spice photo".
GLOBAL_EXCLUDE = [
    "diagram", "illustration", "herbarium", "drawing", "painting",
    "sketch", "portrait", "chart", "graph", "map of", "distribution map",
    "logo", "icon", "flag of", "coat of arms", "stamp", "coin",
    "botanical plate", "lithograph", "engraving", "woodcut",
    "man ", "woman", "people", "person", "farmer", "vendor", "seller",
    "market", "wochenmarkt", "bazaar", "souk", "shop", "stall",
    "curry", "recipe", "soup", "salad", "cooked", "dish", "meal",
    "restaurant", "packet", "packaging", "package", "label", "brand",
    "advertisement", "poster", "book cover", "museum", "exhibition",
    "microscope", "microscopic", "pollen", "chromosome", "dna",
    "chemical structure", "molecule", "spectrum",
]

# Words suggesting the actual spice product (used only for ranking).
PRODUCT_WORDS = [
    "seed", "powder", "dried", "dry", "spice", "pod", "stick", "quill",
    "bulb", "rhizome", "root", "thread", "bark", "bud", "whole", "ground",
    "körner", "samen", "pulver", "gewürz", "stangen", "blätter", "leaves",
]
DEMOTE_WORDS = ["plant", "flower", "tree", "garden", "field", "cultivation",
                "seedling", "sprout", "growing"]

ALLOWED_LICENCE_HINTS = ("cc0", "cc by", "public domain", "gfdl", "pd-",
                         "attribution")


# ---------------------------------------------------------------------------
# HTTP helpers (requests if present, else urllib), with retries.
# ---------------------------------------------------------------------------
class Http:
    def __init__(self) -> None:
        self.session = None
        if requests is not None:
            self.session = requests.Session()
            self.session.headers.update({"User-Agent": USER_AGENT})

    def get(self, url: str, params: dict | None = None,
            timeout: int = 30) -> bytes:
        last_err: Exception | None = None
        for attempt in range(6):
            try:
                if self.session is not None:
                    resp = self.session.get(url, params=params, timeout=timeout)
                    if resp.status_code == 429:
                        wait = int(resp.headers.get("Retry-After", "20"))
                        print(f"  ! HTTP 429, waiting {max(wait, 15)}s", flush=True)
                        time.sleep(max(wait, 15))
                        continue
                    resp.raise_for_status()
                    return resp.content
                full = url
                if params:
                    full += "?" + urllib.parse.urlencode(params)
                req = urllib.request.Request(
                    full, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return r.read()
            except Exception as exc:  # noqa: BLE001 - retry any transient error
                last_err = exc
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"GET failed after retries: {url} ({last_err})")

    def get_json(self, url: str, params: dict) -> dict:
        return json.loads(self.get(url, params=params).decode("utf-8"))


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


# ---------------------------------------------------------------------------
# Commons search
# ---------------------------------------------------------------------------
def search_commons(http: Http, query: str, limit: int = 100) -> list[dict]:
    """One Commons full-text search restricted to the File namespace."""
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6,               # File:
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata|sha1",
        "iiurlwidth": MAX_WIDTH,
        "format": "json",
        "formatversion": 2,
        "maxlag": 5,
    }
    data = {}
    for attempt in range(4):
        data = http.get_json(API_URL, params)
        if "error" not in data:
            break
        # e.g. cirrussearch-too-busy-error: transient, back off and retry
        print(f"  ! Commons API busy ({data['error'].get('code')}), "
              f"retry {attempt + 1}/4", flush=True)
        time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(f"Commons search kept failing: {data.get('error')}")
    pages = data.get("query", {}).get("pages", [])
    return pages if isinstance(pages, list) else list(pages.values())


def candidate_ok(cls: str, cfg: dict, title: str, info: dict,
                 from_category: bool = False) -> bool:
    low = title.lower()
    if info.get("mime") not in ("image/jpeg", "image/png"):
        return False
    w, h = int(info.get("width", 0)), int(info.get("height", 0))
    if min(w, h) < MIN_DIMENSION:
        return False
    if max(w, h) / max(min(w, h), 1) > 3.2:      # extreme panorama/banner
        return False
    if not from_category:
        if not any(k in low for k in cfg["require"]):
            return False
        if "require_any" in cfg and not any(
                k in low for k in cfg["require_any"]):
            return False
    if any(k in low for k in GLOBAL_EXCLUDE):
        return False
    if any(k in low for k in cfg.get("exclude", [])):
        return False
    meta = info.get("extmetadata", {})
    licence = (meta.get("LicenseShortName", {}).get("value") or "").lower()
    if not licence or "noncommercial" in licence.replace(" ", "") \
            or "noderiv" in licence.replace(" ", "") \
            or not any(hint in licence for hint in ALLOWED_LICENCE_HINTS):
        return False
    return True


def rank_score(title: str, query_index: int) -> float:
    low = title.lower()
    score = 10.0 - query_index                      # earlier queries first
    score += 2.0 * sum(w in low for w in PRODUCT_WORDS)
    score -= 4.0 * sum(w in low for w in DEMOTE_WORDS)
    return score


def category_files(http: Http, category: str, limit: int = 500) -> list[dict]:
    """Files in a Commons category, with imageinfo, in one API call."""
    params = {
        "action": "query",
        "generator": "categorymembers",
        "gcmtitle": f"Category:{category}",
        "gcmtype": "file",
        "gcmlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata|sha1",
        "iiurlwidth": MAX_WIDTH,
        "format": "json",
        "formatversion": 2,
        "maxlag": 5,
    }
    for attempt in range(4):
        data = http.get_json(API_URL, params)
        if "error" not in data:
            pages = data.get("query", {}).get("pages", [])
            return pages if isinstance(pages, list) else list(pages.values())
        print(f"  ! Commons API error ({data['error'].get('code')}) for "
              f"Category:{category}, retry {attempt + 1}/4", flush=True)
        time.sleep(10 * (attempt + 1))
    return []


def _add_candidates(seen: dict, pages: list[dict], cls: str, cfg: dict,
                    base_score: float, from_category: bool) -> None:
    for page in pages:
        title = page.get("title", "")
        infos = page.get("imageinfo") or []
        if not infos or title in seen:
            continue
        info = infos[0]
        if not candidate_ok(cls, cfg, title, info, from_category):
            continue
        meta = info.get("extmetadata", {})
        seen[title] = {
            "title": title,
            "score": base_score + rank_score(title, 0),
            "width": int(info.get("width", 0)),
            "height": int(info.get("height", 0)),
            "orig_size": int(info.get("size", 0)),
            "has_thumb": bool(info.get("thumburl")),
            "sha1": info.get("sha1", ""),
            "download_url": (info.get("thumburl") or info.get("url", ""))
                            .split("?")[0],
            "source_page_url": info.get("descriptionurl", ""),
            "licence": strip_html(
                meta.get("LicenseShortName", {}).get("value", "")),
            "author": strip_html(meta.get("Artist", {}).get("value", "")),
        }


def collect_candidates(http: Http, cls: str, cfg: dict) -> list[dict]:
    seen: dict[str, dict] = {}
    # 1) Curated Commons categories (reliable; no search backend involved).
    for ci, category in enumerate(CATEGORIES.get(cls, [])):
        try:
            pages = category_files(http, category)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! category failed for {cls!r} {category!r}: {exc}")
            continue
        time.sleep(API_DELAY)
        _add_candidates(seen, pages, cls, cfg,
                        base_score=20.0 - 5 * ci, from_category=True)
    print(f"[{cls}] {len(seen)} candidates from categories", flush=True)
    # 2) Full-text search supplement, only if the class still looks short.
    #    The search backend often returns cirrussearch-too-busy-error;
    #    failures are logged and skipped rather than blocking the run.
    if len(seen) < 60:
        for qi, query in enumerate(cfg["queries"][:3]):
            if len(seen) >= 90:
                break
            try:
                pages = search_commons(http, query)
            except Exception as exc:  # noqa: BLE001
                print(f"  ! search skipped for {cls!r} query {query!r}: {exc}")
                continue
            time.sleep(API_DELAY)
            _add_candidates(seen, pages, cls, cfg,
                            base_score=10.0 - qi, from_category=False)
    return sorted(seen.values(), key=lambda c: -c["score"])


# ---------------------------------------------------------------------------
# Image handling: dHash, validation, normalisation
# ---------------------------------------------------------------------------
def dhash(img: Image.Image, hash_size: int = 8) -> int:
    """64-bit difference hash of a PIL image."""
    small = img.convert("L").resize((hash_size + 1, hash_size),
                                    Image.LANCZOS)
    px = list(small.getdata())
    bits = 0
    for row in range(hash_size):
        for col in range(hash_size):
            left = px[row * (hash_size + 1) + col]
            right = px[row * (hash_size + 1) + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def download_and_normalise(http: Http, cand: dict,
                           cache_dir: Path) -> dict | None:
    """Download (or reuse cache), validate, resize to <=800px, JPEG-encode."""
    if not cand.get("has_thumb") and cand.get("orig_size", 0) > 3_000_000:
        return None  # avoid multi-MB originals when no thumbnail exists
    cache_key = cand["sha1"] or hashlib.sha1(cand["title"].encode()).hexdigest()
    cache_file = cache_dir / f"{cache_key}.bin"
    if cache_file.exists() and cache_file.stat().st_size > 0:
        raw = cache_file.read_bytes()
    else:
        try:
            raw = http.get(cand["download_url"], timeout=45)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! download failed {cand['title']}: {exc}")
            return None
        time.sleep(DOWNLOAD_DELAY)
        cache_file.write_bytes(raw)
    if len(raw) < 5_000:                       # icons / placeholders
        return None
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception:  # noqa: BLE001 - corrupt file
        return None
    if min(img.size) < MIN_DIMENSION:
        return None
    img = img.convert("RGB")
    if img.width > MAX_WIDTH:
        img = img.resize((MAX_WIDTH, round(img.height * MAX_WIDTH / img.width)),
                         Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    jpeg = buf.getvalue()
    return {
        **cand,
        "jpeg_bytes": jpeg,
        "sha256": hashlib.sha256(jpeg).hexdigest(),
        "dhash": dhash(img),
        "saved_width": img.width,
        "saved_height": img.height,
    }


# ---------------------------------------------------------------------------
# Split: group near-duplicates (Hamming <= 5), shuffle groups with seed 42,
# assign whole groups to hit 70/15/15 as closely as possible.
# ---------------------------------------------------------------------------
def split_class(images: list[dict], rng: random.Random) -> dict[str, list[dict]]:
    n = len(images)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(n):
        for j in range(i + 1, n):
            if hamming(images[i]["dhash"], images[j]["dhash"]) <= 5:
                parent[find(i)] = find(j)
    groups: dict[int, list[dict]] = {}
    for i, img in enumerate(images):
        groups.setdefault(find(i), []).append(img)
    group_list = list(groups.values())
    rng.shuffle(group_list)

    targets = {"train": round(n * 0.70), "val": round(n * 0.15)}
    targets["test"] = n - targets["train"] - targets["val"]
    splits: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    for group in group_list:
        # Put the group in the split furthest below its target (train last
        # resort is fine because it has the largest target).
        choice = max(targets, key=lambda s: targets[s] - len(splits[s]))
        splits[choice].extend(group)
    return splits


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", type=int, default=TARGET_DEFAULT,
                    help="usable images to aim for per class (default 55)")
    ap.add_argument("--cache-dir", type=Path,
                    default=Path("/tmp/spiceai_commons_cache"),
                    help="download cache (speeds up re-runs)")
    args = ap.parse_args()
    args.cache_dir.mkdir(parents=True, exist_ok=True)

    http = Http()
    rng = random.Random(SEED)

    # Clean previous splits so a re-run rebuilds deterministically.
    for split in ("train", "val", "test"):
        shutil.rmtree(DATASET_DIR / split, ignore_errors=True)
    DATASET_DIR.mkdir(parents=True, exist_ok=True)

    manifest: dict = {
        "dataset": "SpiceAI spice image dataset",
        "source": "Wikimedia Commons (https://commons.wikimedia.org) via public API",
        "seed": SEED,
        "split_ratio": {"train": 0.70, "val": 0.15, "test": 0.15},
        "classes": {},
        "images": [],
    }

    for cls, cfg in CLASSES.items():
        print(f"[{cls}] searching Commons ...", flush=True)
        candidates = collect_candidates(http, cls, cfg)
        print(f"[{cls}] {len(candidates)} candidates after filtering",
              flush=True)

        kept: list[dict] = []
        seen_sha256: set[str] = set()
        for cand in candidates:
            if len(kept) >= args.target:
                break
            img = download_and_normalise(http, cand, args.cache_dir)
            if img is None:
                continue
            if img["sha256"] in seen_sha256:
                continue
            # Perceptual dedupe: drop near-identical images (Hamming <= 3).
            # Remaining near-duplicates (<= 5) are grouped in the split.
            if any(hamming(img["dhash"], k["dhash"]) <= 3 for k in kept):
                continue
            seen_sha256.add(img["sha256"])
            kept.append(img)
        print(f"[{cls}] kept {len(kept)} usable images", flush=True)

        splits = split_class(kept, rng)
        counts = {}
        for split, imgs in splits.items():
            out_dir = DATASET_DIR / split / cls
            out_dir.mkdir(parents=True, exist_ok=True)
            for idx, img in enumerate(imgs, start=1):
                fname = f"{cls}_{idx:04d}.jpg"
                (out_dir / fname).write_bytes(img["jpeg_bytes"])
                manifest["images"].append({
                    "path": f"{split}/{cls}/{fname}",
                    "class": cls,
                    "split": split,
                    "original_title": img["title"],
                    "source_page_url": img["source_page_url"],
                    "licence": img["licence"],
                    "author": img["author"],
                    "sha256": img["sha256"],
                    "dhash": f"{img['dhash']:016x}",
                    "width": img["saved_width"],
                    "height": img["saved_height"],
                })
            counts[split] = len(imgs)
        counts["total"] = len(kept)
        manifest["classes"][cls] = counts

    manifest["total_images"] = len(manifest["images"])
    (DATASET_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    write_readme(manifest)

    print("\n=== Summary ===")
    for cls, c in manifest["classes"].items():
        flag = "  <-- LOW (<20)" if c["total"] < 20 else \
               "  <-- below 30" if c["total"] < 30 else ""
        print(f"{cls:16s} train={c['train']:3d} val={c['val']:3d} "
              f"test={c['test']:3d} total={c['total']:3d}{flag}")
    print(f"TOTAL images: {manifest['total_images']}")
    return 0


def write_readme(manifest: dict) -> None:
    rows = "\n".join(
        f"| {cls} | {c['train']} | {c['val']} | {c['test']} | {c['total']} |"
        for cls, c in manifest["classes"].items())
    (DATASET_DIR / "README.md").write_text(f"""# SpiceAI Dataset

Real photographs of 20 spices, collected from
[Wikimedia Commons](https://commons.wikimedia.org) (curated Commons
categories, supplemented by Commons full-text search) with
`scripts/collect_dataset.py`. No synthetic or stock-preview images.

## Layout

```
dataset/
  train/<class>/<class>_0001.jpg ...
  val/<class>/...
  test/<class>/...
  manifest.json   # per-class counts + per-image source/licence/author
  README.md       # this file
```

Split is 70/15/15 (train/val/test), deterministic with seed 42.
Near-duplicate images (perceptual dHash Hamming distance <= 5) are kept
in the same split so near-identical photos cannot leak between train
and test. Exact duplicates (SHA-256) and near-identical images
(dHash Hamming <= 3) were removed. Images are JPEG, max 800 px wide.

## Counts

| class | train | val | test | total |
|---|---:|---:|---:|---:|
{rows}
| **all** | | | | **{manifest['total_images']}** |

## Source and licences

Every image comes from Wikimedia Commons, which hosts only freely
licensed media (CC0, CC BY, CC BY-SA, GFDL, public domain, etc.).
The exact licence, author and Commons source-page URL for each file
are recorded in `manifest.json` under `images[]`
(`licence`, `author`, `source_page_url`, `original_title`).

Attribution requirements of CC BY / CC BY-SA licences still apply if
you redistribute the images themselves: credit the author and licence
named in the manifest, and link back to the source page. Training a
model on the images does not remove those obligations for any images
you republish.

## Rebuild

```bash
python3 scripts/collect_dataset.py            # aim ~55 images/class
python3 scripts/collect_dataset.py --target 40
```

Needs Python 3 + Pillow (and `requests` if available; otherwise it
falls back to urllib). No API key or credentials are required. The
script is polite to the Commons API (descriptive User-Agent, small
delays, retries) and caches downloads in `/tmp/spiceai_commons_cache`
so re-runs are fast. A rebuild deletes and recreates
`dataset/train`, `dataset/val`, `dataset/test`, `manifest.json` and
this README. Note Commons content changes over time, so a later
rebuild may return a slightly different set of images.
""", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
