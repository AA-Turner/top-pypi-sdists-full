"""Shared MCP SDK model conversions and MCP 1 / MCP 2 differences for host adapters, and the
cap on one MCP answer, which also refuses a compressed one, with the counter of the requests it
fails (`agents_platform.agent_runtime.mcp.answer_refused.total`)."""

import importlib
import re
from collections.abc import AsyncIterator, Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import timedelta
from importlib.metadata import version
from types import ModuleType
from typing import TYPE_CHECKING, Any, Literal, cast, get_args

from mcp import ClientSession
from mcp.types import (
    CONNECTION_CLOSED,
    AudioContent,
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
)
from pydantic import ValidationError

from ..capabilities.models import (
    McpRemoteToolDefinition,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCallSucceeded,
)
from ..capabilities.plugins.mcp import McpAnswerRefusal
from ..logging import get_logger
from .mcp_results import from_mcp_result, log_replaced_content, unreadable_content_note

# OpenTelemetry is optional, as for the Runtime's other counters.
try:
    from opentelemetry import metrics as _otel_metrics
    from opentelemetry.metrics import Observation
except ImportError:
    _otel_metrics = None

if TYPE_CHECKING:
    from opentelemetry.metrics import CallbackOptions, Meter

_METER_NAME = "mistralai.vibe.harness"

_logger = get_logger(__name__)

_MCP_2 = int(version("mcp").split(".", 1)[0]) >= 2
# MCP 2 builds its HTTP transport on httpx2 and takes timeouts in seconds; MCP 1 uses httpx and
# timedelta. The installed MCP version decides both, not whichever HTTP library happens to import.
MCP_HTTP: ModuleType = importlib.import_module("httpx2" if _MCP_2 else "httpx")
# The SDK's JSON-RPC error, matched by name: MCP 1 calls it `McpError`, MCP 2 `MCPError`.
MCP_ERROR_NAMES = frozenset({"McpError", "MCPError"})


def mcp_timeout(seconds: float) -> Any:
    return seconds if _MCP_2 else timedelta(seconds=seconds)


# 8 MiB: a backstop against an unbounded answer, not what a result needs. It bounds the bytes
# a worker reads for one SSE event, or for one body that is not SSE, not the memory the answer
# takes once MCP has parsed it, which can cost many times more: ARCHITECTURE.md
# (`runtime.hosts.mcp`) gives what was measured, and how. A result never needs that much:
# Workflow hosts cut a tool result to 1 MiB anyway (`cap_tool_call_result`).
# MCP 1 reads any answer with no cap: this cap is MCP 2 only. An MCP Python SDK server sends the
# text of a tool that declares its return type twice, as content and as structured content, so
# such a text result gets about half of the cap.
# The same 8 MiB as the plugin bridge's (`streamable_http_bridge._MAX_ANSWER_BYTES`), but not
# shared: the bridge runs from its source in the sandbox, stdlib only, so it imports nothing
# from here, and it bounds a sandbox process that relays a plugin's own server.
_MAX_ANSWER_BYTES = 8 * 1024 * 1024

# Exported to Prometheus as `agents_platform_agent_runtime_mcp_answer_refused_total`.
ANSWER_REFUSED_METRIC = "agents_platform.agent_runtime.mcp.answer_refused.total"

type AnswerRefusedPhase = Literal["call", "listing"]
_PHASES: tuple[AnswerRefusedPhase, ...] = ("call", "listing")
_REFUSALS: tuple[McpAnswerRefusal, ...] = get_args(McpAnswerRefusal.__value__)


