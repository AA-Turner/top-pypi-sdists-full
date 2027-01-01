"""Offline contracts for the strict AMS utility-agent action reads."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

ACTION_ROW = {
    "id": "action/one",
    "invocation_id": "invocation",
    "agent_id": "agent",
    "patient_id": "patient",
    "action_name": "Alert high blood pressure detected",
    "action_description": "private action description",
    "severity": "warning",
    "status": "generated",
    "follow_up_required": True,
    "follow_up_days": 7,
    "priority_score": 80,
    "created_at": "2026-01-01T00:00:00Z",
    "future_field": "ignored",
}

ACTION_ROW_WITHOUT_OPTIONALS = {
    "id": "action-two",
    "invocation_id": "invocation",
    "agent_id": "agent",
    "patient_id": "patient",
    "action_name": "No follow-up needed",
    "action_description": None,
    "severity": "info",
    "status": "acknowledged",
    "follow_up_required": None,
    "follow_up_days": None,
    "priority_score": None,
    "created_at": "2026-01-02T00:00:00Z",
}

ACTION = {
    "id": "action/one",
    "invocation_id": "invocation",
    "agent_id": "agent",
    "tenant_id": "tenant",
    "patient_id": "patient",
    "action_name": "Alert high blood pressure detected",
    "action_description": "private action description",
    "severity": "warning",
    "category": "clinical",
    "status": "generated",
    "recommended_intervention": "private recommendation",
    "supporting_evidence": {"private": "evidence"},
    "clinical_rationale": "private rationale",
    "references_guidelines": {"private": "guideline"},
    "priority_score": 80,
    "target_role": "nurse",
    "follow_up_required": True,
    "follow_up_days": 7,
    "action_metadata": {"private": "metadata"},
    "tags": ["synthetic"],
    "status_changed_at": None,
    "acknowledged_at": None,
    "acknowledged_by_user_id": None,
    "is_archived": False,
    "archived_at": None,
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z",
    "future_field": "ignored",
}

STATISTICS = {
    "total_actions": 3,
    "by_severity": {"info": 1, "warning": 1, "critical": 1},
    "by_status": {"generated": 2, "acknowledged": 1},
    "critical_unaddressed": 1,
    "follow_ups_due": 0,
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_actions_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, query, decoding, or a write method breaks this test."""
    from healthcloud.clients.ams_admin_resources import ActionsResource
    from healthcloud.models.ams_admin import AgentAction, AgentActionRow, AgentActionStatistics

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, dict(request.url.params)))
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/actions"):
            return httpx.Response(200, json=[ACTION_ROW, ACTION_ROW_WITHOUT_OPTIONALS])
        if request.url.path.endswith("/actions-statistics"):
            return httpx.Response(200, json=STATISTICS)
        return httpx.Response(200, json=ACTION)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.actions
        assert isinstance(resource, ActionsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(
            not hasattr(resource, name)
            for name in ("create", "update", "delete", "acknowledge", "archive", "set_status", "execute")
        )
        _attach(client, handler)

        rows = resource.list("agent")
        action = resource.get("agent", "action/one")
        statistics = resource.statistics("agent")

        assert all(isinstance(item, AgentActionRow) for item in rows)
        assert rows[0].follow_up_required is True
        assert not hasattr(rows[0], "future_field")
        assert isinstance(action, AgentAction)
        assert action.clinical_rationale == "private rationale"
        assert not hasattr(action, "future_field")
        assert isinstance(statistics, AgentActionStatistics)
        assert statistics.by_severity == {"info": 1, "warning": 1, "critical": 1}
        assert not hasattr(statistics, "future_field")

    assert calls == [
        (
            "GET",
            "/api/ams/agents/agent/actions",
            {"limit": "100", "offset": "0"},
        ),
        ("GET", "/api/ams/agents/agent/actions/action/one", {}),
        ("GET", "/api/ams/agents/agent/actions-statistics", {}),
    ]


def test_action_list_sends_only_the_filters_it_was_given():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.actions.list("agent")
        sdk.ams_admin.actions.list(
            "agent",
            invocation_id="invocation",
            severity="critical",
            status="generated",
            follow_up_required=False,
            limit=5,
            offset=10,
        )

    assert seen == [
        {"limit": "100", "offset": "0"},
        {
            "invocation_id": "invocation",
            "severity": "critical",
            "status": "generated",
            "follow_up_required": "false",
            "limit": "5",
            "offset": "10",
        },
    ]
    assert all("patient_id" not in params for params in seen)


@pytest.mark.parametrize(
    "call",
    [
        lambda resource: resource.list(""),
        lambda resource: resource.list("."),
        lambda resource: resource.list(1),
        lambda resource: resource.get("", "action"),
        lambda resource: resource.get("agent", ".."),
        lambda resource: resource.get("agent", 1),
        lambda resource: resource.statistics("  "),
        lambda resource: resource.statistics(b"agent"),
        lambda resource: resource.list("agent", invocation_id=" "),
        lambda resource: resource.list("agent", severity=1),
        lambda resource: resource.list("agent", follow_up_required="true"),
        lambda resource: resource.list("agent", limit=0),
        lambda resource: resource.list("agent", offset=-1),
    ],
    ids=[
        "blank-agent",
        "dot-agent",
        "int-agent",
        "blank-agent-get",
        "dot-action",
        "int-action",
        "blank-agent-stats",
        "bytes-agent-stats",
        "blank-invocation",
        "int-severity",
        "str-follow-up",
        "zero-limit",
        "negative-offset",
    ],
)
def test_action_reads_refuse_unsafe_arguments_before_transport(call):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe argument reached transport: {request.url}"))
        with pytest.raises(ValueError):
            call(sdk.ams_admin.actions)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [ACTION_ROW | {"id": ""}],
        [ACTION_ROW | {"id": "."}],
        [ACTION_ROW | {"id": 7}],
        [ACTION_ROW | {"severity": None}],
        [ACTION_ROW | {"priority_score": "80"}],
        [ACTION_ROW | {"follow_up_required": "yes"}],
    ],
)
def test_action_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.actions.list("agent")


@pytest.mark.parametrize("body", [[], "action", ACTION | {"tags": None}, ACTION | {"id": 7}])
def test_action_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.actions.get("agent", "action")


@pytest.mark.parametrize(
    "body",
    [
        {},
        [],
        "statistics",
        STATISTICS | {"total_actions": -1},
        STATISTICS | {"by_severity": {"info": -1}},
        STATISTICS | {"by_status": {"": 1}},
        STATISTICS | {"critical_unaddressed": "1"},
    ],
)
def test_action_statistics_refuses_malformed_or_impossible_counts(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.actions.statistics("agent")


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
def test_action_get_returns_none_for_a_bodyless_2xx_answer(response):
    """A body-less 2xx is ``None`` (the CLI's ``not_found``), never a raise."""

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        assert sdk.ams_admin.actions.get("agent", "action") is None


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
def test_action_statistics_refuses_a_bodyless_2xx_answer(response):
    """A statistics route names no record: an empty answer is a bad response."""

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        with pytest.raises(ValueError):
            sdk.ams_admin.actions.statistics("agent")
