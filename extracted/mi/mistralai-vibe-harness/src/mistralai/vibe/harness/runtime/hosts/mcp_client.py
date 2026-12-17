"""The MCP SDK's client stack, which the HTTP adapter imports where it opens a session.

`import mcp` loads the SDK's client and server stack (on MCP 2.3, about 200 modules a local run
does not otherwise load). A Runtime that reaches no MCP source never needs it, so
`runtime.hosts.mcp` holds only the wire types and the cap, and this module, imported where a
session opens, holds the client: `McpClientSession` and the SDK's `streamable_http_client`.
"""

import importlib
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, cast

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import ValidationError

from ..logging import get_logger
from .mcp import MCP_2, mcp_types

_logger = get_logger(__name__)


class McpClientSession(ClientSession):
    """An MCP `ClientSession` that lists a tool whose input schema is not an object, as MCP 1.

    MCP 2 checks a `tools/list` result against the negotiated protocol version, such as that each
    tool's input schema has type "object": one tool that fails the check fails the whole listing,
    and every call, since `call_tool` lists the tools again to learn a tool's output schema. MCP 1
    accepts such a tool and leaves it to the caller. On MCP 2, this session takes each tool that
    the negotiated version rejects out of the result before the SDK checks it, so the other tools
    list and run. `list_tools` then returns a tool whose only defect is its input schema's root
    `type`, absent or not "object", at its place in the server's list, as MCP 1 does: the Runtime
    leaves it out with its notice, as on MCP 1. A call of that tool runs too, with no listing
    after it. A tool rejected for anything else, such as a `required` that is not a list, stays
    out, with an `mcp_listed_tool_left_out` warning: put back, its schema would fail the
    completion request that offers it.

    The constructor takes the arguments of both SDKs' sessions by name, after the stream pair and
    session read timeout. On MCP 2, a listing before `initialize` is checked as the SDK checks it:
    there is no negotiated version to check each tool against.
    """

    def __init__(
        self,
        read_stream: Any,
        write_stream: Any,
        read_timeout_seconds: Any = None,
        **options: Any,
    ) -> None:
        # shortcut: the names of the tools `list_tools` put back, kept as MCP 2's private
        # `ClientSession._tool_output_schemas` keeps its cache (`_absorb_tool_listing`): a page
        # adds to it and a full listing replaces it. Drop this mirror, the dispatcher and
        # `validate_tool_result` below once MCP lists with per-tool tolerance itself (an
        # upstream ask: leave out, or keep unchecked, a tool the negotiated version rejects
        # rather than fail the whole `tools/list`).
        self._left_out_tool_names: set[str] = set()
        options["read_timeout_seconds"] = read_timeout_seconds
        if MCP_2:
            # `Any`: MCP 1's session, which the type checker reads, has no `protocol_version`.
            session: Any = self
            options["dispatcher"] = _ToolListingDispatcher(
                read_stream, write_stream, protocol_version=lambda: session.protocol_version
            )
        else:
            options |= {"read_stream": read_stream, "write_stream": write_stream}
        super().__init__(**options)

    # The SDKs differ: MCP 1 also takes a positional cursor.
    async def list_tools(self, *args: Any, **kwargs: Any) -> mcp_types.ListToolsResult:
        listing = _ToolListing()
        token = _TOOL_LISTING.set(listing)
        try:
            result = await super().list_tools(*args, **kwargs)
        finally:
            _TOOL_LISTING.reset(token)
        # Only its root `type` failed, so the version-free model, which takes any schema, reads it.
        left_out = [
            (index, mcp_types.Tool.model_validate(tool)) for index, tool in listing.left_out
        ]
        # In the server's order, each at its place among the tools the SDK kept.
        for index, tool in left_out:
            result.tools.insert(index, tool)
        names = {tool.name for _, tool in left_out}
        # MCP 2's names, which only it needs: MCP 1 leaves no tool out. As the SDK's own cache of
        # output schemas, a page adds to what earlier pages left out and a full listing replaces it.
        cursor = getattr(kwargs.get("params"), "cursor", None)
        if cursor is None and getattr(result, "next_cursor", None) is None:
            self._left_out_tool_names = names
        else:
            kept = {tool.name for tool in result.tools} - names
            self._left_out_tool_names = (self._left_out_tool_names - kept) | names
        return result

    # MCP 2 only: MCP 1 names its check `_validate_tool_result`.
    async def validate_tool_result(self, name: str, result: Any) -> None:
        # MCP 2 lists the tools again to check the result of a tool its listing left out. That
        # listing comes after the tool ran: when it fails, a tool that ran would read as failed.
        if name not in self._left_out_tool_names:
            await cast(Any, super()).validate_tool_result(name, result)


