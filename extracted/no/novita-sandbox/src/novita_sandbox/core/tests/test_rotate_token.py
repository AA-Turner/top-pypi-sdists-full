"""Client proxy token rotation contracts exercised through HTTP serialization."""

import asyncio
import inspect
import json
import threading
import time
from unittest.mock import patch

import httpx
import pytest

from novita_sandbox.core import AsyncSandbox, Sandbox
from novita_sandbox.core.api.client.models import Sandbox as SandboxModel
from novita_sandbox.core.connection_config import ConnectionConfig
from novita_sandbox.core.envd.process.process_pb2 import ListRequest
from novita_sandbox.core.exceptions import NotFoundException, SandboxException
from novita_sandbox.core.sandbox_async.sandbox_api import SandboxApi
from novita_sandbox.core.sandbox_sync import sandbox_api as sync_sandbox_api


async def resolve(value):
    return await value if inspect.isawaitable(value) else value


@pytest.fixture(params= ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"])
def domain(request):
    return request.param


@pytest.fixture(params=[Sandbox, AsyncSandbox], ids=["sync", "async"])
async def sandbox_api(request, monkeypatch, domain):
    for key in ("NOVITA_API_KEY", "NOVITA_DOMAIN", "NOVITA_DEBUG"):
        monkeypatch.delenv(key, raising=False)
    calls = []
    response = {
        "status": 200,
        "body": {
            "sandboxID": "sandbox-id",
            "clientID": "client-id",
            "templateID": "base",
            "envdVersion": "0.5.0",
            "envdAccessToken": "new-envd-token",
            "trafficAccessToken": "new-traffic-token",
        },
    }

    def handle(req):
        calls.append(req)
        return httpx.Response(response["status"], json=response["body"])

    transport = httpx.MockTransport(handle)

    for mode in ("sync", "async"):
        monkeypatch.setattr(
            f"novita_sandbox.core.api.client_{mode}.get_transport", lambda _: transport
        )

    cls = request.param
    instance = cls(
        sandbox_id="sandbox-id",
        sandbox_domain=domain,
        envd_version="0.5.0",
        envd_access_token="old-envd-token",
        traffic_access_token="old-traffic-token",
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain=domain,
            request_timeout=9,
        ),
    )
    yield instance, calls, response
    if cls is AsyncSandbox:
        await instance._envd_api.aclose()
    else:
        instance._envd_api.close()


async def test_rotate_access_token_updates_every_envd_client(sandbox_api):
    instance, calls, _ = sandbox_api

    token = await resolve(instance.rotate_access_token())

    assert token == "new-envd-token"
    assert calls[0].url == (
        f"{instance.connection_config.api_url}/sandboxes/sandbox-id/rotate-token"
    )
    assert calls[0].headers["X-API-KEY"] == "test-api-key"
    assert json.loads(calls[0].content) == {"scope": "envd"}
    assert instance._envd_access_token == "new-envd-token"
    assert instance._envd_api.headers["X-Access-Token"] == "new-envd-token"
    assert instance.connection_config.sandbox_headers["X-Access-Token"] == (
        "new-envd-token"
    )
    assert instance.commands._rpc._start._headers["X-Access-Token"] == (
        "new-envd-token"
    )
    assert instance.files._rpc._stat._headers["X-Access-Token"] == "new-envd-token"
    assert instance.traffic_access_token == "old-traffic-token"


async def test_rotate_traffic_access_token_updates_stored_token(sandbox_api):
    instance, calls, _ = sandbox_api

    token = await resolve(instance.rotate_traffic_access_token())

    assert token == "new-traffic-token"
    assert calls[0].url == (
        f"{instance.connection_config.api_url}/sandboxes/sandbox-id/rotate-token"
    )
    assert json.loads(calls[0].content) == {"scope": "traffic"}
    assert instance.traffic_access_token == "new-traffic-token"
    assert instance._envd_access_token == "old-envd-token"
    assert instance.commands._rpc._start._headers.get("X-Access-Token") is None


async def test_rotate_token_requires_the_rotated_token_in_response(sandbox_api):
    instance, _, response = sandbox_api
    response["body"].pop("trafficAccessToken")

    with pytest.raises(SandboxException):
        await resolve(instance.rotate_traffic_access_token())


async def test_rotate_token_reports_missing_sandbox(sandbox_api):
    instance, _, response = sandbox_api
    response["status"] = 404
    response["body"] = {"code": 404, "message": "Sandbox was not found"}

    with pytest.raises(NotFoundException):
        await resolve(instance.rotate_access_token())


