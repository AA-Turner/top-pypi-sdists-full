from __future__ import annotations

from typing import Any

from agent_server.types import harness as HarnessType


def mcp_server_definition(
    config: HarnessType.MCPServerConfig,
) -> dict[str, Any]:
    if config.transport == "stdio":
        definition: dict[str, Any] = {
            "type": "local",
            "command": [config.command, *config.args],
            "codemode": False,
        }
        if config.env:
            definition["environment"] = dict(config.env)
        if config.cwd is not None:
            definition["cwd"] = str(config.cwd)
        return definition
    if config.transport == "sse":
        raise ValueError("OpenCode 2.x does not support legacy SSE MCP transport")
    definition = {"type": "remote", "url": config.url, "oauth": False, "codemode": False}
    if config.headers:
        definition["headers"] = dict(config.headers)
    return definition
