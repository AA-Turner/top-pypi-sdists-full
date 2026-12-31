"""The ``sessions.list`` and ``sessions.read`` built-ins, run against a ``SessionDirectory``.

- ``SessionToolsHandler``: the ``BuiltinToolHandler`` of both tools. It applies the Core schema
  defaults, asks the ``SessionDirectory`` for one page, and converts the page to the Core output
  schema.
- ``SessionToolsPolicy``: the operator-owned text limits of a read.

Core owns the tools' names and schemas, validates the program's arguments, and checks the
handler's output against the output schema: an output that does not match fails the call with
``runtime_builtin_output_schema_mismatch``. So every conversion here builds only the values that
schema allows. A ``SessionDirectoryError`` becomes a tool failure with the same code.

The defaults and limits copied here (``_DEFAULT_LIST_PAGE_SIZE``, ``_DEFAULT_READ_PAGE_SIZE``,
``MAX_ENTRY_TEXT_LENGTH``) mirror ``harness/core/src/core/features/sessions/tools.rs``; change
them together. Core applies no default and the native binding does not expose the schema's, so
no test reads them from Core: only this note ties them.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, Final, Literal

from pydantic import ConfigDict, Field, JsonValue, ValidationError

from ..._tool_result_text import structured_content_text
from ...app_server.session.models import (
    CheckpointHistoryEntry,
    ContentBlock,
    ErrorHistoryEntry,
    HistoryEntry,
    ListPageRequest,
    MessageHistoryEntry,
    PageRequest,
    Session,
    SessionId,
    TextContentBlock,
    ToolCallHistoryEntry,
    ToolResultHistoryEntry,
    UnixMs,
    UnknownTermination,
)
from ...core import protocol as core_protocol
from ..logging import get_logger
from ..model import RuntimeModel
from ..tools.handler import BuiltinToolHandler
from ..tools.models import (
    ToolExecutionResult,
    ToolExecutionSucceeded,
    build_tool_execution_failure,
)
from .port import (
    MAX_SESSION_DIRECTORY_PAGE_SIZE,
    SessionDirectory,
    SessionDirectoryError,
    SessionDirectoryErrorCode,
    SessionDirectoryListRequest,
    SessionDirectoryReadRequest,
    SessionListScope,
)

SESSIONS_LIST_TOOL_NAME: Final[core_protocol.RuntimeBuiltinToolName] = "sessions.list"
SESSIONS_READ_TOOL_NAME: Final[core_protocol.RuntimeBuiltinToolName] = "sessions.read"

MAX_ENTRY_TEXT_LENGTH: Final = 3_000
"""The most characters of a read entry's ``text``: ``MAX_ENTRY_TEXT_LENGTH`` of the Core output
schema. Core fails a longer ``text`` with ``runtime_builtin_output_schema_mismatch``."""

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class SessionToolsPolicy:
    """Operator-owned text limits of ``sessions.read``, fixed per Runtime instance.

    ``max_entry_chars`` cuts the text of a message, an error or a compaction point.
    ``max_tool_line_chars`` cuts the one line of a tool call or a tool result. A cut entry has
    ``truncated`` set. Both are 1 to ``MAX_ENTRY_TEXT_LENGTH``, the most that Core's output
    schema takes, so a tuned policy cannot make every long read fail.
    """

    max_entry_chars: int = 2_000
    max_tool_line_chars: int = 200

    def __post_init__(self) -> None:
        for name, value in (
            ("max_entry_chars", self.max_entry_chars),
            ("max_tool_line_chars", self.max_tool_line_chars),
        ):
            if not 1 <= value <= MAX_ENTRY_TEXT_LENGTH:
                raise ValueError(
                    f"{name} must be 1 to {MAX_ENTRY_TEXT_LENGTH}, the most characters Core "
                    f"takes in a sessions.read entry, not {value}"
                )


DEFAULT_SESSION_TOOLS_POLICY = SessionToolsPolicy()


class SessionToolsHandler(BuiltinToolHandler):
    """Run ``sessions.list`` and ``sessions.read`` for one calling Session.

    ``current_session_id`` is the calling Session: the listed Session with this id has
    ``is_current`` set. The ``SessionDirectory`` knows the caller and decides the scope. Both
    calls return at once: a read never waits for a running Session and never wakes one.
    """

    def __init__(
        self,
        *,
        directory: SessionDirectory,
        current_session_id: SessionId,
        policy: SessionToolsPolicy = DEFAULT_SESSION_TOOLS_POLICY,
    ) -> None:
        self._directory = directory
        self._current_session_id = current_session_id
        self._policy = policy

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        name = action.call.name
        if name == SESSIONS_LIST_TOOL_NAME:
            return await self._list(action.call.arguments)
        if name == SESSIONS_READ_TOOL_NAME:
            return await self._read(action.call.arguments)
        raise ValueError(f"session tools handler cannot execute {name}")

    async def _list(self, raw_arguments: core_protocol.JsonObject) -> ToolExecutionResult:
        try:
            arguments = _ListArguments.model_validate(raw_arguments)
        except ValidationError as error:
            return _build_invalid_arguments_failure(SESSIONS_LIST_TOOL_NAME, error)
        request = SessionDirectoryListRequest(
            scope=arguments.scope,
            include_archived=arguments.include_archived,
            page=ListPageRequest(cursor=arguments.cursor, limit=arguments.limit),
        )
        try:
            result = await self._directory.list_sessions(request)
        except SessionDirectoryError as error:
            return _build_directory_failure(error, session_id=None)
        output = _ListOutput(
            sessions=[self._build_listed_session(session) for session in result.page.items],
            next_cursor=result.page.next_cursor,
        )
        return ToolExecutionSucceeded(output=output.model_dump(mode="json"))

    async def _read(self, raw_arguments: core_protocol.JsonObject) -> ToolExecutionResult:
        try:
            arguments = _ReadArguments.model_validate(raw_arguments)
        except ValidationError as error:
            return _build_invalid_arguments_failure(SESSIONS_READ_TOOL_NAME, error)
        request = SessionDirectoryReadRequest(
            session_id=arguments.session_id,
            history=PageRequest(cursor=arguments.cursor, limit=arguments.limit),
        )
        try:
            result = await self._directory.read_session(request)
        except SessionDirectoryError as error:
            return _build_directory_failure(error, session_id=arguments.session_id)
        entries = _build_read_entries(
            result.history.items,
            include_tool_calls=arguments.include_tool_calls,
            policy=self._policy,
        )
        output = _ReadOutput(
            session=self._build_listed_session(result.session),
            entries=entries,
            omitted=len(result.history.items) - len(entries),
            next_cursor=result.history.next_cursor,
        )
        return ToolExecutionSucceeded(output=output.model_dump(mode="json"))

    def _build_listed_session(self, session: Session) -> "_ListedSession":
        # The control plane clears these for an encrypted Session; clearing them here too keeps
        # every adapter from showing them. Core's `preview` is a string, never null.
        readable = not session.content_encrypted
        return _ListedSession(
            id=session.id,
            root_session_id=session.root_session_id,
            parent_session_id=session.parent_session_id,
            title=session.title if readable else None,
            preview=session.preview if readable else "",
            # An open set in Core: a status a newer Host added passes through as its text.
            status=str(session.status),
            termination=_build_listed_termination(session),
            created_at=_format_rfc3339_utc(session.created_at),
            updated_at=_format_rfc3339_utc(session.updated_at),
            archived_at=(
                _format_rfc3339_utc(session.archived_at)
                if session.archived_at is not None
                else None
            ),
            content_encrypted=session.content_encrypted,
            is_current=session.id == self._current_session_id,
        )


_DEFAULT_LIST_PAGE_SIZE: Final = 20
"""The ``limit`` default of ``sessions.list``: ``default_page_size`` in Core."""
_DEFAULT_READ_PAGE_SIZE: Final = 10
"""The ``limit`` default of ``sessions.read``: ``default_read_page_size`` in Core. Smaller than a
list page, since each entry can hold ``MAX_ENTRY_TEXT_LENGTH`` characters."""

type _PageSize = Annotated[int, Field(ge=1, le=MAX_SESSION_DIRECTORY_PAGE_SIZE)]
type _Cursor = Annotated[str, Field(min_length=1)]


class _ToolArguments(RuntimeModel):
    # Strict: Core checks the arguments against the same schema first, so a value of the
    # wrong JSON type, such as `"5"` or `true` for `limit`, is refused here too, not coerced.
    model_config = ConfigDict(extra="forbid", strict=True)


class _ListArguments(_ToolArguments):
    scope: SessionListScope = "roots"
    include_archived: bool = False
    limit: _PageSize = _DEFAULT_LIST_PAGE_SIZE
    cursor: _Cursor | None = None


class _ReadArguments(_ToolArguments):
    session_id: Annotated[str, Field(min_length=1)]
    include_tool_calls: bool = False
    limit: _PageSize = _DEFAULT_READ_PAGE_SIZE
    cursor: _Cursor | None = None


type _ReadEntryKind = Literal[
    "user_message", "assistant_message", "error", "compaction", "tool_call", "tool_result"
]


class _ListedTermination(RuntimeModel):
    outcome: str


class _ListedSession(RuntimeModel):
    id: str
    root_session_id: str
    parent_session_id: str | None
    title: str | None
    preview: str
    status: str
    termination: _ListedTermination | None
    created_at: str
    updated_at: str
    archived_at: str | None
    content_encrypted: bool
    is_current: bool


class _ListOutput(RuntimeModel):
    sessions: list[_ListedSession]
    next_cursor: str | None


class _ReadEntry(RuntimeModel):
    """One entry of a ``sessions.read`` page, in the Core output schema's shape."""

    turn_id: str | None
    kind: _ReadEntryKind
    text: Annotated[str, Field(max_length=MAX_ENTRY_TEXT_LENGTH)]
    truncated: bool
    created_at: str


