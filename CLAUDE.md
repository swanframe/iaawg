# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

**iAAWG** (iLogo AI Auto Website Generator) — two-pipeline AI automation system for PT. iLogo Infralogy Indonesia:

1. **Website Generator** — scrapes a brand's public website → generates localized Indonesian content (Beranda/Solusi/Produk/Kontak) → deploys Elementor-compatible pages to WordPress via REST API.
2. **Blog Autopost Generator** — generates SEO articles (~900 words each, band 850-1000) in batches from brand material, with optional WordPress scheduled publishing.

Both pipelines share: LLM failover engine, WordPress REST client, SQLite settings DB, and image fetching utilities.

### Brand positioning (read before changing what a generated site shows)

Every site is "<Brand> Indonesia" on a `*.ilogoindonesia.com` subdomain, run by iLogo as the brand's partner and distributor (the footer says so). It should feel trustworthy and close to the brand, but it is not the brand's official site and must never pass for one. So the generator never uses the brand's own assets 1:1:

- **Logo:** never the brand's original logo. iLogo's graphic designer makes a "<Brand> Indonesia" logo (similar, not the same); the operator uploads it in the form, and without an upload the header and footer show the brand name as text. The brand's own logo is read only for the theme color.
- **Images:** never the brand's own images. Live sites use banners made in the brand's style by the graphic designer or with Gemini; an exact copy would duplicate the brand's site. The generator fills image slots with Unsplash stock photos as placeholders (`USE_BRAND_IMAGES = False` in `visual/brand_assets.py`).
- **Text:** written fresh in Indonesian by the LLM from the brand's material, not copied; CTA and naming rules in the prompts (brand as the subject, never "Kami" as the brand voice; "<Brand> Indonesia" in headlines and keywords). It may sound close to the brand, but never claims to be the brand's official country office or branch: the only official status stated is iLogo as "partner resmi" in the footer (checked 2026-12-07 on every generated page of four brands: no other "resmi", "official" or "perwakilan").

Source: the project's original deck, "Aplikasi AI Auto Website Generator untuk Subdomain iLogo Group": subdomain content used to be paraphrased by hand from the brand's official site; the tool must write original content ("tidak copy-paste dari referensi"), take the brand's dominant colors for visual consistency, generate banners rather than copy them, keep supporting images generic, and leave complex product visuals to a person by hand. The user restated it on 2026-12-07, after a branch had put the scraped logo and images on the sites.

## Running the App

**Web UI (recommended):**
```bash
# Windows — do NOT use --reload (Playwright incompatible with Windows auto-reload)
uvicorn web:app
```

Routes:
- `http://127.0.0.1:8000/` — Website Generator
- `http://127.0.0.1:8000/blog` — Blog Autopost Generator
- `http://127.0.0.1:8000/settings` — API key management (stored in `iaawg_settings.db`)
- `http://127.0.0.1:8000/profiles` — Profil Website: profil per-brand yang mengisi otomatis form Blog Autopost

**CLI (website pipeline only):**
```bash
python main.py --brand <brand> --url <homepage>
python main.py --brand zecurion --url zecurion.com --template prestige
python main.py --brand zecurion --skip-generation          # reuse cached JSON
python main.py --brand zecurion --url zecurion.com --skip-deploy  # local draft only
python main.py --brand zecurion --append-mode --product-urls "url1,url2"
```

**Install dependencies:**
```bash
pip install -r requirements.txt
playwright install chromium
```

## Architecture

### Configuration Priority

Settings resolve as: **SQLite DB** (`iaawg_settings.db`, via `/settings` UI) → **`.env`** → hardcoded default. Always use `get_setting("KEY")` from `config/settings.py` — never read `settings.KEY_NAME` directly — so DB overrides apply.

### LLM Failover Engine (`content/generator.py`)

`get_llm_provider(provider_name)` returns `OpenAIProvider` or `GroqProvider`. The website pipeline uses `_generate_with_json_retry()` in `main.py` which retries across providers on JSON parse failure. Blog pipeline uses `generate_with_failover()` in `content/blog_generator.py`. Both support the `"openai,groq"` chain string (comma-separated, ordered by priority).

