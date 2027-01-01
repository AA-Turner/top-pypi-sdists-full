"""Offline contracts for strict AMS policy catalog reads."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud import HCSDK

POLICY = {
    "id": "policy/one",
    "tenant_id": "tenant",
    "created_by_user_id": "creator-private",
    "created_at": "2026-10-29T12:00:00Z",
    "updated_at": "2026-10-29T13:00:00Z",
    "created_date": "2026-10-29",
    "name": "Appointment Safety",
    "description": "private description",
    "content": "private protected policy content",
    "department_id": "department-one",
    "guardrail_ids": ["guardrail-two", "guardrail-one"],
    "active": True,
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_policies_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import PoliciesResource
    from healthcloud.models.ams_admin import Policy

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/policies"):
            return httpx.Response(200, json=[POLICY, POLICY | {"id": "policy-two"}])
        return httpx.Response(200, json=POLICY)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.policies
        assert isinstance(resource, PoliciesResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("assign", "export"))
        _attach(client, handler)

        policies = resource.list()
        policy = resource.get("policy/one")

        assert all(isinstance(item, Policy) for item in policies)
        assert policy.guardrail_ids == ["guardrail-two", "guardrail-one"]
        assert policy.content == "private protected policy content"
        assert policy.active is True
        assert not hasattr(policy, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/policies",
        "https://ams.example.test/api/ams/policies/policy%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_policy_get_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.policies.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [POLICY | {"id": ""}],
        [POLICY | {"tenant_id": " "}],
        [POLICY | {"created_by_user_id": 7}],
        [POLICY | {"name": ""}],
        [POLICY | {"department_id": ""}],
        [POLICY | {"guardrail_ids": "guardrail-one"}],
        [POLICY | {"guardrail_ids": [""]}],
        [POLICY | {"guardrail_ids": [7]}],
        [POLICY | {"active": 1}],
    ],
)
def test_policy_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.policies.list()


@pytest.mark.parametrize(
    "body",
    [
        [],
        "policy",
        POLICY | {"tenant_id": 7},
        POLICY | {"created_at": " "},
        POLICY | {"updated_at": ""},
        POLICY | {"created_date": " "},
        POLICY | {"guardrail_ids": None},
        POLICY | {"active": "true"},
    ],
)
def test_policy_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.policies.get("policy")


# --- Send-once policy writes (#825) ---


def test_policies_create_posts_required_fields_and_decodes_201():
    from healthcloud.models.ams_admin import Policy

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(201, json=POLICY)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        policy = sdk.ams_admin.policies.create(
            name="Appointment Safety",
            department_id="department",
            created_by_user_id="creator-private",
            description="description",
            content="content",
            guardrail_ids=["guardrail-two", "guardrail-one"],
        )

    assert isinstance(policy, Policy)
    assert calls == [
        (
            "POST",
            "/api/ams/policies",
            {
                "name": "Appointment Safety",
                "department_id": "department",
                "created_by_user_id": "creator-private",
                "description": "description",
                "content": "content",
                "guardrail_ids": ["guardrail-two", "guardrail-one"],
            },
        )
    ]


def test_policies_create_omits_unset_optional_fields():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(201, json=POLICY)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.policies.create(name="Ops", department_id="department", created_by_user_id="creator-private")

    assert calls == [{"name": "Ops", "department_id": "department", "created_by_user_id": "creator-private"}]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "department_id": "d", "created_by_user_id": "u"},
        {"name": "n", "department_id": " ", "created_by_user_id": "u"},
        {"name": "n", "department_id": "d", "created_by_user_id": " "},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "description": ""},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "content": " "},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "guardrail_ids": [""]},
        {"name": "n", "department_id": "d", "created_by_user_id": "u", "guardrail_ids": "guardrail"},
    ],
)
def test_policies_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid input reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.policies.create(**kwargs)


def test_policies_update_sends_only_set_fields():
    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=POLICY)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        policy = sdk.ams_admin.policies.update(
            "policy/one", name="Renamed", description=None, content=None, guardrail_ids=[], active=False
        )

    from healthcloud.models.ams_admin import Policy

    assert isinstance(policy, Policy) and policy.id == "policy/one"
    assert calls == [
        (
            "PUT",
            "https://ams.example.test/api/ams/policies/policy%2Fone",
            {"name": "Renamed", "description": None, "content": None, "guardrail_ids": [], "active": False},
        )
    ]


def test_policies_update_requires_at_least_one_field():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"empty update reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.policies.update("policy")


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_policy_write_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        for call in (
            lambda: sdk.ams_admin.policies.update(identifier, name="x"),
            lambda: sdk.ams_admin.policies.delete(identifier),
        ):
            with pytest.raises(ValueError):
                call()


def test_policies_update_refuses_non_boolean_active_before_transport():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid active reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.policies.update("policy", active="yes")


def test_policies_delete_round_trip_and_refuses_unexpected_content():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        return httpx.Response(204)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.policies.delete("policy") is None

    assert calls == [("DELETE", "/api/ams/policies/policy")]

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=POLICY))
        with pytest.raises(ValueError):
            sdk.ams_admin.policies.delete("policy")


def test_policies_write_refuses_non_object_response():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(201, json=[POLICY]))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.policies.create(name="Ops", department_id="d", created_by_user_id="u")
