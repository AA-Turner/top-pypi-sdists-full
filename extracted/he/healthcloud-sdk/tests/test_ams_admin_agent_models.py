"""Offline contracts for the strict AMS agent model-catalog read."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

CATALOG = {"models": ["synthetic-small", "synthetic-large"], "default": "synthetic-small"}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_list_agent_models_is_one_read_only_get_on_the_agents_client():
    """Wrong route, method, auth, or a write route breaks this test."""
    from healthcloud.clients.ams_admin import AmsAdminClient
    from healthcloud.models.ams_admin import AgentModelCatalog

    calls: list[tuple[str, str, str | None, bytes]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), request.headers.get("Authorization"), request.content))
        return httpx.Response(200, json=CATALOG | {"future_field": "ignored"})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        _attach(client, handler)
        catalog = client.list_agent_models()

    assert calls == [
        ("GET", "https://ams.example.test/api/ams/agents/models", "Bearer private-token", b""),
    ]
    assert isinstance(catalog, AgentModelCatalog)
    assert catalog.models == ["synthetic-small", "synthetic-large"]
    assert catalog.default == "synthetic-small"
    # The catalog is a read: no mutating method belongs on this route.
    assert not hasattr(catalog, "create")
    assert not hasattr(catalog, "update")


def test_the_catalog_is_exported_and_strict_about_its_two_fields():
    from healthcloud.models.ams_admin import AgentModelCatalog
    from healthcloud.models.ams_admin import __all__ as exports

    assert "AgentModelCatalog" in exports
    with pytest.raises((TypeError, ValueError)):
        AgentModelCatalog(models=["synthetic-small"], default=1)
    with pytest.raises((TypeError, ValueError)):
        AgentModelCatalog(models="synthetic-small", default="synthetic-small")


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"models": []},
        {"default": "synthetic-small"},
        {"models": "synthetic-small", "default": "synthetic-small"},
        {"models": ["synthetic-small", ""], "default": "synthetic-small"},
        {"models": ["synthetic-small", 7], "default": "synthetic-small"},
        {"models": ["synthetic-small"], "default": ""},
        {"models": ["synthetic-small"], "default": None},
        "not-an-object",
        ["synthetic-small"],
    ],
)
def test_malformed_catalog_answers_are_refused(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.list_agent_models()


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
def test_a_bodyless_2xx_answer_is_none_never_an_invented_catalog(response):
    """The real client, not a fake: a body-less 2xx is ``None``, never a raise.

    The CLI refuses that ``None`` as an unreadable catalog; raising here instead
    would surface it as the same refusal, but returning a default-constructed
    catalog would invent model IDs the server never sent.
    """
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: response)
        assert sdk.ams_admin.list_agent_models() is None


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422, 500])
def test_catalog_route_failures_stay_http_errors(status):
    from healthcloud.errors import HealthCloudHTTPError

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(status, json={"error": "synthetic"}))
        with pytest.raises(HealthCloudHTTPError) as raised:
            sdk.ams_admin.list_agent_models()
    assert raised.value.status_code == status
