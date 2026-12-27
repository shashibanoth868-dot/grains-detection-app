"""Regenerate the SPICES_FALLBACK array inside script.js from spice_data.py.

Run after editing spice_data.py:  python tools/build_fallback.py
This keeps the offline/GitHub-Pages copy in sync with the backend database.
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from spice_data import SPICES  # noqa: E402

path = os.path.join(BASE, "script.js")
with open(path, encoding="utf-8") as fh:
    js = fh.read()

payload = json.dumps(SPICES, ensure_ascii=False)
new = re.sub(
    r"/\* SPICES_FALLBACK_START \*/.*?/\* SPICES_FALLBACK_END \*/",
    "/* SPICES_FALLBACK_START */\nconst SPICES_FALLBACK = " + payload +
    ";\n/* SPICES_FALLBACK_END */",
    js, flags=re.S)
if new == js:
    raise SystemExit("SPICES_FALLBACK markers not found in script.js")
with open(path, "w", encoding="utf-8") as fh:
    fh.write(new)
print(f"Injected {len(SPICES)} spices into script.js")
