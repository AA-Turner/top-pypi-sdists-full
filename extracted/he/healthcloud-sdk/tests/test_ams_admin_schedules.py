"""Offline contracts for strict AMS agent-schedule reads and send-once writes."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud import HCSDK

SCHEDULE = {
    "id": "schedule/one",
    "tenant_id": "tenant",
    "created_by_user_id": "admin",
    "created_date": "2026-01-01",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-02T00:00:00Z",
    "name": "Morning round",
    "agent_id": "agent/one",
    "cron_expression": "0 9 * * 1-5",
    "description": "private schedule description",
    "active": True,
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def _write_handler(calls, *, status, body=SCHEDULE):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(
            {
                "method": request.method,
                "url": str(request.url),
                "body": json.loads(request.content) if request.content else None,
            }
        )
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(status, json=body)

    return handler


def test_schedules_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import SchedulesResource
    from healthcloud.models.ams_admin import Schedule

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/schedules"):
            return httpx.Response(200, json=[SCHEDULE])
        return httpx.Response(200, json=SCHEDULE)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.schedules
        assert isinstance(resource, SchedulesResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("activate", "run", "execute"))
        _attach(client, handler)

        schedules = resource.list()
        schedule = resource.get("schedule/one")

        assert all(isinstance(item, Schedule) for item in schedules)
        assert schedule.active is True
        assert schedule.cron_expression == "0 9 * * 1-5"
        assert not hasattr(schedule, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/schedules",
        "https://ams.example.test/api/ams/schedules/schedule%2Fone",
    ]


def test_schedule_reads_send_no_query_parameters_and_no_write_verbs():
    """The collection route takes no limit/offset/filter: inventing one breaks this."""

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=[SCHEDULE] if request.url.path.endswith("/schedules") else SCHEDULE)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.schedules.list()
        sdk.ams_admin.schedules.get("schedule/one")

    assert [(request.method, request.url.query) for request in requests] == [("GET", b""), ("GET", b"")]


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"schedule"])
def test_schedule_record_methods_refuse_unsafe_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.get(identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.update(identifier, name="Renamed")
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.delete(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [SCHEDULE | {"id": ""}],
        [SCHEDULE | {"id": "   "}],
        [SCHEDULE | {"id": "."}],
        [SCHEDULE | {"id": ".."}],
        [SCHEDULE | {"id": 7}],
        [SCHEDULE | {"name": None}],
        [SCHEDULE | {"tenant_id": ""}],
        [SCHEDULE | {"agent_id": ""}],
        [SCHEDULE | {"cron_expression": None}],
        [SCHEDULE | {"active": "yes"}],
        [SCHEDULE | {"active": None}],
    ],
)
def test_schedule_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.schedules.list()


@pytest.mark.parametrize("body", [[], "schedule", SCHEDULE | {"description": 7}, SCHEDULE | {"active": 1}])
def test_schedule_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.schedules.get("schedule")


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200),
        httpx.Response(200, content=b""),
        httpx.Response(200, content=b"null"),
        httpx.Response(204),
    ],
    ids=["no-body", "empty-body", "null-body", "no-content"],
)
def test_schedule_get_returns_none_for_a_bodyless_2xx_answer(response):
    """A body-less 2xx is ``None``, never a raise: the CLI classifies it as not_found."""

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        assert sdk.ams_admin.schedules.get("schedule") is None


def test_schedule_writes_and_delete_send_exactly_the_pinned_bodies():
    calls: list[dict] = []

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        _attach(client, _write_handler(calls, status=201))

        created = client.schedules.create(
            name="Morning round",
            agent_id="agent/one",
            cron_expression="0 9 * * 1-5",
            created_by_user_id="admin",
            tenant_id="tenant",
        )
        assert created.id == "schedule/one"

        client.schedules.update("schedule/one", cron_expression="30 8 * * 1", description=None)

        assert client.schedules.delete("schedule/one") is None

    assert [call["method"] for call in calls] == ["POST", "PUT", "DELETE"]
    assert calls[0]["url"] == "https://ams.example.test/api/ams/schedules"
    # ScheduleCreate declares tenant_id required (the route then overwrites it) and
    # has no `active` field at all: a client active would be silently dropped.
    assert calls[0]["body"] == {
        "name": "Morning round",
        "agent_id": "agent/one",
        "cron_expression": "0 9 * * 1-5",
        "created_by_user_id": "admin",
        "tenant_id": "tenant",
    }
    assert "active" not in calls[0]["body"]
    assert calls[1]["url"] == "https://ams.example.test/api/ams/schedules/schedule%2Fone"
    # exclude_unset: only the fields passed, and an explicit null clears the description.
    assert calls[1]["body"] == {"cron_expression": "30 8 * * 1", "description": None}
    assert calls[2]["url"] == "https://ams.example.test/api/ams/schedules/schedule%2Fone"
    assert calls[2]["body"] is None


def test_schedule_create_sends_an_optional_description_and_never_active():
    calls: list[dict] = []
    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, _write_handler(calls, status=201))
        sdk.ams_admin.schedules.create(
            name="Morning round",
            agent_id="agent/one",
            cron_expression="*/15 * * * *",
            created_by_user_id="admin",
            tenant_id="tenant",
            description="weekday only",
        )
    assert calls[0]["body"] == {
        "name": "Morning round",
        "agent_id": "agent/one",
        "cron_expression": "*/15 * * * *",
        "created_by_user_id": "admin",
        "tenant_id": "tenant",
        "description": "weekday only",
    }
    assert "active" not in calls[0]["body"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "agent_id": "agent", "cron_expression": "0 9 * * *", "created_by_user_id": "a", "tenant_id": "t"},
        {
            "name": "  ",
            "agent_id": "agent",
            "cron_expression": "0 9 * * *",
            "created_by_user_id": "a",
            "tenant_id": "t",
        },
        {"name": "n", "agent_id": "", "cron_expression": "0 9 * * *", "created_by_user_id": "a", "tenant_id": "t"},
        {"name": "n", "agent_id": "agent", "cron_expression": "", "created_by_user_id": "a", "tenant_id": "t"},
        {"name": "n", "agent_id": "agent", "cron_expression": "0 9 * * *", "created_by_user_id": "", "tenant_id": "t"},
        {
            "name": "n",
            "agent_id": "agent",
            "cron_expression": "0 9 * * *",
            "created_by_user_id": "a",
            "tenant_id": "  ",
        },
        {
            "name": "n",
            "agent_id": "agent",
            "cron_expression": "0 9 * * *",
            "created_by_user_id": "a",
            "tenant_id": "t",
            "description": "   ",
        },
        {"name": 7, "agent_id": "agent", "cron_expression": "0 9 * * *", "created_by_user_id": "a", "tenant_id": "t"},
    ],
)
def test_schedule_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid create reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.create(**kwargs)


def test_schedule_update_refuses_an_empty_write_and_never_expresses_agent_or_active():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid update reached transport: {request.url}"))
        with pytest.raises(ValueError, match="at least one field"):
            sdk.ams_admin.schedules.update("schedule")
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.update("schedule", name="   ")
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.update("schedule", cron_expression="  ")
        with pytest.raises(TypeError):
            # ScheduleUpdate has no agent_id and no active: the target agent is
            # fixed at creation and enablement is a separate operation.
            sdk.ams_admin.schedules.update("schedule", agent_id="agent")
        with pytest.raises(TypeError):
            sdk.ams_admin.schedules.update("schedule", active=False)


@pytest.mark.parametrize(
    "response",
    [httpx.Response(200), httpx.Response(200, json={"unexpected": "shape"}), httpx.Response(201, json=[])],
    ids=["no-body", "not-a-schedule", "list-body"],
)
def test_schedule_writes_refuse_an_unreadable_readback(response):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.create(
                name="Morning round",
                agent_id="agent/one",
                cron_expression="0 9 * * *",
                created_by_user_id="admin",
                tenant_id="tenant",
            )
        with pytest.raises(ValueError):
            sdk.ams_admin.schedules.update("schedule", name="Renamed")


def test_schedule_delete_refuses_a_response_body():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=SCHEDULE))
        with pytest.raises(ValueError, match="no response content"):
            sdk.ams_admin.schedules.delete("schedule")
