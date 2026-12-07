"""Table of every cycle: run time, tokens, LLM cost, and the gap checks summed over pages.

Usage (from repo root): venv/Scripts/python.exe tools/pilot/summary.py cycle [cycle ...]
"""
import json, os, re, sys

RUNS = os.path.join(os.path.dirname(__file__), "..", "..", "output", "_pilot", "runs")
PRICE = {"gpt-4.1-mini": (0.40, 1.60), "gpt-6-luna": (0.10, 0.50)}  # US$ per 1M in/out
SKIP = {"sample-page", "blog"}

print(f"{'cycle':14} {'brand':7} {'sec':>4} {'prompt':>6} {'compl':>6} {'US$':>7} "
      f"{'hdrlogo':>7} {'btn_home':>8} {'empty_ic':>8} {'lower':>5} {'dups':>4} {'dupimg':>6} {'prod_img':>8} {'model':>12}")
for cycle in sys.argv[1:]:
    for brand in ("aryaka", "redis", "splunk"):
        rp = os.path.join(RUNS, cycle, brand, "report.json")
        if not os.path.exists(rp):
            continue
        r = json.load(open(rp, encoding="utf-8"))
        log = open(os.path.join(RUNS, cycle, brand, "pipeline.log"), encoding="utf-8").read()
        sec = re.search(r"pipeline returned \w+ in (\d+)s", log)
        model = "gpt-6-luna" if "memakai 'gpt-6-luna'" in log or cycle.startswith("c4") else "gpt-4.1-mini"
        pin, pout = PRICE[model]
        usd = r["prompt_tokens"] * pin / 1e6 + r["completion_tokens"] * pout / 1e6
        pages = {k: v for k, v in r["pages"].items() if k not in SKIP}
        tot = lambda key: sum(len(v[key]) if isinstance(v[key], list) else v[key] for v in pages.values())
        prod = [v for k, v in pages.items() if k not in ("index", "solusi", "contact", "produk")]
        print(f"{cycle:14} {brand:7} {sec.group(1) if sec else '?':>4} {r['prompt_tokens']:>6} {r['completion_tokens']:>6} "
              f"{usd:>7.4f} {min(v['header_imgs'] for v in pages.values()):>7} {pages['index']['buttons']:>8} "
              f"{tot('empty_icons'):>8} {tot('lower_brand'):>5} {tot('duplicate_sentences'):>4} "
              f"{sum(v.get('duplicate_images', 0) for v in pages.values()):>6} "
              f"{min((len(v['images']) for v in prod), default=0):>8} {model if r['prompt_tokens'] else '-':>12}")
