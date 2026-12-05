# Development Guide

This guide covers everything you need to work on the code. For a first run, follow the [Quick start in the README](../README.md#quick-start).

## Environment setup

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8001
```

- Python 3.11+ is required. CI uses 3.12.
- `backend/.env` is git-ignored, so never commit it.
- Configuration is read once per process through `app.config.get_settings()`. Restart uvicorn after changing `.env`, because `--reload` only watches `.py` files.

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev          # http://localhost:3000
npm run build        # tsc type-check + production bundle
```

### LM Studio tips

- Load a **vision-capable** model. Gemma 3 (4B/12B) and Qwen2.5-VL both work. Text-only models will fail at the vision step, and the scraper will silently fall back to DOM extraction.
- In the Developer tab, start the server on port 1234. If you use Docker, enable *Serve on Local Network* so containers can reach it.
- A context length of 8k tokens or more is recommended, because the analysis prompt includes every product.
- `LM_STUDIO_MODEL=local-model` tells LM Studio to use whichever model is loaded. If you load several models, set the exact model ids.

### Mock mode

Set `USE_MOCK_DATA=true` to get a canned response with simulated progress. This is useful for UI work, demos and checking the frontend without Chrome or LM Studio.

## Tests

```powershell
cd backend
pytest                                  # whole suite (~5 s)
pytest tests/test_vision_scraper.py -v  # one file
```

| File | Covers |
|---|---|
| `tests/test_vision_scraper.py` | Vision and DOM merging, DOM fallback, vision-only mode, failure handling, debug artifacts, driver cleanup |
| `tests/test_agents.py` | JSON and price parsing, orchestrator (LLM and heuristic), budget filtering, analysis merging and clamping, UI contract building |
| `tests/test_research_endpoint.py` | End-to-end `/research` and `/research/stream` through the real pipeline, plus input validation and the 502 path |

The suite **never** starts a browser or calls LM Studio. The fakes live in `tests/conftest.py`:

- `FakeLLM` queues responses for `chat_json` and `vision_json`. Queue an `Exception` instance to simulate a failure.
- `FakeDriver` / `FakeElement` / `make_card()` build a minimal Selenium-like DOM of Amazon result cards.
- The `settings` fixture returns real settings with zero delays, caching off and a temporary screenshot directory.

To test real scraping, use the manual smoke test:

```powershell
python test_scraper.py "usb-c hub" --max 5 --show-browser
```

## Code conventions

- **Python:** type hints everywhere, `from __future__ import annotations`, module docstrings that explain *why*. Use the `logging` module instead of `print` (except in `test_scraper.py`).
- **Agents never raise on LLM problems.** Catch `LLMError` and fall back. Only `ScraperError` is allowed to fail a request.
- **Everything external is injectable.** `VisionScraper(driver_factory=..., vision_client=..., sleep=...)` and `ResearchPipeline(llm=..., scraper=...)` take their dependencies as arguments. Keep it that way so tests stay fast.
- **TypeScript:** strict mode, no `any`. Components select narrow slices of the Zustand store.
- **Styling:** use Tailwind utilities. Shared tokens (the `ink` and `accent` palettes, the `soft` and `lift` shadows) live in `tailwind.config.js`, and shared classes (`.card`, `.chip`) live in `src/index.css`.

## Common tasks

### Tuning a prompt

All prompts are module-level constants next to the code that uses them:

| Prompt | File |
|---|---|
| Orchestrator | `SYSTEM_PROMPT` in `app/agents/orchestrator.py` |
| Vision extraction | `VISION_SYSTEM_PROMPT` / `VISION_PROMPT` in `app/tools/vision_scraper.py` |
| Analysis | `SYSTEM_PROMPT` in `app/agents/analysis.py` |

After changing a prompt, run a real query and check the `.json` log in `screenshots/`. Set `LOG_LEVEL=DEBUG` to see raw model output whenever parsing fails.

### Adding a metric

1. Ask for it in the analysis `SYSTEM_PROMPT`, or compute it in `heuristic_analysis`.
2. `UIAgent.build` turns every score into a `bar_graph` metric automatically. Add a rule there if it needs a different visualisation.
3. Charts are created automatically for metrics that every product shares, up to `MAX_CHARTS`.

### Adding a new visualisation type

1. Add the literal to `Visualization` in `app/models.py` and in `frontend/src/types.ts`.
2. Add a case to `MetricView.tsx`.
3. Document it in `docs/API.md`.

### Adding a retailer

The scraper focuses on Amazon on purpose. To add another retailer:

1. Add a `search_<site>()` method to `VisionScraper`, or a subclass, that reuses `_create_driver`, `_human_type`, `_human_scroll`, `_capture_screenshot`, `_extract_with_vision` (make the prompt's site name a parameter) and `_merge`. Write a site-specific `_extract_from_dom`.
2. Set `source_site` on the `RawProduct`s it returns.
3. In `ResearchAgent.research`, call the sites (in parallel with a `ThreadPoolExecutor` if needed) and concatenate the results.
4. Add fake DOM fixtures and tests that mirror `test_vision_scraper.py`.

### Adding an agent stage

1. Create `app/agents/<name>.py` with a class that takes its dependencies (such as the LLM client) in `__init__`.
2. Wire it into `ResearchPipeline.__init__` / `run`. If it is slow, add a progress stage to `STAGES` and to `ProgressPanel.tsx`'s `STEPS`.
3. Give it a heuristic fallback if it calls the LLM.

## Docker workflow

| Command | Purpose |
|---|---|
| `docker compose -f docker-compose.dev.yml up --build` | Dev stack with hot reload |
| `docker compose -f docker-compose.dev.yml exec backend pytest` | Run tests inside the container |
| `docker compose -f docker-compose.dev.yml logs -f backend` | Follow backend logs |
| <http://localhost:7900> | Watch the containerised Chrome (password `secret`) |

In the dev stack, `backend/` and `frontend/` are bind-mounted, so code edits apply immediately. Screenshots appear in `./screenshots` on the host.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `/health` shows `"reachable": false` | LM Studio server not started, wrong port, or (in Docker) *Serve on Local Network* is off |
| Results say "heuristic fallback" | Text LLM calls failed. Check LM Studio logs and that a model is loaded. |
| `.json` log shows `"method": "dom"` with a vision error | The loaded model is not vision-capable, or its output was not JSON |
| 502 "Amazon results did not load" | CAPTCHA or layout change. Open the saved screenshot, wait a while, try a non-headless run. |
| `SessionNotCreatedException` locally | Chrome and chromedriver versions differ. Update Chrome, or clear `CHROME_DRIVER_PATH` so it is resolved automatically. |
| Frontend shows "Could not reach the backend" | Backend not running, or `VITE_API_URL` / `CORS_ORIGINS` do not match your ports |
