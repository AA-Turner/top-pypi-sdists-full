"""Security options must reflect caller intent at the HTTP boundary."""

import copy
import json

import httpx
import pytest

from novita_sandbox.core import AsyncSandbox, Sandbox
from novita_sandbox.core.api.client.client import AuthenticatedClient
from novita_sandbox.core.sandbox_async import sandbox_api as async_api
from novita_sandbox.core.sandbox_sync import sandbox_api as sync_api


@pytest.mark.parametrize("operation", ["create", "connect", "reset"])
@pytest.mark.parametrize(
    "network, expected",
    [
        (None, None),
        ({}, {}),
        ({"deny_out": ["0.0.0.0/0"]}, {"denyOut": ["0.0.0.0/0"]}),
        ({"allow_public_traffic": False}, {"allowPublicTraffic": False}),
        ({"allow_public_traffic": True}, {"allowPublicTraffic": True}),
    ],
)
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_network_only_sends_explicit_security_options(
    monkeypatch, operation, network, expected, asynchronous
):
    requests = []
    original = copy.deepcopy(network)

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            201 if operation == "create" else 200,
            json={
                "sandboxID": "sandbox-id",
                "clientID": "client-id",
                "templateID": "base",
                "envdVersion": "0.5.7",
                "envdAccessToken": "envd-token",
                "trafficAccessToken": "traffic-token",
            },
        )

    transport = httpx.MockTransport(respond)
    client = AuthenticatedClient(base_url="https://test.invalid", token="test-key")
    with httpx.Client(transport=transport, base_url="https://test.invalid") as http:
        async with httpx.AsyncClient(
            transport=transport, base_url="https://test.invalid"
        ) as async_http:
            client.set_httpx_client(http)
            client.set_async_httpx_client(async_http)
            module = async_api if asynchronous else sync_api
            monkeypatch.setattr(module, "get_api_client", lambda *a, **kw: client)
            cls = AsyncSandbox if asynchronous else Sandbox
            opts = dict(
                api_key="test-key", domain="us-phx-1.sandbox.novita.ai", network=network
            )
            result = (
                cls.create("base", **opts)
                if operation == "create"
                else getattr(cls, operation)("sandbox-id", **opts)
            )
            if asynchronous:
                await result
    body = requests[0]
    if operation == "create":
        assert body["secure"] is True
    else:
        assert "secure" not in body
    assert "allowPublicTraffic" not in body
    assert body.get("network", {}) == (expected or {})
    assert network == original


@pytest.mark.parametrize(
    "domain",
    ["us-phx-1.sandbox.novita.ai", "sandbox.novita.ai"],
)
@pytest.mark.parametrize("secure, expected_secure", [(None, True), (True, True), (False, False)])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_create_defaults_secure_true_and_forwards_explicit_false(
    monkeypatch, domain, secure, expected_secure, asynchronous
):
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            201,
            json={
                "sandboxID": "sandbox-id",
                "clientID": "client-id",
                "templateID": "base",
                "envdVersion": "0.5.7",
                "envdAccessToken": "envd-token",
                "trafficAccessToken": "traffic-token",
            },
        )

    transport = httpx.MockTransport(respond)
    client = AuthenticatedClient(base_url="https://test.invalid", token="test-key")
    with httpx.Client(transport=transport, base_url="https://test.invalid") as http:
        async with httpx.AsyncClient(
            transport=transport, base_url="https://test.invalid"
        ) as async_http:
            client.set_httpx_client(http)
            client.set_async_httpx_client(async_http)
            module = async_api if asynchronous else sync_api
            monkeypatch.setattr(module, "get_api_client", lambda *a, **kw: client)
            cls = AsyncSandbox if asynchronous else Sandbox
            opts = dict(api_key="test-key", domain=domain)
            if secure is not None:
                opts["secure"] = secure
            result = cls.create("base", **opts)
            if asynchronous:
                await result

    assert requests[0]["secure"] is expected_secure


@pytest.mark.parametrize("operation", ["connect", "reset"])
@pytest.mark.parametrize(
    "domain",
    ["us-phx-1.sandbox.novita.ai", "sandbox.novita.ai"],
)
@pytest.mark.parametrize("secure", [None, True, False])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_connect_and_reset_forward_explicit_secure_only(
    monkeypatch, operation, domain, secure, asynchronous
):
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "sandboxID": "sandbox-id",
                "clientID": "client-id",
                "templateID": "base",
                "envdVersion": "0.5.7",
                "envdAccessToken": "envd-token",
                "trafficAccessToken": "traffic-token",
            },
        )

    transport = httpx.MockTransport(respond)
    client = AuthenticatedClient(base_url="https://test.invalid", token="test-key")
    with httpx.Client(transport=transport, base_url="https://test.invalid") as http:
        async with httpx.AsyncClient(
            transport=transport, base_url="https://test.invalid"
        ) as async_http:
            client.set_httpx_client(http)
            client.set_async_httpx_client(async_http)
            module = async_api if asynchronous else sync_api
            monkeypatch.setattr(module, "get_api_client", lambda *a, **kw: client)
            cls = AsyncSandbox if asynchronous else Sandbox
            opts = dict(api_key="test-key", domain=domain)
            if secure is not None:
                opts["secure"] = secure
            result = getattr(cls, operation)("sandbox-id", **opts)
            if asynchronous:
                await result

    body = requests[0]
    if secure is None:
        assert "secure" not in body
    else:
        assert body["secure"] is secure
