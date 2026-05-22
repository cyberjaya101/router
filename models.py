"""Pydantic models for the Multi-LLM Router API."""

from typing import Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Incoming request to route a query to an appropriate LLM.

    Attributes:
        query: The user's input text.
        force_model: Optional model name to bypass routing logic.
    """

    query: str = Field(..., min_length=1, description="The query to route")
    force_model: Optional[str] = Field(None, description="Force a specific model (bypasses routing)")


class QueryResponse(BaseModel):
    """Unified response returned from the router.

    Attributes:
        query: The original query text.
        complexity: Detected complexity level (simple/medium/complex).
        selected_model: The model name that handled the request.
        response: The LLM's response text.
        cost: Estimated cost in USD for this request.
        latency: Time taken in seconds.
        timestamp: ISO 8601 timestamp of the request.
        provider: The LLM provider used.
        tokens_used: Number of tokens consumed.
        fallback_used: Whether a fallback model was used.
    """

    query: str
    complexity: str
    selected_model: str
    response: str
    cost: float
    latency: float
    timestamp: str
    provider: str
    tokens_used: int
    fallback_used: bool = False


class ModelConfig(BaseModel):
    """Configuration for an individual LLM model.

    Attributes:
        name: Model identifier string.
        provider: API provider (openai/anthropic/google).
        cost_per_1k_input: Cost in USD per 1K input tokens.
        cost_per_1k_output: Cost in USD per 1K output tokens.
        complexity_tier: Which complexity level this model serves.
        max_tokens: Maximum tokens for output.
    """

    name: str
    provider: str
    cost_per_1k_input: float
    cost_per_1k_output: float
    complexity_tier: str
    max_tokens: int = 1024


class RouterStats(BaseModel):
    """Cumulative statistics for the router session.

    Attributes:
        total_requests: Total number of requests processed.
        total_cost: Cumulative cost in USD.
        requests_by_complexity: Breakdown of requests per complexity tier.
        requests_by_model: Breakdown of requests per model.
        average_latency: Mean latency across all requests.
        total_tokens_used: Total tokens consumed.
    """

    total_requests: int
    total_cost: float
    requests_by_complexity: dict[str, int]
    requests_by_model: dict[str, int]
    average_latency: float
    total_tokens_used: int
