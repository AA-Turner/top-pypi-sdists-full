"""Fallback alerts survive a failed send and are announced once after delivery."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError

from krepis import _dedup, alerts, llm


def _freeze_now(monkeypatch: pytest.MonkeyPatch, now: datetime) -> None:
    class _FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz: timezone | None = None) -> datetime:
            return now

    monkeypatch.setattr(_dedup, "datetime", _FrozenDateTime)


def _marker_key(group: str = "med") -> str:
    return _dedup.marker_key(
        f"llm-fallback:{group}", marker_prefix=alerts.DEDUP_MARKER_PREFIX,
    )


def _check(fallback_used: bool) -> str | None:
    return llm._check_fallback_transition(
        "med", fallback_used, "med-qwen3-max", "med-deepseek-v4-flash-max", "transport down",
    )


@pytest.mark.parametrize("failure", ["raise", "any_ok_false"])
def test_failed_engaged_alert_retries_after_five_minutes(
    fallback_marker, monkeypatch: pytest.MonkeyPatch, failure: str,
) -> None:
    now = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)
    _freeze_now(monkeypatch, now)
    calls: list[str] = []

    def publish(message: str, **kwargs: object) -> SimpleNamespace:
        calls.append(message)
        if len(calls) == 1:
            if failure == "raise":
                raise RuntimeError("transport down")
            return SimpleNamespace(any_ok=False)
        return SimpleNamespace(any_ok=True)

    monkeypatch.setattr("krepis.alerts.publish", publish)

    detail = _check(True)
    assert detail is not None
    if failure == "raise":
        assert "transport down" in detail
    else:
        assert "no delivery surface" in detail
    assert len(calls) == 1

    _freeze_now(monkeypatch, now + timedelta(minutes=4, seconds=59))
    assert _check(True) is None
    assert len(calls) == 1

    _freeze_now(monkeypatch, now + timedelta(minutes=5))
    assert _check(True) is None
    assert len(calls) == 2

    _freeze_now(monkeypatch, now + timedelta(days=30))
    assert _check(True) is None
    assert len(calls) == 2


@pytest.mark.parametrize("failure", ["raise", "any_ok_false"])
def test_failed_clear_alert_retries_after_five_minutes(
    fallback_marker, monkeypatch: pytest.MonkeyPatch, failure: str,
) -> None:
    now = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)
    _freeze_now(monkeypatch, now)
    assert _check(True) is None
    calls: list[str] = []

    def publish_clear(message: str, **kwargs: object) -> SimpleNamespace:
        calls.append(message)
        if len(calls) == 1:
            if failure == "raise":
                raise RuntimeError("transport down")
            return SimpleNamespace(any_ok=False)
        return SimpleNamespace(any_ok=True)

    monkeypatch.setattr("krepis.alerts.publish_clear", publish_clear)

    detail = _check(False)
    assert detail is not None
    if failure == "raise":
        assert "transport down" in detail
    else:
        assert "no delivery surface" in detail
    assert len(calls) == 1

    _freeze_now(monkeypatch, now + timedelta(minutes=4, seconds=59))
    assert _check(False) is None
    assert len(calls) == 1

    _freeze_now(monkeypatch, now + timedelta(minutes=5))
    assert _check(False) is None
    assert len(calls) == 2

    _freeze_now(monkeypatch, now + timedelta(days=30))
    assert _check(False) is None
    assert len(calls) == 2


@pytest.mark.parametrize("failed_state", [True, False])
def test_reversal_after_failed_delivery_needs_no_announcement(
    fallback_marker, monkeypatch: pytest.MonkeyPatch, failed_state: bool,
) -> None:
    now = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)
    _freeze_now(monkeypatch, now)
    if not failed_state:
        assert _check(True) is None

    failed = Mock(return_value=SimpleNamespace(any_ok=False))
    reverse = Mock(return_value=SimpleNamespace(any_ok=True))
    monkeypatch.setattr(alerts, "publish", failed if failed_state else reverse)
    monkeypatch.setattr(alerts, "publish_clear", reverse if failed_state else failed)

    assert "no delivery surface" in (_check(failed_state) or "")
    _freeze_now(monkeypatch, now + timedelta(minutes=5))
    assert _check(not failed_state) is None
    reverse.assert_not_called()
    failed.assert_called_once()


def test_keyboard_interrupt_leaves_a_claim_the_next_call_takes_over(
    fallback_marker, monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)
    _freeze_now(monkeypatch, now)
    calls: list[str] = []

    def publish(message: str, **kwargs: object) -> SimpleNamespace:
        calls.append(message)
        if len(calls) == 1:
            raise KeyboardInterrupt
        return SimpleNamespace(any_ok=True)

    monkeypatch.setattr("krepis.alerts.publish", publish)

    with pytest.raises(KeyboardInterrupt):
        _check(True)
    assert len(calls) == 1

    _freeze_now(monkeypatch, now + timedelta(minutes=4, seconds=59))
    assert _check(True) is None
    assert len(calls) == 1

    _freeze_now(monkeypatch, now + timedelta(minutes=5))
    assert _check(True) is None
    assert len(calls) == 2

    _freeze_now(monkeypatch, now + timedelta(days=30))
    assert _check(True) is None
    assert len(calls) == 2


def test_two_callers_at_the_same_moment_send_once(
    fallback_marker, monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    entered = threading.Event()
    release = threading.Event()

    def publish(message: str, **kwargs: object) -> SimpleNamespace:
        calls.append(message)
        entered.set()
        assert release.wait(timeout=5)
        return SimpleNamespace(any_ok=True)

    monkeypatch.setattr("krepis.alerts.publish", publish)
    results: list[str | None] = []

    def first() -> None:
        results.append(_check(True))

    thread = threading.Thread(target=first)
    thread.start()
    try:
        assert entered.wait(timeout=5)
        assert _check(True) is None
        assert len(calls) == 1
    finally:
        release.set()
        thread.join(timeout=5)
    assert not thread.is_alive()
    assert results == [None]
    assert len(calls) == 1


@pytest.mark.parametrize("state", [True, False])
def test_legacy_state_marker_without_end_time_counts_as_announced(
    fallback_marker, monkeypatch: pytest.MonkeyPatch, state: bool,
) -> None:
    key = _marker_key()
    fallback_marker.objs[key] = (
        json.dumps({
            "dedup_key": "llm-fallback:med",
            "state": state,
            "generation": "old",
        }).encode("utf-8"),
        '"old"',
    )
    calls: list[str] = []
    monkeypatch.setattr(
        "krepis.alerts.publish",
        lambda *a, **k: calls.append("publish") or SimpleNamespace(any_ok=True),
    )
    monkeypatch.setattr(
        "krepis.alerts.publish_clear",
        lambda *a, **k: calls.append("clear") or SimpleNamespace(any_ok=True),
    )

    assert _check(state) is None
    assert calls == []


@pytest.mark.parametrize("state", [True, False])
def test_unreadable_store_sends_nothing_and_returns_the_error(
    fallback_marker, monkeypatch: pytest.MonkeyPatch, state: bool,
) -> None:
    def fail_get(*, Bucket: str, Key: str) -> dict[str, object]:
        raise ClientError({"Error": {"Code": "AccessDenied"}}, "GetObject")

    monkeypatch.setattr(fallback_marker, "get_object", fail_get)
    calls: list[str] = []
    monkeypatch.setattr(
        "krepis.alerts.publish",
        lambda *a, **k: calls.append("publish") or SimpleNamespace(any_ok=True),
    )
    monkeypatch.setattr(
        "krepis.alerts.publish_clear",
        lambda *a, **k: calls.append("clear") or SimpleNamespace(any_ok=True),
    )

    detail = _check(state)
    assert detail is not None
    assert "AccessDenied" in detail
    assert calls == []
