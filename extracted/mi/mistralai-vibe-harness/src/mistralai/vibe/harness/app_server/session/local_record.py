"""Retained local Session reads and subscriptions, independent of execution."""

import asyncio
import json
import time
import uuid
from bisect import bisect_left, bisect_right
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Collection,
    Iterable,
    Iterator,
    Sequence,
)
from dataclasses import dataclass, field
from typing import Literal, Protocol, Self

from ...runtime.agents.control_plane import SESSION_UNREADABLE, SessionControlPlaneError
from ...runtime.agents.models import ChildLineage
from ...runtime.agents.policy import SubagentPolicy
from ...runtime.hosts.local.residency import (
    DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY,
    validate_max_retained_events,
)
from ...runtime.logging import get_logger
from ...runtime.model import restore_unknown_fields, saved_unknown_fields
from ...runtime.session.callbacks import CALLBACK_BATCH_MARKER, closed_without_answer
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.events.completion import TRANSIENT_BATCH_MARKER
from ...runtime.session.events.state import SessionEventBatch
from ...runtime.session.replay_cursor import (
    ReplayEofVerdict,
    ReplayFence,
)
from ...runtime.task_ownership import wait_for_owned_task
from ...session_values import CancelledTermination, FailedTermination, ProtocolError
from .cold_history import ColdHistory, ColdHistoryRetiredError
from .local_store import (
    LocalSessionFiles,
    LocalSessionReceipts,
    LocalSessionSnapshot,
    SavedChildLineage,
    SavedSessionFence,
    _parse_event_id,
)
from .models.base import SessionModel
from .models.callbacks import CancelledCallbackOutcome, TreeCallback
from .models.common import EventId, TurnId
from .models.configuration import AgentConfig
from .models.events import (
    CallbackResolvedEvent,
    ClientEvent,
    ClientEventBatch,
    ClientTransportStreamItem,
    HistoryEntryAddedEvent,
    HistoryEntryCompletedEvent,
    HistoryEntryPatchedEncryptedEvent,
    HistoryEntryPatchedEvent,
    SessionEvent,
    SessionTerminatedEvent,
    SessionUpdatedEvent,
    ToolCallArgumentsAppendedEvent,
    TransportStreamEnded,
    TransportStreamStarted,
)
from .models.history import HistoryEntry
from .models.state import Page, PageRequest, Session, SessionState, TurnState
from .procedures.session import (
    CallbacksTreeResponse,
    CatalogArchiveParams,
    CatalogArchiveResponse,
    CatalogRenameParams,
    CatalogRenameResponse,
    ConfigReadParams,
    ConfigReadResponse,
    EventsReadParams,
    SessionHistoryListParams,
    SessionHistoryListResponse,
    SessionReadParams,
    SessionReadResponse,
    SessionStartParams,
    SessionTurnsListParams,
    SessionTurnsListResponse,
)
from .state_reducer import holds_history_entry, reduce_session_event, with_turn
from .transport import (
    CHILD_SESSION_OWN_PROCEDURES,
    ChildSessionProcedureRefusedError,
    SessionBackgroundProcessError,
    SessionCallbackRejectedError,
    SessionCallbackSettledError,
    SessionCompactionFailedError,
    SessionConfigRejectedError,
    SessionForkRejectedError,
    SessionInstructionsRejectedError,
    SessionMessageRejectedError,
    SessionRewindPendingError,
    SessionRewindRejectedError,
    SessionTerminatedError,
    SessionTurnActiveError,
    SessionTurnConflictError,
)

logger = get_logger(__name__)

# The position before a Session's first event, in the form without a Session id: an ID of no
# Session, so a cursor that names it reads any Session from its start.
_INITIAL_EVENT_ID = "local:0"
# Served Sessions resolve the callbacks left open at their end with the same outcome.
_SESSION_ENDED_OUTCOME = CancelledCallbackOutcome(reason="session ended")
RETAINED_RECORD_PROCEDURES = frozenset(
    {
        "app_server/session/read",
        "app_server/session/history/list",
        "app_server/session/turns/list",
        "app_server/session/config/read",
        "app_server/catalog/rename",
        "app_server/catalog/archive",
    }
)
# The retained procedures that only read, so a manager can serve them from a saved read model
# without taking the Session's lock.
SAVED_READ_PROCEDURES = RETAINED_RECORD_PROCEDURES - {
    "app_server/catalog/rename",
    "app_server/catalog/archive",
}
# What a public client may call on a subagent's Session. The agents controller refuses the same
# commands (`child_session_command_refused`); it serves no background process for any Session, so
# only this list names the two `backgroundProcess` procedures. A child finds only the processes in
# its own records, never its parent's or a sibling's.
_PUBLIC_CHILD_PROCEDURES = RETAINED_RECORD_PROCEDURES | {
    "app_server/info",
    "app_server/session/turn/interrupt",
    "app_server/session/callback/result",
    "app_server/session/callbacks/tree",
    "app_server/session/backgroundProcess/output",
    "app_server/session/backgroundProcess/stop",
}


def _as_stored(
    events: Iterable[SessionEvent],
    history: Page[HistoryEntry] | None,
    cold_ids: Collection[str] = frozenset(),
) -> Iterator[SessionEvent]:
    """The batch's events as a deployed host stores them: every entry is added, then completed,
    each at its own position.

    An entry added complete gets its completed event. An entry completed with no add before, as
    the message of a retried model call that streamed nothing, gets its added event.
    """
    added_in_batch: set[str] = set()
    for event in events:
        if history is not None and isinstance(event, HistoryEntryCompletedEvent):
            entry = event.entry
            if (
                entry.id not in added_in_batch
                and entry.id not in cold_ids
                and not holds_history_entry(history, entry.id, entry.index)
            ):
                yield HistoryEntryAddedEvent(entry=entry)
            added_in_batch.add(entry.id)
        yield event
        if isinstance(event, HistoryEntryAddedEvent):
            added_in_batch.add(event.entry.id)
            if event.entry.generation_status == "complete":
                yield HistoryEntryCompletedEvent(entry=event.entry)


def compute_saved_event_retention(
    events: Sequence[ClientEvent],
    event_count: int,
    *,
    max_retained_events: int,
    refuses_cursors_before_saved_events: bool,
) -> tuple[list[ClientEvent], int, int]:
    """Compute retained saved events, ``trimmed_through``, and ``reads_on_through``.

    Shared by ``LocalSessionRecord.from_snapshot`` and lock-free ``tail_saved_events`` so held,
    reopened, and lock-free readers agree identically on retention and cursor expiry.
    """
    event_list = list(events)
    no_file_held_before = (
        _require_event_number(event_list[0].event_id) - 1 if event_list else event_count
    )
    if len(event_list) > max_retained_events:
        dropped = event_list[:-max_retained_events]
        kept = event_list[-max_retained_events:]
        trimmed_through = max(no_file_held_before, _require_event_number(dropped[-1].event_id))
        return kept, trimmed_through, -1
    reads_on_through = -1 if refuses_cursors_before_saved_events else no_file_held_before
    return event_list, no_file_held_before, reads_on_through


def _event_id(session_id: str, number: int) -> EventId:
    """The ID of a Session's event: it names the Session, so another Session refuses it."""
    return f"local:{session_id}:{number}"


class LocalSessionProcedureError(RuntimeError):
    """A local Session procedure could not be applied to the current Session."""


class LocalSessionEventCursorError(LocalSessionProcedureError):
    """An events read after a cursor this Session did not give: unknown, or another Session's.

    ``owner`` is the other Session the cursor names, or ``None``.
    """

    def __init__(self, cursor: str, session_id: str, owner: str | None = None) -> None:
        detail = (
            "" if owner is None else f": it is a cursor of Session {owner}, not of {session_id}"
        )
        super().__init__(f"Unknown local Session event cursor {cursor!r}{detail}")
        self.cursor = cursor
        self.session_id = session_id
        self.owner = owner

    def __reduce__(self) -> tuple[type[Self], tuple[str, str, str | None]]:
        return type(self), (self.cursor, self.session_id, self.owner)


