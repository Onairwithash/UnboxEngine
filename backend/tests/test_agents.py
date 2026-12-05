"""Unit tests for agents and JSON helpers."""

from __future__ import annotations

from app.agents.analysis import AnalysisAgent, heuristic_analysis
from app.agents.local_llm_client import LLMError
from app.agents.orchestrator import OrchestratorAgent, heuristic_plan
from app.agents.research import ResearchAgent
from app.agents.ui_agent import UIAgent
from app.models import RawProduct, ResearchResponse
from app.tools.json_utils import extract_json, parse_int, parse_price


# --------------------------------------------------------------------------- #
# json_utils
# --------------------------------------------------------------------------- #
def test_extract_json_handles_fences_and_chatter():
    text = 'Sure! Here you go:\n```json\n{"a": 1, "b": [1, 2,],}\n```\nHope that helps.'
    assert extract_json(text) == {"a": 1, "b": [1, 2]}


def test_extract_json_finds_embedded_object():
    assert extract_json('prefix {"x": "a } b"} suffix') == {"x": "a } b"}
    assert extract_json("no json here") is None


def test_parse_helpers():
    assert parse_price("$1,299.99") == 1299.99
    assert parse_price("199") == 199.0
    assert parse_price(None) is None
    assert parse_int("12,345") == 12345
    assert parse_int("2.3K") == 2300


# --------------------------------------------------------------------------- #
# Orchestrator
# --------------------------------------------------------------------------- #
QUERY = "I need a quiet, reliable coffee grinder for espresso that costs less than $200."


def test_heuristic_plan_extracts_budget_and_attributes():
    plan = heuristic_plan(QUERY)
    assert plan.budget == 200
    assert "quiet" in plan.key_attributes and "reliable" in plan.key_attributes
    assert "grinder" in plan.search_keywords
    assert plan.source == "heuristic"


def test_orchestrator_uses_llm(fake_llm_cls):
    llm = fake_llm_cls(
        json_responses=[
            {
                "product_type": "Coffee Grinder",
                "budget": "$200",
                "key_attributes": ["Quiet", "reliable"],
                "search_keywords": "quiet espresso burr grinder",
            }
        ]
    )
    plan = OrchestratorAgent(llm).plan(QUERY)
    assert plan.source == "llm"
    assert plan.product_type == "Coffee Grinder"
    assert plan.budget == 200
    assert plan.key_attributes == ["quiet", "reliable"]
    assert plan.search_keywords == "quiet espresso burr grinder"


def test_orchestrator_falls_back_when_llm_down(fake_llm_cls):
    plan = OrchestratorAgent(fake_llm_cls(json_responses=[LLMError("down")])).plan(QUERY)
    assert plan.source == "heuristic"
    assert plan.budget == 200


# --------------------------------------------------------------------------- #
# Research / Analysis / UI
# --------------------------------------------------------------------------- #
def _products():
    return [
        RawProduct(name="A Grinder", price=150, price_text="$150.00", rating=4.7, review_count=5000, image_url="a.jpg"),
        RawProduct(name="B Grinder", price=250, price_text="$250.00", rating=4.8, review_count=9000),
        RawProduct(name="C Grinder", price=None, price_text="N/A", rating=4.0, review_count=10),
        RawProduct(name="a grinder", price=150, price_text="$150.00"),  # duplicate
    ]


def test_research_filter_budget_and_duplicates():
    filtered = ResearchAgent.filter_products(_products(), budget=200)
    assert [p.name for p in filtered] == ["A Grinder", "C Grinder"]
    # If everything is over budget, keep the list rather than return nothing.
    assert len(ResearchAgent.filter_products(_products()[:2], budget=10)) == 2


def test_analysis_merges_llm_output_with_fallback(fake_llm_cls):
    plan = heuristic_plan(QUERY)
    products = _products()[:3]
    llm = fake_llm_cls(
        json_responses=[
            {
                "products": [
                    {"index": 1, "pros": ["Very quiet"], "cons": ["Pricey"], "scores": {"Overall Fit": 140, "Quiet Score": 91}},
                    {"index": 99, "pros": ["ignored"]},
                ],
                "best_index": 1,
                "summary": "B is best.",
            }
        ]
    )
    result = AnalysisAgent(llm).analyze(plan, products)
    assert result.source == "llm"
    assert result.best_index == 1
    assert result.analyses[1].pros == ["Very quiet"]
    assert result.analyses[1].scores == {"Overall Fit": 100, "Quiet Score": 91}  # clamped
    assert result.analyses[0].pros  # filled by heuristic fallback


def test_heuristic_analysis_prefers_well_reviewed():
    result = heuristic_analysis(heuristic_plan(QUERY), _products()[:3])
    assert result.source == "heuristic"
    assert result.best_index in (0, 1)
    assert "Overall Fit" in result.analyses[0].scores


def test_ui_agent_builds_valid_contract():
    plan = heuristic_plan(QUERY)
    products = _products()[:3]
    analysis = heuristic_analysis(plan, products)
    analysis.best_index = 2

    response = UIAgent().build(plan, products, analysis)

    assert isinstance(response, ResearchResponse)
    assert response.products[0].name == "C Grinder"  # recommended product first
    assert response.overall_recommendation.product_id == response.products[0].id
    assert response.request_summary.budget == 200
    chart_ids = [h.chart_id for h in response.visualization_hints]
    assert "overall_fit_comparison" in chart_ids
    assert "price_comparison" not in chart_ids  # one product has no price
    for hint in response.visualization_hints:
        assert len(hint.data.labels) == len(hint.data.datasets[0].data) == 3
    visualizations = {m.visualization for m in response.products[0].key_metrics}
    assert {"percentage_tile", "bar_graph", "star_rating"} <= visualizations
