"""The multi-client trace count waits for projected search results with a deadline."""

from __future__ import annotations

import json

import httpx
import pytest

from tests.real_models import test_multi_client_stress

START_TIME = "2026-10-05T14:35:48Z"
RUN_TAG = "stress-test-0123abcd"


def _server_client(respond) -> test_multi_client_stress._ServerClient:
    server_client = test_multi_client_stress._ServerClient()
    server_client.close()
    server_client._client = httpx.Client(base_url="https://example.test", transport=httpx.MockTransport(respond))
    return server_client


def test_trace_count_waits_until_every_trace_is_searchable() -> None:
    totals = [0, 3, 6]
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"total": totals[min(len(requests) - 1, len(totals) - 1)]})

    server_client = _server_client(respond)
    try:
        publication = test_multi_client_stress._poll_for_traces(
            server_client, RUN_TAG, START_TIME, 6, timeout=0.5, interval=0.01
        )
    finally:
        server_client.close()

    assert publication.published
    assert publication.value == 6
    assert len(requests) == 3
    assert [request.url.path for request in requests] == ["/api/v1/traces/search"] * 3
    assert json.loads(requests[0].content) == {
        "tags": [RUN_TAG],
        "start_time_from": START_TIME,
        "page_size": 1,
    }
    assert 0 < requests[0].extensions["timeout"]["read"] <= 0.5


def test_trace_count_treats_a_search_timeout_as_not_searchable_yet() -> None:
    calls = 0

    def respond(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ReadTimeout("search timed out", request=request)
        return httpx.Response(200, json={"total": 6})

    server_client = _server_client(respond)
    try:
        publication = test_multi_client_stress._poll_for_traces(
            server_client, RUN_TAG, START_TIME, 6, timeout=0.5, interval=0.01
        )
    finally:
        server_client.close()

    assert publication.published
    assert publication.value == 6
    assert calls == 2


def test_trace_count_reports_the_last_total_when_traces_never_arrive() -> None:
    server_client = _server_client(lambda _request: httpx.Response(200, json={"total": 2}))
    try:
        publication = test_multi_client_stress._poll_for_traces(
            server_client, RUN_TAG, START_TIME, 6, timeout=0.05, interval=0.01
        )
    finally:
        server_client.close()

    assert not publication.published
    assert publication.value == 2


def test_trace_count_surfaces_a_server_error() -> None:
    server_client = _server_client(lambda _request: httpx.Response(500, json={"error": "search failed"}))
    try:
        with pytest.raises(httpx.HTTPStatusError, match="500"):
            test_multi_client_stress._poll_for_traces(server_client, RUN_TAG, START_TIME, 6, timeout=0.5, interval=0.01)
    finally:
        server_client.close()
