"""
Brand assets taken from the brand's own website while the scraper has the page open:
logo, display name (the brand's own spelling), and large content images.

Why: generated sites used AI banners (garbled text) and unrelated stock photos, and
had no logo, so the operator replaced them by hand on every new subdomain. The brand's
own site already has the logo and official product images.

Everything here is best effort: any failure returns empty data and the pipeline falls
back to the old behavior (Pollinations banner + Unsplash stock photo, brand name text).
"""

import base64
import time
import colorsys
import io
import re

from PIL import Image, ImageFilter, ImageStat

# Marks the logo element with data-iaawg-logo and returns page metadata plus image
# candidates. Images inside header/nav/footer, cookie banners and anything that
# looks like a logo, icon or customer badge are skipped.
_ASSETS_JS = r"""
() => {
  const abs = u => { try { return new URL(u, location.href).href } catch (e) { return '' } };
  const meta = n => (document.querySelector(`meta[property="${n}"],meta[name="${n}"]`) || {}).content || '';
  const BAD = /logo|icon|avatar|badge|flag|sprite|emoji|favicon|payment|award|partner|customer|client|testimonial|headshot|author|team|people|portrait|gartner|forrester|g2|qr/i;
  const CHROME = 'header,nav,footer,[class*="header" i],[class*="footer" i],[class*="navbar" i],[class*="cookie" i],[id*="cookie" i],[class*="consent" i],[class*="modal" i],[role="dialog"]';

  // ── Logo: best scored visible candidate near the top of the page ──────────
  let best = null, bestScore = 0;
  const cands = document.querySelectorAll(
    'header img, header svg, nav img, nav svg, a[href] > img, a[href] > svg, ' +
    'img[class*="logo" i], img[alt*="logo" i], img[src*="logo" i], [class*="logo" i] img, ' +
    '[class*="logo" i] svg, [id*="logo" i] img, [id*="logo" i] svg, svg[class*="logo" i]');
  for (const el of cands) {
    const r = el.getBoundingClientRect();
    if (r.width < 40 || r.height < 12 || r.width > 520 || r.height > 170) continue;
    if (r.top + window.scrollY > 220 || r.left > window.innerWidth * 0.6) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) continue;
    const link = el.closest('a[href]');
    const attrs = [el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className,
                   el.id, el.getAttribute('alt'), el.getAttribute('src'), el.getAttribute('aria-label'),
                   link && link.className, link && link.getAttribute('aria-label')].join(' ');
    let s = 1;
    if (/logo/i.test(attrs) || el.closest('[class*="logo" i],[id*="logo" i]')) s += 3;
    if (el.closest('header,nav,[class*="header" i]')) s += 2;
    if (link) {
      const href = abs(link.getAttribute('href'));
      try { if (new URL(href).pathname.replace(/\/(en|en_us|en-us|us)?\/?$/i, '/') === '/') s += 2; } catch (e) {}
    }
    if (r.left < window.innerWidth / 3) s += 1;
    if (s > bestScore) { best = el; bestScore = s; }
  }
  let logoSrc = '';
  if (best && bestScore >= 4) {
    best.setAttribute('data-iaawg-logo', '1');
    if (best.tagName === 'IMG') logoSrc = abs(best.currentSrc || best.src);
  }

  // ── Content images (natural size, not chrome, landscape) ──────────────────
  const out = [], seen = new Set();
  const push = (src, w, h, kind) => {
    src = abs(src);
    if (!src || src.startsWith('data:') || seen.has(src)) return;
    seen.add(src); out.push({ src, w, h, kind });
  };
  const og = meta('og:image') || meta('twitter:image');
  if (og && !BAD.test(og)) push(og, 0, 0, 'og');
  for (const img of document.querySelectorAll('img')) {
    const src = img.currentSrc || img.src;
    if (!src) continue;
    const w = img.naturalWidth, h = img.naturalHeight;
    if (w < 700 || h < 300) continue;
    const ratio = w / h;
    if (ratio < 1.2 || ratio > 3.6) continue;
    if (BAD.test(src + ' ' + (img.alt || '') + ' ' + img.className)) continue;
    if (img.closest(CHROME)) continue;
    push(src, w, h, 'img');
  }
  for (const el of document.querySelectorAll('section, div')) {
    const r = el.getBoundingClientRect();
    if (r.width < 800 || r.height < 280) continue;
    const m = (getComputedStyle(el).backgroundImage || '').match(/url\(["']?(.*?)["']?\)/);
    if (!m || BAD.test(m[1]) || el.closest(CHROME)) continue;
    push(m[1], Math.round(r.width), Math.round(r.height), 'bg');
  }
  return {
    site_name: meta('og:site_name'),
    title: document.title || '',
    has_logo: !!(best && bestScore >= 4),
    logo_src: logoSrc,
    images: out.slice(0, 12),
  };
}
"""

