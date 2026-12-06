"""Configuration and hard safety/resource limits for the PaperScroll backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_local_env() -> None:
    """Load backend/.env if present without overriding existing process env vars."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_local_env()


@dataclass(frozen=True)
class Settings:
    """Bounded local-first configuration."""

    host: str = "127.0.0.1"
    port: int = 8787
    pipeline_version: str = "4a.1"
    storyboard_schema_version: str = "storyboard.2"
    animation_schema_version: str = "reel.v1"
    verification_policy_version: str = "scientific.2"
    storage_dir: Path = Path(__file__).resolve().parents[2] / "storage"
    canonical_schema_path: Path = (
        Path(__file__).resolve().parents[2] / "schemas" / "reel.v1.schema.json"
    )

    # PDF upload & extraction limits
    max_pdf_bytes: int = 20 * 1024 * 1024  # 20 MB
    max_pdf_pages: int = 40
    max_extracted_chars: int = 180_000
    min_extracted_chars: int = 120
    extraction_timeout_s: float = 30.0

    # Provider selection (explicit only; never auto-switches to external cloud)
    default_provider: str = os.environ.get("PAPERSCROLL_DEFAULT_PROVIDER", "ollama")

    # Local Ollama settings — single model instance, sequential calls
    ollama_base_url: str = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.environ.get("PAPERSCROLL_MODEL", "qwen3:0.6b")
    llm_timeout_s: float = float(os.environ.get("PAPERSCROLL_LLM_TIMEOUT_S", "90"))
    llm_num_ctx: int = int(os.environ.get("PAPERSCROLL_NUM_CTX", "1024"))
    llm_max_output_tokens: int = int(
        os.environ.get("PAPERSCROLL_MAX_OUTPUT_TOKENS", "1400")
    )
    llm_max_retries: int = 1

    # Google Gemini API free-tier settings (backend env only; never logged or exposed)
    gemini_model: str = os.environ.get("PAPERSCROLL_GEMINI_MODEL", "gemini-3.8-flash")
    gemini_timeout_s: float = float(os.environ.get("PAPERSCROLL_GEMINI_TIMEOUT_S", "60"))

    # CORS origins for local Flutter web/desktop dev
    allowed_origins: tuple[str, ...] = (
        "http://localhost",
        "http://127.0.0.1",
    )

    @property
    def gemini_api_key(self) -> str:
        return os.environ.get("PAPERSCROLL_GEMINI_API_KEY", "").strip()


settings = Settings()
