"""Unit tests for the vision scraper. Browser and LLM are fully mocked."""

from __future__ import annotations

import json

import pytest

from app.agents.local_llm_client import LLMError
from app.tools.vision_scraper import ScraperError, VisionScraper, _slugify


def _scraper(settings, driver, llm):
    scraper = VisionScraper(settings, driver_factory=lambda: driver, vision_client=llm, sleep=lambda s: None)
    # Navigation needs real Selenium waits; the unit tests cover extraction/merging.
    scraper._navigate_and_search = lambda d, q: d.get(f"https://www.amazon.com/s?k={q}")
    return scraper


def test_vision_and_dom_are_merged(settings, sample_cards, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(
        vision_responses=[
            {
                "products": [
                    {"name": "Baratza Encore ESP Coffee Grinder", "price": "$199.95", "rating": 4.6, "review_count": "12,345"},
                    {"name": "Fellow Opus Conical Burr", "price": None, "rating": 4.4, "review_count": 3210},
                ]
            }
        ]
    )
    driver = fake_driver_cls(sample_cards)
    stages = []

    result = _scraper(settings, driver, llm).search_amazon("coffee grinder", max_products=5, on_stage=stages.append)

    assert stages == ["vision"]
    assert result.method == "vision+dom"
    assert [p.name for p in result.products] == [
        "Baratza Encore ESP Coffee Grinder",
        "Fellow Opus Conical Burr Grinder",  # longer DOM title wins
    ]
    first, second = result.products
    assert first.price == 199.95 and first.price_text == "$199.95"
    assert first.purchase_link == "https://www.amazon.com/dp/B0AAA"
    assert first.image_url == "https://img.example/B0AAA.jpg"
    assert second.price == 195.0  # filled from DOM because vision returned null
    assert driver.quit_called


def test_falls_back_to_dom_when_vision_fails(settings, sample_cards, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(vision_responses=[LLMError("model not loaded")])
    result = _scraper(settings, fake_driver_cls(sample_cards), llm).search_amazon("grinder", max_products=3)

    assert result.method == "dom"
    assert len(result.products) == 3
    assert result.products[2].review_count == 40
    assert any("vision" in e for e in result.errors)


def test_vision_only_when_dom_empty(settings, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(vision_responses=[[{"name": "Some Grinder", "price": "$1,049.50", "rating": "4.2"}]])
    result = _scraper(settings, fake_driver_cls([]), llm).search_amazon("grinder")

    assert result.method == "vision"
    assert result.products[0].price == 1049.50
    assert result.products[0].rating == 4.2


def test_raises_when_nothing_found(settings, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(vision_responses=[{"products": []}])
    with pytest.raises(ScraperError):
        _scraper(settings, fake_driver_cls([]), llm).search_amazon("nothing")


def test_debug_artifacts_are_saved(settings, sample_cards, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(vision_responses=[LLMError("x")])
    result = _scraper(settings, fake_driver_cls(sample_cards), llm).search_amazon("Quiet Grinder!")

    screenshots = list(settings.screenshot_dir.glob("amazon_quiet_grinder_*.png"))
    logs = list(settings.screenshot_dir.glob("amazon_quiet_grinder_*.json"))
    assert len(screenshots) == 1 and len(logs) == 1
    log = json.loads(logs[0].read_text())
    assert log["query"] == "Quiet Grinder!"
    assert len(log["products"]) == len(result.products)


def test_driver_is_closed_and_screenshot_saved_on_navigation_error(settings, fake_llm_cls, fake_driver_cls):
    driver = fake_driver_cls([])
    scraper = VisionScraper(settings, driver_factory=lambda: driver, vision_client=fake_llm_cls(), sleep=lambda s: None)

    def boom(d, q):
        raise RuntimeError("captcha")

    scraper._navigate_and_search = boom
    with pytest.raises(ScraperError, match="captcha"):
        scraper.search_amazon("grinder")
    assert driver.quit_called
    assert list(settings.screenshot_dir.glob("*.png"))


def test_slugify():
    assert _slugify("Quiet coffee grinder < $200") == "quiet_coffee_grinder_200"
    assert _slugify("!!!") == "query"