- OpenAI: `gpt-6-luna`, sent as `max_completion_tokens=5500` with `reasoning_effort: "none"` and no `temperature` (newer OpenAI models refuse `max_tokens`; thinking would use up the token cap). `gpt-4*` models still get `temperature`/`max_tokens`. A shut-down model still saved in Settings (`gpt-4.1-mini`, shutdown 2027-01-14) is replaced at run time via `RETIRED_OPENAI_MODELS` in `config/settings.py`.
- Groq: fallback model, `max_tokens=5500`

### Pipeline Entrypoints

| File | Role |
|---|---|
| `main.py` | CLI entrypoint for website pipeline |
| `web.py` | FastAPI app; website form, startup, shared state |
| `web_blog_routes.py` | Blog routes registered via `register_blog_routes(app, ...)` |
| `content/generator.py` | LLM provider abstraction + failover |
| `content/blog_generator.py` | Blog orchestrator: material collection → topics → articles |
| `wordpress/elementor_builder.py` | Builds Elementor JSON for each page type |
| `wordpress/client.py` | WordPress REST API client (pages, posts, media, templates) |
| `wordpress/smartslider_deploy.py` | Imports `.ss3` slider bundle per brand |
| `wordpress/blog_deploy.py` | Deploys blog posts with scheduling (`status: future`) |
| `visual/preview_templates.py` | Local HTML preview (Tailwind-based, template-aware) |
| `db/settings_store.py` | SQLite-backed key/value store for API keys |
| `db/brand_profiles_store.py` | SQLite-backed per-brand website profiles (tabel `brand_profiles`, DB yang sama) |
| `db/blog_drafts_store.py` | File-based store for blog drafts (`output/<brand>/blog_drafts/<batch_id>/`) — review/publish flow |

### Output Structure

Generated content per brand: `output/<brand>/content/<page>.json` + images. The brand slug matches CLI `--brand` / Web UI field.

### WordPress Deploy Architecture

Pages carry 5 Elementor meta fields (`_elementor_data`, `_elementor_edit_mode`, `_elementor_template_type`, `_elementor_version`, `_elementor_page_settings`). Global header/footer deploy once as `elementskit_template` CPT — not embedded per-page. Smart Slider 3 hero imports via the custom PHP bridge plugin.

Four custom PHP plugins (in `wordpress-plugins/`): `iaawg-elementskit-rest-bridge.php`, `iaawg-smartslider-bridge.php`, `iaawg-elementor-css-regen.php` are required for full website deploy; `iaawg-yoast-rest-bridge.php` is an optional fallback for the blog pipeline (see Blog Deploy section). Blog Autopost works without any plugins using only native WordPress REST API.

**Live sites are clones of one base WordPress** (every subdomain has the same "Sample Page" from 2026-07-20 07:24:40). The base already hides Astra's "Powered by Astra" footer bar, has CF7 form ID 6 with Indonesian fields (`create_cf7_form()` uses the first existing form, so that one), and holds iLogo's promo banner `Security-Audit_ilogo.jpg` in its media library; `smartslider_deploy.fetch_promo_slide()` puts that banner in the last slider slot when it is there. A fresh WordPress (the pilot in `tools/pilot/`) has none of this unless seeded. CF7's REST API saves a form only when the request carries `context=save`; without it a POST is a dry run that answers 200 with `"id": null`.

**Footer:** with a logo (`logo_url`), `_footer_section()` shows it on a white footer (the logo is made for the white header, and some are dark); without one, the footer stays navy with "<Brand> Indonesia" as text. Header and footer never show a logo larger than its file (`logo_height`), so a small scraped logo stays sharp.

**Slider mode:** `assets/sliders/hero-template.ss3` stores `backgroundMode` "fill", which crops every slide to the frame; `build_customized_ss3()` rewrites it to "blurfit" (the whole image, blurred copy at the sides), as on every hand-edited live site. Edit the PHP-serialized `data` only with matching `s:N:` length prefixes.

**Blog page (posts archive):** On a full (non-append) deploy, `main.py::run_pipeline()` creates a plain WordPress page (title "Blog", slug `blog`, no Elementor content — `page_layout: default` so the theme still renders global header/footer) and calls `WordPressClient.set_blog_page(page_id)` to set it as `page_for_posts`. WordPress then renders that page as the standard latest-posts archive, listing whatever the Blog Autopost pipeline has published — no custom Elementor post-grid widget needed. The nav menu (Beranda, Produk, Solusi, Blog, Kontak: the order on every hand-edited live site) gets a "Blog" item (order 4, between Solusi and Kontak) in `WordPressClient.create_menu_items()`, added only if the Blog page was created successfully (`page_links["blog"]` non-empty) so a failed create never leaves a dead nav link. Skipped entirely in `append_mode`, same as the other one-time deploy steps (CF7, Smart Slider, static pages, header/footer).

