# Contributing to Unbox Engine

Thanks for helping. This page explains how to get a change merged.

## Before you start

1. Read the [README](README.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Together they take about 10 minutes and explain how the pieces fit together.
2. Get the project running locally. [Mock mode](README.md#mock-mode-no-lm-studio-needed) is enough for frontend work.
3. For larger changes (a new agent, a new retailer, contract changes), open an issue first so the approach can be agreed on before you write code.

## Workflow

1. Create a branch from `main` with a descriptive name: `feat/review-page-scraping`, `fix/price-parsing-k-suffix`, `docs/api-examples`.
2. Make focused commits. Use the imperative mood in commit messages ("Add price chart", not "Added price chart").
3. Run the checks locally:
   ```powershell
   cd backend;  pytest
   cd frontend; npm run build
   ```
4. Open a pull request against `main` and fill in the template. CI runs the same checks.

## What reviewers look for

- **Tests:** backend changes come with tests. Use the fakes in `backend/tests/conftest.py`, because tests must not need a real browser or LM Studio.
- **Contract discipline:** if the `/research` response changes, `backend/app/models.py`, `frontend/src/types.ts` and `docs/API.md` all change in the same PR.
- **Fallbacks preserved:** every LLM call keeps a non-LLM fallback path, and only `ScraperError` may fail a request.
- **Documentation:** if you add a configuration option, add it to `backend/.env.example` and the README configuration table. If you change behaviour, update the relevant section in `docs/`.
- **Responsible scraping:** do not lower the default delays, add CAPTCHA solving, or add anything aimed at high-volume collection.
- **UI changes:** include before/after screenshots in the PR.

## Project structure cheat-sheet

| I want to change... | Look in |
|---|---|
| How the query is understood | `backend/app/agents/orchestrator.py` |
| How Amazon is browsed or read | `backend/app/tools/vision_scraper.py` |
| How products are judged | `backend/app/agents/analysis.py` |
| The JSON the UI receives | `backend/app/agents/ui_agent.py`, `backend/app/models.py` |
| Endpoints, streaming, CORS | `backend/app/main.py` |
| Settings | `backend/app/config.py`, `backend/.env.example` |
| UI layout and animation | `frontend/src/App.tsx`, `frontend/src/components/` |
| Client-side state | `frontend/src/store/useResearchStore.ts` |
| Docker / CI | `docker-compose.*.yml`, `*/Dockerfile*`, `.github/workflows/ci.yml` |
