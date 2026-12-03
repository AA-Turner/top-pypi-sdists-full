"""Nonempty envd credentials reach existing HTTP/RPC clients and URL signing."""
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import httpcore
import httpx
import pytest
import pytest_asyncio
from packaging.version import Version

from novita_sandbox.core import AsyncSandbox, Sandbox
from novita_sandbox.core.connection_config import ConnectionConfig
from novita_sandbox.core.sandbox_async import (
    main as async_main,
    sandbox_api as async_api,
)
from novita_sandbox.core.sandbox_sync import main as sync_main, sandbox_api as sync_api

SIGNATURES = {
    "old-envd-token": (
        "v1_tOW25oTiSUctS/ZDMYJQ4D0/P1yEhDqnZY1xFpuIE7M",
        "v1_ZQ2F8xtjtclinpcyGrppQTOPNr8gNgPW4bcC1VwkNpI",
    ),
    "rotated-envd-token": (
        "v1_TKHQxZGDZl1X3VUJKxsrSWNgq0xyrK0hbNeysxgCjN4",
        "v1_nYmuNbhF42X36TwFJ9RTFR7+ZyC7NXawfDE4kkGpSKk",
    ),
}


@pytest_asyncio.fixture
async def offline_backend(monkeypatch, asynchronous):
    seen = []
    response_body = {}

    def handle_http(request):
        seen.append(("http", request.headers.get("X-Access-Token", "")))
        return httpx.Response(200, text="content")

    def handle_rpc(method, url, headers, **kwargs):
        assert method == "POST"
        assert url.endswith("/filesystem.Filesystem/ListDir")
        seen.append(("rpc", headers.get("X-Access-Token", "")))
        response = httpcore.Response(200, content=b'{"entries":[]}')
        response.read()
        return response

    async def handle_async_rpc(**kwargs):
        return handle_rpc(**kwargs)

    transport = httpx.MockTransport(handle_http)
    transport.pool = SimpleNamespace(
        request=handle_async_rpc if asynchronous else handle_rpc
    )
    main = async_main if asynchronous else sync_main
    module = async_api if asynchronous else sync_api
    monkeypatch.setattr(main, "get_transport", lambda config: transport)

    def handle_api(request):
        if request.url.path.endswith("/connect"):
            return httpx.Response(
                200,
                json={
                    "clientID": "",
                    "envdVersion": "0.5.7",
                    "sandboxID": "sandbox-id",
                    "templateID": "t",
                    "trafficAccessToken": "t2",
                    **response_body,
                },
            )
        assert request.url.path.endswith("/reset")
        return (
            httpx.Response(200, json=response_body)
            if response_body is not None
            else httpx.Response(200)
        )

    api_transport = httpx.MockTransport(handle_api)
    with httpx.Client(
        base_url="https://api.example.test", transport=api_transport
    ) as client:
        async with httpx.AsyncClient(
            base_url="https://api.example.test", transport=api_transport
        ) as async_client:
            monkeypatch.setattr(
                module,
                "get_api_client",
                lambda config, **kwargs: SimpleNamespace(
                    get_httpx_client=lambda: client,
                    get_async_httpx_client=lambda: async_client,
                ),
            )

            def set_response(body):
                nonlocal response_body
                response_body = body

            yield seen, set_response


def _make(asynchronous, envd_token):
    config = ConnectionConfig(
        api_key="k",
        domain="sandbox.novita.ai",
        extra_sandbox_headers={"X-Access-Token": envd_token} if envd_token else {},
    )
    cls = AsyncSandbox if asynchronous else Sandbox
    return cls(
        sandbox_id="sandbox-id",
        sandbox_domain=None,
        envd_version=Version("0.5.7"),
        envd_access_token=envd_token,
        traffic_access_token="t1",
        connection_config=config,
    )