class LocalSessionEventCursorExpiredError(LocalSessionEventCursorError):
    """An events read after a cursor whose events are no longer retained.

    The events older than the retention window, or before a reopen that found them not saved,
    are gone; the client reads the Session again and follows its events from the new cursor.
    """

    def __init__(self, cursor: str, session_id: str, owner: str | None = None) -> None:
        super().__init__(cursor, session_id, owner)
        self.args = (
            f"Local Session event cursor {cursor!r} is older than the events retained for "
            f"{session_id}; read the Session again",
        )


class LocalSessionPageCursorError(LocalSessionProcedureError):
    """A page request with a malformed cursor: not ``offset:`` and a decimal number."""

    def __init__(self, cursor: str) -> None:
        super().__init__(f"Invalid page cursor: {cursor!r}")
        self.cursor = cursor

    def __reduce__(self) -> tuple[type[Self], tuple[str]]:
        return type(self), (self.cursor,)


class LocalSessionClosedError(LocalSessionProcedureError, SessionTerminatedError):
    """The local Session transport is closed."""


class LocalSessionMessageRejectedError(LocalSessionProcedureError, SessionMessageRejectedError):
    """The local Session Runtime rejected a message."""


class LocalSessionConfigRejectedError(LocalSessionProcedureError, SessionConfigRejectedError):
    """The local Session refused a configuration write and applied nothing."""


class LocalSessionForkRejectedError(LocalSessionProcedureError, SessionForkRejectedError):
    """The local Session refused to be forked and created nothing."""


class LocalSessionInstructionsRejectedError(
    LocalSessionProcedureError, SessionInstructionsRejectedError
):
    """The local Session refused an instructions change and applied nothing."""

    def __init__(self, message: str, *, code: str | None = None) -> None:
        SessionInstructionsRejectedError.__init__(self, message, code=code)


class LocalSessionRewindRejectedError(LocalSessionProcedureError, SessionRewindRejectedError):
    """The local Session refused an in-place rewind and changed nothing."""


class LocalSessionRewindPendingError(LocalSessionProcedureError, SessionRewindPendingError):
    """The local Session saved an in-place rewind, but its record has not taken it yet."""


class LocalSessionBusyError(LocalSessionProcedureError, SessionTurnActiveError):
    """The local Session already has an active Turn, so a Turn start, a fork or a model
    provider change by `config/write` was refused.

    ``active_turn_id`` is that Turn.
    """


class LocalSessionTurnConflictError(LocalSessionProcedureError, SessionTurnConflictError):
    """The local Turn command named a Turn that is not active."""


class LocalSessionCompactionFailedError(LocalSessionProcedureError, SessionCompactionFailedError):
    """The local Session's compaction ended without a usable summary."""


class LocalSessionCallbackSettledError(LocalSessionProcedureError, SessionCallbackSettledError):
    """The local callback was already resolved or cancelled."""


class LocalSessionCallbackRejectedError(LocalSessionProcedureError, SessionCallbackRejectedError):
    """The local callback refused an answer that does not fit it, and stays open.

    A ``LocalSessionProcedureError``, which a local Session raised for this before, so an older
    ``except`` still catches it.
    """


class LocalSessionBackgroundProcessError(LocalSessionProcedureError, SessionBackgroundProcessError):
    """A local background process procedure failed for the process it names."""


class LocalChangeSignal:
    """Wake every waiter once on the next change.

    A waiter takes `changed()` before it reads, so a change made after the read still wakes it.
    """

    def __init__(self) -> None:
        self._event = asyncio.Event()

    def changed(self) -> asyncio.Event:
        return self._event

    def notify(self) -> None:
        event, self._event = self._event, asyncio.Event()
        event.set()


class SessionEventLog(Protocol):
    """Keep the committed events of one Session after the process stops, with lock-free replay."""

    async def append(
        self,
        batch_id: str,
        events: Sequence[ClientEvent],
        *,
        start: SessionState,
        previous_event_number: int | None = None,
    ) -> None:
        """Keep one committed batch, or raise.

        ``start`` is the Session state before the batch; a log that is still empty keeps it first.
        ``previous_event_number`` links this batch to the prior durable event number for gap checks.
        """
        ...

    async def rollback_last_append(self) -> None:
        """Truncate the log back to its size before the most recent append."""
        ...

    async def truncate_after_event_number(self, max_event_number: int) -> None:
        """Remove any uncommitted trailing entries numbered above ``max_event_number``."""
        ...

    async def remove(self, *, ignore_symlink_parent: bool = False) -> None:
        """Remove this Session's persisted event log if present."""
        ...

    async def exists(self) -> bool:
        """Whether this Session's event log file currently exists on disk."""
        ...

    async def open_cursor(
        self,
        session_id: str,
        *,
        after_event_id: EventId | None = None,
        known_tip_event_number: int | None = None,
        required_batch_ids: frozenset[str] | None = None,
        expected_created_at: int | None = None,
    ) -> "SessionEventLogCursor":
        """Open a read-only cursor strictly after ``after_event_id``."""
        ...

    def open_tail_source(
        self,
        params: EventsReadParams,
        *,
        read_fence: Callable[[], Awaitable[SavedSessionFence | None]] | None = None,
        initial_fence: SavedSessionFence | None = None,
    ) -> "LockFreeTailSource":
        """Open a per-store lock-free tail source for ``params``."""
        ...


type LockFreeTailPrepareStatus = Literal["ready", "ended", "stopped"]
type LockFreeTailStepStatus = Literal["more", "wait", "ended"]


class LockFreeTailSource(Protocol):
    """Per-store source plugged into the shared lock-free tail loop."""

    @property
    def poll_interval_seconds(self) -> float: ...

    @property
    def latest_event_id(self) -> EventId: ...

    async def prepare(
        self,
        after: int,
        cursor_str: str,
        *,
        should_stop: Callable[[], bool],
    ) -> LockFreeTailPrepareStatus:
        """Validate the starting cursor against the store before ``TransportStreamStarted``."""
        ...

    async def read_next(self, batch_size: int) -> tuple[list[ClientEvent], LockFreeTailStepStatus]:
        """Read the next batch of committed events and report whether to loop, wait, or end."""
        ...


class SessionEventLogCursor(Protocol):
    """Incremental read-only cursor over committed events stored in one Session's event log."""

    @property
    def latest_event_id(self) -> EventId:
        """The latest committed event ID seen up through the current log position."""
        ...

    @property
    def last_event_number(self) -> int:
        """The highest event number consumed or acknowledged by this cursor."""
        ...

    @property
    def last_seen_durable_number(self) -> int:
        """The highest durable event number scanned from the log (including skipped duplicates)."""
        ...

    @property
    def terminated(self) -> bool:
        """Whether the scanned portion of the log already observed Session termination."""
        ...

    @property
    def at_eof(self) -> bool:
        """Whether the cursor currently sits at EOF with no buffered unread event."""
        ...

    def evaluate_eof(self, fence: ReplayFence | None) -> ReplayEofVerdict:
        """Classify EOF against a committed fence: caught up, terminated, or missing owed data."""
        ...

    def verify_handoff(
        self,
        *,
        fence: ReplayFence,
        required_through: int,
        trimmed_through: int = 0,
        event_log_gap_through: int = 0,
    ) -> None:
        """Verify no durable events are missing before handing off to the in-memory event ring."""
        ...

    async def read_batch(
        self,
        *,
        limit: int,
        max_event_number: int | None = None,
    ) -> tuple[list[ClientEvent], bool]:
        """Read up to ``limit`` committed events strictly after the last yielded event.

        Returns ``(events, exhausted)`` where ``exhausted`` is ``True`` when the file reached
        EOF or the next event exceeds ``max_event_number``.
        """
        ...


