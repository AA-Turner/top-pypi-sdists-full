"""Shared MCP SDK model conversions and MCP 1 / MCP 2 differences for host adapters, and the
cap on one MCP answer, which also refuses a compressed one, with the counter of the requests it
fails (`agents_platform.agent_runtime.mcp.answer_refused.total`).

It imports MCP's wire types, not its client: `mcp_client` holds the client session, which an
adapter imports where it opens one."""

import importlib
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum
from importlib.metadata import version
from types import ModuleType
from typing import TYPE_CHECKING, Any, Final, Literal, cast, get_args

from pydantic import AnyUrl, JsonValue

from ...session_values import bounded_wait_seconds
from ..capabilities.models import (
    McpRemoteToolDefinition,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCallSucceeded,
)
from ..capabilities.plugins.mcp import McpAnswerRefusal
from ..model import RuntimeModel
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

MCP_2 = int(version("mcp").split(".", 1)[0]) >= 2
if TYPE_CHECKING:
    from mcp import types as mcp_types
else:
    # MCP's wire types. MCP 2 ships them as `mcp_types`, the same objects as `mcp.types`, which
    # import without the client and server stack that `import mcp` loads: a Runtime that serves
    # no MCP source reads tool results with them and never loads the client (`mcp_client` holds
    # it). MCP 1 has only `mcp.types`, which loads the stack.
    mcp_types = importlib.import_module("mcp_types" if MCP_2 else "mcp.types")
# The identity the Runtime gives in `initialize`: the default of MCP's own client, so a server
# sees the same identity from the stdio adapter, which sends `initialize` itself, as from
# `McpClientSession`.
MCP_CLIENT_INFO = mcp_types.Implementation(name="mcp", version="0.1.0")
# MCP 2 builds its HTTP transport on httpx2 and takes timeouts in seconds; MCP 1 uses httpx and
# timedelta. The installed MCP version decides both, not whichever HTTP library happens to import.
MCP_HTTP: ModuleType = importlib.import_module("httpx2" if MCP_2 else "httpx")
# The SDK's JSON-RPC error, matched by name: MCP 1 calls it `McpError`, MCP 2 `MCPError`.
MCP_ERROR_NAMES = frozenset({"McpError", "MCPError"})


def mcp_timeout(seconds: float) -> Any:
    seconds = bounded_wait_seconds(seconds)
    return seconds if MCP_2 else timedelta(seconds=seconds)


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


@dataclass(frozen=True, slots=True)
class McpClientInfo:
    """Operator-owned MCP client identity sent during session initialization."""

    name: str
    version: str

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("name must be a non-empty string")
        if not self.version:
            raise ValueError("version must be a non-empty string")


class _DefaultCap(Enum):
    VALUE = 0


_DEFAULT_CAP: Final = _DefaultCap.VALUE
type _MaxAnswerBytesArg = int | None | Literal[_DefaultCap.VALUE]


def _resolve_max_answer_bytes(max_answer_bytes: _MaxAnswerBytesArg) -> int | None:
    limit = _MAX_ANSWER_BYTES if max_answer_bytes is _DEFAULT_CAP else max_answer_bytes
    if limit is not None and (type(limit) is not int or limit <= 0):
        raise ValueError("max_answer_bytes must be a positive int or None")
    return limit


# Exported to Prometheus as `agents_platform_agent_runtime_mcp_answer_refused_total`.
ANSWER_REFUSED_METRIC = "agents_platform.agent_runtime.mcp.answer_refused.total"

type AnswerRefusedPhase = Literal["call", "listing"]
_PHASES: tuple[AnswerRefusedPhase, ...] = ("call", "listing")
_REFUSALS: tuple[McpAnswerRefusal, ...] = get_args(McpAnswerRefusal.__value__)