def capped_mcp_stream_options(http_client: Any) -> dict[str, Any]:
    """The arguments of `streamable_http_client` after its URL: `http_client`, with the cap on
    one answer, 8 MiB, for one SSE event and for a body that is not SSE alike.

    On MCP 2, this asks the server for answers that are not compressed (`Accept-Encoding:
    identity`), adds a response hook to `http_client` that refuses a compressed answer and caps
    a body that is not SSE, and raises MCP 2's cap on one SSE event, 1 MiB by default (its
    `DEFAULT_MAX_SSE_EVENT_SIZE`, which fails a large tool result), to the same 8 MiB. With no
    cap, one server could fill the process's memory: an answer over it fails its request
    instead. MCP 1 has no cap.

    MCP 2 reads a body that is not SSE whole (`response.aread()`), with no cap of its own: a JSON
    answer, a JSON error at a failed status, and the body of a redirect it follows within the
    endpoint's origin (`stream_within_origin`), whatever their content type. The hook counts the
    bytes as they come. A compressed answer is refused, SSE included: the cap counts the bytes
    that come, and the HTTP library decodes them after that with no bound, so a small compressed
    body can be far larger once decoded.
    """

    if not _MCP_2:
        return {"http_client": http_client}
    http_client.headers["accept-encoding"] = "identity"
    hooks = http_client.event_hooks
    if _cap_answer_body not in hooks["response"]:
        http_client.event_hooks = {**hooks, "response": [*hooks["response"], _cap_answer_body]}
    return {"http_client": http_client, "max_sse_event_size": _MAX_ANSWER_BYTES}


# `Any`: an httpx2 response; MCP 1 adds no hook.
async def _cap_answer_body(response: Any) -> None:
    events = _read_as_events(response)
    if _compressed(response):
        refused = _CompressedEventsError() if events else _AnswerRefusedError("compressed")
        response.stream = _CappedStream(response.stream, _MAX_ANSWER_BYTES, refused)
    elif not events:
        response.stream = _CappedStream(response.stream, _MAX_ANSWER_BYTES)


def _read_as_events(response: Any) -> bool:
    # Only a successful SSE answer is read an event at a time, under MCP's cap on one event. MCP
    # reads any other body whole: a redirect's too, even one that names SSE as its content type.
    # Lowered as MCP lowers it: a media type is case-insensitive.
    content_type = response.headers.get("content-type", "").lower()
    return response.is_success and content_type.startswith("text/event-stream")


def _compressed(response: Any) -> bool:
    # Any coding but identity, even one the HTTP library does not decode: the client asked for
    # identity, so a server that sends anything else is not read.
    return any(
        value.lower() not in ("", "identity")
        for value in response.headers.get_list("content-encoding", split_commas=True)
    )


# An `AsyncByteStream`: the HTTP library closes a response whose stream is not one as a sync
# stream, and fails.
class _CappedStream(MCP_HTTP.AsyncByteStream):
    """A response body that fails its read with `refused`, when given, before any byte of it is
    read, or else once more than `limit` bytes have come."""

    def __init__(self, stream: Any, limit: int, refused: Exception | None = None) -> None:
        self._stream = stream
        self._limit = limit
        self._refused = refused
        self._read = 0

    async def __aiter__(self) -> AsyncIterator[bytes]:
        if self._refused is not None:
            raise self._refused
        async for chunk in self._stream:
            self._read += len(chunk)
            if self._read > self._limit:
                raise _AnswerRefusedError("over_limit")
            yield chunk

    async def aclose(self) -> None:
        await self._stream.aclose()


class _AnswerRefusedError(Exception):
    """A body that is not SSE that the cap refused. Not the HTTP library's `StreamError`, which
    MCP would turn into a JSON-RPC error whose text alone says why: MCP lets this one through,
    and the session's task group raises it as it is, so `answer_refusal` reads its type."""

    def __init__(self, refusal: McpAnswerRefusal) -> None:
        super().__init__(refusal_reason(refusal))
        self.refusal: McpAnswerRefusal = refusal


# MCP 2 ends a request whose SSE answer fails with an `SSEError` with a JSON-RPC error: its
# CONNECTION_CLOSED code and a text that quotes the error. Any other error it reads as a stream
# that ended, which it resumes or reports with no reason. On MCP 1 nothing raises it.
_SSE_ERROR: type[Exception] = getattr(MCP_HTTP, "SSEError", Exception)


class _CompressedEventsError(_SSE_ERROR):
    """A compressed SSE answer, which the cap refused."""

    def __init__(self) -> None:
        super().__init__(refusal_reason("compressed"))


