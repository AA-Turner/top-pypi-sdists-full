import httpx
import pytest
import respx

from healthcloud import HCSDK, resolve_base_url
from healthcloud.http import APIClient


@pytest.mark.parametrize("environment", ["dev", "uat", "prod"])
@pytest.mark.parametrize(
    "service",
    [
        "patient",
        "vitals",
        "diagnostics",
        "provider",
        "ehr",
        "appointments",
        "rppg",
        "session",
        "telehealth",
        "fieldagent",
        "mcp",
        "connectors",
        "person",
        "graph",
    ],
)
def test_resolve_sam_api_base_urls(environment, service):
    assert resolve_base_url(environment, service) == f"https://{environment}-api-{service}.health.cloud"


@respx.mock
def test_prod_request_uses_deployment_hostname():
    route = respx.get("https://prod-api-patient.health.cloud/connect").mock(
        return_value=httpx.Response(200, json={"status": "connected"})
    )
    client = APIClient("prod", "patient")
    try:
        assert client.request("GET", "/connect", auth=False) == {"status": "connected"}
        assert str(route.calls.last.request.url) == "https://prod-api-patient.health.cloud/connect"
    finally:
        client.close()


@respx.mock
@pytest.mark.parametrize("service", ["patient", "mcp", "ams"])
def test_prod_explicit_override_takes_precedence(service):
    route = respx.get("https://gateway.example.test/custom/connect").mock(
        return_value=httpx.Response(200, json={"status": "connected"})
    )
    client = APIClient("prod", service, base_url_override="https://gateway.example.test/custom")
    try:
        assert client.request("GET", "/connect", auth=False) == {"status": "connected"}
        assert str(route.calls.last.request.url) == "https://gateway.example.test/custom/connect"
    finally:
        client.close()


def test_resolve_ams_base_urls():
    assert resolve_base_url("dev", "ams") == "https://dev-ams-services.health.cloud/api/ams"
    assert resolve_base_url("uat", "ams") == "https://uat-amsservices.health.cloud/api/ams"
    assert resolve_base_url("prod", "ams") == "https://ams-services.health.cloud/api/ams"


def test_sdk_has_clients():
    sdk = HCSDK(environment="dev", tenant_id="cdcprotect")
    assert sdk.patient is not None
    assert sdk.fieldagent is not None
    assert sdk.telehealth is not None
    assert sdk.ams is not None
    assert sdk.ams_admin is not None
    sdk.close()


def test_token_rotation_close_and_public_discovery():
    import httpx

    sdk = HCSDK(access_token="initial", timeout=12.5, ams_base_url_override="https://ams.example.test/api/ams")
    admin = sdk.ams_admin
    public = sdk.ams
    assert admin._client.timeout.read == 12.5
    tokens = iter(["initial", "rotated", None])

    def admin_handler(request):
        token = next(tokens)
        assert request.headers.get("Authorization") == (f"Bearer {token}" if token else None)
        assert str(request.url) == "https://ams.example.test/api/ams/agents/agent"
        return httpx.Response(200, json={"id": "agent", "tenant_id": "tenant", "name": "CareCo", "type": "Application"})

    def public_handler(request):
        assert "Authorization" not in request.headers
        return httpx.Response(200, json={"public": ["agent"], "orchestrator": []})

    admin._client.close()
    public._client.close()
    admin._client = httpx.Client(transport=httpx.MockTransport(admin_handler))
    public._client = httpx.Client(transport=httpx.MockTransport(public_handler))
    try:
        for token in ("initial", "rotated", None):
            sdk.set_access_token(token)
            assert admin.get_agent("agent").id == "agent"
            assert public.get_agents_for_tenant("tenant") == {"public": ["agent"], "orchestrator": []}
    finally:
        sdk.close()
    assert admin._client.is_closed
    assert public._client.is_closed