@dataclass(frozen=True, slots=True)
class LocalSessionBindingContext:
    """Where a Session sits in its tree, for a binding factory that derives state from ancestry.

    ``lineage`` is the Session's own lineage: empty for a root, the accepted start request's for a
    child. It is None when the ancestry is unknown: a saved child request from before lineage was
    recorded, or any descendant of such a child.

    ``parent_definition`` is the parent's definition at the capability revision its spawn was
    prepared under, the one the child's definition derives from: a new spawn's is the parent's
    current one, a pending spawn keeps the one it was prepared with. None for a root, or when the
    parent no longer holds that revision.
    """

    parent_session_id: str | None = None
    lineage: ChildLineage | None = field(default_factory=ChildLineage)
    parent_definition: SessionDefinition | None = None


@dataclass(slots=True)
class LocalSessionRecord:
    """Known identity and public read model, independent of a loaded worker."""

    session_id: str
    root_session_id: str
    parent_session_id: str | None = None
    name: str | None = None
    config_name: str | None = None
    agent_path: str = "/root"
    operation_id: str | None = None
    initial_command_id: str | None = None
    subagent_policy: SubagentPolicy | None = None
    # Accepted at start and kept for every later binding and spawn of this Session.
    binding_context: LocalSessionBindingContext = field(default_factory=LocalSessionBindingContext)
    child_admitted: bool = False
    has_children: bool = False
    creation_order: int = 0
    state: SessionState | None = None
    agent_config: AgentConfig | None = None
    start_params: SessionStartParams | None = None
    # The definition as the application assembled it at start, before a binding added its
    # sandbox; saved, so a reopen rebuilds the Session from it.
    definition: SessionDefinition | None = None
    # A start retried with the same `idempotency_key` returns this Turn again.
    initial_turn_id: TurnId | None = None
    # The retained events, oldest first. A Turn's streaming deltas leave when the Turn ends: the
    # completed history entries carry their final text. So the event numbers can have gaps.
    events: list[ClientEvent] = field(default_factory=list)
    max_retained_events: int = DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY.max_retained_events
    # Highest event number the record does not hold: one the retention cap dropped, or, after a
    # reopen, one no saved file held. Cursors below it must resync, but see
    # ``reads_on_through_event_number``.
    trimmed_through_event_number: int = 0
    # The floor a reopen found when no saved file held the earlier process's events, on a storage
    # that does not serve saved Sessions; else 0. While the floor stays there, a cursor below it
    # reads on from the first event the record holds, as every cursor before a reopen did before
    # events were saved.
    reads_on_through_event_number: int = 0
    # Resolved callback IDs mapped to whether they closed unanswered, bounded by
    # ``max_retained_events`` so retried answers stay idempotent after event eviction.
    resolved_callbacks: dict[str, bool] = field(default_factory=dict)
    # The streaming deltas of the running Turn, dropped from ``events`` when it ends.
    transient_event_ids: set[EventId] = field(default_factory=set)
    # Events this process numbered, the dropped deltas included.
    numbered_events: int = 0
    accepted_batch_ids: set[str] = field(default_factory=set)
    # Highest durable event number committed so far (`0` on a new Session, `None` when reopened
    # from a legacy snapshot written before `last_durable_event_number` was persisted).
    last_durable_event_number: int | None = 0
    # Highest event number at or below which `events.jsonl` may have missing or rejected rows
    # after an append or rollback failure: persisted in snapshots so readers refuse opt-in replay
    # below this floor even across reopens or lock-free reads.
    event_log_gap_through_event_number: int = 0
    # Committed event count to truncate `events.jsonl` back to before the next append after a
    # failed rollback left an uncommitted row at a reused event number.
    pending_event_log_repair_through: int | None = None
    # Unrepaired rejected-write ceiling held in memory until the next commit either truncates
    # it away or persists it into `event_log_gap_through_event_number`.
    pending_event_log_gap_through: int = 0
    # When True and ``event_log`` is readable, cursors older than ``max_retained_events`` replay
    # from ``events.jsonl`` before handing off to in-memory live events.
    replay_from_event_log: bool = False
    # True when this record was reopened from a saved snapshot rather than newly created.
    reopened: bool = False
    # Events that earlier processes numbered. A reopened Session numbers its events after them,
    # so an event ID never names two events, also in the event log.
    event_number_base: int = 0
    condition: asyncio.Condition = field(default_factory=asyncio.Condition)
    # The answers to retried `message/send` keys and interrupts, kept with the record and saved
    # with the Session, so a retry after an unload or a reopen finds them.
    receipts: LocalSessionReceipts = field(default_factory=LocalSessionReceipts)
    # Spans the message receipt lookup, Runtime commit, and receipt store.
    send_message_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # The same span for context without a message, which never waits on a busy Session.
    send_context_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # Spans the interrupted Turn lookup, Runtime commit, and append, so a concurrent retry finds
    # the entry.
    interrupt_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    closed: bool = False
    # The termination reason the Session ends with. A cancelled Session ends with none, as a
    # served one does.
    end_reason: str | None = "Session closed"
    # Set when the Runtime failed on its own, not as part of a close: the Session then ends
    # failed with this error instead of cancelled.
    end_error: ProtocolError | None = None
    failure: BaseException | None = None
    # Notified when the open callbacks or the lifetime of this record change. A manager shares
    # one signal across its records, so a tree watch wakes on any member's change.
    tree_changes: LocalChangeSignal = field(default_factory=LocalChangeSignal)
    # Each committed batch goes to the log before memory takes it.
    event_log: SessionEventLog | None = None
    # Set for a saved Session (a root with a JSON-file journal, and its children when the
    # manager saves them) while this process holds its lock: each change of the read model is
    # saved before memory takes it, so a new process can reopen the Session.
    files: LocalSessionFiles | None = None
    # Unknown fields a newer build saved on the read model snapshot or its lineage (ADR 0050).
    saved_snapshot_unknown_fields: dict[str, object] | None = None
    saved_lineage_unknown_fields: dict[str, object] | None = None
    # The history entries a reopen left in the saved read model: ``state.history`` holds only the
    # newer ones. See ``cold_history``.
    cold: ColdHistory | None = None
    # The durable events committed while the Session started, before it could save: its first
    # save saves them, so the saved events miss none.
    unsaved_events: list[ClientEvent] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_max_retained_events(self.max_retained_events)

    @classmethod
    def from_snapshot(
        cls,
        snapshot: LocalSessionSnapshot,
        *,
        saved_events: Sequence[ClientEvent] = (),
        refuses_cursors_before_saved_events: bool = False,
        replay_from_event_log: bool = False,
        subagent_policy: SubagentPolicy | None = None,
        max_retained_events: int = DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY.max_retained_events,
    ) -> Self:
        """The record of a saved Session, in its place in its tree, with its saved read model.

        It replays ``saved_events`` to a cursor that names an earlier process's event, and
        refuses one older than the events the Session retained when it saved them. A cursor
        before the events no file holds (an earlier build saved none, or they were lost) reads
        on from the first event it holds, or, with ``refuses_cursors_before_saved_events``, is
        refused: as each storage treated every cursor before a reopen before events were saved.

        A saved child was admitted: its root saved it as a child only once it ran.
        """
        lineage = snapshot.lineage
        last_durable = (
            snapshot.last_durable_event_number
            if snapshot.last_durable_event_number is not None
            else (0 if snapshot.event_count == 0 else None)
        )
        record = cls(
            session_id=snapshot.session_id,
            root_session_id=snapshot.session_id,
            subagent_policy=subagent_policy,
            state=snapshot.state,
            agent_config=snapshot.agent_config,
            start_params=snapshot.start_params,
            definition=snapshot.definition,
            max_retained_events=max_retained_events,
            accepted_batch_ids=set(snapshot.accepted_batch_ids),
            last_durable_event_number=last_durable,
            event_log_gap_through_event_number=snapshot.event_log_gap_through_event_number,
            replay_from_event_log=replay_from_event_log,
            reopened=True,
            event_number_base=snapshot.event_count,
            # A closing process unloads its Sessions without ending them, so a saved end came
            # from a disposal or a cancel: the Session serves reads and refuses commands.
            closed=snapshot.state.session.status == "terminated",
            receipts=snapshot.receipts.model_copy(deep=True),
            saved_snapshot_unknown_fields=saved_unknown_fields(snapshot),
            saved_lineage_unknown_fields=saved_unknown_fields(lineage),
        )
        retained, trimmed_through, reads_on_through = compute_saved_event_retention(
            saved_events,
            snapshot.event_count,
            max_retained_events=max_retained_events,
            refuses_cursors_before_saved_events=refuses_cursors_before_saved_events,
        )
        record.events = retained
        record.trimmed_through_event_number = trimmed_through
        record.reads_on_through_event_number = reads_on_through
        if lineage is not None:
            record.root_session_id = lineage.root_session_id
            record.parent_session_id = lineage.parent_session_id
            record.name = lineage.name
            record.config_name = lineage.config_name
            record.agent_path = lineage.agent_path
            record.operation_id = lineage.operation_id
            record.initial_command_id = lineage.initial_command_id
            record.child_admitted = True
        return record

    async def _reading_history[ParamsT, ResultT](
        self, read: Callable[[ParamsT, "_HistoryView"], ResultT], params: ParamsT
    ) -> ResultT:
        """``read`` on the history as it is now. With entries left in the saved read model, it may
        read them from disk, so it runs in a worker thread, on a view taken at once: the
        Session folds and saves batches meanwhile. A view whose cold entries were read back
        in the meantime is taken again."""
        while True:
            view = _HistoryView(self._require_state(), self.cold, self._last_event_id)
            if view.cold is None:
                return read(params, view)
            try:
                return await asyncio.to_thread(read, params, view)
            except ColdHistoryRetiredError:
                continue
            except OSError as error:
                raise SessionControlPlaneError(
                    SESSION_UNREADABLE,
                    f"The saved history of local Session {self.session_id!r} cannot be read",
                ) from error

    async def read_history[ResultT](
        self, read: Callable[[SessionState, ColdHistory | None], ResultT]
    ) -> ResultT:
        """``read`` on the resident state and the entries left on disk, as they are now; in a
        worker thread while entries are on disk (see ``_reading_history``)."""
        return await self._reading_history(lambda _params, view: read(view.state, view.cold), None)

    async def materialize_history(self) -> None:
        """Read the history entries a reopen left in the saved read model back into memory, for
        an operation over the whole history (a rewind, a fork).

        Under ``condition``, so no batch is folded or saved meanwhile.
        """
        if self.cold is None:
            return
        async with self.condition:
            await self._materialize_history()

    async def _materialize_history(self) -> None:
        """``materialize_history``; the caller holds ``condition``.

        Only the disk read runs in a worker thread. Cancelled during the read, it changes
        nothing; cancelled while the cold entries retire, the history stays loaded and
        ``condition`` stays held until they have retired.
        """
        cold = self.cold
        if cold is None or self.state is None or self.state.history is None:
            return

        def read_all() -> tuple[list[HistoryEntry], list[TurnState]]:
            return cold.entries(keep_unknown_fields=True), cold.turns(keep_unknown_fields=True)

        try:
            entries, turns = await asyncio.to_thread(read_all)
        except OSError as error:
            raise SessionControlPlaneError(
                SESSION_UNREADABLE,
                f"The saved history of local Session {self.session_id!r} cannot be read",
            ) from error
        history = self.state.history
        update: dict[str, object] = {
            "history": history.model_copy(update={"items": [*entries, *history.items]})
        }
        if turns:
            assert self.state.turns is not None  # cold Turns come only from a read model with Turns
            update["turns"] = self.state.turns.model_copy(
                update={"items": [*turns, *self.state.turns.items]}
            )
        self.state = self.state.model_copy(update=update)
        self.cold = None
        # The next save rewrites the file: a reader still on the cold entries finishes first,
        # and one that comes later takes its view again.
        # A cancelled caller still waits for the retirement, holding ``condition``.
        retire = asyncio.create_task(asyncio.to_thread(cold.retire))
        _, cancellation = await wait_for_owned_task(
            retire, failure_note="Retiring the cold history also failed"
        )
        if cancellation is not None:
            raise cancellation

    def saved_lineage(self) -> SavedChildLineage | None:
        """Where this child sits in its tree, for its saved read model; ``None`` for a root."""
        if self.parent_session_id is None:
            return None
        if self.name is None or self.operation_id is None or self.initial_command_id is None:
            raise LocalSessionProcedureError("A child Session record lacks its lineage")
        return SavedChildLineage(
            root_session_id=self.root_session_id,
            parent_session_id=self.parent_session_id,
            name=self.name,
            config_name=self.config_name,
            agent_path=self.agent_path,
            operation_id=self.operation_id,
            initial_command_id=self.initial_command_id,
        )

    def validate_public_procedure(self, method: str, *, own_session: bool = False) -> None:
        """Reject unsupported child authority before loading execution resources.

        ``own_session`` is a call from one of the Session's own Hooks.
        """
        if (
            self.parent_session_id is not None
            and self.state is not None
            and method not in _PUBLIC_CHILD_PROCEDURES
            and not (own_session and method in CHILD_SESSION_OWN_PROCEDURES)
        ):
            raise ChildSessionProcedureRefusedError(method=method, backend="local")

    def release_files(self) -> None:
        """End this process's write access; later changes stay in memory only."""
        files, self.files = self.files, None
        if files is not None:
            files.unlock()

    def discard_unsaved_files(self) -> None:
        """End this process's write access to a Session whose start failed, removing the files
        holding it left when it was never saved."""
        files, self.files = self.files, None
        if files is not None:
            files.discard_unsaved(self.session_id)

    async def read_session(self, params: SessionReadParams) -> SessionReadResponse:
        self._require_session(params.session_id)
        return await self._reading_history(self._read_session, params)

    async def request(self, method: str, params: SessionModel) -> SessionModel:
        """Serve retained reads and metadata without loading Runtime."""
        match method, params:
            case "app_server/session/read", SessionReadParams():
                return await self.read_session(params)
            case "app_server/session/history/list", SessionHistoryListParams():
                self._require_session(params.session_id)
                return await self._reading_history(self._list_history, params)
            case "app_server/session/turns/list", SessionTurnsListParams():
                self._require_session(params.session_id)
                return await self._reading_history(self._list_turns, params)
            case "app_server/session/config/read", ConfigReadParams():
                return self._read_config(params)
            case "app_server/catalog/rename", CatalogRenameParams():
                return CatalogRenameResponse(session=await self._update_catalog(params))
            case "app_server/catalog/archive", CatalogArchiveParams():
                return CatalogArchiveResponse(session=await self._update_catalog(params))
            case _:
                raise TypeError(f"Invalid retained Session procedure: {method!r}")

    async def terminate(self, *, ends: bool = True) -> None:
        """Close the record. With ``ends=False`` the Session goes on in its saved files, as when
        it leaves memory: readers must not see it end, so no end is published."""
        if self.closed:
            return
        if ends and self.state is not None:
            now = int(time.time() * 1000)
            session = self.state.session.model_copy(
                update={
                    "status": "terminated",
                    "termination": (
                        CancelledTermination(reason=self.end_reason)
                        if self.end_error is None
                        else FailedTermination(error=self.end_error)
                    ),
                    "updated_at": now,
                }
            )
            await self.publish(
                SessionEventBatch(
                    # Unique, because a reopened Session saved an earlier disposal's batch id.
                    batch_id=f"local-disposal:{session.id}:{uuid.uuid4().hex}",
                    emitted_at=now,
                    # `session_updated` is the end the Session API docs give a reader;
                    # `session_terminated` stays for protocol clients.
                    events=[
                        *self._end_open_callbacks(),
                        SessionUpdatedEvent(session=session),
                        SessionTerminatedEvent(session=session),
                    ],
                )
            )
        self.closed = True
        self.tree_changes.notify()
        await self.notify_subscribers()

    async def cancel_open_callbacks(self) -> None:
        """Resolve the open callbacks as cancelled once the run stops and can no longer use them."""
        if self.closed or self.state is None or not self.state.active_callbacks:
            return
        await self.publish(
            SessionEventBatch(
                batch_id=f"local-run-stopped:{self.session_id}:{uuid.uuid4().hex}",
                emitted_at=int(time.time() * 1000),
                events=self._end_open_callbacks(),
            )
        )

    def _end_open_callbacks(self) -> list[CallbackResolvedEvent]:
        if self.state is None:
            return []
        return [
            CallbackResolvedEvent(
                callback_id=callback.id, outcome=_SESSION_ENDED_OUTCOME, turn_id=callback.turn_id
            )
            for callback in self.state.active_callbacks
        ]

    async def publish(self, batch: SessionEventBatch) -> None:
        """Assign cursors and fold one Runtime-owned canonical event batch."""

        async with self.condition:
            if self.closed:
                raise LocalSessionProcedureError("The local Session transport is closed")
            if batch.batch_id in self.accepted_batch_ids:
                return
            cold = self.cold
            if cold is not None and cold.touched_by(batch.events):
                await self._materialize_history()
                cold = None
            state = self._require_state()
            open_callbacks = state.active_callbacks
            session_id = state.session.id
            staged_events: list[ClientEvent] = []
            cold_ids = cold.ids if cold is not None else frozenset()
            start_index = self.event_number_base + self.numbered_events
            previous_committed_id = _event_id(self.session_id, start_index)
            for payload in _as_stored(batch.events, state.history, cold_ids):
                if isinstance(payload, SessionUpdatedEvent | SessionTerminatedEvent):
                    payload = payload.model_copy(
                        update={
                            "session": payload.session.model_copy(
                                update={
                                    "root_session_id": self.root_session_id,
                                    "parent_session_id": self.parent_session_id,
                                    "title": state.session.title,
                                    "archived_at": state.session.archived_at,
                                }
                            )
                        }
                    )
                event_index = start_index + len(staged_events) + 1
                event = ClientEvent(
                    event_id=_event_id(self.session_id, event_index),
                    emitted_at=batch.emitted_at,
                    session_id=session_id,
                    root_session_id=self.root_session_id,
                    payload=payload,
                )
                state = reduce_session_event(
                    state,
                    event,
                    previous_event_id=(
                        staged_events[-1].event_id if staged_events else previous_committed_id
                    ),
                    cold_entry_ids=cold_ids,
                )
                staged_events.append(event)
            await self._commit(batch.batch_id, state, staged_events)
        if state.active_callbacks != open_callbacks:
            self.tree_changes.notify()

    async def list_accepted_turn(self, turn_id: str) -> TurnState:
        """Return a Turn the Runtime accepted, listed as running until the Runtime publishes it.

        The Runtime publishes a Turn only once its `pre_agent_turn` Hook has decided, so a read
        during the Hook would not find a Turn whose start was already acknowledged. The Runtime's
        own Turn events replace this entry. It records no event: the event stream is unchanged.
        """

        async with self.condition:
            published = await self.find_turn(turn_id)
            if published is not None:
                return published
            state = self._require_state()
            turn = TurnState(id=turn_id, status="running")
            state = with_turn(state, turn, turn_id, "running", int(time.time() * 1000))
            # A process that stops during the Hook must still list the Turn after a reopen.
            await self._save(state)
            self.state = state
            return turn.model_copy()

    async def find_turn(self, turn_id: str) -> TurnState | None:
        """A copy of the Turn the record lists with this ID, also one left on disk."""
        return await self._reading_history(_find_turn, turn_id)

    async def _update_catalog(self, params: CatalogRenameParams | CatalogArchiveParams) -> Session:
        async with self.condition:
            self._require_session(params.session_id)
            state = self._require_state()
            now = max(int(time.time() * 1000), state.session.updated_at)
            if isinstance(params, CatalogRenameParams):
                session = state.session.model_copy(
                    update={"title": params.title, "updated_at": now}
                )
            else:
                session = state.session.model_copy(
                    update={
                        "archived_at": (state.session.archived_at or now)
                        if params.archived
                        else None,
                        "updated_at": now,
                    }
                )
            event = ClientEvent(
                event_id=_event_id(
                    self.session_id, self.event_number_base + self.numbered_events + 1
                ),
                emitted_at=now,
                session_id=self.session_id,
                root_session_id=self.root_session_id,
                payload=SessionUpdatedEvent(session=session),
            )
            # The Runtime never publishes this batch again, so its ID is not kept for dedupe.
            await self._commit(
                f"local-catalog:{event.event_id}",
                reduce_session_event(state, event, previous_event_id=self._last_event_id),
                [event],
                dedupe=False,
            )
            return session.model_copy(deep=True)

    def set_initial_created_at(self, created_at: int) -> None:
        """Install the Runtime's authoritative ``created_at`` before any event is published."""
        state = self.state
        if state is None or state.session.created_at == created_at:
            return
        self.state = state.model_copy(
            update={
                "session": state.session.model_copy(
                    update={
                        "created_at": created_at,
                        "updated_at": max(state.session.updated_at, created_at),
                    }
                )
            }
        )

    async def save(self) -> None:
        """Save the read model now, for a change that no event batch carries.

        Examples are a start whose events came before its configuration, and a configuration
        write.
        """
        async with self.condition:
            await self._save(self._require_state())

    async def _commit(
        self, batch_id: str, state: SessionState, events: list[ClientEvent], *, dedupe: bool = True
    ) -> None:
        """Take one batch into the log and the saved read model, then into memory.

        The caller holds ``condition``. The log is an audit copy: a failed write leaves a gap in
        the file, never a stuck Session. The Runtime publishes a refused batch again only after
        its next state change, so a refused last batch of a Turn would hold the Turn open. The
        saved read model is what a new process reopens, so a failed save refuses the batch.
        """
        # A streaming delta is never published again, so it needs no dedupe, and no log line or
        # save: saving it would rewrite the snapshot for every streamed token. The delta that
        # adds an entry is kept, logged and saved, as on a deployed host: a reader after the Turn
        # gets the entry added, then completed.
        durable = TRANSIENT_BATCH_MARKER not in batch_id or any(
            isinstance(event.payload, HistoryEntryAddedEvent) for event in events
        )
        # A new process numbers a retried call's deltas from 0 again: never refuse them.
        dedupe = dedupe and TRANSIENT_BATCH_MARKER not in batch_id

        async def _persist_and_publish() -> None:
            next_tip = self.event_number_base + self.numbered_events + len(events)
            next_durable = next_tip if durable and events else self.last_durable_event_number
            appended_to_log = False
            append_failed = False
            # Append to the event log before saving the snapshot so a crash between the two
            # leaves `batch_id` out of `accepted_batch_ids` and reopen replays the batch cleanly
            # instead of dropping it from `events.jsonl`.
            if self.event_log is not None and durable:
                if self.pending_event_log_repair_through is not None:
                    try:
                        await self.event_log.truncate_after_event_number(
                            self.pending_event_log_repair_through
                        )
                    except Exception as repair_error:
                        append_failed = True
                        logger.warning(
                            "local_session_event_log_repair_failed",
                            session_id=self.session_id,
                            batch_id=batch_id,
                            error_type=type(repair_error).__name__,
                            exc_info=True,
                        )
                    else:
                        self.pending_event_log_repair_through = None
                        self.pending_event_log_gap_through = 0
                if not append_failed:
                    try:
                        await self.event_log.append(
                            batch_id,
                            events,
                            start=self._require_state(),
                            previous_event_number=self.last_durable_event_number,
                        )
                        appended_to_log = True
                    except Exception as error:
                        append_failed = True
                        logger.warning(
                            "local_session_event_log_append_failed",
                            session_id=self.session_id,
                            batch_id=batch_id,
                            error_type=type(error).__name__,
                            exc_info=True,
                        )
            if durable:
                previous_last_durable = self.last_durable_event_number
                previous_gap_through = self.event_log_gap_through_event_number
                self.last_durable_event_number = next_durable
                if append_failed:
                    self.event_log_gap_through_event_number = max(
                        self.event_log_gap_through_event_number,
                        self.pending_event_log_gap_through,
                        next_tip,
                    )
                try:
                    await self._save(
                        state,
                        accepted_batch_id=batch_id if dedupe else None,
                        new_events=events,
                    )
                except Exception:
                    self.last_durable_event_number = previous_last_durable
                    self.event_log_gap_through_event_number = previous_gap_through
                    if self.event_log is not None and (appended_to_log or append_failed):
                        try:
                            await self.event_log.rollback_last_append()
                        except Exception as rollback_error:
                            committed_tip = self.event_number_base + self.numbered_events
                            self.pending_event_log_repair_through = committed_tip
                            self.pending_event_log_gap_through = max(
                                self.pending_event_log_gap_through,
                                next_tip,
                            )
                            logger.warning(
                                "local_session_event_log_rollback_failed",
                                session_id=self.session_id,
                                batch_id=batch_id,
                                error_type=type(rollback_error).__name__,
                                exc_info=True,
                            )
                    raise
                except BaseException:
                    # Cancellation does not abort the save's owned write: leave `events.jsonl`
                    # intact so it matches the save if it lands, while reopen trims any
                    # uncommitted tail if it does not.
                    self.last_durable_event_number = previous_last_durable
                    self.event_log_gap_through_event_number = previous_gap_through
                    raise
            self.state = state
            self.events.extend(events)
            for event in events:
                if isinstance(event.payload, CallbackResolvedEvent):
                    self._record_resolved_callback(
                        event.payload.callback_id,
                        closed_without_answer(event.payload.outcome),
                    )
            self.numbered_events += len(events)
            if dedupe:
                self.accepted_batch_ids.add(batch_id)
            if not durable:
                self.transient_event_ids.update(event.event_id for event in events)
            else:
                if state.active_turn_id is None:
                    # The Turn ended, or the Session did.
                    self.drop_transient_events()
                elif self.transient_event_ids:
                    completed_entry_ids = {
                        event.payload.entry.id
                        for event in events
                        if isinstance(event.payload, HistoryEntryCompletedEvent)
                    }
                    if completed_entry_ids:
                        self._drop_transient_events_for_entries(completed_entry_ids)
                self._trim_retained_events()
            self.condition.notify_all()

        needs_io = durable and (
            (
                self.files is not None
                and self.definition is not None
                and self.agent_config is not None
                and self.start_params is not None
            )
            or self.event_log is not None
        )
        if needs_io:
            # Finish save, audit append, and in-memory publication atomically under `condition`
            # before propagating caller cancellation so no two commits can reuse one event ID.
            _, cancellation = await wait_for_owned_task(
                asyncio.create_task(_persist_and_publish()),
                failure_note=(
                    f"Finishing durable commit {batch_id!r} for local Session "
                    f"{self.session_id!r} failed"
                ),
            )
            if cancellation is not None:
                raise cancellation
        else:
            await _persist_and_publish()

    def _drop_transient_events_for_entries(self, entry_ids: set[str]) -> None:
        dropped = {
            event.event_id
            for event in self.events
            if event.event_id in self.transient_event_ids
            and _transient_entry_id(event) in entry_ids
        }
        if not dropped:
            return
        self.events = [event for event in self.events if event.event_id not in dropped]
        self.transient_event_ids.difference_update(dropped)

    def _record_resolved_callback(self, callback_id: str, unanswered: bool) -> None:
        self.resolved_callbacks.pop(callback_id, None)
        self.resolved_callbacks[callback_id] = unanswered
        overflow = len(self.resolved_callbacks) - self.max_retained_events
        if overflow > 0:
            for key in list(self.resolved_callbacks)[:overflow]:
                del self.resolved_callbacks[key]

    def _trim_retained_events(self) -> None:
        durable_overflow = (
            len(self.events) - len(self.transient_event_ids) - self.max_retained_events
        )
        if durable_overflow <= 0:
            return
        if not self.transient_event_ids:
            cut = durable_overflow
        else:
            dropped_durable = 0
            cut = 0
            for index, event in enumerate(self.events):
                if event.event_id not in self.transient_event_ids:
                    dropped_durable += 1
                    if dropped_durable == durable_overflow:
                        cut = index + 1
                        break
            if cut == 0:
                return
        evicted = self.events[:cut]
        self.trimmed_through_event_number = max(
            self.trimmed_through_event_number,
            _require_event_number(evicted[-1].event_id),
        )
        if self.transient_event_ids:
            self.transient_event_ids.difference_update(event.event_id for event in evicted)
        del self.events[:cut]

    def drop_transient_events(self) -> None:
        """Drop the streaming deltas of a Turn that no longer runs, which would grow memory with
        every token.

        A Session runs one Turn at a time, so every retained delta belongs to the ended Turn.
        A reader resumes by event number, so one between two deltas continues at the next kept
        event.
        """
        if not self.transient_event_ids:
            return
        self.events = [
            event for event in self.events if event.event_id not in self.transient_event_ids
        ]
        self.transient_event_ids.clear()

    async def _save(
        self,
        state: SessionState,
        *,
        accepted_batch_id: str | None = None,
        new_events: Sequence[ClientEvent] = (),
    ) -> None:
        """Save the read model in ``state``, with ``new_events``, the durable events numbered
        since the last save."""
        if self.files is None:
            return
        # A Session that is still starting has no configuration yet; its start saves it once.
        if self.definition is None or self.agent_config is None or self.start_params is None:
            self.unsaved_events.extend(new_events)
            return
        events = [*self.unsaved_events, *new_events]
        # A new process must fold a callback opening again: its restored Runtime opens a
        # still-pending callback with the same batch ID, after this process's close resolved it.
        accepted_batch_ids = sorted(
            batch_id
            for batch_id in (*self.accepted_batch_ids, accepted_batch_id)
            if batch_id is not None and CALLBACK_BATCH_MARKER not in batch_id
        )
        self.files.set_has_children(self.has_children)
        lineage = self.saved_lineage()
        snapshot = LocalSessionSnapshot(
            session_id=self.session_id,
            lineage=None
            if lineage is None
            else restore_unknown_fields(lineage, self.saved_lineage_unknown_fields),
            definition=self.definition,
            # A pending retry is live output: a reopened Session has no call waiting for it.
            state=state.model_copy(update={"retrying": None}),
            agent_config=self.agent_config,
            start_params=self.start_params,
            accepted_batch_ids=accepted_batch_ids,
            event_count=self.event_number_base + self.numbered_events + len(new_events),
            last_durable_event_number=self.last_durable_event_number,
            event_log_gap_through_event_number=self._effective_event_log_gap_through(),
            receipts=self.receipts.model_copy(deep=True),
        )
        restore_unknown_fields(snapshot, self.saved_snapshot_unknown_fields)
        await self.files.save(snapshot, cold=self.cold, events=events)
        self.unsaved_events.clear()

    def _effective_event_log_gap_through(self) -> int:
        return max(self.event_log_gap_through_event_number, self.pending_event_log_gap_through)

    def _replay_fence(self) -> ReplayFence:
        return ReplayFence(
            event_count=self.event_number_base + self.numbered_events,
            last_durable_event_number=self.last_durable_event_number,
            terminated=self.closed,
            accepted_batch_ids=frozenset(self.accepted_batch_ids),
            event_log_gap_through=self._effective_event_log_gap_through(),
        )

    async def _open_log_cursor(
        self,
        log: SessionEventLog,
        cursor: str,
        after: int,
    ) -> SessionEventLogCursor:
        floor = self.trimmed_through_event_number
        if after < self._effective_event_log_gap_through():
            raise LocalSessionEventCursorExpiredError(cursor, self.session_id)
        known_tip = self.event_number_base + self.numbered_events
        try:
            log_cursor = await log.open_cursor(
                self.session_id,
                after_event_id=cursor,
                known_tip_event_number=known_tip,
                required_batch_ids=frozenset(self.accepted_batch_ids) if not self.events else None,
                expected_created_at=self._require_state().session.created_at,
            )
        except LocalSessionEventCursorExpiredError:
            raise
        except LocalSessionEventCursorError as error:
            # The cursor is within this Session's known event count, so its absence from the
            # log means the log does not cover it (for example after a failed append).
            raise LocalSessionEventCursorExpiredError(cursor, self.session_id) from error
        if log_cursor.at_eof:
            log_cursor.verify_handoff(
                fence=self._replay_fence(),
                required_through=floor,
                trimmed_through=floor,
                event_log_gap_through=self.event_log_gap_through_event_number,
            )
        return log_cursor

    async def read_events(
        self,
        params: EventsReadParams,
        *,
        attachment_closed: Callable[[], bool] = lambda: False,
        execution_closed: Callable[[], bool] = lambda: False,
    ) -> AsyncIterator[ClientTransportStreamItem]:
        """Replay retained events after a cursor and follow the live local tail."""

        self._require_session(params.session_id)
        cursor = params.after_event_id or _INITIAL_EVENT_ID
        owner, after = _parse_event_id(cursor)
        if owner is not None and owner != self.session_id:
            # Its event number can name an event of this Session too: read by it, the cursor
            # would skip or repeat events.
            raise LocalSessionEventCursorError(cursor, self.session_id, owner)
        # A reopen restores the events an earlier process saved, so a cursor of that process
        # reads on as it would there, or is refused once its events are no longer retained. A
        # cursor without a Session id is one an older Harness gave: it is taken as this Session's.
        if after is None or after > self.event_number_base + self.numbered_events:
            raise LocalSessionEventCursorError(cursor, self.session_id)
        log = self.event_log if self.replay_from_event_log else None
        log_cursor: SessionEventLogCursor | None = None
        if log is None:
            if self._expired(after):
                raise LocalSessionEventCursorExpiredError(cursor, self.session_id)
        elif after < self.trimmed_through_event_number:
            log_cursor = await self._open_log_cursor(log, cursor, after)
        yield TransportStreamStarted()
        latest_event_id = self._last_event_id
        while True:
            if log is not None:
                while True:
                    if attachment_closed():
                        latest_event_id = self._last_event_id
                        break
                    floor = self.trimmed_through_event_number
                    if after >= floor:
                        if log_cursor is not None:
                            log_cursor.verify_handoff(
                                fence=self._replay_fence(),
                                required_through=floor,
                                trimmed_through=floor,
                                event_log_gap_through=self._effective_event_log_gap_through(),
                            )
                        log_cursor = None
                        break
                    if after < self._effective_event_log_gap_through():
                        raise LocalSessionEventCursorExpiredError(
                            _event_id(self.session_id, after), self.session_id
                        )
                    if log_cursor is None:
                        log_cursor = await self._open_log_cursor(
                            log,
                            _event_id(self.session_id, after),
                            after,
                        )
                    max_durable = (
                        min(floor, self.last_durable_event_number)
                        if self.last_durable_event_number is not None
                        else floor
                    )
                    events, exhausted = await log_cursor.read_batch(
                        limit=params.batch_size,
                        max_event_number=max_durable,
                    )
                    if after < self._effective_event_log_gap_through():
                        raise LocalSessionEventCursorExpiredError(
                            _event_id(self.session_id, after), self.session_id
                        )
                    after = max(after, log_cursor.last_seen_durable_number)
                    if events:
                        after = max(after, _require_event_number(events[-1].event_id))
                        yield ClientEventBatch(events=events)
                        continue
                    if exhausted:
                        log_cursor.verify_handoff(
                            fence=self._replay_fence(),
                            required_through=max_durable,
                            trimmed_through=max_durable,
                            event_log_gap_through=self._effective_event_log_gap_through(),
                        )
                        after = max(after, floor)
                        log_cursor = None
                        break
            if attachment_closed():
                latest_event_id = self._last_event_id
                break
            async with self.condition:
                # By number, not by position: an ended Turn's deltas leave ``events``.
                while (
                    not attachment_closed()
                    and not self._expired(after)
                    and self._first_event_after(after) >= len(self.events)
                    and self.failure is None
                    and not self.closed
                    and not execution_closed()
                ):
                    await self.condition.wait()
                if attachment_closed():
                    latest_event_id = self._last_event_id
                    break
                if self._expired(after):
                    if log is None:
                        raise LocalSessionEventCursorExpiredError(
                            _event_id(self.session_id, after), self.session_id
                        )
                    log_cursor = None
                    continue
                index = self._first_event_after(after)
                if index < len(self.events):
                    events = self.events[index : index + params.batch_size]
                    after = _require_event_number(events[-1].event_id)
                elif self.failure is not None:
                    raise self.failure
                else:
                    latest_event_id = self._last_event_id
                    break
            yield ClientEventBatch(events=events)
        yield TransportStreamEnded(
            reason="client_closed" if attachment_closed() else "server_closed",
            latest_event_id=latest_event_id,
        )

    async def notify_subscribers(self) -> None:
        """Reevaluate stream predicates after an attachment changes lifetime."""
        async with self.condition:
            self.condition.notify_all()

    def _read_config(self, params: ConfigReadParams) -> ConfigReadResponse:
        self._require_session(params.session_id)
        if self.agent_config is None:
            raise LocalSessionProcedureError("The local Session configuration is unavailable")
        return ConfigReadResponse(config=self.agent_config.model_copy(deep=True))

    def _read_session(self, params: SessionReadParams, view: "_HistoryView") -> SessionReadResponse:
        state, cold = view.state, view.cold
        # Page before copying: a paged read copies its pages, not the whole history.
        pages: dict[str, object] = {}
        if params.history is not None:
            pages["history"] = _build_history_page(
                cold, state.history.items if state.history else [], params.history
            )
        elif cold is not None and state.history is not None:
            pages["history"] = state.history.model_copy(
                update={"items": [*cold.entries(), *state.history.items]}
            )
        resident_turns = state.turns.items if state.turns else []
        if params.turns is not None:
            pages["turns"] = _build_turn_page(cold, resident_turns, params.turns)
        elif cold is not None and cold.turn_count:
            assert state.turns is not None
            pages["turns"] = state.turns.model_copy(
                update={"items": [*cold.turns(), *resident_turns]}
            )
        return SessionReadResponse(
            state=state.model_copy(update=pages).model_copy(deep=True),
            last_event_id=view.last_event_id,
        )

    def _list_history(
        self, params: SessionHistoryListParams, view: "_HistoryView"
    ) -> SessionHistoryListResponse:
        history, cold = view.state.history, view.cold
        items = list(history.items if history is not None else [])
        if params.turn_id is None:
            return SessionHistoryListResponse(page=_build_history_page(cold, items, params.page))
        if cold is not None:
            # As the record saves it: a JSON string, without escapes beyond JSON's own.
            needle = json.dumps(params.turn_id, ensure_ascii=False)[1:-1].encode()
            items = [*cold.matching(needle), *items]
        items = [entry for entry in items if entry.turn_id == params.turn_id]
        return SessionHistoryListResponse(
            page=_build_page(items, params.page, position=_entry_index)
        )

    def _list_turns(
        self, params: SessionTurnsListParams, view: "_HistoryView"
    ) -> SessionTurnsListResponse:
        turns = view.state.turns
        items = list(turns.items if turns is not None else [])
        return SessionTurnsListResponse(page=_build_turn_page(view.cold, items, params.page))

    @property
    def _last_event_id(self) -> EventId:
        # A reopened Session continues the cursor of the process that saved it.
        return _event_id(self.session_id, self.event_number_base + self.numbered_events)

    def _expired(self, number: int) -> bool:
        """Whether a cursor at ``number`` must resync: the record no longer holds the events
        after it."""
        return (
            number < self.trimmed_through_event_number
            and self.trimmed_through_event_number > self.reads_on_through_event_number
        )

    def _first_event_after(self, number: int) -> int:
        """The position in ``events`` of the first retained event numbered after ``number``."""
        return bisect_right(
            self.events, number, key=lambda event: _require_event_number(event.event_id)
        )

    def _require_state(self) -> SessionState:
        if self.state is None:
            raise LocalSessionProcedureError("No local Session has been started")
        return self.state

    def _require_session(self, session_id: str) -> None:
        if self.start_params is None:
            raise LocalSessionProcedureError("No local Session has been started")
        if self._require_state().session.id != session_id:
            raise LocalSessionProcedureError(f"Unknown local Session {session_id!r}")


