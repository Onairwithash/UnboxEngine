"""Canned response used when ``USE_MOCK_DATA=true``.

Lets frontend developers work on the UI without LM Studio, Chrome or network
access. The data is illustrative only (fictional products).
"""

from __future__ import annotations

from app.models import ResearchResponse

MOCK_RESPONSE = {
    "request_summary": {
        "product_type": "Coffee Grinder",
        "budget": 200,
        "key_attributes": ["quiet", "reliable", "espresso"],
    },
    "overall_recommendation": {
        "product_id": "prod_demo1",
        "summary_text": (
            "The Demo Burr Grinder Pro is the best overall choice: it is the quietest option "
            "in the set, grinds fine enough for espresso and has the strongest reliability record. "
            "(Mock data — set USE_MOCK_DATA=false to run real research.)"
        ),
    },
    "products": [
        {
            "id": "prod_demo1",
            "name": "Demo Burr Grinder Pro — 40 Grind Settings",
            "price": "$179.99",
            "image_url": "",
            "purchase_link": "",
            "source_site": "amazon",
            "rating": 4.7,
            "review_count": 8421,
            "pros": ["Very fine espresso grind", "Quiet conical burrs", "Proven reliability"],
            "cons": ["Bulky footprint"],
            "key_metrics": [
                {"label": "Overall Fit", "value": 92, "unit": "%", "visualization": "percentage_tile"},
                {"label": "Value for Money", "value": 81, "unit": "%", "visualization": "bar_graph"},
                {"label": "Quiet Score", "value": 88, "unit": "%", "visualization": "bar_graph"},
                {"label": "Customer Rating", "value": 4.7, "unit": "/5", "visualization": "star_rating"},
            ],
        },
        {
            "id": "prod_demo2",
            "name": "Sample Espresso Mill 2",
            "price": "$129.00",
            "image_url": "",
            "purchase_link": "",
            "source_site": "amazon",
            "rating": 4.4,
            "review_count": 2310,
            "pros": ["Great price", "Compact design"],
            "cons": ["Louder motor", "Plastic hopper"],
            "key_metrics": [
                {"label": "Overall Fit", "value": 78, "unit": "%", "visualization": "percentage_tile"},
                {"label": "Value for Money", "value": 90, "unit": "%", "visualization": "bar_graph"},
                {"label": "Quiet Score", "value": 55, "unit": "%", "visualization": "bar_graph"},
                {"label": "Customer Rating", "value": 4.4, "unit": "/5", "visualization": "star_rating"},
            ],
        },
        {
            "id": "prod_demo3",
            "name": "Placeholder Precision Grinder",
            "price": "$199.50",
            "image_url": "",
            "purchase_link": "",
            "source_site": "amazon",
            "rating": 4.5,
            "review_count": 640,
            "pros": ["Stepless adjustment", "Low retention"],
            "cons": ["At the top of the budget", "Fewer reviews"],
            "key_metrics": [
                {"label": "Overall Fit", "value": 84, "unit": "%", "visualization": "percentage_tile"},
                {"label": "Value for Money", "value": 70, "unit": "%", "visualization": "bar_graph"},
                {"label": "Quiet Score", "value": 74, "unit": "%", "visualization": "bar_graph"},
                {"label": "Customer Rating", "value": 4.5, "unit": "/5", "visualization": "star_rating"},
            ],
        },
    ],
    "visualization_hints": [
        {
            "chart_id": "quiet_score_comparison",
            "chart_type": "bar",
            "title": "Quiet Score (0-100)",
            "data": {
                "labels": ["Demo Burr Grinder Pro", "Sample Espresso Mill 2", "Placeholder Precision"],
                "datasets": [{"label": "Higher is quieter", "data": [88, 55, 74]}],
            },
        },
        {
            "chart_id": "price_comparison",
            "chart_type": "bar",
            "title": "Price (USD) — budget $200",
            "data": {
                "labels": ["Demo Burr Grinder Pro", "Sample Espresso Mill 2", "Placeholder Precision"],
                "datasets": [{"label": "Lower is cheaper", "data": [179.99, 129.0, 199.5]}],
            },
        },
    ],
}


def mock_response() -> ResearchResponse:
    return ResearchResponse.model_validate(MOCK_RESPONSE)
