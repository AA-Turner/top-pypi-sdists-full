"""Class connect creates fresh clients; instance operations adopt reported tokens."""

import json
from http import HTTPStatus
from types import SimpleNamespace

import httpx
import pytest
from packaging.version import Version

from novita_sandbox.core import AsyncSandbox, Sandbox
from novita_sandbox.core.api.client.models import Sandbox as ClientSandbox
from novita_sandbox.core.connection_config import ConnectionConfig
from novita_sandbox.core.sandbox_async import sandbox_api as async_api
from novita_sandbox.core.sandbox_sync import sandbox_api as sync_api


def _make(asynchronous):
    config = ConnectionConfig(
        api_key="k",
        domain="us-phx-1.sandbox.novita.ai",
        extra_sandbox_headers={"X-Access-Token": "old-envd-token"},
    )
    cls = AsyncSandbox if asynchronous else Sandbox
    return cls(
        sandbox_id="sandbox-id",
        sandbox_domain=None,
        envd_version=Version("0.5.7"),
        envd_access_token="old-envd-token",
        traffic_access_token="t1",
        connection_config=config,
    )


def _rpc_headers(sandbox):
    # The RPC clients were built from connection_config.sandbox_headers; find
    # the header dict wherever the generated client keeps it.
    def find(obj, depth=0):
        for value in vars(obj).values():
            if isinstance(value, dict) and "X-Access-Token" in value:
                return value
            if depth < 2 and hasattr(value, "__dict__"):
                found = find(value, depth + 1)
                if found is not None:
                    return found
        return None

    headers = find(sandbox._filesystem._rpc)
    assert headers is not None, "RPC client header dict not found"
    return headers


def _connect_response(sandbox_id):
    return ClientSandbox.from_dict(
        {
            "clientID": "",
            "envdVersion": "0.5.7",
            "sandboxID": sandbox_id,
            "templateID": "t",
            "envdAccessToken": "rotated-envd-token",
            "trafficAccessToken": "t2",
        }
    )


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_class_connect_creates_fresh_authenticated_clients(
    monkeypatch, asynchronous
):
    module = async_api if asynchronous else sync_api
    monkeypatch.setattr(
        module, "get_api_client", lambda config, **kw: SimpleNamespace()
    )
    if asynchronous:

        async def fake(sandbox_id, client, body):
            return SimpleNamespace(
                status_code=HTTPStatus.OK, parsed=_connect_response(sandbox_id)
            )

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "asyncio_detailed", fake
        )
        sandbox = await AsyncSandbox.connect("sandbox-id", api_key="k")
    else:

        def fake(sandbox_id, client, body):
            return SimpleNamespace(
                status_code=HTTPStatus.OK, parsed=_connect_response(sandbox_id)
            )

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "sync_detailed", fake
        )
        sandbox = Sandbox.connect("sandbox-id", api_key="k")

    assert sandbox._envd_access_token == "rotated-envd-token"
    assert _rpc_headers(sandbox)["X-Access-Token"] == "rotated-envd-token"
    assert sandbox._envd_api.headers["X-Access-Token"] == "rotated-envd-token"


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_instance_connect_adopts_envd_authentication(
    monkeypatch, asynchronous
):
    sandbox = _make(asynchronous)
    assert _rpc_headers(sandbox)["X-Access-Token"] == "old-envd-token"
    module = async_api if asynchronous else sync_api
    monkeypatch.setattr(
        module, "get_api_client", lambda config, **kw: SimpleNamespace()
    )
    if asynchronous:

        async def fake(sandbox_id, client, body):
            return SimpleNamespace(
                status_code=HTTPStatus.OK, parsed=_connect_response(sandbox_id)
            )

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "asyncio_detailed", fake
        )
        await sandbox.connect()
    else:

        def fake(sandbox_id, client, body):
            return SimpleNamespace(
                status_code=HTTPStatus.OK, parsed=_connect_response(sandbox_id)
            )

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "sync_detailed", fake
        )
        sandbox.connect()

    assert sandbox._envd_access_token == "rotated-envd-token"
    assert sandbox.traffic_access_token == "t2"
    assert _rpc_headers(sandbox)["X-Access-Token"] == "rotated-envd-token"
    assert (
        sandbox.connection_config.sandbox_headers["X-Access-Token"]
        == "rotated-envd-token"
    )
    assert sandbox._envd_api.headers["X-Access-Token"] == "rotated-envd-token"


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    "body",
    [
        {"trafficAccessToken": "t2", "envdAccessToken": "rotated-envd-token"},
        {"trafficAccessToken": "t2", "envdAccessToken": ""},
        {"trafficAccessToken": "t2", "envdAccessToken": None},
        {"trafficAccessToken": "t2"},
        None,
    ],
)
async def test_instance_reset_adopts_envd_authentication(
    monkeypatch, asynchronous, body
):
    sandbox = _make(asynchronous)
    module = async_api if asynchronous else sync_api
    content = json.dumps(body).encode() if body is not None else b""

    class Http:
        def post(self, path, json, timeout=None):
            return httpx.Response(
                200,
                content=content,
                headers={"Content-Type": "application/json"} if body else {},
            )

        async def apost(self, path, json, timeout=None):
            return self.post(path, json)

    http = Http()
    if asynchronous:
        monkeypatch.setattr(
            module,
            "get_api_client",
            lambda config, **kw: SimpleNamespace(
                get_async_httpx_client=lambda: SimpleNamespace(post=http.apost)
            ),
        )
        assert await sandbox.reset() is True
    else:
        monkeypatch.setattr(
            module,
            "get_api_client",
            lambda config, **kw: SimpleNamespace(get_httpx_client=lambda: http),
        )
        assert sandbox.reset() is True

    # A reported token is adopted; an empty, null or absent one keeps the current.
    reported = (body or {}).get("envdAccessToken")
    expected = reported if reported else "old-envd-token"
    assert sandbox._envd_access_token == expected
    assert _rpc_headers(sandbox)["X-Access-Token"] == expected
    assert sandbox._envd_api.headers["X-Access-Token"] == expected
    assert sandbox.traffic_access_token == ("t2" if body else "t1")


