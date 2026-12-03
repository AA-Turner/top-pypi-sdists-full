"""Unit tests for optional disk_size_mb on v3 template builds (sync + async)."""
import json
import httpx
import pytest

from novita_sandbox import Novita
from novita_sandbox.core import AsyncTemplate, Template
from novita_sandbox.core.api.client.models import TemplateBuildRequestV3
from novita_sandbox.core.api.client.types import UNSET
from novita_sandbox.core.template_async.build_api import (
    request_build as async_request_build,
)
from novita_sandbox.core.template_sync.build_api import (
    request_build as sync_request_build,
)
from novita_sandbox.core.api.client.client import AuthenticatedClient

CONNECTION_OPTS = {
    "api_key": "test-api-key",
    "domain": "test.invalid",
}


def _make_template() -> Template:
    return Template().from_template("base")


def _install_mock_transport(monkeypatch):
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        requests.append(
            {
                "method": request.method,
                "path": request.url.path,
                "body": body,
            }
        )

        if request.method == "POST" and request.url.path == "/v3/templates":
            return httpx.Response(
                202,
                json={
                    "templateID": "tpl-disk-123",
                    "buildID": "build-disk-456",
                    "aliases": ["disk-tpl"],
                    "names": ["disk-tpl"],
                    "tags": ["default"],
                    "public": False,
                },
            )

        if (
            request.method == "POST"
            and request.url.path == "/v2/templates/tpl-disk-123/builds/build-disk-456"
        ):
            return httpx.Response(202)

        if (
            request.method == "GET"
            and request.url.path
            == "/templates/tpl-disk-123/builds/build-disk-456/status"
        ):
            return httpx.Response(
                200,
                json={
                    "buildID": "build-disk-456",
                    "templateID": "tpl-disk-123",
                    "status": "ready",
                    "logs": [],
                    "logEntries": [],
                },
            )

        raise AssertionError(f"Unexpected request: {request.method} {request.url}")

    transport = httpx.MockTransport(handle)
    real_sync_init = httpx.Client.__init__
    real_async_init = httpx.AsyncClient.__init__

    def sync_init(self, *args, **kwargs):
        kwargs["transport"] = transport
        real_sync_init(self, *args, **kwargs)

    def async_init(self, *args, **kwargs):
        kwargs["transport"] = transport
        real_async_init(self, *args, **kwargs)

    monkeypatch.setattr(httpx.Client, "__init__", sync_init)
    monkeypatch.setattr(httpx.AsyncClient, "__init__", async_init)

    return requests


def test_template_build_request_v3_disk_size_serialization():
    default_req = TemplateBuildRequestV3(name="disk-default", cpu_count=2, memory_mb=1024)
    assert "diskSizeMB" not in default_req.to_dict()

    explicit_req = TemplateBuildRequestV3(
        name="disk-explicit",
        cpu_count=4,
        memory_mb=2048,
        disk_size_mb=4096,
    )
    assert explicit_req.to_dict() == {
        "name": "disk-explicit",
        "cpuCount": 4,
        "memoryMB": 2048,
        "diskSizeMB": 4096,
    }

    parsed = TemplateBuildRequestV3.from_dict(explicit_req.to_dict())
    assert parsed.disk_size_mb == 4096
    assert TemplateBuildRequestV3.from_dict({"name": "no-disk"}).disk_size_mb is UNSET


def test_sync_build_omits_disk_size_mb_when_not_provided(monkeypatch):
    requests = _install_mock_transport(monkeypatch)

    Template.build_in_background(_make_template(), "disk-default", **CONNECTION_OPTS)
    Template.build(
        _make_template(),
        "disk-none",
        disk_size_mb=None,
        **CONNECTION_OPTS,
    )

    v3_bodies = [r["body"] for r in requests if r["path"] == "/v3/templates"]
    assert v3_bodies == [
        {"name": "disk-default", "cpuCount": 2, "memoryMB": 1024},
        {"name": "disk-none", "cpuCount": 2, "memoryMB": 1024},
    ]
    for body in v3_bodies:
        assert "diskSizeMB" not in body


