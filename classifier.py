"""Query complexity classifier using heuristic analysis."""

import logging
import re

from config import (
    COMPLEX_KEYWORDS,
    COMPLEX_MIN_LENGTH,
    SIMPLE_MAX_LENGTH,
    SIMPLE_PATTERNS,
)

logger = logging.getLogger(__name__)


def classify_query(query: str) -> tuple[str, dict]:
    """Classify a query's complexity using heuristic rules.

    Uses three signals in priority order:
    1. Simple pattern matching (yes/no questions, etc.)
    2. Complex keyword detection
    3. Character-length thresholds

    Args:
        query: The raw user query string.

    Returns:
        A tuple of (complexity_level, breakdown) where complexity_level is
        one of "simple", "medium", or "complex", and breakdown is a dict
        explaining which signals fired.

    Examples:
        >>> classify_query("What is 2+2?")
        ('simple', {'length': 12, 'keyword_hits': [], ...})
        >>> classify_query("Explain distributed system architecture trade-offs")
        ('complex', {'length': 50, 'keyword_hits': ['explain', ...], ...})
    """
    query_lower = query.lower().strip()
    length = len(query)

    keyword_hits = [kw for kw in COMPLEX_KEYWORDS if kw in query_lower]
    simple_pattern_match = _matches_simple_pattern(query_lower)
    sentence_count = len(re.findall(r"[.!?]+", query)) + 1
    has_code_block = "```" in query or "`" in query

    breakdown = {
        "length": length,
        "keyword_hits": keyword_hits,
        "simple_pattern_match": simple_pattern_match,
        "sentence_count": sentence_count,
        "has_code_block": has_code_block,
    }

    # Code blocks always signal complexity
    if has_code_block:
        logger.debug("Code block detected → complex")
        return "complex", breakdown

    # Multiple complex keywords strongly indicate a complex query
    if len(keyword_hits) >= 2:
        logger.debug("Multiple complex keywords detected → complex: %s", keyword_hits)
        return "complex", breakdown

    # Simple pattern (yes/no, factual lookup) beats length
    if simple_pattern_match and length <= COMPLEX_MIN_LENGTH and not keyword_hits:
        logger.debug("Simple pattern match → simple")
        return "simple", breakdown

    # Length-based fallback with keyword modulation
    if length <= SIMPLE_MAX_LENGTH:
        if keyword_hits:
            logger.debug("Short but has keywords → medium")
            return "medium", breakdown
        return "simple", breakdown

    if length >= COMPLEX_MIN_LENGTH:
        logger.debug("Long query → complex")
        return "complex", breakdown

    # Mid-range: single keyword bumps to medium, else simple
    if keyword_hits:
        logger.debug("Medium length with keyword → medium")
        return "medium", breakdown

    return "simple", breakdown


def _matches_simple_pattern(query_lower: str) -> bool:
    """Return True if the query matches a known simple-question pattern.

    Args:
        query_lower: Lowercased query string.

    Returns:
        True when the query looks like a simple factual/yes-no question.
    """
    for pattern in SIMPLE_PATTERNS:
        if query_lower.startswith(pattern):
            return True
    # Short yes/no framing
    if query_lower.startswith(("is ", "are ", "was ", "were ", "do ", "does ", "did ", "can ", "will ")):
        # Heuristic: short imperative likely yes/no
        return True
    return False
