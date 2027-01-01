"""Offline contracts for the AMS vibecoder outbox reads and its one retry write."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

OUTBOX_STATS = {
    "pending": 3,
    "processing": 1,
    "dead_letter": 2,
    "oldest_pending": "2026-01-01T00:00:00+00:00",
    "oldest_processing": None,
    "measured_at": "2026-01-02T00:00:00+00:00",
    "future_field": "ignored",
}
DEAD_LETTER_EVENT = {
    "id": "event-one",
    "event_type": "agent.message",
    "attempts": 10,
    "last_error": "private outbox traceback\nsecond line",
    "created_at": "2026-01-01T00:00:00+00:00",
    # The route's SELECT serves none of these; a payload must never be modelled.
    "payload": {"private": "event-payload"},
    "tenant_id": "tenant",
    "status": "dead_letter",
    "max_attempts": 10,
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_operations_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong route, query, decoding, or a write method breaks this test."""
    from healthcloud.clients.ams_admin_resources import OperationsResource
    from healthcloud.models.ams_admin import DeadLetterEvent, OutboxStats

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), dict(request.url.params)))
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/dead-letter"):
            return httpx.Response(200, json=[DEAD_LETTER_EVENT])
        return httpx.Response(200, json=OUTBOX_STATS)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.operations
        assert isinstance(resource, OperationsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        # Only the retry write lives here; no catalog CRUD leaked in with it.
        assert all(not hasattr(resource, name) for name in ("create", "update", "delete", "get"))
        _attach(client, handler)

        stats = resource.stats()
        events = resource.dead_letter()

        assert isinstance(stats, OutboxStats)
        assert stats.pending == 3 and stats.dead_letter == 2
        assert stats.oldest_processing is None
        assert stats.measured_at == "2026-01-02T00:00:00+00:00"
        assert not hasattr(stats, "future_field")
        assert all(isinstance(item, DeadLetterEvent) for item in events)
        assert events[0].last_error == "private outbox traceback\nsecond line"
        # Fields the route never selects are never modelled.
        for absent in ("payload", "tenant_id", "status", "max_attempts"):
            assert not hasattr(events[0], absent), absent

    assert calls == [
        ("GET", "https://ams.example.test/api/ams/vibecoder/operations/outbox", {}),
        ("GET", "https://ams.example.test/api/ams/vibecoder/operations/outbox/dead-letter?limit=50", {"limit": "50"}),
    ]


def test_the_dead_letter_read_sends_only_the_limit_it_was_given():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.operations.dead_letter()
        sdk.ams_admin.operations.dead_letter(limit=100)

    assert seen == [{"limit": "50"}, {"limit": "100"}]


@pytest.mark.parametrize("limit", [0, -1, 101, True, 1.0, "50"])
def test_the_dead_letter_read_refuses_an_out_of_range_limit_before_transport(limit: object):
    """The route has no ``Query`` bounds: the server clamps, the client refuses."""
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid limit reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.operations.dead_letter(limit=limit)


@pytest.mark.parametrize(
    "body",
    [
        {},
        "outbox",
        [],
        # The three counts are required ints, measured_at a required string.
        OUTBOX_STATS | {"pending": None},
        OUTBOX_STATS | {"pending": "3"},
        OUTBOX_STATS | {"dead_letter": -1},
        OUTBOX_STATS | {"measured_at": ""},
        {key: value for key, value in OUTBOX_STATS.items() if key != "measured_at"},
    ],
)
def test_the_outbox_stats_read_refuses_malformed_bodies(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.operations.stats()


@pytest.mark.parametrize(
    "body",
    [
        {},
        "events",
        [{"not": "an event"}],
        [DEAD_LETTER_EVENT | {"id": ""}],
        [DEAD_LETTER_EVENT | {"id": ".."}],
        [DEAD_LETTER_EVENT | {"attempts": -1}],
        [DEAD_LETTER_EVENT | {"created_at": None}],
        [DEAD_LETTER_EVENT | {"event_type": ""}],
    ],
)
def test_the_dead_letter_read_refuses_malformed_rows(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.operations.dead_letter()


def test_the_dead_letter_read_keeps_a_null_or_absent_last_error():
    """A row the worker never recorded an error for must not fail the whole read."""

    without = {key: value for key, value in DEAD_LETTER_EVENT.items() if key != "last_error"}
    with HCSDK(access_token="private-token") as sdk:
        _attach(
            sdk.ams_admin,
            lambda _request: httpx.Response(200, json=[DEAD_LETTER_EVENT | {"last_error": None}, without]),
        )
        events = sdk.ams_admin.operations.dead_letter()
    assert [item.last_error for item in events] == [None, None]


def test_an_unconstrained_event_type_and_any_attempts_count_are_accepted():
    """``status`` is TEXT with no CHECK and ``event_type`` is open: no enum here."""

    rows = [
        DEAD_LETTER_EVENT | {"event_type": "some.future.event"},
        DEAD_LETTER_EVENT | {"event_type": "agent.message", "attempts": 0},
    ]
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=rows))
        events = sdk.ams_admin.operations.dead_letter()
    assert [item.event_type for item in events] == ["some.future.event", "agent.message"]
    assert events[1].attempts == 0


RETRY_ACK = {"event_id": "event-one", "status": "pending"}


def test_the_retry_sends_one_bodyless_post_with_no_query_and_decodes_the_ack():
    """A body, a query parameter, a second request or a wrong route breaks this."""
    from healthcloud.models.ams_admin import RetryAck

    calls: list[tuple[str, str, dict, bytes]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), dict(request.url.params), request.content))
        return httpx.Response(200, json=RETRY_ACK | {"future_field": "ignored"})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        ack = sdk.ams_admin.operations.retry("event-one")

    assert isinstance(ack, RetryAck)
    # Both values are the route's own: the id echoed back and its literal status.
    assert ack.event_id == "event-one" and ack.status == "pending"
    assert not hasattr(ack, "future_field")
    for absent in ("payload", "tenant_id", "attempts", "max_attempts"):
        assert not hasattr(ack, absent), absent
    assert calls == [
        (
            "POST",
            "https://ams.example.test/api/ams/vibecoder/operations/outbox/event-one/retry",
            {},
            # No body at all: the route takes none, and the transport sends none.
            b"",
        )
    ]