**Blog Review & Publish flow:** `blog/generate` no longer deploys straight to WordPress — it only produces a draft batch persisted via `db/blog_drafts_store.py` (`output/<brand>/blog_drafts/<batch_id>/batch.json`). The operator reviews/edits articles (WYSIWYG) and optionally uploads a custom featured image per article at `/blog/review/{batch_id}`, then triggers the actual WordPress publish from `POST /blog/draft/{batch_id}/publish`, which calls `publish_reviewed_articles()` in `wordpress/blog_deploy.py`. Routes: `/blog/drafts` (list), `/blog/review/{batch_id}` (editor page), `/blog/draft/{batch_id}` (GET full draft JSON), `/blog/draft/{batch_id}/{article_id}` (POST field edits — allowed fields: `title`, `seo_title`, `slug`, `tags`, `meta_description`, `content`, `excerpt`), `/blog/draft/{batch_id}/{article_id}/image` (POST custom image upload). WP credentials are never persisted in the draft — re-entered by the operator at publish time. Publish can be partial (a subset of `article_ids`); each article's status flips to `"published"` individually in `batch.json`.

**Route registration order matters:** `/blog/draft/{batch_id}/publish` must be registered before `/blog/draft/{batch_id}/{article_id}` — Starlette matches paths by registration order, not specificity, so the reverse order would catch `.../publish` as `article_id="publish"`.

### Key Constraints

- `MAX_PRODUCTS` (default 5) caps how many product pages are generated per brand — adjustable via `/settings` UI.
- Blog batch capped at 15 articles. Budget ~3 LLM calls per article in practice (1 generate + up to `MAX_EXPAND_ATTEMPTS` expands), plus 1 topic call for the whole batch — see the length note below.
- Blog material is **split per source** before article generation (`split_material_sources()` in `content/blog_generator.py`). The topic pass sees the whole blob (all reference URLs); each article call receives only the shared material (homepage + manual paste) plus the single `=== REFERENSI (url) ===` block its topic is anchored to. Routing uses the topic's `source_url` field, falling back to least-used-source assignment when the LLM omits or invents it. Budgets: `SHARED_MATERIAL_CHARS` 4000 / `TOPIC_MATERIAL_CHARS` 6000 / `EXPAND_MATERIAL_CHARS` 3000, and `SHARED_ONLY_MATERIAL_CHARS` 8000 when no reference URL exists (so homepage-only or manual-only batches behave exactly as before).
- `ARTICLE_GENERATION_PROMPT` is ordered **invariant-first**: rules, shared material, and link candidates at the top; the per-article brief (`title`/`angle`/`summary`/`material_anchor`) and its specific source material at the very bottom. This keeps a ~4.5k-token prefix byte-identical across every article in a batch so provider prompt caching applies. Do not move per-article placeholders back up into the header — that silently defeats caching.
- Both pipelines cannot run concurrently — `website_is_running_getter` guard in blog routes.
- Scraper uses Playwright (Chromium headless); retries 3× with 500-char minimum content threshold. Optional per run: `real_browser` (Web UI checkbox "Pakai Browser Sungguhan", CLI `--real-browser`) launches a headed Chromium with its window offscreen and its own User-Agent, for sites that block every headless browser (splunk.com via Akamai: headless 403, headed 200, tested 2026-11-20). Off by default because it is slower and shows a browser in the taskbar. Website pipeline only; Blog Autopost does not use it yet.
- Blog generation requires at least 1 external (outbound) reference link (`external_links` form field) — enforced server-side in `/blog/generate`, used as mandatory outbound link per article. Each article must also carry ≥1 internal (inbound) link; `_has_internal_link` / `_has_external_link` flags are surfaced in `/blog/status`.
- Each generated article gets an automatic CTA box appended toward the Kontak page. The CTA is **not** stored permanently in `article["content"]`; it's appended at deploy/publish time in `blog_deploy.py` (`_build_cta_block`, using `article["cta_headline"]`/`cta_button_text`/`cta_url`) — keep this in mind if you fetch `content` from a draft and expect the CTA to be included.
- **Article length is controlled by block count, not word-count targets.** `gpt-4.1-mini` ignores per-section word counts in the prompt: raising them from 130 → 170 words made first-pass output *shorter* (710/806 → 695/760 words), and every constraint added to `ARTICLE_GENERATION_PROMPT` shrank it further (down to ~460 words). What the model does obey is structure count and explicit content obligations. So `TOPIC_GENERATION_PROMPT` emits an `outline` per topic (exactly 5 H2 headings, each with 2-3 concrete `isi` points and a `format` of `list`/`paragraf`), rendered by `_format_outline()` in `content/blog_generator.py` and passed to the article prompt as `{outline}`. Do not "fix" length by adding more rules or bigger numbers to the article prompt — that has been tried four times and consistently backfires.
- Two outline fields exist to kill fix-up passes, not for style: requiring the main keyword in ≥1 outline H2 removes the `SEO_FIX_PROMPT` call, and `format: "list"` on ≥2 sections removes the scannability problem. Both are satisfied by construction in the topic call (1 per batch) instead of costing 1 LLM call per article.
- `MIN_ARTICLE_WORDS` 850 / `MAX_ARTICLE_WORDS` 1050 bracket a ~900-word target. First pass reliably lands below the floor, so the expand pass in `generate_article()` runs on nearly every article by design — that is the cheapest route to 900 words on this model (~Rp 174/article; `gpt-4.1` would be 1 call but ~2× the cost). `MAX_ARTICLE_WORDS` only warns; it never truncates, since cutting HTML mid-article would break the structure.
- **The two notes above were measured on `gpt-4.1-mini`.** On `gpt-6-luna` (same Aryaka material, 3 articles, 2026-12-07): 1090 / 1263 / 1115 words on the first pass, so no expand pass ran (6 LLM calls for the batch vs 9), 83 s vs 206 s, US$0.0033 vs US$0.0136 per article; `gpt-4.1-mini` left one article at 676 words even after its expands. The new model lands above the soft `MAX_ARTICLE_WORDS` instead of below the floor.
- `main_keyword` doubles as the Yoast/AIOSEO focus keyphrase for every article in a batch — empty `main_keyword` skips SEO meta fields entirely rather than sending blank ones.

