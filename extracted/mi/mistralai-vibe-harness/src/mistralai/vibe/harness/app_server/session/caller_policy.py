"""Who may call which Session procedure on a Session: the one child rule of every host.

Each of the Harness's Session procedures declares one kind (`PROCEDURE_KINDS`), and `may_call`
answers from the kind, the caller and the Session's place in its tree. Every host asks it: the
Local Session Manager for each request, the Session Workflow for the tree's rows
(`TREE_REFUSED_KINDS`), and the Agent Controller for each Session route, by the kind of a route
of its own (`may_call_kind`).

Two kinds of fact decide an answer:

- facts of the caller, the same on a root and a child: a calling Session creates no Session,
  answers no callback (a callback is its question to its client) and, for now, runs no plugin
  tool; a client drives no subagent's work, since only its parent does;
- facts of the Session Tree, the same for every caller: only its parent ends a subagent, and a
  subagent runs its root's plugins and its plugin tools only in its own turns.

The caller rows are read first, so a caller fact answers the same code on a root and a child.
A refusal's reason is the fact for a calling Session; a client is told what it may do on a
subagent (`CHILD_SESSION_PUBLIC_ACCESS`), as every host has always told it.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from .procedures import Procedure
from .transport import CHILD_SESSION_COMMAND_REFUSED, CHILD_SESSION_PUBLIC_ACCESS


class SessionCaller(StrEnum):
    """Who calls a Session procedure."""

    CLIENT = "client"
    """A client of the Session API: the Session's owner, or anyone the host lets act on it."""
    CALLING_SESSION = "calling_session"
    """The Session itself: one of its hooks or tools, acting on the Session it runs in."""


class SessionKind(StrEnum):
    """A Session's place in its Session Tree."""

    ROOT = "root"
    CHILD = "child"


class ProcedureKind(StrEnum):
    """What a Session procedure does to the Session, which decides who may call it."""

    INPUT = "input"
    """A message, a Turn start or steer, or a change of instructions."""
    READ = "read"
    EXACT_INTERRUPT = "exact_interrupt"
    """Interrupts one exact Turn; adds no work."""
    STOPS_OWN_PROCESS = "stops_own_process"
    """Stops a background process the Session's own Turns started."""
    RENAME_ARCHIVE_METADATA = "rename_archive_metadata"
    CAPABILITY_CHANGE = "capability_change"
    PLUGIN_TOOL_RUN = "plugin_tool_run"
    ENDS_SESSION = "ends_session"
    CREATES_SESSION = "creates_session"
    ANSWERS_CALLBACK = "answers_callback"


SUBAGENTS_LIST: Final = "app_server/subagents/list"
PLUGINS_SET: Final = "app_server/session/plugins/set"
TOOL_CALL: Final = "app_server/session/tool/call"

PROCEDURE_KINDS: Final[Mapping[Procedure, ProcedureKind]] = {
    "app_server/session/message/send": ProcedureKind.INPUT,
    "app_server/session/turn/start": ProcedureKind.INPUT,
    "app_server/session/turn/steer": ProcedureKind.INPUT,
    "app_server/session/instructions/upsert": ProcedureKind.INPUT,
    "app_server/session/instructions/delete": ProcedureKind.INPUT,
    "app_server/info": ProcedureKind.READ,
    "app_server/session/read": ProcedureKind.READ,
    "app_server/session/history/list": ProcedureKind.READ,
    "app_server/session/turns/list": ProcedureKind.READ,
    "app_server/session/config/read": ProcedureKind.READ,
    "app_server/session/events/read": ProcedureKind.READ,
    "app_server/session/callbacks/tree": ProcedureKind.READ,
    "app_server/session/backgroundProcess/output": ProcedureKind.READ,
    SUBAGENTS_LIST: ProcedureKind.READ,
    "app_server/session/turn/interrupt": ProcedureKind.EXACT_INTERRUPT,
    "app_server/session/backgroundProcess/stop": ProcedureKind.STOPS_OWN_PROCESS,
    "app_server/catalog/rename": ProcedureKind.RENAME_ARCHIVE_METADATA,
    "app_server/catalog/archive": ProcedureKind.RENAME_ARCHIVE_METADATA,
    PLUGINS_SET: ProcedureKind.CAPABILITY_CHANGE,
    TOOL_CALL: ProcedureKind.PLUGIN_TOOL_RUN,
    "app_server/session/cancel": ProcedureKind.ENDS_SESSION,
    "app_server/session/fork": ProcedureKind.CREATES_SESSION,
    "app_server/session/callback/result": ProcedureKind.ANSWERS_CALLBACK,
}
"""The kind each of the Harness's Session procedures declares. A procedure with none is refused to a
calling Session (`UNDECLARED_PROCEDURE`); `config/write`, `compact` and `history/clear` declare one
when the Controller serves them. A host keeps the kinds of its own routes, and asks by kind."""


