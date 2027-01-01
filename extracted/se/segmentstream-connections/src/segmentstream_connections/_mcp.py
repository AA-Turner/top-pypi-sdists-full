"""MCP APIs: a connection API that is a remote MCP server, with the tools a workspace allows."""

import re
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    PrivateAttr,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidatorFunctionWrapHandler,
    field_validator,
    model_validator,
)

from segmentstream_connections._http_configuration import validate_http_api_url

# snake_case, so that `<toolset>:<tool>` is a valid ontology permission.
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
_MAXIMUM_TOOL_NAME_LENGTH = 64
_MAXIMUM_TOOLS = 100
_FIXED_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
_MAXIMUM_FIXED_VALUES = 16
_MAXIMUM_FIXED_STRING_LENGTH = 1024
_MAXIMUM_SAFE_INTEGER = 2**53 - 1

FixedValue = StrictStr | StrictBool | StrictInt


class McpTool(BaseModel):
    """One tool of an MCP server that the workspace allows, with the arguments it fixes.

    Declare it with `McpTool.read(...)` for a tool that only reads, or `McpTool.write(...)` for
    any other. Keyword arguments are fixed values: SegmentStream refuses a call of the tool whose
    arguments do not carry exactly these values, and the ontology removes them from the input the
    model sees. ``McpTool.write(method="create", owner="o", repo="r")`` can only create, in one
    repository.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    access: Literal["read", "write"]
    fixed: dict[str, FixedValue] = {}

    @classmethod
    def read(cls, **fixed: str | bool | int) -> "McpTool":
        """A tool that only reads; with a read-only connection, the only kind that may be called."""
        return cls(access="read", fixed=fixed)

    @classmethod
    def write(cls, **fixed: str | bool | int) -> "McpTool":
        """A tool that may change something at the provider."""
        return cls(access="write", fixed=fixed)

    @field_validator("fixed", mode="before")
    @classmethod
    def validate_fixed(cls, value: object) -> object:
        if not isinstance(value, Mapping):
            raise ValueError("fixed values must be a mapping of argument names to values")
        if len(value) > _MAXIMUM_FIXED_VALUES:
            raise ValueError(f"an MCP tool may fix at most {_MAXIMUM_FIXED_VALUES} arguments")
        for name, item in value.items():
            if not isinstance(name, str) or _FIXED_NAME.fullmatch(name) is None:
                raise ValueError(f"fixed argument name {name!r} is invalid")
            if not _is_fixed_value(item):
                raise ValueError(
                    f"fixed argument {name!r} must be a string of at most "
                    f"{_MAXIMUM_FIXED_STRING_LENGTH} characters, an integer of at most 2**53 - 1 "
                    "in magnitude (write a larger or fractional value as a string) or a boolean"
                )
        return dict(value)


def _is_fixed_value(value: object) -> bool:
    if isinstance(value, str):
        # Counted as JavaScript does, so that the platform reads the same length.
        return len(value.encode("utf-16-le")) // 2 <= _MAXIMUM_FIXED_STRING_LENGTH
    if isinstance(value, bool):
        return True
    # The platform reads these values as JavaScript numbers, which hold integers exactly only up to
    # 2**53 - 1: a larger one, or a fraction, could be rounded and the call bound to another value.
    return isinstance(value, int) and abs(value) <= _MAXIMUM_SAFE_INTEGER


class McpApi(BaseModel):
    """A connection API that is a remote MCP server (Streamable HTTP), with its allowed tools.

    Use it as a value of a connection's `apis`: ``apis={"mcp": McpApi(url, tools={...})}``. The
    URL is validated like any API's and stays in `connection.apis`; the declaration is in
    `connection.mcp`. Name each tool as the server does. SegmentStream calls only these tools,
    with their fixed values, and a read-only connection only its read tools.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    url: str
    tools: dict[str, McpTool]

    def __init__(self, url: str, /, *, tools: Mapping[str, McpTool]) -> None:
        super().__init__(url=url, tools=tools)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        # Validated like any API, but kept exactly: an MCP server answers at its endpoint, which
        # a REST base's added slash could change (`/mcp` is not `/mcp/`).
        validate_http_api_url(value)
        return value

    @field_validator("tools", mode="before")
    @classmethod
    def validate_tools(cls, value: object) -> object:
        if not isinstance(value, Mapping):
            raise ValueError("tools must be a mapping of tool names to McpTool declarations")
        if not 1 <= len(value) <= _MAXIMUM_TOOLS:
            raise ValueError(f"an MCP API must allow 1 to {_MAXIMUM_TOOLS} tools")
        for name in value:
            if (
                not isinstance(name, str)
                or len(name) > _MAXIMUM_TOOL_NAME_LENGTH
                or _TOOL_NAME.fullmatch(name) is None
            ):
                raise ValueError(
                    f"MCP tool name {name!r} must be snake_case of at most "
                    f"{_MAXIMUM_TOOL_NAME_LENGTH} characters, such as search_code"
                )
        return dict(value)


class HttpApis(BaseModel):
    """The `apis` of an HTTP connection, whose values may be URLs or `McpApi` declarations.

    `apis` keeps only URLs, so every reader of it is unchanged; `mcp` holds the MCP declarations.
    """

    _mcp: dict[str, McpApi] = PrivateAttr(default_factory=dict)

    @model_validator(mode="wrap")
    @classmethod
    def separate_mcp_apis(cls, data: Any, handler: ValidatorFunctionWrapHandler) -> Any:
        mcp: dict[str, McpApi] = {}
        if isinstance(data, Mapping) and isinstance(data.get("apis"), Mapping):
            apis: dict[object, object] = {}
            for name, value in data["apis"].items():
                if isinstance(value, McpApi):
                    mcp[name] = value
                    apis[name] = value.url
                else:
                    apis[name] = value
            data = {**data, "apis": apis}
        connection = handler(data)
        if mcp:
            connection._mcp = mcp
            # The connection normalizes its APIs as REST bases; an MCP endpoint stays as declared.
            for name, api in mcp.items():
                connection.apis[name] = api.url
        return connection

    @property
    def mcp(self) -> dict[str, McpApi]:
        """The declared MCP APIs by API name; empty when the connection declares none."""
        return dict(self._mcp)


def mcp_manifest(mcp: Mapping[str, McpApi]) -> dict[str, object]:
    """The connections manifest's `mcp` value: per MCP API, each tool's access and fixed values."""
    return {
        name: {
            "tools": {
                tool: {"access": declaration.access, "fixed": dict(declaration.fixed)}
                for tool, declaration in api.tools.items()
            }
        }
        for name, api in mcp.items()
    }
