from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from ..base import ApiModel


@dataclass
class JsonRpcRequest(ApiModel):
    method: str
    params: dict[str, Any] = field(default_factory=dict)
    id: int = 1
    jsonrpc: str = "2.0"


@dataclass
class JsonRpcResponse(ApiModel):
    id: int
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[Any] = None


@dataclass
class ToolCallRequest(ApiModel):
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


# One literal per audience POST route in contracts/generated/mcp/openapi.json.
McpAudience = Literal[
    "appointments",
    "connectors",
    "diagnostics",
    "ehr",
    "fieldagent",
    "graph",
    "patient",
    "person",
    "provider",
    "telehealth",
    "tenantadmin",
    "vitals",
]
