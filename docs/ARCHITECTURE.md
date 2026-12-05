# Architecture

This document explains how Unbox Engine is put together, why it is built that way, and where to look when changing it.

## 1. System overview

```
┌──────────────────────────── Browser ────────────────────────────┐
│ React 18 app (frontend/)                                         │
│  SearchBox ─▶ useResearchStore (Zustand) ─▶ api/client.ts        │
│  ProgressPanel ◀── progress events     Results ◀── final JSON    │
└──────────────────────────────┬───────────────────────────────────┘
                               │ POST /research/stream (NDJSON)
                               ▼
┌──────────────────────── FastAPI (backend/) ──────────────────────┐
│ main.py ──▶ ResearchPipeline.run(query, progress=callback)       │
│                                                                   │
│  ① OrchestratorAgent ──────────────▶ LM Studio (text model)       │
│  ② ResearchAgent ─▶ VisionScraper ─▶ Selenium Chrome ─▶ Amazon     │
│                                  └─▶ LM Studio (vision model)     │
│  ③ AnalysisAgent ──────────────────▶ LM Studio (text model)       │
│  ④ UIAgent  (deterministic)                                       │
│                                                                   │
│  TTLCache (in-memory) · screenshots/ (debug artifacts)           │
└───────────────────────────────────────────────────────────────────┘
```

Three processes are involved at runtime:

1. **Frontend**: Vite dev server, or static files behind nginx in production.
2. **Backend**: FastAPI with uvicorn. It is stateless apart from an in-memory cache.
3. **External services**: the LM Studio server on the host (port 1234) and Chrome, either local or the `selenium/standalone-chrome` container.

## 2. Request lifecycle

1. The user submits a prompt. `useResearchStore.submit()` cancels any in-flight request and calls `researchStream()`.
2. `POST /research/stream` creates an `asyncio.Queue`. It runs `ResearchPipeline.run` in a worker thread, because Selenium and the OpenAI SDK block. Each stage's progress callback is moved onto the event loop with `call_soon_threadsafe` and streamed as one JSON line.
3. The pipeline runs:
   - **Orchestrator**: `plan = orchestrator.plan(query)` returns a `ResearchPlan`.
   - **Research**: `scraper.search_amazon(plan.search_keywords)` returns `RawProduct`s. The results are then de-duplicated and filtered by budget.
   - **Analysis**: returns an `AnalysisResult` with pros, cons, scores, best index and summary.
   - **UI**: `ui_agent.build(...)` returns a validated `ResearchResponse`.
4. The final `{"type":"result","data":...}` line is sent. The frontend stores it and renders `Results`.

`POST /research` runs the same pipeline without streaming, for scripts and other clients.

### Progress stages

| Stage | Emitted by | UI text |
|---|---|---|
| `orchestrating` | pipeline, before stage 1 | Analyzing request with local LLM... |
| `searching` | pipeline, before stage 2 | Searching Amazon for matching products... |
| `vision` | `VisionScraper`, after the screenshot and before vision extraction | Analyzing product pages with Vision AI... |
| `analyzing` | pipeline, before stage 3 | Comparing products against your needs... |
| `formatting` | pipeline, before stage 4 | Preparing your results... |
| `done` | pipeline, at the end or on a cache hit | Done |

The messages are defined in `STAGES` in `backend/app/agents/pipeline.py`, and the step list in `frontend/src/components/ProgressPanel.tsx` mirrors them.

## 3. The agents

### ① OrchestratorAgent (`agents/orchestrator.py`)
- **Input:** the raw query. **Output:** `ResearchPlan(product_type, budget, key_attributes, search_keywords, source)`.
- It prompts the text model for strict JSON. `extract_json` tolerates markdown fences, surrounding chatter and trailing commas.
- **Fallback:** `heuristic_plan()` parses the budget with a regex (`under $200`, `less than 1.5k`, `$300`), takes known adjectives as attributes and uses the remaining words as keywords. Fields missing from the LLM reply are filled in from the heuristic.

### ② ResearchAgent (`agents/research.py`) + VisionScraper (`tools/vision_scraper.py`)

The scraper is the most complex part of the system:

1. **Driver:** `webdriver.Remote` if `SELENIUM_REMOTE_URL` is set, otherwise local Chrome (`CHROME_DRIVER_PATH`, then webdriver-manager, then Selenium Manager). Each session gets a randomly chosen user agent and window size, has the automation banner and the `AutomationControlled` Blink feature disabled, and has `navigator.webdriver` masked through CDP.
2. **Navigation:** the scraper opens the homepage and dismisses popups. It clicks the search box and types the query at a variable speed (50–180 ms per keystroke), then presses Enter. If the search box is missing, it goes straight to `/s?k=...`. It then waits for `div[data-component-type='s-search-result']`. A timeout raises `ScraperError`, which usually means a CAPTCHA or a layout change.
3. **Reading behaviour:** it scrolls down in 2–4 steps with pauses, then back to the top, so the first screen of results is what gets captured.
4. **Screenshot:** a PNG of the viewport, scaled down to at most 1600 px wide so local vision models stay fast.
5. **Vision extraction (primary):** the screenshot and a strict JSON prompt are sent to `VISION_MODEL`, which returns name, price, rating, review count and sponsored flag per visible card.
6. **DOM extraction (secondary):** the scraper reads every result card's ASIN, product URL, image URL, price, rating and review count. A screenshot cannot contain URLs, so this is the only source of links and images.
7. **Merge:** each vision product is matched to the most similar DOM card by `difflib` ratio, with a threshold of 0.45. The DOM supplies the link and image and fills any null fields, and the longer of the two titles is kept. The `method` is recorded as `vision+dom`, `vision` or `dom`, the last one when vision failed.
8. **Artifacts:** `amazon_{slug}_{timestamp}.png` and `.json` are written to `SCREENSHOT_DIR`, even when the scrape fails.