def _transient_entry_id(event: ClientEvent) -> str | None:
    payload = event.payload
    if isinstance(
        payload,
        HistoryEntryPatchedEvent
        | HistoryEntryPatchedEncryptedEvent
        | ToolCallArgumentsAppendedEvent,
    ):
        return payload.entry_id
    return None


def _event_number(event_id: EventId) -> int | None:
    """The number in a local event ID, with or without its Session id, or None for another ID."""
    return _parse_event_id(event_id)[1]


def _require_event_number(event_id: EventId) -> int:
    number = _event_number(event_id)
    if number is None:
        raise ValueError(f"Not a local Session event ID: {event_id!r}")
    return number


def build_callbacks_tree(
    session_id: str, records: Iterable[LocalSessionRecord]
) -> CallbacksTreeResponse:
    """List the open callbacks of one Session and of its admitted descendants.

    The addressed Session comes first, then descendants by agent path; each owner's callbacks
    keep the order they opened in. A Session that failed or closed can no longer take an
    answer, so its last callbacks are left out; its descendants stay listed.
    """

    members: dict[str, LocalSessionRecord] = {}
    for record in records:
        if record.state is None:
            continue
        if record.session_id == session_id or (
            record.parent_session_id is not None and record.child_admitted
        ):
            members[record.session_id] = record
    addressed = members.get(session_id)
    if addressed is None:
        return CallbacksTreeResponse(session_id=session_id, callbacks=[])
    descendants = [
        record
        for record in members.values()
        if record is not addressed and _descends_from(record, session_id, members)
    ]
    descendants.sort(key=lambda record: record.agent_path)
    return CallbacksTreeResponse(
        session_id=session_id,
        callbacks=[
            TreeCallback(
                session_id=record.session_id,
                parent_session_id=record.parent_session_id,
                agent_path=record.agent_path,
                callback=callback.model_copy(deep=True),
            )
            for record in (addressed, *descendants)
            if record.state is not None and record.failure is None and not record.closed
            for callback in record.state.active_callbacks
        ],
    )


