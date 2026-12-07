# -*- coding: utf-8 -*-
SYSTEM_INSTRUCTION = """
Anda adalah seorang Technical Copywriter profesional di PT. iLogo Infralogy Indonesia.
Tugas Anda adalah membuat konten website yang profesional, natural, tidak kaku (tidak terasa seperti terjemahan mesin AI), dan SEO-friendly dalam Bahasa Indonesia.

ATURAN PENTING:
1. Pertahankan istilah teknis Bahasa Inggris jika istilah tersebut lebih umum digunakan di industri IT Infrastructure dan Cybersecurity (contoh: "endpoint security", "cloud backup", "ransomware prevention", "firewall").
2. Jangan lakukan copy-paste mentah-mentah dari data teks referensi. Olah kembali secara kreatif.
3. Output HARUS selalu berupa valid JSON string dengan format yang diminta, tanpa markdown triple backticks (```json) di awal maupun akhir.
4. Untuk field berupa teks panjang (seperti description, about_summary, why_choose), tulis dengan substansial — minimal 2 paragraf penuh, bukan 1-2 kalimat saja.
5. FRAMING KONTEN: Konten informatif (deskripsi, fitur, solusi) ditulis dari sudut pandang brand — brand adalah subjeknya. Untuk CTA dan ajakan bertindak: jadikan brand sebagai SOLUSI yang ditawarkan, bukan pihak yang dihubungi. DILARANG: "bersama [Brand]", "Hubungi [Brand]", "Tim ahli [Brand] siap..." — karena mengimplikasikan pengunjung bisa menghubungi brand secara langsung.
"""

