"""Offline contracts for the strict AMS utility-agent run reads."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

RUN = {
    "id": "invocation/one",
    "agent_id": "agent",
    "patient_id": "patient",
    "status": "completed",
    "start_time": "2026-01-01T00:00:00Z",
    "end_time": "2026-01-01T00:00:02Z",
    "output_actions": [
        {
            "name": "Alert high blood pressure detected",
            "description": "private action description",
            "severity": "warning",
            "patient_id": "patient",
            "tenant_id": "tenant",
            "metadata": {"private": "payload"},
        }
    ],
    "logs": "private runner log",
    "error_message": None,
    "execution_time_ms": 2000,
    "future_field": "ignored",
}

RUN_WITHOUT_OPTIONALS = {
    "id": "invocation-two",
    "agent_id": "agent",
    "patient_id": "patient",
    "status": "pending",
    "start_time": "2026-01-01T00:00:00Z",
    "end_time": None,
    "output_actions": [],
    "logs": "",
    "error_message": "boom",
    "execution_time_ms": 0,
}

INVOCATION = {
    "id": "invocation/one",
    "agent_id": "agent",
    "tenant_id": "tenant",
    "patient_id": "patient",
    "invoked_by_user_id": "admin",
    "triggered_by_schedule_id": None,
    "status": "completed",
    "model_used": "synthetic-small",
    "temperature": 0.2,
    "max_tokens": 512,
    "patient_context_snapshot": {"private": "context"},
    "input_metadata": {"private": "input"},
    "output_metadata": {"private": "output"},
    "tags": ["synthetic"],
    "start_time": "2026-01-01T00:00:00Z",
    "end_time": "2026-01-01T00:00:02Z",
    "execution_time_ms": 2000,
    "model_tokens_prompt": 10,
    "model_tokens_completion": 20,
    "model_tokens_total": 30,
    "estimated_cost_usd": 0.0001,
    "execution_log": "private execution log",
    "error_message": None,
    "error_trace": "private trace",
    "actions_count": 1,
    "result_summary": "Synthetic summary",
    "status_changed_at": "2026-01-01T00:00:02Z",
    "is_archived": False,
    "archived_at": None,
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:02Z",
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_runs_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, query, decoding, or a write method breaks this test."""
    from healthcloud.clients.ams_admin_resources import RunsResource
    from healthcloud.models.ams_admin import AgentInvocation, AgentRun

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), dict(request.url.params)))
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/invocations"):
            return httpx.Response(200, json=[RUN, RUN_WITHOUT_OPTIONALS])
        return httpx.Response(200, json=INVOCATION)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.runs
        assert isinstance(resource, RunsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("create", "update", "delete", "archive", "execute"))
        _attach(client, handler)

        runs = resource.list("agent")
        invocation = resource.get("agent", "invocation/one")

        assert all(isinstance(item, AgentRun) for item in runs)
        assert runs[0].output_actions[0].severity == "warning"
        assert not hasattr(runs[0], "future_field")
        assert isinstance(invocation, AgentInvocation)
        assert invocation.execution_log == "private execution log"
        assert not hasattr(invocation, "future_field")

    assert calls == [
        (
            "GET",
            "https://ams.example.test/api/ams/agents/agent/invocations?limit=100&offset=0",
            {"limit": "100", "offset": "0"},
        ),
        # The transport quotes the record ID, so it reaches the server escaped.
        ("GET", "https://ams.example.test/api/ams/agents/agent/invocations/invocation%2Fone", {}),
    ]


def test_run_list_sends_only_the_filters_it_was_given():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.runs.list("agent")
        sdk.ams_admin.runs.list("agent", status="failed", limit=5, offset=10)

    assert seen == [
        {"limit": "100", "offset": "0"},
        {"status": "failed", "limit": "5", "offset": "10"},
    ]
    assert all("patient_id" not in params for params in seen)


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"agent"])
def test_run_reads_refuse_unsafe_agent_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.runs.list(identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.runs.get(identifier, "invocation")


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"invocation"])
def test_run_get_refuses_unsafe_invocation_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.runs.get("agent", identifier)


@pytest.mark.parametrize(("limit", "offset"), [(0, 0), (-1, 0), (100, -1), (True, 0), (100, 1.0)])
def test_run_list_refuses_invalid_pages_before_transport(limit: object, offset: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid page reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.runs.list("agent", limit=limit, offset=offset)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [RUN | {"id": ""}],
        [RUN | {"id": "."}],
        [RUN | {"id": 7}],
        [RUN | {"status": None}],
        [RUN | {"output_actions": None}],
        [RUN | {"execution_time_ms": "2000"}],
        [RUN | {"output_actions": [{"severity": "warning"}]}],
    ],
)
def test_run_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.runs.list("agent")


@pytest.mark.parametrize("body", [[], "run", INVOCATION | {"actions_count": "1"}, INVOCATION | {"id": 7}])
def test_run_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.runs.get("agent", "invocation")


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
def test_run_get_returns_none_for_a_bodyless_2xx_answer(response):
    """The real resource, not a fake: a body-less 2xx is ``None``, never a raise.

    The CLI classifies that ``None`` as ``not_found``; raising here would make the
    caller report a validation failure for a missing record instead.
    """
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        assert sdk.ams_admin.runs.get("agent", "invocation") is None
