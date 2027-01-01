"""Actual session SDK HTTP calls, with no network fallback."""

import httpx
import pytest

from healthcloud.clients.stub import StubServiceClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError

from .smoke import assert_connect, assert_swagger, load_environment

DOCUMENT = {"openapi": "3.1.0", "info": {"title": "Session", "version": "1"}, "paths": {"/connect": {"get": {}}}}


@pytest.fixture
def client():
    client = StubServiceClient("dev", "session")
    client.close()

    def unexpected(request):
        raise AssertionError("Unexpected offline HTTP request")

    client._client = httpx.Client(transport=httpx.MockTransport(unexpected))
    client.set_access_token("offline-token")
    try:
        yield client
    finally:
        client.close()
        assert client._client.is_closed


def respond_with(client, handler):
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_connect_and_swagger_http_contract(client):
    seen = []

    def respond(request):
        seen.append(request.url.path)
        assert request.method == "GET"
        assert request.url.host == "dev-api-session.health.cloud"
        assert "authorization" not in request.headers
        if request.url.path == "/connect":
            return httpx.Response(200, json={"service": "session", "status": "connected"})
        assert request.url.path == "/swagger.json"
        return httpx.Response(200, json=DOCUMENT)

    respond_with(client, respond)
    response = client.connect()
    assert_connect(response)
    assert response.service == "session"
    assert response.status == "connected"
    document = client.swagger_json()
    assert_swagger(document)
    assert document == DOCUMENT
    assert seen == ["/connect", "/swagger.json"]


@pytest.mark.parametrize("method", ["connect", "swagger_json"])
@pytest.mark.parametrize("status", [401, 503])
def test_http_errors_preserve_status_without_prose(client, method, status):
    respond_with(client, lambda request: httpx.Response(status, json={"error": "offline failure"}))
    with pytest.raises(HealthCloudHTTPError) as error:
        getattr(client, method)()
    assert error.value.status_code == status
    assert error.value.parsed_body == {"status": status}


@pytest.mark.parametrize("method", ["connect", "swagger_json"])
@pytest.mark.parametrize("fault", [httpx.ConnectError, httpx.ReadTimeout])
def test_network_errors_are_native_sdk_errors(client, method, fault):
    def fail(request):
        raise fault("offline transport failure")

    respond_with(client, fail)
    with pytest.raises(HealthCloudNetworkError):
        getattr(client, method)()


@pytest.mark.parametrize(
    "body", [None, [], "unexpected", {"service": "session"}, {"service": 42, "status": "connected"}]
)
def test_malformed_connect_cannot_pass_smoke(client, body):
    respond_with(client, lambda request: httpx.Response(200, json=body))
    with pytest.raises((AssertionError, TypeError, ValueError)):
        assert_connect(client.connect())


@pytest.mark.parametrize("body", [None, [], {}, {"openapi": "2.0"}, {"openapi": "3.1.0", "info": {}, "paths": {}}])
def test_malformed_swagger_cannot_pass_smoke(body):
    with pytest.raises(AssertionError):
        assert_swagger(body)


@pytest.mark.parametrize("environment", [None, "", "prod", "https://example.invalid", "DEV"])
def test_configuration_fails_closed(environment):
    with pytest.raises(ValueError, match="HC_SESSION_ENVIRONMENT"):
        load_environment({"HC_SESSION_ENVIRONMENT": environment})


@pytest.mark.parametrize("environment", ["dev", "uat"])
def test_allowed_environment(environment):
    assert load_environment({"HC_SESSION_ENVIRONMENT": environment}) == environment
