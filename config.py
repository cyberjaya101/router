"""Configuration for model definitions, costs, and API settings."""

import os
from dotenv import load_dotenv
from models import ModelConfig

load_dotenv()

# --- API Keys ---
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")

# --- Complexity Thresholds ---
SIMPLE_MAX_LENGTH: int = 50       # chars; at or below = simple
COMPLEX_MIN_LENGTH: int = 200     # chars; at or above = complex

COMPLEX_KEYWORDS: list[str] = [
    "explain", "analyze", "analysis", "architecture", "design", "implement",
    "compare", "evaluate", "critique", "optimize", "debug", "refactor",
    "code", "algorithm", "system", "trade-off", "tradeoff", "microservice",
    "distributed", "scalable", "performance", "security", "deep dive",
]

SIMPLE_PATTERNS: list[str] = [
    "yes or no",
    "true or false",
    "what is",
    "how many",
    "who is",
    "when was",
    "where is",
]

# --- Model Definitions ---
MODELS: dict[str, ModelConfig] = {
    # Simple tier — cheapest option
    "gpt-3.5-turbo": ModelConfig(
        name="gpt-3.5-turbo",
        provider="openai",
        cost_per_1k_input=0.0005,
        cost_per_1k_output=0.0015,
        complexity_tier="simple",
        max_tokens=512,
    ),
    # Medium tier — very cost-efficient
    "claude-haiku-4-5-20251001": ModelConfig(
        name="claude-haiku-4-5-20251001",
        provider="anthropic",
        cost_per_1k_input=0.00025,
        cost_per_1k_output=0.00125,
        complexity_tier="medium",
        max_tokens=1024,
    ),
    # Complex tier — highest capability
    "gpt-4": ModelConfig(
        name="gpt-4",
        provider="openai",
        cost_per_1k_input=0.03,
        cost_per_1k_output=0.06,
        complexity_tier="complex",
        max_tokens=2048,
    ),
}

# Maps complexity tier → preferred model name
COMPLEXITY_TO_MODEL: dict[str, str] = {
    "simple": "gpt-3.5-turbo",
    "medium": "claude-haiku-4-5-20251001",
    "complex": "gpt-4",
}

# Fallback order if primary model fails
FALLBACK_CHAIN: dict[str, list[str]] = {
    "simple": ["gpt-3.5-turbo", "claude-haiku-4-5-20251001"],
    "medium": ["claude-haiku-4-5-20251001", "gpt-3.5-turbo"],
    "complex": ["gpt-4", "claude-haiku-4-5-20251001", "gpt-3.5-turbo"],
}