class _ReadOutput(RuntimeModel):
    session: _ListedSession
    entries: list[_ReadEntry]
    omitted: Annotated[int, Field(ge=0)]
    next_cursor: str | None


def _build_read_entries(
    history: Sequence[HistoryEntry],
    *,
    include_tool_calls: bool,
    policy: SessionToolsPolicy,
) -> list[_ReadEntry]:
    """The entries a read shows of one history page, in the page's order.

    By default: user and assistant messages, errors, and compaction points. With
    ``include_tool_calls``, also one line for each tool call and tool result. Every other entry
    (reasoning, plans, context messages, discarded messages, notices, unknown types) is left out
    and counts in ``omitted``.
    """

    entries: list[_ReadEntry] = []
    for entry in history:
        read_entry = _build_read_entry(entry, include_tool_calls=include_tool_calls, policy=policy)
        if read_entry is not None:
            entries.append(read_entry)
    return entries


def _format_rfc3339_utc(value: UnixMs) -> str:
    """A Session API time, in unix milliseconds, as an RFC 3339 UTC timestamp."""

    moment = _UNIX_EPOCH + timedelta(milliseconds=value)
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


_UNIX_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)
_COMPACTION_FALLBACK_TEXT: Final = "The context was compacted here."
_UNSUCCESSFUL_COMPACTION_OUTCOMES: Final = frozenset({"failed", "cancelled"})

