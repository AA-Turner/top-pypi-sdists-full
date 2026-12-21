import json
from datetime import datetime, timezone

import httpx
import pytest
import pytest_asyncio

from novita_sandbox.core import AsyncSandbox, Sandbox
from novita_sandbox.core.exceptions import SandboxException
from novita_sandbox.core.api.client.client import AuthenticatedClient
from novita_sandbox.core.api.client.models import NewSandbox, SandboxDetail
from novita_sandbox.core.api.client.types import UNSET
from novita_sandbox.core.sandbox_async import sandbox_api as async_api
from novita_sandbox.core.sandbox_sync import sandbox_api as sync_api

DOMAINS = ["sandbox.novita.ai", "us-phx-1.sandbox.novita.ai"]
DETAIL = {
    "sandboxID": "sandbox-id",
    "templateID": "base",
    "clientID": "client-id",
    "cpuCount": 2,
    "diskSizeMB": 1024,
    "memoryMB": 512,
    "envdVersion": "0.5.7",
    "state": "running",
    "startedAt": "2026-11-19T02:00:00Z",
    "endAt": "2026-11-19T03:00:00Z",
}


@pytest_asyncio.fixture
async def backend(monkeypatch):
    requests = []
    paths = []
    response = dict(DETAIL)

    def handle(request):
        if request.method == "POST":
            requests.append(json.loads(request.content))
            paths.append(request.url.path)
        creating = request.method == "POST" and request.url.path in (
            "/sandboxes",
            "/sandboxes/custom",
        )
        return httpx.Response(201 if creating else 200, json=response)

    transport = httpx.MockTransport(handle)
    sync_client = httpx.Client(base_url="https://test.invalid", transport=transport)
    async_client = httpx.AsyncClient(
        base_url="https://test.invalid", transport=transport
    )
    client = AuthenticatedClient(base_url="https://test.invalid", token="test-key")
    client.set_httpx_client(sync_client)
    client.set_async_httpx_client(async_client)
    monkeypatch.setattr(sync_api, "get_api_client", lambda *args, **kwargs: client)
    monkeypatch.setattr(async_api, "get_api_client", lambda *args, **kwargs: client)
    yield requests, response, paths
    sync_client.close()
    await async_client.aclose()


async def create_body(backend, domain, asynchronous, **options):
    kwargs = dict(api_key="test-key", debug=False, domain=domain, **options)
    if asynchronous:
        await AsyncSandbox.create("base", **kwargs)
    else:
        Sandbox.create("base", **kwargs)
    return backend[0][0]


