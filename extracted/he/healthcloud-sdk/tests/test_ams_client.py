import httpx
import pytest
from pydantic import ValidationError

from healthcloud.clients.ams import AmsClient

ORIGIN = "https://approved.example.test:8443"
PUBLIC_ENTRY = {"id": "entry", "name": "Public entry", "protocol": "dbos_signin_cta_v1"}


@pytest.fixture
def public_client(monkeypatch):
    requests = []
    response = {"agents": [PUBLIC_ENTRY]}

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=response)

    client_class = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: client_class(**(kw | {"transport": httpx.MockTransport(handler)}))
    )
    client = AmsClient("dev", base_url_override="https://service.example.test/prefix/api/ams")
    client.set_access_token("must-not-be-sent")
    try:
        yield client, requests, response
    finally:
        client.close()


def test_get_public_agents_for_tenant_uses_exact_origin_and_typed_response(public_client):
    client, requests, _ = public_client
    result = client.get_public_agents_for_tenant("tenant/with space", origin=ORIGIN)

    from healthcloud.clients.ams import AmsPublicAgent, AmsPublicAgentsResponse

    (request,) = requests
    assert request.method == "GET"
    assert request.url.raw_path == b"/prefix/api/ams/public/tenants/tenant%2Fwith%20space/agents"
    assert request.headers.get_list("Origin") == [ORIGIN]
    assert "Authorization" not in request.headers
    assert isinstance(result, AmsPublicAgentsResponse)
    (agent,) = result.agents
    assert isinstance(agent, AmsPublicAgent)
    assert (agent.id, agent.name, agent.protocol) == ("entry", "Public entry", "dbos_signin_cta_v1")


@pytest.mark.parametrize(
    ("tenant_id", "valid"),
    [("", False), ("a" * 257, False), ("a", True), ("a" * 256, True)],
    ids=["empty", "too-long", "minimum", "maximum"],
)
def test_get_public_agents_for_tenant_enforces_tenant_length(public_client, tenant_id, valid):
    client, requests, _ = public_client
    if not valid:
        with pytest.raises(ValueError, match="tenant_id must contain 1 to 256 characters"):
            client.get_public_agents_for_tenant(tenant_id, origin=ORIGIN)
        assert requests == []
        return

    result = client.get_public_agents_for_tenant(tenant_id, origin=ORIGIN)
    (request,) = requests
    assert request.url.raw_path == f"/prefix/api/ams/public/tenants/{tenant_id}/agents".encode()
    (agent,) = result.agents
    assert agent.id == "entry"


@pytest.mark.parametrize("tenant_id", [b"tenant", bytearray(b"tenant")], ids=["bytes", "bytearray"])
def test_get_public_agents_for_tenant_rejects_non_string_tenant_before_request(public_client, tenant_id):
    client, requests, _ = public_client
    with pytest.raises(ValueError, match="tenant_id must contain 1 to 256 characters"):
        client.get_public_agents_for_tenant(tenant_id, origin=ORIGIN)
    assert requests == []


@pytest.mark.parametrize("tenant_id", [".", ".."], ids=["dot", "dot-dot"])
def test_get_public_agents_for_tenant_rejects_dot_segments_before_request(public_client, tenant_id):
    client, requests, _ = public_client
    with pytest.raises(ValueError, match="Invalid service request path"):
        client.get_public_agents_for_tenant(tenant_id, origin=ORIGIN)
    assert requests == []


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "null",
        "https://user:password@approved.example.test",
        "https://approved.example.test/",
        "https://approved.example.test,https://second.example.test",
        " https://approved.example.test",
        "https://approved.example.test\n",
        "https://approved.example.test?query",
        "https://approved.example.test#fragment",
        "https://approved.example.test:99999",
        "https://approved.example.test\\second.example.test",
        "https://*.example.test",
        "https://APPROVED.example.test",
    ],
)
def test_get_public_agents_for_tenant_rejects_invalid_origin_before_request(public_client, origin):
    client, requests, _ = public_client
    with pytest.raises(ValueError, match="An exact HTTP"):
        client.get_public_agents_for_tenant("tenant", origin=origin)
    assert requests == []


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"public": ["entry"], "orchestrator": []},
        {"agents": []},
        {"agents": [PUBLIC_ENTRY, PUBLIC_ENTRY | {"id": "other"}]},
        {"agents": [PUBLIC_ENTRY | {"id": 7}]},
        {"agents": [PUBLIC_ENTRY | {"id": ""}]},
        {"agents": [{"id": "entry", "name": "Public entry"}]},
        {"agents": [PUBLIC_ENTRY | {"protocol": ""}]},
    ],
    ids=[
        "missing-agents",
        "legacy",
        "zero",
        "multiple",
        "numeric-id",
        "empty-id",
        "missing-protocol",
        "empty-protocol",
    ],
)
def test_get_public_agents_for_tenant_rejects_malformed_response(public_client, payload):
    client, requests, response = public_client
    response.clear()
    response.update(payload)
    with pytest.raises(ValidationError):
        client.get_public_agents_for_tenant("tenant", origin=ORIGIN)
    assert len(requests) == 1


def test_get_agents_for_tenant_is_public_typed_and_encodes_tenant_id():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(
            200,
            json={
                "public": ["lacarepublicintake0000000001"],
                "orchestrator": ["lacareorchestrator000000000001"],
            },
        )

    client = AmsClient("dev")
    client.set_access_token("must-not-be-sent")
    client._client = httpx.Client(transport=httpx.MockTransport(handler))

    result = client.get_agents_for_tenant("tenant/with space")

    request = captured["request"]
    assert str(request.url) == (
        "https://dev-ams-services.health.cloud/api/ams/application/agents/tenant%2Fwith%20space"
    )
    assert request.method == "GET"
    assert "Authorization" not in request.headers
    assert result == {
        "public": ["lacarepublicintake0000000001"],
        "orchestrator": ["lacareorchestrator000000000001"],
    }
    client.close()


def test_ams_base_url_override():
    client = AmsClient("dev", base_url_override="https://ams.example.test/api/ams")
    assert client.base_url == "https://ams.example.test/api/ams"
    client.close()


def test_get_agents_for_tenant_rejects_empty_tenant_id():
    client = AmsClient("dev")
    with pytest.raises(ValueError, match="tenant_id is required"):
        client.get_agents_for_tenant("")
    client.close()