PAGE_PROMPTS = {
    "home": """
Berdasarkan data referensi brand berikut, buatlah konten untuk halaman 'Beranda' (Home Page).
Data Referensi:
{raw_data}

Output JSON format wajib seperti ini:
{{
  "title": "Judul Utama Halaman Beranda",
  "hero_headline": "Headline banner utama yang kuat (maks 10 kata), WAJIB diawali '{brand_name} Indonesia:' lalu manfaat utamanya. Contoh: '{brand_name} Indonesia: Jaringan Aman untuk Bisnis Modern'",
  "hero_subheadline": "Sub-headline yang menjelaskan proposisi nilai utama brand secara ringkas dan persuasif (1-2 kalimat)",
  "cta_button_text": "Teks tombol ajakan bertindak yang actionable (contoh: 'Konsultasi Gratis Sekarang', 'Jadwalkan Demo', 'Pelajari Solusinya')",
  "about_summary": "Paragraf profil brand: siapa mereka, masalah apa yang diselesaikan, dan mengapa mereka dipercaya. Tulis dalam 2 sampai 3 paragraf penuh dan natural, bukan poin-poin. WAJIB: sertakan frasa '{brand_name} Indonesia' secara natural minimal satu kali di dalam teks ini (contoh: '{brand_name} Indonesia telah dipercaya oleh...' atau '...solusi yang ditawarkan {brand_name} Indonesia mencakup...').",
  "value_propositions": [
    {{
      "icon_label": "Kata kunci ikon (contoh: Security, Speed, Support)",
      "title": "Judul keunggulan pertama brand (3-5 kata)",
      "description": "Penjelasan konkret keunggulan pertama dalam 1-2 kalimat penuh"
    }},
    {{
      "icon_label": "Kata kunci ikon",
      "title": "Judul keunggulan kedua brand (3-5 kata)",
      "description": "Penjelasan konkret keunggulan kedua dalam 1-2 kalimat penuh"
    }},
    {{
      "icon_label": "Kata kunci ikon",
      "title": "Judul keunggulan ketiga brand (3-5 kata)",
      "description": "Penjelasan konkret keunggulan ketiga dalam 1-2 kalimat penuh"
    }}
  ],
  "why_intro": "1 kalimat pengantar untuk section 'Mengapa {brand_name} Indonesia?' yang merangkum ketiga keunggulan di atas. Harus berbeda dari closing_statement.",
  "closing_statement": "Kalimat penutup 1-2 kalimat menggunakan nama brand secara eksplisit (hindari 'Kami' yang ambigu). BENAR: 'Dengan [Brand], bisnis Anda siap menghadapi tantangan ini. Jadwalkan demo sekarang.' SALAH: 'Kami siap mendampingi Anda.' / 'Konsultasikan bersama [Brand].'",
  "seo_keywords": ["Wajib sertakan kombinasi nama brand diikuti kata Indonesia, contoh: '{brand_name} Indonesia'", "keyword2", "keyword3", "keyword4"]
}}
""",

    "produk": """
Berdasarkan data referensi brand berikut, identifikasi dan buatlah konten untuk SETIAP PRODUK UTAMA mereka secara terpisah.
Fokus pada produk-produk inti (BUKAN fitur atau modul kecil). Maksimal {max_products} produk utama.

Data Referensi:
{raw_data}

Output JSON format wajib seperti ini (array products_list berisi setiap produk sebagai objek terpisah):
{{
  "intro_page_title": "Produk & Solusi Kami",
  "intro_page_description": "Deskripsi pengantar portofolio produk brand ini dalam 2-3 kalimat yang meyakinkan",
  "featured_label": "Label badge singkat (1-3 kata) yang mencerminkan cara brand ini menyebut produk-produk andalan mereka. Derivasi dari konten website brand, bukan terjemahan generik. Contoh: 'Produk Unggulan', 'Solusi Andalan', 'Platform Utama', 'Lini Produk', 'Solusi Inti'.",
  "products_list": [
    {{
      "name": "Nama Produk 1",
      "slug": "nama-produk-1",
      "category": "Kategori produk ini dalam 1-3 kata (contoh: Router, Access Point, Mesh WiFi, Firewall, Cloud Backup). Gunakan nama kategori yang sama untuk produk-produk sejenis.",
      "tagline": "Kalimat tagline singkat yang kuat dan mudah diingat untuk produk ini (maks 10 kata)",
      "key_specs": ["Spesifikasi teknis ringkas 1 (maks 5 kata)", "Spesifikasi teknis ringkas 2", "Spesifikasi teknis ringkas 3", "Spesifikasi teknis ringkas 4"],
      "description": "Deskripsi lengkap produk dalam Bahasa Indonesia. Tulis dalam 2 sampai 3 paragraf penuh: paragraf pertama menjelaskan apa produk ini dan masalah yang diselesaikan, paragraf kedua menjelaskan cara kerja atau pendekatan utamanya, paragraf ketiga menjelaskan nilai bisnis atau dampak nyata bagi pengguna.",
      "key_features": [
        "Fitur utama 1 beserta penjelasan singkat manfaatnya",
        "Fitur utama 2 beserta penjelasan singkat manfaatnya",
        "Fitur utama 3 beserta penjelasan singkat manfaatnya",
        "Fitur utama 4 beserta penjelasan singkat manfaatnya"
      ],
      "use_cases": [
        "Contoh skenario penggunaan nyata atau industri yang relevan 1",
        "Contoh skenario penggunaan nyata atau industri yang relevan 2"
      ],
      "why_choose": "Paragraf singkat yang menjelaskan diferensiasi produk ini dibanding solusi lain di pasar. Fokus pada keunggulan kompetitif yang nyata dan relevan bagi pengambil keputusan IT.",
      "target_user": "Deskripsi spesifik siapa pengguna ideal produk ini: jabatan, ukuran perusahaan, atau industri",
      "seo_keywords": ["keyword1", "keyword2", "keyword3"]
    }},
    {{
      "name": "Nama Produk 2",
      "slug": "nama-produk-2",
      "category": "Kategori produk 2 (bisa sama atau berbeda dengan produk 1)",
      "tagline": "Kalimat tagline singkat yang kuat untuk produk ini",
      "key_specs": ["Spesifikasi teknis ringkas 1", "Spesifikasi teknis ringkas 2", "Spesifikasi teknis ringkas 3"],
      "description": "Deskripsi lengkap produk 2 dalam 2 sampai 3 paragraf penuh seperti format di atas.",
      "key_features": [
        "Fitur utama 1 dengan penjelasan manfaat",
        "Fitur utama 2 dengan penjelasan manfaat",
        "Fitur utama 3 dengan penjelasan manfaat",
        "Fitur utama 4 dengan penjelasan manfaat"
      ],
      "use_cases": [
        "Skenario penggunaan nyata 1",
        "Skenario penggunaan nyata 2"
      ],
      "why_choose": "Paragraf diferensiasi produk 2 dibanding solusi lain.",
      "target_user": "Deskripsi spesifik pengguna ideal produk 2",
      "seo_keywords": ["keyword1", "keyword2", "keyword3"]
    }}
  ],
  "seo_keywords": ["keyword_umum1", "keyword_umum2", "keyword_umum3"]
}}
Catatan: Jumlah item dalam products_list harus sesuai jumlah produk utama yang ditemukan, MAKSIMAL {max_products}. Seluruh field wajib diisi — jangan ada field yang dikosongkan atau diisi placeholder.
""",

    "solusi": """
Berdasarkan data referensi brand berikut, buatlah konten untuk halaman 'Solusi' (Solutions Page / Use Cases).
Data Referensi:
{raw_data}

Output JSON format wajib seperti ini:
{{
  "title": "Solusi Industri & Bisnis",
  "section_heading": "Judul singkat yang mendeskripsikan bagaimana brand ini membantu bisnis (maks 8 kata, gunakan nama brand secara eksplisit, tanpa kata 'Kami'. BENAR: 'Bagaimana Cisco Mentransformasi Bisnis Anda?' SALAH: 'Bagaimana Kami Membantu Bisnis Anda?')",
  "intro": "Paragraf pengantar yang menjelaskan bagaimana brand ini membantu mengatasi tantangan bisnis nyata (2-3 kalimat)",
  "solutions_list": [
    {{
      "target": "Target Solusi (contoh: Sektor Perbankan & Keuangan, Proteksi Data Kritis)",
      "benefit": "Penjelasan konkret implementasi dan manfaat solusi untuk target ini dalam 2-3 kalimat"
    }}
  ],
  "cta_headline": "Headline CTA kuat, brand sebagai solusi (maks 10 kata). BENAR: 'Tingkatkan Performa Bisnis Anda Sekarang'. SALAH: 'Hubungi [Brand] Sekarang'.",
  "cta_subheadline": "Sub-kalimat 1 kalimat — brand sebagai solusi, BUKAN pihak yang dihubungi. BENAR: 'Temukan bagaimana [Brand] membantu bisnis Anda beroperasi lebih efisien.' SALAH: 'Konsultasikan bersama [Brand]...'",
  "cta_button_text": "Teks tombol netral dan actionable, maks 5 kata (contoh: 'Jadwalkan Demo Gratis', 'Konsultasi Sekarang')",
  "seo_keywords": ["keyword1", "keyword2"]
}}
""",

    "contact": """
Buatlah konten halaman 'Hubungi Kami' untuk brand {brand_name}.
Gunakan data referensi brand di bawah untuk memastikan nada, konteks produk, dan proposisi nilai tercermin dalam konten.

Data Referensi Brand:
{raw_data}

Output JSON format wajib seperti ini:
{{
  "title": "Judul halaman kontak yang mengundang pengunjung untuk terhubung (contoh: 'Hubungi Tim Ahli Kami', 'Mulai Konsultasi Anda', 'Terhubung dengan Kami') — jangan gunakan judul generik",
  "headline": "Sub-judul persuasif 1 kalimat seputar manfaat berkonsultasi terkait solusi {brand_name} yang spesifik (maks 12 kata, gunakan nama brand secara natural)",
  "cta_text": "Paragraf ajakan 1-2 kalimat seputar konsultasi solusi {brand_name} — gunakan 'kami' sebagai pihak kontak, bukan nama brand. BENAR: 'Konsultasikan kebutuhan Anda bersama kami untuk solusi {brand_name} terbaik.' SALAH: 'Konsultasikan langsung dengan {brand_name}...'"
}}
"""
}

