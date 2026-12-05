"""Integration tests for the HTTP API.

The real pipeline runs end to end (Orchestrator -> Research -> Analysis -> UI);
only the browser and the LM Studio client are replaced with fakes.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import main
from app.agents.pipeline import ResearchPipeline
from app.tools.vision_scraper import VisionScraper

ORCHESTRATOR_REPLY = {
    "product_type": "Coffee Grinder",
    "budget": 200,
    "key_attributes": ["quiet", "reliable", "espresso"],
    "search_keywords": "quiet espresso coffee grinder",
}
ANALYSIS_REPLY = {
    "products": [
        {"index": 0, "pros": ["Consistent grind"], "cons": ["Loud"], "scores": {"Overall Fit": 90, "Value for Money": 80, "Quiet Score": 60}},
        {"index": 1, "pros": ["Very quiet"], "cons": ["Pricey"], "scores": {"Overall Fit": 85, "Value for Money": 70, "Quiet Score": 92}},
        {"index": 2, "pros": ["Cheap"], "cons": ["Blade grinder"], "scores": {"Overall Fit": 30, "Value for Money": 75, "Quiet Score": 40}},
    ],
    "best_index": 0,
    "summary": "The Baratza Encore ESP is the best overall choice.",
}


@pytest.fixture
def client(settings, sample_cards, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(json_responses=[ORCHESTRATOR_REPLY, ANALYSIS_REPLY], vision_responses=[{"products": []}])
    scraper = VisionScraper(settings, driver_factory=lambda: fake_driver_cls(sample_cards), vision_client=llm, sleep=lambda s: None)
    scraper._navigate_and_search = lambda d, q: d.get(q)
    main.set_pipeline(ResearchPipeline(settings, llm=llm, scraper=scraper))
    yield TestClient(main.app)
    main.set_pipeline(None)


def _assert_contract(body: dict):
    assert set(body) == {"request_summary", "overall_recommendation", "products", "visualization_hints"}
    assert body["request_summary"] == {
        "product_type": "Coffee Grinder",
        "budget": 200.0,
        "key_attributes": ["quiet", "reliable", "espresso"],
    }
    products = body["products"]
    # Breville ($249.95) is over budget and filtered out.
    assert [p["name"] for p in products] == [
        "Baratza Encore ESP Coffee Grinder",
        "Fellow Opus Conical Burr Grinder",
        "Cheap Blade Grinder",
    ]
    assert body["overall_recommendation"]["product_id"] == products[0]["id"]
    assert products[0]["price"] == "$199.95"
    assert products[0]["purchase_link"].endswith("/dp/B0AAA")
    assert {"label": "Quiet Score", "value": 60.0, "unit": "%", "visualization": "bar_graph"} in products[0]["key_metrics"]
    assert any(h["chart_id"] == "quiet_score_comparison" for h in body["visualization_hints"])


def test_research_endpoint_end_to_end(client):
    response = client.post("/research", json={"query": "I need a quiet, reliable coffee grinder for espresso under $200"})
    assert response.status_code == 200, response.text
    _assert_contract(response.json())


def test_research_stream_endpoint(client):
    with client.stream("POST", "/research/stream", json={"query": "quiet espresso grinder under $200"}) as response:
        assert response.status_code == 200
        events = [json.loads(line) for line in response.iter_lines() if line]
    stages = [e["stage"] for e in events if e["type"] == "progress"]
    assert stages == ["orchestrating", "searching", "vision", "analyzing", "formatting", "done"]
    assert events[-1]["type"] == "result"
    _assert_contract(events[-1]["data"])


def test_research_validates_input(client):
    assert client.post("/research", json={"query": ""}).status_code == 422


def test_research_returns_502_when_scrape_fails(settings, fake_llm_cls, fake_driver_cls):
    llm = fake_llm_cls(json_responses=[ORCHESTRATOR_REPLY], vision_responses=[{"products": []}])
    scraper = VisionScraper(settings, driver_factory=lambda: fake_driver_cls([]), vision_client=llm, sleep=lambda s: None)
    scraper._navigate_and_search = lambda d, q: None
    main.set_pipeline(ResearchPipeline(settings, llm=llm, scraper=scraper))
    try:
        response = TestClient(main.app).post("/research", json={"query": "anything at all"})
        assert response.status_code == 502
        assert "No products" in response.json()["detail"]
    finally:
        main.set_pipeline(None)
