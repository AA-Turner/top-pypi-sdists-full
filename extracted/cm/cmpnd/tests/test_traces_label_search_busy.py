"""A label search waits out serve's busy answer, then gives up with a clear error.

Serve admits a few org-wide label searches at a time. Past its per-org cap
`POST /api/v1/traces/search` answers 429 with `Retry-After` and a body that says
`retryable: true`. A search is a read, so the SDK and the CLI wait the time serve
asks for and send it again, a bounded number of times, then raise an error that
says the server is busy with other label searches. The CLI says once on stderr
that it is waiting.

Driven over a real `httpx.Client` on an `httpx.MockTransport`.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

import cmpnd
from cmpnd import _http, _traces
from cmpnd.cli import api_client
from cmpnd.cli.commands import traces

TRACE = {"trace_id": "5f0c3d7e-7d8b-4e0c-9a51-2c6b1f4f9e21"}
BUSY = {
    "error": "another label search in this organization is running; retry after the Retry-After interval, "
    "or filter by program",
    "error_code": "label_search_busy",
    "retryable": True,
    "retry_after": 2,
}
TASK_BUSY = {
    "error": "too many label searches are running; retry after the Retry-After interval, or filter by program",
    "error_code": "label_search_busy",
    "retryable": True,
    "retry_after": 2,
}


def _busy(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(429, headers={"Retry-After": "2"}, json=BUSY)


def _task_busy(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(429, headers={"Retry-After": "2"}, json=TASK_BUSY)


def _filtered(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"traces": [TRACE], "labels": json.loads(request.content)["labels"]})


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    slept: list[float] = []
    monkeypatch.setattr(_traces, "_sleep", slept.append)
    return slept


@pytest.fixture
def wire(monkeypatch: pytest.MonkeyPatch) -> Callable[..., list[httpx.Request]]:
    def install(*answers: Callable[[httpx.Request], httpx.Response]) -> list[httpx.Request]:
        seen: list[httpx.Request] = []

        def answer(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return answers[min(len(seen), len(answers)) - 1](request)

        original = httpx.Client
        monkeypatch.setattr(
            httpx,
            "Client",
            lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(answer), **kwargs),
        )
        return seen

    return install


def _client() -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_test_key", endpoint="https://example.test")


def _cli_list(*flags: str) -> Any:
    parser = argparse.ArgumentParser(prog="cmpnd")
    traces.register(parser.add_subparsers(dest="resource"))
    args = parser.parse_args(["traces", "list", *flags])
    return args.func(api_client.ApiClient(api_key="ct_test_key", endpoint="https://example.test"), args)


class TestTheSdk:
    def test_a_busy_answer_then_an_answer_returns_the_traces(self, wire, waits):
        seen = wire(_busy, _filtered)
        assert _client().list_traces(labels={"env": "prod"}) == [TRACE]
        assert len(seen) == 2
        assert seen[0].content == seen[1].content
        assert waits == [2.0]

    def test_a_server_busy_every_time_raises_after_a_bounded_number_of_tries(self, wire, waits):
        seen = wire(_busy)
        with pytest.raises(_http.ApiError, match="busy with other label searches") as raised:
            _client().list_traces(labels={"env": "prod"})
        assert raised.value.status_code == 429
        assert raised.value.error_code == "label_search_busy"
        assert "another label search in this organization is running" in str(raised.value)
        assert len(seen) == _traces.BUSY_SEARCH_ATTEMPTS
        assert waits == [2.0] * (_traces.BUSY_SEARCH_ATTEMPTS - 1)

    def test_the_final_error_carries_serves_reason_for_a_task_wide_shed(self, wire, waits):
        # A shed for the whole task is not about the organization, and the error says so.
        wire(_task_busy)
        with pytest.raises(_http.ApiError) as raised:
            _client().list_traces(labels={"env": "prod"})
        assert raised.value.error_code == "label_search_busy"
        assert "too many label searches are running" in str(raised.value)
        assert "your organization" not in str(raised.value)

    def test_a_retryable_429_with_another_code_raises_at_once(self, wire, waits):
        seen = wire(
            lambda request: httpx.Response(
                429,
                headers={"Retry-After": "2"},
                json={"error": "slow down", "error_code": "run_key_budget", "retryable": True, "retry_after": 2},
            )
        )
        with pytest.raises(_http.ApiError) as raised:
            _client().list_traces(labels={"env": "prod"})
        assert raised.value.error_code == "run_key_budget"
        assert len(seen) == 1
        assert waits == []

    def test_a_refusal_that_is_not_busy_raises_at_once(self, wire, waits):
        seen = wire(lambda request: httpx.Response(429, json={"error": "rate limited"}))
        with pytest.raises(_http.ApiError, match="429"):
            _client().list_traces(labels={"env": "prod"})
        assert len(seen) == 1
        assert waits == []


class TestTheCli:
    def test_it_says_once_that_it_waits_then_answers(self, wire, waits, capsys):
        seen = wire(_busy, _busy, _filtered)
        assert _cli_list("--label", "env=prod")["traces"] == [TRACE]
        assert len(seen) == 3
        err = capsys.readouterr().err
        assert err.count("busy with other label searches") == 1, err

    def test_a_server_busy_every_time_exits_with_the_busy_error(self, wire, waits):
        seen = wire(_busy)
        with pytest.raises(api_client.CliError, match="busy with other label searches"):
            _cli_list("--label", "env=prod")
        assert len(seen) == _traces.BUSY_SEARCH_ATTEMPTS
