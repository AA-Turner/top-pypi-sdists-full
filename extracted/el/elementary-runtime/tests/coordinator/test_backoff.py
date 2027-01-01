from datetime import UTC, datetime, timedelta

import pytest

from elementary_runtime.coordinator.backoff import (
    BackoffPolicy,
    RetryBackoff,
    get_backoff_seconds,
    get_retry_delay,
)
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.protocol.enums import ErrorCode


def _error(retry_after: str | None) -> ApiRequestError:
    return ApiRequestError(
        "request failed with status 503",
        status_code=503,
        retry_after=retry_after,
        code=ErrorCode.SERVICE_UNAVAILABLE,
        request_id=None,
        retryable=True,
    )


def test_backoff_is_capped_and_jittered(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[float, float]] = []

    def uniform(low: float, high: float) -> float:
        seen.append((low, high))
        return high / 2

    monkeypatch.setattr(
        "elementary_runtime.coordinator.backoff.random.uniform", uniform
    )
    delay = get_backoff_seconds(3, base_seconds=1.0, max_seconds=3.0, min_seconds=0.5)
    assert seen == [(0.5, 3.0)]
    assert delay == 1.5


def test_large_attempt_stays_within_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "elementary_runtime.coordinator.backoff.random.uniform",
        lambda _low, high: high,
    )
    delay = get_backoff_seconds(
        5000, base_seconds=1.0, max_seconds=30.0, min_seconds=0.5
    )
    assert delay == 30.0


def test_backoff_floor_is_clamped_to_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[float, float]] = []

    def uniform(low: float, high: float) -> float:
        seen.append((low, high))
        return high

    monkeypatch.setattr(
        "elementary_runtime.coordinator.backoff.random.uniform", uniform
    )
    delay = get_backoff_seconds(1, base_seconds=1.0, max_seconds=0.2, min_seconds=0.5)
    assert seen == [(0.2, 0.2)]
    assert delay == 0.2


def test_retry_delay_uses_retry_after_seconds() -> None:
    delay = get_retry_delay(
        _error("12"), 1, base_seconds=1.0, max_seconds=30.0, min_seconds=0.5
    )
    assert delay == 12.0


def test_retry_delay_uses_http_date() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    retry_at = now + timedelta(seconds=15)
    header = retry_at.strftime("%a, %d %b %Y %H:%M:%S GMT")
    delay = get_retry_delay(
        _error(header),
        1,
        base_seconds=1.0,
        max_seconds=30.0,
        min_seconds=0.5,
        now=now,
    )
    assert delay == 15.0


def test_retry_backoff_counts_attempts_and_resets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "elementary_runtime.coordinator.backoff.random.uniform",
        lambda _low, high: high,
    )
    retry = RetryBackoff(BackoffPolicy(base_seconds=1.0, max_seconds=30.0))
    assert retry.get_next_delay() == 1.0
    assert retry.get_next_delay() == 2.0
    retry.reset()
    assert retry.get_next_delay() == 1.0


def test_retry_backoff_prefers_retry_after() -> None:
    retry = RetryBackoff(BackoffPolicy())
    assert retry.get_next_delay(_error("4")) == 4.0


def test_retry_backoff_forwards_the_floor(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[float] = []

    def uniform(low: float, high: float) -> float:
        seen.append(low)
        return high

    monkeypatch.setattr(
        "elementary_runtime.coordinator.backoff.random.uniform", uniform
    )
    retry = RetryBackoff(
        BackoffPolicy(base_seconds=1.0, max_seconds=30.0, min_seconds=0.5)
    )
    assert retry.get_next_delay() == 1.0
    assert retry.get_next_delay(_error(None)) == 2.0
    assert seen == [0.5, 0.5]


def test_retry_delay_falls_back_when_header_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "elementary_runtime.coordinator.backoff.random.uniform",
        lambda _low, high: high,
    )
    delay = get_retry_delay(
        _error(None), 2, base_seconds=1.0, max_seconds=30.0, min_seconds=0.5
    )
    assert delay == 2.0
