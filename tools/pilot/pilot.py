"""Pilot loop for iAAWG website pipeline (local test harness; data in output/_pilot, gitignored).

Usage (from repo root):
  venv/Scripts/python.exe tools/pilot/pilot.py <cycle> <brand> [--redeploy]

Setup and the other options: tools/pilot/README.md.

  --redeploy  reuse output/<brand> JSON + visuals (skip_generation), no LLM cost.

Each run: reset the pilot WordPress (DB snapshot + uploads to Recycle Bin),
run the pipeline, screenshot every page, run the gap checks, save everything
under output/_pilot/runs/<cycle>/<brand>/.
"""
import asyncio, contextlib, hashlib, io, json, os, re, shutil, subprocess, sys, time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PILOT_DIR = os.path.join(REPO, "output", "_pilot")

# --code <dir>: import a frozen copy of the code (git archive) instead of the working
# tree. The working directory stays the repo, so .env, output/ and the settings DB are
# the same as for a normal run.
CODE = REPO
if "--code" in sys.argv:
    CODE = os.path.abspath(sys.argv[sys.argv.index("--code") + 1])
os.chdir(REPO)
sys.path.insert(0, CODE)
if CODE != REPO:
    import db.settings_store as _ss
    from pathlib import Path as _P
    _ss.DB_PATH = _P(REPO) / "iaawg_settings.db"
WP_ROOT = os.environ.get("PILOT_WP_ROOT", r"C:\xampp\htdocs\pilot")
MYSQL = os.environ.get("PILOT_MYSQL", r"C:\xampp\mysql\bin\mysql.exe")
CREDS = json.load(open(os.path.join(PILOT_DIR, "wp.json")))

PILOTS = {
    "aryaka": {
        "url": "https://www.aryaka.com/",
        "products": [
            "https://www.aryaka.com/unified-sase-platform/",
            "https://www.aryaka.com/datasheet/secure-sdwan-solution/",
            "https://www.aryaka.com/datasheet/ngfw-swg-solution/",
        ],
        "real_browser": False,
    },
    "redis": {
        "url": "https://redis.io/",
        "products": [
            "https://redis.io/cloud/",
            "https://redis.io/software/",
            "https://redis.io/open-source/",
        ],
        "real_browser": False,
    },
    "splunk": {
        "url": "https://www.splunk.com/",
        "products": [
            "https://www.splunk.com/en_us/products/splunk-enterprise.html",
            "https://www.splunk.com/en_us/products/splunk-cloud-platform.html",
            "https://www.splunk.com/en_us/products/enterprise-security.html",
        ],
        "real_browser": True,
    },
}


def reset_wp():
    sql = open(os.path.join(PILOT_DIR, "snapshot.sql"), "rb").read()
    subprocess.run([MYSQL, "-u", "root", "-e", "DROP DATABASE IF EXISTS db_pilot; CREATE DATABASE db_pilot CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"], check=True)
    subprocess.run([MYSQL, "-u", "root", "db_pilot"], input=sql, check=True)
    uploads = os.path.join(WP_ROOT, "wp-content", "uploads")
    if os.path.isdir(uploads) and os.listdir(uploads):
        recycle_dir(uploads)
    os.makedirs(uploads, exist_ok=True)
    seed_base_media()


def seed_base_media():
    """
    Upload the files in output/_pilot/base-media/ to the fresh media library. Live sites
    are clones of a base site whose media library already holds some files (for example
    iLogo's promo banner Security-Audit_ilogo.jpg); this gives the pilot the same.
    """
    import httpx
    src = os.path.join(PILOT_DIR, "base-media")
    if not os.path.isdir(src):
        return
    auth = (CREDS["wp_username"], CREDS["wp_app_password"])
    for name in sorted(os.listdir(src)):
        mime = "image/png" if name.lower().endswith(".png") else "image/jpeg"
        r = httpx.post(CREDS["wp_url"] + "/wp-json/wp/v2/media", auth=auth, timeout=60,
                       content=open(os.path.join(src, name), "rb").read(),
                       headers={"Content-Disposition": f'attachment; filename="{name}"',
                                "Content-Type": mime})
        print(f"[PILOT] base media {name}: {r.status_code}")


def recycle_dir(path):
    ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
          f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory('{path}','OnlyErrorDialogs','SendToRecycleBin')")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