@dataclass(frozen=True, slots=True)
class Refused:
    """A refused call: its wire code, and the fact that refuses it."""

    code: str
    reason: str


CALLING_SESSION_CANNOT_CREATE: Final = "calling_session_cannot_create"
CALLBACK_IS_FOR_THE_CLIENT: Final = "callback_is_for_the_client"
CALLING_SESSION_TOOL_CALL: Final = "calling_session_tool_call"
UNDECLARED_PROCEDURE: Final = "undeclared_procedure"

_CALLING_SESSION_REFUSALS: Final[dict[ProcedureKind, Refused]] = {
    ProcedureKind.CREATES_SESSION: Refused(
        CALLING_SESSION_CANNOT_CREATE, "a session's hooks and tools create no session"
    ),
    ProcedureKind.ANSWERS_CALLBACK: Refused(
        CALLBACK_IS_FOR_THE_CLIENT, "a session's callback is its question to its client"
    ),
    ProcedureKind.PLUGIN_TOOL_RUN: Refused(
        CALLING_SESSION_TOOL_CALL, "a session's hooks and tools call no plugin tool on it"
    ),
}

TREE_REFUSED_KINDS: Final[dict[ProcedureKind, str]] = {
    ProcedureKind.ENDS_SESSION: "only its parent ends a subagent's session",
    ProcedureKind.CAPABILITY_CHANGE: "a subagent runs its root's plugins",
    ProcedureKind.PLUGIN_TOOL_RUN: "a subagent runs its plugin tools only in its own turns",
}
"""The Session Tree's facts: what no caller may do to a subagent's Session, with the fact."""

_CLIENT_CHILD_KINDS: Final = frozenset(
    {
        ProcedureKind.READ,
        ProcedureKind.EXACT_INTERRUPT,
        ProcedureKind.STOPS_OWN_PROCESS,
        ProcedureKind.RENAME_ARCHIVE_METADATA,
        ProcedureKind.ANSWERS_CALLBACK,
    }
)
"""What a client may call on a subagent's Session (ADR 0032)."""


def may_call(
    procedure: Procedure, caller: SessionCaller, session_kind: SessionKind
) -> Refused | None:
    """None when `caller` may call `procedure` on a Session of `session_kind`, else the refusal."""

    return may_call_kind(PROCEDURE_KINDS.get(procedure), caller, session_kind)


def may_call_kind(
    kind: ProcedureKind | None, caller: SessionCaller, session_kind: SessionKind
) -> Refused | None:
    """`may_call` for a procedure of `kind`, as a host asks for a route of its own.

    None is the kind of a procedure that declares none: refused to the calling Session.
    """

    if caller is SessionCaller.CALLING_SESSION:
        if kind is None:
            return Refused(UNDECLARED_PROCEDURE, "the procedure declares no kind")
        if (refused := _CALLING_SESSION_REFUSALS.get(kind)) is not None:
            return refused
    if session_kind is SessionKind.ROOT:
        return None
    if caller is SessionCaller.CLIENT:
        # A client is told what it may do on a subagent, as every host has told it.
        if kind not in _CLIENT_CHILD_KINDS or kind in TREE_REFUSED_KINDS:
            return Refused(CHILD_SESSION_COMMAND_REFUSED, CHILD_SESSION_PUBLIC_ACCESS)
        return None
    return _tree_refusal(kind)


def tree_refusal(procedure: Procedure) -> Refused | None:
    """The Session Tree's refusal of `procedure` on a subagent's Session, or None.

    It answers the same for every caller, so the Session Workflow, which cannot tell who calls,
    asks only this.
    """

    return _tree_refusal(PROCEDURE_KINDS.get(procedure))


def _tree_refusal(kind: ProcedureKind | None) -> Refused | None:
    if kind is not None and (fact := TREE_REFUSED_KINDS.get(kind)) is not None:
        return Refused(CHILD_SESSION_COMMAND_REFUSED, fact)
    return None


def procedure_kind(method: str) -> ProcedureKind | None:
    """The kind of the procedure a request names on the wire; None for one that declares none."""

    return _KINDS_BY_NAME.get(method)


# Keyed by `str`, which a request's method is until it is known to name a procedure.
_KINDS_BY_NAME: Final[Mapping[str, ProcedureKind]] = {p: k for p, k in PROCEDURE_KINDS.items()}  # noqa: C416
