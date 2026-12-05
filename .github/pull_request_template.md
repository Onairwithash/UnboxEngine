## What does this PR change?

<!-- One or two sentences. Link the issue if there is one. -->

## Which part of the system?

- [ ] Backend – API (`backend/app/main.py`, `models.py`)
- [ ] Backend – agents (`backend/app/agents/`)
- [ ] Backend – vision scraper (`backend/app/tools/vision_scraper.py`)
- [ ] Frontend (`frontend/src/`)
- [ ] Docker / CI / docs

## API contract

- [ ] No change to the `/research` response shape
- [ ] Contract changed — `backend/app/models.py`, `frontend/src/types.ts` and `docs/API.md` are all updated

## How was it tested?

- [ ] `pytest` passes in `backend/`
- [ ] `npm run build` passes in `frontend/`
- [ ] Manually tested with LM Studio + real scrape (`python test_scraper.py "..."`)
- [ ] Manually tested in mock mode (`USE_MOCK_DATA=true`)

## Screenshots (UI changes)

<!-- Before / after -->
