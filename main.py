"""FastAPI application entry point for the Multi-LLM Router."""

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from models import QueryRequest, QueryResponse, RouterStats
from router import route_query
from utils import StatsTracker, setup_logging

setup_logging(logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Multi-LLM Router",
    description=(
        "Intelligently routes queries to the most cost-effective LLM "
        "based on complexity analysis. Tracks cost and latency per request."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Singleton stats tracker shared across requests
_stats = StatsTracker()


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """Return a simple health-check response."""
    return {"status": "ok", "service": "multi-llm-router", "version": "1.0.0"}


@app.post("/route", response_model=QueryResponse, tags=["routing"])
async def route(request: QueryRequest) -> QueryResponse:
    """Route a query to the optimal LLM based on complexity.

    The router classifies query complexity (simple / medium / complex),
    selects the corresponding model tier, calls the LLM, tracks cost and
    latency, and returns a unified response.

    Args:
        request: QueryRequest with the query text and optional model override.

    Returns:
        QueryResponse with the answer, selected model, cost, and metadata.

    Raises:
        HTTPException 500: If the routing pipeline fails unexpectedly.
    """
    logger.info("Incoming request | query=%r | force_model=%s", request.query[:60], request.force_model)

    try:
        response = route_query(query=request.query, force_model=request.force_model)
    except Exception as exc:
        logger.exception("Routing failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Routing error: {exc}") from exc

    _stats.record(response)
    logger.info(
        "Routed to %s | complexity=%s | cost=$%.6f | latency=%.2fs",
        response.selected_model,
        response.complexity,
        response.cost,
        response.latency,
    )
    return response


@app.get("/stats", response_model=RouterStats, tags=["analytics"])
async def get_stats() -> RouterStats:
    """Return cumulative routing statistics for the current session.

    Returns:
        RouterStats with total requests, cost, per-model breakdown, etc.
    """
    return _stats.snapshot()


@app.delete("/stats/reset", tags=["analytics"])
async def reset_stats() -> dict:
    """Reset all cumulative statistics to zero.

    Returns:
        Confirmation message.
    """
    _stats.reset()
    logger.info("Stats reset")
    return {"message": "Statistics reset successfully"}


_static_dir = Path(__file__).parent / "static"
if _static_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(_static_dir), html=True), name="static")