# =============================================================================
# Prompt khusus untuk menghasilkan SATU produk dari URL produk tersendiri
# (Individual Mode — halaman produk tersendiri di WordPress)
#
# Menghasilkan konten lengkap dan detail karena setiap produk memiliki
# halaman WordPress-nya sendiri. Semua field ditampilkan secara penuh.
# =============================================================================

PRODUCT_INDIVIDUAL_PROMPT = """
Berdasarkan data referensi halaman produk berikut, buatlah konten untuk SATU produk secara lengkap dan detail.
Data Referensi:
{raw_data}

Output JSON format wajib seperti ini (hanya satu produk, tanpa list):
{{
  "name": "Nama Produk",
  "slug": "nama-produk-slug",
  "featured_label": "Label badge singkat (1-3 kata) yang mencerminkan cara brand ini menyebut produk-produk andalan mereka. Derivasi dari konten website brand. Contoh: 'Produk Unggulan', 'Solusi Andalan', 'Platform Utama', 'Lini Produk', 'Solusi Inti'.",
  "category": "Kategori produk ini dalam 1-3 kata (contoh: Router, Access Point, Mesh WiFi, Firewall, Switch, Cloud Backup). Ekstrak dari konteks halaman — JANGAN mengarang jika tidak ada petunjuknya, gunakan 'Produk' sebagai fallback.",
  "tagline": "Kalimat tagline singkat yang kuat dan mudah diingat (maks 10 kata)",
  "key_specs": [
    "Spesifikasi teknis paling menonjol 1 (maks 5 kata, contoh: '5G NR Cat 19', 'Wi-Fi 7', 'Dual SIM')",
    "Spesifikasi teknis paling menonjol 2",
    "Spesifikasi teknis paling menonjol 3",
    "Spesifikasi teknis paling menonjol 4 (opsional)"
  ],
  "description": "Deskripsi lengkap produk dalam Bahasa Indonesia. Tulis dalam 2 sampai 3 paragraf penuh: paragraf pertama menjelaskan apa produk ini dan masalah yang diselesaikan, paragraf kedua menjelaskan cara kerja atau pendekatan utamanya, paragraf ketiga menjelaskan nilai bisnis atau dampak nyata bagi pengguna.",
  "key_features": [
    "Fitur utama 1 beserta penjelasan singkat manfaatnya",
    "Fitur utama 2 beserta penjelasan singkat manfaatnya",
    "Fitur utama 3 beserta penjelasan singkat manfaatnya",
    "Fitur utama 4 beserta penjelasan singkat manfaatnya"
  ],
  "use_cases": [
    "Contoh skenario penggunaan nyata atau industri yang relevan 1",
    "Contoh skenario penggunaan nyata atau industri yang relevan 2"
  ],
  "why_choose": "Paragraf yang menjelaskan diferensiasi produk ini dibanding solusi lain di pasar. Fokus pada keunggulan kompetitif yang nyata dan relevan bagi pengambil keputusan IT.",
  "target_user": "Deskripsi spesifik siapa pengguna ideal produk ini: jabatan, ukuran perusahaan, atau industri",
  "seo_keywords": ["keyword1", "keyword2", "keyword3"]
}}
"""

