# iAAWG status

Technical status of the generator: what changed, how it was measured, what is still open.

## Current state (2026-12-07)

The website pipeline was improved in a pilot loop to remove manual edits an operator made
on every generated site, and the OpenAI models were moved off models that are shut down
(`gpt-4.1-mini` on 2027-01-14, `gpt-image-1` already on 2026-10-23). Not pushed yet.

**Next step:** compare a pilot site with one of the newest live, hand-edited sites, section
by section, to find edits that are still needed (the live sites' anti-bot check blocked
automated visits on 2026-12-07; retry from 2026-12-08). Then review, push, and tell the
operator: `git pull` and restart. No WordPress plugin update is needed.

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
| Contact form | CF7's default form (English labels, mail to the WP admin), because CF7 installs it | The "Hubungi Kami" form (Indonesian labels, mail to `<brand>@ilogoindonesia.com`), created when missing |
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
changes on `gpt-6-luna`, run c7; Splunk final is from run c6, before the stock-photo
keyword fix, which only touches slots without a brand image):

| Pilot | Run time | Tokens in / out | LLM cost | Header logo | Empty icons | Lowercase brand | Repeated sentences | Repeated images |
|---|---|---|---|---|---|---|---|---|
| Aryaka baseline | 259 s | 11,814 / 3,902 | US$0.0110 | no | 3 | 8 | 2 | 1 |
| Aryaka final | 226 s | 12,702 / 4,186 | US$0.0034 | yes | 0 | 0 | 0 | 0 |
| Redis baseline | 198 s | 8,764 / 3,581 | US$0.0092 | no | 0 | 1 | 2 | 0 |
| Redis final | 250 s | 9,076 / 3,912 | US$0.0029 | yes | 0 | 0 | 0 | 0 |
| Splunk baseline | 214 s | 12,895 / 3,744 | US$0.0111 | no | 13 | 3 | 4 | 1 |
| Splunk final | 243 s | 12,674 / 4,130 | US$0.0033 | yes | 0 | 0 | 0 | 0 |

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
- **Theme footer bar.** Astra's own "Copyright … Powered by Astra" bar shows above the
  ElementsKit footer, before and after. To check on a live site whether it is removed by hand.
- **Button labels repeat on Home** (the same CTA text in the hero, after the value cards and
  at the end), and the product card buttons sit at different heights when taglines differ in
  length.
- **Blog length.** `gpt-6-luna` lands above `MAX_ARTICLE_WORDS` (1050) instead of below the
  850 floor; the soft cap only warns. Not changed.
- `visual/banner_gen.py` (Pollinations) is no longer called; it can be removed.

## Handoff 2026-12-07

- **Done:** everything in "What changed", on branch `website-pilot-improvements` (not merged
  into `main`, so the operator's `git pull` does not get it yet). The last fix (stock-photo keywords with the
  brand name found nothing on Unsplash, so every empty slot got the same default image;
  Redis: 9 slots) is checked in run c7: Redis repeated images 0.
- **Where things are:** the harness is in `tools/pilot/`. Its data (local WordPress,
  snapshot, run reports, before/after screenshots) exists only on the office laptop; another
  laptop needs the one-time setup in `tools/pilot/README.md`, then a baseline run
  (`--code` on commit 870ddd6) and a final run to compare.
- **Next:**
  1. Office laptop: read the Splunk c7 result if it finished, update its table row, rebuild
     the before/after screenshots (`before_after.py c0e-baseline c7-final`). Another laptop: set up the
     pilot (`tools/pilot/README.md`), run the baseline and a final run, then the same.
  2. From 2026-12-08: compare a pilot site with one of the newest live, hand-edited sites
     (see "Next step" above).
  3. Review, merge into `main`, push, and tell the operator.
- **Open decisions:** none in the code. Whether to remove `visual/banner_gen.py`:
  recommended yes, in the same merge (decide by 2026-12-18).
- **To resume:** "Read _status.md, section Handoff 2026-12-07, and continue from Next."
