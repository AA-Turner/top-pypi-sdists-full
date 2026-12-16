"""The SDK's half of serve's scheduled downtime answer.

While an operator has the platform in downtime, serve answers every request with

    HTTP/1.1 503 Service Unavailable
    Retry-After: 30

    {"error": "<message>", "error_code": "scheduled_downtime", "retryable": true, "retry_after": 30}

The trace exporter waits it out with no retry budget, every other call raises
PlatformDowntimeError, and the CLI prints the message and exits non-zero.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import _http, cli, optimization, retry
from cmpnd.cli import api_client
from cmpnd_ingest import exporter_http
from cmpnd_ingest.endpoints import Endpoints
from tests import test_exporter

MESSAGE = "The platform is down for a database upgrade until 15:30 UTC."

DOWNTIME = (
    503,
    {
        "error": MESSAGE,
        "error_code": "scheduled_downtime",
        "retryable": True,
        "retry_after": 30,
        "request_id": "req_downtime",
    },
    {"Retry-After": "30"},
)


def _downtime_response() -> httpx.Response:
    status, body, headers = DOWNTIME
    return httpx.Response(status, json=body, headers=headers, request=httpx.Request("GET", "http://serve.test/x"))


# --- retry policy -----------------------------------------------------------


def test_is_downtime_reads_the_error_code():
    assert retry.is_downtime(_downtime_response())
    other = httpx.Response(503, json={"error": "x", "error_code": "temporarily_unavailable", "retryable": True})
    assert not retry.is_downtime(other)
    assert not retry.is_downtime(httpx.Response(503, text="<html>down</html>"))


def test_downtime_delay_never_comes_before_retry_after_and_spreads_clients():
    delays = [retry.downtime_delay(_downtime_response()) for _ in range(200)]
    assert min(delays) >= 30.0
    assert max(delays) <= 30.0 * (1 + retry.DOWNTIME_JITTER)
    # Clients that saw the same answer do not all come back at one moment.
    assert max(delays) - min(delays) > 5.0


def test_downtime_delay_caps_a_long_hint_and_still_spreads_clients():
    answer = httpx.Response(
        503, json={"error_code": "scheduled_downtime", "retryable": True}, headers={"Retry-After": "3600"}
    )
    delays = [retry.downtime_delay(answer) for _ in range(200)]
    assert max(delays) <= retry.DOWNTIME_MAX_DELAY_SECONDS
    assert max(delays) - min(delays) > 5.0


# --- trace exporter ---------------------------------------------------------


def test_exporter_holds_traces_through_downtime_longer_than_its_budget():
    """Twenty downtime answers outlast both MAX_ATTEMPTS and BUDGET_SECONDS. The
    exporter waits them out, then delivers every queued trace and drops none."""
    answers = [DOWNTIME] * 20 + [test_exporter._OK_ANSWER]
    capture = test_exporter.ContractCapture(answers)
    exporter = test_exporter._make_seq_exporter(capture)
    waited = test_exporter._stub_retry_wait(exporter)

    items = [test_exporter._item("trace", test_exporter._make_trace()) for _ in range(3)]
    exporter._flush_batch(items)

    assert len(waited) >= 20
    assert sum(waited) > retry.BUDGET_SECONDS
    assert all(w >= 30.0 for w in waited), waited
    assert len(set(waited)) > 1, "downtime retries carry no jitter"
    assert exporter._error_count == 0
    assert exporter._dropped_count == 0
    assert exporter._exported_count > 0
    assert len(capture.requests) > 20, "nothing was sent once downtime ended"


def test_downtime_does_not_spend_the_transient_budget():
    """A blip after a long downtime still gets the full transient budget."""
    blip = test_exporter._transient_answer()
    answers = [DOWNTIME] * 15 + [blip] * (retry.MAX_ATTEMPTS - 1) + [test_exporter._OK_ANSWER]
    capture = test_exporter.ContractCapture(answers)
    exporter = test_exporter._make_seq_exporter(capture)

    exporter._flush_batch([test_exporter._item("trace", test_exporter._make_trace())])

    assert exporter._error_count == 0
    assert exporter._exported_count > 0


class _Clock:
    """The exporter's ``time`` module with a monotonic clock the test moves, so slow
    requests cost no wall time. The event loop keeps the real clock."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    def __getattr__(self, name: str) -> Any:
        return getattr(time, name)


def test_time_spent_in_downtime_does_not_spend_the_transient_budget():
    """A blip, then downtime whose requests are slow, then more blips. Neither the
    downtime requests nor the waits between them count against BUDGET_SECONDS, which
    the blip before downtime has started."""
    clock = _Clock()
    blip = test_exporter._transient_answer()
    answers = [blip] + [DOWNTIME] * 3 + [blip] * 2 + [test_exporter._OK_ANSWER]
    capture = test_exporter.ContractCapture(answers)

    def slow_in_downtime(request: httpx.Request) -> httpx.Response:
        response = capture.handler(request)
        if response.status_code == 503 and "scheduled_downtime" in response.text:
            clock.now += 50.0
        return response

    config = test_exporter._make_config()
    exporter = test_exporter.BatchExporter(config, transport=httpx.MockTransport(slow_in_downtime))

    def wait(seconds: float) -> bool:
        clock.now += seconds
        return True

    async def wait_async(seconds: float) -> bool:
        return wait(seconds)

    exporter._wait_before_retry = wait
    exporter._wait_before_retry_async = wait_async
    with mock.patch.object(exporter_http, "time", clock):
        exporter._flush_batch([test_exporter._item("trace", test_exporter._make_trace())])

    assert exporter._error_count == 0
    assert exporter._exported_count > 0