# Clears the backgrounds around the marked logo so its screenshot is transparent.
# Transitions go first: confluent.io's header fades its background over 0.3 s, so the
# screenshot caught it at 77% black and the logo became a dark box on our white header.
_CLEAR_LOGO_BG_JS = r"""
() => {
  const el = document.querySelector('[data-iaawg-logo="1"]');
  if (!el) return false;
  for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
    n.style.setProperty('transition', 'none', 'important');
    n.style.setProperty('background', 'transparent', 'important');
    n.style.setProperty('box-shadow', 'none', 'important');
  }
  return true;
}
"""

# Off on purpose (2026-12-07). The live sites never show the brand's own images 1:1: their
# banners are made in the brand's style by iLogo's graphic designer or with Gemini. An exact
# copy duplicates the brand's site and makes the subdomain look like the brand's own (see
# "Brand positioning" in CLAUDE.md). With it off, every image slot gets an Unsplash stock
# photo as a placeholder and the page scroll and downloads are skipped. Turn it on only
# with an explicit decision.
USE_BRAND_IMAGES = False

MAX_IMAGES_PER_PAGE = 4
IMAGE_BUDGET_SECONDS = 30


async def _scroll_through(page):
    """Scroll down and back up so lazy-loaded images get their real source."""
    try:
        await page.evaluate("""async () => {
            const step = Math.max(400, window.innerHeight * 0.8);
            for (let y = 0; y < Math.min(document.body.scrollHeight, 9000); y += step) {
                window.scrollTo(0, y); await new Promise(r => setTimeout(r, 150));
            }
            window.scrollTo(0, 0); await new Promise(r => setTimeout(r, 300));
        }""")
    except Exception:
        pass


async def _render_svg(context, svg: bytes) -> bytes:
    """Render an SVG file on an empty transparent page (120 px high) and return a PNG."""
    p = await context.new_page()
    try:
        data = base64.b64encode(svg).decode()
        await p.set_content(
            "<html><body style='margin:0;background:transparent'>"
            f"<img id='l' src='data:image/svg+xml;base64,{data}' "
            "style='height:120px;width:auto;display:block'></body></html>"
        )
        await p.wait_for_function("document.getElementById('l').complete", timeout=5000)
        return await p.locator("#l").screenshot(omit_background=True, timeout=8000)
    finally:
        await p.close()


async def _capture_logo(page, info) -> bytes:
    """
    The logo as a transparent PNG. An <img> logo is downloaded as its own file (an SVG
    is rendered on an empty page), so the header's own background, a sticky-header
    state or clipping cannot get into it. Inline SVG and other logos: a screenshot of
    the element with its backgrounds cleared.
    """
    src = info.get("logo_src") or ""
    if src and not src.startswith("data:"):
        try:
            resp = await page.context.request.get(src, timeout=15000, headers={"Referer": page.url})
            if resp.ok:
                body = await resp.body()
                ctype = (resp.headers.get("content-type") or "").lower()
                is_svg = ("svg" in ctype or src.lower().split("?")[0].endswith(".svg")
                          or body.lstrip()[:5] in (b"<?xml", b"<svg ", b"<svg>"))
                png = await _render_svg(page.context, body) if is_svg else body
                png = to_logo_png(png)
                if png and logo_has_content(png):
                    return png
        except Exception:
            pass
    try:
        await page.evaluate(_CLEAR_LOGO_BG_JS)
        shot = await page.locator('[data-iaawg-logo="1"]').first.screenshot(
            omit_background=True, timeout=8000
        )
        return to_logo_png(shot)
    except Exception as e:
        print(f"    [!] Logo brand tidak bisa diambil: {e}")
        return b""


