"""Offline contracts for strict AMS tool catalog reads."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

TOOL = {
    "id": "tool/one",
    "name": "get_patient_profile",
    "description": "private description",
    "parameters": ["patient_id"],
    "input_schema": {"type": "object", "properties": {}},
    "read_only": True,
    "pip_operation": "get_patient_profile",
    "agent_type": "Application",
    "requires_confirmation": False,
    "required_scope": "patient.read",
    "audit_event": "patient.get_patient_profile",
    "connector": None,
    "connector_operation": None,
    "activity_label": "Reviewing your profile",
    "future_field": "ignored",
}

CONNECTOR_TOOL = TOOL | {
    "id": "impilo-get-device",
    "name": "impilo_get_device",
    "parameters": ["device_id"],
    "pip_operation": "",
    "connector": "impilo",
    "connector_operation": "get-device",
    "activity_label": "",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_tools_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import ToolsResource
    from healthcloud.models.ams_admin import Tool

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/tools"):
            return httpx.Response(200, json=[TOOL, CONNECTOR_TOOL])
        return httpx.Response(200, json=TOOL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.tools
        assert isinstance(resource, ToolsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("create", "update", "delete", "assign", "execute"))
        _attach(client, handler)

        tools = resource.list()
        tool = resource.get("tool/one")

        assert all(isinstance(item, Tool) for item in tools)
        assert tools[1].activity_label == ""
        assert tools[1].connector_operation == "get-device"
        assert tool.parameters == ["patient_id"]
        assert tool.input_schema == {"type": "object", "properties": {}}
        assert not hasattr(tool, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/tools",
        "https://ams.example.test/api/ams/tools/tool%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_tool_get_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.tools.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [TOOL | {"id": ""}],
        [TOOL | {"name": " "}],
        [TOOL | {"parameters": [7]}],
        [TOOL | {"input_schema": []}],
        [TOOL | {"read_only": 1}],
        [TOOL | {"requires_confirmation": "false"}],
        [TOOL | {"required_scope": ""}],
        [TOOL | {"activity_label": " "}],
        [{key: value for key, value in TOOL.items() if key != "audit_event"}],
    ],
)
def test_tool_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.tools.list()


@pytest.mark.parametrize(
    "body",
    [
        [],
        None,
        "tool",
        TOOL | {"description": None},
        TOOL | {"agent_type": ""},
        TOOL | {"connector": 7},
        TOOL | {"connector_operation": " "},
        TOOL | {"pip_operation": "", "connector": None, "connector_operation": None},
    ],
)
def test_tool_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.tools.get("tool")


def test_tool_model_accepts_complete_connector_routing_and_refuses_non_string_schema_keys():
    from healthcloud.models.ams_admin import Tool

    connector_tool = Tool.model_validate(
        TOOL
        | {
            "pip_operation": "",
            "connector": "impilo",
            "connector_operation": "get-patient",
        }
    )
    assert connector_tool.connector_operation == "get-patient"

    with pytest.raises(ValueError):
        Tool.model_validate(TOOL | {"input_schema": {7: "private-schema"}})
