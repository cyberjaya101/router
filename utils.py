"""Utility helpers for the Multi-LLM Router."""

import logging
import sys
from collections import defaultdict
from threading import Lock

from models import QueryResponse, RouterStats


def setup_logging(level: int = logging.INFO) -> None:
    """Configure root logger with a timestamped console handler.

    Args:
        level: Logging level constant (e.g. logging.DEBUG).
    """
    logging.basicConfig(
        stream=sys.stdout,
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


class StatsTracker:
    """Thread-safe in-memory accumulator for router request statistics.

    Tracks cumulative cost, request counts, latency, and token usage
    across all requests in the current server session.
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._total_requests: int = 0
        self._total_cost: float = 0.0
        self._total_latency: float = 0.0
        self._total_tokens: int = 0
        self._by_complexity: dict[str, int] = defaultdict(int)
        self._by_model: dict[str, int] = defaultdict(int)

    def record(self, response: QueryResponse) -> None:
        """Record metrics from a completed QueryResponse.

        Args:
            response: The completed router response to account for.
        """
        with self._lock:
            self._total_requests += 1
            self._total_cost += response.cost
            self._total_latency += response.latency
            self._total_tokens += response.tokens_used
            self._by_complexity[response.complexity] += 1
            self._by_model[response.selected_model] += 1

    def snapshot(self) -> RouterStats:
        """Return a consistent snapshot of current statistics.

        Returns:
            RouterStats model with all accumulated metrics.
        """
        with self._lock:
            avg_latency = (
                self._total_latency / self._total_requests
                if self._total_requests > 0
                else 0.0
            )
            return RouterStats(
                total_requests=self._total_requests,
                total_cost=round(self._total_cost, 8),
                requests_by_complexity=dict(self._by_complexity),
                requests_by_model=dict(self._by_model),
                average_latency=round(avg_latency, 4),
                total_tokens_used=self._total_tokens,
            )

    def reset(self) -> None:
        """Reset all counters to zero (useful for testing)."""
        with self._lock:
            self._total_requests = 0
            self._total_cost = 0.0
            self._total_latency = 0.0
            self._total_tokens = 0
            self._by_complexity.clear()
            self._by_model.clear()


def format_cost(cost: float) -> str:
    """Format a cost value as a human-readable USD string.

    Args:
        cost: Cost in USD.

    Returns:
        String like "$0.000042" or "$1.23".
    """
    if cost < 0.01:
        return f"${cost:.6f}"
    return f"${cost:.4f}"