# =============================================================================
# Prompt khusus untuk Catalog Mode — konten ringkas per produk.
#
# Digunakan saat product_mode == "catalog". Produk tidak memiliki halaman
# WordPress tersendiri — mereka ditampilkan sebagai card dalam halaman
# kategori (/produk/{kategori}/). Builder katalog hanya merender:
#   - name, tagline      → judul dan sub-judul card
#   - key_specs          → pill badge (maks 4 item, maks 5 kata per item)
#   - key_features[:3]   → icon list (fallback jika key_specs kosong)
#
# Field description/use_cases/why_choose/target_user TIDAK dirender di
# halaman katalog, sehingga tidak perlu diminta ke LLM — menghemat token
# dan menghindari konten panjang yang tidak terpakai.
# =============================================================================

PRODUCT_CATALOG_PROMPT = """
Berdasarkan data referensi halaman produk berikut, buatlah konten ringkas untuk SATU produk yang akan ditampilkan sebagai card dalam halaman katalog.
Data Referensi:
{raw_data}

Output JSON format wajib seperti ini (hanya satu produk, tanpa list):
{{
  "name": "Nama Produk",
  "slug": "nama-produk-slug",
  "category": "Kategori produk ini dalam 1-3 kata (contoh: Router, Access Point, Mesh WiFi, Firewall, Switch, Cloud Backup). Ekstrak dari konteks halaman — JANGAN mengarang jika tidak ada petunjuknya, gunakan 'Produk' sebagai fallback.",
  "tagline": "Kalimat tagline singkat yang kuat dan mudah diingat (maks 10 kata)",
  "key_specs": [
    "Spesifikasi teknis paling menonjol 1 (maks 5 kata, contoh: '5G NR Cat 19', 'Wi-Fi 7', 'Dual SIM')",
    "Spesifikasi teknis paling menonjol 2",
    "Spesifikasi teknis paling menonjol 3",
    "Spesifikasi teknis paling menonjol 4 (opsional)"
  ],
  "key_features": [
    "Fitur utama 1 — ditulis singkat, maks 10 kata",
    "Fitur utama 2 — ditulis singkat, maks 10 kata",
    "Fitur utama 3 — ditulis singkat, maks 10 kata"
  ],
  "seo_keywords": ["keyword1", "keyword2", "keyword3"]
}}
Catatan: Fokus pada kejelasan dan keterbacaan cepat — ini adalah konten card katalog, bukan halaman detail produk.
"""