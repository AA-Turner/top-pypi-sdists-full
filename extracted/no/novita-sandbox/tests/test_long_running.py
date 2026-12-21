import json

import httpx
import pytest
import pytest_asyncio

from novita_sandbox.core import AsyncSandbox, Sandbox
from novita_sandbox.core.api.client.client import AuthenticatedClient
from novita_sandbox.core.sandbox_async import sandbox_api as async_api
from novita_sandbox.core.sandbox_sync import sandbox_api as sync_api


@pytest_asyncio.fixture
async def create_requests(monkeypatch):
    requests = []

    def handle(request):
        assert request.method == "POST"
        assert request.url.path == "/sandboxes"
        requests.append(json.loads(request.content))
        return httpx.Response(
            201,
            json={
                "sandboxID": "sandbox-id",
                "envdVersion": "0.5.7",
                "templateID": "base",
                "clientID": "client-id",
            },
        )

    transport = httpx.MockTransport(handle)
    sync_client = httpx.Client(base_url="https://test.invalid", transport=transport)
    async_client = httpx.AsyncClient(base_url="https://test.invalid", transport=transport)
    client = AuthenticatedClient(base_url="https://test.invalid", token="test-key")
    client.set_httpx_client(sync_client)
    client.set_async_httpx_client(async_client)
    monkeypatch.setattr(sync_api, "get_api_client", lambda _: client)
    monkeypatch.setattr(async_api, "get_api_client", lambda _: client)
    yield requests
    sync_client.close()
    await async_client.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_create_defaults_to_long_running(create_requests, domain, asynchronous):
    kwargs = dict(api_key="test-key", debug=False, domain=domain)
    if asynchronous:
        await AsyncSandbox.create("base", **kwargs)
    else:
        Sandbox.create("base", **kwargs)
    body = create_requests[0]
    assert "timeout" not in body
    if domain == "sandbox.novita.ai":
        assert body["metadata"]["long_running"] == "true"
    else:
        assert body["longRunning"] is True
        assert body["autoPause"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_metadata_marker_maps_to_lifecycle(create_requests, domain, asynchronous):
    metadata = {"long_running": "true", "idle_timeout": "60", "purpose": "worker"}
    kwargs = dict(api_key="test-key", debug=False, domain=domain, metadata=metadata, timeout=90)
    if asynchronous:
        await AsyncSandbox.create("base", **kwargs)
    else:
        Sandbox.create("base", **kwargs)
    body = create_requests[0]
    assert "timeout" not in body
    assert body["autoPause"] is True
    if domain == "sandbox.novita.ai":
        assert body["metadata"] == {**metadata, "auto_resume": "true"}
    else:
        assert body["metadata"] == {"purpose": "worker"}
        assert body["longRunning"] is True
        assert body["idleTimeout"] == 60
        assert body["autoResume"] == {"enabled": True}


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_explicit_legacy_timeout_maps_to_backend(create_requests, domain, asynchronous):
    kwargs = dict(api_key="test-key", debug=False, domain=domain, timeout=90)
    if asynchronous:
        await AsyncSandbox.create("base", **kwargs)
    else:
        Sandbox.create("base", **kwargs)
    body = create_requests[0]
    if domain == "sandbox.novita.ai":
        assert body["timeout"] == 90
    else:
        assert body["timeout"] == 90
        assert body["longRunning"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_legacy_auto_pause_preserves_explicit_timeout(create_requests, domain, asynchronous):
    kwargs = dict(api_key="test-key", debug=False, domain=domain, timeout=90, auto_pause=True)
    if asynchronous:
        await AsyncSandbox.create("base", **kwargs)
    else:
        Sandbox.create("base", **kwargs)
    body = create_requests[0]
    if domain == "sandbox.novita.ai":
        assert body["timeout"] == 90
        assert body["autoPause"] is True
    else:
        assert body["timeout"] == 90
        assert body["autoPause"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"])
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_new_idle_and_auto_resume_fields_map_to_compatibility_domain(create_requests, domain, asynchronous):
    kwargs = dict(
        api_key="test-key", debug=False, domain=domain,
        lifecycle={"long_running": True, "idle_timeout": 60, "on_timeout": "pause", "auto_resume": True},
    )
    if asynchronous:
        await AsyncSandbox.create("base", **kwargs)
    else:
        Sandbox.create("base", **kwargs)
    body = create_requests[0]
    if domain == "sandbox.novita.ai":
        assert body["metadata"]["idle_timeout"] == "60"
        assert body["metadata"]["auto_resume"] == "true"
        assert body["autoPause"] is True
    else:
        assert body["idleTimeout"] == 60
        assert body["autoResume"]["enabled"] is True