class Stamped(io.TextIOBase):
    """Prefix every line written to the log file with the seconds since the run started."""
    def __init__(self, stream):
        self.stream, self.t0, self.at_line_start = stream, time.time(), True
    def write(self, s):
        for part in s.splitlines(keepends=True):
            if self.at_line_start:
                self.stream.write(f"[+{time.time() - self.t0:4.0f}s] ")
            self.stream.write(part)
            self.at_line_start = part.endswith(("\n", "\r"))
        return len(s)
    def flush(self):
        self.stream.flush()


class Tee(io.TextIOBase):
    def __init__(self, *streams):
        self.streams = streams
    def write(self, s):
        for st in self.streams:
            st.write(s)
        return len(s)
    def flush(self):
        for st in self.streams:
            st.flush()


def run_pipeline_logged(brand, cfg, redeploy, log_path):
    from main import run_pipeline
    if "--no-home-extras" in sys.argv:
        # Cycle isolation: turn off the home product section and extra CTAs (cycle 2).
        import wordpress.elementor_builder as eb
        eb._home_products_sections = lambda *a, **k: []
        eb._add_hero_secondary_button = lambda *a, **k: False
        eb._add_cta_after_value_props = lambda *a, **k: False
    with open(log_path, "w", encoding="utf-8") as logf, contextlib.redirect_stdout(Tee(sys.__stdout__, Stamped(logf))):
        t0 = time.time()
        ok = asyncio.run(run_pipeline(
            brand, cfg["url"], skip_generation=redeploy, custom_creds=CREDS, skip_deploy=False,
            product_urls=cfg["products"], llm_provider="openai,groq", template_name="auto",
            product_mode="individual", real_browser=cfg["real_browser"],
        ))
        print(f"[PILOT] pipeline returned {ok!r} in {time.time() - t0:.0f}s")
    log = open(log_path, encoding="utf-8").read()
    p = sum(int(x) for x in re.findall(r"\[TOKEN_USAGE\] Prompt: (\d+)", log))
    c = sum(int(x) for x in re.findall(r"\[TOKEN_USAGE\] Prompt: \d+ \| Completion: (\d+)", log))
    return ok, p, c


def activate_ekit_templates():
    """
    The operator's manual step "activate header/footer in wp-admin", done through the
    same ElementsKit endpoint, so header and footer render in every cycle (no-op when
    the code under test already activates them).
    """
    import httpx
    auth = (CREDS["wp_username"], CREDS["wp_app_password"])
    base = CREDS["wp_url"].rstrip("/")
    posts = httpx.get(base + "/wp-json/wp/v2/elementskit_template",
                      params={"per_page": 100, "context": "edit"}, auth=auth, timeout=60).json()
    for p in posts:
        hf = (p.get("meta") or {}).get("_elementskit_template_type", "")
        if hf not in ("header", "footer"):
            continue
        r = httpx.get(f"{base}/wp-json/elementskit/v1/my-template/update/{p['id']}",
                      params={"title": p["title"]["raw"], "activation": "yes", "type": hf,
                              "condition_a": "entire_site", "condition_singular": "",
                              "condition_singular_id": ""}, auth=auth, timeout=60)
        print(f"[PILOT] activate {hf} {p['id']}: {r.status_code} {r.text[:80]}")


CHECK_JS = r"""
() => {
  const txt = document.body.innerText;
  const header = document.querySelector('.ekit-template-content-header, header');
  const icons = [...document.querySelectorAll('.elementor-icon')];
  const emptyIcons = icons.filter(i => !i.querySelector('svg, i, img') || (i.querySelector('i') && !getComputedStyle(i.querySelector('i'), '::before').content.replace(/["']|none/g, ''))).length;
  const imgs = [...document.querySelectorAll('main img, .elementor img, .ekit-template-content-header img, img')].map(i => i.currentSrc || i.src).filter(Boolean);
  return {
    text: txt,
    header_imgs: header ? header.querySelectorAll('img').length : 0,
    buttons: document.querySelectorAll('.elementor-button').length,
    icons: icons.length, empty_icons: emptyIcons,
    images: [...new Set(imgs)],
  };
}
"""