---

## Conventions and Patterns

### Elementor JSON Builder (`wordpress/elementor_builder.py`)

Every Elementor node is built from four low-level primitives:
- `_section(settings, columns)` → section node
- `_column(width_pct, elements)` → column node
- `_widget(wtype, settings)` → any widget
- `_id()` → `uuid4().hex[:8]` — every node must have a unique id

Higher-level helpers wrap `_widget`: `_heading()`, `_text()`, `_button()`, `_image()`, `_spacer()`, `_divider()`, `_icon_widget()`. Use these instead of calling `_widget` directly.

Color manipulation uses `_darken(hex, pct)` and `_lighten(hex, pct)` — used for generating tinted variants from `primary_color`.

Each public builder function (`build_home`, `build_solusi`, `build_product_page`, etc.) returns a `str` — the JSON-serialized Elementor data ready for the `_elementor_data` meta field.

**Adding a new page type:** implement `build_<page>(data, primary_color, ...) -> str` using the primitives above, then pass the result as `elementor_json` to `client.create_page()`.

### WordPress Client (`wordpress/client.py`)

- `WordPressClient.__init__` accepts `url/username/app_password` explicitly, or falls back to `settings.*` — the explicit path is used for multi-tenant deploys from Web UI.
- `create_page(elementor_json=...)` injects all 5 Elementor meta fields when the argument is provided; omit it for plain HTML pages.
- `_elementor_page_settings` must be `{"page_layout": "default"}` (not `"elementor_canvas"`) — `"default"` lets ElementsKit inject global header/footer.
- Token usage is emitted on stdout as `[TOKEN_USAGE] prompt_tokens: N | completion_tokens: N` — `web.py`'s `LogCaptureStream` parses this exact format to update the UI counters. Never change this format without updating the parser.

### Progress Bar Contract (`web.py` — `LogCaptureStream`)