async def collect_page_assets(page, logo: bool = True) -> dict:
    """
    Run inside an open Playwright page (after the scraper got its HTML).
    Returns {"site_name", "title", "logo_png", "images": [jpeg bytes, ...]}; logo=False
    skips the logo. Never raises.
    """
    assets = {"site_name": "", "title": "", "logo_png": b"", "images": []}
    try:
        # Logo first, before any scrolling: sticky headers change (shrink, dark
        # background) once the page has been scrolled.
        await page.wait_for_timeout(800)
        info = await page.evaluate(_ASSETS_JS)
        assets["site_name"] = (info.get("site_name") or "").strip()
        assets["title"] = (info.get("title") or "").strip()
        if logo and info.get("has_logo"):
            assets["logo_png"] = await _capture_logo(page, info)
        if not USE_BRAND_IMAGES:
            return assets

        # Then scroll so lazy-loaded images get their real source.
        await _scroll_through(page)
        info = await page.evaluate(_ASSETS_JS)

        # Time budget for the downloads: a slow CDN (or one that stalls bot traffic)
        # must not add minutes per page; missing images fall back to the old path.
        deadline = time.monotonic() + IMAGE_BUDGET_SECONDS
        for cand in info.get("images", []):
            if len(assets["images"]) >= MAX_IMAGES_PER_PAGE:
                break
            left_ms = int((deadline - time.monotonic()) * 1000)
            if left_ms < 1000:
                print("    [!] Batas waktu unduh gambar brand tercapai; sisa gambar dilewati.")
                break
            try:
                resp = await page.context.request.get(cand["src"], timeout=min(10000, left_ms),
                                                      headers={"Referer": page.url})
                if not resp.ok:
                    continue
                jpg = to_banner_jpeg(await resp.body())
                if jpg:
                    assets["images"].append(jpg)
            except Exception:
                continue
    except Exception as e:
        print(f"    [!] Gagal membaca aset brand dari halaman: {e}")
    return assets


