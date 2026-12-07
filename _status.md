# iAAWG status

Technical status of the generator: what changed, how it was measured, what is still open.

## Current state (2026-12-07)

The website pipeline was improved in a pilot loop to remove manual edits an operator made
on every generated site, and the OpenAI models were moved off models that are shut down
(`gpt-4.1-mini` on 2027-01-14, `gpt-image-1` already on 2026-10-23). Merged into `main` and
pushed 2026-12-07.

**Next step:** tell the operator (2026-12-08): `git pull` and restart. No WordPress plugin
update is needed.

## Live comparison (2026-12-07)

The Redis pilot (run c7) was compared section by section with the live Redis site (deployed
by iAAWG 2026-11-10; Beranda edited by hand until 11-12, Kontak and every product page on
11-11, Solusi and Produk never edited), then each pattern was checked on the 10 newest live
sites (redis, djienterprise, schneider, quest, omnissa, infosec, dassecurity, confluent,
keyence, aryaka). From outside the office network the sites answer scripts normally.

Every live site is a clone of one base WordPress (the same "Sample Page" from 2026-07-20
07:24:40 on all of them). Some things that look like hand edits come from that base:

- **Astra footer bar** ("Powered by Astra"): absent on every live page; set on the base, so
  not a generator issue. It still shows on the pilot, whose WordPress is a fresh install.
- **Contact form:** every live Kontak page uses CF7 form ID 6 from the base, which has
  Indonesian fields (Nama Lengkap, Email, No.Telepon, Subjek, Pesan). The generator picks the
  first form on the site, so this already works. This branch had added a step that created a
  "Hubungi Kami" form when the title was missing, but CF7's REST API saves only when the
  request carries `context=save` (checked in CF7 6.1.5 and 6.2.6), so that step never saved
  anything; it was reverted to the `main` code. The pilot snapshot's form 6 now has the same
  fields as the base.

Hand edits found on the live sites, and what happens with each:

| Edit on the live sites | Seen on | Status |
|---|---|---|
| Menu order Beranda, Produk, Solusi, Blog, Kontak (generator: Solusi before Produk) | 10 of 10 | Changed in cycle c8 |
| Brand logo in the footer instead of the "<Brand> Indonesia" text; white footer behind dark logos | 10 of 10 | Changed in cycle c9: with a logo the footer shows it on white (dark bottom bar kept); without one it stays navy with the brand name as text |
| iLogo promo slide `Security-Audit_ilogo.jpg` in the home slider (the file is already in each site's media library, inherited from the base) | 10 of 10 | Changed in cycle c10: the last slide when the file is in the media library; a fresh WordPress keeps the brand images |
| Slides shown whole ("blurfit": the image with a blurred copy filling the sides); the generator's template used "fill", which cropped the promo's text lines and Aryaka's wordmark | 10 of 10 | Changed in cycle c11 |
| Menu text 18 to 20 px (generator: 14 px) | 5 of 5 checked | Changed in cycle c13: 18 px |
| Industry pages (Financial Services, Retail, Telco, ...) as a dropdown under Solusi | 2 of 5 checked (Redis, Confluent) | Open: depends on which URLs the operator enters; not automated |
| An AI illustration on Home, made by the operator from the section text (file names `thumbnail_<section text>`) | 9 of 10 | Stays manual (2026-12-07): operators make it with Google Gemini or ask the graphic designer, so the website pipeline keeps no paid image generation |
| Logo drawn as "<Brand> Indonesia" by the operator | 10 of 10 | Not automatable; the operator uploads it at generate time (header and footer). Since cycle c12 a logo is never shown larger than its file (the scraped Redis logo is 85x27 px and looked blurred at 56 px); a logo under 44 px tall logs a hint to upload a bigger one |
| The brand site's current campaign banner as the first slide (Redis: "Your agents are about to get smarter") | Redis | Open: the Redis scrape found only a share card |

A fresh-eyes review of the c10 screenshots found the slider crop (fixed in c11), the
upscaled Redis logo (fixed in c12) and the menu text size (fixed in c13). Each cycle is a
redeploy of the c7 output on all three pilots; every automatic check stayed at 0.

**Screen test (2026-12-07).** One full run through the Web UI, filled in as an operator
would, for a brand outside the pilots (Confluent) into the pilot WordPress: progress bar to
100%, 204 s, US$0.0035, every page checked. The first run found three gaps, all fixed and
checked in a second Confluent run and in run c14 (full run of all three pilots, every check
0):

- Home showed one picture twice (slider slide 2 = the Confluent Platform product card):
  with only 5 brand images, a product's banner filled a slider slot. Product banners no
  longer fill a slot Home shows; that slot gets a stock photo.
- The header and footer logo was a dark box: confluent.io's header fades its background over
  0.3 s, and the logo screenshot caught it at 77% black. Transitions are turned off first
  now. Confluent's logo is white, so the header shows the brand name as text (the existing
  light-logo rule) unless the operator uploads a dark logo.
