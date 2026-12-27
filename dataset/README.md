# SpiceAI Dataset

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
| turmeric | 35 | 8 | 7 | 50 |
| red_chilli | 35 | 8 | 7 | 50 |
| black_pepper | 35 | 8 | 7 | 50 |
| cumin | 35 | 8 | 7 | 50 |
| coriander | 35 | 8 | 7 | 50 |
| cardamom | 35 | 8 | 7 | 50 |
| cloves | 35 | 8 | 7 | 50 |
| cinnamon | 35 | 8 | 7 | 50 |
| mustard_seeds | 35 | 8 | 7 | 50 |
| fenugreek | 35 | 8 | 7 | 50 |
| fennel | 35 | 8 | 7 | 50 |
| ginger | 35 | 8 | 7 | 50 |
| garlic | 35 | 8 | 7 | 50 |
| star_anise | 35 | 8 | 7 | 50 |
| nutmeg | 35 | 8 | 7 | 50 |
| bay_leaf | 33 | 7 | 7 | 47 |
| saffron | 35 | 8 | 7 | 50 |
| poppy_seeds | 19 | 4 | 4 | 27 |
| sesame_seeds | 35 | 8 | 7 | 50 |
| dry_ginger | 12 | 3 | 3 | 18 |
| **all** | | | | **942** |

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