def test_reset_with_token_wrapper_keeps_two_tuple_contract(monkeypatch):
    class Http:
        def post(self, path, json, timeout=None):
            return httpx.Response(
                200, json={"trafficAccessToken": "t", "envdAccessToken": "e"}
            )

    monkeypatch.setattr(
        sync_api,
        "get_api_client",
        lambda config, **kw: SimpleNamespace(get_httpx_client=lambda: Http()),
    )
    assert sync_api.SandboxApi._cls_reset_with_token("sandbox-id", api_key="k") == (
        True,
        "t",
    )


def _make_open(asynchronous):
    """A sandbox created while envd access and public traffic were both open."""
    config = ConnectionConfig(api_key="k", domain="us-phx-1.sandbox.novita.ai")
    cls = AsyncSandbox if asynchronous else Sandbox
    return cls(
        sandbox_id="sandbox-id",
        sandbox_domain=None,
        envd_version=Version("0.5.7"),
        envd_access_token=None,
        traffic_access_token=None,
        connection_config=config,
    )


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_resume_turns_security_on_for_an_open_sandbox(monkeypatch, asynchronous):
    """The backend may secure a sandbox that was created without it."""
    sandbox = _make_open(asynchronous)
    assert sandbox._envd_access_token is None
    assert sandbox.traffic_access_token is None

    module = async_api if asynchronous else sync_api
    parsed = ClientSandbox(
        sandbox_id="sandbox-id",
        template_id="base",
        client_id="client-id",
        envd_version="0.5.7",
    )
    parsed.envd_access_token = "forced-envd-token"
    parsed.traffic_access_token = "forced-traffic-token"

    if asynchronous:

        async def fake(sandbox_id, client, body):
            return SimpleNamespace(status_code=HTTPStatus.OK, parsed=parsed)

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "asyncio_detailed", fake
        )
        await sandbox.connect()
    else:

        def fake(sandbox_id, client, body):
            return SimpleNamespace(status_code=HTTPStatus.OK, parsed=parsed)

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "sync_detailed", fake
        )
        sandbox.connect()

    assert sandbox._envd_access_token == "forced-envd-token"
    assert sandbox.traffic_access_token == "forced-traffic-token"
    assert _rpc_headers(sandbox)["X-Access-Token"] == "forced-envd-token"
    assert sandbox._envd_api.headers["X-Access-Token"] == "forced-envd-token"


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_connect_without_reported_tokens_keeps_the_current_ones(
    monkeypatch, asynchronous
):
    """A response that omits a token is not a report that there is none."""
    sandbox = _make(asynchronous)
    module = async_api if asynchronous else sync_api
    parsed = ClientSandbox(
        sandbox_id="sandbox-id",
        template_id="base",
        client_id="client-id",
        envd_version="0.5.7",
    )

    if asynchronous:

        async def fake(sandbox_id, client, body):
            return SimpleNamespace(status_code=HTTPStatus.OK, parsed=parsed)

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "asyncio_detailed", fake
        )
        await sandbox.connect()
    else:

        def fake(sandbox_id, client, body):
            return SimpleNamespace(status_code=HTTPStatus.OK, parsed=parsed)

        monkeypatch.setattr(
            module.post_sandboxes_sandbox_id_connect, "sync_detailed", fake
        )
        sandbox.connect()

    assert sandbox._envd_access_token == "old-envd-token"
    assert sandbox.traffic_access_token == "t1"
    assert _rpc_headers(sandbox)["X-Access-Token"] == "old-envd-token"