- One Unsplash download failed with an empty error (httpx's default 5 s timeout); the
  timeout is 30 s now and the log shows the error type.

c14 also gave the first prestige-template run (Splunk): Home is clean; its product pages
show the banner as the hero background, so the check counts one image there instead of two.
A third Confluent run with a logo uploaded in the form: the logo shows in the header and the
footer, every check 0. A near-black upload also makes the theme color near-black (#141414);
that is the existing rule for uploaded logos (`main` used an upload only for its color).

Where the pilot is already ahead of the live Redis site: brand name casing ("redis
Indonesia" and a "Redis Indoensia" typo on live), no repeated "Mengapa" intro, product
images on the product pages and catalog, the Produk Redis section on Home, brand colors
instead of iLogo green.

## What changed

The gap list came from comparing raw generator output with the live, hand-edited Aryaka
site (made by iAAWG on 2026-07-22, edited by hand until 2026-10-21).

| Area | Before | Now |
|---|---|---|
| Header/footer | Deployed but not active: the site showed the theme's default header until someone activated the templates in wp-admin | Activated by the pipeline through ElementsKit's own endpoint (needs a WordPress user with `manage_options`, i.e. an administrator; otherwise the log says to activate by hand) |
| Logo | Not on the site (an uploaded logo was only used for its color) | Uploaded logo, else the brand site's homepage logo, in the global header |
| Images | Pollinations AI banner (402 since 2026) or one Unsplash photo, often the same photo in several places; product pages without images | The brand site's own banners and product images; Unsplash only for empty slots, never the same photo twice in a run; no Pollinations |
| Produk catalog page | Name and tagline cards under a generic banner | Cards with each product's image |
| Brand color | Logo upload only, else iLogo green | Also from the brand site's logo |
| Brand name | Operator input as typed ("aryaka Indonesia") | The brand's own spelling from the site |
| Home | No product section, 2 buttons | "Produk <Brand> Indonesia" cards, "Lihat Produk" in the hero, a button after the value cards |
| Duplicate text | Closing sentence repeated as the "Mengapa" intro; prestige Solusi repeated its intro | Separate `why_intro`; no repeats; product prompts see the taglines already used |
| Icons | Elementor eicons render as empty circles on the public page | Mapped to Font Awesome |
| Menu, footer, slider (from the live comparison) | Solusi before Produk, 14 px menu text; footer with the brand name as text; slides cropped to the frame; no iLogo promo | Produk before Solusi, 18 px; the logo in a white footer, never upscaled; whole slides (blurfit) with iLogo's promo as the last slide when the site has it |
| Text model | `gpt-4.1-mini` | `gpt-6-luna` (a retired model still saved in Settings is replaced at run time) |
| AI featured image (blog) | `gpt-image-1` (shut down) | `gpt-image-2.5-flare` |

## How it was measured

A pilot loop (`tools/pilot/`, setup in its README; its data, with WordPress credentials and a
database snapshot, stays in the gitignored `output/_pilot/`): a local WordPress with the live plugin stack (Elementor, ElementsKit Lite, Smart
Slider 3, Contact Form 7, the iAAWG bridge plugins), reset from a database snapshot before
every run. Three pilots: Aryaka, Redis (one of the newest live sites) and Splunk (a brand
not built yet; its site blocks headless browsers, so it runs with the real-browser option).
One change per cycle, each with full-page screenshots of every page and an automatic check.
The baseline screenshots have their header/footer activated by the loop itself, standing in
for the operator's manual wp-admin step, so the pages can be compared.

Totals over all pages of each pilot site (baseline = `main` before this work; final = all
changes on `gpt-6-luna`, run c7; Splunk final is run c7 on a second laptop, set up fresh
from the README):

| Pilot | Run time | Tokens in / out | LLM cost | Header logo | Empty icons | Lowercase brand | Repeated sentences | Repeated images |
|---|---|---|---|---|---|---|---|---|
| Aryaka baseline | 259 s | 11,814 / 3,902 | US$0.0110 | no | 3 | 8 | 2 | 1 |
| Aryaka final | 226 s | 12,702 / 4,186 | US$0.0034 | yes | 0 | 0 | 0 | 0 |
| Redis baseline | 198 s | 8,764 / 3,581 | US$0.0092 | no | 0 | 1 | 2 | 0 |
| Redis final | 250 s | 9,076 / 3,912 | US$0.0029 | yes | 0 | 0 | 0 | 0 |
| Splunk baseline | 214 s | 12,895 / 3,744 | US$0.0111 | no | 13 | 3 | 4 | 1 |
| Splunk final | 659 s | 12,457 / 4,293 | US$0.0034 | yes | 0 | 0 | 0 | 0 |

- **Checks.** Per page: images in the header, empty icon widgets, the brand name in
  lowercase (also at a sentence end), sentences that appear twice (ignoring case and final
  punctuation), and the same picture shown twice (by file hash). Not checked automatically:
  whether an image fits the topic, text baked into images, and the mobile view; those were
  judged on the screenshots.
- **Cost.** LLM cost uses OpenAI's prices (developers.openai.com/api/docs/pricing, read
  2026-12-07): `gpt-4.1-mini` US$0.40 / 1.60 and `gpt-6-luna` US$0.10 / 0.50 per 1M input /
  output tokens. Text costs about 70% less per site.
- **Run time** depends on the brand site. Collecting images adds a scroll and up to 30 s of
  downloads per scraped page, so up to about 2.5 minutes for a homepage plus 3 product pages
  when the brand's CDN is slow; the same Splunk pages took 243 s to 867 s across runs.
- **Model.** In one run the main Aryaka product page on `gpt-6-luna` named none of the
  product's own terms (OnePASS, ANAP, MyAryaka) that `gpt-4.1-mini` used; the other product
  pages kept them. One sample, so it is a thing to watch, not a measured trend.

Blog Autopost, same Aryaka material, 3 articles:

| Model | Words per article | LLM calls | Time | Cost per article |
|---|---|---|---|---|
| `gpt-4.1-mini` | 676 / 982 / 1021 | 9 | 206 s | US$0.0136 |
| `gpt-6-luna` | 1090 / 1263 / 1115 | 6 | 83 s | US$0.0033 |

AI featured image (`gpt-image-2.5-flare`, 1536x1024, one call per quality): low US$0.005,
medium US$0.011, high US$0.042.

## Open items

- **Brand banners carry the brand's own English text and buttons** ("Learn More",
  "Download Datasheet"), which are not clickable, and a launch banner can be dated. The
  hand-edited live sites use the same official banners, so they were kept. Images are shown
  whole on pages and cards; the slider crops them to its own frame.
- **Few brand images on some sites.** Redis gave one usable image (a share card with only
  its logo, now the first slide); the other slots use stock photos.
- **Black or white logos give no color.** Splunk's logo is black, so the theme stays iLogo
  green unless the operator uploads a colored logo.
- **Button labels repeat on Home** (the same CTA text in the hero, after the value cards and
  at the end), and the product card buttons sit at different heights when taglines differ in
  length.
- **Blog length.** `gpt-6-luna` lands above `MAX_ARTICLE_WORDS` (1050) instead of below the
  850 floor; the soft cap only warns. Not changed.
- `visual/banner_gen.py` (Pollinations) is no longer called; it can be removed.

## Handoff 2026-12-07

- **Done:** everything in "What changed", merged into `main` and pushed 2026-12-07. The last fix (stock-photo keywords with the
  brand name found nothing on Unsplash, so every empty slot got the same default image;
  Redis: 9 slots) is checked in run c7: Redis repeated images 0.
- **Reproduced on a second laptop (2026-12-07):** pilot set up fresh from
  `tools/pilot/README.md`, then c0e-baseline and c7-final for all three pilots. Final: 0 on
  every check and the logo in the header on every pilot, US$0.0029 to 0.0034 per site.
  Baseline: the same gaps as in the table (no header logo; Aryaka 3 empty icons; 2 to 13
  lowercase brand names and 2 repeated sentences per pilot). The Splunk final row above is
  from this run.
- **Where things are:** the harness is in `tools/pilot/`. Its data (local WordPress,
  snapshot, run reports, before/after screenshots) exists only on the laptops where the
  one-time setup in `tools/pilot/README.md` was done (two so far); another laptop needs that
  setup, then a baseline run (`--code` on commit 870ddd6) and a final run to compare.
- **Next:**
  1. Done: the Splunk c7 row is filled and the before/after screenshots are rebuilt on the
     second laptop. The office laptop only needs to rebuild its own
     (`before_after.py c0e-baseline c7-final`) if the review happens there.
  2. Done 2026-12-07: live comparison (section "Live comparison"). Cycles from it, each a
     redeploy of the c7 output (`run_cycle.sh <cycle> --from c7-final`, no LLM calls):
     all done and checked: c8-menu (menu order; CF7 now takes form 6 directly), c9-footer-logo,
     c10-promo-slide, c11-blurfit, c12-logo-size, c13-nav-font. The Home illustration stays
     manual (Gemini or the graphic designer). Before/after sheets (baseline vs the last cycle)
     are in `output/_pilot/review/` on the second laptop. Then the screen test through the
     Web UI (section "Live comparison") and c14-images-logo (full run, its fixes).
  3. Done 2026-12-07: merged into `main` and pushed. Left: tell the operator (2026-12-08).
- **Open decisions:** none in the code. Whether to remove `visual/banner_gen.py`:
  recommended yes, in the same merge (decide by 2026-12-18).
- **To resume:** "Read _status.md, section Handoff 2026-12-07, and continue from Next."
