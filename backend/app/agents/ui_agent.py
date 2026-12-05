"""UIAgent: shapes analysis output into the frontend's API contract.

This step is intentionally deterministic: it assembles the response defined in
``app.models.ResearchResponse`` (section 4 of the brief), chooses how each
metric is visualised and builds the comparison charts. Keeping it free of LLM
calls guarantees the frontend always receives schema-valid JSON — the
language-heavy work (pros, cons, scores, summary) has already been done by the
LLM in the AnalysisAgent.
"""

from __future__ import annotations

import hashlib
from typing import Optional

from app.agents.analysis import AnalysisResult
from app.agents.orchestrator import ResearchPlan
from app.models import (
    ChartData,
    ChartDataset,
    KeyMetric,
    OverallRecommendation,
    Product,
    RawProduct,
    RequestSummary,
    ResearchResponse,
    VisualizationHint,
)

MAX_CHARTS = 3
CHART_LABEL_LENGTH = 28


def product_id(raw: RawProduct, index: int) -> str:
    seed = raw.extra.get("asin") or raw.purchase_link or f"{raw.name}-{index}"
    return "prod_" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:6]


def _short(name: str) -> str:
    return name if len(name) <= CHART_LABEL_LENGTH else name[: CHART_LABEL_LENGTH - 1].rstrip() + "…"


def _chart_id(label: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in label.lower()).strip("_") + "_comparison"


class UIAgent:
    def build(
        self,
        plan: ResearchPlan,
        products: list[RawProduct],
        analysis: AnalysisResult,
    ) -> ResearchResponse:
        api_products: list[Product] = []
        for i, raw in enumerate(products):
            a = analysis.analyses[i] if i < len(analysis.analyses) else None
            metrics: list[KeyMetric] = []
            if a:
                for label, value in a.scores.items():
                    metrics.append(
                        KeyMetric(
                            label=label,
                            value=value,
                            unit="%",
                            visualization="percentage_tile" if label == "Overall Fit" else "bar_graph",
                        )
                    )
            if raw.rating is not None:
                metrics.append(KeyMetric(label="Customer Rating", value=raw.rating, unit="/5", visualization="star_rating"))

            api_products.append(
                Product(
                    id=product_id(raw, i),
                    name=raw.name,
                    price=raw.price_text or "N/A",
                    image_url=raw.image_url,
                    purchase_link=raw.purchase_link,
                    source_site=raw.source_site,
                    rating=raw.rating,
                    review_count=raw.review_count,
                    pros=a.pros if a else [],
                    cons=a.cons if a else [],
                    key_metrics=metrics,
                )
            )

        # Put the recommended product first.
        best_id: Optional[str] = None
        if 0 <= analysis.best_index < len(api_products):
            best = api_products.pop(analysis.best_index)
            api_products.insert(0, best)
            best_id = best.id

        return ResearchResponse(
            request_summary=RequestSummary(
                product_type=plan.product_type,
                budget=plan.budget,
                key_attributes=plan.key_attributes,
            ),
            overall_recommendation=OverallRecommendation(product_id=best_id, summary_text=analysis.summary),
            products=api_products,
            visualization_hints=self.build_charts(api_products, products, plan),
        )

    @staticmethod
    def build_charts(api_products: list[Product], raw_products: list[RawProduct], plan: ResearchPlan) -> list[VisualizationHint]:
        if len(api_products) < 2:
            return []
        hints: list[VisualizationHint] = []
        labels = [_short(p.name) for p in api_products]

        # Metrics that every product has, in first-seen order (skip star rating; charted separately).
        common: Optional[list[str]] = None
        for p in api_products:
            names = [m.label for m in p.key_metrics if m.visualization != "star_rating"]
            common = names if common is None else [n for n in common if n in names]
        for label in (common or [])[:MAX_CHARTS]:
            values = [next(m.value for m in p.key_metrics if m.label == label) for p in api_products]
            hints.append(
                VisualizationHint(
                    chart_id=_chart_id(label),
                    chart_type="bar",
                    title=f"{label} (0-100)",
                    data=ChartData(labels=labels, datasets=[ChartDataset(label="Higher is better", data=values)]),
                )
            )

        price_pairs = [(lbl, p) for lbl, p in zip(labels, api_products)]
        prices = []
        for lbl, p in price_pairs:
            raw = next((r for r in raw_products if r.name == p.name), None)
            prices.append(raw.price if raw and raw.price is not None else None)
        if all(v is not None for v in prices):
            title = "Price (USD)" + (f" — budget ${plan.budget:,.0f}" if plan.budget else "")
            hints.append(
                VisualizationHint(
                    chart_id="price_comparison",
                    chart_type="bar",
                    title=title,
                    data=ChartData(labels=labels, datasets=[ChartDataset(label="Lower is cheaper", data=prices)]),
                )
            )
        return hints
