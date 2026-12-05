"""Pydantic models describing the public API contract.

These models mirror section 4 of the project brief exactly. The frontend's
TypeScript types in ``frontend/src/types.ts`` must be kept in sync with them.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Visualization = Literal["percentage_tile", "bar_graph", "star_rating", "text"]


# --------------------------------------------------------------------------- #
# Request
# --------------------------------------------------------------------------- #
class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500, description="Natural-language product need.")
    max_products: Optional[int] = Field(None, ge=1, le=20, description="Override for the number of products.")


# --------------------------------------------------------------------------- #
# Response
# --------------------------------------------------------------------------- #
class RequestSummary(BaseModel):
    product_type: str
    budget: Optional[float] = None
    key_attributes: list[str] = Field(default_factory=list)


class OverallRecommendation(BaseModel):
    product_id: Optional[str] = None
    summary_text: str


class KeyMetric(BaseModel):
    label: str
    value: float
    unit: str = ""
    visualization: Visualization = "bar_graph"


class Product(BaseModel):
    id: str
    name: str
    price: str
    image_url: str = ""
    purchase_link: str = ""
    source_site: str = "amazon"
    rating: Optional[float] = None
    review_count: Optional[int] = None
    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)
    key_metrics: list[KeyMetric] = Field(default_factory=list)


class ChartDataset(BaseModel):
    label: str
    data: list[float]


class ChartData(BaseModel):
    labels: list[str]
    datasets: list[ChartDataset]


class VisualizationHint(BaseModel):
    chart_id: str
    chart_type: Literal["bar", "radar", "line"] = "bar"
    title: str
    data: ChartData


class ResearchResponse(BaseModel):
    request_summary: RequestSummary
    overall_recommendation: OverallRecommendation
    products: list[Product]
    visualization_hints: list[VisualizationHint] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Internal: raw scraper output (not part of the public contract)
# --------------------------------------------------------------------------- #
class RawProduct(BaseModel):
    """A product as extracted by the scraper, before analysis."""

    name: str
    price: Optional[float] = None
    price_text: str = ""
    rating: Optional[float] = None
    review_count: Optional[int] = None
    image_url: str = ""
    purchase_link: str = ""
    source_site: str = "amazon"
    sponsored: bool = False
    extra: dict = Field(default_factory=dict)
