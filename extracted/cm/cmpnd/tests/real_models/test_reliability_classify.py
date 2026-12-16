"""Unit coverage for the external-outage classifier (no staging needed).

``is_external_outage`` is the after-the-fact twin of ``tolerate_external_outage``
for call sites that collect an exception first (the concurrent-optimize worker),
so its verdict must match: real-LM/upstream timeouts + a 504 are external; every
other error — including a genuine 5xx — is the platform's to answer for.
"""

from __future__ import annotations

from unittest import mock

import httpx
import pytest
import requests

from cmpnd import exporter_http, optimization
from cmpnd.configuration import Config
from cmpnd_ingest.endpoints import Endpoints
from tests._fake_clock import FakeClock
from tests.real_models._reliability import (
    MODEL_FORMAT_OR_PROVIDER_FAILURE,
    is_external_outage,
    is_search_timeout,
)


def _status_error(code: int) -> httpx.HTTPStatusError:
    req = httpx.Request("POST", "https://staging.example/optimize")
    resp = httpx.Response(code, request=req)
    return httpx.HTTPStatusError("boom", request=req, response=resp)


def _wrap(cause: BaseException) -> RuntimeError:
    """Re-raise ``cause`` as a RuntimeError with a real ``__cause__`` chain,
    mirroring how ``cmpnd.optimization._request`` wraps an httpx timeout into an
    ``OptimizeError(...) from exc``."""
    try:
        raise cause
    except BaseException as exc:  # noqa: BLE001
        try:
            raise RuntimeError("optimize: network error") from exc
        except RuntimeError as wrapped:
            return wrapped


def test_timeouts_and_unreachable_are_external():
    for exc in (
        httpx.ReadTimeout("read timed out"),
        httpx.ConnectTimeout("connect timed out"),
        httpx.ConnectError("refused"),
        httpx.RemoteProtocolError("peer closed"),
        requests.exceptions.Timeout("slow"),
        requests.exceptions.ConnectionError("down"),
    ):
        assert is_external_outage(exc), f"{type(exc).__name__} should be external"


def test_504_is_external_but_other_5xx_is_not():
    assert is_external_outage(_status_error(504))
    for code in (500, 502, 503, 400, 404):
        assert not is_external_outage(_status_error(code)), f"{code} must stay a hard failure"


def test_non_http_errors_are_not_external():
    for exc in (ValueError("bad"), AssertionError("regression"), RuntimeError("oops")):
        assert not is_external_outage(exc)


def test_sdk_wrapped_transport_timeout_is_external():
    # An OptimizeError-style wrapper whose __cause__ is an httpx timeout must be
    # recognized by walking the cause chain.
    assert is_external_outage(_wrap(httpx.ReadTimeout("read timed out")))


def test_wrapper_over_non_external_cause_is_not_external():
    assert not is_external_outage(_wrap(ValueError("bad payload")))


def test_bare_wrapper_without_cause_is_not_external():
    assert not is_external_outage(RuntimeError("optimize: network error"))


class _StatusError(RuntimeError):
    """Stand-in for cmpnd's OptimizeError: carries a structured status_code but
    no httpx cause (how a 504 on optimize initiate/poll surfaces)."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        self.status_code = status_code
        super().__init__(message)


def _transient_answer(request: httpx.Request) -> httpx.Response:
    """The server's answer for a transient condition: 503 + Retry-After + the
    body field, all carrying the one fact."""
    return httpx.Response(
        503,
        json={"error": "insert failed", "retryable": True, "retry_after": 5},
        headers={"Retry-After": "5"},
    )


def test_optimize_poll_that_times_out_on_transient_answers_is_not_external():
    """Riding through transient answers is tolerance; a poll that sees nothing else
    until its caller's timeout is the platform failing to come back. It must gate the
    lane, never skip it — otherwise a broken platform reads as green-by-skip."""
    client = mock.MagicMock()
    client.get.return_value = httpx.Response(
        503, json={"error": "insert failed", "retryable": True}, request=httpx.Request("GET", "https://x/optimize")
    )

    with mock.patch.object(optimization, "time", FakeClock()), pytest.raises(optimization.OptimizeError) as exc:
        optimization._poll_until_terminal(
            client, Endpoints("https://x"), {"X-API-Key": "k"}, "dep-1", "gepa", "op-1", 3.0, 600.0
        )

    assert "did not finish within 600.0s" in str(exc.value)
    assert exc.value.optimization_id == "op-1"
    assert not is_external_outage(exc.value)


def test_exhausted_export_retry_budget_is_not_external():
    exporter = exporter_http.BatchExporter(Config(api_key="k", endpoint="https://x"))
    exporter._wait_before_retry = lambda seconds: True  # no sleeping in a unit test
    client = httpx.Client(base_url="https://x", transport=httpx.MockTransport(_transient_answer))

    with pytest.raises(exporter_http.ExportRetriesExhausted) as exc:
        exporter._send_json_retrying(client, "POST", "/api/v1/traces", {})

    assert "transient responses over" in str(exc.value)
    assert not is_external_outage(exc.value)


def test_sdk_504_status_code_is_external_but_other_status_is_not():
    # A 504 surfaced as OptimizeError(status_code=504) — no httpx cause — is the
    # same gateway timeout and must skip; a 4xx/other-5xx stays a hard failure.
    assert is_external_outage(_StatusError("failed to poll gepa: HTTP 504", status_code=504))
    for code in (500, 502, 503, 409, 422, 404):
        assert not is_external_outage(_StatusError(f"HTTP {code}", status_code=code)), f"{code} must gate"
    # ...even when the 504 status error is itself wrapped one level deeper.
    assert is_external_outage(_wrap(_StatusError("HTTP 504", status_code=504)))


def test_rlm_retry_policy_keeps_local_and_lane_failures():
    assert MODEL_FORMAT_OR_PROVIDER_FAILURE.kwargs == {
        "reruns": 2,
        "reruns_delay": 120,
        "only_rerun": ["AdapterParseError", "RetryableProviderError"],
    }


def _search_refusal(code: int, body: object) -> httpx.HTTPStatusError:
    req = httpx.Request("POST", "https://staging.example/api/v1/traces/search")
    resp = httpx.Response(code, request=req, json=body)
    return httpx.HTTPStatusError("refused", request=req, response=resp)


def test_search_timeout_is_recognized_but_is_not_external():
    timed_out = _search_refusal(422, {"error": "search ran out of time", "error_code": "search_timed_out"})
    assert is_search_timeout(timed_out)
    assert not is_external_outage(timed_out)


def test_other_search_refusals_are_not_a_search_timeout():
    assert not is_search_timeout(_search_refusal(422, {"error_code": "search_term_needs_program"}))
    assert not is_search_timeout(_search_refusal(422, {"error": "unparseable start_time_from"}))
    assert not is_search_timeout(_search_refusal(500, {"error_code": "search_timed_out"}))
    assert not is_search_timeout(_search_refusal(422, ["search_timed_out"]))
    req = httpx.Request("POST", "https://staging.example/api/v1/traces/search")
    not_json = httpx.HTTPStatusError("refused", request=req, response=httpx.Response(422, request=req, text="<html>"))
    assert not is_search_timeout(not_json)
    assert not is_search_timeout(RuntimeError("search_timed_out"))
