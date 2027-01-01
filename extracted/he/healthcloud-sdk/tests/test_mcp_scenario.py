"""Synthetic transport coverage for the MCP patient-read protocol."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

import httpx
import pytest
from mcp.scenario import owned_sdk, run_scenario

from healthcloud.clients.mcp import MCPClient

PATIENT_ID = "synthetic-patient"
TOKEN = "synthetic-mcp-token"
PAYLOAD_MARKER = "synthetic-clinical-payload"
CONFIG = {
    "owned": True,
    "role": "patient",
    "read_only": True,
    "tenant_id": "synthetic-tenant",
    "patient_id": PATIENT_ID,
}
ENV = {
    "HC_MCP_ENVIRONMENT": "dev",
    "HC_MCP_FIXTURE": json.dumps(CONFIG),
    "HC_MCP_ACCESS_TOKEN": TOKEN,
}


@pytest.fixture(scope="module")
def services_checkout(pytestconfig):
    root = pytestconfig.rootpath
    return next(folder for folder in (root, *root.parents) if (folder / "contracts/generated").is_dir())


@pytest.fixture(scope="module")
def patient_operation(services_checkout):
    document = json.loads((services_checkout / "contracts/generated/patient/openapi.json").read_bytes())
    return document["paths"]["/patients"]["get"]


@pytest.fixture(scope="module")
def patient_binding(patient_operation):
    return next(
        binding
        for binding in patient_operation["x-healthcloud-codegen"]["mcp"]["bindings"]
        if binding["name"] == "get_patient"
    )


class ScenarioSdk:
    """Small owner around the real SDK client exercised by this scenario."""

    def __init__(self):
        self.mcp = MCPClient("dev")

    def set_access_token(self, value):
        self.mcp.set_access_token(value)

    def close(self):
        self.mcp.close()


def _response(request: httpx.Request, fault: str | tuple[int, str] | None, tool: dict):
    body = json.loads(request.content)
    method = body.get("method")
    if isinstance(fault, tuple) and (request.url.path == fault[1] or method == fault[1]):
        return httpx.Response(fault[0], json={"error": PAYLOAD_MARKER, "token": TOKEN})
    if method == "notifications/initialized":
        return httpx.Response(204)
    if method == "initialize":
        if fault == "initialize-rpc-error":
            return httpx.Response(
                200, json={"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32600, "message": PAYLOAD_MARKER}}
            )
        result = {
            "protocolVersion": "2025-03-26",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "synthetic", "version": "1"},
        }
        if fault == "missing-capabilities":
            result.pop("capabilities")
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": result})
    if method == "tools/list":
        tools = [] if fault == "missing-tool" else [tool]
        if fault == "duplicate-tool":
            tools = [tool, tool]
        if fault == "wrong-schema":
            tools = [{**tool, "inputSchema": {"type": "object", "properties": {"patient_id": {"type": "string"}}}}]
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": {"tools": tools}})
    if method == "tools/call":
        if fault == "call-rpc-error":
            return httpx.Response(
                200, json={"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32601, "message": PAYLOAD_MARKER}}
            )
        result = {
            "content": [{"type": "text", "text": json.dumps({"resourceType": "Patient", "id": PATIENT_ID})}],
            "isError": fault == "tool-error",
        }
        if fault == "wrong-tool-identity":
            result["content"][0]["text"] = json.dumps({"resourceType": "Patient", "id": "other-patient"})
        if fault == "wrong-resource-type":
            result["content"][0]["text"] = json.dumps({"resourceType": "Observation", "id": PATIENT_ID})
        if fault == "unrelated-id":
            result["content"][0]["text"] = json.dumps(
                {
                    "request": {"id": PATIENT_ID},
                    "patient": {"resourceType": "Patient", "id": "other-patient"},
                }
            )
        if fault == "malformed-content":
            result["content"] = [{"type": "text", "text": PAYLOAD_MARKER}]
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": result})
    return httpx.Response(404, json={})


@pytest.fixture
def transport(patient_binding):
    tool = {key: patient_binding[key] for key in ("name", "description", "inputSchema")}
    sdks: list[ScenarioSdk] = []
    requests: list[httpx.Request] = []

    def factory(fault=None):
        sdk = ScenarioSdk()

        def handler(request):
            requests.append(request)
            return _response(request, fault, tool)

        sdk.mcp.close()
        sdk.mcp._client = httpx.Client(transport=httpx.MockTransport(handler))
        sdks.append(sdk)
        return sdk

    yield factory, sdks, requests
    for sdk in sdks:
        sdk.close()


def execute(transport, fault=None, env=None):
    selected_env = env or ENV
    with owned_sdk(selected_env, lambda: transport[0](fault)) as fixture:
        run_scenario(*fixture, selected_env)


def test_mcp_outcome_and_wrong_state(transport):
    execute(transport)
    requests = transport[2]
    assert len(requests) == 4
    assert [request.url.path for request in requests] == ["/patient", "/patient", "/patient", "/patient"]
    rpc = [json.loads(request.content) for request in requests]
    assert [body["method"] for body in rpc] == ["initialize", "notifications/initialized", "tools/list", "tools/call"]
    assert rpc[-1]["params"] == {"name": "get_patient", "arguments": {}}
    assert "id" not in rpc[1]
    assert all(request.headers["authorization"] == "Bearer " + TOKEN for request in requests)
    assert all(sdk.mcp._client.is_closed for sdk in transport[1])


def test_get_patient_remains_a_patient_scoped_read_without_arguments(patient_operation, patient_binding):
    assert patient_operation["x-healthcloud-codegen"]["mcp"]["namespace"] == "patient"
    assert patient_operation["operationId"] == "patient.getPatient"
    assert patient_operation["security"] == [{"bearerAuth": []}]
    assert patient_operation["x-healthcloud-destructive"] is False
    assert patient_operation["x-healthcloud-allowed-pool-types"] == ["patient"]
    assert patient_binding.get("httpPath", "/patients") == "/patients"
    assert patient_binding["inputSchema"] == {"properties": {}, "type": "object"}


@pytest.mark.parametrize(
    "fault",
    [
        "initialize-rpc-error",
        "missing-capabilities",
        "missing-tool",
        "duplicate-tool",
        "wrong-schema",
        "call-rpc-error",
        "tool-error",
        "wrong-tool-identity",
        "wrong-resource-type",
        "unrelated-id",
        "malformed-content",
    ],
)
def test_mcp_wrong_state_fails(transport, fault):
    with pytest.raises(AssertionError, match="MCP patient read failed"):
        execute(transport, fault)


@pytest.mark.parametrize(
    "step",
    ["initialize", "notifications/initialized", "tools/list", "tools/call"],
)
@pytest.mark.parametrize("status", [401, 403, 503])
def test_mcp_failure_releases_owned_resources(transport, step, status):
    with pytest.raises(AssertionError, match="MCP patient read failed"):
        execute(transport, (status, step))
    assert all(sdk.mcp._client.is_closed for sdk in transport[1])


def test_mcp_fixture_lifecycle(transport, monkeypatch):
    sdk = transport[0]()
    original = sdk.close
    monkeypatch.setattr(sdk, "close", lambda: (_ for _ in ()).throw(RuntimeError(PAYLOAD_MARKER)))
    with pytest.raises(AssertionError, match="MCP cleanup failed"), owned_sdk(ENV, lambda: sdk):
        pass
    monkeypatch.setattr(sdk, "close", original)


@pytest.mark.parametrize(
    "key,value",
    [
        ("HC_MCP_ENVIRONMENT", "prod"),
        ("HC_MCP_ACCESS_TOKEN", ""),
        ("HC_MCP_ACCESS_TOKEN", "   "),
        ("HC_MCP_FIXTURE", "{}"),
        ("HC_MCP_FIXTURE", json.dumps({**CONFIG, "owned": False})),
        ("HC_MCP_FIXTURE", json.dumps({**CONFIG, "role": "provider"})),
        ("HC_MCP_FIXTURE", json.dumps({**CONFIG, "read_only": False})),
        ("HC_MCP_FIXTURE", json.dumps({**CONFIG, "tenant_id": ""})),
        ("HC_MCP_FIXTURE", json.dumps({**CONFIG, "patient_id": "bad/id"})),
    ],
)
def test_mcp_missing_configuration_fails_before_network(key, value):
    called = []
    with pytest.raises((AssertionError, ValueError)), owned_sdk({**ENV, key: value}, lambda: called.append(True)):
        pass
    assert not called


def test_mcp_diagnostics_are_redacted(transport, tmp_path):
    def exploding_factory():
        sdk = transport[0]()
        sdk.mcp._client = httpx.Client(
            transport=httpx.MockTransport(
                lambda _request: (_ for _ in ()).throw(httpx.ConnectError(TOKEN + PAYLOAD_MARKER))
            )
        )
        return sdk

    selected_env = {**ENV, "HC_INTEGRATION_REPORT_DIR": str(tmp_path)}
    with pytest.raises(AssertionError) as error, owned_sdk(selected_env, exploding_factory) as fixture:
        run_scenario(*fixture, selected_env)
    diagnostic = "".join(traceback.format_exception(error.value))
    journal = (tmp_path / "mcp-read.json").read_text(encoding="utf-8")
    assert all(marker not in diagnostic + journal for marker in (TOKEN, PAYLOAD_MARKER))


def test_mcp_patient_alias_remains_compatible(transport):
    sdk = transport[0]()
    sdk.set_access_token(TOKEN)
    try:
        response = sdk.mcp.patient(
            __import__("healthcloud.models.generated.mcp", fromlist=["JsonRpcRequest"]).JsonRpcRequest(
                method="initialize", params={}, id=88
            )
        )
        assert response.result.get("protocolVersion", response.result.get("protocol_version")) == "2025-03-26"
    finally:
        sdk.close()


def test_mcp_selection_and_native_results(tmp_path, services_checkout):
    root = services_checkout
    clean_env = dict(os.environ)
    for key in ("HC_MCP_ENVIRONMENT", "HC_MCP_FIXTURE"):
        clean_env.pop(key, None)
    clean_env.update({"HC_INTEGRATION_REPORT_DIR": str(tmp_path), "HC_MCP_ACCESS_TOKEN": TOKEN})
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, str(root / "integration-tests/python/mcp_integration.py")],
            cwd=root,
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 1
        assert TOKEN not in result.stdout + result.stderr
    reports = list(tmp_path.rglob("junit.xml"))
    assert len(reports) == 2
    for report in reports:
        suite = ET.parse(report).getroot()
        assert sum(int(item.get("failures", 0)) + int(item.get("errors", 0)) for item in suite) == 1
        assert TOKEN not in report.read_text(encoding="utf-8")
