from abc import ABC, abstractmethod
from openai import OpenAI
from groq import Groq
from config.settings import settings, get_setting, RETIRED_OPENAI_MODELS

# Default SDK OpenAI = 600 dtk/percobaan × 3 percobaan — satu request yang
# menggantung bisa menahan pipeline ~30 menit sebelum failover ke Groq.
# 120 dtk cukup untuk respons max_tokens=5500.
LLM_TIMEOUT_SECONDS = 120
LLM_MAX_RETRIES = 1

_retired_model_notice_shown = False

class BaseLLMProvider(ABC):
    client = None
    model = None
    label = "LLM"

    @abstractmethod
    def generate_content(self, prompt: str, system_instruction: str, max_tokens: int = 5500) -> tuple[str, int, int]:
        pass

class ChatCompletionsProviderMixin:
    """Shared generate_content for providers using an OpenAI-compatible chat.completions client."""
    def _completion_args(self, max_tokens: int) -> dict:
        return {"temperature": 0.3, "max_tokens": max_tokens}

    def generate_content(self, prompt: str, system_instruction: str, max_tokens: int = 5500) -> tuple[str, int, int]:
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system_instruction}, {"role": "user", "content": prompt}],
                **self._completion_args(max_tokens),
            )
            return completion.choices[0].message.content, completion.usage.prompt_tokens, completion.usage.completion_tokens
        except Exception as e:
            print(f"[LLM Error] Terjadi kendala pada {self.label} API: {e}")
            return "", 0, 0

class OpenAIProvider(ChatCompletionsProviderMixin, BaseLLMProvider):
    label = "OpenAI"

    def __init__(self):
        api_key = get_setting("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY tidak ditemukan (tidak ada di DB maupun .env)")
        self.client = OpenAI(api_key=api_key, timeout=LLM_TIMEOUT_SECONDS, max_retries=LLM_MAX_RETRIES)
        self.model = get_setting("OPENAI_MODEL") or settings.OPENAI_MODEL
        if self.model in RETIRED_OPENAI_MODELS:
            global _retired_model_notice_shown
            replacement = RETIRED_OPENAI_MODELS[self.model]
            if not _retired_model_notice_shown:
                print(f"[LLM Core] Model '{self.model}' di Settings sudah/akan dihentikan OpenAI — "
                      f"memakai '{replacement}'. Ganti OpenAI Model di halaman Settings supaya pesan ini hilang.")
                _retired_model_notice_shown = True
            self.model = replacement

    def _completion_args(self, max_tokens: int) -> dict:
        if self.model.startswith(("gpt-4", "gpt-3.5")):
            return super()._completion_args(max_tokens)
        # Model OpenAI yang lebih baru menolak max_tokens, dan temperature tidak
        # dijamin didukung. reasoning_effort "none": tanpa "thinking", yang bisa
        # menghabiskan batas token dan meninggalkan jawaban kosong.
        return {"max_completion_tokens": max_tokens, "reasoning_effort": "none"}

class GroqProvider(ChatCompletionsProviderMixin, BaseLLMProvider):
    label = "Groq"

    def __init__(self):
        api_key = get_setting("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY tidak ditemukan (tidak ada di DB maupun .env)")
        self.client = Groq(api_key=api_key, timeout=LLM_TIMEOUT_SECONDS, max_retries=LLM_MAX_RETRIES)
        self.model = get_setting("DEFAULT_MODEL") or settings.DEFAULT_MODEL

# === ENGINE FAILOVER DINAMIS ===
class FailoverLLMProvider(BaseLLMProvider):
    def __init__(self, provider_chain_str: str = None):
        # Menerima string kombinasi seperti: "openai,groq"
        self.chain_str = provider_chain_str or settings.DEFAULT_LLM_PROVIDER

    def generate_content(self, prompt: str, system_instruction: str, max_tokens: int = 5500) -> tuple[str, int, int]:
        # Peta kelas provider yang terdaftar
        provider_mapping = {
            "openai": OpenAIProvider,
            "groq": GroqProvider,
        }

        # Parsing string kombinasi urutan model menjadi list
        requested_chain = [p.strip().lower() for p in self.chain_str.split(",") if p.strip()]

        # Susun rantai eksekusi failover secara otomatis
        provider_chain = []
        for name in requested_chain:
            if name in provider_mapping:
                provider_chain.append((name, provider_mapping[name]))

        # Fallback jika input chain kosong/tidak valid
        if not provider_chain:
            provider_chain = [("openai", OpenAIProvider), ("groq", GroqProvider)]

        errors = []
        for name, provider_cls in provider_chain:
            try:
                print(f"[LLM Core] Mencoba memproses konten menggunakan provider: {name.upper()}...")
                provider_instance = provider_cls()
                content, p_tokens, c_tokens = provider_instance.generate_content(prompt, system_instruction, max_tokens=max_tokens)

                if content and not ("rate_limit_exceeded" in content.lower() or "429" in content):
                    return content, p_tokens, c_tokens
                else:
                    raise ValueError(f"Response kosong atau tidak valid dari {name.upper()}")
            except Exception as e:
                err_msg = f"Provider {name.upper()} mengalami kendala: {str(e)}"
                print(f"[LLM Backup Warning] {err_msg}")
                errors.append(err_msg)
                print("[LLM Backup] Mengalihkan proses secara otomatis ke provider cadangan berikutnya...")

        print(f"[LLM Fatal Error] Seluruh provider pada rantai failover gagal diproses: {errors}")
        return "", 0, 0

def get_llm_provider(provider_name: str = None) -> BaseLLMProvider:
    return FailoverLLMProvider(provider_name)