def test_exporter_names_the_downtime_once(caplog):
    capture = test_exporter.ContractCapture([DOWNTIME] * 5 + [test_exporter._OK_ANSWER])
    exporter = test_exporter._make_seq_exporter(capture)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        exporter._flush_batch([test_exporter._item("trace", test_exporter._make_trace())])

    assert caplog.text.count(MESSAGE) == 1, caplog.text
    assert "downtime ended" in caplog.text


def test_any_answer_but_downtime_ends_it(caplog):
    refused = (401, {"error": "Invalid or missing API key", "error_code": "api_key_invalid"}, {})
    capture = test_exporter.ContractCapture([DOWNTIME, refused])
    exporter = test_exporter._make_seq_exporter(capture)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        exporter._flush_batch([test_exporter._item("trace", test_exporter._make_trace())])

    assert "downtime ended" in caplog.text
    assert exporter._downtime_message is None


def test_shutdown_ends_the_wait_for_downtime():
    capture = test_exporter.ContractCapture([DOWNTIME])
    exporter = test_exporter._make_seq_exporter(capture)
    exporter._shutdown.set()

    exporter._flush_batch([test_exporter._item("trace", test_exporter._make_trace())])

    assert len(capture.requests) == 1
    assert exporter._error_count == 1


# --- other SDK calls --------------------------------------------------------


def _over_the_wire(answer: httpx.Response):
    real = httpx.Client

    def client(**kw: Any) -> httpx.Client:
        kw.pop("mounts", None)
        return real(**kw, transport=httpx.MockTransport(lambda _request: answer))

    return mock.patch("httpx.Client", client)


def test_an_sdk_call_raises_platform_downtime_with_the_message():
    with _over_the_wire(_downtime_response()):
        with pytest.raises(cmpnd.PlatformDowntimeError) as exc_info:
            api_client.ApiClient("k", "http://serve.test").get("/api/v1/programs")
    err = exc_info.value
    assert isinstance(err, cmpnd.ApiError)
    assert MESSAGE in str(err)
    assert err.error_code == "scheduled_downtime"
    assert err.retry_after == 30.0
    assert err.status_code == 503
    assert err.exit_code == 2


def test_every_platform_client_raises_platform_downtime():
    """Calls that build their own client, such as the optimize poll, the deploy
    upload and dataset sync, meet the same error as ApiClient's."""
    client = _http.new_client(transport=httpx.MockTransport(lambda _request: _downtime_response()))
    with client, pytest.raises(cmpnd.PlatformDowntimeError) as exc_info:
        client.get("http://serve.test/api/v1/datasets")
    assert MESSAGE in str(exc_info.value)
    assert exc_info.value.retry_after == 30.0


def test_a_platform_client_passes_other_answers_through():
    unavailable = httpx.Response(503, json={"error": "x", "error_code": "temporarily_unavailable", "retryable": True})
    client = _http.new_client(transport=httpx.MockTransport(lambda _request: unavailable))
    with client:
        assert client.get("http://serve.test/api/v1/datasets").status_code == 503


def test_the_optimize_poll_stops_with_the_downtime_message():
    """The status poll waits out 502, 503 and 504 until its timeout. Downtime ends it
    at once, with the operator's message, and the run goes on meanwhile."""
    client = _http.new_client(transport=httpx.MockTransport(lambda _request: _downtime_response()))
    with client, pytest.raises(cmpnd.PlatformDowntimeError) as exc_info:
        optimization._poll_until_terminal(
            client,
            Endpoints("http://serve.test"),
            {"X-API-Key": "k"},
            "d_1",
            "gepa",
            "o_1",
            0.01,
            600.0,
        )
    assert MESSAGE in str(exc_info.value)


def test_the_cli_prints_the_message_and_exits_nonzero(capsys):
    env = {"CMPND_API_KEY": "k", "CMPND_ENDPOINT": "http://serve.test"}
    clean = {k: v for k, v in os.environ.items() if k not in ("CMPND_API_KEY", "CMPND_ENDPOINT")}
    with (
        _over_the_wire(_downtime_response()),
        mock.patch("sys.argv", ["cmpnd", "programs", "list"]),
        mock.patch.dict(os.environ, {**clean, **env}, clear=True),
        pytest.raises(SystemExit) as exit_info,
    ):
        cli.main()
    assert exit_info.value.code == 2
    err = capsys.readouterr().err
    assert MESSAGE in err
    assert "Traceback" not in err
