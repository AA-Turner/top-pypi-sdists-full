"""Shared typed decoding rejects raw values without exposing their contents."""

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.clients.base import TypedClient
from healthcloud.models.ams_tuning import AgentConfig, TuningSession


@pytest.mark.parametrize(
    "value",
    [
        "private-response",
        [],
        ["private-response"],
        7,
        1.5,
        True,
        b"private-response",
        object(),
        TuningSession("session", "tenant", "private-user"),
    ],
)
def test_model_refuses_non_objects_without_quoting_the_value(value):
    with pytest.raises(ValueError) as raised:
        TypedClient.model(AgentConfig, value)
    assert str(raised.value) == "expected a JSON object for AgentConfig"


def test_model_decodes_objects_and_preserves_existing_instances_and_absence():
    agent = TypedClient.model(AgentConfig, {"id": "agent", "tenant_id": "tenant", "name": "Agent", "type": "Utility"})
    assert (agent.id, agent.tenant_id, agent.name, agent.type) == ("agent", "tenant", "Agent", "Utility")
    assert TypedClient.model(AgentConfig, agent) is agent
    assert TypedClient.model(AgentConfig, None) is None


@pytest.mark.parametrize("operation", ["get", "lifecycle", "assignments"])
@pytest.mark.parametrize("body", ["text", "json-string", "array", "number", "boolean"])
def test_typed_agent_routes_refuse_wrong_shaped_success_once(operation, body):
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path))
        if body == "text":
            return httpx.Response(200, text="private-response")
        value = {"json-string": "private-response", "array": ["private-response"], "number": 7, "boolean": True}[body]
        return httpx.Response(200, json=value)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test") as sdk:
        client = sdk.ams_admin
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(handler))
        with pytest.raises(ValueError) as raised:
            if operation == "get":
                client.get_agent("agent")
            elif operation == "lifecycle":
                client.set_agent_lifecycle("agent", status="disabled", active=False)
            else:
                client.set_agent_assignments("agent", tool_ids=["tool"])
    assert str(raised.value) == "expected a JSON object for AgentConfig"
    assert calls == [("GET" if operation == "get" else "PUT", "/agents/agent")]