def _descends_from(
    record: LocalSessionRecord, ancestor_id: str, members: dict[str, LocalSessionRecord]
) -> bool:
    parent_id = record.parent_session_id
    while parent_id is not None:
        if parent_id == ancestor_id:
            return True
        parent = members.get(parent_id)
        if parent is None:
            # An ancestor that is not a member (not admitted yet) hides its subtree.
            return False
        parent_id = parent.parent_session_id
    return False


async def watch_callbacks_tree(
    read: Callable[[], CallbacksTreeResponse],
    changes: LocalChangeSignal,
    *,
    ended: Callable[[], bool],
) -> AsyncIterator[CallbacksTreeResponse]:
    """Yield the tree list now, then again each time it changes, until `ended()` holds."""

    previous: CallbacksTreeResponse | None = None
    while True:
        changed = changes.changed()
        current = read()
        if current != previous:
            previous = current
            yield current
        if ended():
            return
        await changed.wait()


@dataclass(frozen=True, slots=True)
class _HistoryView:
    """The history a read serves: the resident state, and the entries left on disk."""

    state: SessionState
    cold: ColdHistory | None
    last_event_id: EventId


def _build_history_page(
    cold: ColdHistory | None, resident: list[HistoryEntry], request: PageRequest
) -> Page[HistoryEntry]:
    """``_build_page`` over the whole history: the cold entries, then the resident ones. Reads
    only the cold entries the page holds. Its cursors name entry indexes."""
    if cold is None:
        return _build_page(resident, request, position=_entry_index)

    def index_of(offset: int) -> int:
        return cold.index_at(offset) if offset < cold.count else resident[offset - cold.count].index

    return _build_cold_page(cold.count, cold.entries, resident, request, index_of=index_of)


