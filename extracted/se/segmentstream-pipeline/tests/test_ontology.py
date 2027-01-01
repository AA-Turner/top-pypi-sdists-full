import asyncio
import io
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError

import httpx
import pytest

import segmentstream as s
from segmentstream import _managed_credentials, _ontology, _runtime_context
from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider

BROKER_URL = "https://broker.example/api/internal/v1"
RUN_ID = "0191f5e9-7375-7d31-9d7d-461d16f3b681"
ONTOLOGY_URL = "https://workspace.example/api/"


class Broker:
    def __init__(self):
        self.requests = []
        self.payload = {
            "ontologyUrl": ONTOLOGY_URL,
            "accessToken": "managed-token",
            "expiresAt": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
        }
        self.error = None

    def open(self, request, timeout):
        self.requests.append(request)
        assert request.full_url == f"{BROKER_URL}/pipeline-runs/{RUN_ID}/ontology-token:issue"
        assert request.method == "POST"
        assert request.get_header("X-segmentstream-runtime-grant") == "run-grant"
        assert request.get_header("X-segmentstream-google-identity") is None
        assert json.loads(request.data) == {}
        assert timeout == 285
        if self.error is not None:
            raise self.error
        return io.BytesIO(json.dumps(self.payload).encode())


@pytest.fixture
def managed(monkeypatch):
    broker = Broker()
    monkeypatch.setattr(_managed_credentials, "build_opener", lambda *args: broker)
    provider = ManagedExecutionCredentialsProvider(
        broker_url=BROKER_URL, grant="run-grant", run_id=RUN_ID
    )
    monkeypatch.setattr(_runtime_context, "_cached_provider", provider)
    requests = []
    response = {"status": 200, "headers": {}, "body": {"name": "Ada"}}

    def send(request):
        requests.append(request)
        return httpx.Response(
            response["status"], headers=response["headers"], json=response["body"]
        )

    monkeypatch.setattr(
        _ontology.httpx, "HTTPTransport", lambda **kwargs: httpx.MockTransport(send)
    )
    monkeypatch.setattr(
        _ontology.httpx, "AsyncHTTPTransport", lambda **kwargs: httpx.MockTransport(send)
    )
    return provider, broker, requests, response


def test_public_managed_handle_is_lazy_and_clients_do_not_store_credentials(managed):
    _, broker, requests, _ = managed
    handle = s.get_ontology()
    assert isinstance(handle, s.Ontology)
    assert broker.requests == []
    with handle.get_http_client() as client:
        assert isinstance(client, httpx.Client)
        assert str(client.base_url) == ONTOLOGY_URL
        assert not client.follow_redirects
        assert not client.trust_env
        assert "authorization" not in client.headers
        result = client.get("/ontology/me", params={"detail": "full"})
        assert result.json() == {"name": "Ada"}
        assert "authorization" not in result.request.headers
    assert requests[0].url == ONTOLOGY_URL + "ontology/me?detail=full"
    assert requests[0].headers["authorization"] == "Bearer managed-token"
    assert "x-segmentstream-runtime-grant" not in requests[0].headers
    assert len(broker.requests) == 1


def test_requests_refresh_credentials_without_recreating_clients(managed):
    provider, broker, requests, _ = managed
    with s.get_ontology().get_http_client() as client:
        client.get("ontology/me")
        broker.payload["accessToken"] = "renewed-token"
        provider._ontology_refresh_at = 0
        client.post("ontology/lead", json={"name": "Ada"})
        client.get("ontology/me")
    assert [request.headers["authorization"] for request in requests] == [
        "Bearer managed-token",
        "Bearer renewed-token",
        "Bearer renewed-token",
    ]
    assert len(broker.requests) == 2


def test_normal_token_refreshes_sixty_seconds_before_expiry(managed, monkeypatch):
    provider, broker, _, _ = managed
    clock = [1000.0]
    monkeypatch.setattr(_managed_credentials.time, "monotonic", lambda: clock[0])
    current = provider.get_ontology_credentials()
    assert 1239 < provider._ontology_refresh_at <= 1240
    clock[0] = 1238
    assert provider.get_ontology_credentials() is current
    clock[0] = 1241
    assert provider.get_ontology_credentials() is not current
    assert len(broker.requests) == 2


