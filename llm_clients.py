"""Unified LLM client wrappers for OpenAI, Anthropic, and Google Gemini."""

import logging
import time
from dataclasses import dataclass

from config import ANTHROPIC_API_KEY, GOOGLE_API_KEY, OPENAI_API_KEY

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Standardised response from any LLM provider.

    Attributes:
        text: The generated response content.
        tokens_used: Total tokens consumed (input + output).
        model_name: The exact model identifier that responded.
        latency: Wall-clock time in seconds for the API call.
        is_mock: True when a mock/fallback response was used.
    """

    text: str
    tokens_used: int
    model_name: str
    latency: float
    is_mock: bool = False


# ---------------------------------------------------------------------------
# OpenAI
# ---------------------------------------------------------------------------

def call_openai(query: str, model: str, max_tokens: int) -> LLMResponse:
    """Send a query to an OpenAI chat-completion model.

    Falls back to a mock response if the API key is missing or the call fails.

    Args:
        query: The user prompt.
        model: OpenAI model identifier (e.g. "gpt-3.5-turbo", "gpt-4").
        max_tokens: Maximum tokens for the completion.

    Returns:
        LLMResponse with the text, token count, and latency.

    Raises:
        Does not raise; exceptions are caught and a mock response is returned.
    """
    if not OPENAI_API_KEY:
        logger.warning("No OpenAI API key — returning mock response")
        return _mock_response(query, model)

    try:
        from openai import OpenAI

        start = time.time()
        client = OpenAI(api_key=OPENAI_API_KEY)
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": query}],
            max_tokens=max_tokens,
        )
        latency = time.time() - start

        text = completion.choices[0].message.content or ""
        tokens = completion.usage.total_tokens if completion.usage else _estimate_tokens(query, text)

        logger.info("OpenAI %s: %d tokens in %.2fs", model, tokens, latency)
        return LLMResponse(text=text, tokens_used=tokens, model_name=model, latency=latency)

    except Exception as exc:
        logger.error("OpenAI call failed: %s", exc)
        return _mock_response(query, model)


# ---------------------------------------------------------------------------
# Anthropic
# ---------------------------------------------------------------------------

def call_anthropic(query: str, model: str, max_tokens: int) -> LLMResponse:
    """Send a query to an Anthropic Claude model.

    Falls back to a mock response if the API key is missing or the call fails.

    Args:
        query: The user prompt.
        model: Anthropic model identifier (e.g. "claude-haiku-4-5-20251001").
        max_tokens: Maximum tokens for the response.

    Returns:
        LLMResponse with the text, token count, and latency.
    """
    if not ANTHROPIC_API_KEY:
        logger.warning("No Anthropic API key — returning mock response")
        return _mock_response(query, model)

    try:
        import anthropic

        start = time.time()
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": query}],
        )
        latency = time.time() - start

        text = message.content[0].text if message.content else ""
        tokens = (message.usage.input_tokens + message.usage.output_tokens) if message.usage else _estimate_tokens(query, text)

        logger.info("Anthropic %s: %d tokens in %.2fs", model, tokens, latency)
        return LLMResponse(text=text, tokens_used=tokens, model_name=model, latency=latency)

    except Exception as exc:
        logger.error("Anthropic call failed: %s", exc)
        return _mock_response(query, model)


# ---------------------------------------------------------------------------
# Google Gemini
# ---------------------------------------------------------------------------

def call_gemini(query: str, model: str, max_tokens: int) -> LLMResponse:
    """Send a query to a Google Gemini model.

    Falls back to a mock response if the API key is missing or the call fails.

    Args:
        query: The user prompt.
        model: Gemini model identifier (e.g. "gemini-pro").
        max_tokens: Maximum tokens for the response.

    Returns:
        LLMResponse with the text, token count, and latency.
    """
    if not GOOGLE_API_KEY:
        logger.warning("No Google API key — returning mock response")
        return _mock_response(query, model)

    try:
        import google.generativeai as genai

        genai.configure(api_key=GOOGLE_API_KEY)
        gemini_model = genai.GenerativeModel(model)

        start = time.time()
        response = gemini_model.generate_content(
            query,
            generation_config=genai.types.GenerationConfig(max_output_tokens=max_tokens),
        )
        latency = time.time() - start

        text = response.text or ""
        tokens = _estimate_tokens(query, text)  # Gemini SDK doesn't always expose token counts

        logger.info("Gemini %s: ~%d tokens in %.2fs", model, tokens, latency)
        return LLMResponse(text=text, tokens_used=tokens, model_name=model, latency=latency)

    except Exception as exc:
        logger.error("Gemini call failed: %s", exc)
        return _mock_response(query, model)


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def call_llm(query: str, model_name: str, provider: str, max_tokens: int) -> LLMResponse:
    """Dispatch a query to the correct provider client.

    Args:
        query: The user prompt.
        model_name: Model identifier string.
        provider: One of "openai", "anthropic", or "google".
        max_tokens: Maximum output token limit.

    Returns:
        LLMResponse from whichever provider was selected.

    Raises:
        ValueError: If provider is not recognised.
    """
    dispatch = {
        "openai": call_openai,
        "anthropic": call_anthropic,
        "google": call_gemini,
    }
    fn = dispatch.get(provider)
    if fn is None:
        raise ValueError(f"Unknown provider: {provider!r}")
    return fn(query, model_name, max_tokens)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_response(query: str, model: str) -> LLMResponse:
    """Generate a deterministic mock response for demo/testing purposes.

    Args:
        query: The user prompt.
        model: Model name (used in the mock text).

    Returns:
        LLMResponse marked as a mock.
    """
    text = (
        f"[MOCK — {model}] This is a simulated response to demonstrate routing logic. "
        f"Query received: '{query[:80]}{'...' if len(query) > 80 else ''}'"
    )
    tokens = _estimate_tokens(query, text)
    return LLMResponse(text=text, tokens_used=tokens, model_name=model, latency=0.05, is_mock=True)


def _estimate_tokens(prompt: str, response: str) -> int:
    """Rough token estimate: ~4 chars per token (GPT-style heuristic).

    Args:
        prompt: Input text.
        response: Output text.

    Returns:
        Estimated total token count.
    """
    return max(1, (len(prompt) + len(response)) // 4)