The Web UI progress bar advances by scanning `print()` output for specific uppercase substrings. When adding new pipeline phases, emit progress-marker prints in this format to keep the bar accurate:

| Print contains | Progress |
|---|---|
| `"MEMPROSES HALAMAN: HOME"` | 10% |
| `"MEMPROSES HALAMAN: SOLUSI"` | 20% |
| `"MEMPROSES HALAMAN: CONTACT"` | 28% |
| `"MEMPROSES URL PRODUK"` | 32% |
| `"MEMPROSES VISUAL UNTUK HALAMAN: HOME"` | 40% |
| `"MENDEPLOY HALAMAN: HOME"` | 75% |
| `"SELURUH PIPELINE" + "BERHASIL SELESAI!"` | 100% |

**Success is the return value, not the log.** `run_pipeline()` returns `True` only at its two success points (Local Only and the end of the function); every bare `return` is a stop. `pipeline_wrapper` builds the local preview and sets 100% only when it gets `True`; otherwise the UI shows "Proses Dihentikan". A new success path must `return True`, and a new failure path just prints `[X] ...` and returns.

### Adding a New Web Route

Routes that belong to `web.py` (website pipeline): add directly to `web.py`.  
Routes for a new secondary pipeline: create a `web_<name>_routes.py` module with a `register_<name>_routes(app, ...)` function, then call it in `web.py` after `app = FastAPI(...)` and before `register_blog_routes`. Pass `website_is_running_getter=lambda: is_running` to prevent concurrent pipeline execution.

The header nav in all four pages (`/`, `/blog`, `/settings`, `/profiles`) must be kept in sync manually — it is hardcoded HTML in each page's `_FORM_HTML` / `_SETTINGS_HTML` / `_PROFILES_HTML` string or `index_page()`. When adding a new tab, update all four. (`/blog/drafts` and `/blog/review/{id}` use a plain back-link, not the nav.)

### LLM Prompt Conventions (`content/templates/prompts.py`)

- All prompts output **raw JSON only** — no markdown triple-backtick fences. The system instruction explicitly forbids them. Parser will fail if fences are present.
- Prompts use `{raw_data}`, `{brand_name}`, `{max_products}` as `str.format()` placeholders.
- `PRODUCT_CATALOG_PROMPT` deliberately omits `description/use_cases/why_choose/target_user` to save tokens — catalog cards only render `name/tagline/key_specs/key_features[:3]`.
- CTA copy rules: brand is the subject/solution — never `"Hubungi [Brand]"`, never `"Kami"` as the brand voice. These rules are in `SYSTEM_INSTRUCTION` and enforced by prompt wording in each `PAGE_PROMPTS` entry.

### Local Preview Engine (`visual/preview_templates.py`)

Template auto-selection (`select_template()`) scores the full content text pool against keyword lists for three templates (prestige/clarity/momentum). Tie-breaks: prestige > clarity > momentum. The function accepts `data` dict with keys matching the 4 static page slugs (`home`, `produk`, `solusi`, `contact`).

`generate_preview_html(brand, data, primary_color, max_products, template_name)` is called from `web.py:generate_local_preview_html()`. An empty `template_name` triggers auto-selection. The function writes a self-contained Tailwind HTML file to `output/<brand>/content/preview_lokal.html`.

### Profil Website (`db/brand_profiles_store.py`)

Dropdown "Pilih Website" di `/blog` dan "Website Tujuan" di panel publish halaman review mengambil datanya dari tabel `brand_profiles` — 1 baris per subdomain brand, berisi seluruh isian form Blog (brand_name, keyword, sumber materi, link eksternal) plus kredensial WordPress dan default `n_articles`/`llm_chain`/`include_featured_image`.