async def _exercise_clients(sandbox, asynchronous):
    if asynchronous:
        assert await sandbox.files.read("/home/user/a.txt") == "content"
        assert await sandbox.files.list("/home/user") == []
    else:
        assert sandbox.files.read("/home/user/a.txt") == "content"
        assert sandbox.files.list("/home/user") == []


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("initial_token", [None, "old-envd-token"])
@pytest.mark.parametrize("operation", ["connect", "reset"])
@pytest.mark.parametrize(
    "token_fields",
    [
        {"envdAccessToken": "rotated-envd-token"},
        {"envdAccessToken": ""},
        {"envdAccessToken": None},
        {"envdAccessToken": 123},
        {},
    ],
)
async def test_instance_adopts_only_nonempty_envd_credentials(
    offline_backend, asynchronous, initial_token, operation, token_fields
):
    seen, set_response = offline_backend
    set_response({"trafficAccessToken": "t2", **token_fields})
    sandbox = _make(asynchronous, initial_token)
    try:
        await _exercise_clients(sandbox, asynchronous)
        result = getattr(sandbox, operation)()
        if asynchronous:
            result = await result
        if operation == "connect":
            assert result is sandbox
        else:
            assert result is True
        await _exercise_clients(sandbox, asynchronous)
        returned_token = token_fields.get("envdAccessToken")
        expected = (
            returned_token
            if isinstance(returned_token, str) and returned_token
            else initial_token
        )
        assert seen == [
            ("http", initial_token or ""),
            ("rpc", initial_token or ""),
            ("http", expected or ""),
            ("rpc", expected or ""),
        ]
        assert sandbox.traffic_access_token == "t2"
        download = parse_qs(urlsplit(sandbox.download_url("/home/user/a.txt")).query)
        upload = parse_qs(urlsplit(sandbox.upload_url("/home/user/a.txt")).query)
        assert download.get("signature") == (
            [SIGNATURES[expected][0]] if expected else None
        )
        assert upload.get("signature") == (
            [SIGNATURES[expected][1]] if expected else None
        )
    finally:
        if asynchronous:
            await sandbox._envd_api.aclose()
        else:
            sandbox._envd_api.close()


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_static_connect_creates_authenticated_clients(
    offline_backend, asynchronous
):
    seen, set_response = offline_backend
    set_response({"envdAccessToken": "rotated-envd-token"})
    sandbox = (
        await AsyncSandbox.connect(
            "sandbox-id", api_key="k", domain="sandbox.novita.ai"
        )
        if asynchronous
        else Sandbox.connect("sandbox-id", api_key="k", domain="sandbox.novita.ai")
    )
    try:
        await _exercise_clients(sandbox, asynchronous)
        assert seen == [("http", "rotated-envd-token"), ("rpc", "rotated-envd-token")]
        assert sandbox.traffic_access_token == "t2"
    finally:
        if asynchronous:
            await sandbox._envd_api.aclose()
        else:
            sandbox._envd_api.close()


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_empty_reset_retains_both_credentials(offline_backend, asynchronous):
    seen, set_response = offline_backend
    sandbox = _make(asynchronous, "old-envd-token")
    try:
        set_response(
            {"envdAccessToken": "rotated-envd-token", "trafficAccessToken": "t2"}
        )
        assert (await sandbox.reset() if asynchronous else sandbox.reset()) is True
        set_response(None)
        assert (await sandbox.reset() if asynchronous else sandbox.reset()) is True
        await _exercise_clients(sandbox, asynchronous)
        assert seen == [("http", "rotated-envd-token"), ("rpc", "rotated-envd-token")]
        assert sandbox.traffic_access_token == "t2"
    finally:
        if asynchronous:
            await sandbox._envd_api.aclose()
        else:
            sandbox._envd_api.close()


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_reset_with_token_keeps_two_tuple_contract(offline_backend, asynchronous):
    _, set_response = offline_backend
    set_response({"trafficAccessToken": "t", "envdAccessToken": "e"})
    result = (
        await async_api.SandboxApi._cls_reset_with_token("sandbox-id", api_key="k")
        if asynchronous
        else sync_api.SandboxApi._cls_reset_with_token("sandbox-id", api_key="k")
    )
    assert result == (True, "t")
