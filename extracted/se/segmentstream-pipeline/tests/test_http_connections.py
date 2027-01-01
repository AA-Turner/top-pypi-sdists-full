import asyncio
import base64
import json
from functools import partial

import httpx
import pytest
from segmentstream_connections import OAuth2Connection, Secret
from segmentstream_connections._inspection import connections_manifest

import segmentstream as s
from segmentstream import _proxy_http, _runtime_context
from segmentstream._runtime_context import _RuntimeConnection
from segmentstream.connections._http_client import Connection


class Provider:
    def __init__(self, monkeypatch):
        self.requests = []
        self.response = {
            "statusCode": 200,
            "headers": [["content-type", "application/json"]],
            "body": base64.b64encode(b'{"accounts":[]}').decode(),
        }
        transport = httpx.MockTransport(self.handle)
        monkeypatch.setattr(
            _proxy_http, "open_proxy", partial(_proxy_http.open_proxy, transport=transport)
        )
        monkeypatch.setattr(
            _proxy_http,
            "open_async_proxy",
            partial(_proxy_http.open_async_proxy, transport=transport),
        )

    def get_connection_configuration(self, key):
        assert key == "google_analytics"
        return _RuntimeConnection(
            key=key,
            apis={
                "admin": "https://analyticsadmin.googleapis.com/v1beta/",
                "data": "https://analyticsdata.googleapis.com/v1beta/",
            },
            defaultApi="admin",
        )

    def get_connection_request(self, key):
        return "https://proxy.example/request", {}

    def handle(self, request):
        self.requests.append(("google_analytics", json.loads(request.content)))
        return httpx.Response(200, json=self.response)


def test_http_client_uses_relative_paths_and_contains_no_provider_tokens(monkeypatch):
    provider = Provider(monkeypatch)
    with Connection("google_analytics", provider).get_http_client() as client:
        assert isinstance(client, httpx.Client)
        response = client.get("/accountSummaries", params={"pageSize": 100})
        assert response.json() == {"accounts": []}
        assert "authorization" not in client.headers
        assert "authorization" not in response.request.headers
    key, payload = provider.requests[0]
    assert key == "google_analytics"
    assert payload["api"] == "admin"
    assert payload["path"] == "/accountSummaries?pageSize=100"
    assert payload["method"] == "GET"
    assert all(
        name not in {"authorization", "host", "connection"} for name, _ in payload["headers"]
    )


def test_named_api_post_and_provider_error_behave_like_httpx(monkeypatch):
    provider = Provider(monkeypatch)
    provider.response["statusCode"] = 429
    with Connection("google_analytics", provider).get_http_client(api="data") as client:
        response = client.post(
            "/properties/123:runReport", json={"metrics": [{"name": "activeUsers"}]}
        )
        with pytest.raises(httpx.HTTPStatusError):
            response.raise_for_status()
    payload = provider.requests[0][1]
    assert payload["api"] == "data"
    assert json.loads(base64.b64decode(payload["body"])) == {"metrics": [{"name": "activeUsers"}]}
    assert len(provider.requests) == 1


def test_async_client_uses_same_proxy_contract(monkeypatch):
    provider = Provider(monkeypatch)

    async def run():
        async with Connection("google_analytics", provider).get_async_http_client() as client:
            assert isinstance(client, httpx.AsyncClient)
            response = await client.get("/accountSummaries")
            assert response.json() == {"accounts": []}

    asyncio.run(run())
    assert provider.requests[0][1]["path"] == "/accountSummaries"


def test_streamed_request_stops_at_body_limit(monkeypatch):
    provider = Provider(monkeypatch)

    def content():
        yield b"x" * (2 * 1024 * 1024)
        yield b"x"
        pytest.fail("The oversized request stream must not be consumed further")

    with Connection("google_analytics", provider).get_http_client() as client:
        with pytest.raises(ValueError, match="body exceeds"):
            client.post("/accounts", content=content())
    assert provider.requests == []


def test_streamed_request_is_buffered_without_forwarding_transport_headers(monkeypatch):
    provider = Provider(monkeypatch)
    with Connection("google_analytics", provider).get_http_client() as client:
        client.post("/accounts", content=iter([b"first", b"second"]))
    payload = provider.requests[0][1]
    assert base64.b64decode(payload["body"]) == b"firstsecond"
    assert "transfer-encoding" not in dict(payload["headers"])


def test_async_streamed_request_stops_at_body_limit(monkeypatch):
    provider = Provider(monkeypatch)

    async def content():
        yield b"x" * (2 * 1024 * 1024)
        yield b"x"
        pytest.fail("The oversized request stream must not be consumed further")

    async def run():
        async with Connection("google_analytics", provider).get_async_http_client() as client:
            with pytest.raises(ValueError, match="body exceeds"):
                await client.post("/accounts", content=content())

    asyncio.run(run())
    assert provider.requests == []


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example/",
        "http://analyticsadmin.googleapis.com/v1beta/",
        "https://analyticsadmin.googleapis.com/outside",
        "/../outside",
    ],
)
def test_client_cannot_escape_selected_api(url, monkeypatch):
    provider = Provider(monkeypatch)
    with Connection("google_analytics", provider).get_http_client() as client:
        with pytest.raises(ValueError):
            client.get(url)
    assert provider.requests == []


def test_cross_origin_redirect_cannot_bypass_transport(monkeypatch):
    provider = Provider(monkeypatch)
    provider.response = {
        "statusCode": 302,
        "headers": [["location", "https://evil.example/"]],
        "body": "",
    }
    with Connection("google_analytics", provider).get_http_client() as client:
        with pytest.raises(ValueError):
            client.get("/accounts", follow_redirects=True)
    assert len(provider.requests) == 1


def test_manifest_contains_api_destinations_and_no_credential_values():
    connection = OAuth2Connection(
        key="ga4",
        name="Google Analytics",
        provider="google",
        authorization_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        client_id=Secret(),
        client_secret=Secret(),
        scopes=["https://www.googleapis.com/auth/analytics.readonly"],
        apis={"admin": "https://analyticsadmin.googleapis.com/v1beta"},
        default_api="admin",
    )
    manifest = connections_manifest((connection,))
    assert manifest["schemaVersion"] == 27
    assert manifest["connections"][0]["apis"] == {
        "admin": "https://analyticsadmin.googleapis.com/v1beta/"
    }
    assert manifest["connections"][0]["defaultApi"] == "admin"


def test_local_requests_use_only_scoped_segmentstream_grant(monkeypatch):

    payload = _runtime_context._LocalRuntimeContextPayload.model_validate(
        {
            "schemaVersion": 3,
            "connections": [
                {"key": "ga4", "apis": {"admin": "https://api.example.com/"}, "defaultApi": None}
            ],
            "apiUrl": "https://cloud.segmentstream.com",
            "workspaceId": "0191f5e9-7375-7d31-9d7d-461d16f3b680",
            "proxyGrant": "connection-only-grant",
        }
    )
    calls = []

    def request(url, headers, body, *, timeout_seconds=285):
        calls.append((url, headers, body))
        return httpx.Response(200, content=b"")

    monkeypatch.setattr(_proxy_http, "open_proxy", request)
    monkeypatch.setattr(
        _runtime_context, "_cached_provider", _runtime_context._LocalRuntimeContext(payload)
    )
    with s.get_connection("ga4").get_http_client() as client:
        assert client.get("/accounts").status_code == 200
    assert calls[0][1] == {"X-SegmentStream-Connection-Grant": "connection-only-grant"}
    assert calls[0][0].endswith("/connections/ga4/request")