- **`wp_app_password` DISIMPAN** di tabel ini, berbeda dengan `db/blog_drafts_store.py` yang tidak boleh menyimpan kredensial apa pun ke `batch.json`. Alasannya: semua site yang dikelola adalah subdomain internal perusahaan sendiri (distributor multi-brand), dan `iaawg_settings.db` sudah di-gitignore sejak awal sehingga tidak pernah ikut repo. Folder draft bisa dipindah/di-share per batch, file .db tidak.
- Password tidak pernah ikut di `GET /api/profiles` — listing hanya membawa flag `has_wp_app_password`. Nilai aslinya diambil terpisah lewat `GET /api/profiles/{id}/credentials`, dipanggil hanya saat operator benar-benar memilih sebuah profil.
- Pada `update_profile()`, `wp_app_password` kosong berarti **"jangan diubah"**, bukan "hapus" — supaya form edit dan checkbox "Simpan sebagai profil" di form Blog bisa mengirim field password kosong tanpa menghapus yang tersimpan.
- `brand_name` unik case-insensitive (unique index `LOWER(brand_name)`), jadi "Zecurion" dan "zecurion" tidak jadi 2 profil. `upsert_by_brand()` dipakai checkbox "Simpan sebagai profil" — create kalau brand belum ada, update kalau sudah.
- **Urutan registrasi rute penting:** `POST /api/profiles/upsert` harus terdaftar sebelum `POST /api/profiles/{profile_id}` — gotcha yang sama seperti `/blog/draft/{batch_id}/publish`, kalau dibalik "upsert" ditangkap sebagai `profile_id` dan gagal konversi int (422).
- Profil bersifat per-laptop (DB tidak ikut repo). Pindah laptop = copy `iaawg_settings.db`. Tidak ada fitur export/import — sengaja, supaya kredensial tidak pernah keluar dalam bentuk file JSON.
- Memilih profil TIDAK mencentang "Simpan sebagai profil" secara otomatis, supaya perubahan yang cuma berlaku untuk satu batch (mis. keyword khusus) tidak tertulis balik ke profil.

### Blog Deploy (`wordpress/blog_deploy.py`)

- `upload_featured_image()` returns an attachment **ID** (int), not a URL — `create_page`/`upload_media` in `client.py` return URLs. The blog deploy module handles this distinction internally.
- `create_blog_post()` sets `status: "future"` only when `publish_date > datetime.now()`. Past or `None` dates publish immediately.
- `deploy_blog_batch()` (legacy direct-deploy path from `/blog/generate`) and `publish_reviewed_articles()` (used by the Review & Publish flow, see above) both call `ensure_category` once for the whole batch and `ensure_tags` per article. Both use a search-first, create-if-missing pattern with a `term_exists` 400-error fallback.
- `publish_reviewed_articles()` resolves a featured image from `article["featured_image"]`: `{"type": "stock", "url": ...}` downloads via HTTP same as the legacy path, `{"type": "custom", "filename": ...}` reads the file from `images_dir` (an operator upload from the review page, see `db/blog_drafts_store.py`). It returns `{"id": article_id, "wp": <create_blog_post result>}` per article (not index-based) so the caller can flip `"published"` status per-article, since publish can be partial.
- SEO meta: `create_blog_post()` sends `_yoast_wpseo_metadesc`/`_yoast_wpseo_focuskw`/`_yoast_wpseo_title` and an `aioseo_meta_data` object (`title`/`description`/`keyphrases.focus.keyphrase`) directly on the `wp/v2/posts` payload — modern Yoast/AIOSEO register these fields for REST natively (verified 2026-09), no plugin needed for either. `wordpress-plugins/iaawg-yoast-rest-bridge.php` exists only as an **optional fallback** for older Yoast installs that haven't registered the REST fields themselves; WordPress silently drops unknown meta keys, so this is safe to leave inactive.

### AI-Generated Featured Image (`visual/image_fetch.py::generate_ai_image`)

- Opt-in, per-article, triggered manually by the operator from the review page (`/blog/review/{batch_id}`) — never part of the default batch generation, since it's a real per-image cost (OpenAI `gpt-image-2.5-flare` via `AI_IMAGE_MODEL`, landscape 1536x1024 only; `gpt-image-1` was shut down 2026-10-23). `config/settings.py::calc_image_cost()`/`IMAGE_PRICE_USD` gives the USD/IDR estimate shown in the UI confirm dialog before the request fires; `GET /blog/image-cost` serves that table to the frontend. OpenAI prices this model per token only, so the table comes from one measured call per quality (2026-12-07).
- The operator sees and can edit the prompt (`.f-ai-prompt` textarea, pre-filled by `defaultAiPrompt()` in the review page JS) before clicking generate. The default prompt template explicitly forbids on-image text/lettering (`no text, no letters, no words, no typography`) — an earlier version passed the article title as literal text to render and `gpt-image-1` produced garbled misspelled text baked into the image; title/meta_description are now framed only as topic context, never as text to render.
- Reuses `OPENAI_API_KEY` from Settings — no separate API key needed. Generated bytes are saved to the same `images_dir` as manual uploads and set as `article["featured_image"] = {"type": "custom", "filename": ...}`, so `publish_reviewed_articles()` needs no special-casing — the existing custom-image path (including PNG mime-type detection) already handles it.
- Endpoint: `POST /blog/draft/{batch_id}/{article_id}/image/generate` (form fields `quality` low/medium/high, `prompt`) — registered in `web_blog_routes.py` alongside the existing manual-upload endpoint.

