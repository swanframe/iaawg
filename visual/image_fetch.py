import base64
import httpx
from openai import OpenAI
from config.settings import settings, get_setting

class StockImageFetcher:
    DEFAULT_URL = "https://images.unsplash.com/photo-1518770660439-4636190af475?w=800"  # default tech image

    def __init__(self):
        self.api_key = get_setting("UNSPLASH_API_KEY") or settings.UNSPLASH_API_KEY
        self.base_url = "https://api.unsplash.com/search/photos"
        # IDs of photos already returned by this fetcher: similar keywords give the same
        # top result, which then showed up twice on one page (or on every product card).
        # IDs, not URLs: a photo's URL carries the query and a timestamp (`ixid`), so the
        # same photo found by two keywords has two URLs (slider slides 1 and 2 were the
        # same photo, run c15).
        self.used = set()

    async def fetch_stock_urls(self, keyword: str, n: int = 1) -> list:
        """
        Up to n Unsplash photos (regular size) for an English/technical keyword, none
        returned before by this fetcher. One request; the default image when the search
        fails or finds nothing.
        """
        if not self.api_key:
            print("[Unsplash] UNSPLASH_API_KEY tidak dikonfigurasi. Menggunakan placeholder image.")
            return [self.DEFAULT_URL]

        headers = {"Authorization": f"Client-ID {self.api_key}"}
        params = {
            "query": keyword,
            "per_page": 10,
            "orientation": "landscape"
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.get(self.base_url, headers=headers, params=params)
                if response.status_code == 200:
                    results = response.json().get("results", [])
                    fresh = [r for r in results if r["id"] not in self.used][:n] or results[:1]
                    if fresh:
                        self.used.update(r["id"] for r in fresh)
                        return [r["urls"]["regular"] for r in fresh]
                    print(f"[Unsplash] Gambar tidak ditemukan untuk keyword: {keyword}")
                    return [self.DEFAULT_URL]
                print(f"[Unsplash Error] Status code: {response.status_code} - {response.text}")
                return [self.DEFAULT_URL]
            except Exception as e:
                print(f"[Unsplash Error] Kendala koneksi API Unsplash: {e}")
                return [self.DEFAULT_URL]

    async def fetch_stock_url(self, keyword: str) -> str:
        """Mencari 1 gambar di Unsplash; mengembalikan URL gambar mentah (regular size)."""
        return (await self.fetch_stock_urls(keyword, 1))[0]


# gpt-image-1 dihentikan OpenAI 2026-10-23; pengganti resminya gpt-image-2.5-sunburst
# (paling bagus, untuk editing) atau gpt-image-2.5-flare (tercepat, untuk generate
# sehari-hari), harga token sama (OpenAI deprecations & models pages, dicek 2026-12-07).
AI_IMAGE_MODEL = "gpt-image-2.5-flare"


def generate_ai_image(prompt: str, quality: str = "medium") -> bytes:
    """
    Generate 1 gambar via OpenAI AI_IMAGE_MODEL (opsional, berbayar — dipicu manual
    oleh operator per artikel di halaman review, bukan default batch).
    Selalu landscape 1536x1024 untuk featured image blog. Melempar exception
    kalau API key tidak ada / request gagal — caller yang menangani response error.
    """
    api_key = get_setting("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY tidak ditemukan (tidak ada di DB maupun .env)")

    quality = (quality or "medium").lower()
    if quality not in {"low", "medium", "high"}:
        quality = "medium"

    client = OpenAI(api_key=api_key)
    result = client.images.generate(
        model=AI_IMAGE_MODEL,
        prompt=prompt,
        size="1536x1024",
        quality=quality,
        n=1,
    )
    b64 = result.data[0].b64_json
    return base64.b64decode(b64)