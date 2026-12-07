"""Side-by-side before/after screenshots per pilot page.

Usage (from repo root): venv/Scripts/python.exe tools/pilot/before_after.py <before_cycle> <after_cycle>
Writes output/_pilot/review/<brand>-<page>.png (before left, after right, each 683 px wide).
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

RUNS = os.path.join(os.path.dirname(__file__), "..", "..", "output", "_pilot", "runs")
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "output", "_pilot", "review")
os.makedirs(OUT, exist_ok=True)
before, after = sys.argv[1], sys.argv[2]
W = 683
font = ImageFont.truetype("arialbd.ttf", 26)


def load(cycle, brand, page):
    p = os.path.join(RUNS, cycle, brand, f"{page}.png")
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert("RGB")
    return im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)


for brand in ("aryaka", "redis", "splunk"):
    rep = json.load(open(os.path.join(RUNS, after, brand, "report.json"), encoding="utf-8"))
    prods = [k for k in rep["pages"] if k not in ("index", "solusi", "contact", "produk", "blog", "sample-page")]
    rep_b = json.load(open(os.path.join(RUNS, before, brand, "report.json"), encoding="utf-8"))
    prods_b = [k for k in rep_b["pages"] if k not in ("index", "solusi", "contact", "produk", "blog", "sample-page")]
    pairs = [("index", "index"), ("solusi", "solusi"), ("produk", "produk"), ("contact", "contact")]
    if prods and prods_b:
        pairs.append((prods_b[0], prods[0]))
    for pb, pa in pairs:
        a, b = load(before, brand, pb), load(after, brand, pa)
        if not a or not b:
            continue
        h = max(a.height, b.height) + 50
        sheet = Image.new("RGB", (W * 2 + 20, h), "white")
        d = ImageDraw.Draw(sheet)
        d.text((10, 10), f"BEFORE  {brand}/{pb}", fill="#B91C1C", font=font)
        d.text((W + 30, 10), f"AFTER  {brand}/{pa}", fill="#15803D", font=font)
        sheet.paste(a, (0, 50))
        sheet.paste(b, (W + 20, 50))
        name = "home" if pa == "index" else ("product" if pa not in ("solusi", "produk") else pa)
        sheet.save(os.path.join(OUT, f"{brand}-{name}.png"))
        print(os.path.join(OUT, f"{brand}-{name}.png"))