`ResearchAgent.filter_products` removes duplicate titles and drops products over budget. Products with an unknown price are kept but ranked after the priced ones. If filtering would leave nothing, the unfiltered list is returned.

### ③ AnalysisAgent (`agents/analysis.py`)
- It sends the plan and a compact JSON table of the products, and asks for per-product `pros`, `cons` and `scores`, plus `best_index` and `summary`.
- `scores` must include **Overall Fit** and **Value for Money**, plus one `<Attribute> Score` per key attribute. Values are clamped to the 0–100 range.
- The LLM output is laid **over** the heuristic analysis, so a product the model skipped still gets data. Invalid indices are ignored.
- **Fallback:** `heuristic_analysis()` scores products on rating (55%), review-count confidence on a log scale (25%) and value against the budget (20%).

### ④ UIAgent (`agents/ui_agent.py`)
This stage is deliberately **deterministic**. The brief suggested the LLM could format the final JSON, but small local models often produce JSON that breaks the schema. All the language work is already done in ③, so this stage only has to:
- assign stable ids: `prod_` plus the first 6 hex characters of the SHA-1 of the ASIN or link
- map scores to visualisations: Overall Fit becomes `percentage_tile`, other scores become `bar_graph`, and the star rating becomes `star_rating`
- move the recommended product to the front
- build up to 3 score charts from the metrics every product shares, plus a price chart when every product has a price

## 4. LM Studio integration (`agents/local_llm_client.py`)

- LM Studio exposes an OpenAI-compatible API, so the official `openai` SDK is used with `base_url` overridden.
- Two cached clients exist, `get_text_client()` and `get_vision_client()`, which can point at different servers or models.
- Images are sent as `data:image/png;base64,...` in an `image_url` content part. This is the OpenAI vision message format, which LM Studio supports for vision-capable models.
- Every failure is turned into `LLMError`, which the agents catch to fall back to heuristics.

## 5. Error handling strategy

| Failure | Behaviour |
|---|---|
| LM Studio down or model not loaded | Orchestrator and Analysis use heuristics. Vision fails, so the scraper uses DOM-only extraction. The summary text states that the heuristic fallback was used. |
| Vision returns junk | DOM-only extraction (`method: "dom"`) |
| Amazon CAPTCHA / layout change / no results | `ScraperError` becomes HTTP **502**, or an `error` event on the stream. A screenshot is saved. |
| Unexpected exception | HTTP **500** with the message. The full traceback is logged. |
| Invalid request (query shorter than 3 or longer than 500 characters) | HTTP **422** (FastAPI validation) |

## 6. Frontend

- **State:** one Zustand store (`store/useResearchStore.ts`) holds `status` (`idle | loading | success | error`), the current `stage`, the `completedStages`, the `result` and the `error`. Components select narrow slices of it.
- **Animation:** `SearchBox` renders in a `hero` variant on the landing page and a `compact` variant in the header. Both share `layoutId="search-box"` inside a `LayoutGroup`, so Framer Motion animates the box shrinking into the header. Tiles enter with staggered springs, and metric bars and rings animate from 0.
- **Visualisation:** `MetricView` switches on `metric.visualization`. `ComparisonCharts` renders each `visualization_hint` as a horizontal Recharts bar chart and highlights the best value, which is the lowest for price and the highest otherwise.
- **API base URL:** `VITE_API_URL`, falling back to `/api`, which nginx proxies to the backend in production.

## 7. Performance

- **Cache:** `TTLCache` in `pipeline.py` stores responses keyed by the normalised query, for `CACHE_TTL_SECONDS` (default 15 min, max 64 entries). The cache is per process, so it is not shared between uvicorn workers.
- **Concurrency:** each request runs in its own thread with its own browser. The Selenium container allows 2 parallel sessions (`SE_NODE_MAX_SESSIONS`).
- **Typical latency:** 30–90 s. Most of it is browser navigation with human-like delays and the vision model call, so model size matters most.

## 8. Known limitations and next steps

- Only Amazon.com (US) is supported. `VisionScraper` is structured so other retailers can be added; see [DEVELOPMENT.md](DEVELOPMENT.md#adding-a-retailer).
- Only the first screen of search results is read. Product detail and review pages are not visited yet.
- Scores come from listing data and the model's general knowledge. They are not measured values such as decibels.
- The cache is in memory only.
