"""Offline contracts for strict AMS health-service catalog reads."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud import HCSDK

HEALTH_SERVICE = {
    "id": "service/one",
    "tenant_id": "tenant",
    "created_by_user_id": "admin",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-02T00:00:00Z",
    "created_date": "2026-01-01",
    "name": "Annual Physical",
    "description": "private health-service description",
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_health_services_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import HealthServicesResource
    from healthcloud.models.ams_admin import HealthService

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/health-services"):
            return httpx.Response(200, json=[HEALTH_SERVICE])
        return httpx.Response(200, json=HEALTH_SERVICE)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.health_services
        assert isinstance(resource, HealthServicesResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("assign", "execute"))
        _attach(client, handler)

        health_services = resource.list()
        health_service = resource.get("service/one")

        assert all(isinstance(item, HealthService) for item in health_services)
        assert health_service.description == "private health-service description"
        assert not hasattr(health_service, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/health-services",
        "https://ams.example.test/api/ams/health-services/service%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"service"])
def test_health_service_get_refuses_unsafe_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.health_services.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [HEALTH_SERVICE | {"id": ""}],
        [HEALTH_SERVICE | {"id": "   "}],
        [HEALTH_SERVICE | {"id": "."}],
        [HEALTH_SERVICE | {"id": ".."}],
        [HEALTH_SERVICE | {"id": 7}],
        [HEALTH_SERVICE | {"name": None}],
        [HEALTH_SERVICE | {"tenant_id": ""}],
        [HEALTH_SERVICE | {"created_at": None}],
    ],
)
def test_health_service_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.health_services.list()


@pytest.mark.parametrize("body", [[], "service", HEALTH_SERVICE | {"description": 7}])
def test_health_service_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.health_services.get("service")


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
def test_health_service_get_returns_none_for_a_bodyless_2xx_answer(response):
    """The real resource, not a fake: a body-less 2xx is ``None``, never a raise.

    The CLI classifies that ``None`` as ``not_found``; raising here would make the
    caller report a validation failure for a missing record instead.
    """
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        assert sdk.ams_admin.health_services.get("service") is None


def _write_handler(calls, *, status=200, body=None):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(
            {
                "method": request.method,
                "url": str(request.url),
                "body": json.loads(request.content) if request.content else None,
            }
        )
        if body is not None:
            return httpx.Response(status, json=body)
        return httpx.Response(status)

    return handler


def test_health_service_resource_creates_updates_and_deletes_once_with_the_contract_fields():
    """Every write body and route is pinned: extra fields, retries, or replays break this test."""
    calls: list[dict] = []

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
        return httpx.Response(201 if request.method == "POST" else 200, json=HEALTH_SERVICE)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.health_services
        _attach(client, handler)

        created = resource.create(name="Annual Physical", created_by_user_id="admin")
        assert created.id == "service/one"
        assert created.description == "private health-service description"

        updated = resource.update("service/one", name="Renamed", description=None)
        assert updated.id == "service/one"

        assert resource.delete("service/one") is None

    assert calls == [
        {
            "method": "POST",
            "url": "https://ams.example.test/api/ams/health-services",
            "body": {"name": "Annual Physical", "created_by_user_id": "admin"},
        },
        {
            "method": "PUT",
            "url": "https://ams.example.test/api/ams/health-services/service%2Fone",
            "body": {"name": "Renamed", "description": None},
        },
        {
            "method": "DELETE",
            "url": "https://ams.example.test/api/ams/health-services/service%2Fone",
            "body": None,
        },
    ]


def test_health_service_create_sends_an_optional_description_and_never_a_tenant_id():
    calls: list[dict] = []
    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        _attach(client, _write_handler(calls, status=201, body=HEALTH_SERVICE))
        client.health_services.create(
            name="Annual Physical",
            created_by_user_id="admin",
            description="walk-in only",
        )
    assert calls[0]["body"] == {
        "name": "Annual Physical",
        "created_by_user_id": "admin",
        "description": "walk-in only",
    }
    assert "tenant_id" not in calls[0]["body"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "created_by_user_id": "admin"},
        {"name": "   ", "created_by_user_id": "admin"},
        {"name": "Annual Physical", "created_by_user_id": ""},
        {"name": "Annual Physical", "created_by_user_id": "  "},
        {"name": "Annual Physical", "created_by_user_id": "admin", "description": "   "},
        {"name": 7, "created_by_user_id": "admin"},
    ],
)
def test_health_service_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid create reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.health_services.create(**kwargs)


def test_health_service_update_refuses_an_empty_or_unsafe_write_before_transport():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid update reached transport: {request.url}"))
        with pytest.raises(ValueError, match="at least one field"):
            sdk.ams_admin.health_services.update("service")
        with pytest.raises(ValueError):
            sdk.ams_admin.health_services.update("service", name="   ")
        with pytest.raises(ValueError):
            sdk.ams_admin.health_services.update("..", name="Renamed")


@pytest.mark.parametrize(
    "response",
    [httpx.Response(200), httpx.Response(200, json={"unexpected": "shape"}), httpx.Response(201, json=[])],
    ids=["no-body", "not-a-health-service", "list-body"],
)
def test_health_service_writes_refuse_an_unreadable_readback(response):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        with pytest.raises(ValueError):
            sdk.ams_admin.health_services.create(name="Annual Physical", created_by_user_id="admin")
        with pytest.raises(ValueError):
            sdk.ams_admin.health_services.update("service", name="Renamed")


def test_health_service_delete_refuses_a_response_body():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=HEALTH_SERVICE))
        with pytest.raises(ValueError, match="no response content"):
            sdk.ams_admin.health_services.delete("service")
