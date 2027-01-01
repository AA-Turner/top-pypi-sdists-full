"""Offline contracts for the strict AMS usage, dashboard and audit-log reads."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

USAGE = {
    "id": "usage/one",
    "tenant_id": "tenant",
    "agent_id": "agent",
    "occurred_at": "2026-01-01T00:00:00+00:00",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z",
    "tokens_used": 12,
    "cost": 0.01,
    "metadata": {"private": "private usage metadata"},
    "request_summary": "private request prose",
    "event_key": "private event key",
    "event_hash": "private event hash",
    "future_field": "ignored",
}
BREAKDOWN = {"key": "agent", "events": 2, "tokens": 12, "cost": 0.01}
ANALYTICS = {
    "total_events": 2,
    "total_tokens": 12,
    "total_cost": 0.01,
    "by_agent": [BREAKDOWN],
    "by_tenant": [BREAKDOWN],
}
DASHBOARD = {
    "agents_by_type": [{"key": "utility", "label": "Utility agent", "count": 2}],
    "agents_by_department": [{"key": "dept", "label": "Care", "count": 2}],
    "top_agents_by_usage": [{"agent_id": "agent", "agent_name": "Agent One", "events": 2, "tokens": 12, "cost": 0.01}],
    "top_tools_by_frequency": [{"tool_id": "tool", "tool_name": "Tool One", "agent_count": 2}],
}
AUDIT_ENTRY = {
    "id": "audit/one",
    "tenant_id": "tenant",
    "actor_user_id": "admin",
    "action": "update",
    "resource_type": "AIAgent",
    "resource_id": "agent",
    "details": {"private": "private audit detail"},
    "event_key": "private audit event key",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z",
}
AUDIT = {
    "period": "today",
    "start": "2026-01-01T00:00:00Z",
    "end": "2026-01-02T00:00:00Z",
    "entries": [AUDIT_ENTRY],
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_usage_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong route, auth, query, decoding, or a write method breaks this test."""
    from healthcloud.clients.ams_admin_resources import UsageResource
    from healthcloud.models.ams_admin import AIAgentUsage, UsageAnalytics

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, dict(request.url.params)))
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/usage/analytics"):
            return httpx.Response(200, json=ANALYTICS)
        return httpx.Response(200, json=[USAGE])

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.usage
        assert isinstance(resource, UsageResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("create", "update", "delete", "archive"))
        _attach(client, handler)

        usage = resource.list()
        analytics = resource.analytics()

        assert all(isinstance(item, AIAgentUsage) for item in usage)
        assert usage[0].request_summary == "private request prose"
        assert usage[0].metadata == {"private": "private usage metadata"}
        assert not hasattr(usage[0], "future_field")
        assert isinstance(analytics, UsageAnalytics)
        assert analytics.by_agent[0].key == "agent"

    assert calls == [
        ("GET", "/api/ams/usage", {}),
        ("GET", "/api/ams/usage/analytics", {}),
    ]


def test_usage_list_sends_the_agent_filter_only_when_it_is_given():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=[])

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.usage.list()
        sdk.ams_admin.usage.list(agent_id="agent")

    assert seen == [{}, {"agent_id": "agent"}]


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"agent"])
def test_usage_reads_refuse_unsafe_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.usage.get(identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.usage.list(agent_id=identifier)


def test_usage_get_quotes_the_id_and_classifies_a_null_body_as_no_record():
    seen: list[str] = []
    bodies = iter([httpx.Response(200, json=USAGE), httpx.Response(200)])

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.raw_path.decode())
        return next(bodies)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        found = sdk.ams_admin.usage.get("usage/one")
        missing = sdk.ams_admin.usage.get("usage/two")

    assert seen == ["/api/ams/usage/usage%2Fone", "/api/ams/usage/usage%2Ftwo"]
    assert found is not None and found.id == "usage/one"
    # The transport returns ``None`` for any answer with no content: the caller
    # classifies that as ``not_found`` rather than as a bad response.
    assert missing is None


def test_usage_get_raises_the_transport_error_on_a_404():
    from healthcloud.errors import HealthCloudHTTPError

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(404, json={"error": "not found"}))
        with pytest.raises(HealthCloudHTTPError) as raised:
            sdk.ams_admin.usage.get("usage")
    assert raised.value.status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {},
        "usage",
        [1],
        [USAGE | {"id": ""}],
        [USAGE | {"agent_id": None}],
        [USAGE | {"tokens_used": -1}],
        [USAGE | {"cost": "free"}],
    ],
)
def test_usage_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.usage.list()


@pytest.mark.parametrize("body", [None, "analytics", [], {"total_events": 1}])
def test_usage_analytics_refuses_a_malformed_or_empty_body(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.usage.analytics()


def test_dashboard_resource_reads_the_served_series():
    from healthcloud.clients.ams_admin_resources import DashboardResource
    from healthcloud.models.ams_admin import AgentDashboardAnalytics

    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        return httpx.Response(200, json=DASHBOARD)

    with HCSDK(access_token="private-token") as sdk:
        client = sdk.ams_admin
        assert isinstance(client.dashboard, DashboardResource)
        assert all(not hasattr(client.dashboard, name) for name in ("list", "create", "update", "delete"))
        _attach(client, handler)
        dashboard = client.dashboard.get()

    assert seen == ["/api/ams/analytics/agents-dashboard"]
    assert isinstance(dashboard, AgentDashboardAnalytics)
    assert [item.label for item in dashboard.agents_by_type] == ["Utility agent"]
    assert dashboard.top_tools_by_frequency[0].agent_count == 2


@pytest.mark.parametrize("body", [None, "dashboard", [], {"agents_by_type": []}])
def test_dashboard_refuses_a_malformed_or_empty_body(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.dashboard.get()


def test_audit_resource_sends_the_period_and_echoes_the_server_window():
    from healthcloud.clients.ams_admin_resources import AuditResource
    from healthcloud.models.ams_admin import AuditLogQueryResult, AuditPeriod

    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json=AUDIT)

    with HCSDK(access_token="private-token") as sdk:
        client = sdk.ams_admin
        assert isinstance(client.audit, AuditResource)
        assert all(not hasattr(client.audit, name) for name in ("list", "create", "update", "delete"))
        _attach(client, handler)
        result = client.audit.get(AuditPeriod.LAST_MONTH)
        defaulted = client.audit.get()

    # The period is always sent explicitly, and the default matches the server's.
    assert seen == [{"period": "last_month"}, {"period": "today"}]
    assert isinstance(result, AuditLogQueryResult)
    assert result.period == "today"
    assert (result.start, result.end) == ("2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z")
    assert result.entries[0].details == {"private": "private audit detail"}
    assert defaulted.entries[0].action == "update"


@pytest.mark.parametrize("period", ["last_week", "", "TODAY", None, 1])
def test_audit_refuses_a_period_outside_the_servers_enum_before_transport(period: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid period reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.audit.get(period)


@pytest.mark.parametrize("body", [None, "audit", [], {"period": "today"}])
def test_audit_refuses_a_malformed_or_empty_body(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.audit.get()


def test_audit_keeps_the_servers_own_period_string_rather_than_failing_the_read():
    """A new server-side period must stay readable: the field is the served string."""

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=AUDIT | {"period": "last_quarter"}))
        result = sdk.ams_admin.audit.get()
    assert result.period == "last_quarter"