### Brand Assets, Home Extras and Header Activation (website pipeline)

These remove manual edits the operator made on every generated site (compared against a live, hand-edited site and a local pilot loop, 2026-12).

- **Brand assets (`visual/brand_assets.py`).** While the scraper has a page open, `collect_page_assets()` takes the logo (homepage only: `BaseScraper.collect_logo` is switched off before the product pages), the brand's own spelling (`og:site_name` / title → `display_brand_name()`), and up to 4 large content images per page (off: `USE_BRAND_IMAGES = False`, see Brand positioning; the page is then not scrolled and nothing is downloaded). The logo is used only for the theme color. An `<img>` logo is downloaded as its own file (SVG rendered on an empty page), because an element screenshot picks up sticky-header backgrounds and clipping; inline SVG falls back to the screenshot, taken before the page is scrolled and with the ancestors' backgrounds and transitions turned off (confluent.io's header fades its background over 0.3 s; the screenshot caught it at 77% black, and the logo became a dark box). Plain section backgrounds are rejected by `is_plain_image()` (gray stddev < 20 or almost no edges). Everything is best effort: a failure returns empty data and the old path runs.
- **Image slots (`main.py`, visual phase).** With `USE_BRAND_IMAGES` off (the default, see Brand positioning) every slot gets a stock photo and Home's hero column gets a third photo of its own (`hero_file` in `_make_visuals`), so it never repeats slide 1. With it on, brand images fill the slots in order of visibility (`slot_order`: home banner, home stock, solusi banner, produk banner, …); each product's first image is its own product banner and is used elsewhere only when the other images run out, and never in a slot Home shows (slider slides, the "Tentang" image), because Home's product cards already show it; such a slot gets a stock photo instead. `home_hero` may still take one: without it the hero column repeats slide 1 right below the slider. An image found on two or more product pages (a site-wide share card) is dropped from the product lists (`drop_site_wide_images`), so it never becomes every product's banner. With a slider, prestige/momentum home shows a separate `home_hero` image in the hero column instead of repeating slide 1, and banner/product images are shown whole at the template's fixed height (`_image(..., fit="contain")`) instead of the old `cover` crop, because brand images often carry text a crop would cut; the home product cards use 190 px, and their columns set `_inline_size` (the width Elementor applies; without it the cards size to their content). A slot without a brand image gets an Unsplash stock photo (keyword via LLM); a slot missing both its banner and its stock image gets two different photos, and `StockImageFetcher` never returns a photo twice in one run (similar keywords used to give the same top result on several slots); it compares photo IDs, because a photo's URL carries the query and a timestamp (`ixid`), so the same photo found by two keywords has two URLs. The Unsplash key in use is a demo key: 50 searches per hour (`X-Ratelimit-Limit`, seen 2026-12-07); a site needs about 8, and once the limit is hit every slot gets the same default image. The LLM keyword is cleaned first (brand name, "Indonesia" and version numbers removed: `gpt-6-luna` keeps them and Unsplash then finds nothing), and a search with no result is retried with the slot's generic keyword before the default image. Pollinations is no longer called: since 2026 it answers most requests with 402 (paid), and the ones that pass return unrelated pictures with a watermark (`visual/banner_gen.py` is unused). Each slot's file from an earlier run is deleted first, so an old image is never reused silently.
- **Logo and color (`output/<brand>/content/brand.json`).** Only the operator's upload (the designer's "<Brand> Indonesia" logo) is shown, in the header and the footer; without one, both show the brand name as text. The brand's own homepage logo is never shown (Brand positioning); when the color is still the default green, `brand_color_from_logo()` takes its main saturated color. `brand.json` keeps `logo_file`, `primary_color` and `display_name` for Skip Generation and Append Mode.
- **Display name.** `brand` stays the operator's input for folders, files and the email local part; `brand_display` goes into the prompts, `_brand_name` and the header/footer. `_brand_slug` carries the original for `_email_local()` in the builder.
- **Home extras (`build_home(products=..., produk_url=...)`).** All three templates get a "Produk <Brand> Indonesia" card section (product banner, tagline, "Pelajari Selengkapnya"), a second hero button "Lihat Produk", and a button after the "Mengapa <Brand> Indonesia?" cards. Home is deployed before the product pages, so their links are predicted (`/produk/<slug>/`, catalog: `/produk/<category-slug>/`); the deploy log warns when an actual link differs. Product banners are uploaded once (`_upload_visual` cache) and reused on the product pages.
- **No duplicate sentence.** The "Mengapa" intro is the home prompt's `why_intro`; `closing_statement` is used only in the closing CTA. Old JSON without `why_intro` simply has no intro line. The prestige Solusi page shows `intro` only in its hero (it was repeated in the band below). Products are generated one LLM call each, so `_with_used_taglines()` in `main.py` appends the taglines already used to the next product prompt; two products once got the same tagline on the Home and Produk cards.
- **Produk catalog page.** Its cards carry each product's own banner (`build_produk_index(product_images=...)`, same uploads as the Home cards); when any product has an image, the page's generic banner/stock images are left out (they were often the same stock photo twice).
- **Contact form.** `create_cf7_form()` uses a form titled "Hubungi Kami" or creates it (Indonesian labels, mail to `<brand>@ilogoindonesia.com`). CF7's own default form (English labels, mail to the WP admin) is used only when creating fails; before, it was always picked because CF7 installs it.
- **Icons.** Elementor's own eicon font is not loaded on the public page, so eicons rendered as empty circles. `_icon_widget()`/`_icon_list()` map every eicon name to Font Awesome (`_EICON_TO_FA`), which Elementor loads wherever it is used.
- **Header/footer activation.** ElementsKit Lite renders a template only when it has `elementskit_template_activation=yes`, `elementskit_template_type` and `elementskit_template_condition_a`, which `wp/v2` cannot set. `create_elementskit_template()` now calls ElementsKit's own endpoint `GET /wp-json/elementskit/v1/my-template/update/{id}` (the one its wp-admin modal uses; needs `manage_options`). Before this, every new site showed the theme's default header until someone activated the templates in wp-admin.