def to_banner_jpeg(raw: bytes, min_w: int = 700, min_h: int = 300, max_w: int = 1600) -> bytes:
    """Validate a downloaded image and return it as a landscape JPEG, or b"" if unusable."""
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception:
        return b""
    w, h = img.size
    if w < min_w or h < min_h or not (1.2 <= w / h <= 3.6):
        return b""
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        img = bg
    else:
        img = img.convert("RGB")
    if is_plain_image(img):
        return b""
    if w > max_w:
        img = img.resize((max_w, round(h * max_w / w)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85, optimize=True)
    return buf.getvalue()


def is_plain_image(img) -> bool:
    """
    True for a section background without content (soft gradient, plain color with a
    faint streak): low contrast or almost no edges. Measured on the pilot sites
    (2026-12-07): such backgrounds had a gray stddev of about 10, every real banner,
    product photo or illustration 28 or more.
    """
    g = img.convert("L")
    g.thumbnail((256, 256))
    stddev = ImageStat.Stat(g).stddev[0]
    edges = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
    return stddev < 20 or edges < 3


def to_logo_png(raw: bytes, max_h: int = 200) -> bytes:
    """
    Any raster logo (PNG/JPG/WEBP/...) as PNG, trimmed to its visible pixels and at
    most max_h px high; b"" if unreadable (e.g. SVG).
    """
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception:
        return b""
    img = img.convert("RGBA")
    bbox = img.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if bbox:
        img = img.crop(bbox)
    if img.height > max_h:
        img = img.resize((round(img.width * max_h / img.height), max_h), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _ahash(jpeg: bytes) -> int:
    img = Image.open(io.BytesIO(jpeg)).convert("L").resize((8, 8))
    px = list(img.getdata())
    avg = sum(px) / len(px)
    return sum(1 << i for i, p in enumerate(px) if p > avg)


def dedupe_images(images: list) -> list:
    """Drop images that look the same (same picture in another size or crop)."""
    kept, hashes = [], []
    for jpg in images:
        try:
            h = _ahash(jpg)
        except Exception:
            continue
        if any(bin(h ^ o).count("1") <= 6 for o in hashes):
            continue
        kept.append(jpg)
        hashes.append(h)
    return kept


def drop_site_wide_images(per_page: list) -> list:
    """
    per_page: one image list per product page. Drops every image that also appears on
    another product page: that is a site-wide asset (social share card, header art),
    not the product's own picture, and as a product banner it would repeat on every
    product card.
    """
    def _hashes(imgs):
        out = []
        for jpg in imgs:
            try:
                out.append(_ahash(jpg))
            except Exception:
                out.append(None)
        return out

    hashes = [_hashes(imgs) for imgs in per_page]
    result = []
    for i, imgs in enumerate(per_page):
        keep = []
        for jpg, h in zip(imgs, hashes[i]):
            if h is None:
                continue
            shared = any(o is not None and bin(h ^ o).count("1") <= 6
                         for k, hs in enumerate(hashes) if k != i for o in hs)
            if not shared:
                keep.append(jpg)
        result.append(keep)
    return result


def logo_height(png: bytes) -> int:
    """Natural height of the logo in px (0 when unreadable), so it is never shown upscaled."""
    try:
        return Image.open(io.BytesIO(png)).height
    except Exception:
        return 0


def logo_has_content(png: bytes) -> bool:
    """
    False when the image is (almost) empty or a solid block. A transparent logo
    needs only some opaque pixels (one-color logos such as Redis count); a fully
    opaque one (JPG, screenshot) needs at least two colors, so it is not a block.
    """
    try:
        img = Image.open(io.BytesIO(png)).convert("RGBA").resize((96, 32))
    except Exception:
        return False
    data = list(img.getdata())
    px = [p for p in data if p[3] > 200]
    if len(px) < 30:
        return False
    if len(px) < len(data) * 0.97:
        return True
    return len({(r // 32, g // 32, b // 32) for r, g, b, a in px}) >= 2


def brand_color_from_logo(png: bytes) -> str:
    """
    The logo's main saturated color as #rrggbb, or "" for a black/gray/white logo.
    Gray text and the transparent background are ignored, unlike ColorThief's dominant
    color, which often returns the dark gray of a wordmark.
    """
    try:
        img = Image.open(io.BytesIO(png)).convert("RGBA")
    except Exception:
        return ""
    img.thumbnail((128, 128))
    buckets, opaque = {}, 0
    for r, g, b, a in img.getdata():
        if a < 200:
            continue
        opaque += 1
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.35 or v < 0.25:   # gray/white (low saturation) or near-black
            continue
        key = round(h * 24) % 24
        bucket = buckets.setdefault(key, [0, 0, 0, 0])
        bucket[0] += r; bucket[1] += g; bucket[2] += b; bucket[3] += 1
    if not buckets or not opaque:
        return ""
    r, g, b, n = max(buckets.values(), key=lambda x: x[3])
    if n < opaque * 0.03:
        return ""
    return "#{:02x}{:02x}{:02x}".format(r // n, g // n, b // n)


def display_brand_name(brand: str, site_name: str = "", title: str = "") -> str:
    """
    The brand as it should be written on the site.
    - Typed with capitals ("SonicWall", "eMudhra"): keep it.
    - Typed in lowercase ("aryaka"): take the brand's own spelling from og:site_name or
      the page title ("Aryaka", "Redis"), else capitalize each word.
    """
    brand = (brand or "").strip()
    if not brand or any(c.isupper() for c in brand):
        return brand
    key = re.sub(r"[^a-z0-9]", "", brand.lower())
    for source in (site_name, title):
        if not source:
            continue
        for word in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]*", source):
            if re.sub(r"[^a-z0-9]", "", word.lower()) == key and not word.islower():
                return word
    return " ".join(part.capitalize() for part in re.split(r"[-_\s]+", brand) if part)
