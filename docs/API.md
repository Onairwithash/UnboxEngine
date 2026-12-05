# API Reference

Base URL: `http://localhost:8001` (dev), `http://localhost:8000` (prod container), or `/api` behind the production nginx. When the backend is running, interactive OpenAPI docs are available at `/docs`.

The contract is defined in three places, which **must stay in sync**:

| Where | Role |
|---|---|
| `backend/app/models.py` | Source of truth (Pydantic validates every response) |
| `frontend/src/types.ts` | TypeScript mirror used by the UI |
| this file | Human documentation |

---

## `GET /health`

This endpoint reports whether the backend is running and whether LM Studio can be reached.

```json
{
  "status": "ok",
  "version": "0.1.0",
  "mock_mode": false,
  "lm_studio": { "url": "http://localhost:1234/v1", "reachable": true },
  "vision": { "url": "http://localhost:1234/v1", "model": "local-model" },
  "selenium": { "remote_url": null, "headless": true }
}
```

## `POST /research`

This endpoint runs the full pipeline and returns the result when it finishes, which typically takes 30–90 s.

### Request

```json
{ "query": "I need a quiet, reliable coffee grinder for espresso that costs less than $200.", "max_products": 6 }
```

| Field | Type | Rules |
|---|---|---|
| `query` | string | required, 3–500 characters |
| `max_products` | int | optional, 1–20. Defaults to `SCRAPING_MAX_PRODUCTS`. |

### Response `200`

```json
{
  "request_summary": {
    "product_type": "Coffee Grinder",
    "budget": 200,
    "key_attributes": ["quiet", "reliable", "espresso"]
  },
  "overall_recommendation": {
    "product_id": "prod_bdf8a1",
    "summary_text": "The Baratza Encore ESP is the best overall choice..."
  },
  "products": [
    {
      "id": "prod_bdf8a1",
      "name": "Baratza Encore ESP Coffee Grinder",
      "price": "$199.95",
      "image_url": "https://m.media-amazon.com/images/I/....jpg",
      "purchase_link": "https://www.amazon.com/dp/B0XXXXXXX",
      "source_site": "amazon",
      "rating": 4.6,
      "review_count": 12345,
      "pros": ["Excellent grind consistency", "Proven long-term reliability"],
      "cons": ["Louder than some competitors"],
      "key_metrics": [
        { "label": "Overall Fit", "value": 92, "unit": "%", "visualization": "percentage_tile" },
        { "label": "Value for Money", "value": 81, "unit": "%", "visualization": "bar_graph" },
        { "label": "Quiet Score", "value": 64, "unit": "%", "visualization": "bar_graph" },
        { "label": "Customer Rating", "value": 4.6, "unit": "/5", "visualization": "star_rating" }
      ]
    }
  ],
  "visualization_hints": [
    {
      "chart_id": "quiet_score_comparison",
      "chart_type": "bar",
      "title": "Quiet Score (0-100)",
      "data": {
        "labels": ["Baratza Encore ESP Coffee…", "Fellow Opus Conical Burr…"],
        "datasets": [{ "label": "Higher is better", "data": [64, 88] }]
      }
    }
  ]
}
```

#### Field notes

- **`products`** is ordered with the recommended product first.
- **`price`** is a display string. It is `"N/A"` when the price could not be read.
- **`budget`** is a number or `null`.
- **`rating`** and **`review_count`** are additions to the original brief. They are optional and may be `null`.
- **`key_metrics[].visualization`** tells the UI how to draw the metric:

  | Value | Rendered as | Value range |
  |---|---|---|
  | `percentage_tile` | progress ring in the tile corner | 0–100 |
  | `bar_graph` | horizontal bar | 0–100 when `unit` is `%` |
  | `star_rating` | 5-star meter | 0–5 |
  | `text` | label and value | any |

- **`visualization_hints`** contains up to 3 score charts, built from metrics every product shares, plus `price_comparison` when every product has a price. The list is empty when there are fewer than 2 products. `chart_id` is `<metric_slug>_comparison`.

### Errors

| Status | When | Body |
|---|---|---|
| 422 | Invalid request body | FastAPI validation detail |
| 502 | The scraper extracted no products (CAPTCHA, layout change, empty results) | `{"detail": "No products could be extracted from Amazon. ..."}` |
| 500 | Unexpected failure | `{"detail": "Research failed: ..."}` |

## `POST /research/stream`

This endpoint takes the same request body as `/research`. The response is `application/x-ndjson`: one JSON object per line, ending with either a `result` or an `error` line.

```
{"type": "progress", "stage": "orchestrating", "message": "Analyzing request with local LLM..."}
{"type": "progress", "stage": "searching", "message": "Searching Amazon for matching products..."}
{"type": "progress", "stage": "vision", "message": "Analyzing product pages with Vision AI..."}
{"type": "progress", "stage": "analyzing", "message": "Comparing products against your needs..."}
{"type": "progress", "stage": "formatting", "message": "Preparing your results..."}
{"type": "progress", "stage": "done", "message": "Done"}
{"type": "result", "data": { ...same object as POST /research... }}
```

On failure the stream ends with:

```
{"type": "error", "message": "No products could be extracted from Amazon. ...", "status": 502}
```

The HTTP status of a stream is always `200` once streaming starts. Read `type` and `status` from the final line to tell success from failure.

A cache hit sends only the `done` event, followed by the `result`.

### Example (PowerShell)

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8001/research -ContentType 'application/json' -Body '{"query":"quiet espresso grinder under $200"}'
```

### Example (curl)

```bash
curl -N -X POST http://localhost:8001/research/stream \
  -H "Content-Type: application/json" \
  -d '{"query": "quiet espresso grinder under $200"}'
```

## Changing the contract

1. Update the Pydantic model in `backend/app/models.py`.
2. Update `backend/app/agents/ui_agent.py` (and `mock_data.py`) to produce the new field.
3. Mirror the change in `frontend/src/types.ts` and use it in the components.
4. Update this file and the assertions in `backend/tests/test_research_endpoint.py`.
5. Tick "Contract changed" in the PR template.
