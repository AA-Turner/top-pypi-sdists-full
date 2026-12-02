"""Unit tests for the ``poll_until`` e2e helper (CMP-843).

The helper exists because backends make writes visible asynchronously: a test
that sleeps a fixed margin and then asserts once passes only while the backend
stays inside that constant. These tests pin the control flow — call, retry,
deadline — with a plain counter instead of a live server, so a regression in the
helper surfaces here rather than as a flake in the e2e suite it guards.

Imported from ``tests.e2e.helpers`` rather than an e2e test module on purpose:
that module imports ``tests.e2e.conftest``, which patches
``BatchExporter.export_trace`` at import time, and the patch would leak into
this non-e2e run. The helpers module is free of such side effects.
"""

from __future__ import annotations

import time

from tests.e2e.helpers import poll_until


class _VisibleAfter:
    """Returns the empty list until the ``n``th call, then the payload."""

    def __init__(self, n: int, payload: list[str] | None = None) -> None:
        self.n = n
        self.payload = payload if payload is not None else ["trace-1"]
        self.calls = 0

    def __call__(self) -> list[str]:
        self.calls += 1
        return self.payload if self.calls > self.n else []


def test_returns_first_value_without_polling_when_already_visible():
    predicate = _VisibleAfter(0)

    assert poll_until(predicate, timeout=5.0, interval=0.01) == ["trace-1"]
    assert predicate.calls == 1, "should not poll again once the predicate is satisfied"


def test_polls_until_the_predicate_is_satisfied():
    predicate = _VisibleAfter(2)

    assert poll_until(predicate, timeout=5.0, interval=0.01) == ["trace-1"]
    assert predicate.calls == 3, "should keep polling until the value shows up"


def test_returns_the_falsy_value_after_the_deadline():
    predicate = _VisibleAfter(10_000)

    # The caller asserts on the returned value, so a timeout must hand back the
    # last thing seen — not raise — and that value is what the failure reports.
    assert poll_until(predicate, timeout=0.1, interval=0.01) == []
    assert predicate.calls > 1, "should retry before giving up, not check once"


def test_evaluates_the_predicate_even_with_no_time_left():
    predicate = _VisibleAfter(0)

    assert poll_until(predicate, timeout=0.0, interval=0.01) == ["trace-1"]
    assert predicate.calls == 1, "an expired deadline must still get one real answer"


def test_the_interval_sleep_never_outlives_the_deadline():
    # The sleep is clipped to what is left of the timeout. Unclipped, an
    # interval longer than the remaining budget would step past the deadline and
    # buy one more evaluation on the far side of it — and with a slow predicate
    # (an HTTP call) that overshoot is what the caller feels.
    predicate = _VisibleAfter(10_000)

    started = time.monotonic()
    assert poll_until(predicate, timeout=0.05, interval=30.0) == []
    elapsed = time.monotonic() - started

    assert elapsed < 1.0, f"slept past the deadline: {elapsed:.2f}s for a 0.05s timeout"
    assert predicate.calls == 2, "one evaluation, one clipped sleep, one final evaluation"
