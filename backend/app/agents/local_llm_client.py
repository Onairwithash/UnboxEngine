"""Thin wrapper around the OpenAI SDK pointed at a local LM Studio server.

LM Studio exposes an OpenAI-compatible API (default ``http://localhost:1234/v1``),
so the official ``openai`` client works unchanged once ``base_url`` is overridden.

Two logical clients exist:

* **text** – used by the Orchestrator and Analysis agents
  (``LM_STUDIO_API_BASE_URL`` / ``LM_STUDIO_MODEL``)
* **vision** – used by the vision scraper to read screenshots
  (``GEMMA_VISION_API_URL`` / ``VISION_MODEL``)

Both usually point at the same LM Studio instance.
"""

from __future__ import annotations

import base64
import logging
from functools import lru_cache
from typing import Any, Optional

from openai import OpenAI

from app.config import Settings, get_settings
from app.tools.json_utils import extract_json

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Raised when the local LLM cannot be reached or returns nothing usable."""


class LocalLLMClient:
    def __init__(self, base_url: str, model: str, api_key: str = "lm-studio", timeout: float = 120.0):
        self.base_url = base_url
        self.model = model
        self._client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout, max_retries=1)

    # ------------------------------------------------------------------ #
    # Core calls
    # ------------------------------------------------------------------ #
    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """Send a chat completion and return the assistant's text."""
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as exc:  # network errors, model not loaded, etc.
            raise LLMError(f"LM Studio request to {self.base_url} failed: {exc}") from exc

        if not response.choices:
            raise LLMError("LM Studio returned no choices")
        content = response.choices[0].message.content or ""
        return content.strip()

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> Any:
        """Ask for JSON and parse it. Raises :class:`LLMError` if parsing fails."""
        text = self.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        parsed = extract_json(text)
        if parsed is None:
            logger.debug("Unparseable LLM output: %s", text[:500])
            raise LLMError("LLM response did not contain valid JSON")
        return parsed

    def vision_json(
        self,
        prompt: str,
        image_png: bytes,
        *,
        system_prompt: Optional[str] = None,
        max_tokens: int = 3000,
    ) -> Any:
        """Send a PNG screenshot plus a prompt to the vision model and parse JSON."""
        b64 = base64.b64encode(image_png).decode("ascii")
        messages: list[dict[str, Any]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append(
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
        )
        text = self.chat(messages, temperature=0.1, max_tokens=max_tokens)
        parsed = extract_json(text)
        if parsed is None:
            logger.debug("Unparseable vision output: %s", text[:500])
            raise LLMError("Vision model response did not contain valid JSON")
        return parsed

    def is_available(self) -> bool:
        """Cheap connectivity check used by ``/health``."""
        try:
            self._client.models.list()
            return True
        except Exception:
            return False


def _build(settings: Settings, base_url: str, model: str) -> LocalLLMClient:
    return LocalLLMClient(
        base_url=base_url,
        model=model,
        api_key=settings.lm_studio_api_key,
        timeout=settings.llm_timeout_seconds,
    )


@lru_cache(maxsize=1)
def get_text_client() -> LocalLLMClient:
    s = get_settings()
    return _build(s, s.lm_studio_base_url, s.lm_studio_model)


@lru_cache(maxsize=1)
def get_vision_client() -> LocalLLMClient:
    s = get_settings()
    return _build(s, s.vision_base_url, s.vision_model)
