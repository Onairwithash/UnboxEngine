"""AnalysisAgent: evaluates scraped products against the shopper's needs.

The LLM receives the plan plus compact product data and returns, per product,
pros, cons and 0-100 scores for a small set of metrics. It also picks the best
overall product and explains why.

A deterministic fallback (based on rating, review volume and price vs budget)
keeps the pipeline working when the LLM is unavailable.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass, field
from typing import Optional

from app.agents.local_llm_client import LLMError, LocalLLMClient
from app.agents.orchestrator import ResearchPlan
from app.models import RawProduct

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a meticulous product analyst.
You receive a shopper's needs and a list of products scraped from Amazon (name, price, star rating, review count).
Judge each product ONLY from that data plus well-established general knowledge of the brand/model.
Respond with ONLY a JSON object:
{
  "products": [
    {
      "index": 0,
      "pros": ["short phrase", "..."],
      "cons": ["short phrase", "..."],
      "scores": {"Overall Fit": 0-100, "Value for Money": 0-100, "<attribute score>": 0-100}
    }
  ],
  "best_index": 0,
  "summary": "2-3 sentences recommending the best product and why, referencing the shopper's priorities."
}
Rules:
- Give 2-4 pros and 1-3 cons per product.
- "scores" MUST include "Overall Fit" and "Value for Money", plus one score per key attribute named "<Attribute> Score" (e.g. "Quiet Score").
- Use integers. Be discriminating: do not give every product the same score."""


@dataclass
class ProductAnalysis:
    pros: list[str] = field(default_factory=list)
    cons: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    analyses: list[ProductAnalysis]
    best_index: int
    summary: str
    source: str = "llm"


def _clamp(value, lo: float = 0, hi: float = 100) -> Optional[float]:
    try:
        return max(lo, min(hi, float(value)))
    except (TypeError, ValueError):
        return None


def _product_payload(products: list[RawProduct]) -> str:
    rows = [
        {
            "index": i,
            "name": p.name[:160],
            "price": p.price,
            "rating": p.rating,
            "review_count": p.review_count,
            "sponsored": p.sponsored,
        }
        for i, p in enumerate(products)
    ]
    return json.dumps(rows, indent=1)


class AnalysisAgent:
    def __init__(self, llm: Optional[LocalLLMClient]):
        self.llm = llm

    def analyze(self, plan: ResearchPlan, products: list[RawProduct]) -> AnalysisResult:
        if not products:
            return AnalysisResult([], -1, "No products were found for this request.", source="none")
        if self.llm is not None:
            try:
                return self._analyze_with_llm(plan, products)
            except (LLMError, ValueError, TypeError) as exc:
                logger.warning("Analysis falling back to heuristics: %s", exc)
        return heuristic_analysis(plan, products)

    def _analyze_with_llm(self, plan: ResearchPlan, products: list[RawProduct]) -> AnalysisResult:
        user_prompt = (
            f"Shopper request: {plan.query}\n"
            f"Product type: {plan.product_type}\n"
            f"Budget (USD): {plan.budget if plan.budget is not None else 'not specified'}\n"
            f"Key attributes: {', '.join(plan.key_attributes) or 'none specified'}\n\n"
            f"Products:\n{_product_payload(products)}"
        )
        data = self.llm.chat_json(SYSTEM_PROMPT, user_prompt, max_tokens=3000)
        if not isinstance(data, dict) or not isinstance(data.get("products"), list):
            raise ValueError("Analysis JSON missing 'products' list")

        fallback = heuristic_analysis(plan, products)
        analyses = [ProductAnalysis(**vars(a)) for a in fallback.analyses]

        for entry in data["products"]:
            if not isinstance(entry, dict):
                continue
            try:
                idx = int(entry.get("index"))
            except (TypeError, ValueError):
                continue
            if not 0 <= idx < len(products):
                continue
            target = analyses[idx]
            pros = [str(x).strip() for x in entry.get("pros") or [] if str(x).strip()]
            cons = [str(x).strip() for x in entry.get("cons") or [] if str(x).strip()]
            if pros:
                target.pros = pros[:4]
            if cons:
                target.cons = cons[:3]
            scores = entry.get("scores")
            if isinstance(scores, dict):
                cleaned = {str(k).strip(): _clamp(v) for k, v in scores.items()}
                cleaned = {k: round(v) for k, v in cleaned.items() if k and v is not None}
                if cleaned:
                    target.scores = cleaned

        try:
            best_index = int(data.get("best_index"))
        except (TypeError, ValueError):
            best_index = fallback.best_index
        if not 0 <= best_index < len(products):
            best_index = fallback.best_index

        summary = str(data.get("summary") or "").strip() or fallback.summary
        return AnalysisResult(analyses, best_index, summary, source="llm")


def heuristic_analysis(plan: ResearchPlan, products: list[RawProduct]) -> AnalysisResult:
    """Score products from rating, review volume and price alone."""
    priced = [p.price for p in products if p.price]
    max_price = max(priced) if priced else None
    analyses: list[ProductAnalysis] = []
    overall: list[float] = []

    for p in products:
        rating_score = (p.rating / 5 * 100) if p.rating else 60
        volume = math.log10((p.review_count or 0) + 1)  # 0..~5
        confidence = min(100, volume / 4.5 * 100)
        if p.price and plan.budget:
            value = max(0, min(100, 110 - (p.price / plan.budget) * 60 + (rating_score - 80) * 0.5))
        elif p.price and max_price:
            value = max(0, min(100, 100 - (p.price / max_price) * 40 + (rating_score - 80) * 0.5))
        else:
            value = 50
        fit = 0.55 * rating_score + 0.25 * confidence + 0.20 * value
        overall.append(fit)

        pros, cons = [], []
        if p.rating and p.rating >= 4.5:
            pros.append(f"Excellent {p.rating:.1f}★ customer rating")
        elif p.rating and p.rating >= 4.0:
            pros.append(f"Solid {p.rating:.1f}★ customer rating")
        elif p.rating:
            cons.append(f"Below-average {p.rating:.1f}★ rating")
        if p.review_count and p.review_count >= 1000:
            pros.append(f"Proven by {p.review_count:,} reviews")
        elif not p.review_count or p.review_count < 50:
            cons.append("Few reviews — limited track record")
        if p.price and plan.budget:
            if p.price <= plan.budget * 0.75:
                pros.append("Comfortably under budget")
            elif p.price > plan.budget:
                cons.append("Over your stated budget")
        if p.sponsored:
            cons.append("Sponsored placement")
        if not pros:
            pros.append("Matches your search")

        scores = {"Overall Fit": round(fit), "Value for Money": round(value), "Review Confidence": round(confidence)}
        analyses.append(ProductAnalysis(pros=pros, cons=cons, scores=scores))

    best_index = max(range(len(products)), key=lambda i: overall[i])
    best = products[best_index]
    summary = (
        f"{best.name[:90]} stands out for its combination of customer rating"
        f"{f' ({best.rating:.1f}★)' if best.rating else ''} and price"
        f"{f' ({best.price_text})' if best.price else ''}. "
        "This recommendation was produced by the heuristic fallback because the local LLM was unavailable."
    )
    return AnalysisResult(analyses, best_index, summary, source="heuristic")
