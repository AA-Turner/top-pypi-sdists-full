"""Offline contracts for typed AMS team and organization reads."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudNetworkError

TEAM = {
    "id": "team/one",
    "tenant_id": "tenant",
    "created_by_user_id": "creator-private",
    "created_at": "2026-10-29T12:00:00Z",
    "updated_at": "2026-10-29T13:00:00Z",
    "created_date": "2026-10-29",
    "name": "Escalation Team",
    "department_id": "department-one",
    "description": "private description",
    "key": "escalation",
    "evaluation": {"required_eval_suite_ids": ["suite-one", "suite-two"]},
    "future_field": "ignored",
}

HIERARCHY = {
    "departments": [
        {
            "id": "department-one",
            "name": "Clinical Operations",
            "teams": [
                {
                    "id": "team-one",
                    "name": "Escalation Team",
                    "agents": [{"id": "agent-one", "name": "Ari", "type": "voice", "private": "ignored"}],
                    "private": "ignored",
                }
            ],
            "departments": [{"id": "department-child", "name": "Child", "teams": [], "departments": []}],
            "private": "ignored",
        }
    ],
    "private": "ignored",
}


def test_external_contract_owns_exact_server_built_hierarchy_route():
    import json

    contract = json.loads(
        (Path(__file__).resolve().parents[3] / "contracts/external/ams.openapi.json").read_text(encoding="utf-8")
    )
    operation = contract["paths"]["/analytics/org-chart"]
    assert set(operation) == {"get"}
    assert operation["get"]["operationId"] == "get_org_chart"
    assert operation["get"]["security"] == [{"tenantAdminBearer": []}]


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_team_and_organization_resources_borrow_transport_and_decode_exact_routes():
    """Wrong routes, auth, decoding, or independent lifecycles break this test."""
    from healthcloud.clients.ams_admin_resources import OrganizationResource, TeamsResource
    from healthcloud.models.ams_admin import OrgChart, OrgChartAgentNode, Team, TeamEvaluation

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/teams"):
            return httpx.Response(200, json=[TEAM, TEAM | {"id": "team-two"}])
        if "/teams/" in request.url.path:
            return httpx.Response(200, json=TEAM)
        if request.url.path.endswith("/analytics/org-chart"):
            return httpx.Response(200, json=HIERARCHY)
        pytest.fail(f"unexpected route: {request.url}")

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client.teams, TeamsResource)
        assert isinstance(client.organization, OrganizationResource)
        assert client.teams._client is client
        assert client.organization._client is client
        assert not hasattr(client.teams, "close")
        assert not hasattr(client.organization, "close")
        assert all(not hasattr(client.organization, name) for name in ("list", "create", "update", "delete"))
        _attach(client, handler)

        teams = client.teams.list()
        team = client.teams.get("team/one")
        hierarchy = client.organization.get_hierarchy()

        assert all(isinstance(item, Team) for item in teams)
        assert isinstance(team.evaluation, TeamEvaluation)
        assert team.evaluation.required_eval_suite_ids == ["suite-one", "suite-two"]
        assert team.created_by_user_id == "creator-private"
        assert not hasattr(team, "future_field")
        assert isinstance(hierarchy, OrgChart)
        assert isinstance(hierarchy.departments[0].teams[0].agents[0], OrgChartAgentNode)
        assert not hasattr(hierarchy, "private")
        assert not hasattr(hierarchy.departments[0].teams[0].agents[0], "private")

    assert calls == [
        "https://ams.example.test/api/ams/teams",
        "https://ams.example.test/api/ams/teams/team%2Fone",
        "https://ams.example.test/api/ams/analytics/org-chart",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_team_get_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.teams.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [TEAM | {"evaluation": None}],
        [TEAM | {"evaluation": {}}],
        [TEAM | {"evaluation": {"required_eval_suite_ids": "suite"}}],
        [TEAM | {"evaluation": {"required_eval_suite_ids": [""]}}],
        [TEAM | {"id": ""}],
        [TEAM | {"department_id": " "}],
    ],
)
def test_team_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.teams.list()


@pytest.mark.parametrize("body", [[], None, "team", TEAM | {"tenant_id": 7}])
def test_team_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.teams.get("team")


@pytest.mark.parametrize(
    "body",
    [
        [],
        None,
        {"departments": "not-a-list"},
        {"departments": [{}]},
        {"departments": [{"id": "", "name": "Department", "teams": [], "departments": []}]},
        {
            "departments": [
                {
                    "id": "department",
                    "name": "Department",
                    "teams": [{"id": "team", "name": "Team", "agents": [{}]}],
                    "departments": [],
                }
            ]
        },
        {
            "departments": [
                {
                    "id": "department",
                    "name": "Department",
                    "teams": [
                        {
                            "id": "team",
                            "name": "Team",
                            "agents": [{"id": "agent", "name": "Agent", "type": " "}],
                        }
                    ],
                    "departments": [],
                }
            ]
        },
    ],
)
def test_hierarchy_refuses_non_object_or_malformed_recursive_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.organization.get_hierarchy()


# --- Send-once write contracts (#820) ---


def test_teams_create_posts_required_fields_and_decodes_201():
    from healthcloud.models.ams_admin import Team

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(201, json=TEAM)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        team = sdk.ams_admin.teams.create(
            name="Escalation Team",
            department_id="department/parent",
            created_by_user_id="creator-private",
            description="description",
            key="escalation",
            required_eval_suite_ids=["suite-one"],
        )

    assert isinstance(team, Team)
    assert calls == [
        (
            "POST",
            "/api/ams/teams",
            {
                "name": "Escalation Team",
                "department_id": "department/parent",
                "created_by_user_id": "creator-private",
                "description": "description",
                "key": "escalation",
                "evaluation": {"required_eval_suite_ids": ["suite-one"]},
            },
        )
    ]


def test_teams_create_omits_unset_optional_fields():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(201, json=TEAM)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.teams.create(name="Ops", department_id="department", created_by_user_id="creator-private")

    assert calls == [{"name": "Ops", "department_id": "department", "created_by_user_id": "creator-private"}]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "department_id": "d", "created_by_user_id": "u"},
        {"name": "n", "department_id": " ", "created_by_user_id": "u"},
        {"name": "n", "department_id": "d", "created_by_user_id": ""},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "description": ""},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "required_eval_suite_ids": [""]},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "required_eval_suite_ids": "suite"},
    ],
)
def test_teams_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid input reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.teams.create(**kwargs)


def test_teams_update_sends_only_set_fields():
    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=TEAM)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        team = sdk.ams_admin.teams.update(
            "team/one", name="Renamed", description=None, required_eval_suite_ids=["suite-one", "suite-two"]
        )

    from healthcloud.models.ams_admin import Team

    assert isinstance(team, Team) and team.id == "team/one"
    assert calls == [
        (
            "PUT",
            "https://ams.example.test/api/ams/teams/team%2Fone",
            {
                "name": "Renamed",
                "description": None,
                "evaluation": {"required_eval_suite_ids": ["suite-one", "suite-two"]},
            },
        )
    ]


def test_teams_update_requires_at_least_one_field():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"empty update reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.teams.update("team")


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_team_write_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        for call in (
            lambda: sdk.ams_admin.teams.update(identifier, name="x"),
            lambda: sdk.ams_admin.teams.delete(identifier),
        ):
            with pytest.raises(ValueError):
                call()


def test_teams_delete_round_trip_and_refuses_unexpected_content():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        return httpx.Response(204)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.teams.delete("team") is None

    assert calls == [("DELETE", "/api/ams/teams/team")]

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=TEAM))
        with pytest.raises(ValueError):
            sdk.ams_admin.teams.delete("team")


def test_teams_write_refuses_non_object_response():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(201, json=[TEAM]))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.teams.create(name="Ops", department_id="d", created_by_user_id="u")


def test_teams_write_transport_failure_is_a_network_error_not_a_retry():
    """A transport-level failure (e.g. timeout) must surface as HealthCloudNetworkError."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection lost mid-write")

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        for call in (
            lambda: sdk.ams_admin.teams.create(name="Ops", department_id="d", created_by_user_id="u"),
            lambda: sdk.ams_admin.teams.update("team", name="x"),
            lambda: sdk.ams_admin.teams.delete("team"),
        ):
            with pytest.raises(HealthCloudNetworkError):
                call()
