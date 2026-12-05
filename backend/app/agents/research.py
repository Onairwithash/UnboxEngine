"""ResearchAgent: gathers raw product data using the vision scraper."""

from __future__ import annotations

import logging
from typing import Callable, Optional

from app.agents.orchestrator import ResearchPlan
from app.models import RawProduct
from app.tools.vision_scraper import ScrapeResult, VisionScraper

logger = logging.getLogger(__name__)


class ResearchAgent:
    def __init__(self, scraper: VisionScraper):
        self.scraper = scraper

    def research(
        self,
        plan: ResearchPlan,
        max_products: Optional[int] = None,
        on_stage: Optional[Callable[[str], None]] = None,
    ) -> tuple[list[RawProduct], ScrapeResult]:
        result = self.scraper.search_amazon(plan.search_keywords, max_products=max_products, on_stage=on_stage)
        products = self.filter_products(result.products, plan.budget)
        logger.info(
            "Research found %d products (%d after budget filter) via %s",
            len(result.products),
            len(products),
            result.method,
        )
        return products, result

    @staticmethod
    def filter_products(products: list[RawProduct], budget: Optional[float]) -> list[RawProduct]:
        """Drop duplicates and over-budget items.

        Products with an unknown price are kept (but ranked after priced ones).
        If the budget filter would remove everything, the unfiltered list is
        returned so the user still sees *something* (Analysis notes the overage).
        """
        seen: set[str] = set()
        unique: list[RawProduct] = []
        for p in products:
            key = p.name.lower()[:80]
            if key in seen:
                continue
            seen.add(key)
            unique.append(p)

        if budget is None:
            return unique

        within = [p for p in unique if p.price is not None and p.price <= budget]
        unknown = [p for p in unique if p.price is None]
        filtered = within + unknown
        return filtered or unique