# MCP 2's error for a request whose SSE event was over the cap, or whose SSE answer the cap
# refused: the JSON-RPC error above, with the text of httpx2's `SSEError` or of ours.
# shortcut: matched by code and text, so a server can send the same error as its own, and an MCP
# release that rewords it turns the match off (the cap still holds). Ask MCP upstream for a
# typed error, such as data that names the limit, and match that instead.
_SSE_EVENT_OVER_LIMIT = re.compile(
    r"SSE stream failed: Server-sent event exceeded the (\d+) byte limit\."
)
_SSE_FAILED = "SSE stream failed: "


def answer_refusal(error: BaseException) -> McpAnswerRefusal | None:
    """Why the cap refused the answer `error` reports: "over_limit" or "compressed"; None for
    other errors.

    A body that is not SSE raises this module's own error. An SSE answer gets MCP's JSON-RPC
    error, read by its code and text: an event over the cap only when the text names this
    client's limit, as another limit is not this client's.
    """

    if isinstance(error, _AnswerRefusedError):
        return error.refusal
    if type(error).__name__ not in MCP_ERROR_NAMES:
        return None
    data = getattr(error, "error", None)
    message = getattr(data, "message", None)
    if getattr(data, "code", None) != CONNECTION_CLOSED or not isinstance(message, str):
        return None
    if message == _SSE_FAILED + refusal_reason("compressed"):
        return "compressed"
    match = _SSE_EVENT_OVER_LIMIT.fullmatch(message)
    if match is None or int(match[1]) != _MAX_ANSWER_BYTES:
        return None
    return "over_limit"


def refused_call_message(refusal: McpAnswerRefusal) -> str:
    """What the model reads when the cap refused the answer of an MCP tool call.

    The answer refused need not be the result: it can be a notification the tool sent while it
    ran. So the text says the tool may have run, and that calling it again can run it again.
    """

    if refusal == "compressed":
        return (
            "The tool may have run, or may still be running: its answer came compressed, which is"
            " not accepted, so the result was not read. Calling the tool again can run it again,"
            " and its answer would come compressed again: tell the user."
        )
    return (
        "The tool may have run, or may still be running: its answer was over the"
        f" {_readable_size(_MAX_ANSWER_BYTES)} size limit, so the result was not read. Calling the"
        " tool again can run it again; if you do, ask for less (a narrower query, fewer items, a"
        " page)."
    )


def refusal_reason(refusal: McpAnswerRefusal) -> str:
    """Why the cap refused a request's answer, in any phase: the reason only, which says nothing
    of whether a tool ran. Callers add that: `refused_call_message` for `tools/call`, and the
    step that failed before it."""

    if refusal == "compressed":
        return (
            "the server sent its answer compressed, which this client does not accept, so it was"
            " not read"
        )
    limit = _readable_size(_MAX_ANSWER_BYTES)
    return f"the server's answer was over the {limit} size limit, so it was not read"


def _readable_size(count: int) -> str:
    for unit, scale in (("MiB", 1024 * 1024), ("KiB", 1024)):
        if count % scale == 0:
            return f"{count // scale} {unit}"
    return f"{count} bytes"


def record_answer_refused(*, phase: AnswerRefusedPhase, refusal: McpAnswerRefusal) -> None:
    """Count one MCP request whose answer the cap refused, by `phase` and by `refusal`:
    "over_limit" or "compressed", so that an answer too large and a server, or a proxy, that
    compresses anyway are told apart.

    `phase` is "call" when the cap refused the answer of `tools/call`, so the tool may have
    run, and "listing" for any request before it, `initialize` included, or for a catalog or a
    discovery: then no tool ran. The cap is a fixed safety guard, so this count is how operators
    see the requests it fails. Every MCP client that uses `capped_mcp_stream_options` counts
    here.
    """

    _answers_refused[phase, refusal] += 1


# Counted in this process, and observed by the counter below at each export.
_answers_refused: dict[tuple[AnswerRefusedPhase, McpAnswerRefusal], int] = {
    (phase, refusal): 0 for phase in _PHASES for refusal in _REFUSALS
}