def capped_mcp_stream_options(
    http_client: Any, *, max_answer_bytes: _MaxAnswerBytesArg = _DEFAULT_CAP
) -> dict[str, Any]:
    """The arguments of `streamable_http_client` after its URL: `http_client`, with the answer
    cap on MCP 2 (8 MiB by default, or `None` to disable both the cap and compression refusal).

    On MCP 2, a positive integer limit asks the server for uncompressed answers
    (`Accept-Encoding: identity`), adds a response hook to `http_client` that refuses compressed
    answers and caps non-SSE bodies, and sets MCP 2's `max_sse_event_size` to that limit.
    Passing `max_answer_bytes=None` leaves `http_client` untouched and sets
    `max_sse_event_size=None`. MCP 1 has no cap.
    """

    limit = _resolve_max_answer_bytes(max_answer_bytes)
    if not MCP_2:
        return {"http_client": http_client}
    if limit is None:
        return {"http_client": http_client, "max_sse_event_size": None}
    http_client.headers["accept-encoding"] = "identity"
    hook = _AnswerCapHook(limit)
    hooks = http_client.event_hooks
    if hook not in hooks["response"]:
        http_client.event_hooks = {**hooks, "response": [*hooks["response"], hook]}
    return {"http_client": http_client, "max_sse_event_size": limit}


@dataclass(frozen=True, slots=True)
class _AnswerCapHook:
    max_answer_bytes: int

    async def __call__(self, response: Any) -> None:
        events = _read_as_events(response)
        if _compressed(response):
            refused = _CompressedEventsError() if events else _AnswerRefusedError("compressed")
            response.stream = _CappedStream(response.stream, self.max_answer_bytes, refused)
        elif not events:
            response.stream = _CappedStream(response.stream, self.max_answer_bytes)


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
                raise _AnswerRefusedError("over_limit", max_answer_bytes=self._limit)
            yield chunk

    async def aclose(self) -> None:
        await self._stream.aclose()


class _AnswerRefusedError(Exception):
    """A body that is not SSE that the cap refused. Not the HTTP library's `StreamError`, which
    MCP would turn into a JSON-RPC error whose text alone says why: MCP lets this one through,
    and the session's task group raises it as it is, so `answer_refusal` reads its type."""

    def __init__(
        self,
        refusal: McpAnswerRefusal,
        *,
        max_answer_bytes: _MaxAnswerBytesArg = _DEFAULT_CAP,
    ) -> None:
        super().__init__(refusal_reason(refusal, max_answer_bytes=max_answer_bytes))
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


def answer_refusal(
    error: BaseException, *, max_answer_bytes: _MaxAnswerBytesArg = _DEFAULT_CAP
) -> McpAnswerRefusal | None:
    """Why the cap refused the answer `error` reports: "over_limit" or "compressed"; None for
    other errors.

    A body that is not SSE raises this module's own error. An SSE answer gets MCP's JSON-RPC
    error, read by its code and text: an event over the cap only when the text names this
    client's limit, as another limit is not this client's.
    """

    limit = _resolve_max_answer_bytes(max_answer_bytes)
    if limit is None:
        return None
    if isinstance(error, _AnswerRefusedError):
        return error.refusal
    if type(error).__name__ not in MCP_ERROR_NAMES:
        return None
    data = getattr(error, "error", None)
    message = getattr(data, "message", None)
    if getattr(data, "code", None) != mcp_types.CONNECTION_CLOSED or not isinstance(message, str):
        return None
    if message == _SSE_FAILED + refusal_reason("compressed"):
        return "compressed"
    match = _SSE_EVENT_OVER_LIMIT.fullmatch(message)
    if match is None or int(match[1]) != limit:
        return None
    return "over_limit"


def refused_call_message(
    refusal: McpAnswerRefusal, *, max_answer_bytes: _MaxAnswerBytesArg = _DEFAULT_CAP
) -> str:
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
    limit = _resolve_max_answer_bytes(max_answer_bytes)
    assert limit is not None
    return (
        "The tool may have run, or may still be running: its answer was over the"
        f" {_readable_size(limit)} size limit, so the result was not read. Calling the"
        " tool again can run it again; if you do, ask for less (a narrower query, fewer items, a"
        " page)."
    )