### Gotchas Not Obvious From README

1. **`sys.stdout` is replaced during pipeline runs.** `web.py` swaps `sys.stdout` with `LogCaptureStream` for the duration of `pipeline_wrapper`. Any `print()` call during this window goes to the log buffer, not the terminal. The original `sys.stdout` is restored in `finally`. Don't `import sys; sys.stdout.write(...)` inside pipeline code — use `print()`.

2. **`_elementor_page_settings` must be a Python dict, not a JSON string.** The httpx client will serialize it. Passing `json.dumps(...)` here would double-encode it.

3. **Append Mode skips local preview generation.** `web.py` checks `if not append_mode:` before calling `generate_local_preview_html()`. The preview file will be stale after an append — this is intentional.

4. **`WordPressClient` in `client.py` still reads `settings.*` directly** (not `get_setting()`) in its `__init__` fallback. The explicit constructor args take precedence in multi-tenant deploys, so this only matters for pure `.env` CLI usage.

5. **Blog routes are registered before the `StaticFiles` mount** in `web.py`. If you add a route with a path prefix that collides with `"/output"`, the static mount wins.

6. **Catalog Mode is blocked in Append Mode** at the `/generate` endpoint validation level — server returns 400. The UI also forces Individual Mode when Append Mode is checked, but always enforce at the server.

7. **Blog drafts on disk never carry WordPress credentials.** `db/blog_drafts_store.py::batch.json` stores article content/status only — `wp_url`/`wp_username`/`wp_app_password` are re-submitted by the operator with every `POST /blog/draft/{batch_id}/publish` call, not persisted anywhere between generate and publish.

8. **CTA block is appended at deploy/publish time, not stored in `article["content"]`.** If you read a draft's `content` field directly (e.g. for a word count or a diff), it won't include the CTA box — it's added by `_build_cta_block()` in `blog_deploy.py` right before the WordPress API call.
