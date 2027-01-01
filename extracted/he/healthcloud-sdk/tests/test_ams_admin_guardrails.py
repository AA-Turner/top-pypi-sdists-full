"""Offline contracts for strict AMS guardrail catalog reads."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud import HCSDK

GUARDRAIL = {
    "id": "guardrail/one",
    "tenant_id": "tenant",
    "created_by_user_id": "creator-private",
    "created_at": "2026-10-29T12:00:00Z",
    "updated_at": "2026-10-29T13:00:00Z",
    "created_date": "2026-10-29",
    "name": "Appointment Safety",
    "description": "private description",
    "rules": {"blocked_topics": ["private-topic"], "max_tokens": 250},
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_guardrails_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import GuardrailsResource
    from healthcloud.models.ams_admin import Guardrail

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/guardrails"):
            return httpx.Response(200, json=[GUARDRAIL, GUARDRAIL | {"id": "guardrail-two"}])
        return httpx.Response(200, json=GUARDRAIL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.guardrails
        assert isinstance(resource, GuardrailsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("assign", "export", "activate", "deactivate"))
        _attach(client, handler)

        guardrails = resource.list()
        guardrail = resource.get("guardrail/one")

        assert all(isinstance(item, Guardrail) for item in guardrails)
        assert guardrail.rules == {"blocked_topics": ["private-topic"], "max_tokens": 250}
        assert not hasattr(guardrail, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/guardrails",
        "https://ams.example.test/api/ams/guardrails/guardrail%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_guardrail_get_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.guardrails.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [GUARDRAIL | {"id": ""}],
        [GUARDRAIL | {"tenant_id": " "}],
        [GUARDRAIL | {"created_by_user_id": 7}],
        [GUARDRAIL | {"name": ""}],
        [GUARDRAIL | {"rules": None}],
        [GUARDRAIL | {"rules": []}],
        [GUARDRAIL | {"rules": "private-rule"}],
    ],
)
def test_guardrail_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.guardrails.list()


@pytest.mark.parametrize(
    "body",
    [
        [],
        "guardrail",
        GUARDRAIL | {"tenant_id": 7},
        GUARDRAIL | {"created_at": " "},
        GUARDRAIL | {"updated_at": ""},
        GUARDRAIL | {"created_date": " "},
        GUARDRAIL | {"rules": None},
    ],
)
def test_guardrail_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.guardrails.get("guardrail")


def test_guardrail_model_refuses_non_string_rule_keys_before_coercion():
    from healthcloud.models.ams_admin import Guardrail

    with pytest.raises(ValueError):
        Guardrail.model_validate(GUARDRAIL | {"rules": {7: "private-rule"}})


def test_guardrails_create_posts_required_fields_and_decodes_201():
    from healthcloud.models.ams_admin import Guardrail

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(201, json=GUARDRAIL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        guardrail = sdk.ams_admin.guardrails.create(
            name="Appointment Safety",
            created_by_user_id="creator-private",
            description="description",
            rules={"blocked_topics": ["private-topic"]},
        )

    assert isinstance(guardrail, Guardrail)
    assert calls == [
        (
            "POST",
            "/api/ams/guardrails",
            {
                "name": "Appointment Safety",
                "created_by_user_id": "creator-private",
                "description": "description",
                "rules": {"blocked_topics": ["private-topic"]},
            },
        )
    ]


def test_guardrails_create_omits_unset_optional_fields():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(201, json=GUARDRAIL)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.guardrails.create(name="Ops", created_by_user_id="creator-private")

    assert calls == [{"name": "Ops", "created_by_user_id": "creator-private"}]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "created_by_user_id": "u"},
        {"name": "n", "created_by_user_id": " "},
        {"name": "n", "created_by_user_id": "u", "description": ""},
        {"name": "n", "created_by_user_id": "u", "rules": [("k", "v")]},
        {"name": "n", "created_by_user_id": "u", "rules": "private-rule"},
        {"name": "n", "created_by_user_id": "u", "rules": {7: "private-rule"}},
    ],
)
def test_guardrails_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid input reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.guardrails.create(**kwargs)


def test_guardrails_update_sends_only_set_fields():
    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=GUARDRAIL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        guardrail = sdk.ams_admin.guardrails.update(
            "guardrail/one", name="Renamed", description=None, rules={"max_tokens": 10}
        )

    from healthcloud.models.ams_admin import Guardrail

    assert isinstance(guardrail, Guardrail) and guardrail.id == "guardrail/one"
    assert calls == [
        (
            "PUT",
            "https://ams.example.test/api/ams/guardrails/guardrail%2Fone",
            {"name": "Renamed", "description": None, "rules": {"max_tokens": 10}},
        )
    ]


def test_guardrails_update_requires_at_least_one_field():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"empty update reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.guardrails.update("guardrail")


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_guardrail_write_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        for call in (
            lambda: sdk.ams_admin.guardrails.update(identifier, name="x"),
            lambda: sdk.ams_admin.guardrails.delete(identifier),
        ):
            with pytest.raises(ValueError):
                call()


def test_guardrails_delete_round_trip_and_refuses_unexpected_content():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        return httpx.Response(204)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.guardrails.delete("guardrail") is None

    assert calls == [("DELETE", "/api/ams/guardrails/guardrail")]

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=GUARDRAIL))
        with pytest.raises(ValueError):
            sdk.ams_admin.guardrails.delete("guardrail")


def test_guardrails_write_refuses_non_object_response():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(201, json=[GUARDRAIL]))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.guardrails.create(name="Ops", created_by_user_id="creator-private")