def snap_and_check(brand, out_dir):
    import httpx
    from playwright.sync_api import sync_playwright
    auth = (CREDS["wp_username"], CREDS["wp_app_password"])
    pages = httpx.get(CREDS["wp_url"] + "/wp-json/wp/v2/pages", params={"per_page": 100, "_fields": "id,slug,link,title"}, auth=auth, timeout=60).json()
    report = {"pages": {}}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1366, "height": 900})
        for p in sorted(pages, key=lambda x: x["id"]):
            slug = p["slug"]
            pg.goto(p["link"], wait_until="networkidle", timeout=90000)
            pg.add_style_tag(content=".elementor-invisible{visibility:visible!important;opacity:1!important}*{animation:none!important;transition:none!important}")
            pg.wait_for_timeout(800)
            # Lazy images (loading="lazy") load only near the viewport: scroll through
            # the page, then wait until every image has loaded, before the screenshot.
            pg.evaluate("""async () => {
                for (let y = 0; y < document.body.scrollHeight; y += 500) {
                    window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120));
                }
                window.scrollTo(0, 0);
            }""")
            with contextlib.suppress(Exception):
                pg.wait_for_function("[...document.images].every(i => i.complete)", timeout=15000)
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(out_dir, f"{slug}.png"), full_page=True)
            info = pg.evaluate(CHECK_JS)
            text = info.pop("text")
            # Sentences compared without case and end punctuation (a tagline with and
            # without a final period is the same text on two cards).
            sentences = [re.sub(r"\s+", " ", s).strip().lower().rstrip(".!? ")
                         for s in re.split(r"(?<=[.!?])\s+|\n", text)]
            sentences = [s for s in sentences if len(s) >= 30]
            dups = sorted({s for s in sentences if sentences.count(s) > 1})
            # Lowercase brand, also at a sentence end ("dari aryaka."), but not in a
            # domain or email ("aryaka.com", "aryaka@").
            lower_brand = len(re.findall(rf"(?<![/@.\w]){re.escape(brand.lower())}(?![\w@-]|\.\w)", text))
            # The same picture shown more than once on the page (different files too).
            digests = []
            for src in info["images"]:
                with contextlib.suppress(Exception):
                    digests.append(hashlib.md5(httpx.get(src, timeout=30).content).hexdigest())
            dup_images = len(digests) - len(set(digests))
            info.update(lower_brand=lower_brand, duplicate_sentences=dups, duplicate_images=dup_images)
            report["pages"][slug] = info
            with open(os.path.join(out_dir, f"{slug}.txt"), "w", encoding="utf-8") as f:
                f.write(text)
        b.close()
    return report


def main():
    cycle, brand = sys.argv[1], sys.argv[2]
    redeploy = "--redeploy" in sys.argv
    cfg = PILOTS[brand]
    out_dir = os.path.join(PILOT_DIR, "runs", cycle, brand)
    os.makedirs(out_dir, exist_ok=True)
    if "--from" in sys.argv:
        # Redeploy the saved output of an earlier cycle (implies --redeploy).
        src = os.path.join(PILOT_DIR, "runs", sys.argv[sys.argv.index("--from") + 1], brand, "output")
        if not os.path.isdir(src):
            sys.exit(f"[PILOT] no saved output at {src}")
        # Replace, not merge: files left by other cycles (product banners, brand.json)
        # would otherwise leak into this cycle's deploy.
        dst = os.path.join(REPO, "output", brand)
        if os.path.isdir(dst):
            recycle_dir(dst)
        shutil.copytree(src, dst)
        redeploy = True
        print(f"[PILOT] output/{brand} restored from {src}")
    print(f"[PILOT] reset WordPress for {cycle}/{brand}")
    reset_wp()
    ok, p, c = run_pipeline_logged(brand, cfg, redeploy, os.path.join(out_dir, "pipeline.log"))
    if not ok:
        print("[PILOT] pipeline stopped; no screenshots")
        sys.exit(1)
    if not redeploy:
        shutil.copytree(os.path.join(REPO, "output", brand), os.path.join(out_dir, "output"), dirs_exist_ok=True)
    if "--no-activate" not in sys.argv:
        activate_ekit_templates()
    report = snap_and_check(brand, out_dir)
    report.update(cycle=cycle, brand=brand, redeploy=redeploy, prompt_tokens=p, completion_tokens=c)
    json.dump(report, open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"[PILOT] tokens prompt={p} completion={c}")
    for slug, r in report["pages"].items():
        print(f"  {slug:40s} header_imgs={r['header_imgs']} buttons={r['buttons']} icons={r['icons']} empty_icons={r['empty_icons']} lower_brand={r['lower_brand']} dups={len(r['duplicate_sentences'])} images={len(r['images'])}")


if __name__ == "__main__":
    main()
