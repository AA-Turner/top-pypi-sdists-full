from __future__ import annotations

import json
import re
from typing import Any, Mapping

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
        return definition
    definition = {"url": config.url}
    if config.headers:
        definition["http_headers"] = dict(config.headers)
    return definition


def config_arguments(config: Mapping[str, Any]) -> list[str]:
    arguments: list[str] = []

    def visit(prefix: str, value: Any) -> None:
        if isinstance(value, Mapping):
            for key, child in value.items():
                segment = (
                    str(key)
                    if re.fullmatch(r"[A-Za-z0-9_-]+", str(key))
                    else json.dumps(str(key), ensure_ascii=False)
                )
                visit("%s.%s" % (prefix, segment) if prefix else segment, child)
            return
        arguments.extend(["--config", "%s=%s" % (prefix, _toml_value(value))])

    visit("", config)
    return arguments


def _toml_value(value: Any) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (list, tuple)):
        return "[%s]" % ", ".join(_toml_value(item) for item in value)
    raise TypeError("Unsupported Codex config value: %r" % (value,))
