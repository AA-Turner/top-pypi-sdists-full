"""Hermetic contract tests for the SDK's MCP client, independent of any live gateway."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud.clients.mcp import MCPClient
from healthcloud.errors import HealthCloudHTTPError
from healthcloud.models.generated.mcp import ToolCallRequest


def _client(handler, access_token: str | None = "synthetic-token") -> tuple[MCPClient, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def recording(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    client = MCPClient("dev", access_token=access_token)
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(recording))
    return client, seen


def _rpc_result(request: httpx.Request, result: dict) -> httpx.Response:
    return httpx.Response(200, json={"jsonrpc": "2.0", "id": json.loads(request.content)["id"], "result": result})


def test_initialize_posts_a_json_rpc_request_to_the_audience_route():
    client, seen = _client(lambda r: _rpc_result(r, {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}}))
    response = client.initialize("patient")

    (request,) = seen
    body = json.loads(request.content)
    assert request.method == "POST" and request.url.path == "/patient"
    assert body["jsonrpc"] == "2.0" and body["method"] == "initialize" and body["id"] == 1
    assert request.headers["Authorization"] == "Bearer synthetic-token"
    # The client normalizes result keys to snake_case (the MCP wire format is camelCase).
    assert response.result["protocol_version"] == "2025-03-26"
    assert response.error is None


def test_notification_has_no_id_and_accepts_an_empty_204():
    client, seen = _client(lambda r: httpx.Response(204))
    assert client.notify_initialized("patient") is None

    body = json.loads(seen[0].content)
    assert body["method"] == "notifications/initialized"
    assert "id" not in body


def test_handshake_is_initialize_then_initialized_then_tools_list_then_tools_call():
    def handler(request):
        method = json.loads(request.content)["method"]
        if method == "notifications/initialized":
            return httpx.Response(204)
        if method == "tools/call":
            return _rpc_result(request, {"content": [{"type": "text", "text": "{}"}], "isError": False})
        return _rpc_result(request, {"tools": []} if method == "tools/list" else {"capabilities": {}})

    client, seen = _client(handler)
    client.initialize("patient")
    client.notify_initialized("patient")
    client.list_tools("patient")
    client.call_tool("patient", ToolCallRequest(name="get_patient", arguments={}))

    assert [json.loads(r.content)["method"] for r in seen] == [
        "initialize",
        "notifications/initialized",
        "tools/list",
        "tools/call",
    ]


def test_list_tools_preserves_optional_annotations():
    descriptor = {
        "name": "create_delivery_order",
        "description": "Order a delivery.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"destructiveHint": True},
    }
    client, _ = _client(lambda request: _rpc_result(request, {"tools": [descriptor]}))
    assert client.list_tools("patient").result["tools"][0]["annotations"] == {"destructive_hint": True}


def test_call_tool_sends_the_name_and_arguments_and_the_given_request_id():
    client, seen = _client(lambda r: _rpc_result(r, {"content": [], "isError": False}))
    client.call_tool("fieldagent", ToolCallRequest(name="get_patient", arguments={"patient_id": "p1"}), id=7)

    (request,) = seen
    body = json.loads(request.content)
    assert request.url.path == "/fieldagent"
    assert body["method"] == "tools/call" and body["id"] == 7
    assert body["params"] == {"name": "get_patient", "arguments": {"patient_id": "p1"}}


@pytest.mark.parametrize("audience", ["patient", "fieldagent", "person"])
def test_each_audience_wrapper_targets_its_own_route(audience):
    client, seen = _client(lambda r: _rpc_result(r, {}))
    from healthcloud.models.generated.mcp import JsonRpcRequest

    getattr(client, audience)(JsonRpcRequest(method="tools/list", params={}, id=2))
    assert seen[0].url.path == f"/{audience}"


def test_json_rpc_error_is_returned_not_raised():
    def handler(request):
        return httpx.Response(
            200, json={"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found"}}
        )

    client, _ = _client(handler)
    response = client.initialize("patient")
    assert response.result is None
    assert response.error is not None and response.error["code"] == -32601


def test_http_failure_keeps_status_without_a_protocol_envelope():
    client, _ = _client(lambda r: httpx.Response(500, json={"error": "Internal Server Error"}))
    with pytest.raises(HealthCloudHTTPError) as raised:
        client.initialize("patient")
    assert str(raised.value) == "HTTP 500"
    assert raised.value.parsed_body == {"status": 500}


def test_no_authorization_header_is_sent_without_a_token():
    client, seen = _client(lambda r: _rpc_result(r, {}), access_token=None)
    client.initialize("patient")
    assert "Authorization" not in seen[0].headers