_FAILURE_MESSAGES: Final[dict[SessionDirectoryErrorCode, str]] = {
    "session_not_found": (
        "No Session `{session_id}` that this agent can read. "
        "Call `tools.sessions.list` to see the Sessions in scope."
    ),
    "content_encrypted": "Session `{session_id}` is encrypted. Its content cannot be read.",
    "session_unreadable": "Session `{session_id}` cannot be read: its saved files are damaged.",
    "cursor_invalid": "The cursor is not valid for this call. Read again without `cursor`.",
    "sessions_unavailable": "The Session service did not answer. Try again later.",
    "caller_not_verified": "This agent cannot read Sessions in this deployment.",
    "caller_not_allowed": "This Session is not allowed to list or read Sessions.",
}
"""The model-facing message of each failure code. The adapter's own message is for operators:
it can name hosts or procedures that the model must not see, so it goes to the log only."""

_EXPECTED_REFUSALS: Final[frozenset[str]] = frozenset(
    {"session_not_found", "cursor_invalid", "content_encrypted", "caller_not_allowed"}
)
"""Refusals that a model's own call or the Host's access policy causes, not a fault; logged at
INFO, the others at WARNING."""

_LOGGED_SESSION_ID_CHARS: Final = 64
"""The most characters of a model-given Session id that a log line keeps: a Session id is a
UUID (36 characters)."""

_UNKNOWN_FAILURE_MESSAGE: Final = "The Sessions could not be read."
"""For a code outside ``SessionDirectoryErrorCode``, which the type does not stop at run time."""


def _build_listed_termination(session: Session) -> _ListedTermination | None:
    termination = session.termination
    if termination is None:
        return None
    # Only the outcome: output and error are unbounded, and a read returns the conversation.
    # An outcome a newer Host added passes through as it came.
    if isinstance(termination, UnknownTermination):
        return _ListedTermination(outcome=termination.original_outcome)
    return _ListedTermination(outcome=termination.outcome)


def _build_read_entry(
    entry: HistoryEntry,
    *,
    include_tool_calls: bool,
    policy: SessionToolsPolicy,
) -> _ReadEntry | None:
    match entry:
        case MessageHistoryEntry(role="user" | "assistant" as role, outcome=None):
            kind: _ReadEntryKind = "user_message" if role == "user" else "assistant_message"
            return _build_text_entry(entry, kind, _content_text(entry.content), policy)
        case ErrorHistoryEntry():
            return _build_text_entry(entry, "error", _error_text(entry), policy)
        case CheckpointHistoryEntry(checkpoint_kind="compaction"):
            if not _is_compaction_point(entry):
                return None
            text = entry.message or _COMPACTION_FALLBACK_TEXT
            return _build_text_entry(entry, "compaction", text, policy)
        case ToolCallHistoryEntry() if include_tool_calls:
            return _build_tool_line_entry(entry, "tool_call", _tool_call_line(entry), policy)
        case ToolResultHistoryEntry() if include_tool_calls:
            return _build_tool_line_entry(entry, "tool_result", _tool_result_line(entry), policy)
        case _:
            return None


