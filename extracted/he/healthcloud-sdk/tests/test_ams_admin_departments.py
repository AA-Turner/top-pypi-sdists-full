"""Offline contracts for typed AMS department reads."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudNetworkError
from healthcloud.models.ams_admin import Department

DEPARTMENT = {
    "id": "department/one",
    "tenant_id": "tenant",
    "created_by_user_id": "creator-private",
    "created_at": "2026-10-29T12:00:00Z",
    "updated_at": "2026-10-29T13:00:00Z",
    "created_date": "2026-10-29",
    "name": "Clinical Operations",
    "description": "private description",
    "active": True,
    "parent_department_id": None,
    "key": "clinical-operations",
    "evaluation": {"required_eval_suite_ids": ["suite-one", "suite-two"]},
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_departments_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong URLs, auth, decoding, or an independent resource lifecycle break this test."""
    from healthcloud.clients.ams_admin_resources import DepartmentsResource
    from healthcloud.models.ams_admin import Department, DepartmentEvaluation

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/departments"):
            return httpx.Response(200, json=[DEPARTMENT, DEPARTMENT | {"id": "department-two"}])
        return httpx.Response(200, json=DEPARTMENT)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.departments
        assert isinstance(resource, DepartmentsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        _attach(client, handler)

        departments = resource.list()
        department = resource.get("department/one")

        assert all(isinstance(item, Department) for item in departments)
        assert isinstance(department.evaluation, DepartmentEvaluation)
        assert department.evaluation.required_eval_suite_ids == ["suite-one", "suite-two"]
        assert department.created_by_user_id == "creator-private"
        assert department.model_dump()["name"] == "Clinical Operations"
        assert not hasattr(department, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/departments",
        "https://ams.example.test/api/ams/departments/department%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_department_get_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.departments.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [DEPARTMENT | {"evaluation": None}],
        [DEPARTMENT | {"evaluation": {}}],
        [DEPARTMENT | {"evaluation": {"required_eval_suite_ids": "suite"}}],
        [DEPARTMENT | {"evaluation": {"required_eval_suite_ids": [""]}}],
        [DEPARTMENT | {"id": ""}],
        [DEPARTMENT | {"active": "yes"}],
    ],
)
def test_department_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.departments.list()


@pytest.mark.parametrize("body", [[], None, "department", DEPARTMENT | {"tenant_id": 7}])
def test_department_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.departments.get("department")


# --- Send-once write contracts (#815) ---


def test_departments_create_posts_required_fields_and_decodes_201():
    from healthcloud.models.ams_admin import Department

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(201, json=DEPARTMENT)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        department = sdk.ams_admin.departments.create(
            name="Clinical Operations",
            created_by_user_id="creator-private",
            description="description",
            parent_department_id="department/parent",
            key="clinical",
            required_eval_suite_ids=["suite-one"],
        )

    assert isinstance(department, Department)
    assert calls == [
        (
            "POST",
            "/api/ams/departments",
            {
                "name": "Clinical Operations",
                "created_by_user_id": "creator-private",
                "description": "description",
                "parent_department_id": "department/parent",
                "key": "clinical",
                "evaluation": {"required_eval_suite_ids": ["suite-one"]},
            },
        )
    ]


def test_departments_create_omits_unset_optional_fields():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(201, json=DEPARTMENT)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.departments.create(name="Ops", created_by_user_id="creator-private")

    assert calls == [{"name": "Ops", "created_by_user_id": "creator-private"}]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "created_by_user_id": "u"},
        {"name": "n", "created_by_user_id": "  "},
        {"name": "n", "created_by_user_id": "u", "description": ""},
        {"name": "n", "created_by_user_id": "u", "required_eval_suite_ids": [""]},
        {"name": "n", "created_by_user_id": "u", "required_eval_suite_ids": "suite"},
    ],
)
def test_departments_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid input reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.departments.create(**kwargs)


def test_departments_update_sends_only_set_fields():

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=DEPARTMENT)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        department = sdk.ams_admin.departments.update(
            "department/one", name="Renamed", description=None, required_eval_suite_ids=["suite-one", "suite-two"]
        )

    assert isinstance(department, Department) and department.id == "department/one"
    assert calls == [
        (
            "PUT",
            "https://ams.example.test/api/ams/departments/department%2Fone",
            {
                "name": "Renamed",
                "description": None,
                "evaluation": {"required_eval_suite_ids": ["suite-one", "suite-two"]},
            },
        )
    ]


def test_departments_update_requires_at_least_one_field():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"empty update reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.departments.update("department")


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_department_write_refuses_unsafe_ids_before_transport(identifier: str):

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        for call in (
            lambda: sdk.ams_admin.departments.update(identifier, name="x"),
            lambda: sdk.ams_admin.departments.activate(identifier),
            lambda: sdk.ams_admin.departments.deactivate(identifier),
            lambda: sdk.ams_admin.departments.delete(identifier),
        ):
            with pytest.raises(ValueError):
                call()


@pytest.mark.parametrize("method,verb", [("activate", "POST"), ("deactivate", "POST"), ("delete", "DELETE")])
def test_departments_lifecycle_and_delete_round_trip(method, verb):
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if verb == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json=DEPARTMENT)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        if method == "delete":
            assert sdk.ams_admin.departments.delete("department") is None
        else:
            department = getattr(sdk.ams_admin.departments, method)("department")
            assert isinstance(department, Department)

    assert calls == [(verb, f"/api/ams/departments/department/{'' if method == 'delete' else method}".rstrip("/"))]


def test_departments_delete_refuses_unexpected_content():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=DEPARTMENT))
        with pytest.raises(ValueError):
            sdk.ams_admin.departments.delete("department")


def test_departments_write_refuses_non_object_response():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(201, json=[DEPARTMENT]))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.departments.create(name="Ops", created_by_user_id="u")


def test_departments_write_transport_failure_is_a_network_error_not_a_retry():
    """A transport-level failure (e.g. timeout) must surface as HealthCloudNetworkError."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection lost mid-write")

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        for call in (
            lambda: sdk.ams_admin.departments.create(name="Ops", created_by_user_id="u"),
            lambda: sdk.ams_admin.departments.update("department", name="x"),
            lambda: sdk.ams_admin.departments.activate("department"),
            lambda: sdk.ams_admin.departments.deactivate("department"),
            lambda: sdk.ams_admin.departments.delete("department"),
        ):
            with pytest.raises(HealthCloudNetworkError):
                call()
