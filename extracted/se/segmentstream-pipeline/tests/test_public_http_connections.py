"""Public declarations share the authenticated proxy without any provider credentials."""

import base64
import json
import os
from functools import partial
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError
from segmentstream_connections import ApiKeyConnection, Secret
from segmentstream_connections._inspection import connections_manifest, inspect_connections

import segmentstream as s
from segmentstream import _proxy_http, _runtime_context

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/public-http-connections.json"
PUBLIC = {
    "key": "public_api",
    "name": "Public API",
    "provider": "example",
    "apis": {"main": "https://api.example.com/"},
}


def test_public_is_explicit_and_cannot_have_credentials():
    for arguments in ({}, {"public": False}):
        with pytest.raises(ValidationError, match="at least one"):
            ApiKeyConnection(**PUBLIC, **arguments)
    for location in ("headers", "query", "path"):
        with pytest.raises(ValidationError, match="cannot declare credentials"):
            ApiKeyConnection(**PUBLIC, public=True, **{location: {"token": Secret()}})
    public = ApiKeyConnection(**PUBLIC, public=True)
    assert public.credentials == ()
    assert public.read_only is False
    assert ApiKeyConnection.model_validate(public.model_dump()) == public


@pytest.mark.parametrize("value", [None, "true", "false", 0, 1, [], {}])
def test_public_requires_a_boolean(value):
    with pytest.raises(ValidationError):
        ApiKeyConnection(**PUBLIC, public=value)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/",
        "https://localhost/",
        "https://127.0.0.1/",
        "https://10.0.0.1/",
        "https://api.internal/",
        "https://user:pass@example.com/",
        "https://example.com/?token=x",
    ],
)
def test_public_retains_destination_validation(url):
    with pytest.raises(ValidationError):
        ApiKeyConnection(**{**PUBLIC, "apis": {"main": url}}, public=True)


def test_public_connections_load_and_inspect_without_secrets(tmp_path, monkeypatch):
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import ApiKeyConnection\n"
        "connections = (ApiKeyConnection(\n"
        "key='feed', name='Feed', provider='example', public=True, read_only=True,\n"
        "apis={'feed': 'https://api.example.com/feeds/'}),)\n"
    )
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "manifest.json"
    inspect_connections(output)
    manifest = json.loads(output.read_text())
    assert manifest["schemaVersion"] == 27
    assert all(item["public"] and item["credentials"] == [] for item in manifest["connections"])
    assert manifest["connections"][0]["apis"]["feed"].endswith("/feeds/")


def test_shared_public_http_manifest():
    connections = (
        ApiKeyConnection(**PUBLIC, public=True),
        ApiKeyConnection(
            key="hmrc",
            name="HMRC Exchange Rates",
            provider="hmrc-exchange-rates",
            public=True,
            read_only=True,
            apis={"v2": "https://www.trade-tariff.service.gov.uk/api/v2/"},
            default_api="v2",
        ),
        ApiKeyConnection(
            key="ecb",
            name="ECB",
            provider="ecb",
            public=True,
            read_only=True,
            apis={
                "data": "https://data-api.ecb.europa.eu/service/",
                "eurofxref": "https://www.ecb.europa.eu/stats/eurofxref/",
            },
            default_api="data",
        ),
    )
    manifest = {**connections_manifest(connections), "sdkVersion": "0.0.0"}
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered


@pytest.mark.parametrize(
    "content, media_type",
    [
        (b'{"prefixes":["1.2.3.0/24"]}', "application/json"),
        (b"prefix,country\n1.2.3.0/24,GB\n", "text/csv"),
    ],
)
def test_public_client_uses_only_the_backend_proxy(monkeypatch, content, media_type):
    declaration = ApiKeyConnection(
        **{**PUBLIC, "key": "rates"}, public=True, read_only=True, default_api="main"
    )
    requests = []

    payload = _runtime_context._LocalRuntimeContextPayload.model_validate(
        {
            "schemaVersion": 3,
            "connections": [{"key": "rates", "apis": declaration.apis, "defaultApi": "main"}],
            "apiUrl": "https://proxy.example",
            "workspaceId": "0191f5e9-7375-7d31-9d7d-461d16f3b680",
            "proxyGrant": "scoped-connection-grant",
        }
    )
    monkeypatch.setattr(
        _runtime_context, "_cached_provider", _runtime_context._LocalRuntimeContext(payload)
    )

    def handle(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "statusCode": 200,
                "headers": [["Content-Type", media_type]],
                "body": base64.b64encode(content).decode(),
            },
        )

    monkeypatch.setattr(
        _proxy_http,
        "open_proxy",
        partial(_proxy_http.open_proxy, transport=httpx.MockTransport(handle)),
    )
    with s.get_connection("rates").get_http_client() as client:
        response = client.get("/rates.xml")
        assert response.content == content
        assert response.headers["content-type"] == media_type
    assert len(requests) == 1
    assert requests[0].url.host == "proxy.example"
    payload = json.loads(requests[0].content)
    assert payload["api"] == declaration.default_api
    assert payload["path"] == "/rates.xml"
    assert payload["method"] == "GET"
    assert all(name.lower() not in {"authorization", "cookie"} for name, _ in payload["headers"])
