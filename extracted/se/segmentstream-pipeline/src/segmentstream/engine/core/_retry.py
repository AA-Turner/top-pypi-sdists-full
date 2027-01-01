"""Retry policy: exponential backoff with full jitter, and the deterministic jitter source."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from segmentstream.engine.core._ids import AttemptId, RunId

_MAX_EXPONENT = 1024


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Retry ``n`` (1-based) waits ``jitter * min(max_delay, base * 2 ** (n - 1))`` seconds.

    ``max_retries`` counts retries after the first attempt; ``0`` disables retries.
    """

    max_retries: int = 3
    base_seconds: float = 5.0
    max_delay_seconds: float = 300.0
    jitter: bool = True

    def __post_init__(self) -> None:
        if type(self.jitter) is not bool:
            raise ValueError("jitter must be a boolean.")
        if type(self.max_retries) is not int or self.max_retries < 0:
            raise ValueError("max_retries must be a non-negative integer.")
        for name in ("base_seconds", "max_delay_seconds"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a number.")
            if math.isnan(value) or value < 0:
                raise ValueError(f"{name} must be a non-negative number.")

    def cap(self, retry: int) -> float:
        """Backoff cap of retry number ``retry`` (1-based); ``0`` is treated as ``1``."""
        exponent = max(retry, 1) - 1
        if self.base_seconds == 0:
            return 0.0
        if exponent > _MAX_EXPONENT:
            return self.max_delay_seconds
        return min(self.base_seconds * 2.0**exponent, self.max_delay_seconds)

    def delay(self, retry: int, jitter: float) -> float:
        """Seconds to wait before retry ``retry`` with ``jitter`` in ``[0, 1)``; never raises.

        Values outside ``[0, 1]`` are clamped and NaN is treated as ``0``.
        """
        cap = self.cap(retry)
        if not self.jitter:
            return cap
        scale = 0.0 if math.isnan(jitter) else min(max(jitter, 0.0), 1.0)
        return min(cap * scale, cap)

    def to_dict(self) -> dict[str, object]:
        return {
            "maxRetries": self.max_retries,
            "baseSeconds": self.base_seconds,
            "maxDelaySeconds": self.max_delay_seconds,
            "jitter": self.jitter,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> RetryPolicy:
        max_retries = value.get("maxRetries", 3)
        base = value.get("baseSeconds", 5.0)
        max_delay = value.get("maxDelaySeconds", 300.0)
        if type(max_retries) is not int or not isinstance(base, (int, float)):
            raise ValueError("Invalid retry policy.")
        jitter = value.get("jitter", True)
        if not isinstance(max_delay, (int, float)) or type(jitter) is not bool:
            raise ValueError("Invalid retry policy.")
        return cls(max_retries, float(base), float(max_delay), jitter)


def retry_jitter(run_id: RunId, attempt: AttemptId) -> float:
    """Jitter in ``[0, 1)`` for the retry that follows a failure of ``attempt``.

    Derived from the run id and the attempt, so a retry time is reproducible on replay without
    the event carrying it: FNV-1a over the inputs, then the splitmix64 finalizer.
    """
    mask = (1 << 64) - 1
    h = 0xCBF29CE484222325
    for chunk in (
        run_id.encode("utf-8"),
        attempt.step.encode("utf-8"),
        b"\xff",
        (attempt.attempt & 0xFFFFFFFF).to_bytes(4, "little"),
    ):
        for byte in chunk:
            h ^= byte
            h = (h * 0x00000100000001B3) & mask
    z = (h + 0x9E3779B97F4A7C15) & mask
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
    z ^= z >> 31
    return (z >> 11) / float(1 << 53)