def test_async_client_uses_shared_refresh_cache(managed):
    provider, broker, requests, _ = managed
    handle = s.get_ontology()

    async def run():
        async with handle.get_async_http_client() as client:
            assert isinstance(client, httpx.AsyncClient)
            assert not client.trust_env
            await client.get("ontology/me")
            provider._ontology_refresh_at = 0
            broker.payload["accessToken"] = "async-token"
            await client.get("ontology/me")

    asyncio.run(run())
    assert requests[-1].headers["authorization"] == "Bearer async-token"
    assert len(broker.requests) == 2


def test_sync_and_async_concurrent_refresh_is_single_flight(managed):
    provider, broker, _, _ = managed
    provider.get_ontology_credentials()
    provider._ontology_refresh_at = 0
    barrier = threading.Barrier(9)

    def credential():
        barrier.wait(timeout=10)
        return provider.get_ontology_credentials()

    async def run():
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(credential) for _ in range(8)]
            result = await asyncio.to_thread(credential)
            assert all(future.result() is result for future in futures)

    asyncio.run(run())
    assert len(broker.requests) == 2


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example/api/ontology/me",
        "http://workspace.example/api/ontology/me",
        "https://workspace.example/outside",
        "https://workspace.example/apiary/ontology/me",
        "https://other@workspace.example/api/ontology/me",
        "../outside",
        "%2e%2e/outside",
        "%252e%252e/outside",
        "ontology%2f..%2f..%2foutside",
        "ontology%5c..%5coutside",
    ],
)
def test_cross_origin_and_path_escapes_never_receive_credentials(url, managed):
    provider, broker, requests, _ = managed
    with s.get_ontology().get_http_client() as client:
        provider._ontology_refresh_at = 0
        with pytest.raises(ValueError, match="origin and path"):
            client.get(url)
    assert len(broker.requests) == 1
    assert requests == []


def test_host_override_is_rejected_and_authorization_is_owned_by_handle(managed):
    _, _, requests, _ = managed
    with s.get_ontology().get_http_client() as client:
        with pytest.raises(ValueError):
            client.get("ontology/me", headers={"Host": "evil.example"})
        client.get("ontology/me", headers={"Authorization": "Bearer unrelated-key"})
    assert requests[0].headers["authorization"] == "Bearer managed-token"


def test_redirects_are_disabled_and_explicit_cross_origin_follow_is_blocked(managed):
    _, _, requests, response = managed
    response.update(status=307, headers={"location": "https://evil.example/"})
    with s.get_ontology().get_http_client() as client:
        assert client.post("ontology/lead", json={}).status_code == 307
        with pytest.raises(ValueError):
            client.post("ontology/lead", json={}, follow_redirects=True)
    assert len(requests) == 2


def test_rejected_writes_are_never_replayed(managed):
    _, broker, requests, response = managed
    response["status"] = 401
    with s.get_ontology().get_http_client() as client:
        with pytest.raises(httpx.HTTPStatusError):
            client.post("ontology/lead", json={}).raise_for_status()
    assert len(requests) == 1
    assert len(broker.requests) == 1


def test_target_change_on_refresh_fails_before_old_origin_gets_new_credential(managed):
    provider, broker, requests, _ = managed
    with s.get_ontology().get_http_client() as client:
        provider._ontology_refresh_at = 0
        broker.payload.update(ontologyUrl="https://new-workspace.example/", accessToken="new-token")
        with pytest.raises(s.RuntimeContextError, match="URL changed"):
            client.get("ontology/me")
    assert requests == []
    with s.get_ontology().get_http_client() as client:
        client.get("/api/ontology/me")
    assert requests[0].url.host == "new-workspace.example"


@pytest.mark.parametrize(
    "field,value",
    [
        ("accessToken", "bad\ncredential"),
        ("accessToken", ""),
        ("ontologyUrl", "http://workspace.example/"),
        ("ontologyUrl", "https://key@workspace.example/"),
        ("ontologyUrl", "https://workspace.example/?token=private"),
        ("ontologyUrl", "https://workspace.example:invalid/"),
        ("ontologyUrl", "https://workspace.example/api/%2e%2e/"),
        ("expiresAt", "2026-01-01T00:00:00"),
        ("expiresAt", 1),
    ],
)
def test_invalid_broker_response_fails_without_exposing_credentials(field, value, managed):
    provider, broker, requests, _ = managed
    broker.payload[field] = value
    with pytest.raises(s.RuntimeContextError, match="invalid response") as error:
        provider.get_ontology_credentials()
    assert "managed-token" not in str(error.value)
    assert requests == []


