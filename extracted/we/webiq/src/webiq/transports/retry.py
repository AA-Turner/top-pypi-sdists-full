"""Retry policy for API requests."""

import random
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class RetryPolicy:
    """
    Configuration for request retry behavior.

    Attributes:
        max_retries: Maximum number of retry attempts (default: 2)
        base_delay_s: Base delay in seconds for exponential backoff (default: 0.25)
        max_delay_s: Maximum generated backoff in seconds (default: 4.0).
            Server-provided retry guidance is not capped.
        retry_on_status: HTTP status codes that trigger a retry (default: 500 only).
            Explicit 400/404 selections are honored, although excluded by default. 429 and 430
            (rate-limit / concurrency-limit) are intentionally excluded:
            the transport raises ``RateLimitError`` immediately so the caller
            can inspect ``error.retry_after`` and decide whether to back off.
    """

    max_retries: int = 2
    base_delay_s: float = 0.25
    max_delay_s: float = 4.0
    retry_on_status: Tuple[int, ...] = (500,)

    def compute_delay(self, attempt: int, retry_after: Optional[float]) -> float:
        """
        Compute the delay before the next retry attempt.

        Args:
            attempt: Current attempt number (1-based)
            retry_after: Server-specified retry-after value (if any)

        Returns:
            Delay in seconds before next attempt
        """
        if retry_after is not None:
            return retry_after
        # Exponential backoff with jitter
        delay = random.random() * self.base_delay_s * (2 ** (attempt - 1))
        return min(delay, self.max_delay_s)
