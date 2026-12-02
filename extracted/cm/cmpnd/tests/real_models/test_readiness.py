"""Deterministic contracts for bounded stress-read publication polling."""

from __future__ import annotations

import time
import urllib.error

import pytest

from tests.real_models import _readiness


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    def advance(self, seconds: float) -> None:
        self.now += seconds


def install_fake_clock(monkeypatch) -> FakeClock:
    clock = FakeClock()
    monkeypatch.setattr(time, "monotonic", clock.monotonic)
    monkeypatch.setattr(time, "sleep", clock.sleep)
    return clock


def test_wait_for_publication_returns_a_late_published_read(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    response_timeouts: list[float] = []
    responses = iter([[], [{"trace_id": "trace-1"}]])

    def read(remaining_timeout):
        timeout = remaining_timeout()
        assert timeout is not None
        response_timeouts.append(timeout)
        return next(responses)

    result = _readiness.wait_for_publication(read, bool, timeout=5.0, interval=2.0)

    assert result.published
    assert result.value == [{"trace_id": "trace-1"}]
    assert response_timeouts == [5.0, 3.0]
    assert clock.sleeps == [2.0]


def test_wait_for_publication_caps_each_read_below_the_full_budget(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    response_timeouts: list[float | None] = []
    responses = iter([[], [{"trace_id": "trace-1"}]])

    def read(remaining_timeout):
        response_timeouts.append(remaining_timeout())
        return next(responses)

    result = _readiness.wait_for_publication(read, bool, timeout=90.0, interval=3.0, read_timeout=10.0)

    assert result.published
    # Each request is bounded by read_timeout (10.0), never the whole remaining
    # budget (90.0, then 87.0), so one slow read cannot spend the window.
    assert response_timeouts == [10.0, 10.0]
    assert clock.sleeps == [3.0]


def test_read_tolerating_timeout_treats_a_read_timeout_as_unpublished():
    def read(_remaining_timeout):
        raise TimeoutError("the read operation timed out")

    wrapped = _readiness.read_tolerating_timeout(read, [])

    assert wrapped(lambda: 5.0) == []


def test_read_tolerating_timeout_treats_a_connect_phase_timeout_as_unpublished():
    def read(_remaining_timeout):
        raise urllib.error.URLError(TimeoutError("timed out"))

    assert _readiness.read_tolerating_timeout(read, [])(lambda: 5.0) == []


def test_read_tolerating_timeout_surfaces_a_non_timeout_urlerror():
    def read(_remaining_timeout):
        raise urllib.error.URLError(ConnectionRefusedError("refused"))

    with pytest.raises(urllib.error.URLError):
        _readiness.read_tolerating_timeout(read, [])(lambda: 5.0)


def test_read_tolerating_timeout_passes_a_successful_read_through():
    def read(_remaining_timeout):
        return ["value"]

    assert _readiness.read_tolerating_timeout(read, [])(lambda: 5.0) == ["value"]


def test_read_tolerating_timeout_does_not_swallow_other_errors():
    def read(_remaining_timeout):
        raise RuntimeError("POST /api/v1/traces/search -> HTTP 500")

    with pytest.raises(RuntimeError, match="HTTP 500"):
        _readiness.read_tolerating_timeout(read, [])(lambda: 5.0)


def test_wait_for_publication_keeps_polling_after_a_read_timeout(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    attempts = {"n": 0}

    def read(_remaining_timeout):
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise TimeoutError("the read operation timed out")
        return [{"trace_id": "trace-1"}]

    result = _readiness.wait_for_publication(
        _readiness.read_tolerating_timeout(read, []),
        bool,
        timeout=90.0,
        interval=3.0,
    )

    # A timed-out first poll is retried to publication, not fatal.
    assert result.published
    assert result.value == [{"trace_id": "trace-1"}]
    assert attempts["n"] == 2
    assert clock.sleeps == [3.0]


def test_wait_for_publication_returns_the_last_missing_value_at_deadline(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    response_timeouts: list[float] = []

    def read(remaining_timeout):
        timeout = remaining_timeout()
        assert timeout is not None
        response_timeouts.append(timeout)
        return []

    result = _readiness.wait_for_publication(read, bool, timeout=5.0, interval=2.0)

    assert not result.published
    assert result.value == []
    assert response_timeouts == [5.0, 3.0, 1.0]
    assert clock.sleeps == [2.0, 2.0, 1.0]


def test_wait_for_publication_rejects_a_result_that_arrives_after_the_deadline(monkeypatch):
    clock = install_fake_clock(monkeypatch)

    def read(remaining_timeout):
        assert remaining_timeout() == 5.0
        clock.advance(5.0)
        return ["published-too-late"]

    result = _readiness.wait_for_publication(read, bool, timeout=5.0, interval=2.0)

    assert not result.published
    assert result.value == ["published-too-late"]
    assert clock.sleeps == []


def test_wait_for_publication_never_starts_a_second_read_after_the_first_uses_the_budget(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    requests: list[float] = []

    def read(remaining_timeout):
        first_timeout = remaining_timeout()
        assert first_timeout is not None
        requests.append(first_timeout)
        clock.advance(5.0)
        assert remaining_timeout() is None
        return []

    result = _readiness.wait_for_publication(read, bool, timeout=5.0, interval=2.0)

    assert not result.published
    assert requests == [5.0]
    assert clock.sleeps == []


def test_source_models_wait_for_empty_collections_to_publish(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    collections = {
        "parent-deployment": iter([[], [{"trace_id": "parent-trace"}]]),
        "optimized-deployment": iter([[], [{"trace_id": "optimized-trace"}]]),
    }

    def search_traces(deployment_id: str, _timeout: float):
        return next(collections[deployment_id])

    def get_trace(trace_id: str, _timeout: float):
        return {"spans": [{"model_name": "provider/student-model", "trace_id": trace_id}]}

    result = _readiness.wait_for_publication(
        lambda remaining_timeout: _readiness.read_scope_source_models(
            ("parent-deployment", "optimized-deployment"),
            search_traces,
            get_trace,
            remaining_timeout,
            fake_prefix="cmpnd-fake/",
        ),
        lambda evidence: _readiness.each_scope_has_real_model(
            evidence,
            model="provider/student-model",
            fake_prefix="cmpnd-fake/",
        ),
        timeout=5.0,
        interval=2.0,
    )

    assert result.published
    assert result.value is not None
    assert result.value.models_by_scope == {
        "parent-deployment": {"provider/student-model"},
        "optimized-deployment": {"provider/student-model"},
    }
    assert clock.sleeps == [2.0]


def test_source_models_use_source_spans_when_collection_models_are_empty(monkeypatch):
    install_fake_clock(monkeypatch)

    evidence = _readiness.read_scope_source_models(
        ("parent-deployment", "optimized-deployment"),
        lambda deployment_id, _timeout: [{"trace_id": f"{deployment_id}-trace", "model_name": ""}],
        lambda _trace_id, _timeout: {"spans": [{"model_name": "provider/student-model"}]},
        lambda: 5.0,
        fake_prefix="cmpnd-fake/",
    )

    assert _readiness.each_scope_has_real_model(
        evidence,
        model="provider/student-model",
        fake_prefix="cmpnd-fake/",
    )


def test_source_models_pass_the_detail_timeout_to_the_server_client(monkeypatch):
    install_fake_clock(monkeypatch)
    import httpx

    from tests.real_models.test_optimize_loop_wasm import _ServerClient

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"spans": [{"model_name": "provider/student-model"}]})

    server_client = _ServerClient()
    server_client.close()
    server_client._client = httpx.Client(
        base_url="https://platform.example",
        transport=httpx.MockTransport(handler),
    )
    try:
        evidence = _readiness.read_scope_source_models(
            ("parent-deployment",),
            lambda _deployment_id, _timeout: [{"trace_id": "source-trace"}],
            lambda trace_id, timeout: server_client.get_trace(trace_id, timeout=timeout),
            lambda: 5.0,
            fake_prefix="cmpnd-fake/",
        )
    finally:
        server_client.close()

    assert _readiness.each_scope_has_real_model(
        evidence,
        model="provider/student-model",
        fake_prefix="cmpnd-fake/",
    )
    assert [request.url.path for request in requests] == ["/api/v1/traces/source-trace"]
    assert requests[0].extensions["timeout"] == {
        "connect": 5.0,
        "read": 5.0,
        "write": 5.0,
        "pool": 5.0,
    }


def test_source_models_reject_a_fake_model_in_a_later_trace(monkeypatch):
    install_fake_clock(monkeypatch)

    def get_trace(trace_id: str, _timeout: float):
        model = "provider/student-model" if trace_id == "first" else "cmpnd-fake/student"
        return {"spans": [{"model_name": model}]}

    with pytest.raises(AssertionError, match="fake provider"):
        _readiness.read_scope_source_models(
            ("parent-deployment", "optimized-deployment"),
            lambda deployment_id, _timeout: (
                [{"trace_id": "first"}, {"trace_id": "later"}] if deployment_id == "parent-deployment" else []
            ),
            get_trace,
            lambda: 5.0,
            fake_prefix="cmpnd-fake/",
        )


def test_source_models_require_evidence_from_the_optimized_deployment(monkeypatch):
    install_fake_clock(monkeypatch)

    evidence = _readiness.read_scope_source_models(
        ("parent-deployment", "optimized-deployment"),
        lambda deployment_id, _timeout: [{"trace_id": "parent-trace"}] if deployment_id == "parent-deployment" else [],
        lambda _trace_id, _timeout: {"spans": [{"model_name": "provider/student-model"}]},
        lambda: 5.0,
        fake_prefix="cmpnd-fake/",
    )

    assert not _readiness.each_scope_has_real_model(
        evidence,
        model="provider/student-model",
        fake_prefix="cmpnd-fake/",
    )


def test_source_models_do_not_start_the_second_scope_after_the_first_uses_the_budget(monkeypatch):
    clock = install_fake_clock(monkeypatch)
    searched: list[str] = []
    details: list[str] = []

    def search_traces(deployment_id: str, _timeout: float):
        searched.append(deployment_id)
        clock.advance(5.0)
        return [{"trace_id": "parent-trace"}]

    def get_trace(trace_id: str, _timeout: float):
        details.append(trace_id)
        return {"spans": []}

    evidence = _readiness.read_scope_source_models(
        ("parent-deployment", "optimized-deployment"),
        search_traces,
        get_trace,
        lambda: 5.0 - clock.monotonic() if clock.monotonic() < 5.0 else None,
        fake_prefix="cmpnd-fake/",
    )

    assert not evidence.complete
    assert searched == ["parent-deployment"]
    assert details == []


def test_source_models_propagate_an_api_error_immediately(monkeypatch):
    clock = install_fake_clock(monkeypatch)

    def get_trace(_trace_id: str, _timeout: float):
        raise RuntimeError("trace detail returned HTTP 500")

    with pytest.raises(RuntimeError, match="HTTP 500"):
        _readiness.read_scope_source_models(
            ("parent-deployment",),
            lambda _deployment_id, _timeout: [{"trace_id": "trace-1"}],
            get_trace,
            lambda: 5.0,
            fake_prefix="cmpnd-fake/",
        )
    assert clock.sleeps == []


def test_wait_for_publication_propagates_a_fake_provider_result_immediately(monkeypatch):
    clock = install_fake_clock(monkeypatch)

    with pytest.raises(AssertionError, match="fake provider"):
        _readiness.wait_for_publication(
            lambda _remaining_timeout: {"cmpnd-fake/student"},
            lambda models: _readiness.real_model_is_published(
                models,
                model="provider/student-model",
                fake_prefix="cmpnd-fake/",
            ),
            timeout=5.0,
            interval=2.0,
        )
    assert clock.sleeps == []