@dataclass
class _ToolListing:
    """The tools one `tools/list` request left out of the SDK's check for `list_tools` to put
    back, each with its index in the server's list less the tools dropped before it."""

    left_out: list[tuple[int, Any]] = field(default_factory=list)


# The listing of the running `McpClientSession.list_tools`. The request runs in the caller's task,
# so concurrent listings each see their own. A `tools/list` sent another way drops the tools the
# negotiated version rejects.
_TOOL_LISTING: ContextVar[_ToolListing] = ContextVar("mcp_tool_listing")

if MCP_2:
    _JSONRPCDispatcher: Any = importlib.import_module(
        "mcp.shared.jsonrpc_dispatcher"
    ).JSONRPCDispatcher
    _MCP_METHODS: Any = importlib.import_module("mcp_types.methods")
else:
    _JSONRPCDispatcher = object

# Where a tool's only defect lies for the tool to be put back: its input schema's root `type`.
_INPUT_SCHEMA_TYPE = ("inputSchema", "type")


class _ToolListingDispatcher(_JSONRPCDispatcher):
    """MCP 2's JSON-RPC dispatcher, which takes the tools that the negotiated protocol version
    rejects out of a `tools/list` result before the session checks the result, and logs each
    that `McpClientSession.list_tools` does not put back."""

    def __init__(
        self,
        read_stream: Any,
        write_stream: Any,
        *,
        protocol_version: Callable[[], str | None],
    ) -> None:
        super().__init__(read_stream, write_stream)
        self._negotiated_tools_version = protocol_version

    async def send_raw_request(self, method: str, *args: Any, **kwargs: Any) -> dict[str, Any]:
        result: dict[str, Any] = await super().send_raw_request(method, *args, **kwargs)
        tools = result.get("tools")
        version = self._negotiated_tools_version()
        # Before `initialize`, the session checks the result against a version of its choosing.
        if method != "tools/list" or not isinstance(tools, list) or version is None:
            return result
        # One check of the whole result, as the SDK's own: its errors name the tools that fail.
        try:
            _MCP_METHODS.validate_server_result(method, version, result)
        except ValidationError as error:
            defects = _defects_by_tool(error)
        else:
            return result
        # The rest of the result failed too: the SDK fails the listing, as it does without this.
        if defects is None:
            return result
        listing = _TOOL_LISTING.get(_ToolListing())
        dropped = 0
        for index, tool_defects in sorted(defects.items()):
            if {path for path, _ in tool_defects} == {_INPUT_SCHEMA_TYPE}:
                # Its place among the tools `list_tools` returns, which the dropped ones are not.
                listing.left_out.append((index - dropped, tools[index]))
            else:
                _log_left_out_tool(tools[index], index, version, tool_defects)
                dropped += 1
        return {**result, "tools": [tool for i, tool in enumerate(tools) if i not in defects]}


def _defects_by_tool(error: ValidationError) -> dict[int, set[tuple[tuple[Any, ...], str]]] | None:
    """Each failing tool's defects, by its index: their path in the tool and error type. None when
    the result fails outside its tools too."""

    defects: dict[int, set[tuple[tuple[Any, ...], str]]] = {}
    # Without the input: a defect can quote a large value, and the log names paths only.
    for detail in error.errors(include_url=False, include_context=False, include_input=False):
        match detail["loc"]:
            case ("tools", int(index), *path):
                defects.setdefault(index, set()).add((tuple(path), detail["type"]))
            case _:
                return None
    return defects


def _log_left_out_tool(
    tool: Any, index: int, version: str, defects: set[tuple[tuple[Any, ...], str]]
) -> None:
    name = tool.get("name") if isinstance(tool, dict) else None
    _logger.warning(
        "mcp_listed_tool_left_out",
        tool=name if isinstance(name, str) else None,
        index=index,
        protocol_version=version,
        defects=sorted(".".join(map(str, path)) + f": {kind}" for path, kind in defects),
    )


__all__ = ["McpClientSession", "streamable_http_client"]