async def beta_create_body(backend, domain, asynchronous, **options):
    kwargs = dict(api_key="test-key", debug=False, domain=domain, **options)
    if asynchronous:
        await AsyncSandbox.beta_create("base", **kwargs)
    else:
        Sandbox.beta_create("base", **kwargs)
    return backend[0][0]


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    "options, expected",
    [
        ({}, {"longRunning": True, "autoPause": False}),
        (
            {"timeout": 90, "lifecycle": {"on_timeout": "pause"}},
            {"longRunning": False, "timeout": 90, "autoPause": True},
        ),
        (
            {
                "timeout": 60,
                "lifecycle": {
                    "timeout": 60,
                    "on_timeout": "pause",
                    "auto_resume": True,
                },
            },
            {"longRunning": False, "timeout": 60, "autoPause": True},
        ),
        (
            {"timeout": 600, "lifecycle": {"idle_timeout": 60}},
            {
                "longRunning": False,
                "timeout": 600,
                "idleTimeout": 60,
                "autoPause": True,
            },
        ),
        (
            {
                "timeout": 600,
                "auto_pause": False,
                "lifecycle": {"idle_timeout": 60},
            },
            {
                "longRunning": False,
                "timeout": 600,
                "idleTimeout": 60,
                "autoPause": False,
            },
        ),
        (
            {
                "timeout": 600,
                "auto_pause": True,
                "lifecycle": {"idle_timeout": 60},
            },
            {
                "longRunning": False,
                "timeout": 600,
                "idleTimeout": 60,
                "autoPause": True,
            },
        ),
        (
            {"lifecycle": {"long_running": True, "idle_timeout": 0}},
            {"longRunning": True, "idleTimeout": 0, "autoPause": False},
        ),
    ],
)
async def test_create_uses_backend_fields(
    backend, domain, asynchronous, options, expected
):
    body = await create_body(backend, domain, asynchronous, **options)
    assert "lifecycle" not in body
    if "timeout" not in expected:
        assert "timeout" not in body
    if domain == DOMAINS[0]:
        assert body["autoPause"] is expected["autoPause"]
        if "timeout" in expected:
            assert body["timeout"] == expected["timeout"]
        if expected["longRunning"]:
            assert body["metadata"]["long_running"] == "true"
        if "idleTimeout" in expected:
            assert body["metadata"]["idle_timeout"] == str(expected["idleTimeout"])
            if expected["autoPause"]:
                assert body["metadata"].get("auto_resume") == "true"
            else:
                assert "auto_resume" not in body["metadata"]
        elif options.get("lifecycle", {}).get("auto_resume"):
            assert body["metadata"].get("auto_resume") == "true"
    else:
        for key, value in expected.items():
            assert body[key] == value
        if "idleTimeout" in expected:
            if expected["autoPause"]:
                assert body["autoResume"] == {"enabled": True}
            else:
                assert body.get("autoResume") is None
        elif options.get("lifecycle", {}).get("auto_resume"):
            assert body["autoResume"] == {"enabled": True}


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("auto_pause", [None, False, True])
async def test_beta_create_idle_defaults_follow_auto_pause(
    backend, domain, asynchronous, auto_pause
):
    options = {"metadata": {"idle_timeout": "60"}}
    if auto_pause is not None:
        options["auto_pause"] = auto_pause
    body = await beta_create_body(backend, domain, asynchronous, **options)
    pauses = auto_pause is not False
    assert body["autoPause"] is pauses
    if domain == DOMAINS[0]:
        assert body["metadata"]["idle_timeout"] == "60"
        assert body["metadata"].get("auto_resume") == (
            "true" if pauses else None
        )
    else:
        assert body["idleTimeout"] == 60
        if pauses:
            assert body["autoResume"] == {"enabled": True}
        else:
            assert body.get("autoResume") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    "options, expected",
    [
        ({}, {"longRunning": True}),
        ({"lifecycle": {"long_running": True}}, {"longRunning": True}),
        (
            {"timeout": 60, "lifecycle": {"timeout": 60}},
            {"longRunning": False, "timeout": 60},
        ),
        (
            {"lifecycle": {"long_running": True, "idle_timeout": 0}},
            {"longRunning": True, "idleTimeout": 0},
        ),
    ],
)
async def test_create_custom_resources_with_lifecycle(
    backend, asynchronous, options, expected
):
    body = await create_body(
        backend,
        DOMAINS[1],
        asynchronous,
        resources={"cpu": 2, "memory_gib": 4},
        **options,
    )
    assert backend[2] == ["/sandboxes/custom"]
    assert body["resources"] == {"vcpu": 2, "memory_mb": 4096}
    assert "lifecycle" not in body
    for key, value in expected.items():
        assert body[key] == value
    if "timeout" not in expected:
        assert "timeout" not in body


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("timeout", [None, 90])
async def test_connect_sends_default_or_explicit_timeout(
    backend, domain, asynchronous, timeout
):
    opts = dict(api_key="test-key", domain=domain, timeout=timeout)
    if asynchronous:
        await AsyncSandbox.connect("sandbox-id", **opts)
    else:
        Sandbox.connect("sandbox-id", **opts)
    assert backend[2] == ["/sandboxes/sandbox-id/connect"]
    assert backend[0][0]["timeout"] == (300 if timeout is None else 90)


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_instance_connect_defaults_to_300_and_reset_omits_timeout(
    backend, domain, asynchronous
):
    cls = AsyncSandbox if asynchronous else Sandbox
    opts = {"api_key": "test-key", "domain": domain}
    sandbox = (
        await cls.connect("sandbox-id", **opts)
        if asynchronous
        else cls.connect("sandbox-id", **opts)
    )
    backend[0].clear()
    backend[2].clear()
    if asynchronous:
        await sandbox.connect()
        await sandbox.reset()
    else:
        sandbox.connect()
        sandbox.reset()
    sandbox_id = "sandbox-id-client-id" if domain == DOMAINS[0] else "sandbox-id"
    assert backend[2] == [
        f"/sandboxes/{sandbox_id}/connect",
        f"/sandboxes/{sandbox_id}/reset",
    ]
    assert backend[0][0]["timeout"] == 300
    assert "timeout" not in backend[0][1]


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    "options",
    [
        {"timeout": 600, "lifecycle": {"long_running": False, "timeout": 180}},
        {"metadata": {"idle_timeout": "60"}, "lifecycle": {"idle_timeout": 180}},
        {"lifecycle": {"long_running": "false"}},
        {"lifecycle": {"auto_resume": "false", "on_timeout": "pause"}},
    ],
)
async def test_invalid_lifecycle_fails_before_create_request(
    backend, domain, asynchronous, options
):
    with pytest.raises(ValueError):
        await create_body(backend, domain, asynchronous, **options)
    assert backend[0] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("long_running", [True, False])