def _is_compaction_point(entry: CheckpointHistoryEntry) -> bool:
    # A compaction entry opens while it runs, and closes with `details.outcome`: only one that
    # compacted the context marks a point in the conversation.
    if str(entry.generation_status) != "complete":
        return False
    outcome = entry.details.get("outcome") if isinstance(entry.details, dict) else None
    return outcome not in _UNSUCCESSFUL_COMPACTION_OUTCOMES


def _build_text_entry(
    entry: MessageHistoryEntry | ErrorHistoryEntry | CheckpointHistoryEntry,
    kind: _ReadEntryKind,
    text: str,
    policy: SessionToolsPolicy,
) -> _ReadEntry:
    return _build_cut_entry(entry.turn_id, entry.created_at, kind, text, policy.max_entry_chars)


def _build_tool_line_entry(
    entry: ToolCallHistoryEntry | ToolResultHistoryEntry,
    kind: _ReadEntryKind,
    line: str,
    policy: SessionToolsPolicy,
) -> _ReadEntry:
    one_line = " ".join(line.split())
    return _build_cut_entry(
        entry.turn_id, entry.created_at, kind, one_line, policy.max_tool_line_chars
    )


def _build_cut_entry(
    turn_id: str | None,
    created_at: UnixMs,
    kind: _ReadEntryKind,
    text: str,
    max_chars: int,
) -> _ReadEntry:
    return _ReadEntry(
        turn_id=turn_id,
        kind=kind,
        text=text[:max_chars],
        truncated=len(text) > max_chars,
        created_at=_format_rfc3339_utc(created_at),
    )


def _content_text(content: Sequence[ContentBlock]) -> str:
    return "\n".join(
        block.text if isinstance(block, TextContentBlock) else f"[{block.type}]"
        for block in content
    )


def _error_text(entry: ErrorHistoryEntry) -> str:
    error = entry.error
    return f"{error.code}: {error.message}" if error.code else error.message


def _tool_call_line(entry: ToolCallHistoryEntry) -> str:
    if entry.arguments is None:
        return entry.name
    return f"{entry.name} {structured_content_text(entry.arguments)}"


def _tool_result_line(entry: ToolResultHistoryEntry) -> str:
    name = entry.name or entry.tool_call_id
    if entry.error is not None:
        return f"{name} failed: {entry.error.message}"
    result: JsonValue = entry.result
    if result is None and entry.content:
        return f"{name}: {_content_text(entry.content)}"
    return f"{name}: {structured_content_text(result)}"


def _build_invalid_arguments_failure(
    tool_name: core_protocol.RuntimeBuiltinToolName, error: ValidationError
) -> ToolExecutionResult:
    problems = "; ".join(
        f"{'.'.join(str(part) for part in problem['loc']) or 'arguments'}: {problem['msg']}"
        for problem in error.errors(include_url=False)
    )
    return build_tool_execution_failure(
        f"Invalid arguments for tools.{tool_name}: {problems}", code="invalid_arguments"
    )


def _build_directory_failure(
    error: SessionDirectoryError, *, session_id: SessionId | None
) -> ToolExecutionResult:
    # A model asks now and then for an id it guessed or mistyped, with an old cursor, or for an
    # encrypted Session it listed: those are expected answers. The others say the Host failed.
    log = logger.info if error.code in _EXPECTED_REFUSALS else logger.warning
    log(
        "session_directory_refused",
        code=error.code,
        adapter_message=str(error),
        # The model writes the id, with no length limit.
        session_id=session_id[:_LOGGED_SESSION_ID_CHARS] if session_id is not None else None,
    )
    template = _FAILURE_MESSAGES.get(error.code, _UNKNOWN_FAILURE_MESSAGE)
    message = template.format(session_id=session_id or "")
    return build_tool_execution_failure(message, code=error.code, retryable=error.retryable)


__all__ = [
    "DEFAULT_SESSION_TOOLS_POLICY",
    "MAX_ENTRY_TEXT_LENGTH",
    "SESSIONS_LIST_TOOL_NAME",
    "SESSIONS_READ_TOOL_NAME",
    "SessionToolsHandler",
    "SessionToolsPolicy",
]