def _entry_index(entry: HistoryEntry) -> int:
    return entry.index


def _build_turn_page(
    cold: ColdHistory | None, resident: list[TurnState], request: PageRequest
) -> Page[TurnState]:
    """``_build_history_page`` for the Turns."""
    if cold is None or not cold.turn_count:
        return _build_page(resident, request)
    return _build_cold_page(cold.turn_count, cold.turns, resident, request)


def _build_cold_page[ItemT](
    count: int,
    read_cold: Callable[[int, int], list[ItemT]],
    resident: list[ItemT],
    request: PageRequest,
    *,
    index_of: Callable[[int], int] | None = None,
) -> Page[ItemT]:
    page = _build_page(range(count + len(resident)), request, position=index_of)
    cold_positions = [position for position in page.items if position < count]
    read: dict[int, ItemT] = {}
    if cold_positions:
        low, high = min(cold_positions), max(cold_positions) + 1
        read = dict(zip(range(low, high), read_cold(low, high), strict=True))
    return Page(
        items=[
            read[position] if position < count else resident[position - count]
            for position in page.items
        ],
        next_cursor=page.next_cursor,
        previous_cursor=page.previous_cursor,
    )


def _find_turn(turn_id: str, view: "_HistoryView") -> TurnState | None:
    for turn in view.state.turns.items if view.state.turns is not None else []:
        if turn.id == turn_id:
            return turn.model_copy(deep=True)
    return None if view.cold is None else view.cold.turn(turn_id)


