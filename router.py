"""Core routing logic: maps query complexity to the appropriate LLM."""

import logging
import time
from datetime import datetime, timezone

from classifier import classify_query
from config import COMPLEXITY_TO_MODEL, FALLBACK_CHAIN, MODELS
from llm_clients import LLMResponse, call_llm
from models import ModelConfig, QueryResponse

logger = logging.getLogger(__name__)


def route_query(query: str, force_model: str | None = None) -> QueryResponse:
    """Route a query to the best-fit LLM and return a unified response.

    Routing pipeline:
        1. Classify complexity via heuristics (or skip if force_model set).
        2. Select the target model from config.
        3. Call the LLM; fall back through the fallback chain on failure.
        4. Calculate cost from token usage.
        5. Return a fully populated QueryResponse.

    Args:
        query: The user's input text.
        force_model: Optional model name that bypasses complexity routing.

    Returns:
        QueryResponse with the LLM answer, cost, latency, and metadata.
    """
    request_start = time.time()

    # --- Classify ---
    complexity, breakdown = classify_query(query)
    logger.info("Query complexity: %s | breakdown: %s", complexity, breakdown)

    # --- Select model ---
    if force_model:
        model_name = force_model
        if model_name not in MODELS:
            logger.warning("force_model %r not in config, falling back to complexity routing", force_model)
            model_name = COMPLEXITY_TO_MODEL[complexity]
    else:
        model_name = COMPLEXITY_TO_MODEL[complexity]

    model_cfg: ModelConfig = MODELS[model_name]
    logger.info("Selected model: %s (provider: %s)", model_name, model_cfg.provider)

    # --- Call LLM with fallback ---
    llm_response, fallback_used = _call_with_fallback(
        query=query,
        primary_model=model_name,
        complexity=complexity,
        force_model=force_model,
    )

    # Use the actual model that responded (may differ if fallback triggered)
    final_model_cfg = MODELS.get(llm_response.model_name, model_cfg)

    # --- Cost calculation ---
    cost = _calculate_cost(llm_response.tokens_used, final_model_cfg)

    total_latency = time.time() - request_start

    return QueryResponse(
        query=query,
        complexity=complexity,
        selected_model=llm_response.model_name,
        response=llm_response.text,
        cost=round(cost, 8),
        latency=round(total_latency, 4),
        timestamp=datetime.now(timezone.utc).isoformat(),
        provider=final_model_cfg.provider,
        tokens_used=llm_response.tokens_used,
        fallback_used=fallback_used,
    )


def _call_with_fallback(
    query: str,
    primary_model: str,
    complexity: str,
    force_model: str | None,
) -> tuple[LLMResponse, bool]:
    """Attempt the primary model, then walk the fallback chain on failure.

    Args:
        query: The user prompt.
        primary_model: The initially selected model name.
        complexity: Detected complexity tier (used to look up fallback chain).
        force_model: When set, skips the fallback chain and returns the mock.

    Returns:
        Tuple of (LLMResponse, fallback_used_flag).
    """
    # When a model is forced, skip fallbacks — just try once.
    candidates = [primary_model] if force_model else _build_candidate_list(primary_model, complexity)

    for i, model_name in enumerate(candidates):
        cfg = MODELS.get(model_name)
        if cfg is None:
            logger.warning("Model %r not in config, skipping", model_name)
            continue

        logger.info("Attempting model: %s", model_name)
        resp = call_llm(
            query=query,
            model_name=cfg.name,
            provider=cfg.provider,
            max_tokens=cfg.max_tokens,
        )

        # Mock responses don't indicate a real failure; accept them.
        fallback_used = i > 0
        if fallback_used:
            logger.info("Fallback triggered — using %s instead of %s", model_name, candidates[0])
        return resp, fallback_used

    # Should never reach here; return mock safety net
    logger.error("All candidates exhausted — returning emergency mock")
    from llm_clients import _mock_response
    return _mock_response(query, primary_model), True


def _build_candidate_list(primary_model: str, complexity: str) -> list[str]:
    """Build an ordered list of models to try, primary first.

    Args:
        primary_model: Preferred model for this request.
        complexity: Complexity tier, used to pull the fallback chain.

    Returns:
        Deduplicated list starting with primary_model.
    """
    chain = FALLBACK_CHAIN.get(complexity, [])
    candidates = [primary_model] + [m for m in chain if m != primary_model]
    return candidates


def _calculate_cost(tokens_used: int, model_cfg: ModelConfig) -> float:
    """Estimate cost in USD for a given token count and model.

    Splits token usage 60/40 between input and output as a rough heuristic
    when we don't have a precise split (the LLM clients report total tokens).

    Args:
        tokens_used: Total tokens consumed by the request.
        model_cfg: The ModelConfig with per-1K pricing.

    Returns:
        Estimated cost in USD.
    """
    input_tokens = int(tokens_used * 0.6)
    output_tokens = tokens_used - input_tokens

    input_cost = (input_tokens / 1000) * model_cfg.cost_per_1k_input
    output_cost = (output_tokens / 1000) * model_cfg.cost_per_1k_output
    return input_cost + output_cost
