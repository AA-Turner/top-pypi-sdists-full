"""Configured read-only MCP patient protocol scenario."""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from healthcloud import HCSDK
from healthcloud.models.generated.mcp import ToolCallRequest


def require(condition: object, message: str) -> None:
    __tracebackhide__ = True
    if not condition:
        raise AssertionError(message)


def load_config(env: dict[str, str]) -> dict[str, Any]:
    __tracebackhide__ = True
    require(env.get("HC_MCP_ENVIRONMENT") in {"dev", "uat"}, "Select an allowed MCP environment")
    try:
        config = json.loads(env.get("HC_MCP_FIXTURE", ""))
    except TypeError, ValueError:
        raise ValueError("HC_MCP_FIXTURE must contain fixture JSON") from None
    require(isinstance(config, dict), "HC_MCP_FIXTURE must be an object")
    require(
        config.get("owned") is True and config.get("role") == "patient" and config.get("read_only") is True,
        "MCP smoke requires an owned read-only patient fixture",
    )
    for key in ("tenant_id", "patient_id"):
        require(isinstance(config.get(key), str) and config[key].strip(), "Fixture requires " + key)
        require(re.fullmatch(r"[A-Za-z0-9.-]{1,128}", config[key]), "Fixture has invalid " + key)
    token = env.get("HC_MCP_ACCESS_TOKEN")
    require(isinstance(token, str) and token.strip(), "HC_MCP_ACCESS_TOKEN is required")
    return config


@contextmanager
def owned_sdk(env: dict[str, str], factory=None):
    """Validate before construction and close every Python SDK client on every path."""
    config = load_config(env)
    sdk = None
    try:
        sdk = factory() if factory else HCSDK(environment=env["HC_MCP_ENVIRONMENT"], tenant_id=config["tenant_id"])
        yield sdk, config
    finally:
        if sdk is not None:
            try:
                sdk.close()
            except Exception:  # noqa: BLE001 - cleanup failure must replace scenario success.
                raise AssertionError("MCP cleanup failed") from None


def _rpc_result(response: Any, operation: str) -> dict[str, Any]:
    require(response is not None and not getattr(response, "error", None), operation + " returned JSON-RPC error")
    result = getattr(response, "result", None)
    require(isinstance(result, dict), operation + " returned malformed result")
    return result


def _patient_resources(value: Any) -> list[dict[str, Any]]:
    patients: list[dict[str, Any]] = []
    if isinstance(value, dict):
        resource_type = value.get("resourceType", value.get("resource_type"))
        if resource_type == "Patient":
            patients.append(value)
        for item in value.values():
            patients.extend(_patient_resources(item))
    elif isinstance(value, list):
        for item in value:
            patients.extend(_patient_resources(item))
    return patients


def _tool_payload(result: dict[str, Any]) -> Any:
    is_error = result.get("isError", result.get("is_error", False))
    require(is_error is False, "get_patient returned a tool error")
    content = result.get("content")
    require(isinstance(content, list) and content, "get_patient returned no content")
    decoded = []
    for block in content:
        if not isinstance(block, dict) or block.get("type") != "text" or not isinstance(block.get("text"), str):
            continue
        try:
            decoded.append(json.loads(block["text"]))
        except ValueError:
            continue
    require(decoded, "get_patient returned no JSON content")
    return decoded


def _write_journal(config: dict[str, Any], outcome: str, env: dict[str, str]) -> None:
    directory = env.get("HC_INTEGRATION_REPORT_DIR")
    if not directory:
        return
    target = Path(directory) / "mcp-read.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {"tenant_id": config["tenant_id"], "patient_id": config["patient_id"], "mutations": 0, "outcome": outcome}
        ),
        encoding="utf-8",
    )


def run_scenario(sdk: HCSDK, config: dict[str, Any], env: dict[str, str]) -> None:
    """Run only the named read protocol and emit bounded diagnostics."""
    __tracebackhide__ = True
    try:
        # OIDC token passthrough (there is no password /auth/login). The old
        # login fhir_patient_id check is covered by get_patient below, which
        # must return exactly the configured patient.
        sdk.set_access_token(env["HC_MCP_ACCESS_TOKEN"].strip())

        initialized = _rpc_result(sdk.mcp.initialize("patient"), "initialize")
        protocol = initialized.get("protocolVersion", initialized.get("protocol_version"))
        require(isinstance(protocol, str) and protocol, "initialize omitted negotiated protocol")
        require(isinstance(initialized.get("capabilities"), dict), "initialize omitted capabilities")

        sdk.mcp.notify_initialized("patient")

        discovery = _rpc_result(sdk.mcp.list_tools("patient"), "tools/list")
        tools = discovery.get("tools")
        require(isinstance(tools, list), "tools/list omitted tools")
        matches = [tool for tool in tools if isinstance(tool, dict) and tool.get("name") == "get_patient"]
        require(len(matches) == 1, "tools/list must contain exactly one get_patient tool")
        schema = matches[0].get("inputSchema", matches[0].get("input_schema"))
        require(isinstance(schema, dict) and schema.get("type") == "object", "get_patient input schema is malformed")
        require(schema.get("properties") == {}, "get_patient must accept empty arguments")

        call = _rpc_result(
            sdk.mcp.call_tool("patient", ToolCallRequest(name="get_patient", arguments={})),
            "tools/call",
        )
        patients = _patient_resources(_tool_payload(call))
        require(len(patients) == 1, "get_patient must return exactly one FHIR Patient resource")
        require(patients[0].get("id") == config["patient_id"], "get_patient did not identify the configured patient")
        _write_journal(config, "verified-read-only", env)
    except Exception:  # noqa: BLE001 - never expose credentials or clinical response payloads.
        _write_journal(config, "failed-read-only", env)
        raise AssertionError("MCP patient read failed: protocol validation") from None
