import io
import json
from collections.abc import Iterator
from urllib.error import HTTPError
from urllib.request import Request

import httpx
import pytest

import segmentstream
from segmentstream import (
    RuntimeContextError,
    RuntimeValueNotGrantedError,
    _managed_credentials,
    _runtime_context,
)

RUN_ID = "0191f5e9-7375-7d31-9d7d-461d16f3b681"
BROKER_URL = "https://backend.example.test/api/internal/v1"
BROKER_AUDIENCE = "https://backend.example.test"


@pytest.fixture(autouse=True)
def reset_provider(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    _runtime_context._reset_runtime_context_for_testing()
    for name in (
        _runtime_context.RUNTIME_CONTEXT_FD_ENV,
        _managed_credentials.RUNTIME_BROKER_URL_ENV,
        _managed_credentials.RUNTIME_GRANT_ENV,
        _managed_credentials.RUNTIME_RUN_ID_ENV,
    ):
        monkeypatch.delenv(name, raising=False)
    yield
    _runtime_context._reset_runtime_context_for_testing()


class Response:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def __enter__(self) -> "Response":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self, limit: int) -> bytes:
        return self.body[:limit]


class BrokerOpener:
    def __init__(self) -> None:
        self.requests: list[Request] = []

    def open(self, request: Request, timeout: float) -> Response:
        self.requests.append(request)
        assert timeout == 285
        assert request.full_url == (f"{BROKER_URL}/pipeline-runs/{RUN_ID}/credentials:resolve")
        assert request.get_header("Authorization") is None
        assert request.get_header("X-segmentstream-runtime-grant") == "signed-grant"
        payload = json.loads(request.data or b"")
        return Response(
            json.dumps(
                {
                    "schemaVersion": 3,
                    "connections": (
                        [_connection()] if payload["connectionKeys"] == ["google_ads"] else []
                    ),
                    "secrets": (
                        [
                            {
                                "name": "google-ads-token",
                                "value": "developer-token",
                                "version": 3,
                            }
                        ]
                        if payload["secretNames"] == ["google-ads-token"]
                        else []
                    ),
                },
                separators=(",", ":"),
            ).encode()
        )


def test_managed_http_requests_send_only_the_run_grant(monkeypatch):
    from segmentstream import _proxy_http

    opener = BrokerOpener()
    _install_managed_environment(monkeypatch, opener)
    calls = []

    def request(url, headers, payload, *, timeout_seconds):
        calls.append((url, headers, payload))
        return httpx.Response(200, content=b"")

    monkeypatch.setattr(_proxy_http, "open_proxy", request)
    with segmentstream.get_connection("google_ads").get_http_client() as client:
        for _ in range(2):
            response = client.get("/customers")
            assert "authorization" not in response.request.headers
    assert len(opener.requests) == 1
    assert [headers for _, headers, _ in calls] == [
        {"X-SegmentStream-Runtime-Grant": "signed-grant"},
        {"X-SegmentStream-Runtime-Grant": "signed-grant"},
    ]
    assert all(
        url == f"{BROKER_URL}/pipeline-runs/{RUN_ID}/connections/google_ads/request"
        for url, _, _ in calls
    )


def test_managed_provider_resolves_and_caches_each_granted_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = BrokerOpener()
    _install_managed_environment(monkeypatch, opener)

    assert segmentstream.get_secret("google-ads-token") == "developer-token"
    assert segmentstream.get_secret("google-ads-token") == "developer-token"
    credentials = segmentstream.get_connection("google_ads").get_http_client()
    assert str(credentials.base_url) == "https://googleads.googleapis.com/"
    assert (
        segmentstream.get_connection("google_ads").get_http_client().base_url
        == credentials.base_url
    )

    assert len(opener.requests) == 2
    broker_requests = [
        request for request in opener.requests if request.full_url.startswith(BROKER_URL)
    ]
    assert [json.loads(request.data or b"") for request in broker_requests] == [
        {"connectionKeys": [], "secretNames": ["google-ads-token"]},
        {"connectionKeys": ["google_ads"], "secretNames": []},
    ]


def test_managed_provider_maps_a_capability_denial_without_exposing_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class DeniedOpener(BrokerOpener):
        def open(self, request: Request, timeout: float) -> Response:
            raise HTTPError(
                request.full_url,
                403,
                "Forbidden",
                {},
                io.BytesIO(b'{"error":"runtime_value_not_granted","detail":"sensitive"}'),
            )

    _install_managed_environment(monkeypatch, DeniedOpener())

    with pytest.raises(RuntimeValueNotGrantedError) as raised:
        segmentstream.get_secret("google-ads-token")

    assert "sensitive" not in str(raised.value)


def test_runtime_rejects_conflicting_local_and_managed_transports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = BrokerOpener()
    _install_managed_environment(monkeypatch, opener)
    monkeypatch.setenv(_runtime_context.RUNTIME_CONTEXT_FD_ENV, "0")

    with pytest.raises(RuntimeContextError, match="conflicting"):
        segmentstream.get_secret("google-ads-token")

    assert opener.requests == []


def _install_managed_environment(
    monkeypatch: pytest.MonkeyPatch,
    opener: BrokerOpener,
) -> None:
    monkeypatch.setenv(_managed_credentials.RUNTIME_BROKER_URL_ENV, BROKER_URL)
    monkeypatch.setenv(_managed_credentials.RUNTIME_GRANT_ENV, "signed-grant")
    monkeypatch.setenv(_managed_credentials.RUNTIME_RUN_ID_ENV, RUN_ID)
    monkeypatch.setattr(_managed_credentials, "build_opener", lambda *_handlers: opener)


def _connection() -> dict[str, object]:
    return {
        "key": "google_ads",
        "apis": {"default": "https://googleads.googleapis.com/"},
        "defaultApi": None,
    }
