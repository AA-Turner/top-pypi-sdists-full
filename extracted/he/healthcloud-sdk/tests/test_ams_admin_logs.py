"""Offline contracts for the strict AMS agent activity-log read."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

ENTRY = {
    "kind": "user_message",
    "detail": "private wss message text",
    "agent_id": "agent",
    "ts": "2026-01-01T00:00:00+00:00",
    "future_field": "ignored",
}
ENTRY_WITHOUT_DETAIL = {
    "kind": "system",
    "agent_id": "agent",
    "ts": "2026-01-01T00:00:01+00:00",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_logs_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong route, auth, query, decoding, or a write method breaks this test."""
    from healthcloud.clients.ams_admin_resources import LogsResource
    from healthcloud.models.ams_admin import AgentLogEntry

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), dict(request.url.params)))
        assert request.headers["Authorization"] == "Bearer private-token"
        return httpx.Response(200, json=[ENTRY, ENTRY_WITHOUT_DETAIL])

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.logs
        assert isinstance(resource, LogsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("create", "update", "delete", "get", "archive"))
        _attach(client, handler)

        entries = resource.list("agent")

        assert all(isinstance(item, AgentLogEntry) for item in entries)
        assert entries[0].detail == "private wss message text"
        assert entries[1].detail is None
        assert not hasattr(entries[0], "future_field")

    assert calls == [
        (
            "GET",
            "https://ams.example.test/api/ams/agents/agent/logs?limit=100",
            {"limit": "100"},
        )
    ]


def test_the_log_read_sends_only_the_limit_it_was_given():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.logs.list("agent")
        sdk.ams_admin.logs.list("agent", limit=1000)

    assert seen == [{"limit": "100"}, {"limit": "1000"}]


@pytest.mark.parametrize("limit", [0, -1, 1001, True, 1.0, "100"])
def test_the_log_read_refuses_an_out_of_range_limit_before_transport(limit: object):
    """The route has no ``Query`` bounds: the server clamps, the client refuses."""
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid limit reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.logs.list("agent", limit=limit)


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"agent"])
def test_the_log_read_refuses_unsafe_agent_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.logs.list(identifier)


def test_the_log_read_quotes_the_agent_id():
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.raw_path.decode())
        return httpx.Response(200, json=[])

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.logs.list("agent/one")

    assert seen == ["/api/ams/agents/agent%2Fone/logs?limit=100"]


@pytest.mark.parametrize(
    "body",
    [
        {},
        "logs",
        ["not-an-object"],
        [ENTRY | {"kind": ""}],
        [ENTRY | {"ts": None}],
        [ENTRY | {"kind": 7}],
    ],
)
def test_the_log_read_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.logs.list("agent")


def test_the_log_read_keeps_a_null_detail_rather_than_failing_the_list():
    """A concurrent/undecodable entry must not turn the whole read into a failure."""

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=[ENTRY | {"detail": None}]))
        entries = sdk.ams_admin.logs.list("agent")
    assert entries[0].detail is None
