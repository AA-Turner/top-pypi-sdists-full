from __future__ import annotations

from typing import Any

from agent_server.types import harness as HarnessType


def mcp_server_definition(
    config: HarnessType.MCPServerConfig,
) -> dict[str, Any]:
    if config.transport == "stdio":
        definition: dict[str, Any] = {
            "command": config.command,
            "args": list(config.args),
        }
        if config.env:
            definition["env"] = dict(config.env)
        if config.cwd is not None:
            definition["cwd"] = str(config.cwd)
        return definition
    definition = {
        "url": config.url,
        "transport": (
            "streamable-http"
            if config.transport == "streamable_http"
            else config.transport
        ),
    }
    if config.headers:
        definition["headers"] = dict(config.headers)
    return definition