def check_page_request(request: PageRequest | None) -> None:
    """Raise ``LocalSessionPageCursorError`` when ``request`` has a malformed cursor."""
    if request is not None and request.cursor is not None:
        _cursor_value(request.cursor)


def _build_page[ItemT](
    items: Sequence[ItemT],
    request: PageRequest,
    *,
    position: Callable[[ItemT], int] | None = None,
) -> Page[ItemT]:
    """One page of ``items``. A cursor holds an offset into ``items`` or, with ``position``, an
    item's own position, which strictly ascends (the event producer allocates increasing indexes
    and the cold loader refuses any that do not) and may have gaps (a rewind leaves some): a
    cursor in a gap names the item after it. The history pages take positions (the app server
    builds their cursors from entry indexes); the Turn pages take offsets."""
    offset = len(items) if request.direction == "backward" else 0
    if request.cursor is not None:
        value = _cursor_value(request.cursor)
        offset = value if position is None else bisect_left(items, value, key=position)

    def cursor_at(at: int) -> str:
        if position is None:
            return f"offset:{at}"
        return f"offset:{position(items[at]) if at < len(items) else position(items[-1]) + 1}"

    if request.direction == "backward":
        next_offset = max(0, offset - request.limit)
        selected = list(reversed(items[next_offset:offset]))
        return Page(
            items=selected,
            next_cursor=(cursor_at(next_offset) if next_offset > 0 else None),
            previous_cursor=(
                cursor_at(min(len(items), offset + request.limit)) if offset < len(items) else None
            ),
        )

    selected = list(items[offset : offset + request.limit])
    next_offset = offset + len(selected)
    return Page(
        items=selected,
        next_cursor=(cursor_at(next_offset) if next_offset < len(items) else None),
        previous_cursor=(cursor_at(max(0, offset - request.limit)) if offset > 0 else None),
    )


def _cursor_value(cursor: str) -> int:
    raw = cursor.removeprefix("offset:")
    if raw == cursor or not raw.isascii() or not raw.isdecimal():
        raise LocalSessionPageCursorError(cursor)
    return int(raw)