def refusal_reason(
    refusal: McpAnswerRefusal, *, max_answer_bytes: _MaxAnswerBytesArg = _DEFAULT_CAP
) -> str:
    """Why the cap refused a request's answer, in any phase: the reason only, which says nothing
    of whether a tool ran. Callers add that: `refused_call_message` for `tools/call`, and the
    step that failed before it."""

    if refusal == "compressed":
        return (
            "the server sent its answer compressed, which this client does not accept, so it was"
            " not read"
        )
    limit = _resolve_max_answer_bytes(max_answer_bytes)
    assert limit is not None
    size = _readable_size(limit)
    return f"the server's answer was over the {size} size limit, so it was not read"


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
    discovery: then no tool ran. The cap defaults to 8 MiB (and refuses compressed answers while
    active; `max_answer_bytes=None` disables both), so this count is how operators see the
    requests it fails. Every MCP client that uses `capped_mcp_stream_options` counts here.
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


# MCP models are read through their wire (camelCase) names: MCP 1 declares them as field names,
# MCP 2 as aliases of snake_case fields.
def build_mcp_remote_tool_definition(tool: mcp_types.Tool) -> McpRemoteToolDefinition:
    return McpRemoteToolDefinition.model_validate(
        tool.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_unset=True)
    )


_AUDIO_NOTE = mcp_types.TextContent(
    type="text", text=unreadable_content_note("audio", "the model cannot read")
)


def build_mcp_tool_call_result(result: mcp_types.CallToolResult) -> McpToolCallResult:
    """The call's result as the server sent it: its blocks, its structured content and `_meta`.

    Structured content is set only when the server sent it; unset, Core parses the text.
    """

    payload = result.model_dump(mode="json", by_alias=True, exclude_none=True)
    if payload.get("isError"):
        text = "\n".join(
            block.text for block in result.content if isinstance(block, mcp_types.TextContent)
        )
        return McpToolCallFailed(message=text or "MCP tool returned an error")
    # No completion provider takes audio, so a Turn holding it would fail: a note replaces it,
    # so the model knows the tool sent something it cannot read.
    log_replaced_content(
        "audio", sum(isinstance(block, mcp_types.AudioContent) for block in result.content)
    )
    content = [
        _AUDIO_NOTE if isinstance(block, mcp_types.AudioContent) else block
        for block in result.content
    ]
    parts = from_mcp_result(result.model_copy(update={"content": content}))
    fields: dict[str, object] = {"content": parts.content, "metadata": parts.meta or {}}
    if parts.has_structured_content:
        fields["structured_content"] = parts.structured_content
    return McpToolCallSucceeded.model_validate(fields)


class McpReadResourceResult(RuntimeModel):
    contents: list[dict[str, JsonValue]]
    meta: dict[str, JsonValue] | None = None


def build_mcp_read_resource_result(result: mcp_types.ReadResourceResult) -> McpReadResourceResult:
    payload = result.model_dump(mode="json", by_alias=True, exclude_none=True)
    raw_meta = payload.get("_meta")
    return McpReadResourceResult.model_validate(
        {
            "contents": payload.get("contents", []),
            "meta": raw_meta if isinstance(raw_meta, dict) else None,
        }
    )


def build_mcp_read_resource_request(uri: str) -> Any:
    """Build an MCP `resources/read` request compatible with both MCP 1 and MCP 2."""

    if MCP_2:
        params = mcp_types.ReadResourceRequestParams(uri=cast(Any, uri))
        return mcp_types.ReadResourceRequest(params=params)
    params = mcp_types.ReadResourceRequestParams(uri=AnyUrl(uri))
    return mcp_types.ClientRequest(mcp_types.ReadResourceRequest(params=params))


__all__ = [
    "ANSWER_REFUSED_METRIC",
    "AnswerRefusedPhase",
    "MCP_ERROR_NAMES",
    "MCP_HTTP",
    "McpAnswerRefusal",
    "McpClientInfo",
    "McpReadResourceResult",
    "answer_refusal",
    "build_mcp_read_resource_request",
    "build_mcp_read_resource_result",
    "build_mcp_remote_tool_definition",
    "build_mcp_tool_call_result",
    "capped_mcp_stream_options",
    "mcp_timeout",
    "record_answer_refused",
    "refusal_reason",
    "refused_call_message",
]
