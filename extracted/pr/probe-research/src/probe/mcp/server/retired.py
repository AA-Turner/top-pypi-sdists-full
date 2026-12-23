"""answer a retired tool name with what replaced it instead of a 404."""

from __future__ import annotations
import json
from typing import Any

import anyio
import anyio.to_thread
from mcp.types import CallToolResult, TextContent
from ...foundation.mcp_sdk.mcp_sdk import BaseServer, HttpOptions, ToolError, is_error, make_http_app, make_server_kwargs
from ..delivery import accounting
from ..generated.views import MOVED_VIEW_CALLS, RENAMED_TOOL_CALLS
from ...foundation.token_budget.token_budget import (
    MAX_TOKENS,
    MIN_TOKENS,
    Budget,
    InvalidBudget,
    TokenizerUnavailable,
    cap_to_range,
    count_tokens,
    serialize,
)
from probe.mcp.server.limits import _limiters
from probe.mcp.server.list_args import get_string_lists, set_string_form, to_one_item_lists
from probe.mcp.server.tool_runner import _bounded_error_text


#: Names this server used to answer to, and the call that replaces each.
#:
#: These are NOT registered as tools. A registered stub would answer the problem
#: it exists for -- a caller holding a stale tool list -- at the cost of putting
#: six dead names into the `tools/list` of every NEW session forever, and tool
#: descriptions are context every session pays for whether or not it needs them.
#: `_RetiringMCP` below intercepts the CALL instead, so the guidance reaches the
#: only caller who asks for it and nobody else carries it.
#:
#: WHY A MESSAGE AND NOT AN ALIAS. An alias that quietly forwards keeps the old
#: vocabulary working, which means it keeps being used, which means the rename
#: never finishes -- and the previous three aliases (`get_metrics_grouped`,
#: `get_run_coordinates`, `export_metric_points`) are the evidence: they lived a
#: release and had to be deleted by hand anyway. A refusal that says exactly what
#: to call instead costs the caller one turn and ends the migration.
_RETIRED_TOOLS: dict[str, str] = {
    "browse_research": "browse",
    "get_entity": "entity",
    "read_metrics": "metrics",
    "get_metrics_grouped": 'metrics(mode="grouped", ...)',
    "get_run_coordinates": 'metrics(mode="coordinates", ...)',
    "export_metric_points": 'metrics(mode="points", ...)',
    # 2026-10-08: renamed outright, no alias (Richard's call). A refusal is not
    # an alias: the old name stays unlisted and never runs; its caller is told.
    "search_knowledge": "search",
    # From the backend's one rename table, which the assistant's history replays too (empty since 2026-12-18).
    **RENAMED_TOOL_CALLS,
}


def _retired_tool_message(name: str) -> str:
    """What a caller of a retired name is told.

    It names the replacement FIRST, because that is the only line an agent needs
    to recover inside the same turn. The reconnect instruction is second and is
    the one that actually matters for the common case: the tool list a session
    fetched at `initialize` is a snapshot, so a session that connected before the
    rename cannot see the new name no matter how current its installed package
    is. Telling that caller to upgrade would send them to fix the wrong thing.
    """
    replacement = _RETIRED_TOOLS[name]
    return (
        f"`{name}` no longer exists. Call `{replacement}` instead.\n\n"
        "If that name is not in your tool list, the list is from before the "
        "rename -- reconnect this MCP server (restarting the session is enough) "
        "and it will be there. If your SKILL text still names the old tools, "
        "upgrade with `pip install -U probe-research`."
    )


def _build_moved_view_message(name: str, view: str) -> str:
    """What a caller of a view that moved to another tool or name (2026-12-18, the backend's `MOVED_VIEWS`) is told:
    the call to make first, then why it may not see that tool yet."""
    return (
        f"`{name}` view `{view}` moved. Call `{MOVED_VIEW_CALLS[name][view]}` instead.\n\n"
        "If that tool is not in your tool list, the list is from before the move -- reconnect this MCP server "
        "(restarting the session is enough) and it will be there."
    )