def _create_answer_refused_counter(meter: "Meter") -> None:
    # Only called with OpenTelemetry installed, which binds `Observation` in the guard above.
    def observe(_options: "CallbackOptions") -> "list[Observation]":
        return [
            Observation(  # pyright: ignore[reportPossiblyUnboundVariable]
                count, {"phase": phase, "refusal": refusal}
            )
            for (phase, refusal), count in _answers_refused.items()
        ]

    meter.create_observable_counter(
        ANSWER_REFUSED_METRIC,
        callbacks=[observe],
        unit="{request}",
        # shortcut: an SSE answer the cap refused is matched by MCP's error code and text, which
        # a server can send itself, so for that server this can count requests no answer failed.
        # Until MCP upstream has a typed error for it (see `answer_refusal`).
        description="MCP requests whose answer the cap refused, by phase and refusal.",
    )


# Observed, not added to: each pair of phase and refusal reads 0 from the first export, before any
# request the cap refuses, so Prometheus' increase() counts the first one. A counter that starts
# at its first event shows 1 from its first point, which increase() reads as no increase. Created
# at import on the global meter: the Workflows SDK sets the worker's meter provider inside
# `run_worker`, after the worker imports this module, and a meter created before then is moved
# onto it, with its callback; an `add(0)` before then would be dropped.
if _otel_metrics is not None:
    _create_answer_refused_counter(_otel_metrics.get_meter(_METER_NAME))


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
        if _MCP_2:
            # `Any`: MCP 1's session, which the type checker reads, has no `protocol_version`.
            session: Any = self
            options["dispatcher"] = _ToolListingDispatcher(
                read_stream, write_stream, protocol_version=lambda: session.protocol_version
            )
        else:
            options |= {"read_stream": read_stream, "write_stream": write_stream}
        super().__init__(**options)

    # The SDKs differ: MCP 1 also takes a positional cursor.
    async def list_tools(self, *args: Any, **kwargs: Any) -> ListToolsResult:
        listing = _ToolListing()
        token = _TOOL_LISTING.set(listing)
        try:
            result = await super().list_tools(*args, **kwargs)
        finally:
            _TOOL_LISTING.reset(token)
        # Only its root `type` failed, so the version-free model, which takes any schema, reads it.
        left_out = [(index, Tool.model_validate(tool)) for index, tool in listing.left_out]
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

if _MCP_2:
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


# MCP models are read through their wire (camelCase) names: MCP 1 declares them as field names,
# MCP 2 as aliases of snake_case fields.
def build_mcp_remote_tool_definition(tool: Tool) -> McpRemoteToolDefinition:
    return McpRemoteToolDefinition.model_validate(
        tool.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_unset=True)
    )


_AUDIO_NOTE = TextContent(
    type="text", text=unreadable_content_note("audio", "the model cannot read")
)


def build_mcp_tool_call_result(result: CallToolResult) -> McpToolCallResult:
    """The call's result as the server sent it: its blocks, its structured content and `_meta`.

    Structured content is set only when the server sent it; unset, Core parses the text.
    """

    payload = result.model_dump(mode="json", by_alias=True, exclude_none=True)
    if payload.get("isError"):
        text = "\n".join(block.text for block in result.content if isinstance(block, TextContent))
        return McpToolCallFailed(message=text or "MCP tool returned an error")
    # No completion provider takes audio, so a Turn holding it would fail: a note replaces it,
    # so the model knows the tool sent something it cannot read.
    log_replaced_content("audio", sum(isinstance(block, AudioContent) for block in result.content))
    content = [
        _AUDIO_NOTE if isinstance(block, AudioContent) else block for block in result.content
    ]
    parts = from_mcp_result(result.model_copy(update={"content": content}))
    fields: dict[str, object] = {"content": parts.content, "metadata": parts.meta or {}}
    if parts.has_structured_content:
        fields["structured_content"] = parts.structured_content
    return McpToolCallSucceeded.model_validate(fields)


__all__ = [
    "ANSWER_REFUSED_METRIC",
    "AnswerRefusedPhase",
    "MCP_ERROR_NAMES",
    "MCP_HTTP",
    "McpAnswerRefusal",
    "McpClientSession",
    "answer_refusal",
    "build_mcp_remote_tool_definition",
    "build_mcp_tool_call_result",
    "capped_mcp_stream_options",
    "mcp_timeout",
    "record_answer_refused",
    "refusal_reason",
    "refused_call_message",
]
