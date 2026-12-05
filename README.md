# Unbox Engine

**An AI product researcher that runs on your own machine.** Describe what you need in plain language — *"a quiet, reliable coffee grinder for espresso under $200"* — and a team of AI agents researches Amazon, reads the results page with a vision model, compares the options against your priorities and presents them as interactive tiles and charts.

All language and vision inference runs locally through **[LM Studio](https://lmstudio.ai/)**. No cloud AI APIs are used.

```
 You ──▶ React UI ──▶ FastAPI ──▶ Orchestrator ──▶ Research ──▶ Analysis ──▶ UI Agent ──▶ JSON ──▶ tiles + charts
                                   (LM Studio)    (Selenium +    (LM Studio)  (formatting)
                                                   Vision AI)
```

---

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [Quick start](#quick-start)
  - [Prerequisites](#prerequisites)
  - [Option A — run locally (no Docker)](#option-a--run-locally-no-docker)
  - [Option B — Docker](#option-b--docker)
  - [Mock mode (no LM Studio needed)](#mock-mode-no-lm-studio-needed)
- [Configuration](#configuration)
- [Testing](#testing)
- [Debugging a scrape](#debugging-a-scrape)
- [Further documentation](#further-documentation)
- [Responsible use](#responsible-use)

---

## Features

- **Natural-language search** — one prompt box; the OrchestratorAgent extracts product type, budget and key attributes and writes the search keywords.
- **Vision-based scraping** — Selenium drives a real Chrome browser through Amazon like a person would; a local vision model (e.g. Gemma 3) reads the screenshot of the results page. The DOM is read too, for product links and images, and as a fallback.
- **Local LLM analysis** — pros, cons and 0–100 scores per product (Overall Fit, Value for Money, and one score per attribute you care about), plus a written recommendation.
- **Graceful degradation** — if LM Studio is unreachable, heuristic fallbacks keep every stage working, and the response says so.
- **Live progress** — the `/research/stream` endpoint streams each pipeline stage to the UI as it happens.
- **Polished UI** — React 18 + TypeScript, Tailwind CSS, Framer Motion (the prompt box animates into the header), Recharts comparison charts, Zustand state.
- **Debuggable** — every scrape saves a timestamped screenshot and JSON log (`amazon_{query}_{timestamp}.png/.json`).
- **Docker** — dev (hot reload) and production (nginx) stacks with a Selenium Chrome container.

## How it works

| Stage | Component | What it does | Uses |
|---|---|---|---|
| 1 | **OrchestratorAgent** — `backend/app/agents/orchestrator.py` | Turns the request into `{product_type, budget, key_attributes, search_keywords}` | LM Studio text model (regex heuristic fallback) |
| 2 | **ResearchAgent** — `backend/app/agents/research.py` | Runs the scraper, removes duplicates and over-budget items | `VisionScraper` |
| 2a | **VisionScraper** — `backend/app/tools/vision_scraper.py` | Opens Amazon, types the query, scrolls, takes a screenshot, extracts products with the vision model, merges in links and images from the DOM | Selenium + LM Studio vision model |
| 3 | **AnalysisAgent** — `backend/app/agents/analysis.py` | Pros, cons, scores, best pick and summary | LM Studio text model (rating/price heuristic fallback) |
| 4 | **UIAgent** — `backend/app/agents/ui_agent.py` | Builds the schema-valid response: puts the best pick first, picks visualisations, builds comparison charts | Deterministic code |

The response shape is defined in [`docs/API.md`](docs/API.md) and enforced by Pydantic models in `backend/app/models.py`. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full design.

## Repository layout

```
.
├── backend/                    FastAPI service (Python 3.11+)
│   ├── app/
│   │   ├── main.py             HTTP endpoints: /health, /research, /research/stream
│   │   ├── config.py           Settings loaded from environment / backend/.env
│   │   ├── models.py           Pydantic models = the API contract
│   │   ├── mock_data.py        Canned response for USE_MOCK_DATA=true
│   │   ├── agents/
│   │   │   ├── local_llm_client.py   OpenAI SDK pointed at LM Studio (text + vision)
│   │   │   ├── orchestrator.py       Stage 1
│   │   │   ├── research.py           Stage 2
│   │   │   ├── analysis.py           Stage 3
│   │   │   ├── ui_agent.py           Stage 4
│   │   │   └── pipeline.py           Wires the stages together, progress events, cache
│   │   └── tools/
│   │       ├── vision_scraper.py     Selenium + Vision AI Amazon scraper
│   │       └── json_utils.py         Tolerant JSON/price parsing for LLM output
│   ├── tests/                  pytest suite (browser and LLM are mocked)
│   ├── test_scraper.py         Manual real-world scraper smoke test
│   ├── requirements.txt        Runtime dependencies
│   ├── requirements-dev.txt    + pytest, httpx
│   └── .env.example            Every configuration option, documented
├── frontend/                   React 18 + TypeScript + Vite
│   └── src/
│       ├── App.tsx             Landing ⇄ results layout
│       ├── api/client.ts       fetch wrappers for /research and /research/stream
│       ├── store/useResearchStore.ts   Zustand store (status, stages, result)
│       ├── types.ts            TypeScript mirror of the API contract
│       └── components/         SearchBox, ProgressPanel, ProductTile, MetricView, ComparisonCharts, ...
├── docs/                       Architecture, API and development guides
├── docker-compose.dev.yml      Hot-reload stack (3000 / 8001 / Selenium 4444)
├── docker-compose.prod.yml     nginx + FastAPI stack (3000 / 8000)
├── start-dev.bat / start-prod.bat   Windows shortcuts for the compose files
└── CLAUDE.md                   Original project brief
```

## Quick start

### Prerequisites

| Tool | Version | Needed for |
|---|---|---|
| [LM Studio](https://lmstudio.ai/) | 0.3+ | All AI inference. Load a **vision-capable** model (e.g. *Gemma 3 4B/12B*, *Qwen2.5-VL*) and start the local server (Developer tab → *Start Server*, port 1234). |
| Python | 3.11+ | Backend |
| Node.js | 20+ (22 recommended) | Frontend |
| Google Chrome | recent | Local scraping (not needed with Docker, which uses a Selenium container) |
| Docker Desktop | optional | Option B |

> One vision-capable model can serve every stage. You can also load a separate text model and point `LM_STUDIO_MODEL` at it while `VISION_MODEL` points at the vision model.

### Option A — run locally (no Docker)

**Backend** (port 8001):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env              # macOS/Linux: cp .env.example .env
uvicorn app.main:app --reload --port 8001
```

Check it: <http://localhost:8001/health> should report `"lm_studio": {"reachable": true}`. Interactive API docs are at <http://localhost:8001/docs>.

**Frontend** (port 3000), in a second terminal:

```powershell
cd frontend
npm install
copy .env.example .env              # sets VITE_API_URL=http://localhost:8001
npm run dev
```

Open <http://localhost:3000>.

### Option B — Docker

LM Studio runs on the host; the containers reach it through `host.docker.internal`.

```powershell
start-dev.bat      # or: docker compose -f docker-compose.dev.yml up --build
```

| URL | What |
|---|---|
| <http://localhost:3000> | Frontend (Vite, hot reload) |
| <http://localhost:8001/docs> | Backend API (auto-reload) |
| <http://localhost:7900> | Watch the Selenium browser live (noVNC, password `secret`) |

Production build (nginx serves the app on port 3000 and proxies `/api` to FastAPI on port 8000):

```powershell
start-prod.bat     # or: docker compose -f docker-compose.prod.yml up --build -d
```

Screenshots from both stacks are written to `./screenshots/` on the host.

### Mock mode (no LM Studio needed)

To work on the UI without models or a browser, set `USE_MOCK_DATA=true` in `backend/.env` (or as an environment variable). `/research` and `/research/stream` then return a canned, clearly-labelled demo response with simulated progress events.

## Configuration

All backend settings are environment variables, documented in [`backend/.env.example`](backend/.env.example). The most important:

| Variable | Default | Purpose |
|---|---|---|
| `LM_STUDIO_API_BASE_URL` | `http://localhost:1234/v1` | LM Studio server for text reasoning |
| `LM_STUDIO_MODEL` | `local-model` | Model id for text calls (LM Studio uses the loaded model) |
| `GEMMA_VISION_API_URL` | `http://localhost:1234/v1` | Server for screenshot analysis |
| `VISION_MODEL` | `local-model` | Vision-capable model id |
| `SELENIUM_REMOTE_URL` | *(empty)* | Use a Selenium Grid instead of local Chrome (Docker sets this) |
| `CHROME_DRIVER_PATH` | *(empty)* | Explicit chromedriver; empty = auto-resolve |
| `SCRAPING_HEADLESS` | `true` | Set `false` to watch the browser locally |
| `SCRAPING_DELAY_MIN` / `MAX` | `1.0` / `3.0` | Seconds between browser actions |
| `SCRAPING_MAX_PRODUCTS` | `8` | Products extracted per search |
| `SCREENSHOT_DIR` | `./screenshots` | Where debug screenshots and JSON logs go |
| `USE_MOCK_DATA` | `false` | Return demo data, skip scraping and LLM |
| `CACHE_TTL_SECONDS` | `900` | In-memory cache for repeated queries (0 = off) |
| `CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173` | Allowed browser origins |

Frontend: `VITE_API_URL` (see [`frontend/.env.example`](frontend/.env.example)). Leave it unset in production to use nginx's `/api` proxy.

## Testing

```powershell
cd backend
pytest                       # unit and integration tests; no browser or LM Studio needed
python test_scraper.py "quiet espresso grinder" --max 5 --show-browser   # real scrape smoke test
```

```powershell
cd frontend
npm run build                # type-check and production build
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs both on every push and pull request.

## Debugging a scrape

1. Look in `SCREENSHOT_DIR` for `amazon_{query}_{timestamp}.png` — this is exactly what the vision model saw (it is also saved when a scrape fails, e.g. on a CAPTCHA page).
2. The matching `.json` file records the extraction method (`vision+dom`, `vision`, `dom`), any errors and the products returned.
3. Run `python test_scraper.py "<query>" --show-browser` to watch the browser, or open <http://localhost:7900> when using Docker.
4. Set `LOG_LEVEL=DEBUG` to log raw LLM output that failed to parse.

## Further documentation

| Document | Read it when you want to... |
|---|---|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | understand the agents, data flow, fallbacks and design decisions |
| [`docs/API.md`](docs/API.md) | call the API or change the response contract |
| [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) | set up a dev environment, run tests, extend the system (new agent, new retailer, new metric) |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | open a pull request |
| [`CLAUDE.md`](CLAUDE.md) | read the original project brief |

## Responsible use

Unbox Engine automates a real browser against a third-party website. Use it for low-volume, personal research; respect Amazon's Conditions of Use and robots rules; keep the default delays; and do not use it for bulk data collection. Prices and ratings are read from search result pages at the time of the search and may be out of date or misread by the vision model — always check the product page before buying.