class _RetiringMCP(BaseServer):
    """An MCP server (FastMCP on mcp 1.x, MCPServer on 2.x) that answers a retired name with instructions instead of a 404.

    Both majors dispatch `tools/call` to the bound `self.call_tool`, so overriding it here is enough
    (1.x binds it in `_setup_handlers`, 2.x calls it from `_handle_call_tool`).

    The default answer for an unregistered name is `Unknown tool: <name>`, which
    tells an agent that something is wrong and nothing about what to do next. The
    agent's usual recovery from that is to try a neighbouring name or give up,
    and a rename is the one failure where the correct next call is knowable
    exactly.
    """

    def add_tool(self, fn: Any, **kwargs: Any) -> None:
        # The transport has one canonical text channel, including future tools.
        # Leaving an inferred output schema would require a structured duplicate.
        kwargs["structured_output"] = False
        super().add_tool(fn, **kwargs)
        # An argument the schema does not declare must be REFUSED, not dropped:
        # pydantic's default silently discards extras, so an invented parameter
        # returns a confident answer to a different question (a lazy-loading
        # agent that never read the schema believed browse took `query`).
        # additionalProperties=false lets strict clients reject before the wire;
        # the registry backs the server-side check in call_tool for the rest.
        tool_name = kwargs.get("name") or fn.__name__
        tool = self._tool_manager.get_tool(tool_name)
        if tool is not None:
            tool.parameters["additionalProperties"] = False
            self._declared_params[tool_name] = frozenset(tool.parameters.get("properties", {}))
            self._string_lists[tool_name] = get_string_lists(tool.parameters)
            set_string_form(tool.parameters, self._string_lists[tool_name])

    _declared_params: dict[str, frozenset[str]]
    #: Per tool, the list-of-strings parameters that also take one bare string (`list_args.py`).
    _string_lists: dict[str, frozenset[str]]

    #: How the hosted streamable-HTTP app serves (`http_app`).
    http: HttpOptions

    def __init__(self, name: str, *, instructions: str, http: HttpOptions) -> None:
        self._declared_params = {}
        self._string_lists = {}
        self.http = http
        super().__init__(name, instructions=instructions, **make_server_kwargs(http))

    def make_http_app(self, path: str) -> Any:
        """The streamable-HTTP ASGI app, mounted at `path`."""
        return make_http_app(self, self.http, path)

    async def call_tool(  # type: ignore[override]
        self, name: str, arguments: dict[str, Any], *context: Any
    ) -> CallToolResult:
        budget = Budget(512)
        is_checked = False  # past this server's own argument checks
        if name in self._declared_params:
            # A registered name only (never the caller's text): a call refused below is counted too.
            accounting.note_tool(name)
        try:
            # First, before the `refs` check and FastMCP's JSON pre-parse ("null" stays the string "null").
            arguments = to_one_item_lists(arguments, self._string_lists.get(name, frozenset()))
            # Capped as the tool's own `TokenBudget` caps it: an over-ask is the most there is.
            budget = Budget(cap_to_range(arguments.get("token_budget", 2000), MIN_TOKENS, MAX_TOKENS))
            if name == "entity":
                refs = arguments.get("refs")
                if not isinstance(refs, list) or not 1 <= len(refs) <= 20:
                    raise InvalidBudget(
                        'refs must be a LIST of 1-20 addresses such as ["run:<slug>", "paper:<uuid>"] '
                        "('ref' is browse's parameter; entity takes refs)"
                    )
                if any(not isinstance(ref, str) or not 1 <= len(ref) <= 256 for ref in refs):
                    raise InvalidBudget("Each reference must be a string of 1 to 256 characters")
            if name in _RETIRED_TOOLS:
                raise ToolError(_retired_tool_message(name))
            # Before the view enum check, which would name no replacement (O4).
            view = arguments.get("view")
            if isinstance(view, str) and view in MOVED_VIEW_CALLS.get(name, {}):
                raise ToolError(_build_moved_view_message(name, view))
            declared = self._declared_params.get(name)
            # token_budget is consumed by this wrapper for every tool, so a
            # future tool that does not declare it still gets bounded delivery.
            if declared is not None and not (declared | {"token_budget"}).issuperset(arguments):
                unknown = ", ".join(sorted(set(arguments) - declared - {"token_budget"}))
                raise ToolError(
                    f"{name} got unknown argument(s): {unknown} -- "
                    f"its parameters are: {', '.join(sorted(declared))}"
                )
            is_checked = True
            # 2.x passes the request's `context` on; 1.x builds its own.
            result = await super().call_tool(name, arguments, *context)
            _, permits = _limiters()

            def final_text() -> list[TextContent]:
                if isinstance(result, CallToolResult):
                    content = result.content
                    if is_error(result):
                        raise ToolError(
                            "Tool read failed; retry only after correcting the source error."
                        )
                else:
                    content = result[0] if isinstance(result, tuple) else result
                if not isinstance(content, (list, tuple)) or len(content) != 1:
                    raise ToolError("response_too_large: unexpected content; narrow the read.")
                block = content[0]
                if not isinstance(block, TextContent):
                    raise ToolError("Unsupported tool content; request a text read.")
                # A newly registered tool may not use _tool. The final boundary
                # still enforces its actual text; no structured duplicate escapes.
                try:
                    parsed = json.loads(block.text)
                except (ValueError, TypeError):
                    parsed = {"data": block.text}
                text = serialize(parsed)
                text_bytes = len(text.encode("utf-8"))
                if text_bytes > budget.byte_limit:
                    accounting.record_outcome(accounting.Outcome.TOO_LARGE)
                    raise ToolError(
                        "response_too_large: narrow the read or request its continuation."
                    )
                reference_tokens = count_tokens(text)
                if reference_tokens > budget.token_limit:
                    accounting.record_outcome(accounting.Outcome.TOO_LARGE)
                    raise ToolError(
                        "response_too_large: narrow the read or request its continuation."
                    )
                accounting.note_delivery(
                    reference_tokens=reference_tokens,
                    response_text_bytes=text_bytes,
                    token_budget=budget.token_limit,
                    has_continuation=bool(isinstance(parsed, dict) and parsed.get("next_cursor")),
                    stale_reason=(
                        "source_changed"
                        if isinstance(parsed, dict)
                        and isinstance(parsed.get("missing"), list)
                        and any(
                            isinstance(item, dict)
                            and isinstance(item.get("reason"), str)
                            and item["reason"].startswith(
                                ("ValidationError: source_changed:", "source_changed:")
                            )
                            for item in parsed["missing"]
                        )
                        else None
                    ),
                )
                return [TextContent(type="text", text=text)]

            # A CallToolResult, not the bare content: 2.x requires it and 1.x sends it as is.
            content = await anyio.to_thread.run_sync(final_text, limiter=permits)
            accounting.record_outcome(accounting.Outcome.OK)
            return CallToolResult(content=content)
        except TokenizerUnavailable:
            accounting.record_outcome(accounting.Outcome.ERROR)
            raise ToolError("Probe MCP tokenizer unavailable; repair the installation.") from None
        except Exception as exc:
            accounting.record_outcome(
                accounting.get_error_outcome(exc) if is_checked else accounting.Outcome.BAD_ARGUMENTS
            )
            # Covers validation/unknown names and errors raised before a worker
            # result exists. Never echo an unbounded request or exception.
            message = _bounded_error_text(exc, tool=name)
            try:
                minimum = Budget(512)
                while not minimum.fits_text(message) and message:
                    message = message[: len(message) // 2]
                accounting.note_delivery(
                    reference_tokens=count_tokens(message),
                    response_text_bytes=len(message.encode("utf-8")),
                    token_budget=budget.token_limit,
                    has_continuation=False,
                    stale_reason="source_changed" if "source_changed:" in message else None,
                )
            except TokenizerUnavailable:
                message = "Probe MCP tokenizer unavailable; repair the installation."
            raise ToolError(message or "Probe MCP read failed.") from None
