"""Application configuration loaded from environment variables / `.env`.

All settings live in one immutable :class:`Settings` object so every module reads
configuration the same way. Use :func:`get_settings` rather than instantiating
``Settings`` directly; it is cached for the process lifetime.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Load backend/.env if present. Real environment variables take precedence.
load_dotenv(BACKEND_DIR / ".env", override=False)


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _str(name: str, default: str) -> str:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


@dataclass(frozen=True)
class Settings:
    # LM Studio text model
    lm_studio_base_url: str = field(default_factory=lambda: _str("LM_STUDIO_API_BASE_URL", "http://localhost:1234/v1"))
    lm_studio_model: str = field(default_factory=lambda: _str("LM_STUDIO_MODEL", "local-model"))
    lm_studio_api_key: str = field(default_factory=lambda: _str("LM_STUDIO_API_KEY", "lm-studio"))
    llm_timeout_seconds: float = field(default_factory=lambda: _float("LLM_TIMEOUT_SECONDS", 120.0))

    # Vision model
    vision_base_url: str = field(default_factory=lambda: _str("GEMMA_VISION_API_URL", "http://localhost:1234/v1"))
    vision_model: str = field(default_factory=lambda: _str("VISION_MODEL", "local-model"))

    # Selenium
    chrome_driver_path: str = field(default_factory=lambda: _str("CHROME_DRIVER_PATH", ""))
    selenium_remote_url: str = field(default_factory=lambda: _str("SELENIUM_REMOTE_URL", ""))
    scraping_headless: bool = field(default_factory=lambda: _bool("SCRAPING_HEADLESS", True))
    scraping_delay_min: float = field(default_factory=lambda: _float("SCRAPING_DELAY_MIN", 1.0))
    scraping_delay_max: float = field(default_factory=lambda: _float("SCRAPING_DELAY_MAX", 3.0))
    scraping_max_products: int = field(default_factory=lambda: _int("SCRAPING_MAX_PRODUCTS", 8))
    scraping_page_timeout: int = field(default_factory=lambda: _int("SCRAPING_PAGE_TIMEOUT", 30))

    # Debugging
    screenshot_dir: Path = field(default_factory=lambda: Path(_str("SCREENSHOT_DIR", str(BACKEND_DIR / "screenshots"))))
    save_screenshots: bool = field(default_factory=lambda: _bool("SAVE_SCREENSHOTS", True))

    # Application
    use_mock_data: bool = field(default_factory=lambda: _bool("USE_MOCK_DATA", False))
    cache_ttl_seconds: int = field(default_factory=lambda: _int("CACHE_TTL_SECONDS", 900))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip()
            for o in _str("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
            if o.strip()
        )
    )
    log_level: str = field(default_factory=lambda: _str("LOG_LEVEL", "INFO").upper())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