async def test_new_mode_wins_over_metadata_in_create_payload(
    backend, domain, asynchronous, long_running
):
    metadata = {"owner": "worker", "long_running": str(not long_running).lower()}
    body = await create_body(
        backend,
        domain,
        asynchronous,
        timeout=180,
        metadata=metadata,
        lifecycle={"long_running": long_running},
    )
    assert metadata["long_running"] == str(not long_running).lower()
    if domain == DOMAINS[0]:
        assert body["metadata"] == {
            "owner": "worker",
            "long_running": str(long_running).lower(),
        }
    else:
        assert body["longRunning"] is long_running
        assert body["metadata"] == {"owner": "worker"}
    if long_running:
        assert "timeout" not in body
    else:
        assert body["timeout"] == 180


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_matching_idle_with_kill_action_is_serialized(
    backend, domain, asynchronous
):
    body = await create_body(
        backend,
        domain,
        asynchronous,
        metadata={"idle_timeout": "060"},
        lifecycle={"idle_timeout": 60, "on_timeout": "kill"},
    )
    assert body["autoPause"] is False
    assert "timeout" not in body
    if domain == DOMAINS[0]:
        assert body["metadata"]["long_running"] == "true"
        assert body["metadata"]["idle_timeout"] == "60"
    else:
        assert body["longRunning"] is True
        assert body["idleTimeout"] == 60
        assert body["metadata"] == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_long_running_set_timeout_fails_without_mutation(
    backend, domain, asynchronous
):
    backend[1]["metadata"] = {"long_running": "true"}
    opts = {"api_key": "test-key", "domain": domain}
    with pytest.raises(SandboxException, match="long-running"):
        if asynchronous:
            await AsyncSandbox.set_timeout("sandbox-id", 60, **opts)
        else:
            Sandbox.set_timeout("sandbox-id", 60, **opts)
    assert backend[0] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_old_metadata_maps_without_mutating_input(backend, asynchronous):
    metadata = {
        "owner": "worker",
        "long_running": "true",
        "idle_timeout": "60",
        "auto_resume": "true",
    }
    body = await create_body(
        backend,
        DOMAINS[1],
        asynchronous,
        timeout=90,
        auto_pause=True,
        metadata=metadata,
    )
    assert metadata == {
        "owner": "worker",
        "long_running": "true",
        "idle_timeout": "60",
        "auto_resume": "true",
    }
    assert body["metadata"] == {"owner": "worker"}
    assert body["longRunning"] is True
    assert body["idleTimeout"] == 60
    assert body["autoResume"] == {"enabled": True}
    assert "timeout" not in body


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_info_exposes_backend_lifecycle_and_activity(
    backend, domain, asynchronous
):
    backend[1].update(
        {
            "metadata": {
                "long_running": "true",
                "idle_timeout": "0",
                "owner": "worker",
            },
            "lifecycle": {"onTimeout": "pause", "autoResume": True},
            "lastActiveAt": "2026-11-19T02:03:04Z",
        }
    )
    kwargs = dict(api_key="test-key", domain=domain)
    info = (
        await AsyncSandbox.get_info("sandbox-id", **kwargs)
        if asynchronous
        else Sandbox.get_info("sandbox-id", **kwargs)
    )
    assert info.last_active_at == datetime(2026, 11, 19, 2, 3, 4, tzinfo=timezone.utc)
    assert info.lifecycle == {
        "long_running": True,
        "idle_timeout": 0,
        "on_timeout": "pause",
        "auto_resume": True,
    }
    assert info.metadata == {
        "long_running": "true",
        "idle_timeout": "0",
        "owner": "worker",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("activity", [{}, {"lastActiveAt": None}])
async def test_info_preserves_missing_activity_and_mode(
    backend, domain, asynchronous, activity
):
    backend[1].update(activity)
    kwargs = dict(api_key="test-key", domain=domain)
    info = (
        await AsyncSandbox.get_info("sandbox-id", **kwargs)
        if asynchronous
        else Sandbox.get_info("sandbox-id", **kwargs)
    )
    assert info.last_active_at is None
    assert info.lifecycle is None


def test_new_sandbox_model_preserves_optional_false_and_zero():
    model = NewSandbox.from_dict(
        {"templateID": "base", "longRunning": False, "idleTimeout": 0}
    )
    assert model.long_running is False
    assert model.idle_timeout == 0
    assert model.to_dict()["longRunning"] is False
    assert model.to_dict()["idleTimeout"] == 0
    omitted = NewSandbox(template_id="base").to_dict()
    assert "longRunning" not in omitted
    assert "idleTimeout" not in omitted


@pytest.mark.parametrize("activity", [UNSET, None, "2026-11-19T02:03:04Z"])
def test_detail_model_roundtrips_optional_activity(activity):
    payload = dict(DETAIL)
    if activity is not UNSET:
        payload["lastActiveAt"] = activity
    model = SandboxDetail.from_dict(payload)
    if activity is UNSET:
        assert model.last_active_at is UNSET
        assert "lastActiveAt" not in model.to_dict()
    elif activity is None:
        assert model.last_active_at is None
        assert model.to_dict()["lastActiveAt"] is None
    else:
        assert model.last_active_at == datetime(
            2026, 11, 19, 2, 3, 4, tzinfo=timezone.utc
        )
        assert model.to_dict()["lastActiveAt"] == "2026-11-19T02:03:04+00:00"


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", [DOMAINS[0]])
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("dates", [{}, {"startedAt": None, "endAt": None}])
async def test_legacy_info_preserves_missing_or_null_dates(
    backend, domain, asynchronous, dates
):
    backend[1].pop("startedAt", None)
    backend[1].pop("endAt", None)
    backend[1].update(dates)
    kwargs = dict(api_key="test-key", domain=domain)
    info = (
        await AsyncSandbox.get_info("sandbox-id", **kwargs)
        if asynchronous
        else Sandbox.get_info("sandbox-id", **kwargs)
    )
    assert info.started_at is None
    assert info.end_at is None
    assert info.last_active_at is None