async def test_rotate_token_reports_unprotected_scope(sandbox_api):
    instance, _, response = sandbox_api
    response["status"] = 409
    response["body"] = {"code": 409, "message": "Enable secure envd access"}

    with pytest.raises(SandboxException):
        await resolve(instance.rotate_access_token())


async def test_concurrent_rotations_keep_both_new_tokens():
    instance = AsyncSandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token="traffic-0",
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
            extra_sandbox_headers={"X-Access-Token": "envd-0"},
        ),
    )
    traffic_committed = asyncio.Event()
    deliver_traffic_response = asyncio.Event()
    applied = []

    async def rotate(*, sandbox_id, scope, **opts):
        if scope == "traffic":
            traffic_committed.set()
            await deliver_traffic_response.wait()
            applied.append("traffic")
            return 'traffic-1'
        applied.append("envd")
        return 'envd-1'

    try:
        with patch.object(SandboxApi, "_cls_rotate_token", side_effect=rotate):
            traffic_task = asyncio.create_task(instance.rotate_traffic_access_token())
            await traffic_committed.wait()
            envd_task = asyncio.create_task(instance.rotate_access_token())
            await asyncio.sleep(0)

            assert not envd_task.done()
            deliver_traffic_response.set()
            traffic_token = await traffic_task
            envd_token = await envd_task

        request = instance._envd_api.build_request("GET", "/health")
        rpc = instance.commands._rpc._list._prepare_unary_request(ListRequest())
    finally:
        await instance._envd_api.aclose()

    assert applied == ["traffic", "envd"]
    assert envd_token == "envd-1"
    assert traffic_token == "traffic-1"
    assert instance._envd_access_token == "envd-1"
    assert instance.traffic_access_token == "traffic-1"
    assert request.headers["X-Access-Token"] == "envd-1"
    assert rpc["headers"]["X-Access-Token"] == "envd-1"


async def test_concurrent_same_scope_rotations_apply_in_call_order():
    instance = AsyncSandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token=None,
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
        ),
    )
    active = 0
    max_active = 0
    issued = 0

    async def rotate(*, sandbox_id, scope, **opts):
        nonlocal active, max_active, issued
        active += 1
        max_active = max(max_active, active)
        issued += 1
        token = f"envd-{issued}"
        await asyncio.sleep(0.01)
        active -= 1
        return token

    try:
        with patch.object(SandboxApi, "_cls_rotate_token", side_effect=rotate):
            first_task = asyncio.create_task(instance.rotate_access_token())
            second_task = asyncio.create_task(instance.rotate_access_token())
            first_token = await first_task
            second_token = await second_task
    finally:
        await instance._envd_api.aclose()

    assert max_active == 1
    assert first_token == "envd-1"
    assert second_token == "envd-2"
    assert instance._envd_access_token == "envd-2"


def test_sync_concurrent_same_scope_rotations_apply_in_call_order():
    instance = Sandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token=None,
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
        ),
    )
    active = 0
    max_active = 0
    issued = 0
    lock = threading.Lock()

    def rotate(*, sandbox_id, scope, **opts):
        nonlocal active, max_active, issued
        with lock:
            active += 1
            max_active = max(max_active, active)
            issued += 1
            token = f"envd-{issued}"
        time.sleep(0.01)
        with lock:
            active -= 1
        return token

    try:
        with patch.object(
            sync_sandbox_api.SandboxApi, "_cls_rotate_token", side_effect=rotate
        ):
            results = [None, None]

            def call(index):
                results[index] = instance.rotate_access_token()

            threads = [
                threading.Thread(target=call, args=(index,)) for index in range(2)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
    finally:
        instance._envd_api.close()

    assert max_active == 1
    assert sorted(results) == ["envd-1", "envd-2"]
    assert instance._envd_access_token == "envd-2"


async def test_connect_response_cannot_restore_revoked_token_during_rotation():
    instance = AsyncSandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token="traffic-0",
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
        ),
    )
    connect_started = asyncio.Event()
    deliver_connect_response = asyncio.Event()

    async def connect(*, sandbox_id, **opts):
        connect_started.set()
        await deliver_connect_response.wait()
        return SandboxModel(
            client_id="client",
            envd_version="0.5.0",
            sandbox_id=sandbox_id,
            template_id="base",
            envd_access_token="envd-0",
            traffic_access_token="traffic-0",
        )

    async def rotate(*, sandbox_id, scope, **opts):
        return 'traffic-1'

    try:
        with patch.object(SandboxApi, "_cls_connect", side_effect=connect):
            with patch.object(SandboxApi, "_cls_rotate_token", side_effect=rotate):
                connect_task = asyncio.create_task(instance.connect())
                await connect_started.wait()
                rotate_task = asyncio.create_task(
                    instance.rotate_traffic_access_token()
                )
                await asyncio.sleep(0)

                assert not rotate_task.done()
                deliver_connect_response.set()
                await connect_task
                await rotate_task
    finally:
        await instance._envd_api.aclose()

    assert instance.traffic_access_token == "traffic-1"


