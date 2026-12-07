"""
wordpress/client.py  (iAAWG — Elementor-compatible version)
------------------------------------------------------------
Identical API to the original, with two additions:
  1. create_page() now accepts an optional `elementor_json` parameter.
     When provided, it injects the four Elementor meta fields so the page
     is immediately editable inside Elementor (Free or Pro).
  2. create_elementskit_template() deploys a global header or footer
     via ElementsKit Free (CPT: elementskit_template), applied site-wide.

No other behaviour changes — existing callers with no `elementor_json`
argument continue to work exactly as before (plain HTML fallback).
"""

import base64
import json
import httpx
from config.settings import settings


class WordPressClient:
    def __init__(self, url: str = None, username: str = None, app_password: str = None):
        """
        Inisialisasi klien WordPress.
        Menerima input dinamis dari parameter fungsi atau fallback ke file .env.
        """
        self.base_url    = (url or settings.WP_URL).rstrip('/')
        self.username    = username or settings.WP_USERNAME
        self.app_password = app_password or settings.WP_APPLICATION_PASSWORD

        if not self.base_url or not self.username or not self.app_password:
            raise ValueError(
                "Konfigurasi WordPress REST API (URL, Username, atau "
                "Application Password) belum lengkap!"
            )

        # Basic Auth token dari Application Password
        credential   = f"{self.username}:{self.app_password}"
        encoded_cred = base64.b64encode(credential.encode('utf-8')).decode('utf-8')

        self.headers = {
            "Authorization": f"Basic {encoded_cred}",
            "Content-Type": "application/json"
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Pages
    # ─────────────────────────────────────────────────────────────────────────

    async def create_page(
        self,
        title: str,
        content: str,
        status: str = "publish",
        slug: str = None,
        parent: int = 0,
        elementor_json: str = None          # ← NEW: Elementor JSON string
    ) -> dict:
        """
        Membuat halaman baru (Page) di WordPress menggunakan REST API v2.

        Jika `elementor_json` diberikan (string JSON dari elementor_builder),
        halaman akan disimpan dengan meta Elementor yang lengkap sehingga
        langsung dapat diedit di Elementor editor tanpa konfigurasi tambahan.

        Jika tidak diberikan, konten HTML biasa akan dikirim seperti sebelumnya
        (backward-compatible fallback).

        Parameter `parent` opsional untuk membuat child page.
        """
        url = f"{self.base_url}/wp-json/wp/v2/pages"

        payload = {
            "title":   title,
            "content": content,   # Plain HTML fallback (Elementor overrides this)
            "status":  status
        }
        if slug:
            payload["slug"] = slug
        if parent:
            payload["parent"] = parent

        # ── Inject Elementor meta when JSON is provided ───────────────────────
        if elementor_json:
            payload["meta"] = {
                # Core Elementor fields
                "_elementor_data":          elementor_json,   # must stay a string
                "_elementor_edit_mode":     "builder",
                "_elementor_template_type": "wp-page",
                "_elementor_version":       "3.21.0",
                # Page settings — must be a dict (object), NOT json.dumps()
                # CHANGED: "default" allows ElementsKit to inject its global
                # header/footer. "elementor_canvas" would bypass all hooks.
                "_elementor_page_settings": {
                    "hide_title":  "yes",
                    "page_layout": "default"
                }
            }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, json=payload, headers=self.headers)
                if response.status_code in [200, 201]:
                    result = response.json()
                    mode = "Elementor" if elementor_json else "HTML"
                    print(f"[WordPress] Berhasil deploy halaman ({mode}): '{title}'")
                    return result
                else:
                    print(
                        f"[WordPress Error] Gagal deploy '{title}': "
                        f"{response.status_code} - {response.text}"
                    )
                    return {}
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan saat mengakses REST API: {e}")
                return {}

    async def list_pages(self, per_page: int = 30) -> list[dict]:
        """
        Ambil daftar Page yang sudah publish (title + link) — dipakai Blog
        Autopost sebagai kandidat internal link (inbound), supaya AI hanya
        memilih dari URL yang benar-benar hidup di situs, bukan mengarang slug.

        Return list kosong kalau gagal — caller harus treat ini sebagai
        "kandidat internal link tidak tersedia", bukan fatal error.
        """
        url = f"{self.base_url}/wp-json/wp/v2/pages"
        params = {"per_page": per_page, "status": "publish", "_fields": "title,link"}

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.get(url, params=params, headers=self.headers)
                if response.status_code == 200:
                    return [
                        {"title": p.get("title", {}).get("rendered", ""), "link": p.get("link", "")}
                        for p in response.json()
                        if p.get("link")
                    ]
                print(
                    f"[WordPress Error] Gagal ambil daftar pages: "
                    f"{response.status_code} — {response.text[:300]}"
                )
                return []
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan list_pages: {e}")
                return []

    # ─────────────────────────────────────────────────────────────────────────
    # Reading Settings (Front Page)
    # ─────────────────────────────────────────────────────────────────────────

    async def set_reading_settings(self, page_id: int) -> bool:
        """
        Sets the WordPress front page to a static page instead of the
        blog archive (latest posts).

        Calls: POST /wp-json/wp/v2/settings
          show_on_front : "page"  → static page mode (not "posts")
          page_on_front : <id>    → the Page to use as the homepage

        Returns True on success, False otherwise.
        """
        url = f"{self.base_url}/wp-json/wp/v2/settings"
        payload = {
            "show_on_front": "page",
            "page_on_front": page_id,
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.post(url, json=payload, headers=self.headers)
                if response.status_code == 200:
                    print(f"[WordPress] ✓ Front page set to Page ID {page_id}")
                    return True
                else:
                    print(
                        f"[WordPress Error] Gagal set front page: "
                        f"{response.status_code} — {response.text[:300]}"
                    )
                    return False
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan set_reading_settings: {e}")
                return False

    async def set_blog_page(self, page_id: int) -> bool:
        """
        Sets the WordPress "Posts Page" (page_for_posts) — the classic blog
        archive/index that automatically lists the latest posts using the
        active theme's template. Independent from set_reading_settings()
        (which sets page_on_front for the homepage) — calling this does not
        touch show_on_front/page_on_front.

        Calls: POST /wp-json/wp/v2/settings
          page_for_posts : <id>  → the Page whose URL becomes the blog index

        Returns True on success, False otherwise.
        """
        url = f"{self.base_url}/wp-json/wp/v2/settings"
        payload = {"page_for_posts": page_id}

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.post(url, json=payload, headers=self.headers)
                if response.status_code == 200:
                    print(f"[WordPress] ✓ Blog page (page_for_posts) set to Page ID {page_id}")
                    return True
                else:
                    print(
                        f"[WordPress Error] Gagal set blog page: "
                        f"{response.status_code} — {response.text[:300]}"
                    )
                    return False
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan set_blog_page: {e}")
                return False

    # ─────────────────────────────────────────────────────────────────────────
    # Posts (blog — unchanged from original)
    # ─────────────────────────────────────────────────────────────────────────

    async def create_post(
        self,
        title: str,
        content: str,
        excerpt: str = "",
        status: str = "publish"
    ) -> dict:
        """Membuat artikel blog baru (Post) di WordPress untuk tipe data Blog."""
        url = f"{self.base_url}/wp-json/wp/v2/posts"
        payload = {
            "title":   title,
            "content": content,
            "excerpt": excerpt,
            "status":  status
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, json=payload, headers=self.headers)
                if response.status_code in [200, 201]:
                    print(f"[WordPress] Berhasil deploy postingan blog: '{title}'")
                    return response.json()
                else:
                    print(
                        f"[WordPress Error] Gagal deploy blog '{title}': "
                        f"{response.status_code} - {response.text}"
                    )
                    return {}
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan saat mengakses REST API: {e}")
                return {}

    async def list_posts(self, per_page: int = 30) -> list[dict]:
        """
        Ambil daftar Post yang sudah publish (title + link) — dipakai Blog
        Autopost supaya artikel baru bisa internal-link ke artikel lama yang
        benar-benar sudah tayang (bukan mengarang slug artikel yang belum ada).

        Return list kosong kalau gagal atau memang belum ada post sama sekali
        (batch pertama brand ini) — caller treat sebagai "tidak ada kandidat
        dari sisi post", bukan error.
        """
        url = f"{self.base_url}/wp-json/wp/v2/posts"
        params = {"per_page": per_page, "status": "publish", "_fields": "title,link"}

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.get(url, params=params, headers=self.headers)
                if response.status_code == 200:
                    return [
                        {"title": p.get("title", {}).get("rendered", ""), "link": p.get("link", "")}
                        for p in response.json()
                        if p.get("link")
                    ]
                print(
                    f"[WordPress Error] Gagal ambil daftar posts: "
                    f"{response.status_code} — {response.text[:300]}"
                )
                return []
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan list_posts: {e}")
                return []

    # ─────────────────────────────────────────────────────────────────────────
    # ElementsKit Global Header / Footer
    # ─────────────────────────────────────────────────────────────────────────

    async def create_elementskit_template(
        self,
        hf_type: str,           # "header"  or  "footer"
        title: str,
        elementor_json: str,
    ) -> dict:
        """
        Mendeploy header atau footer global via ElementsKit Free.

        ElementsKit menyimpan template H/F sebagai custom post type
        `elementskit_template`. Plugin membaca meta berikut untuk menentukan
        apa yang akan dirender dan di mana:

          _elementskit_template_type  →  "header" | "footer"
          _elementskit_conditions     →  JSON array kondisi tampil
          _elementor_data             →  Elementor section JSON (format
                                         sama dengan halaman biasa)
          _elementor_edit_mode        →  "builder"
          _elementor_template_type    →  "page"

        Kondisi "general" berarti template tampil di seluruh situs.

        Syarat: Plugin ElementsKit Elementor Addons (free) sudah terinstall
        dan aktif di WordPress target.
        """
        url = f"{self.base_url}/wp-json/wp/v2/elementskit_template"

        # Kondisi tampil: aktif di seluruh situs
        conditions = json.dumps([
            {"id": "general", "rule": "show", "isSelected": True}
        ])

        payload = {
            "title":  title,
            "status": "publish",
            "meta": {
                "_elementor_data":            elementor_json,
                "_elementor_edit_mode":       "builder",
                "_elementor_template_type":   "page",
                "_elementskit_template_type": hf_type,    # "header" atau "footer"
                "_elementskit_conditions":    conditions,
            },
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    url, json=payload, headers=self.headers
                )
                if response.status_code in [200, 201]:
                    result = response.json()
                    print(
                        f"[ElementsKit] ✓ Global {hf_type} berhasil dideploy: "
                        f"'{title}'  (ID: {result.get('id')})"
                    )
                    await self._activate_elementskit_template(client, result.get("id"), title, hf_type)
                    return result
                else:
                    print(
                        f"[ElementsKit Error] Gagal deploy {hf_type}: "
                        f"{response.status_code} — {response.text[:400]}"
                    )
                    return {}
            except Exception as exc:
                print(f"[ElementsKit Error] Kendala jaringan: {exc}")
                return {}

    async def _activate_elementskit_template(self, client, template_id, title: str, hf_type: str):
        """
        Aktifkan template untuk seluruh situs. ElementsKit Lite hanya merender
        header/footer yang punya meta elementskit_template_activation=yes,
        elementskit_template_type, dan elementskit_template_condition_a; meta itu
        tidak bisa diisi lewat wp/v2, jadi sebelumnya operator harus mengaktifkannya
        manual di wp-admin (ElementsKit → Header Footer). Endpoint ini yang dipakai
        modal wp-admin tersebut (butuh user dengan manage_options).
        """
        if not template_id:
            return
        try:
            r = await client.get(
                f"{self.base_url}/wp-json/elementskit/v1/my-template/update/{template_id}",
                params={"title": title, "activation": "yes", "type": hf_type,
                        "condition_a": "entire_site", "condition_singular": "",
                        "condition_singular_id": ""},
                headers=self.headers,
            )
            saved = False
            if r.status_code == 200:
                try:
                    saved = bool((r.json() or {}).get("saved"))
                except Exception:
                    saved = False
            if saved:
                print(f"[ElementsKit] ✓ {hf_type.capitalize()} diaktifkan untuk seluruh situs.")
            else:
                print(f"[ElementsKit] [!] Gagal mengaktifkan {hf_type} ({r.status_code}) — aktifkan manual: "
                      f"wp-admin → ElementsKit → Header Footer.")
        except Exception as exc:
            print(f"[ElementsKit] [!] Gagal mengaktifkan {hf_type}: {exc} — aktifkan manual di wp-admin.")

    # ─────────────────────────────────────────────────────────────────────────
    # Navigation Menus
    # ─────────────────────────────────────────────────────────────────────────

    async def create_nav_menu(self, name: str, slug: str) -> tuple:
        """
        Membuat WordPress Navigation Menu baru, atau menemukan yang sudah ada.

        Mengembalikan (menu_id, actual_slug). Jika menu dengan nama yang sama
        sudah ada (dari run sebelumnya), fungsi ini mengambil data menu yang
        ada dan mengembalikan slug-nya yang sebenarnya — sehingga pipeline
        dapat dijalankan berulang kali tanpa error.
        """
        url = f"{self.base_url}/wp-json/wp/v2/menus"
        payload = {"name": name, "slug": slug}

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, json=payload, headers=self.headers)

                if response.status_code in [200, 201]:
                    result      = response.json()
                    menu_id     = result.get("id", 0)
                    actual_slug = result.get("slug", slug)
                    print(f"[WordPress] Nav menu dibuat: '{name}' (ID: {menu_id}, slug: {actual_slug})")
                    return menu_id, actual_slug

                elif response.status_code == 400:
                    data = response.json()
                    if data.get("code") == "menu_exists":
                        # Menu sudah ada — ambil term_id dari respons error,
                        # lalu GET menu tersebut untuk mendapatkan slug yang sebenarnya
                        existing_id = (data.get("data") or {}).get("term_id", 0)
                        if existing_id:
                            get_resp = await client.get(
                                f"{self.base_url}/wp-json/wp/v2/menus/{existing_id}",
                                headers=self.headers,
                            )
                            if get_resp.status_code == 200:
                                existing    = get_resp.json()
                                actual_slug = existing.get("slug", slug)
                                print(
                                    f"[WordPress] Nav menu sudah ada, digunakan kembali: "
                                    f"'{name}' (ID: {existing_id}, slug: {actual_slug})"
                                )
                                return existing_id, actual_slug

                print(
                    f"[WordPress Error] Gagal membuat nav menu: "
                    f"{response.status_code} -- {response.text[:300]}"
                )
                return 0, ""

            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan saat membuat nav menu: {e}")
                return 0, ""

    async def _clear_menu_items(self, menu_id: int) -> None:
        """
        Menghapus semua item yang ada di dalam sebuah menu.
        Dipanggil sebelum create_menu_items() agar tidak menumpuk pada re-run.
        """
        list_url = f"{self.base_url}/wp-json/wp/v2/menu-items"
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.get(
                    list_url,
                    params={"menus": menu_id, "per_page": 100},
                    headers=self.headers,
                )
                if resp.status_code != 200:
                    return
                for item in resp.json():
                    item_id = item.get("id")
                    if item_id:
                        await client.delete(
                            f"{self.base_url}/wp-json/wp/v2/menu-items/{item_id}",
                            params={"force": True},
                            headers=self.headers,
                        )
                print(f"[WordPress] Item menu lama dihapus (menu ID: {menu_id})")
            except Exception as e:
                print(f"[WordPress] Gagal menghapus item menu lama: {e}")

    async def create_menu_items(
        self, menu_id: int, page_links: dict, product_links: list
    ) -> None:
        """
        Mengisi nav menu dengan URL canonical aktual dari respons WordPress.

        Parameter:
          menu_id       : ID menu dari create_nav_menu()
          page_links    : dict URL aktual per halaman, diambil dari field "link"
                          respons create_page() — bukan konstruksi slug manual.
                          Format: {"home": "http://...", "solusi": "http://...",
                                   "produk": "http://...", "contact": "http://..."}
          product_links : list dict {"name": ..., "link": ...} untuk setiap produk
        """
        # Hapus item lama sebelum mengisi ulang (aman untuk re-run)
        await self._clear_menu_items(menu_id)

        url = f"{self.base_url}/wp-json/wp/v2/menu-items"

        top_level = [
            {"title": "Beranda", "href": page_links.get("home",    ""), "order": 1},
            {"title": "Solusi",  "href": page_links.get("solusi",  ""), "order": 2},
            {"title": "Produk",  "href": page_links.get("produk",  ""), "order": 3},
        ]
        # Item "Blog" hanya ditambahkan bila halaman Blog berhasil dideploy
        # (page_links["blog"] terisi) — mencegah link menu yang mati.
        if page_links.get("blog"):
            top_level.append({"title": "Blog", "href": page_links["blog"], "order": 4})
        top_level.append(
            {"title": "Kontak", "href": page_links.get("contact", ""), "order": len(top_level) + 1}
        )

        produk_item_id = 0

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Top-level items
            for item in top_level:
                payload = {
                    "title":      item["title"],
                    "url":        item["href"],
                    "status":     "publish",
                    "menus":      menu_id,
                    "menu_order": item["order"],
                    "parent":     0,
                    "type":       "custom",
                    "type_label": "Custom Link",
                }
                try:
                    response = await client.post(url, json=payload, headers=self.headers)
                    if response.status_code in [200, 201]:
                        result = response.json()
                        if item["title"] == "Produk":
                            produk_item_id = result.get("id", 0)
                        print(f"[WordPress] Menu item: '{item['title']}' -> {item['href']}")
                    else:
                        print(
                            f"[WordPress Error] Gagal membuat menu item '{item['title']}': "
                            f"{response.status_code}"
                        )
                except Exception as e:
                    print(f"[WordPress Error] Kendala jaringan menu item: {e}")

            # Child product items (nested under Produk)
            if produk_item_id and product_links:
                for order, prod in enumerate(product_links, start=1):
                    payload = {
                        "title":      prod.get("name", f"Produk {order}"),
                        "url":        prod.get("link", ""),
                        "status":     "publish",
                        "menus":      menu_id,
                        "menu_order": order,
                        "parent":     produk_item_id,
                        "type":       "custom",
                        "type_label": "Custom Link",
                    }
                    try:
                        response = await client.post(url, json=payload, headers=self.headers)
                        if response.status_code in [200, 201]:
                            print(f"[WordPress]   L-- Child item: '{prod.get('name')}'")
                        else:
                            print(
                                f"[WordPress Error] Gagal membuat child item "
                                f"'{prod.get('name')}': {response.status_code}"
                            )
                    except Exception as e:
                        print(f"[WordPress Error] Kendala jaringan child item: {e}")

    async def get_menu_items(self, menu_id: int) -> list:
        """
        Mengambil seluruh item yang saat ini berada di dalam sebuah nav menu.

        Digunakan oleh Append Mode untuk:
          - menemukan ID item "Produk" (parent dropdown) yang sudah ada,
          - menghitung menu_order tertinggi agar item baru bisa di-append
            di posisi akhir tanpa menabrak urutan item lama.

        Return: list dict raw dari REST API (bisa kosong bila menu belum
        pernah diisi atau menu ID tidak valid).
        """
        url = f"{self.base_url}/wp-json/wp/v2/menu-items"
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.get(
                    url,
                    params={"menus": menu_id, "per_page": 100},
                    headers=self.headers,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data if isinstance(data, list) else []
                print(
                    f"[WordPress Warning] Gagal mengambil menu items "
                    f"(menu ID: {menu_id}): {resp.status_code}"
                )
                return []
            except Exception as e:
                print(f"[WordPress Warning] Kendala jaringan get_menu_items: {e}")
                return []

    async def append_product_menu_items(
        self,
        menu_id: int,
        product_links: list,
        parent_title: str = "Produk",
    ) -> int:
        """
        Menambahkan item produk baru ke nav menu yang SUDAH ADA, tanpa
        menghapus item lain — digunakan oleh Append Mode.

        Perbedaan dengan create_menu_items():
          - TIDAK memanggil _clear_menu_items(): item lama tetap utuh.
          - TIDAK membuat top-level "Beranda / Solusi / Produk / Kontak":
            item-item ini sudah ada dari deploy sebelumnya.
          - Hanya menambahkan child item baru di bawah item "Produk" existing.

        Alur:
          1. GET semua menu item → cari parent "Produk" (parent=0).
          2. Hitung menu_order tertinggi di antara child yang sudah ada
             agar item baru tidak menabrak urutan.
          3. POST setiap product_link sebagai child baru.

        Return: jumlah item yang berhasil ditambahkan.
        """
        if not product_links:
            print("[WordPress] Append menu: tidak ada produk baru untuk ditambahkan.")
            return 0

        existing_items = await self.get_menu_items(menu_id)
        if not existing_items:
            print(
                "[WordPress Warning] Menu kosong / tidak dapat dibaca. "
                "Append child produk dilewati — silakan cek nav menu di wp-admin."
            )
            return 0

        # Cari parent "Produk" (case-insensitive, parent=0)
        parent_norm = parent_title.strip().lower()
        parent_item_id = 0
        for it in existing_items:
            title_obj = it.get("title") or {}
            # WP REST menu-items mengembalikan title sebagai {"raw": "...", "rendered": "..."}
            if isinstance(title_obj, dict):
                title_str = (title_obj.get("rendered") or title_obj.get("raw") or "").strip()
            else:
                title_str = str(title_obj).strip()
            if title_str.lower() == parent_norm and int(it.get("parent", 0) or 0) == 0:
                parent_item_id = int(it.get("id") or 0)
                break

        if not parent_item_id:
            print(
                f"[WordPress Warning] Item menu induk '{parent_title}' tidak ditemukan. "
                "Item produk baru dilewati — silakan cek nav menu di wp-admin."
            )
            return 0

        # Existing menu_order tertinggi untuk child parent tersebut
        max_order = 0
        for it in existing_items:
            if int(it.get("parent", 0) or 0) == parent_item_id:
                try:
                    max_order = max(max_order, int(it.get("menu_order") or 0))
                except Exception:
                    pass

        # Existing child URL set — hindari duplikasi menu item bila operator
        # tidak sengaja input produk dengan URL menu yang sama
        existing_child_urls = set()
        for it in existing_items:
            if int(it.get("parent", 0) or 0) == parent_item_id:
                u = (it.get("url") or "").strip().rstrip("/").lower()
                if u:
                    existing_child_urls.add(u)

        added = 0
        skipped_dup = 0
        url = f"{self.base_url}/wp-json/wp/v2/menu-items"

        async with httpx.AsyncClient(timeout=30.0) as client:
            for prod in product_links:
                prod_url = (prod.get("link") or "").strip()
                prod_name = prod.get("name") or "Produk"
                if not prod_url:
                    continue

                norm = prod_url.rstrip("/").lower()
                if norm in existing_child_urls:
                    print(f"[WordPress]   L-- Item menu sudah ada, dilewati: '{prod_name}'")
                    skipped_dup += 1
                    continue

                max_order += 1
                payload = {
                    "title":      prod_name,
                    "url":        prod_url,
                    "status":     "publish",
                    "menus":      menu_id,
                    "menu_order": max_order,
                    "parent":     parent_item_id,
                    "type":       "custom",
                    "type_label": "Custom Link",
                }
                try:
                    resp = await client.post(url, json=payload, headers=self.headers)
                    if resp.status_code in [200, 201]:
                        print(f"[WordPress]   L-- Item menu baru: '{prod_name}'")
                        added += 1
                        existing_child_urls.add(norm)
                    else:
                        print(
                            f"[WordPress Error] Gagal append item '{prod_name}': "
                            f"{resp.status_code}"
                        )
                except Exception as e:
                    print(f"[WordPress Error] Kendala jaringan append menu item: {e}")

        print(
            f"[WordPress] Append menu selesai — {added} baru ditambahkan, "
            f"{skipped_dup} dilewati (sudah ada)."
        )
        return added

    # ─────────────────────────────────────────────────────────────────────────
    # Contact Form 7
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _cf7_fallback(form_id: str, title: str) -> str:
        """The form CF7 already had (its default 'Contact form 1') when ours could not be made."""
        if form_id:
            print(f"[WordPress] Memakai form CF7 yang sudah ada: '{title}' (ID: {form_id}) — "
                  "label bawaan CF7, ganti di CF7 Admin kalau perlu.")
        return form_id

    async def create_cf7_form(self, brand_name: str) -> str:
        """
        Mengembalikan ID Contact Form 7 untuk digunakan di shortcode halaman kontak.
        Strategi 3 langkah agar handal di semua versi CF7:

          1. GET  — Ambil daftar form yang ada; form berjudul 'Hubungi Kami'
                    langsung dipakai.
          2. POST — Kalau belum ada, buat form 'Hubungi Kami' (label Indonesia,
                    email ke <brand>@ilogoindonesia.com). Form bawaan CF7
                    ('Contact form 1', label Inggris, email ke admin WP) hanya
                    dipakai kalau POST gagal.
          3. GET  — Jika POST berhasil tapi ID-nya null (quirk beberapa versi CF7),
                    lakukan GET ulang untuk mengambil ID form yang baru dibuat.

        Mengembalikan ID sebagai string, atau "" jika semua langkah gagal.
        CF7 menyimpan ID sebagai hash string (mis. 'd66ef7b') di versi baru,
        atau integer di versi lama — keduanya ditangani dengan str(raw_id).
        """
        TARGET_TITLE = "Hubungi Kami"
        base_url     = f"{self.base_url}/wp-json/contact-form-7/v1/contact-forms"

        def _extract_id_from_list(resp_json) -> tuple[str, str]:
            """
            Kembalikan (form_id, form_title) dari respons GET list CF7.
            Prioritas: form berjudul TARGET_TITLE.
            Fallback: form pertama yang ditemukan (mis. 'Formulir kontak 1').
            CF7 GET /contact-forms → {"count": N, "items": [...]}
            """
            items = (resp_json.get("items", [])
                     if isinstance(resp_json, dict) else resp_json)
            if not isinstance(items, list):
                return "", ""

            first_id, first_title = "", ""
            for form in items:
                raw = form.get("id")
                if raw is None:
                    continue
                fid   = str(raw)
                title = form.get("title", "").strip()
                # Simpan form pertama sebagai fallback
                if not first_id:
                    first_id, first_title = fid, title
                # Prioritas utama: judul tepat "Hubungi Kami"
                if title == TARGET_TITLE:
                    return fid, title

            return first_id, first_title   # fallback ke form pertama

        form_body = (
            '<label>Nama Lengkap (required)\n'
            '    [text* full-name placeholder "Nama Lengkap Anda"] </label>\n\n'
            '<label>Email Perusahaan (required)\n'
            '    [email* your-email placeholder "email@perusahaan.com"] </label>\n\n'
            '<label>Nama Perusahaan\n'
            '    [text company-name placeholder "PT. Nama Perusahaan Anda"] </label>\n\n'
            '<label>Pesan / Kebutuhan IT\n'
            '    [textarea your-message placeholder "Ceritakan kebutuhan IT Anda..."] </label>\n\n'
            '[submit "Kirim Pesan"]'
        )

        recipient = f"{brand_name.lower()}@ilogoindonesia.com"
        payload = {
            "title":  TARGET_TITLE,
            "locale": "id_ID",
            "form":   form_body,
            "mail": {
                "active":             True,
                "recipient":          recipient,
                "sender":             f"Website {brand_name.capitalize()} <{recipient}>",
                "subject":            f"[{brand_name.capitalize()}] Permintaan Konsultasi Baru dari [full-name]",
                "body": (
                    "Nama       : [full-name]\n"
                    "Email      : [your-email]\n"
                    "Perusahaan : [company-name]\n\n"
                    "Pesan:\n[your-message]\n\n"
                    "---\nDikirim via formulir kontak website iLogo."
                ),
                "use_html":           False,
                "attachments":        "",
                "exclude_blank":      False,
                "reply_to":           "[your-email]",
                "additional_headers": "",
            },
        }

        async with httpx.AsyncClient(timeout=20.0) as client:

            # ── Step 1: GET — pakai form 'Hubungi Kami' kalau sudah ada ──────
            fallback_id, fallback_title = "", ""
            try:
                r = await client.get(base_url, headers=self.headers)
                if r.status_code == 200:
                    fid, found_title = _extract_id_from_list(r.json())
                    if fid and found_title == TARGET_TITLE:
                        print(f"[WordPress] CF7 form ditemukan — '{found_title}' (ID: {fid})")
                        return fid
                    fallback_id, fallback_title = fid, found_title
            except Exception as e:
                print(f"[WordPress Warning] Gagal GET daftar CF7 form: {e}")

            # ── Step 2: POST — buat form 'Hubungi Kami' ──────────────────────
            try:
                r = await client.post(base_url, json=payload, headers=self.headers)
                if r.status_code in [200, 201]:
                    # Ambil ID dari response — .get() mengembalikan None (bukan "")
                    # jika key ada tapi nilainya null; tangani secara eksplisit.
                    raw_id = r.json().get("id")
                    if raw_id is not None:
                        print(f"[WordPress] CF7 form dibuat — ID: {raw_id}")
                        return str(raw_id)

                    # ── Step 3: GET ulang — form mungkin dibuat tapi ID null ─
                    print("[WordPress] CF7 POST berhasil tapi ID null, mencoba GET ulang...")
                    r2 = await client.get(base_url, headers=self.headers)
                    if r2.status_code == 200:
                        fid, found_title = _extract_id_from_list(r2.json())
                        if fid:
                            print(f"[WordPress] CF7 form ID ditemukan via GET ulang — '{found_title}' (ID: {fid})")
                            return fid

                    print(
                        "[WordPress Warning] CF7 form tidak dapat dibuat secara otomatis.\n"
                        "    Solusi: Buka CF7 Admin → Tambah Baru → beri judul 'Hubungi Kami'\n"
                        "    → Simpan. Pipeline berikutnya akan otomatis menemukan form ini."
                    )
                    return self._cf7_fallback(fallback_id, fallback_title)
                else:
                    print(
                        f"[WordPress Warning] Gagal membuat CF7 form: "
                        f"{r.status_code} - {r.text[:300]}\n"
                        "    Solusi: Buka CF7 Admin → Tambah Baru → beri judul 'Hubungi Kami'."
                    )
                    return self._cf7_fallback(fallback_id, fallback_title)
            except Exception as e:
                print(
                    f"[WordPress Warning] Kendala jaringan saat membuat CF7 form: {e}\n"
                    "    Solusi: Buka CF7 Admin → Tambah Baru → beri judul 'Hubungi Kami'."
                )
                return self._cf7_fallback(fallback_id, fallback_title)

    # ─────────────────────────────────────────────────────────────────────────
    # Media (unchanged from original)
    # ─────────────────────────────────────────────────────────────────────────

    async def upload_media(
        self,
        file_name: str,
        file_content: bytes,
        mime_type: str = "image/jpeg"
    ) -> str:
        """Mengunggah file biner gambar ke WordPress Media Library via REST API."""
        if not file_content:
            return ""

        url = f"{self.base_url}/wp-json/wp/v2/media"
        headers = {
            "Authorization":       self.headers["Authorization"],
            "Content-Disposition": f'attachment; filename="{file_name}"',
            "Content-Type":        mime_type
        }

        async with httpx.AsyncClient(timeout=40.0) as client:
            try:
                response = await client.post(url, content=file_content, headers=headers)
                if response.status_code in [200, 201]:
                    media_data = response.json()
                    source_url = media_data.get("source_url", "")
                    print(f"[WordPress] Berhasil mengunggah media: '{file_name}' -> {source_url}")
                    return source_url
                else:
                    print(
                        f"[WordPress Error] Gagal unggah media '{file_name}': "
                        f"{response.status_code} - {response.text}"
                    )
                    return ""
            except Exception as e:
                print(f"[WordPress Error] Kendala jaringan saat unggah media: {e}")
                return ""
