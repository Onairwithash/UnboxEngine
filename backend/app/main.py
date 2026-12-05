"""FastAPI application entry point.

Endpoints
---------
GET  /health            Liveness + LM Studio connectivity.
POST /research          Run the full agent pipeline and return ResearchResponse JSON.
POST /research/stream   Same pipeline, streamed as NDJSON progress events
                        followed by a final ``result`` (or ``error``) event.

Run locally:  ``uvicorn app.main:app --reload --port 8001`` from ``backend/``.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import AsyncIterator, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app import __version__
from app.agents.local_llm_client import get_text_client
from app.agents.pipeline import STAGES, ResearchPipeline
from app.config import get_settings
from app.mock_data import mock_response
from app.models import ResearchRequest, ResearchResponse
from app.tools.vision_scraper import ScraperError

settings = get_settings()
logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("unbox")

app = FastAPI(
    title="Unbox Engine API",
    version=__version__,
    description="AI product researcher powered by LM Studio and vision-based scraping.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

_pipeline: Optional[ResearchPipeline] = None


def get_pipeline() -> ResearchPipeline:
    """Lazily build the pipeline (tests replace this via ``app.dependency``-style patching)."""
    global _pipeline
    if _pipeline is None:
        _pipeline = ResearchPipeline(settings)
    return _pipeline


def set_pipeline(pipeline: Optional[ResearchPipeline]) -> None:
    global _pipeline
    _pipeline = pipeline


@app.get("/health")
async def health() -> dict:
    llm_ok = False
    if not settings.use_mock_data:
        llm_ok = await asyncio.to_thread(get_text_client().is_available)
    return {
        "status": "ok",
        "version": __version__,
        "mock_mode": settings.use_mock_data,
        "lm_studio": {"url": settings.lm_studio_base_url, "reachable": llm_ok},
        "vision": {"url": settings.vision_base_url, "model": settings.vision_model},
        "selenium": {"remote_url": settings.selenium_remote_url or None, "headless": settings.scraping_headless},
    }


@app.post("/research", response_model=ResearchResponse)
async def research(request: ResearchRequest) -> ResearchResponse:
    if settings.use_mock_data:
        return mock_response()
    try:
        return await asyncio.to_thread(get_pipeline().run, request.query, request.max_products)
    except ScraperError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Research failed")
        raise HTTPException(status_code=500, detail=f"Research failed: {exc}") from exc


def _event(payload: dict) -> bytes:
    return (json.dumps(payload) + "\n").encode("utf-8")


@app.post("/research/stream")
async def research_stream(request: ResearchRequest) -> StreamingResponse:
    """Stream progress as newline-delimited JSON.

    Event shapes::

        {"type": "progress", "stage": "searching", "message": "Searching Amazon..."}
        {"type": "result", "data": <ResearchResponse>}
        {"type": "error", "message": "...", "status": 502}
    """

    async def generate() -> AsyncIterator[bytes]:
        if settings.use_mock_data:
            for stage in ("orchestrating", "searching", "vision", "analyzing", "formatting"):
                yield _event({"type": "progress", "stage": stage, "message": STAGES[stage]})
                await asyncio.sleep(0.6)
            yield _event({"type": "result", "data": mock_response().model_dump()})
            return

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def on_progress(stage: str, message: str) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, {"type": "progress", "stage": stage, "message": message})

        async def worker() -> None:
            try:
                result = await asyncio.to_thread(get_pipeline().run, request.query, request.max_products, on_progress)
                await queue.put({"type": "result", "data": result.model_dump()})
            except ScraperError as exc:
                await queue.put({"type": "error", "message": str(exc), "status": 502})
            except Exception as exc:
                logger.exception("Streaming research failed")
                await queue.put({"type": "error", "message": f"Research failed: {exc}", "status": 500})

        task = asyncio.create_task(worker())
        try:
            while True:
                event = await queue.get()
                yield _event(event)
                if event["type"] in ("result", "error"):
                    break
        finally:
            await task

    return StreamingResponse(generate(), media_type="application/x-ndjson")