async def test_reset_response_cannot_restore_revoked_token_during_rotation():
    instance = AsyncSandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token="traffic-0",
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
        ),
    )
    reset_started = asyncio.Event()
    deliver_reset_response = asyncio.Event()

    async def reset(*, sandbox_id, **opts):
        reset_started.set()
        await deliver_reset_response.wait()
        return True, "traffic-0", None

    async def rotate(*, sandbox_id, scope, **opts):
        return 'traffic-1'

    try:
        with patch.object(SandboxApi, "_cls_reset_with_tokens", side_effect=reset):
            with patch.object(SandboxApi, "_cls_rotate_token", side_effect=rotate):
                reset_task = asyncio.create_task(instance.reset())
                await reset_started.wait()
                rotate_task = asyncio.create_task(
                    instance.rotate_traffic_access_token()
                )
                await asyncio.sleep(0)

                assert not rotate_task.done()
                deliver_reset_response.set()
                await reset_task
                await rotate_task
    finally:
        await instance._envd_api.aclose()

    assert instance.traffic_access_token == "traffic-1"


def test_sync_connect_response_cannot_restore_revoked_token_during_rotation():
    instance = Sandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token="traffic-0",
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
        ),
    )
    connect_started = threading.Event()
    deliver_connect_response = threading.Event()
    tokens = []

    def connect(*, sandbox_id, **opts):
        connect_started.set()
        assert deliver_connect_response.wait(5)
        return SandboxModel(
            client_id="client",
            envd_version="0.5.0",
            sandbox_id=sandbox_id,
            template_id="base",
            envd_access_token="envd-0",
            traffic_access_token="traffic-0",
        )

    def rotate(*, sandbox_id, scope, **opts):
        return 'traffic-1'

    try:
        with patch.object(
            sync_sandbox_api.SandboxApi, "_cls_connect", side_effect=connect
        ):
            with patch.object(
                sync_sandbox_api.SandboxApi, "_cls_rotate_token", side_effect=rotate
            ):
                connect_thread = threading.Thread(target=instance.connect)
                connect_thread.start()
                assert connect_started.wait(5)

                rotate_thread = threading.Thread(
                    target=lambda: tokens.append(instance.rotate_traffic_access_token())
                )
                rotate_thread.start()
                time.sleep(0.1)

                assert rotate_thread.is_alive()
                deliver_connect_response.set()
                connect_thread.join(5)
                rotate_thread.join(5)
    finally:
        instance._envd_api.close()

    assert tokens == ["traffic-1"]
    assert instance.traffic_access_token == "traffic-1"


def test_sync_reset_response_cannot_restore_revoked_token_during_rotation():
    instance = Sandbox(
        sandbox_id="review-sandbox",
        sandbox_domain="sandbox.novita.ai",
        envd_version="0.5.0",
        envd_access_token="envd-0",
        traffic_access_token="traffic-0",
        connection_config=ConnectionConfig(
            api_key="test-api-key",
            domain="sandbox.novita.ai",
        ),
    )
    reset_started = threading.Event()
    deliver_reset_response = threading.Event()
    tokens = []

    def reset(*, sandbox_id, **opts):
        reset_started.set()
        assert deliver_reset_response.wait(5)
        return True, "traffic-0", None

    def rotate(*, sandbox_id, scope, **opts):
        return 'traffic-1'

    try:
        with patch.object(
            sync_sandbox_api.SandboxApi, "_cls_reset_with_tokens", side_effect=reset
        ):
            with patch.object(
                sync_sandbox_api.SandboxApi, "_cls_rotate_token", side_effect=rotate
            ):
                reset_thread = threading.Thread(target=instance.reset)
                reset_thread.start()
                assert reset_started.wait(5)

                rotate_thread = threading.Thread(
                    target=lambda: tokens.append(instance.rotate_traffic_access_token())
                )
                rotate_thread.start()
                time.sleep(0.1)

                assert rotate_thread.is_alive()
                deliver_reset_response.set()
                reset_thread.join(5)
                rotate_thread.join(5)
    finally:
        instance._envd_api.close()

    assert tokens == ["traffic-1"]
    assert instance.traffic_access_token == "traffic-1"
