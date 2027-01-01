"""Exercise safe HTTP failures and transport errors through SDK requests."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError
from healthcloud.http import APIClient


def _client() -> APIClient:
    return APIClient("dev", "patient", access_token="token")


@pytest.mark.parametrize(("status", "title"), [(401, "Unauthorized"), (403, "Forbidden")])
def test_http_error_projects_problem_details(monkeypatch, status, title):
    client = _client()
    problem = {"type": "about:blank", "title": title, "status": status, "error": title}

    def fake_request(method, url, **kwargs):
        return httpx.Response(
            status,
            content=" \n" + json.dumps(problem),
            headers={"content-type": " Application/Problem+Json; charset=utf-8"},
            request=httpx.Request(method, url),
        )

    monkeypatch.setattr(client._client, "request", fake_request)

    with pytest.raises(HealthCloudHTTPError) as excinfo:
        client.request("GET", "/patients")

    assert excinfo.value.status_code == status
    assert str(excinfo.value) == f"HTTP {status}"
    assert excinfo.value.response_text is None
    assert excinfo.value.parsed_body == {"status": status}


def test_http_error_drops_backend_prose(monkeypatch):
    client = _client()

    def fake_request(method, url, **kwargs):
        return httpx.Response(
            404,
            json={"error": "Tenant not found"},
            request=httpx.Request(method, url),
        )

    monkeypatch.setattr(client._client, "request", fake_request)

    with pytest.raises(HealthCloudHTTPError) as excinfo:
        client.request("GET", "/tenant-admins")

    assert excinfo.value.status_code == 404
    assert str(excinfo.value) == "HTTP 404"
    assert excinfo.value.response_text is None
    assert excinfo.value.parsed_body == {"status": 404}


def test_http_error_drops_unregistered_extensions(monkeypatch):
    client = _client()

    def fake_request(method, url, **kwargs):
        return httpx.Response(
            500,
            json={"unexpected": "shape"},
            request=httpx.Request(method, url),
        )

    monkeypatch.setattr(client._client, "request", fake_request)

    with pytest.raises(HealthCloudHTTPError) as excinfo:
        client.request("GET", "/tenant-admins")

    assert excinfo.value.status_code == 500
    assert excinfo.value.parsed_body == {"status": 500}


def test_timeout_raises_network_error_not_raw_httpx_exception(monkeypatch):
    client = _client()

    def fake_request(method, url, **kwargs):
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(client._client, "request", fake_request)

    with pytest.raises(HealthCloudNetworkError) as excinfo:
        client.request("GET", "/tenant-admins")

    assert isinstance(excinfo.value.cause, httpx.TimeoutException)


def test_connect_error_raises_network_error_not_raw_httpx_exception(monkeypatch):
    client = _client()

    def fake_request(method, url, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(client._client, "request", fake_request)

    with pytest.raises(HealthCloudNetworkError) as excinfo:
        client.request("POST", "/auth/login", json={})

    assert isinstance(excinfo.value.cause, httpx.ConnectError)


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize(
    ("media", "status", "body", "headers", "projection", "metadata"),
    [
        (
            "Application/Problem+Json; charset=utf-8",
            401,
            {"status": 401, "instance": "urn:request:1234567890abcdef1234567890abcdef", "code": "SLOT_UNAVAILABLE"},
            [
                ("WWW-Authenticate", 'Basic realm="private, Bearer"'),
                ("WWW-Authenticate", r'Bearer error="invalid\_token"'),
            ],
            {"status": 401, "instance": "urn:request:1234567890abcdef1234567890abcdef"},
            {"instance": "urn:request:1234567890abcdef1234567890abcdef", "bearer": 'Bearer error="invalid_token"'},
        ),
        ("application/json", 403, {"status": 403, "code": "SLOT_UNAVAILABLE"}, [], {"status": 403}, None),
        ("text/plain", 403, {"instance": "urn:request:1234567890abcdef1234567890abcdef"}, [], {"status": 403}, None),
        (
            "application/json",
            409,
            {"code": "BOOKING_PROCESSING"},
            [("Retry-After", "2")],
            {"status": 409, "code": "BOOKING_PROCESSING"},
            {"retry_after": "2"},
        ),
        (
            "application/json",
            409,
            {"code": "SLOT_UNAVAILABLE"},
            [("Retry-After", "2")],
            {"status": 409, "code": "SLOT_UNAVAILABLE"},
            None,
        ),
        (
            "application/problem+json",
            405,
            {"status": 500},
            [("Allow", "POST, GET, unknown")],
            {"status": 405},
            {"allow": ["GET", "POST"]},
        ),
        (
            "application/problem+json",
            503,
            {"status": 503},
            [("Retry-After", "2")],
            {"status": 503},
            {"retry_after": "2"},
        ),
    ],
)
def test_safe_stream_failure(stream, media, status, body, headers, projection, metadata):
    events = []
    secret = "synthetic-private"

    class ResponseBody(httpx.SyncByteStream):
        def __iter__(self):
            events.append("read")
            yield (" \n" + json.dumps({**body, "detail": secret, "private_header": secret})).encode()

        def close(self):
            events.append("close")

    def respond(request):
        events.append(request.method)
        return httpx.Response(status, stream=ResponseBody(), headers=[("Content-Type", media), *headers])

    client = APIClient("dev", "appointments", access_token="synthetic-token")
    client._client.close()
    with httpx.Client(transport=httpx.MockTransport(respond)) as transport:
        client._client = transport
        with pytest.raises(HealthCloudHTTPError) as caught:
            if stream:
                with client.stream_bytes("POST", "/appointments/book"):
                    pytest.fail("unexpected success stream")
            else:
                client.post("/appointments/book")
    assert events == ["POST", "read", "close"]
    error = caught.value
    assert error.status_code == status and str(error) == f"HTTP {status}"
    assert error.parsed_body == projection and error.metadata == metadata and error.response_text is None
    assert error.__cause__ is None and error.__context__ is None
    assert secret not in repr(vars(error))


@pytest.mark.parametrize(
    ("path", "status", "body", "projection"),
    [
        (
            "/vibecoder/plans/fixture/apply",
            409,
            {"detail": {"reason": "plan_hash_mismatch", "validation_errors": ["private"]}},
            {"status": 409, "code": "plan_hash_mismatch", "validation_error_count": 1},
        ),
        (
            "/vibecoder/plans/fixture/rollback",
            409,
            {"detail": {"reason": "rollback_not_eligible"}},
            {"status": 409, "code": "rollback_not_eligible"},
        ),
        ("/vibecoder/plans/fixture/apply", 409, {"detail": {"reason": "rollback_not_eligible"}}, {"status": 409}),
        (
            "/vibecoder/plans/fixture/rollback",
            422,
            {
                "errors": [
                    {"field": "confirm", "code": "required", "description": "private"},
                    {"field": "secret", "code": "required"},
                ]
            },
            {"status": 422, "errors": [{"field": "confirm", "code": "required"}]},
        ),
    ],
)
def test_plan_conflict_projection(path, status, body, projection):
    client = APIClient("dev", "ams", access_token="synthetic-token")
    client._client.close()
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(status, json=body))) as transport:
        client._client = transport
        with pytest.raises(HealthCloudHTTPError) as caught:
            client.post(path)
    assert caught.value.parsed_body == projection


@pytest.mark.parametrize(
    ("media_type", "body"),
    [
        ("application/json", {"detail": {"reason": "creation_rollback_requires_delete"}}),
        ("application/problem+json", {"status": 409, "code": "creation_rollback_requires_delete"}),
    ],
)
def test_rollback_codes_outside_the_2503_allowlist_are_omitted(media_type, body):
    client = APIClient("dev", "ams", access_token="synthetic-token")
    client._client.close()
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(409, json=body, headers={"Content-Type": media_type}))
    ) as transport:
        client._client = transport
        with pytest.raises(HealthCloudHTTPError) as caught:
            client.post("/vibecoder/plans/fixture/rollback")
    assert caught.value.parsed_body == {"status": 409}
