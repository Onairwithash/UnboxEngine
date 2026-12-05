"""Shared pytest fixtures: fake LLM client, fake Selenium driver."""

from __future__ import annotations

import io
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings  # noqa: E402


class FakeLLM:
    """Stands in for LocalLLMClient. Responses are queued per method."""

    def __init__(self, json_responses: list[Any] | None = None, vision_responses: list[Any] | None = None):
        self.json_responses = list(json_responses or [])
        self.vision_responses = list(vision_responses or [])
        self.calls: list[tuple[str, Any]] = []

    def chat_json(self, system_prompt, user_prompt, **kwargs):
        self.calls.append(("chat_json", user_prompt))
        if not self.json_responses:
            from app.agents.local_llm_client import LLMError

            raise LLMError("no fake response queued")
        value = self.json_responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    def vision_json(self, prompt, image_png, **kwargs):
        self.calls.append(("vision_json", prompt))
        value = self.vision_responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    def is_available(self):
        return True


class FakeElement:
    def __init__(self, text: str = "", attrs: dict | None = None, children: dict | None = None):
        self.text = text
        self.attrs = attrs or {}
        self.children = children or {}
        self.sent: list[str] = []

    def get_attribute(self, name):
        return self.attrs.get(name)

    def find_element(self, by, selector):
        for key, child in self.children.items():
            if key in selector.split(", ") or key == selector:
                return child
        raise LookupError(selector)

    def find_elements(self, by, selector):
        try:
            return [self.find_element(by, selector)]
        except LookupError:
            return []

    def is_displayed(self):
        return True

    def click(self):
        pass

    def clear(self):
        pass

    def send_keys(self, keys):
        self.sent.append(keys)


def make_card(name: str, asin: str, price: str, rating: str, reviews: str) -> FakeElement:
    return FakeElement(
        text=name,
        attrs={"data-asin": asin},
        children={
            "h2": FakeElement(text=name),
            "h2 a": FakeElement(attrs={"href": f"/dp/{asin}"}),
            "img.s-image": FakeElement(attrs={"src": f"https://img.example/{asin}.jpg"}),
            "span.a-price span.a-offscreen": FakeElement(attrs={"textContent": price}),
            "span.a-icon-alt": FakeElement(attrs={"textContent": rating}),
            "span.a-size-base.s-underline-text": FakeElement(attrs={"textContent": reviews}),
        },
    )


def _png() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "white").save(buf, format="PNG")
    return buf.getvalue()


class FakeDriver:
    def __init__(self, cards: list[FakeElement] | None = None):
        self.cards = cards or []
        self.visited: list[str] = []
        self.quit_called = False
        self.search_box = FakeElement()

    def get(self, url):
        self.visited.append(url)

    def find_elements(self, by, selector):
        if selector == "div[data-component-type='s-search-result']":
            return self.cards
        return []

    def execute_script(self, *args):
        return None

    def get_screenshot_as_png(self):
        return _png()

    def quit(self):
        self.quit_called = True


SAMPLE_CARDS = [
    ("Baratza Encore ESP Coffee Grinder", "B0AAA", "$199.95", "4.6 out of 5 stars", "12,345"),
    ("Fellow Opus Conical Burr Grinder", "B0BBB", "$195.00", "4.4 out of 5 stars", "3,210"),
    ("Cheap Blade Grinder", "B0CCC", "$19.99", "3.9 out of 5 stars", "40"),
    ("Breville Smart Grinder Pro", "B0DDD", "$249.95", "4.5 out of 5 stars", "20,111"),
]


@pytest.fixture
def sample_cards():
    return [make_card(*c) for c in SAMPLE_CARDS]


@pytest.fixture
def settings(tmp_path):
    return replace(
        get_settings(),
        screenshot_dir=tmp_path / "screenshots",
        save_screenshots=True,
        scraping_delay_min=0.0,
        scraping_delay_max=0.0,
        cache_ttl_seconds=0,
        use_mock_data=False,
    )


@pytest.fixture
def fake_llm_cls():
    return FakeLLM


@pytest.fixture
def fake_driver_cls():
    return FakeDriver