def test_the_retry_quotes_the_event_id_into_one_path_segment():
    """An id is a path segment: it is quoted, never concatenated raw."""
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"event_id": "a b", "status": "pending"})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.operations.retry("a b")

    assert seen == ["https://ams.example.test/api/ams/vibecoder/operations/outbox/a%20b/retry"]


@pytest.mark.parametrize(
    "event_id",
    [
        pytest.param("", id="empty"),
        pytest.param("   ", id="blank"),
        pytest.param(".", id="dot"),
        pytest.param("..", id="dot-dot"),
        pytest.param(None, id="none"),
    ],
)
def test_the_retry_refuses_an_unusable_event_id_before_transport(event_id: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unusable id reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.operations.retry(event_id)


@pytest.mark.parametrize(
    "body",
    [
        {},
        "retry",
        [],
        RETRY_ACK | {"event_id": ""},
        RETRY_ACK | {"status": ""},
        RETRY_ACK | {"status": None},
        RETRY_ACK | {"event_id": ".."},
        {"event_id": "event-one"},
    ],
)
def test_the_retry_refuses_malformed_acknowledgements(body):
    """A 2xx whose body is not the route's two-string ack is a decode failure."""
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.operations.retry("event-one")


def test_the_retry_accepts_any_status_literal_the_route_echoes():
    """``status`` is the route's own literal, not a closed enum, so no enum check."""
    with HCSDK(access_token="private-token") as sdk:
        _attach(
            sdk.ams_admin, lambda _request: httpx.Response(200, json={"event_id": "e", "status": "some.future.state"})
        )
        assert sdk.ams_admin.operations.retry("e").status == "some.future.state"
