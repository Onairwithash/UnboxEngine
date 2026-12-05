"""OrchestratorAgent: turns a natural-language need into a structured plan.

Output (:class:`ResearchPlan`): product type, budget, key attributes and the
keyword string the ResearchAgent will type into Amazon's search box.

If LM Studio is unreachable or returns junk, a deterministic heuristic parser
is used so the pipeline can still run.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from app.agents.local_llm_client import LLMError, LocalLLMClient
from app.tools.json_utils import parse_price

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Orchestrator of a product-research team.
Given a shopper's request, extract their intent and produce the best Amazon search keywords.
Respond with ONLY a JSON object:
{
  "product_type": "short singular category name, Title Case (e.g. Coffee Grinder)",
  "budget": 200,
  "key_attributes": ["quiet", "reliable", "espresso"],
  "search_keywords": "concise Amazon search string, 2-6 words, no price"
}
"budget" is the maximum price in USD as a number, or null if none was given.
"key_attributes" are 2-6 short lowercase qualities the shopper cares about."""

_BUDGET_RE = re.compile(
    r"(?:under|less than|below|max(?:imum)?|up to|<|budget(?: of)?|around|about)\s*\$?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?",
    re.IGNORECASE,
)
_DOLLAR_RE = re.compile(r"\$\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?", re.IGNORECASE)
_FILLER = {
    "i", "need", "want", "a", "an", "the", "for", "that", "is", "are", "and", "with", "looking",
    "find", "me", "some", "my", "to", "of", "it", "costs", "cost", "under", "less", "than",
    "below", "around", "about", "budget", "good", "best", "please", "can", "you", "something",
    "which", "should", "be", "in", "on", "up", "max", "maximum", "dollars", "usd", "really",
}
_ADJECTIVES = {
    "quiet", "reliable", "cheap", "affordable", "durable", "lightweight", "portable", "compact",
    "fast", "powerful", "wireless", "waterproof", "ergonomic", "premium", "budget", "silent",
    "comfortable", "bright", "long-lasting", "easy", "small", "large", "rugged", "stylish",
}


@dataclass
class ResearchPlan:
    query: str
    product_type: str
    budget: Optional[float]
    key_attributes: list[str] = field(default_factory=list)
    search_keywords: str = ""
    source: str = "llm"  # "llm" or "heuristic"


def _extract_budget(text: str) -> Optional[float]:
    for regex in (_BUDGET_RE, _DOLLAR_RE):
        match = regex.search(text)
        if match:
            value = parse_price(match.group(1))
            if value is not None and match.group(2):
                value *= 1000
            return value
    return None


def heuristic_plan(query: str) -> ResearchPlan:
    """Best-effort parse without an LLM."""
    budget = _extract_budget(query)
    cleaned = _BUDGET_RE.sub(" ", query)
    cleaned = _DOLLAR_RE.sub(" ", cleaned)
    words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z\-]+", cleaned.lower()) if w not in _FILLER]
    attributes = [w for w in words if w in _ADJECTIVES]
    nouns = [w for w in words if w not in _ADJECTIVES]
    keywords = " ".join(words[:6]) or query
    product_type = " ".join(nouns[-2:]).title() if nouns else "Product"
    return ResearchPlan(
        query=query,
        product_type=product_type,
        budget=budget,
        key_attributes=attributes[:6],
        search_keywords=keywords,
        source="heuristic",
    )


class OrchestratorAgent:
    def __init__(self, llm: Optional[LocalLLMClient]):
        self.llm = llm

    def plan(self, query: str) -> ResearchPlan:
        fallback = heuristic_plan(query)
        if self.llm is None:
            return fallback
        try:
            data = self.llm.chat_json(SYSTEM_PROMPT, f"Shopper request: {query}")
        except LLMError as exc:
            logger.warning("Orchestrator falling back to heuristics: %s", exc)
            return fallback
        if not isinstance(data, dict):
            return fallback

        product_type = str(data.get("product_type") or "").strip() or fallback.product_type
        budget = parse_price(data.get("budget"))
        if budget is None:
            budget = fallback.budget
        attributes = data.get("key_attributes") or []
        if not isinstance(attributes, list):
            attributes = []
        attributes = [str(a).strip().lower() for a in attributes if str(a).strip()][:6]
        keywords = str(data.get("search_keywords") or "").strip() or fallback.search_keywords

        return ResearchPlan(
            query=query,
            product_type=product_type,
            budget=budget,
            key_attributes=attributes or fallback.key_attributes,
            search_keywords=keywords,
            source="llm",
        )