def test_expired_broker_token_is_never_sent(managed):
    provider, broker, requests, _ = managed
    broker.payload["expiresAt"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    with pytest.raises(s.RuntimeContextError, match="expired"):
        provider.get_ontology_credentials()
    assert requests == []


def test_short_token_near_run_deadline_is_cached_until_half_its_remaining_lifetime(managed):
    provider, broker, _, _ = managed
    broker.payload["expiresAt"] = (datetime.now(UTC) + timedelta(seconds=10)).isoformat()
    assert provider.get_ontology_credentials() is provider.get_ontology_credentials()
    assert len(broker.requests) == 1


@pytest.mark.parametrize(
    "status,kind",
    [
        (403, s.RuntimeContextError),
        (409, s.RuntimeContextError),
        (429, s.RuntimeContextUnavailableError),
        (503, s.RuntimeContextUnavailableError),
    ],
)
def test_broker_errors_include_request_reference_and_hide_response_detail(status, kind, managed):
    provider, broker, requests, _ = managed
    broker.error = HTTPError(
        BROKER_URL,
        status,
        "private error",
        {},
        io.BytesIO(
            b'{"error":"run_not_active","requestId":"request-123","detail":"private-token"}'
        ),
    )
    with pytest.raises(kind, match="request-123") as error:
        provider.get_ontology_credentials()
    assert "private" not in str(error.value)
    assert requests == []


def test_refresh_failure_never_falls_back_to_old_token_or_environment_key(managed, monkeypatch):
    provider, broker, requests, _ = managed
    with s.get_ontology().get_http_client() as client:
        provider._ontology_refresh_at = 0
        monkeypatch.setenv("SEGMENTSTREAM_ONTOLOGY_API_KEY", "fallback-key")
        broker.error = HTTPError(BROKER_URL, 403, "denied", {}, io.BytesIO(b"{}"))
        with pytest.raises(s.RuntimeContextError):
            client.get("ontology/me")
    assert requests == []


def test_old_ontology_reports_required_upgrade_without_retrying(managed):
    provider, broker, requests, _ = managed
    broker.error = HTTPError(
        BROKER_URL,
        409,
        "private error",
        {},
        io.BytesIO(
            b'{"error":"ontology_runtime_upgrade_required","requestId":"upgrade-123",'
            b'"detail":"private-token"}'
        ),
    )
    with pytest.raises(s.RuntimeContextRefusedError, match="Upgrade .*>=0.24.0") as error:
        provider.get_ontology_credentials()
    assert error.value.allow_retries is False
    assert "upgrade-123" in str(error.value)
    assert "private-token" not in str(error.value)
    assert requests == []


def test_local_provider_has_no_automatic_ontology_capability(monkeypatch):
    class ConnectionOnlyProvider:
        def get_secret(self, name):
            return "secret"

        def get_connection_configuration(self, key):
            raise NotImplementedError

        def get_connection_request(self, key):
            return "https://connection.example", {}

    monkeypatch.setattr(_runtime_context, "_cached_provider", ConnectionOnlyProvider())
    with pytest.raises(s.RuntimeContextUnavailableError, match="managed pipeline run"):
        s.get_ontology()


def test_explicit_api_key_access_does_not_contact_broker_and_supports_async(managed):
    _, broker, requests, _ = managed
    handle = s.Ontology(ontology_url="http://localhost:3000", api_key="existing-api-key")
    with handle.get_http_client() as client:
        client.get("/api/ontology/me")

    async def run():
        async with handle.get_async_http_client() as client:
            await client.get("/api/ontology/me")

    asyncio.run(run())
    assert broker.requests == []
    assert all(
        request.headers["authorization"] == "Bearer existing-api-key" for request in requests
    )
    assert all(request.url.host == "localhost" for request in requests)


@pytest.mark.parametrize("key", ["", "\ninvalid", "contains space", "x" * 16_385])
def test_explicit_credentials_require_a_safe_bearer_value(key):
    with pytest.raises(ValueError, match="credential"):
        s.Ontology(ontology_url="https://workspace.example", api_key=key)