def test_sync_build_and_facade_forward_disk_size_mb(monkeypatch):
    requests = _install_mock_transport(monkeypatch)

    Template.build(
        _make_template(),
        "disk-min",
        disk_size_mb=1024,
        **CONNECTION_OPTS,
    )
    Template.build_in_background(
        _make_template(),
        "disk-custom",
        cpu_count=4,
        memory_mb=2048,
        disk_size_mb=4096,
        **CONNECTION_OPTS,
    )

    novita = Novita(**CONNECTION_OPTS)
    novita.template.build(
        _make_template(),
        "disk-facade",
        disk_size_mb=8192,
    )
    novita.template.build_in_background(
        _make_template(),
        "disk-facade-bg",
        disk_size_mb=16384,
    )

    v3_bodies = [r["body"] for r in requests if r["path"] == "/v3/templates"]
    assert v3_bodies == [
        {"name": "disk-min", "cpuCount": 2, "memoryMB": 1024, "diskSizeMB": 1024},
        {"name": "disk-custom", "cpuCount": 4, "memoryMB": 2048, "diskSizeMB": 4096},
        {"name": "disk-facade", "cpuCount": 2, "memoryMB": 1024, "diskSizeMB": 8192},
        {"name": "disk-facade-bg", "cpuCount": 2, "memoryMB": 1024, "diskSizeMB": 16384},
    ]


@pytest.mark.asyncio
async def test_async_build_omits_and_forwards_disk_size_mb(monkeypatch):
    requests = _install_mock_transport(monkeypatch)

    await AsyncTemplate.build_in_background(
        _make_template(),
        "async-disk-default",
        **CONNECTION_OPTS,
    )
    await AsyncTemplate.build(
        _make_template(),
        "async-disk-min",
        disk_size_mb=1024,
        **CONNECTION_OPTS,
    )
    await AsyncTemplate.build_in_background(
        _make_template(),
        "async-disk-custom",
        cpu_count=4,
        memory_mb=2048,
        disk_size_mb=4096,
        **CONNECTION_OPTS,
    )

    v3_bodies = [r["body"] for r in requests if r["path"] == "/v3/templates"]
    assert v3_bodies == [
        {"name": "async-disk-default", "cpuCount": 2, "memoryMB": 1024},
        {"name": "async-disk-min", "cpuCount": 2, "memoryMB": 1024, "diskSizeMB": 1024},
        {
            "name": "async-disk-custom",
            "cpuCount": 4,
            "memoryMB": 2048,
            "diskSizeMB": 4096,
        },
    ]
    assert "diskSizeMB" not in v3_bodies[0]


@pytest.mark.parametrize("invalid_disk_size", [0, -1, -1024, 512, 1023, True, False, 1024.5, "4096"])
def test_sync_rejects_invalid_disk_size_mb_before_http(monkeypatch, invalid_disk_size):
    requests = _install_mock_transport(monkeypatch)

    with pytest.raises(ValueError, match="1024"):
        Template.build(
            _make_template(),
            "disk-invalid",
            disk_size_mb=invalid_disk_size,
            **CONNECTION_OPTS,
        )

    with pytest.raises(ValueError, match="1024"):
        Template.build_in_background(
            _make_template(),
            "disk-invalid",
            disk_size_mb=invalid_disk_size,
            **CONNECTION_OPTS,
        )

    client = AuthenticatedClient(base_url="https://api.test.invalid", token="key")
    with pytest.raises(ValueError, match="1024"):
        sync_request_build(
            client,
            name="disk-invalid",
            tags=None,
            cpu_count=2,
            memory_mb=1024,
            disk_size_mb=invalid_disk_size,
        )

    assert requests == []


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_disk_size", [0, -1, -1024, 512, 1023, True, False, 1024.5, "4096"])
async def test_async_rejects_invalid_disk_size_mb_before_http(monkeypatch, invalid_disk_size):
    requests = _install_mock_transport(monkeypatch)

    with pytest.raises(ValueError, match="1024"):
        await AsyncTemplate.build(
            _make_template(),
            "disk-invalid",
            disk_size_mb=invalid_disk_size,
            **CONNECTION_OPTS,
        )

    with pytest.raises(ValueError, match="1024"):
        await AsyncTemplate.build_in_background(
            _make_template(),
            "disk-invalid",
            disk_size_mb=invalid_disk_size,
            **CONNECTION_OPTS,
        )

    client = AuthenticatedClient(base_url="https://api.test.invalid", token="key")
    with pytest.raises(ValueError, match="1024"):
        await async_request_build(
            client,
            name="disk-invalid",
            tags=None,
            cpu_count=2,
            memory_mb=1024,
            disk_size_mb=invalid_disk_size,
        )

    assert requests == []
