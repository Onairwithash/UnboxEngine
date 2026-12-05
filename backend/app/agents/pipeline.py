"""The research pipeline: API -> Orchestrator -> Research -> Analysis -> UI.

:class:`ResearchPipeline` wires the agents together and reports progress through
an optional callback, which the streaming endpoint forwards to the browser so
the UI can show "Analyzing request with local LLM..." style status text.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Optional

from app.agents.analysis import AnalysisAgent
from app.agents.local_llm_client import LocalLLMClient, get_text_client
from app.agents.orchestrator import OrchestratorAgent
from app.agents.research import ResearchAgent
from app.agents.ui_agent import UIAgent
from app.config import Settings, get_settings
from app.models import ResearchResponse
from app.tools.vision_scraper import VisionScraper

logger = logging.getLogger(__name__)

# (stage, message) -> None
ProgressCallback = Callable[[str, str], None]

STAGES = {
    "orchestrating": "Analyzing request with local LLM...",
    "searching": "Searching Amazon for matching products...",
    "vision": "Analyzing product pages with Vision AI...",
    "analyzing": "Comparing products against your needs...",
    "formatting": "Preparing your results...",
    "done": "Done",
}


class TTLCache:
    """Tiny thread-safe in-memory cache keyed by normalised query."""

    def __init__(self, ttl_seconds: int, max_items: int = 64):
        self.ttl = ttl_seconds
        self.max_items = max_items
        self._data: dict[str, tuple[float, ResearchResponse]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def key(query: str, max_products: Optional[int]) -> str:
        return f"{' '.join(query.lower().split())}|{max_products or ''}"

    def get(self, key: str) -> Optional[ResearchResponse]:
        if self.ttl <= 0:
            return None
        with self._lock:
            entry = self._data.get(key)
            if not entry:
                return None
            stored_at, value = entry
            if time.monotonic() - stored_at > self.ttl:
                self._data.pop(key, None)
                return None
            return value

    def set(self, key: str, value: ResearchResponse) -> None:
        if self.ttl <= 0:
            return
        with self._lock:
            if len(self._data) >= self.max_items:
                oldest = min(self._data, key=lambda k: self._data[k][0])
                self._data.pop(oldest, None)
            self._data[key] = (time.monotonic(), value)


class ResearchPipeline:
    def __init__(
        self,
        settings: Optional[Settings] = None,
        *,
        llm: Optional[LocalLLMClient] = None,
        scraper: Optional[VisionScraper] = None,
    ):
        self.settings = settings or get_settings()
        llm = llm if llm is not None else get_text_client()
        self.orchestrator = OrchestratorAgent(llm)
        self.research_agent = ResearchAgent(scraper or VisionScraper(self.settings))
        self.analysis_agent = AnalysisAgent(llm)
        self.ui_agent = UIAgent()
        self.cache = TTLCache(self.settings.cache_ttl_seconds)

    def run(
        self,
        query: str,
        max_products: Optional[int] = None,
        progress: Optional[ProgressCallback] = None,
    ) -> ResearchResponse:
        def report(stage: str) -> None:
            if progress:
                progress(stage, STAGES[stage])

        cache_key = TTLCache.key(query, max_products)
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.info("Cache hit for %r", query)
            report("done")
            return cached

        started = time.monotonic()
        report("orchestrating")
        plan = self.orchestrator.plan(query)
        logger.info("Plan (%s): %s", plan.source, plan)

        report("searching")
        products, scrape = self.research_agent.research(plan, max_products=max_products, on_stage=report)

        report("analyzing")
        analysis = self.analysis_agent.analyze(plan, products)

        report("formatting")
        response = self.ui_agent.build(plan, products, analysis)
        logger.info(
            "Research for %r finished in %.1fs (scrape=%s, analysis=%s)",
            query,
            time.monotonic() - started,
            scrape.method,
            analysis.source,
        )
        self.cache.set(cache_key, response)
        report("done")
        return response
