"""In-process Session control plane; workers own execution, attachments do not."""

import asyncio
import contextlib
import functools
import os
import secrets
import time
from collections.abc import (
    AsyncGenerator,
    AsyncIterator,
    Awaitable,
    Callable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import AbstractAsyncContextManager, AsyncExitStack, asynccontextmanager
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path
from typing import Literal, Self
from uuid import UUID, uuid4

from pydantic import JsonValue

from ...agent_messages import AgentMessageRecipient, AgentMessageSource
from ...core import protocol as core_protocol
from ...runtime.agents.child_operations.state import has_pending_child_operations
from ...runtime.agents.commands import (
    build_agent_command,
    message_path_is_allowed,
    session_id_target_is_allowed,
)
from ...runtime.agents.control_plane import (
    SESSION_IN_USE,
    SESSION_NOT_FOUND,
    SESSION_RELOAD_FAILED,
    SESSION_UNREADABLE,
    AgentMessageRouting,
    AgentResultRouting,
    AgentTaskRouting,
    CountActiveRequest,
    CountActiveResult,
    EncryptedAgentRequest,
    SendAgentMessageRequest,
    SendAgentResultRequest,
    SendAgentTaskRequest,
    SendCommandRequest,
    SendSessionCommandRequest,
    SessionControlPlane,
    SessionControlPlaneError,
    SessionLoss,
)
from ...runtime.agents.execution import AgentRuntimeBinding
from ...runtime.agents.models import (
    AgentTopology,
    ChildLineage,
    ChildRecord,
    FailedChild,
    IdleChild,
    RunningChild,
    StartSessionRequest,
    StartSessionResult,
    uuid7,
)
from ...runtime.agents.policy import (
    SubagentPolicy,
    select_refusal_agent_paths,
    tree_subagent_policy,
)
from ...runtime.backoff import capped_backoff_seconds
from ...runtime.capabilities import (
    DEFAULT_CALLBACK_TIMEOUT,
)
from ...runtime.capabilities.app_tool_calls import (
    DEFAULT_APP_TOOL_CALL_POLICY,
    AppToolCallPolicy,
)
from ...runtime.completion.budget import CompletionBudget
from ...runtime.completion.config import CompletionConfig, build_completion_provider
from ...runtime.completion.metadata import CompletionMetadata
from ...runtime.completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...runtime.completion.provider import CompletionProvider
from ...runtime.hosts.local.journal import (
    JsonFileSessionJournal,
    in_memory_journal,
)
from ...runtime.hosts.local.residency import (
    DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY,
    LocalSessionResidencyPolicy,
)
from ...runtime.hosts.local.session import MovedTools
from ...runtime.http_pool import HttpTransportPool
from ...runtime.logging import get_logger, session_log_ids
from ...runtime.observability import ObservabilitySink
from ...runtime.processes import DEFAULT_BACKGROUND_PROCESS_LIMIT, BackgroundProcessGateway
from ...runtime.session.commands import (
    AgentMessageAccepted,
    SessionCommand,
    SessionCommandAccepted,
    SessionCommandResult,
    StartTurnCommand,
)
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.fork import (
    ForkConfigRejectedError,
    ForkCut,
    ForkReceipt,
    ForkStart,
    fork,
)
from ...runtime.session.intake import DEFAULT_SESSION_INTAKE_LIMITS, SessionIntakeLimits
from ...runtime.session.journal import SessionJournal
from ...runtime.session.model_wait import DEFAULT_MODEL_WAIT_POLICY, ModelWaitPolicy
from ...runtime.session.processes import (
    DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
    DEFAULT_PROCESS_WATCHER_POLICY,
    BackgroundNotificationPolicy,
    BackgroundProcessSupervisor,
    ProcessWatcherPolicy,
)
from ...runtime.session.programs import DEFAULT_PROGRAM_EXECUTION_POLICY, ProgramExecutionPolicy
from ...runtime.session.state import RuntimeSessionState
from ...runtime.session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from ...runtime.session_directory import SessionToolsHandler, SessionToolsPolicy
from ...runtime.session_directory.tools import SESSIONS_LIST_TOOL_NAME, SESSIONS_READ_TOOL_NAME
from ...runtime.task_ownership import wait_for_owned_task
from ...runtime.tools.handler import BuiltinToolHandler
from ...runtime.tools.processes import BUILTIN_PROCESS_TOOLS
from ...session_values import CancelledTermination
from .cold_history import ColdHistory
from .local_binding import (
    LocalSessionBinding,
    LocalSessionBindingFactory,
    LocalSessionContextualBindingFactory,
    LocalSessionWorkspace,
    SessionResidency,
    SessionTable,
    UnloadedChild,
    default_binding,
)
from .local_child_ends import ChildSessionEnds
from .local_event_log_reader import (
    is_safe_session_id,
    tail_lock_free_events,
)
from .local_execution import (
    CompletionObservationContexts,
    GenAITurnTraceParents,
    LocalSessionClosedError,
    LocalSessionExecution,
    LocalSessionProcedureError,
    LocalSessionRecord,
)
from .local_lifetime import finish_local_cleanup
from .local_listing import (
    ListedSession,
    is_listed,
    list_catalog,
    list_subagents,
    listed_session_ids,
    require_record,
)
from .local_record import (
    RETAINED_RECORD_PROCEDURES,
    SAVED_READ_PROCEDURES,
    LocalChangeSignal,
    LocalSessionBindingContext,
    LocalSessionBusyError,
    LocalSessionConfigRejectedError,
    LocalSessionEventCursorExpiredError,
    LocalSessionTurnConflictError,
    LockFreeTailSource,
    SessionEventLog,
    _event_id,
    build_callbacks_tree,
    watch_callbacks_tree,
)
from .local_saved import (
    DEFAULT_SAVED_EVENTS_READ_POLICY,
    InspectedUnloadedChild,
    SavedSessions,
    SavedSessionsPolicy,
    SessionStorage,
    check_reopen,
    check_saved_root,
    child_reopen_refusal,
    file_journal,
    inspect_unloaded_children,
    journal_behind_broken_link,
    load_saved_journal,
    read_saved_files,
    read_session_summary,
    saved_journal,
    saved_running_turn_id,
    saved_tree,
    with_committed_config,
)
from .local_saved_tail import SavedEventsTailSource
from .local_session_directory import LocalSessionDirectory
from .local_store import (
    LocalSessionFiles,
    SavedSessionFence,
    has_saved_read_model,
    load_saved_snapshot,
    refuse_saved_by_newer_build,
    remove_saved_files,
    write_delete_plan,
)
from .models.base import SessionModel
from .models.common import EventId
from .models.configuration import AgentHarnessState
from .models.configuration import SubagentPolicy as SubagentPolicyConfig
from .models.content import TextContentBlock
from .models.events import (
    ClientEventBatch,
    ClientTransportStreamItem,
    TransportStreamEnded,
    TransportStreamStarted,
)
from .models.history import CheckpointHistoryEntry
from .models.state import Session, SessionState
from .procedures.session import (
    BackgroundProcessOutputChunk,
    BackgroundProcessOutputParams,
    CallbacksTreeParams,
    CallbacksTreeResponse,
    CatalogDeleteResponse,
    CatalogListParams,
    CatalogListResponse,
    ConfigWriteParams,
    ConfigWriteResponse,
    EventsReadParams,
    RootsScope,
    SessionCancelParams,
    SessionCancelResponse,
    SessionForkParams,
    SessionForkResponse,
    SessionHistoryListParams,
    SessionReadParams,
    SessionReadResponse,
    SessionStartParams,
    SessionStartResponse,
    SubagentsListParams,
    SubagentsListResponse,
    TurnInterruptParams,
    TurnSteerParams,
    TurnSteerResponse,
)
from .procedures.session import ContextMessage as SessionContextMessage
from .transport import (
    ChildSessionProcedureRefusedError,
    SessionBusyError,
    SessionEncryptionMismatchError,
    SessionEncryptionRequiredError,
    SessionIdempotencyConflictError,
    SessionMessageRejectedError,
    SessionTerminatedError,
    UnsupportedSessionProcedureError,
)

logger = get_logger(__name__)

# The least an entry saves: its ID, index and kind. A page of more entries than the history budget
# holds at that size cannot come from the resident window alone.
_SMALLEST_ENTRY_BYTES = 256
_CATALOG_DELETE = "app_server/catalog/delete"
_DELETE_ITS_ROOT = "delete its root Session, which deletes every subagent Session of its tree"


# How a Session is closed:
# - ``end``: it ends, and its parent is told, since its running Turn gets no result.
# - ``end_with_parent``: it ends with the tree being closed, so no parent is told.
# - ``unload``: a closing manager, or a Session leaving memory; a saved Session stays as its
#   files hold it, for a later reopen.
type _CloseMode = Literal["end", "end_with_parent", "unload"]

# An idle Session held loaded for a sandbox checkpoint this many unload delays in a row is likely
# held by a checkpoint that never ends: from then on each hold warns.
_UNLOAD_HOLDS_BEFORE_WARNING = 10

# A move waits this long for a Turn that just ended to finish writing itself down; a Session
# still not idle then is reported busy.
_MOVE_SETTLE_SECONDS = 5.0
# A move of a root Session: when it happened (None when only its journal holds it), and its
# previous folder and new one.
type _Move = tuple[int | None, str | None, str | None]

# A Workflow host's Activity sends an agent's command at most 3 times; a local one does the same
# unless its operator sets ``command_max_attempts``.
_COMMAND_MAX_ATTEMPTS = 3
# The recipient's answers that a resend gets again: it ended, or it refused the command as sent.
_FINAL_COMMAND_FAILURES = (
    SessionTerminatedError,
    SessionMessageRejectedError,
    SessionIdempotencyConflictError,
    UnsupportedSessionProcedureError,
    SessionEncryptionMismatchError,
    SessionEncryptionRequiredError,
)


class _SavedFilesGoneError(SessionControlPlaneError):
    """A saved Session's journal or read model is gone: still ``SESSION_NOT_FOUND`` to callers.

    A child's start saves its read model before its parent records it running, so a missing one
    never comes later: the child was saved before subagents had files of their own, or lost its
    files, as to a delete cut off partway. Any other failure, such as a lock held elsewhere or a
    file that cannot be read, may pass.
    """

    def __init__(self, message: str) -> None:
        super().__init__(SESSION_NOT_FOUND, message)


def _files_gone(message: str, *, child: bool) -> SessionControlPlaneError:
    """The error for a saved Session whose journal or read model is gone. A child's is told
    apart (``_reopen_children``); a root's reaches its caller as any ``SESSION_NOT_FOUND``."""
    if child:
        return _SavedFilesGoneError(message)
    return SessionControlPlaneError(SESSION_NOT_FOUND, message)


async def _unlocked_child(journal: JsonFileSessionJournal) -> bool:
    """Whether a saved child is never locked: it has no read model, as earlier releases saved
    children, so it cannot reopen, and its folder stays as it was saved.

    Its root's lock guards it: only the process holding its tree writes a child's files, so no
    read model appears while that process holds the root's lock. A read model that exists but
    cannot be read raises: the child is kept for a later try, never left out.
    """
    return not await asyncio.to_thread(has_saved_read_model, journal.path)


async def _unlocked_for_delete(journal: JsonFileSessionJournal) -> bool:
    """``_unlocked_child`` for a delete, which takes the lock when it cannot tell: taking it reads
    no file, and a read model that cannot be read must not keep its tree from being deleted."""
    try:
        return await _unlocked_child(journal)
    except OSError:
        return False


class _ChildMoves:
    """The moves of a root, read the first time a child that reopens asks, and kept: a root
    whose children all stay unloaded on disk reads none."""

    def __init__(self, read: Callable[[], Awaitable[Sequence[_Move]]]) -> None:
        self._read = read
        self._moves: Sequence[_Move] | None = None

    @classmethod
    def known(cls, moves: Sequence[_Move]) -> Self:
        async def read() -> Sequence[_Move]:
            return moves

        return cls(read)

    async def get(self) -> Sequence[_Move]:
        if self._moves is None:
            self._moves = await self._read()
        return self._moves


def _child_lineage(
    parent: LocalSessionBindingContext, request: StartSessionRequest
) -> ChildLineage | None:
    """The child's lineage once it extends its parent's by one layer; None when ancestry is unknown.

    A request saved before lineage was recorded, or one under a parent of unknown ancestry, starts
    as before with unknown ancestry. A known lineage that does not extend the parent's is refused.
    """

    lineage = request.lineage
    if lineage is None or parent.lineage is None:
        return None
    if (
        not lineage.layers
        or lineage.root_customization != parent.lineage.root_customization
        or lineage.root_enabled_tools != parent.lineage.root_enabled_tools
        or lineage.layers[:-1] != parent.lineage.layers
        or lineage.layers[-1].config_name != request.config_name
    ):
        raise SessionControlPlaneError(
            "invalid_lineage", "Child lineage does not extend its parent's lineage", settled=True
        )
    return lineage


@dataclass(frozen=True, eq=False, slots=True)
class CallingSession:
    """A Session as the caller of its own Session API: the handle of one Hook or tool call it runs.

    Only ``LocalSessionManager.calling_session`` makes one, and the manager knows it by identity
    until ``end_calling_session``: a request that names it is the Session's own call, never a
    client's. It names the Session it was made for, and no other Session takes it.
    """

    session_id: str


class LocalSessionManager(SessionControlPlane):
    """Host many independent Session workers under explicit application ownership.

    Safely idle workers unload according to operator policy; incoming commands
    reload the same Session before admission. Retained records keep reads and
    attachment independent of residency. With a ``JsonFileSessionJournal``, each Session,
    a root and its children, also saves its read model beside its journal and holds a file
    lock until disposal, so one process at a time can reopen the root, with its children,
    after the process that created it stops.
    """

    def __init__(
        self,
        *,
        completion_provider_factory: Callable[
            [CompletionConfig], CompletionProvider
        ] = build_completion_provider,
        binding_factory: LocalSessionBindingFactory = default_binding,
        journal_factory: Callable[[str], SessionJournal] = in_memory_journal,
        event_log_factory: Callable[[str], SessionEventLog] | None = None,
        replay_from_event_log: bool = False,
        subagent_policy: SubagentPolicy | None = None,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY,
        residency_policy: LocalSessionResidencyPolicy = DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY,
        callback_timeout: timedelta = DEFAULT_CALLBACK_TIMEOUT,
        contextual_binding_factory: LocalSessionContextualBindingFactory | None = None,
        sink: ObservabilitySink | None = None,
        genai_trace_parents: GenAITurnTraceParents | None = None,
        completion_observation_contexts: CompletionObservationContexts | None = None,
        saved_sessions: SavedSessionsPolicy | None = None,
        binds_workdir: bool = False,
        http_transport_pool: HttpTransportPool | None = None,
        fork_session_id_factory: Callable[[str], str] | None = None,
        on_tree_forgotten: Callable[[str, tuple[str, ...]], None] | None = None,
        session_tools: SessionToolsPolicy | None = None,
        command_max_attempts: int = _COMMAND_MAX_ATTEMPTS,
    ) -> None:
        """``saved_sessions`` makes the manager serve Sessions saved by earlier processes; see
        ``SavedSessionsPolicy``. Without it, only ``reopen`` brings a saved Session back.

        ``session_tools`` gives each Session this manager starts the experimental
        ``tools.sessions.list`` and ``tools.sessions.read``, with these text limits, when it has
        programmatic tool calling: each Session lists and reads the other Sessions of this
        manager through a ``LocalSessionDirectory``. ``None`` (the default) gives no Session the
        tools. A Session keeps the tools it started with: a saved Session reopened with another
        setting keeps its own, and fails a call of a tool this manager no longer runs.

        ``replay_from_event_log`` opts ``events/read`` into replaying cursors older than
        ``residency_policy.max_retained_events`` from ``event_log_factory`` (``events.jsonl``).
        By default (``False``), both held and lock-free reads use only the bounded saved event
        files (``<stem>.events.<n>.jsonl``), keeping retention uniform across stores.

        ``binds_workdir`` says that the binding factory gives a root Session the folder its
        definition's ``agent_config.workdir`` names. Only then does a ``config/write`` that
        changes ``workdir`` move a Session to another folder; otherwise ``workdir`` is
        immutable.

        ``fork_session_id_factory`` gives a fork its Session ID from its source's Session ID;
        without it, a fork gets a new UUIDv7. It must return a UUID in canonical form
        (lowercase, with hyphens) that no Session has or had: a repeat of a key whose fork was
        deleted would otherwise return the new Session. A key that keeps a receipt calls it once:
        a repeat of the key returns the fork that the first request created. Any other ID
        raises ``ValueError``, and an ID the manager already knows is refused as a start with
        that ID is; neither keeps a receipt, so a repeat of the key calls the factory again. An
        exception the factory raises reaches the fork's caller unchanged.

        ``command_max_attempts`` caps the sends of one agent's command (``send_command``) after
        failures that may pass.
        """
        if contextual_binding_factory is not None and binding_factory is not default_binding:
            raise ValueError("Pass binding_factory or contextual_binding_factory, not both")
        if (
            isinstance(command_max_attempts, bool)
            or not isinstance(command_max_attempts, int)
            or command_max_attempts < 1
        ):
            raise ValueError("Local command attempts must be an integer of at least 1")
        self._command_max_attempts = command_max_attempts
        self._completion_provider_factory = completion_provider_factory
        self._http_transport_pool = http_transport_pool
        self._binding_factory = binding_factory
        self._contextual_binding_factory = contextual_binding_factory
        self._journal_factory = journal_factory
        self._event_log_factory = event_log_factory
        self._replay_from_event_log = replay_from_event_log
        self._subagent_policy = subagent_policy
        self._intake_limits = intake_limits
        self._program_policy = program_policy
        self._wait_policy = wait_policy
        self._turn_policy = turn_policy
        self._notification_policy = notification_policy
        self._process_watcher_policy = process_watcher_policy
        self._app_tool_call_policy = app_tool_call_policy
        self._completion_policy = completion_policy
        self._residency_policy = residency_policy
        self._binds_workdir = binds_workdir
        self._fork_session_id_factory = fork_session_id_factory
        self._callback_timeout = callback_timeout
        self._sink = sink
        self._genai_trace_parents = genai_trace_parents
        self._completion_observation_contexts = completion_observation_contexts
        self._saved_events_read_policy = (
            saved_sessions.events_read_policy
            if saved_sessions is not None
            else DEFAULT_SAVED_EVENTS_READ_POLICY
        )
        self._storage = (
            SavedSessions(journal_factory, saved_sessions)
            if saved_sessions is not None
            else SessionStorage()
        )
        self._listing_owner = str(uuid4())
        self._sessions = SessionTable()
        # Each Session Tree's budget, by root, shared by the root and its subagents: None for a
        # tree without one, fixed by its root's first binding until the tree is forgotten. A
        # saved root that leaves memory keeps it, so its reopen goes on counting.
        self._completion_budgets: dict[str, CompletionBudget | None] = {}
        # Shared by every record, so a callbacks tree watch wakes on any member's change.
        self._tree_changes = LocalChangeSignal()
        # The handles of the Hook and tool calls that run now, each the caller of its own Session.
        self._calling_sessions: set[CallingSession] = set()
        # Guards the set of Session Trees. Each tree has its own lock, so opening or closing
        # one tree's sandbox does not wait for another tree's.
        self._lifecycle_lock = asyncio.Lock()
        self._close_task: asyncio.Task[None] | None = None
        # Set when `close()` begins so lock-free event-log tail loops stop without waiting on
        # their poll interval.
        self._closed_signal = asyncio.Event()
        # Notified when any record enters `_sessions.records`, so a lock-free `events.jsonl`
        # tail wakes immediately to hand off to in-memory streaming (including deltas).
        self._record_loaded = LocalChangeSignal()
        self._child_ends = ChildSessionEnds(
            self._sessions.records, self._deliver, closing=lambda: self._close_task is not None
        )
        # The end of each Session Tree being cancelled, by root; it leaves once the tree ended.
        self._cancels: dict[str, asyncio.Task[None]] = {}
        # The delete of each tree being deleted, by the Session ID it was asked for; a second
        # delete of the same Session waits for it and gets its answer.
        self._deletes: dict[str, asyncio.Task[CatalogDeleteResponse]] = {}
        # Forks run one at a time, so a repeat of a fork's key waits for the first to settle.
        self._fork_lock = asyncio.Lock()
        # Set, by root, once a tree being reopened is whole again or dropped. Until then its
        # Sessions are in the table but not ready, so a request for them waits.
        self._reopening: dict[str, asyncio.Event] = {}
        # The deadline of each tree reopen that runs, by root. A close brings it forward to now: a
        # reopen whose setup waits on I/O that never ends, such as a sandbox's, then stops.
        self._reopen_deadlines: dict[str, asyncio.Timeout] = {}
        # Journal-only root moves found at reopen before the read model recorded them, kept per
        # held root so unloaded children follow them when reopened on demand.
        self._reopen_moves: dict[str, tuple[int, tuple[str | None, str | None]]] = {}
        self._on_tree_forgotten = on_tree_forgotten
        self._session_tools = session_tools
        # Ended root Sessions retained when ``max_retained_sessions`` is set, oldest first.
        self._ended_roots: dict[str, None] = {}
        # Non-streaming client holds per root Session ID (``retain_tree`` / ``unretain_tree``).
        self._held_trees: dict[str, int] = {}
        self._eviction_task: asyncio.Task[None] | None = None

    @property
    def binds_workdir(self) -> bool:
        """Whether this manager moves Sessions to another folder; see ``binds_workdir``."""
        return self._binds_workdir

    async def create_session(
        self,
        params: SessionStartParams,
        *,
        session_id: str | None = None,
        definition: SessionDefinition | None = None,
    ) -> SessionStartResponse:
        """Create an application-owned root using the ordinary start response."""
        return await self._create_root(params, session_id=session_id, definition=definition)

    async def _create_root(
        self,
        params: SessionStartParams,
        *,
        session_id: str | None = None,
        definition: SessionDefinition | None = None,
        seed: ForkCut | None = None,
        retries_unsaved: bool = False,
    ) -> SessionStartResponse:
        """Create a root as ``create_session`` does.

        With ``seed``, the root starts from Turns copied from another Session, such as a fork's,
        instead of the history ``params`` imports. With ``retries_unsaved``, the start repeats
        one under the same ID that the caller reserved, so a journal an earlier attempt saved
        under this ID, with no read model, is removed first; another Session's files are refused
        as before.
        """
        async with self._lifecycle_lock:
            self._ensure_open()
            identity = session_id or _new_session_id()
            if self._sessions.knows(identity):
                raise LocalSessionProcedureError(f"Session {identity!r} already exists")
            tree_lock = self._sessions.reserve_tree(identity)
            # Taken before the manager lock is let go, so a close waits for this start.
            await tree_lock.acquire()
        try:
            definition = definition or SessionDefinition(agent_config=params.agent_config)
            record = LocalSessionRecord(
                session_id=identity,
                root_session_id=identity,
                subagent_policy=tree_subagent_policy(
                    definition.agent_config, self._subagent_policy
                ),
                max_retained_events=self._residency_policy.max_retained_events,
                replay_from_event_log=self._replay_from_event_log,
            )
            try:
                return await self._open(
                    record, definition, params, seed=seed, retries_unsaved=retries_unsaved
                )
            except BaseException:
                self._sessions.release_tree(identity)
                self._tree_changes.notify()
                self._completion_budgets.pop(identity, None)
                raise
        finally:
            tree_lock.release()

    async def reopen(self, session_id: str, definition: SessionDefinition) -> None:
        """Load a root Session saved by an earlier process, without running it yet.

        The Session keeps its saved Agent configuration. ``definition`` supplies the resources
        this process rebuilds, such as capabilities and the sandbox, and must declare the same
        ones as the saved definition. The root's running children reopen with it, and so does an
        idle or failed child with a running Turn in its tree; other idle and failed children stay
        unloaded on disk until targeted. A running child whose journal or read model is gone is
        reported failed to its parent; one that cannot reopen for another reason fails the reopen.
        """
        expected_definition = definition.for_session(session_id)
        while True:
            async with self._lifecycle_lock:
                self._ensure_open()
                reopening = self._reopening.get(session_id)
                if reopening is None:
                    if self._sessions.knows(session_id):
                        raise LocalSessionProcedureError(f"Session {session_id!r} already exists")
                    # The manager lock does not cover a reopen, so a saved child, whose root's
                    # reopen may be taking its lock now, is told apart first.
                    saved_root = await self._saved_root(session_id)
                    if saved_root is not None:
                        raise child_reopen_refusal(session_id, saved_root)
                    tree_lock = await self._reserve_reopen(session_id)
                    break
            # Another reopen of this ID runs: once it ends, look again.
            await reopening.wait()
        await self._reopen_tree(session_id, expected_definition, tree_lock)

    async def _reserve_reopen(self, session_id: str) -> asyncio.Lock:
        """Reserve the tree of a saved root for ``_reopen_tree``, under the manager lock.

        Returns the tree lock, taken, as a start takes it: a disposal or a child start waits
        until the tree is whole again. A request for a Session of the tree waits too.
        """
        tree_lock = self._sessions.reserve_tree(session_id)
        # Taken before the manager lock is let go, so a close waits for this reopen.
        await tree_lock.acquire()
        self._reopening[session_id] = asyncio.Event()
        return tree_lock

    async def _reopen_tree(
        self,
        session_id: str,
        expected_definition: SessionDefinition | None,
        tree_lock: asyncio.Lock,
        *,
        interrupt_left_turns: str | None = None,
    ) -> None:
        """Reopen a saved root that ``_reserve_reopen`` reserved, and its running children.

        It runs outside the manager lock, so a reopen whose setup never ends delays no other
        Session. A close cuts it off: it then fails with ``LocalSessionClosedError``.
        ``expected_definition`` is checked against the saved one; ``None`` skips the check.
        ``interrupt_left_turns``: see ``following``.
        """
        reopened = self._reopening[session_id]
        deadline = asyncio.timeout(None)
        try:
            try:
                async with deadline:
                    self._reopen_deadlines[session_id] = deadline
                    try:
                        await self._reopen_whole_tree(
                            session_id,
                            expected_definition,
                            interrupt_left_turns=interrupt_left_turns,
                        )
                    finally:
                        del self._reopen_deadlines[session_id]
            except TimeoutError:
                if deadline.expired():
                    raise LocalSessionClosedError("The local Session manager is closed") from None
                raise
            finally:
                tree_lock.release()
        except BaseException:
            # A reopen that failed before its root was admitted leaves only the lock to drop;
            # one that failed later has forgotten the tree, lock included.
            if (
                session_id not in self._sessions.records
                and self._sessions.find_tree_lock(session_id) is not None
            ):
                self._sessions.release_tree(session_id)
                self._tree_changes.notify()
            raise
        finally:
            del self._reopening[session_id]
            reopened.set()
            self._record_loaded.notify()

    async def _reopen_whole_tree(
        self,
        session_id: str,
        expected_definition: SessionDefinition | None,
        *,
        interrupt_left_turns: str | None = None,
    ) -> None:
        children, moved = await self._reopen_saved(
            session_id, expected_definition, interrupt_left_turns=interrupt_left_turns
        )
        # Parents learn of children that could not reopen once the tree is whole: a tree whose
        # reopen fails is dropped, and tells nobody.
        lost: list[tuple[AgentMessageSource, str, str]] = []
        try:
            if children:
                root = self._sessions.records[session_id]
                # A child whose save failed during a move, also when its root's read model was
                # saved later, follows the moves its root's history records, then the one only
                # its root's journal holds. Unloaded children are registered only here, so a
                # root without children keeps no move, and one whose children all stay
                # unloaded reads none.
                read: list[list[_Move]] = []

                async def history_moves() -> list[_Move]:
                    if not read:
                        read.append(await _history_moves(root))
                    return read[0]

                async def read_moves() -> Sequence[_Move]:
                    return self._moves_for_root(root, await history_moves())

                if moved is not None:
                    # The journal-only move comes after the moves its history records, and
                    # later reopens count them: read now, once.
                    self._reopen_moves[session_id] = (len(await history_moves()), moved)
                moves = _ChildMoves(read_moves)
                await self._reopen_children(
                    root, children, lost, moves, interrupt_left_turns=interrupt_left_turns
                )
                if self._tree_has_ended(root):
                    # The cancel saved no Turn reason: the Turn ends as a cancel that gives none.
                    await self._end_under_ended_root(
                        root,
                        interrupt_left_turns or SessionCancelParams.model_fields["reason"].default,
                    )
            if moved is not None:
                await _save_committed_config(self._sessions.records[session_id])
            if interrupt_left_turns is not None:
                workers = [
                    self._sessions.worker(record.session_id)
                    for record in self._sessions.tree(session_id)
                ]
                # Parents first: a child's result then reaches a parent whose cut-off tool calls
                # are already dropped.
                for worker in workers:
                    if worker is not None:
                        await worker.end_left_turn(interrupt_left_turns)
        except BaseException as error:
            await self._drop_reopened_tree(session_id, error)
            raise
        # The Runtimes run only once the whole tree is back, so a restored parent never sends
        # to a child that is not reopened yet.
        for record in self._sessions.tree(session_id):
            worker = self._sessions.worker(record.session_id)
            if worker is not None:
                worker.mark_addressable()
        for child, parent_session_id, reason in lost:
            self._child_ends.tell_parent(child, parent_session_id, "failed", reason)

    async def _reopen_saved(
        self,
        session_id: str,
        definition: SessionDefinition | None,
        *,
        parent: LocalSessionRecord | None = None,
        moves: Sequence[_Move] = (),
        creation_order: int | None = None,
        lineage: ChildLineage | None = None,
        for_disposal: bool = False,
        interrupt_left_turns: str | None = None,
    ) -> tuple[Mapping[str, ChildRecord], tuple[str | None, str | None] | None]:
        """Reopen one saved Session, a root or a child of ``parent``, without running it yet.

        ``definition`` is checked against the saved one; ``None`` takes the saved one. Returns
        the saved children, which the caller reopens, an ended Session's too, so they read under
        it; and, for a root whose read model missed the folder a move committed in its
        journal, that move as ``(previous workdir, workdir)``. ``moves``, its root's, move a
        child whose saved read model still names a folder its root left after the child
        started, as those moves would have done (``_followed_workdir``).
        """
        journal = await asyncio.to_thread(saved_journal, self._journal_factory, session_id)
        if journal is None:
            if parent is not None and await asyncio.to_thread(
                journal_behind_broken_link, self._journal_factory, session_id
            ):
                raise SessionControlPlaneError(
                    SESSION_UNREADABLE, f"The saved local Session {session_id!r} cannot be read"
                )
            raise _files_gone(f"Unknown local Session {session_id!r}", child=parent is not None)
        unrestored: LocalSessionBinding | None = None
        if parent is None:
            # Before the lock: only the process holding its tree takes a subagent's lock.
            await asyncio.to_thread(check_saved_root, journal.path, session_id)
        elif await _unlocked_child(journal):
            # Such a child cannot reopen. A newer build's journal is refused first, as the
            # locked read does.
            await asyncio.to_thread(refuse_saved_by_newer_build, journal.path, session_id)
            raise _files_gone(f"Local Session {session_id!r} has no saved read model", child=True)
        files = self._session_files(journal, session_id)
        # Locked first, so no other process changes the Session while it is read.
        snapshot = await files.lock(session_id)
        try:
            # The worker reads the Core checkpoint when it restores; the reopen does not.
            state = await load_saved_journal(journal, session_id, without_checkpoint=True)
            if state is None or snapshot is None:
                raise _files_gone(
                    f"Local Session {session_id!r} has no saved read model",
                    child=parent is not None,
                )
            check_reopen(
                snapshot,
                definition,
                parent_session_id=parent.session_id if parent is not None else None,
            )
            saved, snapshot = (
                snapshot,
                # A move commits the folder in its root's journal only: a child's journal keeps
                # the folder it started in, and the child follows its root through `moves`.
                with_committed_config(
                    snapshot, state, binds_workdir=self._binds_workdir and parent is None
                ),
            )
            previous_workdir = saved.agent_config.workdir
            moved: tuple[str | None, str | None] | None = None
            if parent is None and previous_workdir != snapshot.agent_config.workdir:
                moved = (previous_workdir, snapshot.agent_config.workdir)
            if parent is not None:
                workdir = _followed_workdir(
                    previous_workdir, snapshot.state.session.created_at, moves
                )
                if workdir != previous_workdir:
                    snapshot = snapshot.model_copy(
                        update={
                            "agent_config": snapshot.agent_config.model_copy(
                                update={"workdir": workdir}
                            )
                        }
                    )
            config = snapshot.agent_config
            definition = snapshot.definition.with_agent_config(config)
            subagent_policy = (
                parent.subagent_policy
                if parent is not None
                else tree_subagent_policy(definition.agent_config, self._subagent_policy)
            )
            if subagent_policy is None and state.children:
                subagent_policy = tree_subagent_policy(
                    definition.agent_config.model_copy(
                        update={"subagent_policy": SubagentPolicyConfig()}
                    ),
                    self._subagent_policy,
                )
            record = LocalSessionRecord.from_snapshot(
                snapshot,
                saved_events=await files.take_saved_events(),
                refuses_cursors_before_saved_events=self._storage.serves_saved_sessions,
                replay_from_event_log=self._replay_from_event_log,
                subagent_policy=subagent_policy,
                max_retained_events=self._residency_policy.max_retained_events,
            )
            if parent is not None:
                # Cross-process reopens have no saved lineage; in-process demotion carries it.
                record.binding_context = LocalSessionBindingContext(
                    parent_session_id=parent.session_id, lineage=lineage
                )
            record.tree_changes = self._tree_changes
            record.has_children = bool(state.children)
            record.files = files
            record.cold = files.take_cold()
            # The reopened Session appends to the log file of the earlier process.
            if self._event_log_factory is not None:
                record.event_log = self._event_log_factory(session_id)
                try:
                    _, cancellation = await wait_for_owned_task(
                        asyncio.create_task(
                            record.event_log.truncate_after_event_number(snapshot.event_count)
                        ),
                        failure_note=(
                            f"Truncating uncommitted event log tail for local Session "
                            f"{session_id!r} failed"
                        ),
                    )
                except Exception as error:
                    # A failed reopen truncate can leave rejected rows on event numbers that
                    # this reopened writer will reuse: require repair before appending and
                    # block replay of reused numbers until repair succeeds.
                    record.pending_event_log_repair_through = snapshot.event_count
                    record.pending_event_log_gap_through = max(
                        record.pending_event_log_gap_through,
                        snapshot.event_count + 1,
                    )
                    logger.warning(
                        "local_session_event_log_reopen_truncate_failed",
                        session_id=session_id,
                        event_count=snapshot.event_count,
                        error_type=type(error).__name__,
                        exc_info=True,
                    )
                else:
                    if cancellation is not None:
                        raise cancellation
            root = self._sessions.residency(parent.root_session_id) if parent is not None else None
            if snapshot is not saved and (parent is not None or moved is None):
                # Before the restore, so a failed save leaves no Runtime to close. A moved root
                # is saved once its children are, by the caller, so a reopen cut off before then
                # still finds the move to repair them.
                await _save_committed_config(record)
            if record.closed:
                # An ended Session has no worker and no journal, so a command cannot reload it.
                binding, worker, kept_journal = (
                    LocalSessionBinding(definition=definition),
                    None,
                    None,
                )
            elif (
                not self._residency_policy.restore_runtime_on_reopen
                and parent is None
                and not state.has_work_to_resume()
            ):
                # Nothing runs until a command comes, so the Runtime restores then (`_reload`):
                # a Session only read or listed never restores it.
                binding = await self._bind(definition, None, record.binding_context)
                record.agent_config = binding.definition.agent_config
                worker, kept_journal = None, journal
                unrestored = binding
            else:
                binding, worker = await self._restore_worker(
                    record,
                    definition,
                    root.workspace if root is not None else None,
                    journal,
                    start_actions=interrupt_left_turns is None and not for_disposal,
                )
                kept_journal = journal
        except BaseException:
            files.unlock()
            raise
        self._admit(
            record,
            binding,
            kept_journal,
            worker,
            root=root,
            reason="reopened",
            creation_order=creation_order,
        )
        if unrestored is not None:
            self._sessions.residency(session_id).unrestored_binding = unrestored
        return state.children, moved

    async def _reopen_children(
        self,
        parent: LocalSessionRecord,
        children: Mapping[str, ChildRecord],
        lost: list[tuple[AgentMessageSource, str, str]],
        moves: _ChildMoves,
        *,
        reopened: list[str] | None = None,
        for_disposal: bool = False,
        interrupt_left_turns: str | None = None,
    ) -> None:
        """Eagerly reopen running children (and any ancestor of a running descendant); keep
        purely idle and failed subtrees unloaded on disk until targeted.

        ``moves`` are the root's moves a child follows, read when the first one reopens; see
        ``_reopen_saved``.
        """
        # Under a root whose whole tree ended, a subtree whose end never reached its files
        # loads, not to run: a whole-tree reopen then ends it (``_end_under_ended_root``). A
        # root closed alone leaves its subagents open (ADR 0041).
        ending = self._tree_has_ended(self._sessions.records[parent.root_session_id])
        deferred = [
            child
            for child in children.values()
            if isinstance(child, IdleChild | FailedChild)
            and str(child.session_id) not in self._sessions.records
        ]
        inspected = (
            await asyncio.to_thread(inspect_unloaded_children, self._journal_factory, deferred)
            if deferred and not for_disposal
            else {}
        )
        for child in children.values():
            if isinstance(child, IdleChild | FailedChild):
                child_id = str(child.session_id)
                if child_id in self._sessions.records:
                    continue
                info = inspected.get(child_id)
                # A child held here as idle or failed whose own summary says it runs a Turn
                # counts as running: its own subagent's result woke it
                # (``builtins.wake_idle_on_commands``).
                if (
                    info is not None
                    and not info.subtree_running
                    and (not ending or _saved_its_end(info))
                ):
                    self._register_unloaded_subtree(parent.root_session_id, parent.session_id, info)
                    self._tree_changes.notify()
                    continue
                if for_disposal:
                    self._sessions.add_unloaded_child(
                        session_id=child_id,
                        root_session_id=parent.root_session_id,
                        parent_session_id=parent.session_id,
                        name=child.name,
                        config_name=child.config_name,
                        agent_path=child.agent_path,
                    )
                    continue
            elif not isinstance(child, RunningChild):
                continue
            child_id = str(child.session_id)
            # Outside the child's own failure handling: a root whose history cannot be read
            # fails its reopen, as it did when the moves were read before any child.
            child_moves = await moves.get()
            try:
                child_children, _ = await self._reopen_saved(
                    child_id,
                    None,
                    parent=parent,
                    moves=child_moves,
                    for_disposal=for_disposal or ending,
                    interrupt_left_turns=interrupt_left_turns,
                )
            except Exception as error:
                # The parent waits on a running child's result, so it cannot go on without it,
                # unless the child's files are gone for good: then the parent is told it failed.
                # Under an ended root nothing waits on it, and the root reopens without it.
                if (
                    isinstance(child, RunningChild)
                    and not ending
                    and not isinstance(error, _SavedFilesGoneError)
                ):
                    raise
                logger.warning(
                    "local_child_session_not_reopened",
                    session_id=child_id,
                    parent_session_id=parent.session_id,
                    cause=(
                        "files_gone"
                        if isinstance(error, _SavedFilesGoneError)
                        else "under_ended_tree"
                        if ending
                        else "reopen_failed"
                    ),
                    error=repr(error),
                )
                lost.append(
                    (
                        AgentMessageSource(
                            session_id=child.session_id, agent_path=child.agent_path
                        ),
                        parent.session_id,
                        f"it could not be reopened: {error}",
                    )
                )
                continue
            if reopened is not None:
                reopened.append(child_id)
            if child_children:
                await self._reopen_children(
                    self._sessions.records[child_id],
                    child_children,
                    lost,
                    moves,
                    reopened=reopened,
                    for_disposal=for_disposal,
                    interrupt_left_turns=interrupt_left_turns,
                )

    def _register_unloaded_subtree(
        self,
        root_session_id: str,
        parent_session_id: str,
        info: InspectedUnloadedChild,
    ) -> None:
        child = info.child
        child_id = str(child.session_id)
        if child_id not in self._sessions.records:
            self._sessions.add_unloaded_child(
                session_id=child_id,
                root_session_id=root_session_id,
                parent_session_id=parent_session_id,
                name=child.name,
                config_name=child.config_name,
                agent_path=child.agent_path,
                session=info.session,
            )
        for descendant in info.descendants:
            self._register_unloaded_subtree(root_session_id, child_id, descendant)

    async def _end_under_ended_root(self, root: LocalSessionRecord, turn_reason: str) -> None:
        """End each Session of ``root``'s reopened tree still open, whose own end never reached
        its files, as the root's cancel ends a tree (``_end_cancelled_tree``): its running Turn
        interrupted with ``turn_reason``, then the disposal, with the reason the root's end
        saved. The cancel's own Turn reason is not saved. ``_end_cancelled_tree`` itself cannot
        serve: it takes the tree lock, which the reopen already holds."""
        left = [record for record in self._sessions.tree(root.session_id) if not record.closed]
        if not left:
            return
        termination = root.state.session.termination if root.state is not None else None
        if isinstance(termination, CancelledTermination):
            for record in left:
                record.end_reason = termination.reason
        await self._interrupt_tree(root.session_id, turn_reason)
        await self._dispose_all(
            [record.session_id for record in left], "Local Session Tree end failed"
        )

    def _moves_for_root(self, root: LocalSessionRecord, history_moves: list[_Move]) -> list[_Move]:
        """Moves of ``root`` that an unloaded child must follow when reopened, given the
        ``history_moves`` its history records."""
        moves = list(history_moves)
        recorded = self._reopen_moves.get(root.session_id)
        if recorded is not None:
            initial_count, moved = recorded
            if not any((prev, new) == moved for _, prev, new in moves[initial_count:]):
                moves.insert(min(initial_count, len(moves)), (None, *moved))
        return moves

    async def _reopen_if_unloaded(self, session_id: str) -> LocalSessionRecord | None:
        if (
            session_id not in self._sessions.records
            and (unloaded := self._sessions.unloaded_child(session_id)) is not None
        ):
            return await self._reopen_unloaded_chain(unloaded.root_session_id, session_id)
        return None

    def _unloaded_ancestor_chain(self, child: UnloadedChild) -> list[str]:
        chain = [child.session_id]
        parent_id = child.parent_session_id
        while (parent := self._sessions.unloaded_child(parent_id)) is not None:
            chain.insert(0, parent.session_id)
            parent_id = parent.parent_session_id
        return chain

    async def _reopen_unloaded_chain(
        self, root_session_id: str, target_id: str, *, for_agent: bool = False
    ) -> LocalSessionRecord | None:
        """Reopen ``target_id`` and any unloaded ancestors on demand under the tree lock.

        None when the tree left memory meanwhile, as an idle tree does: the caller then treats
        the target as a Session held only by its saved files, as it would just after.
        """
        if (tree_lock := self._sessions.find_tree_lock(root_session_id)) is None:
            return None
        async with tree_lock:
            if target_id in self._sessions.records:
                return self._sessions.records[target_id]
            # A delete holds every child's file lock already and is removing the tree's files.
            if root_session_id in self._deletes:
                if for_agent:
                    raise _unavailable_session_error(target_id)
                raise SessionControlPlaneError(
                    SESSION_NOT_FOUND, f"Unknown local Session {target_id!r}"
                )
            root = self._sessions.records.get(root_session_id)
            if root is None:
                return None
            if (unloaded := self._sessions.unloaded_child(target_id)) is None:
                raise (
                    _unavailable_session_error(target_id)
                    if for_agent
                    else SessionControlPlaneError(
                        SESSION_NOT_FOUND, f"Unknown local Session {target_id!r}"
                    )
                )
            chain = self._unloaded_ancestor_chain(unloaded)
            cancelling = root_session_id in self._cancels
            # Read once under the tree lock, which a move takes too: none lands meanwhile.
            try:
                moves = self._moves_for_root(root, await _history_moves(root))
            except Exception as error:
                if not for_agent:
                    raise
                logger.warning(
                    "local_session_moves_not_read",
                    session_id=root_session_id,
                    error=repr(error),
                )
                raise _unavailable_session_error(target_id) from error
            for step_id in chain:
                if step_id in self._sessions.records:
                    continue
                await self._reopen_one_unloaded_under_tree_lock(
                    root, step_id, moves, for_agent=for_agent, for_disposal=cancelling
                )
            return self._sessions.records[target_id]

    async def _reopen_one_unloaded_under_tree_lock(
        self,
        root: LocalSessionRecord,
        child_id: str,
        moves: Sequence[_Move],
        *,
        for_agent: bool = False,
        for_disposal: bool = False,
    ) -> LocalSessionRecord:
        """``moves`` are the root's moves a child follows, read once under the tree lock; see
        ``_reopen_saved``."""
        unloaded = self._sessions.unloaded_child(child_id)
        if unloaded is None:
            if for_agent:
                raise _unavailable_session_error(child_id)
            raise SessionControlPlaneError(SESSION_NOT_FOUND, f"Unknown local Session {child_id!r}")
        parent = self._sessions.records.get(unloaded.parent_session_id)
        if parent is None:
            if for_agent:
                raise _unavailable_session_error(child_id)
            raise SessionControlPlaneError(SESSION_NOT_FOUND, f"Unknown local Session {child_id!r}")
        prior_descendants = self._sessions.unloaded_descendants(child_id)
        lost: list[tuple[AgentMessageSource, str, str]] = []
        newly_loaded: list[str] = []
        try:
            child_children, _ = await self._reopen_saved(
                child_id,
                None,
                parent=parent,
                moves=moves,
                creation_order=unloaded.creation_order,
                lineage=unloaded.lineage,
                for_disposal=for_disposal,
            )
            newly_loaded.append(child_id)
            if child_children:
                await self._reopen_children(
                    self._sessions.records[child_id],
                    child_children,
                    lost,
                    _ChildMoves.known(moves),
                    reopened=newly_loaded,
                    for_disposal=for_disposal,
                )
        except BaseException as error:
            if newly_loaded:
                try:
                    await self._dispose_all(
                        newly_loaded, "Local child Session unload failed", mode="unload"
                    )
                except BaseException as cleanup_error:
                    error.add_note(
                        f"Unloading the reopened child Session also failed: {cleanup_error!r}"
                    )
                self._forget(newly_loaded)
            if isinstance(error, Exception):
                logger.warning(
                    "local_child_session_not_reopened",
                    session_id=child_id,
                    parent_session_id=unloaded.parent_session_id,
                    error=repr(error),
                )
                self._sessions.pop_unloaded_child(child_id)
                self._sessions.forget_unloaded_descendants(child_id)
                self._tree_changes.notify()
                if not for_disposal:
                    self._child_ends.tell_parent(
                        AgentMessageSource(
                            session_id=UUID(child_id), agent_path=unloaded.agent_path
                        ),
                        unloaded.parent_session_id,
                        "failed",
                        f"it could not be reopened: {error}",
                    )
                if for_agent:
                    raise _unavailable_session_error(child_id) from error
            else:
                # Cancellation is not a lost child; restore unloaded metadata for later access.
                self._sessions.restore_unloaded_child(unloaded)
                for descendant in prior_descendants:
                    self._sessions.restore_unloaded_child(descendant)
            raise
        if not for_disposal:
            for loaded_id in newly_loaded:
                loaded_worker = self._sessions.worker(loaded_id)
                if loaded_worker is not None:
                    loaded_worker.mark_addressable()
            for child_source, parent_session_id, reason in lost:
                self._child_ends.tell_parent(child_source, parent_session_id, "failed", reason)
        return self._sessions.records[child_id]

    async def _reopen_unloaded_by_path(
        self, root_session_id: str, agent_path: str
    ) -> LocalSessionRecord | None:
        """Reopen an unloaded child (and any unloaded ancestors) named by ``agent_path``.

        None when no unloaded child has that path. The tree leaving memory during the reopen
        raises, as a command addressed by Session ID does, instead of looking like a missing path.
        """
        unloaded = next(
            (
                child
                for child in self._sessions.unloaded_children.values()
                if child.root_session_id == root_session_id and child.agent_path == agent_path
            ),
            None,
        )
        if unloaded is None:
            return None
        record = await self._reopen_unloaded_chain(
            root_session_id, unloaded.session_id, for_agent=True
        )
        if record is None:
            # The agent is still saved: its tree left memory meanwhile, as by Session ID.
            raise _unavailable_session_error(unloaded.session_id)
        return record

    async def _reopen_all_unloaded_under_tree_lock(self, root_session_id: str) -> None:
        """Reopen every remaining unloaded descendant of ``root_session_id`` under the tree lock."""
        root = self._sessions.records.get(root_session_id)
        if root is None:
            return
        moves: Sequence[_Move] = ()
        if self._sessions.has_unloaded_children(root_session_id):
            try:
                moves = self._moves_for_root(root, await _history_moves(root))
            except Exception as error:
                # The moves are unknown: a child reopened to be closed binds in the folder its
                # saved files name, the one a journal-only move of the root would change.
                moves = self._moves_for_root(root, [])
                logger.warning(
                    "local_session_moves_not_read",
                    session_id=root_session_id,
                    error=repr(error),
                )
        while pending := self._sessions.unloaded_tree(root_session_id):
            progressed = False
            for child in pending:
                if child.parent_session_id not in self._sessions.records:
                    continue
                progressed = True
                try:
                    await self._reopen_one_unloaded_under_tree_lock(
                        root, child.session_id, moves, for_disposal=True
                    )
                except Exception:
                    # Already logged and dropped from unloaded_children; continue closing the tree.
                    continue
            if not progressed:
                # Orphaned unloaded descendants whose parent failed to reopen.
                self._sessions.forget_unloaded_tree(root_session_id)
                break

    async def _drop_reopened_tree(self, root_session_id: str, error: BaseException) -> None:
        """Unload a tree whose reopen failed, as a closing manager does, and forget it."""
        tree = [record.session_id for record in self._sessions.tree(root_session_id)]
        try:
            await self._dispose_all(tree, "Local Session Tree unload failed", mode="unload")
        except BaseException as cleanup_error:
            error.add_note(f"Unloading the reopened Session Tree also failed: {cleanup_error!r}")
        self._forget(tree)

    async def start_session(self, request: StartSessionRequest) -> StartSessionResult:
        """Create the prepared child identity once; admission is a separate command."""
        self._ensure_open()
        parent = self._require_record(str(request.parent_session_id))
        async with self._sessions.tree_lock(parent.root_session_id):
            self._ensure_open()
            # The tree may have ended, or started ending, while this start waited for its lock.
            # The spawning tool gets a failure it can catch; no child exists.
            if parent.closed or parent.root_session_id in self._cancels:
                raise SessionControlPlaneError(
                    "subagent_unavailable", "The local Session has ended", settled=True
                )
            if parent.root_session_id != str(request.root_session_id):
                raise SessionControlPlaneError(
                    "invalid_root", "Child must belong to its parent's root"
                )
            if request.agent_path != f"{parent.agent_path}/{request.name}":
                raise SessionControlPlaneError(
                    "invalid_path", "Child path must extend its parent's path"
                )
            identity = str(request.session_id)
            existing = self._sessions.records.get(identity)
            if existing is not None:
                if existing.parent_session_id != parent.session_id or existing.operation_id != str(
                    request.operation_id
                ):
                    raise SessionControlPlaneError(
                        "identity_conflict", "Session identity belongs to another operation"
                    )
                return StartSessionResult(session_id=request.session_id)
            if self._sessions.unloaded_child(identity) is not None:
                raise SessionControlPlaneError(
                    "identity_conflict", "Session identity belongs to another operation"
                )
            if any(
                record.parent_session_id == parent.session_id and record.name == request.name
                for record in self._sessions.records.values()
            ) or any(
                child.parent_session_id == parent.session_id and child.name == request.name
                for child in self._sessions.unloaded_children.values()
            ):
                raise SessionControlPlaneError(
                    "identity_conflict", "Child alias is already assigned"
                )
            context = (
                LocalSessionBindingContext(
                    parent_session_id=parent.session_id,
                    lineage=_child_lineage(parent.binding_context, request),
                    parent_definition=self._parent_definition(parent, request),
                )
                if self._contextual_binding_factory is not None
                else LocalSessionBindingContext(
                    parent_session_id=parent.session_id, lineage=request.lineage
                )
            )
            record = LocalSessionRecord(
                session_id=identity,
                root_session_id=parent.root_session_id,
                parent_session_id=parent.session_id,
                name=request.name,
                config_name=request.config_name,
                agent_path=request.agent_path,
                operation_id=str(request.operation_id),
                initial_command_id=str(request.command_id),
                subagent_policy=parent.subagent_policy,
                binding_context=context,
                max_retained_events=self._residency_policy.max_retained_events,
                replay_from_event_log=self._replay_from_event_log,
            )
            parent.has_children = True
            try:
                # The same start parameters a root receives from its caller; the
                # child's inputs are its parent's journaled inputs.
                await self._open(
                    record,
                    request.definition,
                    SessionStartParams(
                        agent_config=request.definition.agent_config,
                        session_inputs=request.session_inputs,
                    ),
                    conversation=request.conversation,
                )
            except SessionControlPlaneError:
                raise
            except Exception as error:
                # Nothing was registered, so the parent keeps running and may spawn again.
                raise SessionControlPlaneError(
                    "subagent_start_failed", f"The child Session could not start: {error!r}"
                ) from error
            return StartSessionResult(session_id=request.session_id)

    async def send_command(self, request: SendSessionCommandRequest) -> SessionCommandResult:
        """Send ``request``, again after a failure that may pass, up to ``command_max_attempts``.

        Each request is keyed by its ``command_id``, and the recipient's Runtime answers a repeat
        it still holds with the first answer, so these resends do not admit it twice.
        """
        attempt = 0
        while True:
            attempt += 1
            try:
                return await self._send_command_once(request)
            except Exception as error:
                if not _command_failure_may_pass(error):
                    raise
                if attempt >= self._command_max_attempts:
                    _log_command_failure("local_agent_command_failed", request, error, attempt)
                    raise
                delay = capped_backoff_seconds(attempt)
                _log_command_failure(
                    "local_agent_command_retried", request, error, attempt, retry_in_seconds=delay
                )
            await asyncio.sleep(delay)

    async def _send_command_once(self, request: SendSessionCommandRequest) -> SessionCommandResult:
        self._ensure_open()
        if isinstance(request, EncryptedAgentRequest):
            # A local Session runs in its client's process, so it never has encrypted content.
            raise SessionControlPlaneError(
                "unsupported_command", "A local Session takes no encrypted agent request"
            )
        sender = self._require_record(str(request.sender_session_id))
        if isinstance(request, SendAgentMessageRequest):
            if not message_path_is_allowed(
                sender_path=sender.agent_path, target_path=request.recipient_agent_path
            ):
                raise SessionControlPlaneError(
                    "policy_rejected", "Messages must target another agent in this Session Tree"
                )
            recipient = next(
                (
                    record
                    for record in self._sessions.records.values()
                    if record.root_session_id == sender.root_session_id
                    and record.agent_path == request.recipient_agent_path
                ),
                None,
            )
            if recipient is None:
                recipient = await self._reopen_unloaded_by_path(
                    sender.root_session_id, request.recipient_agent_path
                )
            if recipient is None:
                raise SessionControlPlaneError(
                    "subagent_not_found",
                    "The target is not another accessible agent in this Session Tree",
                )
        else:
            recipient_id = str(request.recipient_session_id)
            unloaded = (
                self._sessions.unloaded_child(recipient_id)
                if recipient_id not in self._sessions.records
                else None
            )
            if unloaded is not None:
                if not session_id_target_is_allowed(
                    request,
                    sender_parent_session_id=UUID(sender.parent_session_id)
                    if sender.parent_session_id is not None
                    else None,
                    recipient_parent_session_id=UUID(unloaded.parent_session_id),
                ):
                    if isinstance(request, SendAgentResultRequest):
                        raise SessionControlPlaneError(
                            "policy_rejected", "A result must target the direct parent"
                        )
                    raise SessionControlPlaneError(
                        "not_direct_child", "The recipient must be a direct child"
                    )
                recipient = await self._reopen_unloaded_chain(
                    unloaded.root_session_id,
                    unloaded.session_id,
                    for_agent=True,
                )
                if recipient is None:
                    raise _unavailable_session_error(recipient_id)
            else:
                recipient = self._require_record(recipient_id)
        if not isinstance(request, SendAgentMessageRequest) and not session_id_target_is_allowed(
            request,
            sender_parent_session_id=UUID(sender.parent_session_id)
            if sender.parent_session_id is not None
            else None,
            recipient_parent_session_id=UUID(recipient.parent_session_id)
            if recipient.parent_session_id is not None
            else None,
        ):
            if isinstance(request, SendAgentResultRequest):
                raise SessionControlPlaneError(
                    "policy_rejected", "A result must target the direct parent"
                )
            raise SessionControlPlaneError(
                "not_direct_child", "The recipient must be a direct child"
            )
        command = build_agent_command(
            request,
            source=AgentMessageSource(
                session_id=UUID(sender.session_id), agent_path=sender.agent_path
            ),
            recipient=AgentMessageRecipient(
                session_id=UUID(recipient.session_id), agent_path=recipient.agent_path
            ),
        )
        result = await self._deliver(recipient.session_id, str(request.command_id), command)
        if (
            isinstance(result, SessionCommandAccepted | AgentMessageAccepted)
            and (
                isinstance(request, SendAgentTaskRequest)
                or isinstance(request, SendCommandRequest)
                and isinstance(request.command, StartTurnCommand)
            )
            and str(request.command_id) == recipient.initial_command_id
        ):
            recipient.child_admitted = True
            self._tree_changes.notify()
        return result

    async def count_active(self, request: CountActiveRequest) -> CountActiveResult:
        self._ensure_open()
        source = self._require_record(str(request.source_session_id))
        if source.root_session_id != str(request.root_session_id):
            raise SessionControlPlaneError(
                "invalid_root", "Count must use the source Session's root"
            )

        def active_child_paths() -> Iterator[str]:
            for record in self._running_child_turns(source.root_session_id):
                yield record.agent_path

        # Count every running child Turn, but keep only the paths a refusal names.
        return CountActiveResult(
            count=sum(1 for _ in active_child_paths()),
            agent_paths=select_refusal_agent_paths(
                active_child_paths(), caller_agent_path=request.caller_agent_path
            ),
        )

    async def wait_for_child_turns(self, root_session_id: str) -> None:
        """Return once no Session below this root runs a Turn or still delivers its result.

        Returns at once while the root runs a Turn: a client that leaves during it stops the tree.
        Once the root's Turn has ended, only a running child Turn can start another Turn, since a
        result never starts one. So the tree stays idle after this returns.

        A child that waits on an open callback, or whose descendant does, is blocked: no Turn
        of the root is left to show its approval or tool call to a client. The wait skips it
        rather than hold until the callback times out. It has no bound of its own otherwise:
        cancel the caller to stop the tree at once.
        """
        root = self._sessions.records.get(root_session_id)
        if self._close_task is not None or root is None or _runs_turn(root):
            return
        root_execution = self._sessions.worker(root_session_id)
        # The Runtime also counts a finished Turn whose result still awaits its parent.
        if root_execution is not None and root_execution.owes_turn_results:
            return
        while True:
            # Taken before the read, so a callback that opens after it still wakes this wait.
            changed = self._tree_changes.changed()
            blocked = self._blocked_on_callbacks(root_session_id)
            execution = next(
                (
                    execution
                    for record in self._sessions.tree(root_session_id)
                    if record.parent_session_id is not None
                    and record.session_id not in blocked
                    and (execution := self._sessions.worker(record.session_id)) is not None
                    and execution.owes_turn_results
                ),
                None,
            )
            if execution is None:
                return
            settled = asyncio.ensure_future(execution.wait_until_turn_results_settled())
            tree_changed = asyncio.ensure_future(changed.wait())
            try:
                await asyncio.wait((settled, tree_changed), return_when=asyncio.FIRST_COMPLETED)
            finally:
                for wait in (settled, tree_changed):
                    wait.cancel()
                await asyncio.gather(settled, tree_changed, return_exceptions=True)
            if settled.done() and not settled.cancelled():
                settled.result()

    def _blocked_on_callbacks(self, root_session_id: str) -> set[str]:
        """The Sessions below this root that wait on an open callback, with their ancestors."""
        blocked: set[str] = set()
        for record in self._sessions.live_tree(root_session_id):
            if record.state is None or not record.state.active_callbacks:
                continue
            session_id: str | None = record.session_id
            while session_id is not None and session_id not in blocked:
                blocked.add(session_id)
                parent = self._sessions.records.get(session_id)
                session_id = parent.parent_session_id if parent is not None else None
        return blocked

    def _running_child_turns(self, root_session_id: str) -> Iterator[LocalSessionRecord]:
        for record in self._sessions.tree(root_session_id):
            if record.parent_session_id is not None and _runs_turn(record):
                yield record

    def list_subagents(self, params: SubagentsListParams) -> SubagentsListResponse:
        self._ensure_open()
        return list_subagents(
            self._sessions.records,
            params,
            self._listing_owner,
            unloaded=self._unloaded_listed_sessions(),
            unloaded_orders=self._unloaded_orders(),
        )

    def list_catalog(self, params: CatalogListParams) -> CatalogListResponse:
        self._ensure_open()
        return list_catalog(
            self._sessions.records,
            params,
            self._listing_owner,
            unloaded=self._unloaded_listed_sessions(),
            unloaded_orders=self._unloaded_orders(),
        )

    async def list_saved_catalog(self, params: CatalogListParams) -> CatalogListResponse:
        """List root Sessions, those saved by earlier processes included, newest first.

        For another scope, this is ``list_catalog``. A saved Session this manager does not hold
        is listed from its saved files, without its lock.
        """
        if not isinstance(params.scope, RootsScope):
            return self.list_catalog(params)
        self._ensure_open()
        return await self._storage.list_roots(params, self._sessions.records, self._listing_owner)

    async def listed_session(self, session_id: str) -> Session | None:
        """The catalog entry of ``session_id`` when a catalog scope lists it, else ``None``.

        It reads the entry without loading, reopening or locking the Session: a held Session
        once the catalog lists it (a subagent once its first Turn was admitted), an unloaded
        subagent from the summary its tree's reopen read, and a saved root this manager does not
        hold from its saved files, as ``list_saved_catalog`` reads it. A saved Session whose
        entry cannot be read is not listed, so it gives ``None`` too.
        """
        self._ensure_open()
        record = self._sessions.records.get(session_id)
        if record is not None:
            if record.state is None or not is_listed(record):
                return None
            return record.state.session.model_copy(deep=True)
        unloaded = self._sessions.unloaded_child(session_id)
        if unloaded is not None:
            return unloaded.session.model_copy(deep=True) if unloaded.session is not None else None
        return await self._storage.saved_root(session_id)

    async def read_without_loading(self, params: SessionReadParams) -> SessionReadResponse:
        """Answer ``app_server/session/read`` without loading, reopening or waking a Session.

        A held Session is read from memory, as ``request`` reads it. An unloaded subagent, and a
        saved root this manager does not hold, are read from their saved files without their
        lock, so the read shows their last save; ``request`` reopens an unloaded subagent first
        instead. An unknown Session raises ``SESSION_NOT_FOUND``, and saved files that cannot be
        read ``SESSION_UNREADABLE`` or ``STORE_REQUIRES_NEWER_READER``.
        """
        self._ensure_open()
        method = "app_server/session/read"
        session_id = params.session_id
        held = self._sessions.records.get(session_id)
        if held is not None:
            held.validate_public_procedure(method)
            return _expect(method, await held.request(method, params), SessionReadResponse)
        budget = self._saved_read_budget(params)
        snapshot, cold = (
            # An unloaded subagent has its own saved files also when this manager serves no
            # saved Sessions: its tree's reopen found it in them.
            await read_saved_files(self._journal_factory, session_id, budget)
            if self._sessions.unloaded_child(session_id) is not None
            else await self._storage.read_saved(session_id, budget)
        )
        try:
            if snapshot is None:
                raise SessionControlPlaneError(
                    SESSION_NOT_FOUND, f"Unknown local Session {session_id!r}"
                )
            record = LocalSessionRecord.from_snapshot(snapshot)
            record.cold = cold
            record.validate_public_procedure(method)
            return _expect(method, await record.request(method, params), SessionReadResponse)
        finally:
            if cold is not None:
                await asyncio.to_thread(cold.retire)

    def listed_session_ids(self) -> list[str]:
        """Return the IDs of every Session the catalog lists, roots and subagents, archived ones
        included, oldest first.

        One pass over the records, for a host that must name every Session of the manager, for
        example before it closes the manager.
        """
        self._ensure_open()
        return listed_session_ids(
            self._sessions.records,
            unloaded_orders={
                child.session_id: child.creation_order
                for child in self._sessions.unloaded_children.values()
                if child.listed_session is not None
            },
        )

    def _unloaded_orders(self) -> dict[str, int]:
        return {
            child.session_id: child.creation_order
            for child in self._sessions.unloaded_children.values()
        }

    def _unloaded_listed_sessions(self) -> list[ListedSession]:
        return [
            ListedSession(
                session_id=child.session_id,
                root_session_id=child.root_session_id,
                parent_session_id=child.parent_session_id,
                name=child.name,
                config_name=child.config_name,
                agent_path=child.agent_path,
                creation_order=child.creation_order,
                session=session,
            )
            for child in self._sessions.unloaded_children.values()
            if (session := child.listed_session) is not None
        ]

    def read_callbacks_tree(self, params: CallbacksTreeParams) -> CallbacksTreeResponse:
        """List the open callbacks of one Session and of its admitted descendants."""
        self._ensure_open()
        if (
            params.session_id not in self._sessions.records
            and self._sessions.unloaded_child(params.session_id) is not None
        ):
            return CallbacksTreeResponse(session_id=params.session_id, callbacks=[])
        self._require_record(params.session_id)
        return build_callbacks_tree(params.session_id, self._sessions.records.values())

    def watch_callbacks_tree(
        self,
        params: CallbacksTreeParams,
        *,
        attachment_closed: Callable[[], bool] = lambda: False,
    ) -> AsyncIterator[CallbacksTreeResponse]:
        """Follow the tree list until the Session ends, or this manager or the attachment closes.

        A saved root reopens first; a saved subagent is refused, as for a command.
        """
        self._ensure_open()
        return self._watch_tree(params.session_id, attachment_closed)

    async def _watch_tree(
        self, session_id: str, attachment_closed: Callable[[], bool]
    ) -> AsyncIterator[CallbacksTreeResponse]:
        # Watching keeps the watched Session and its tree in memory, as following its events does.
        async with self.following(session_id) as record:
            async for tree in watch_callbacks_tree(
                lambda: build_callbacks_tree(session_id, self._sessions.records.values()),
                self._tree_changes,
                ended=lambda: (
                    record.closed
                    or record.failure is not None
                    or self._close_task is not None
                    or attachment_closed()
                ),
            ):
                yield tree

    async def read_background_process_output(
        self,
        params: BackgroundProcessOutputParams,
        *,
        attachment_closed: Callable[[], bool] = lambda: False,
    ) -> AsyncIterator[BackgroundProcessOutputChunk]:
        """Follow one process's output without pinning the execution, until the attachment closes.

        A running process already keeps its Session loaded; a pinned stream would block a cancel.
        """
        await self._reopen_if_unloaded(params.session_id)
        record = self._require_record(params.session_id)
        record.validate_public_procedure("app_server/session/backgroundProcess/output")
        execution = await self._load_execution(params.session_id)
        async for chunk in execution.read_background_process_output(
            params, attachment_closed=attachment_closed
        ):
            yield chunk

    def notify_tree_watchers(self) -> None:
        """Wake tree watches so they reevaluate their end, as after an attachment closes."""
        self._tree_changes.notify()

    def calling_session(self, session_id: str) -> CallingSession:
        """The handle of one Hook or tool call of ``session_id``, whose requests are its own calls.

        Valid until ``end_calling_session``, which the host calls when the call returns.
        """
        caller = CallingSession(session_id)
        self._calling_sessions.add(caller)
        return caller

    def end_calling_session(self, caller: CallingSession) -> None:
        """End a call's handle: a later request that names it is refused."""
        self._calling_sessions.discard(caller)

    async def request[ResultT: SessionModel](
        self,
        session_id: str,
        method: str,
        params: SessionModel,
        result_type: type[ResultT],
        *,
        caller: CallingSession | None = None,
    ) -> ResultT:
        """Select retained reads or pin one loaded execution for command admission.

        ``caller`` is the handle of a call the Session runs, when the Session calls its own Session
        API: a subagent's Session takes its own instructions. A handle this manager did not make,
        that ended, or that names another Session is refused (``not_calling_session``).
        """
        self._ensure_open()
        own_session = self._own_session(caller, session_id)
        if method == "app_server/session/callbacks/tree":
            if not isinstance(params, CallbacksTreeParams):
                raise TypeError("app_server/session/callbacks/tree requires CallbacksTreeParams")
            await self._reopen_if_unloaded(session_id)
            return _expect(method, self.read_callbacks_tree(params), result_type)
        if method in SAVED_READ_PROCEDURES:
            if (record := await self._reopen_if_unloaded(session_id)) is not None:
                record.validate_public_procedure(method)
                return _expect(method, await record.request(method, params), result_type)
            # A Session this manager does not hold is read from its saved files: its newest
            # history entries, and the older ones from the file the read took.
            snapshot, cold = (
                await self._storage.read_saved(session_id, self._saved_read_budget(params))
                if session_id not in self._sessions.records
                else (None, None)
            )
            try:
                if snapshot is not None:
                    record = LocalSessionRecord.from_snapshot(snapshot)
                    record.cold = cold
                else:
                    record = self._require_record(session_id)
                record.validate_public_procedure(method)
                return _expect(method, await record.request(method, params), result_type)
            finally:
                if cold is not None:
                    await asyncio.to_thread(cold.retire)
        record = await self._held_record(session_id)
        record.validate_public_procedure(method, own_session=own_session)
        if method == "app_server/session/fork":
            if not isinstance(params, SessionForkParams):
                raise TypeError("app_server/session/fork requires SessionForkParams")
            if params.source_session_id != session_id:
                raise LocalSessionProcedureError("A fork is routed to its source Session")
            return _expect(method, await self._fork(params), result_type)
        if (
            method == "app_server/session/config/write"
            and self._binds_workdir
            # A child moves only with its root, and refuses `config/write` above.
            and record.parent_session_id is None
        ):
            if not isinstance(params, ConfigWriteParams):
                raise TypeError("app_server/session/config/write requires ConfigWriteParams")
            moved = await self._relocate(params)
            if isinstance(moved, ConfigWriteResponse):
                return _expect(method, moved, result_type)
            params = moved
        if method in RETAINED_RECORD_PROCEDURES:
            # A catalog change saves the Session, so it holds it in memory meanwhile.
            async with self._holding(session_id) as (held, _residence):
                return _expect(method, await held.request(method, params), result_type)
        if method == "app_server/session/cancel":
            if not isinstance(params, SessionCancelParams):
                raise TypeError("app_server/session/cancel requires SessionCancelParams")
            # Held while the cancel starts: a Session that left memory in between would leave
            # the cancel nothing to end, and its saved files would still reopen it.
            async with self._holding(session_id) as (held, _residence):
                if held.parent_session_id is not None:
                    raise LocalSessionProcedureError("This procedure requires a root Session")
                task = self._start_cancel(held, params.reason)
            # A tool of this tree may cancel its own Session; the interrupt then cancels this
            # call, so it shields the end rather than stopping it.
            await asyncio.shield(task)
            return _expect(method, SessionCancelResponse(), result_type)
        async with self._using_execution(session_id) as execution:
            return await execution.request(method, params, result_type, own_session=own_session)

    def _own_session(self, caller: CallingSession | None, session_id: str) -> bool:
        if caller is None:
            return False
        if caller not in self._calling_sessions or caller.session_id != session_id:
            raise SessionControlPlaneError(
                "not_calling_session",
                "Only a call that the Session runs, while it runs, calls the Session as itself",
                settled=True,
            )
        return True

    async def _fork(self, params: SessionForkParams) -> SessionForkResponse:
        """Fork the source as `runtime/session/fork.fork()` does, one fork at a time.

        The source is read, not interrupted, and never changes, apart from the fork's receipt.
        A repeat of a key reads the source's record without running it, so it gets the fork also
        once the source ended. The source keeps the receipts of its latest 16 keys; a repeat of
        an older key is a new request. A fork to another folder tells its model, as a move
        does, that the working directory changed. The note is best effort, as a move's is: a
        repeat answered by the key's receipt does not send it again.
        """
        source_id = params.source_session_id
        async with self._fork_lock:
            try:
                result = await fork(params, _LocalForkPorts(self, source_id))
            except ForkConfigRejectedError as error:
                raise _config_rejection(error) from error
        if result.moved is not None:
            # The copied Turns name paths in the source's folder. Outside the fork lock, as the
            # note is a command for the fork.
            await self._tell_model_moved(result.session_id, *result.moved, forked_from=source_id)
        return result.response

    async def _start_fork(self, source_id: str, start: ForkStart) -> SessionForkResponse:
        """Start ``start``'s fork from the source's definition, as the application assembled it
        before a binding added its sandbox, under the fork's configuration."""
        residence = self._sessions.residency(source_id)
        started = await self._create_root(
            start.params,
            session_id=start.session_id,
            definition=residence.definition.with_agent_config(start.params.agent_config),
            seed=start.seed,
            retries_unsaved=start.retries_unsaved,
        )
        return SessionForkResponse(state=started.state, last_event_id=started.last_event_id)

    async def _exists(self, session_id: str) -> bool:
        return self._sessions.knows(session_id) or (
            self._storage.serves_saved_sessions
            and await self._storage.snapshot(session_id) is not None
        )

    async def _fork_response(self, session_id: str) -> SessionForkResponse:
        read = await self.request(
            session_id,
            "app_server/session/read",
            SessionReadParams(session_id=session_id),
            SessionReadResponse,
        )
        return SessionForkResponse(state=read.state, last_event_id=read.last_event_id)

    async def _relocate(self, params: ConfigWriteParams) -> ConfigWriteResponse | ConfigWriteParams:
        """Move a root Session and its tree to the folder a ``config/write`` names, or
        return the write as a plain one when it keeps the Session's folder, under any path
        that names it.

        The root binds first in the new folder, from its new definition, so a folder the
        binding factory cannot open changes nothing. Then the root's execution saves the new
        configuration with its `relocation` checkpoint, the tree's executions close, and the
        root runs on the new binding. A child that worked in the root's folder moves with it
        and takes the new workspace when it next loads. Last, the model is told, before its
        next message, that the working directory changed; during a Turn that note commits with
        the move instead, so the Turn's next model call reads it.

        During the root's Turn the move lands between two of its steps: the root's execution
        keeps running, and takes the new folder's built-in tools, file system and process
        gateway at its next model call, so the calls the model already made run where it made
        them. A binding that holds resources of its own, such as a sandbox, cannot move so,
        and is refused while a Turn runs.
        """
        written = params.config
        current = (await self._held_record(params.session_id)).agent_config
        if current is None or written.workdir is None:
            # Nothing to move to: a plain write, which keeps `workdir` immutable.
            return params
        workdir = await _moved_workdir(current.workdir, written.workdir)
        if workdir is None:
            assert current.workdir is not None
            return _keeping_folder(params, current.workdir)
        moved: tuple[str, str | None, str | None] | None = None
        try:
            while True:
                record = await self._held_record(params.session_id)
                tree_lock = self._sessions.find_tree_lock(record.session_id)
                if tree_lock is None:
                    # A held root always has its tree's lock; only a child has none.
                    raise ChildSessionProcedureRefusedError(
                        method="app_server/session/config/write", backend="local"
                    )
                async with (
                    tree_lock,
                    self._holding(record.session_id) as (root, residence),
                    AsyncExitStack() as held_children,
                ):
                    if self._sessions.find_tree_lock(root.session_id) is not tree_lock:
                        # It left memory and reopened under a new lock while this waited.
                        continue
                    current = root.agent_config
                    if root.closed or root.session_id in self._cancels or current is None:
                        raise LocalSessionClosedError("The local Session has ended")
                    if root.failure is not None:
                        raise _unavailable_session_error(root.session_id)
                    if current.workdir is not None and await _same_folder(current.workdir, workdir):
                        # Another write moved it there while this one waited.
                        return _keeping_folder(params, current.workdir)
                    children = [
                        self._sessions.residency(child.session_id)
                        for child in self._sessions.tree(root.session_id)
                        if child is not root
                    ]
                    worker = residence.worker or await self._reload(root, residence)
                    during_turn = await self._refuse_busy_tree(
                        root, worker, children, held_children
                    )
                    config = written.model_copy(update={"workdir": workdir})
                    # Before the bind, so a refused configuration opens nothing, such as a Sandbox.
                    # A provider move during a Turn is refused only at the commit, which the
                    # runtime decides under its lock; the binding is closed then.
                    relocation = worker.check_relocation(config)
                    binding = await self._bind(
                        residence.definition.with_agent_config(config), None, root.binding_context
                    )
                    # As at start, the Session runs and is saved with the configuration the binding
                    # built in this process, such as the Sandbox it opened.
                    bound = binding.definition.agent_config
                    # Saved before the root's read model, so a reopen after a crash that finds the
                    # root's move only in its journal moves the children not saved yet.
                    move_children = functools.partial(
                        _move_child_records, children, relocation.previous_workdir, bound.workdir
                    )

                    try:
                        if bound.workdir is None or not await _same_folder(bound.workdir, workdir):
                            raise ValueError("The binding factory must keep the Session's workdir")
                        if during_turn is not None and _holds_folder_resources(
                            residence, worker, binding
                        ):
                            raise LocalSessionBusyError(
                                "The local Session cannot move while a Turn runs: its binding "
                                "holds resources of its own, such as a sandbox",
                                active_turn_id=during_turn,
                            )
                    except BaseException as error:
                        await self._cleanup_failed_binding(None, binding, error)
                        raise
                    before = root.agent_config
                    # During a Turn the running execution takes the new folder's tools at its
                    # next model call, staged with the commit.
                    moved_tools = (
                        None if during_turn is None else _moved_tools(_root_workspace(binding))
                    )
                    # During a Turn the note commits with the move, so the Turn's next model
                    # call reads it.
                    note = (
                        None
                        if during_turn is None
                        else _moved_note(relocation.previous_workdir, bound.workdir)
                    )
                    try:
                        await worker.relocate(
                            config,
                            bound,
                            before_save=move_children,
                            note=note,
                            moved_tools=moved_tools,
                        )
                        if during_turn is None:
                            moved = (root.session_id, relocation.previous_workdir, bound.workdir)
                    except BaseException as error:
                        # A commit replaces the record's configuration; until then nothing
                        # applied, also when the binding built the folder the Session has.
                        if root.agent_config is before:
                            await self._cleanup_failed_binding(None, binding, error)
                            raise
                        # The move committed, and only saving the read model failed: the Session
                        # still runs in the new folder.
                        if during_turn is None:
                            moved = (root.session_id, relocation.previous_workdir, bound.workdir)
                        await self._rebind_tree(
                            root, residence, children, binding, during_turn=during_turn is not None
                        )
                        raise
                    await self._rebind_tree(
                        root, residence, children, binding, during_turn=during_turn is not None
                    )
                    return ConfigWriteResponse(
                        config=bound.model_copy(deep=True), last_event_id=root._last_event_id
                    )
        finally:
            if moved is not None:
                # Outside the move's locks, as the note is a command for the Session; also when
                # the move committed and work after it failed.
                await self._tell_model_moved(*moved)

    async def _tell_model_moved(
        self,
        session_id: str,
        previous: str | None,
        workdir: str | None,
        *,
        forked_from: str | None = None,
    ) -> None:
        """Give the model, before its next message, the note the CLI gives after a move; also
        sent to a fork of ``forked_from`` that runs in another folder than its source.

        Best effort, as there: the move or the fork stands when the note fails, which is logged.
        """
        note = _moved_note(previous, workdir)
        try:
            async with self._using_execution(session_id) as execution:
                # Context steered to a Turn that does not run waits for the next Turn's start,
                # where `message/send` would start a Turn of its own.
                await execution.request(
                    "app_server/session/turn/steer",
                    TurnSteerParams(
                        session_id=session_id,
                        expected_turn_id=str(uuid4()),
                        context_messages=[
                            SessionContextMessage(content=[TextContentBlock(text=note)])
                        ],
                    ),
                    TurnSteerResponse,
                )
        except Exception as error:
            logger.warning(
                "local_session_move_note_failed",
                session_id=session_id,
                forked_from=forked_from,
                error_type=type(error).__name__,
            )

    async def _refuse_busy_tree(
        self,
        root: LocalSessionRecord,
        worker: LocalSessionExecution,
        children: list[SessionResidency],
        held_children: AsyncExitStack,
    ) -> str | None:
        """Refuse a move while anything in the root's tree has work, but the root's own Turn;
        return the ID of that Turn, or None between Turns.

        Between Turns, a Turn that just ended still writes itself down for a moment, so the
        move waits a bounded time for that first, and input waiting for the root's next Turn,
        such as a subagent's notice, refuses the move: the tree must
        not leave it behind, and so does a running compaction. During a Turn, that input goes
        to the Turn. Either way a running background process or subagent refuses the move, as
        does a child's waiting input. The caller holds the root's residency lock; the
        children's are taken here into ``held_children``, for the rest of the move.
        """
        state = root._require_state()
        during_turn = state.active_turn_id
        # The Runtime's own records too: a Host may not report its processes to clients.
        runtime_state = worker.runtime_state()
        process_runs = any(
            process.status == "running" for process in state.background_processes
        ) or (
            runtime_state is not None
            and BackgroundProcessSupervisor.needs_polling(
                runtime_state.process_records, runtime_state.abandoned_process_starts
            )
        )
        # During a Turn, a child operation of the root retries through this manager, under the
        # tree lock the move holds: it would wait for the move, and the move for it.
        # TODO: a spawn that starts after this check and is abandoned before the move commits
        # can still deadlock so; closing it needs the manager and the Runtime to take their
        # locks in one order.
        child_work = (
            during_turn is not None
            and runtime_state is not None
            and (
                has_pending_child_operations(runtime_state)
                or bool(runtime_state.abandonment_outbox)
            )
        )
        if during_turn is None and not process_runs:
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(_MOVE_SETTLE_SECONDS):
                    await worker.wait_until_awaiting_command()
        if root.failure is not None:
            # The settle wait also ends when the Session fails; a failed Session does not move.
            raise _unavailable_session_error(root.session_id)
        # A command for a subagent takes only its own residency lock: holding them all keeps one
        # from starting before the move ends. Taken after the wait above, which may need one.
        for child in children:
            await held_children.enter_async_context(child.lock)
        if root.failure is not None:
            # The Session can also fail while the move waits for a child's lock.
            raise _unavailable_session_error(root.session_id)
        # The move holds every residency lock of the tree, so a new command waits for it; one
        # already in pins its Session, which counts as busy, the root's too. During a Turn
        # the root runs.
        busy = (
            (pinned, running)
            for pinned, running in self._busy_sessions(root.session_id)
            if during_turn is None or pinned is not None or running is not worker
        )
        if (
            process_runs
            or child_work
            or (during_turn is None and not worker.awaiting_command)
            or next(busy, None) is not None
        ):
            raise SessionBusyError(
                "The local Session cannot move while a compaction, a background process or "
                "a subagent runs"
            )
        held = (child.worker for child in children if child.worker is not None)
        if (during_turn is None and not worker.safely_idle) or not all(
            child.safely_idle for child in held
        ):
            raise SessionBusyError(
                "The local Session cannot move while it holds input for its next Turn, such "
                "as a subagent's notice; send a Turn first"
            )
        return during_turn

    async def _rebind_tree(
        self,
        root: LocalSessionRecord,
        residence: SessionResidency,
        children: list[SessionResidency],
        binding: LocalSessionBinding,
        *,
        during_turn: bool = False,
    ) -> None:
        """Run the tree on ``binding``, its root's new folder's, and close the old executions.

        The caller holds the tree lock and every residency lock of the tree. The new workspace
        is in place before anything old closes, so a Session whose old resources fail to close,
        or whose restore fails, still reloads in its new folder on its next command. The move
        already saved the children's records in the new folder (`_move_child_records`).

        ``during_turn``: the root runs a Turn, and its binding holds no resources of its own.
        Its execution keeps running, with the new workspace's built-in tools, file system and
        process gateway that the move staged on it; it reloads on the new binding once it
        leaves memory.
        """
        journal = residence.journal
        if journal is None:
            raise LocalSessionClosedError("A disposed local Session cannot move")
        if root.agent_config is not None:
            # The move saved the configuration with the fields a newer build saved, which the
            # binding's does not hold (ADR 0050): the Session runs and saves with the saved one.
            binding = replace(
                binding, definition=binding.definition.with_agent_config(root.agent_config)
            )
        running = residence.worker if during_turn else None
        old_workers = [
            worker
            for worker in (*(child.worker for child in reversed(children)), residence.worker)
            if worker is not None and worker is not running
        ]
        old_workspace = residence.workspace
        old_resources = residence.session_resources
        previous_workdir = residence.definition.agent_config.workdir
        workdir = binding.definition.agent_config.workdir
        workspace = _root_workspace(binding)
        residence.definition = binding.definition
        residence.workspace = workspace
        residence.process_gateway = _binding_process_gateway(binding, workspace)
        residence.session_resources = binding.session_resources
        residence.worker = running
        errors: list[BaseException] = []
        for child in children:
            child.workspace = workspace
            if child.process_gateway is old_workspace.process_gateway:
                child.process_gateway = workspace.process_gateway
            child.worker = None
            # A child that worked in its root's folder moves with it, and reloads there.
            if child.definition.agent_config.workdir == previous_workdir:
                child.definition = child.definition.with_agent_config(
                    child.definition.agent_config.model_copy(update={"workdir": workdir})
                )
            self._schedule_idle_release(child.record, child, None)
        # Children borrow the root's workspace, so they close first; the root's Session
        # resources close last.
        for worker in old_workers:
            try:
                await worker.close()
            except BaseException as error:
                errors.append(error)
        for resource in reversed(old_resources):
            try:
                await resource.close()
            except BaseException as error:
                errors.append(error)
        # The Runtime restores under the definition the binding built in this process.
        root.agent_config = binding.definition.agent_config
        if running is not None:
            _raise_cleanup_errors("Closing the old folder's Session failed after a move", errors)
            return
        worker = self._build_execution(root, binding, journal)
        try:
            await worker.restore()
        except BaseException as error:
            # The new folder's Session resources stay with the residency for the next reload.
            try:
                await worker.close()
            except BaseException as cleanup_error:
                error.add_note(f"Local execution cleanup also failed: {cleanup_error!r}")
            for close_error in errors:
                error.add_note(f"Closing the old folder's Session also failed: {close_error!r}")
            self._schedule_idle_release(root, residence, None)
            raise
        residence.worker = worker
        worker.mark_addressable()
        self._schedule_idle_release(root, residence, worker)
        _raise_cleanup_errors("Closing the old folder's Session failed after a move", errors)

    def _session_files(self, journal: JsonFileSessionJournal, session_id: str) -> LocalSessionFiles:
        return LocalSessionFiles(
            journal.path,
            session_lock=self._storage.lock(session_id),
            resident_history_bytes=self._residency_policy.resident_history_bytes,
            max_retained_events=self._residency_policy.max_retained_events,
        )

    async def _held_record(
        self, session_id: str, *, interrupt_left_turns: str | None = None
    ) -> LocalSessionRecord:
        """The record of ``session_id``, reopened first when only its saved files hold it.

        The Session reopens from its own saved definition, so the tools it was created with
        come back with it. An unknown or unsaved Session stays unknown.
        ``interrupt_left_turns``: see ``following``.
        """
        while True:
            if (record := await self._reopen_if_unloaded(session_id)) is not None:
                return record
            if self._storage.serves_saved_sessions and session_id not in self._sessions.records:
                unloaded_retry = False
                starting: asyncio.Lock | None = None
                reserved: asyncio.Lock | None = None
                async with self._lifecycle_lock:
                    self._ensure_open()
                    # The manager lock does not cover a reopen, so a saved child, whose root may
                    # be reopening now, is told apart first.
                    saved_root = await self._saved_root(session_id)
                    root_reopening = self._reopening.get(saved_root) if saved_root else None
                    if session_id in self._sessions.unloaded_children:
                        unloaded_retry = True
                    elif root_reopening is not None:
                        pass
                    elif saved_root is None or session_id in self._sessions.records:
                        starting = self._sessions.find_tree_lock(session_id)
                        # A concurrent request may have reopened it while this one waited.
                        if session_id not in self._sessions.records and starting is None:
                            reserved = await self._reserve_reopen(session_id)
                    else:
                        # Refused before its lock is taken: its root's reopen may take it.
                        raise child_reopen_refusal(session_id, saved_root)
                if root_reopening is not None:
                    await root_reopening.wait()
                    continue
                if unloaded_retry:
                    continue
                if reserved is not None:
                    await self._reopen_tree(
                        session_id, None, reserved, interrupt_left_turns=interrupt_left_turns
                    )
                if starting is not None:
                    # A start or reopen of this ID holds the tree: once it ends, look again.
                    async with starting:
                        pass
                    continue
            record = self._require_record(session_id)
            reopening = self._reopening.get(record.root_session_id)
            if reopening is None:
                return record
            # Its tree is still reopening: wait, then look again, since a failed reopen drops it.
            await reopening.wait()

    async def _saved_root(self, session_id: str) -> str | None:
        """The root of ``session_id`` when it is a saved child, read without its lock.

        ``None`` for a root, an unsaved Session, or files that cannot be read: the caller then
        reopens it as a root, which reports what it finds.
        """
        journal = await asyncio.to_thread(saved_journal, self._journal_factory, session_id)
        if journal is None:
            return None
        try:
            session, _cached = await asyncio.to_thread(
                read_session_summary, journal.path, session_id
            )
        except (OSError, SessionControlPlaneError):
            return None
        if session is None or session.parent_session_id is None:
            return None
        return str(session.root_session_id)

    def _saved_read_budget(self, params: SessionModel) -> int | None:
        """The history budget of a read of a saved Session: none (the whole read model, as a read
        of a Session no manager holds always was) when the request asks for the history in one
        page that the resident window cannot hold, so that it does not scan and decode what it
        reads whole anyway."""
        budget = self._residency_policy.resident_history_bytes
        if budget is None:
            return None
        page = None
        if isinstance(params, SessionReadParams):
            if params.history is None:
                return None
            page = params.history
        elif isinstance(params, SessionHistoryListParams) and params.turn_id is None:
            page = params.page
        if page is not None and page.limit > budget // _SMALLEST_ENTRY_BYTES:
            return None
        return budget

    @asynccontextmanager
    async def _holding(
        self, session_id: str, *, interrupt_left_turns: str | None = None
    ) -> AsyncIterator[tuple[LocalSessionRecord, SessionResidency]]:
        """Hold the Session's residency lock, reopening it first if it left memory meanwhile.

        Leaving memory takes this lock too, so the record cannot leave while it is held.
        ``interrupt_left_turns``: see ``following``.
        """
        while True:
            record = await self._held_record(session_id, interrupt_left_turns=interrupt_left_turns)
            residence = self._sessions.residency(session_id)
            async with residence.lock:
                if self._sessions.records.get(session_id) is not record:
                    # It left memory while this request waited for the lock.
                    continue
                yield record, residence
                return

    def _event_log(self, session_id: str) -> SessionEventLog | None:
        factory = self._event_log_factory
        if factory is None or not is_safe_session_id(session_id):
            return None
        try:
            return factory(session_id)
        except ValueError:
            return None

    def _is_record_ready(self, session_id: str) -> bool:
        """Whether ``session_id`` is held in memory and its tree has finished reopening."""
        record = self._sessions.records.get(session_id)
        return record is not None and record.root_session_id not in self._reopening

    @asynccontextmanager
    async def _try_following_held(
        self,
        session_id: str,
        *,
        wake_signals: Sequence[asyncio.Event] = (),
    ) -> AsyncIterator[LocalSessionRecord | None]:
        """Follow ``session_id`` once this manager holds a ready tree; wait through in-flight
        tree transitions and yield ``None`` when the tree leaves memory or a wake signal fires."""
        self._ensure_open()
        pinned: SessionResidency | None = None
        record: LocalSessionRecord | None = None
        while True:
            if self._close_task is not None or any(sig.is_set() for sig in wake_signals):
                break
            tree_changed = self._tree_changes.changed()
            residence = self._sessions.find_residency(session_id)
            if residence is not None:
                reopening: asyncio.Event | None = None
                async with residence.lock:
                    self._ensure_open()
                    current = self._sessions.records.get(session_id)
                    if current is None or current is not residence.record:
                        continue
                    reopening = self._reopening.get(current.root_session_id)
                    if reopening is None:
                        residence.followers += 1
                        residence.unfollowed.clear()
                        pinned = residence
                        record = current
                        break
                await _first_of(
                    [tree_changed.wait(), reopening.wait(), *(sig.wait() for sig in wake_signals)]
                )
                continue
            reopening = self._reopening.get(session_id)
            if reopening is not None:
                await _first_of(
                    [tree_changed.wait(), reopening.wait(), *(sig.wait() for sig in wake_signals)]
                )
                continue
            tree_lock = self._sessions.find_tree_lock(session_id)
            if tree_lock is not None:
                waits: list[Awaitable[object]] = [
                    tree_changed.wait(),
                    *(sig.wait() for sig in wake_signals),
                ]
                if tree_lock.locked():

                    async def _wait_lock(lock: asyncio.Lock) -> None:
                        async with lock:
                            pass

                    waits.append(_wait_lock(tree_lock))
                await _first_of(waits)
                continue
            break
        try:
            yield record
        finally:
            if pinned is not None:
                self._release_follower(pinned)

    def _release_follower(self, residence: SessionResidency) -> None:
        residence.followers -= 1
        if residence.followers == 0:
            residence.unfollowed.set()
            root_session_id = residence.record.root_session_id
            if root_session_id in self._ended_roots and not self._tree_is_held(root_session_id):
                self._schedule_ended_eviction()

    async def read_events(
        self,
        params: EventsReadParams,
        *,
        attachment_closed: Callable[[], bool] = lambda: False,
        closed_signal: asyncio.Event | None = None,
        track_record: Callable[[LocalSessionRecord], AbstractAsyncContextManager[None]]
        | None = None,
    ) -> AsyncIterator[ClientTransportStreamItem]:
        """Replay and follow a Session's events, lock-free from saved event files when not held."""
        self._ensure_open()
        session_id = params.session_id
        if session_id not in self._sessions.records and not is_safe_session_id(session_id):
            raise SessionControlPlaneError(
                SESSION_NOT_FOUND, f"Local Session {session_id!r} was not found"
            )
        log: SessionEventLog | None = None
        log_checked = False
        journal_path: Path | None = None
        journal_checked = False

        def _resolve_lock_free_journal() -> Path | None:
            nonlocal journal_path, journal_checked
            if not journal_checked:
                journal_checked = True
                if self._storage.serves_saved_sessions and is_safe_session_id(session_id):
                    journal = file_journal(self._journal_factory, session_id)
                    journal_path = journal.path if journal is not None else None
            return journal_path

        def _resolve_lock_free_log() -> SessionEventLog | None:
            nonlocal log, log_checked
            if not log_checked:
                log_checked = True
                if (
                    self._replay_from_event_log
                    and self._storage.serves_saved_sessions
                    and is_safe_session_id(session_id)
                ):
                    log = self._event_log(session_id)
            return log

        async def _refresh_saved_fence() -> SavedSessionFence | None:
            return await self._storage.read_fence(session_id, check_journal=False)

        def _is_locally_loading_or_held(root_session_id: str | None = None) -> bool:
            if (
                session_id in self._sessions.records
                or self._sessions.find_tree_lock(session_id) is not None
                or session_id in self._reopening
            ):
                return True
            # Subagents require their root: never bypass lazy child loading or
            # CHILD_SESSION_REQUIRES_PARENT with a proactive lock-free read.
            return root_session_id is not None and root_session_id != session_id

        current_params = params
        stream_started = False
        last_event_id: EventId | None = params.after_event_id
        pinned_created_at: int | None = None
        prefer_event_log = False
        last_route: Literal["saved", "event_log"] | None = None
        pending_tail: (
            tuple[SavedSessionFence, LockFreeTailSource, Literal["saved", "event_log"]] | None
        ) = None
        wake_signals = tuple(
            signal for signal in (self._closed_signal, closed_signal) if signal is not None
        )

        def _end_item(
            reason: Literal["client_closed", "server_closed"] = "server_closed",
        ) -> TransportStreamEnded:
            return TransportStreamEnded(
                reason=reason,
                latest_event_id=last_event_id or _event_id(session_id, 0),
            )

        def _close_end_item(route: str | None) -> TransportStreamEnded | None:
            reason: Literal["client_closed", "server_closed"] = (
                "client_closed" if attachment_closed() else "server_closed"
            )
            logger.info(
                "local_session_read_events_ended",
                session_id=session_id,
                route=route,
                reason=reason,
            )
            return _end_item(reason) if stream_started else None

        async def _open_log_tail(
            fence: SavedSessionFence,
            tail_params: EventsReadParams,
        ) -> tuple[LockFreeTailSource, Literal["event_log"]] | None:
            candidate_log = _resolve_lock_free_log()
            if candidate_log is None or (
                fence.event_count > 0 and not await candidate_log.exists()
            ):
                return None
            return (
                candidate_log.open_tail_source(
                    tail_params,
                    read_fence=_refresh_saved_fence,
                    initial_fence=fence,
                ),
                "event_log",
            )

        async def _build_tail_source(
            fence: SavedSessionFence,
            *,
            prefer_log: bool,
        ) -> tuple[LockFreeTailSource, Literal["saved", "event_log"]] | None:
            if prefer_log:
                log_tail = await _open_log_tail(fence, current_params)
                if log_tail is not None:
                    return log_tail
            candidate_journal = _resolve_lock_free_journal()
            if candidate_journal is not None:
                return (
                    SavedEventsTailSource(
                        candidate_journal,
                        current_params,
                        initial_fence=fence,
                        read_fence=_refresh_saved_fence,
                        max_retained_events=self._residency_policy.max_retained_events,
                        read_policy=self._saved_events_read_policy,
                        wake_signals=wake_signals,
                        next_wake_signal=self._record_loaded.changed,
                    ),
                    "saved",
                )
            return await _open_log_tail(fence, current_params)

        async def _stream_record(
            record: LocalSessionRecord,
        ) -> AsyncIterator[ClientTransportStreamItem]:
            nonlocal stream_started, last_event_id
            stream = record.read_events(current_params, attachment_closed=attachment_closed)
            tracker = track_record(record) if track_record is not None else contextlib.nullcontext()
            try:
                async with tracker:
                    async for item in stream:
                        if isinstance(item, TransportStreamStarted):
                            if stream_started:
                                continue
                            stream_started = True
                        elif isinstance(item, ClientEventBatch) and item.events:
                            last_event_id = item.events[-1].event_id
                        yield item
            finally:
                if isinstance(stream, AsyncGenerator):
                    await stream.aclose()

        while True:
            if attachment_closed() or self._close_task is not None:
                if (end := _close_end_item(last_route)) is not None:
                    yield end
                return
            tail: (
                tuple[SavedSessionFence, LockFreeTailSource, Literal["saved", "event_log"]] | None
            ) = None
            if pending_tail is not None:
                tail = pending_tail
                pending_tail = None
            elif not _is_locally_loading_or_held(None):
                candidate_journal = _resolve_lock_free_journal()
                candidate_log = _resolve_lock_free_log()
                if candidate_journal is not None or candidate_log is not None:
                    fence = await self._storage.read_fence(session_id)
                    if pinned_created_at is not None and (
                        fence is None or fence.created_at != pinned_created_at
                    ):
                        logger.info(
                            "local_session_read_events_ended",
                            session_id=session_id,
                            route=last_route,
                            reason="created_at_changed",
                        )
                        if stream_started:
                            yield _end_item()
                        return
                    if fence is None:
                        if candidate_journal is not None and not _is_locally_loading_or_held(None):
                            raise SessionControlPlaneError(
                                SESSION_NOT_FOUND,
                                f"Local Session {session_id!r} was not found",
                            )
                    elif not _is_locally_loading_or_held(fence.root_session_id):
                        built = await _build_tail_source(fence, prefer_log=prefer_event_log)
                        if built is not None:
                            tail = (fence, built[0], built[1])

            if tail is not None:
                fence, source, route = tail
                last_route = route
                if pinned_created_at is None:
                    pinned_created_at = fence.created_at
                elif fence.created_at != pinned_created_at:
                    logger.info(
                        "local_session_read_events_ended",
                        session_id=session_id,
                        route=route,
                        reason="created_at_changed",
                    )
                    if stream_started:
                        yield _end_item()
                    return
                ended = False
                tail_stream = tail_lock_free_events(
                    source,
                    current_params,
                    attachment_closed=attachment_closed,
                    manager_closed=lambda: self._close_task is not None,
                    wake_signals=wake_signals,
                    next_wake_signal=self._record_loaded.changed,
                    emit_started=not stream_started,
                    stop_for_handoff=lambda: self._is_record_ready(session_id),
                )
                try:
                    async for item in tail_stream:
                        if isinstance(item, TransportStreamStarted):
                            stream_started = True
                        elif isinstance(item, ClientEventBatch) and item.events:
                            last_event_id = item.events[-1].event_id
                        elif isinstance(item, TransportStreamEnded):
                            ended = True
                        yield item
                except LocalSessionEventCursorExpiredError:
                    if route == "saved" and _resolve_lock_free_log() is not None:
                        fresh_fence = await _refresh_saved_fence()
                        if fresh_fence is None or fresh_fence.created_at != pinned_created_at:
                            logger.info(
                                "local_session_read_events_ended",
                                session_id=session_id,
                                route=route,
                                reason="created_at_changed",
                            )
                            if stream_started:
                                yield _end_item()
                            return
                        fallback_params = params.model_copy(
                            update={"after_event_id": last_event_id}
                        )
                        log_tail = await _open_log_tail(fresh_fence, fallback_params)
                        if log_tail is not None:
                            prefer_event_log = True
                            current_params = fallback_params
                            logger.info(
                                "local_session_read_events_route_switch",
                                session_id=session_id,
                                route="event_log",
                                reason="saved_cursor_expired",
                            )
                            pending_tail = (fresh_fence, log_tail[0], log_tail[1])
                            continue
                    raise
                finally:
                    if isinstance(tail_stream, AsyncGenerator):
                        await tail_stream.aclose()
                if ended:
                    return
                current_params = params.model_copy(update={"after_event_id": last_event_id})
                continue

            if pinned_created_at is not None:
                if _is_locally_loading_or_held(None):
                    async with self._try_following_held(
                        session_id, wake_signals=wake_signals
                    ) as held_record:
                        if held_record is not None:
                            if (
                                not held_record.reopened
                                or held_record.state is None
                                or held_record.state.session.created_at != pinned_created_at
                            ):
                                logger.info(
                                    "local_session_read_events_ended",
                                    session_id=session_id,
                                    route="held",
                                    reason="created_at_changed",
                                )
                                if stream_started:
                                    yield _end_item()
                                return
                            record_stream = _stream_record(held_record)
                            try:
                                async for item in record_stream:
                                    yield item
                            finally:
                                if isinstance(record_stream, AsyncGenerator):
                                    await record_stream.aclose()
                            return
                    continue
                if (end := _close_end_item(last_route)) is not None:
                    yield end
                return

            try:
                async with self.following(session_id) as record:
                    record_stream = _stream_record(record)
                    try:
                        async for item in record_stream:
                            yield item
                    finally:
                        if isinstance(record_stream, AsyncGenerator):
                            await record_stream.aclose()
                return
            except SessionControlPlaneError as error:
                if error.code != SESSION_IN_USE:
                    raise
                fence = await self._storage.read_fence(session_id)
                if fence is None or fence.root_session_id != session_id:
                    raise
                built = await _build_tail_source(fence, prefer_log=False)
                if built is None:
                    raise
                logger.info(
                    "local_session_read_events_route_switch",
                    session_id=session_id,
                    route=built[1],
                    reason="session_in_use",
                )
                pending_tail = (fence, built[0], built[1])

    async def saved_running_turn_id(self, session_id: str) -> str | None:
        """Return a running Turn ID left in ``session_id`` or its saved tree, lock-free."""
        self._ensure_open()
        return await asyncio.to_thread(saved_running_turn_id, self._journal_factory, session_id)

    @asynccontextmanager
    async def following(
        self, session_id: str, *, interrupt_left_turns: str | None = None
    ) -> AsyncIterator[LocalSessionRecord]:
        """Follow a Session's events: reopen it if only its files hold it, and keep it in memory.

        Following holds the Session, so it is refused where a command is: another process holds
        it, or it is a saved subagent. With ``interrupt_left_turns``, a reopen from its files
        interrupts, with that reason, the Turns an earlier process left running in the tree,
        before any of their saved model or tool calls starts, whether that process closed or
        crashed. A Session already in memory keeps its running Turns.
        """
        self._ensure_open()
        async with self._holding(session_id, interrupt_left_turns=interrupt_left_turns) as (
            record,
            residence,
        ):
            residence.followers += 1
            residence.unfollowed.clear()
        try:
            yield record
        finally:
            self._release_follower(residence)

    def _start_cancel(self, root: LocalSessionRecord, reason: str) -> Awaitable[None]:
        """Start ending this Session Tree for good, as a served cancel does; return the end.

        Every running Turn is interrupted with ``reason``, then each Session closes, children
        first. A tree that already ended accepts the cancel and stays as it is; a root closed
        alone ends with it the subagents it left open. The end
        runs in its own task, started once, so a tool of this tree that cancels its own Session
        is not waited on; the records still serve reads afterwards.
        """
        task = self._cancels.get(root.session_id)
        if task is not None:
            return task
        if self._tree_has_ended(root):
            done: asyncio.Future[None] = asyncio.get_running_loop().create_future()
            done.set_result(None)
            return done
        task = asyncio.create_task(
            self._end_cancelled_tree(root.session_id, reason),
            name=f"local-tree-cancel:{root.session_id}",
        )
        self._cancels[root.session_id] = task
        return task

    async def _end_cancelled_tree(self, root_session_id: str, reason: str) -> None:
        # Mark the tree first: an idle disposal may end a Session before this one does.
        self._mark_cancelled(root_session_id)
        try:
            # A command admitted just before the cancel can still start a Turn, so interrupt
            # again each time a command leaves or a Turn ends, until no Turn runs and no command
            # is in. Work that outlives its Turn, such as a background process, ends with the
            # disposal below: waiting for it could take forever.
            await self._interrupt_tree(root_session_id, reason)
            while waits := self._turn_waits(root_session_id):
                await _first_of(waits)
                await self._interrupt_tree(root_session_id, reason)
        finally:
            try:
                await self._dispose_tree(root_session_id)
            finally:
                del self._cancels[root_session_id]
                if root_session_id in self._ended_roots and not self._tree_is_held(root_session_id):
                    self._schedule_ended_eviction()

    @staticmethod
    def _tree_has_ended(root: LocalSessionRecord) -> bool:
        """Whether ``root``'s whole tree ended, by a cancel or a tree disposal, as its record
        saves it. A root closed alone has not, even once its subagents closed: each one's own
        saved end decides there (ADR 0041). A disposal that is still running, or failed before
        the root closed, has not either. Each decision on a tree's end reads this, never the
        root's own end."""
        return root.tree_ended and root.closed

    def _mark_cancelled(self, root_session_id: str) -> None:
        """End this tree's Sessions as a deployed cancel does: terminated, with no reason."""
        for record in self._sessions.tree(root_session_id):
            record.end_reason = None

    def _turn_waits(self, root_session_id: str) -> list[Awaitable[object]]:
        """Wait for each command in this tree to leave and each running Turn to end."""
        waits: list[Awaitable[object]] = []
        for record in self._sessions.live_tree(root_session_id):
            residence = self._sessions.residency(record.session_id)
            if residence.users:
                waits.append(residence.released.wait())
            if _runs_turn(record):
                assert record.state is not None
                waits.append(_wait_until_turn_changes(record, record.state.active_turn_id))
        return waits

    async def _interrupt_tree(self, root_session_id: str, reason: str) -> None:
        """Interrupt every running Turn of this Session Tree, the root first."""
        for record in self._sessions.live_tree(root_session_id):
            session_id = record.session_id
            if record.state is None or record.state.active_turn_id is None:
                continue
            execution = self._sessions.worker(session_id)
            if execution is None or execution.closing:
                continue
            try:
                await execution.interrupt_for_cancel(
                    TurnInterruptParams(
                        session_id=session_id,
                        expected_turn_id=record.state.active_turn_id,
                        reason=reason,
                    )
                )
            except (LocalSessionTurnConflictError, LocalSessionClosedError):
                # The Turn ended or the execution closed meanwhile, so nothing is left to stop.
                continue

    def record(self, session_id: str) -> LocalSessionRecord:
        """Return retained state for subscriptions, without making execution resident.

        A saved child kept unloaded under its reopened root has none until a request targets it:
        ``session`` reads it.
        """
        self._ensure_open()
        return self._require_record(session_id)

    def session(self, session_id: str) -> Session:
        """The catalog's ``Session`` for one ID, without loading it: a loaded Session's, or the
        saved one of a child kept unloaded under its reopened root.

        Raises ``SESSION_NOT_FOUND`` for an ID this manager does not hold, one not started yet,
        and an unloaded child whose saved summary could not be read: the catalog lists none.
        """
        self._ensure_open()
        unloaded = self._sessions.unloaded_children.get(session_id)
        if unloaded is not None:
            if (session := unloaded.listed_session) is None:
                raise SessionControlPlaneError(
                    SESSION_NOT_FOUND, f"Local Session {session_id!r} has no readable summary"
                )
            return session.model_copy(deep=True)
        record = self._require_record(session_id)
        if record.state is None:
            raise SessionControlPlaneError(
                SESSION_NOT_FOUND, f"Local Session {session_id!r} has not started"
            )
        return record.state.session.model_copy(deep=True)

    def runtime_state(self, session_id: str) -> RuntimeSessionState | None:
        """A copy of a loaded Session's committed Runtime state; None while it is not loaded.

        For the binding factory's resources, which read what the Session runs with now, such as the
        capabilities of its active revision. It never loads the Session.
        """
        self._ensure_open()
        worker = self._sessions.worker(session_id)
        return worker.runtime_state() if worker is not None else None

    @asynccontextmanager
    async def _using_execution(
        self, session_id: str, *, agent_delivery: bool = False
    ) -> AsyncIterator[LocalSessionExecution]:
        self._ensure_open()
        async with self._holding(session_id) as (record, residence):
            self._ensure_open()
            ending = record.closed or record.root_session_id in self._cancels
            if ending and not agent_delivery:
                # A served Session refuses commands once it ended or a cancel was accepted.
                raise LocalSessionClosedError("The local Session has ended")
            if ending or record.failure is not None:
                raise _unavailable_session_error(session_id)
            # Pin before a reload, so a wait for the tree to be idle does not see it idle
            # while the Session reloads.
            residence.users += 1
            residence.released.clear()
            execution = residence.worker
            if execution is None:
                try:
                    execution = await self._reload(record, residence)
                except BaseException as error:
                    self._unpin(residence)
                    if not agent_delivery or not isinstance(error, Exception):
                        raise
                    # The sender gets a typed failure and keeps running. The recipient
                    # stays known and unloaded; a later command reloads it again.
                    raise SessionControlPlaneError(
                        SESSION_RELOAD_FAILED,
                        f"The local Session could not reload: {error!r}",
                    ) from error
        try:
            # Admission may wait for a Hook. An interrupt or callback must still enter.
            yield execution
        finally:
            async with residence.lock:
                self._unpin(residence)

    async def _load_execution(self, session_id: str) -> LocalSessionExecution:
        """Make the Session resident and return its execution, without keeping it pinned."""
        async with self._using_execution(session_id) as execution:
            return execution

    def _unpin(self, residence: SessionResidency) -> None:
        residence.users -= 1
        if residence.users == 0:
            residence.released.set()
            root_session_id = residence.record.root_session_id
            if root_session_id in self._ended_roots and not self._tree_is_held(root_session_id):
                self._schedule_ended_eviction()

    async def close(self) -> None:
        """Stop all owned workers before releasing the root workspace."""
        if self._close_task is None:
            self._close_task = asyncio.create_task(
                self._close(), name="local-session-manager-close"
            )
            self._closed_signal.set()
            self._tree_changes.notify()
        await finish_local_cleanup(self._close_task)

    async def dispose_session(self, session_id: str) -> None:
        """Close only this logical Session; retain its reads and independent descendants.

        A saved root Session that left memory, or leaves it meanwhile, reopens first, so it ends
        in its saved files too. A saved subagent whose tree left memory is refused, as a command
        to it is: dispose of its root's tree instead.
        """
        self._ensure_open()
        task = asyncio.create_task(
            self._dispose_held(session_id, tree=False), name=f"local-session-dispose:{session_id}"
        )
        await finish_local_cleanup(task)

    async def _dispose_held(self, session_id: str, *, tree: bool) -> None:
        """Close this Session, or with ``tree`` its whole Session Tree, holding it in memory.

        Its saved files keep a Session that leaves memory before the close takes its lock, and
        the next command would reopen it: as a cancel does, reopen it and close it again.
        """
        while True:
            record = await self._held_record(session_id)
            if tree and record.parent_session_id is not None:
                raise LocalSessionProcedureError("This procedure requires a root Session")
            closed = await (self._dispose_tree(session_id) if tree else self._dispose(session_id))
            if closed or not self._storage.serves_saved_sessions:
                return

    async def wait_until_tree_idle(self, root_session_id: str) -> None:
        """Return once nothing runs in this Session Tree until a client sends a command.

        Model input that waits for a Session's next Turn does not count. A closed or failed
        Session counts as idle, and so does one whose execution is closing: an idle unload
        closes only an idle execution, and a command that arrives meanwhile waits for it.
        """
        self._require_root(root_session_id)
        # One Session going idle can start work in another, so check the whole tree again.
        while waits := self._busy_waits(root_session_id):
            await asyncio.gather(*waits, return_exceptions=True)

    async def wait_until_turns_end(self, root_session_id: str) -> None:
        """Return once no Turn runs and no command is in, in this Session Tree.

        Work that outlives its Turn, such as a background process, does not count: disposing the
        tree ends it.
        """
        self._require_root(root_session_id)
        # A command that leaves can start a Turn, and a Turn can start one in another Session.
        while waits := self._turn_waits(root_session_id):
            await asyncio.gather(*waits, return_exceptions=True)

    def tree_is_idle(self, root_session_id: str) -> bool:
        """Whether nothing runs in this Session Tree now, as ``wait_until_tree_idle`` counts it."""
        self._require_root(root_session_id)
        return next(self._busy_sessions(root_session_id), None) is None

    def _busy_waits(self, root_session_id: str) -> list[Awaitable[object]]:
        """Wait for each Session of this tree that runs or is pinned; none means idle."""
        waits: list[Awaitable[object]] = []
        for pinned, running in self._busy_sessions(root_session_id):
            if pinned is not None:
                waits.append(pinned.released.wait())
            if running is not None:
                waits.append(running.wait_until_awaiting_command())
        return waits

    def _busy_sessions(
        self, root_session_id: str
    ) -> Iterator[tuple[SessionResidency | None, LocalSessionExecution | None]]:
        """Yield each open Session of this tree that is pinned or runs, as (residency, worker)."""
        self._ensure_open()
        for record in self._sessions.live_tree(root_session_id):
            residence = self._sessions.residency(record.session_id)
            pinned = residence if residence.users else None
            worker = residence.worker
            running = (
                worker
                if worker is not None and not worker.closing and not worker.awaiting_command
                else None
            )
            if pinned is not None or running is not None:
                yield pinned, running

    async def dispose_tree(self, root_session_id: str) -> None:
        """Close every Session of this Session Tree, children first; retain their reads.

        A saved root that left memory, or leaves it meanwhile, reopens first, so its tree ends
        in its saved files too.
        """
        self._ensure_open()
        task = asyncio.create_task(
            self._dispose_held(root_session_id, tree=True),
            name=f"local-tree-dispose:{root_session_id}",
        )
        await finish_local_cleanup(task)

    async def _dispose_tree(self, root_session_id: str) -> bool:
        """Close the tree; ``False`` when its root left memory first, or was forgotten closed."""
        tree_lock = self._sessions.find_tree_lock(root_session_id)
        root = self._sessions.records.get(root_session_id)
        if root is None or tree_lock is None:
            return False
        async with tree_lock:
            if self._sessions.records.get(root_session_id) is not root:
                # It left memory while this waited, its lock with it.
                return False
            # A delete holds every child's file lock already and is about to remove all files.
            if root_session_id not in self._deletes:
                await self._reopen_all_unloaded_under_tree_lock(root_session_id)
            if root_session_id in self._cancels:
                # Again under the lock children start under, for a child that started meanwhile.
                self._mark_cancelled(root_session_id)
            tree = [record.session_id for record in self._sessions.tree(root_session_id)]
            # Saved with the root's end, which comes last, so a reopen ends what a failed save
            # left open under it. A root closed alone saved its end already and its files are
            # released: there each subagent's own saved end decides, here as in a later process.
            if not root.closed:
                root.tree_ended = True
            await self._dispose_all(tree, "Local Session Tree disposal failed")
        if self._close_task is None:
            self._record_ended_root(root_session_id)
            if not self._tree_is_held(root_session_id):
                self._schedule_ended_eviction()
        return True

    async def _close(self) -> None:
        await self._child_ends.cancel()
        if (eviction := self._eviction_task) is not None:
            self._eviction_task = None
            eviction.cancel()
            await asyncio.gather(eviction, return_exceptions=True)
        self._ended_roots.clear()
        self._held_trees.clear()
        try:
            async with self._lifecycle_lock, AsyncExitStack() as trees:
                # A reopen may wait on I/O that never ends: it stops and lets its tree go.
                now = asyncio.get_running_loop().time()
                for deadline in self._reopen_deadlines.values():
                    deadline.reschedule(now)
                # No tree starts once the manager closes; wait for those still starting or closing.
                # A fork whose Session is starting finishes first and records its receipt. If
                # this close overtakes the receipt's save, the reservation stays, and a repeat
                # resolves it.
                for tree_lock in self._sessions.tree_locks():
                    await trees.enter_async_context(tree_lock)
                await self._dispose_all(
                    list(self._sessions.records),
                    "Local Session manager shutdown failed",
                    mode="unload",
                )
        finally:
            # A cancel that waited for a tree this close took ends once the tree is free again.
            await asyncio.gather(*self._cancels.values(), return_exceptions=True)
            # So does a delete; it removes its files before this close returns, not after.
            await asyncio.gather(*self._deletes.values(), return_exceptions=True)

    async def forget_tree(self, root_session_id: str) -> None:
        """Drop every record of this closed Session Tree; its Sessions are then unknown here.

        Raises ``LocalSessionProcedureError`` while a Session of the tree is still open.
        """
        self._ensure_open()
        root = self._require_root(root_session_id)
        async with self._sessions.tree_lock(root_session_id):
            if self._sessions.records.get(root_session_id) is not root:
                # It left memory meanwhile, and its lock and records with it.
                return
            if not self._sessions.tree_closed(root_session_id):
                raise LocalSessionProcedureError("Only a closed Session Tree can be forgotten")
            self._forget([record.session_id for record in self._sessions.tree(root_session_id)])
            self._completion_budgets.pop(root_session_id, None)

    def retain_tree(self, root_session_id: str) -> None:
        """Keep this root Session Tree from being evicted while a client holds it."""
        self._held_trees[root_session_id] = self._held_trees.get(root_session_id, 0) + 1

    def unretain_tree(self, root_session_id: str) -> None:
        """Drop one hold taken with ``retain_tree`` and schedule eviction if the tree has ended."""
        remaining = self._held_trees.get(root_session_id, 0) - 1
        if remaining > 0:
            self._held_trees[root_session_id] = remaining
            return
        self._held_trees.pop(root_session_id, None)
        record = self._sessions.records.get(root_session_id)
        if (
            record is not None
            and record.parent_session_id is None
            and (record.closed or record.failure is not None)
        ):
            self._record_ended_root(root_session_id)
            if not self._tree_is_held(root_session_id):
                self._schedule_ended_eviction()

    def _record_ended_root(self, root_session_id: str) -> None:
        if self._residency_policy.max_retained_sessions is not None:
            self._ended_roots.setdefault(root_session_id, None)

    def _tree_is_held(self, root_session_id: str) -> bool:
        if (
            self._held_trees.get(root_session_id)
            or root_session_id in self._cancels
            or root_session_id in self._deletes
        ):
            return True
        return any(
            (residence := self._sessions.find_residency(member.session_id)) is not None
            and (residence.users > 0 or residence.followers > 0)
            for member in self._sessions.tree(root_session_id)
        )

    def _schedule_ended_eviction(self) -> None:
        limit = self._residency_policy.max_retained_sessions
        if (
            limit is None
            or self._close_task is not None
            or (self._eviction_task is not None and not self._eviction_task.done())
        ):
            return
        task = asyncio.get_running_loop().create_task(
            self._evict_ended_sessions(limit), name="local-session-evict-ended"
        )
        self._eviction_task = task

        def clear_eviction(done: asyncio.Task[None]) -> None:
            if self._eviction_task is done:
                self._eviction_task = None

        task.add_done_callback(clear_eviction)

    async def _evict_ended_sessions(self, limit: int) -> None:
        """Drop the oldest unheld ended root trees beyond ``limit``."""
        failed_this_pass: set[str] = set()
        while True:
            evictable = [
                root_id
                for root_id in self._ended_roots
                if not self._tree_is_held(root_id) and root_id not in failed_this_pass
            ]
            if len(evictable) <= limit:
                return
            candidate = evictable[0]
            try:
                forgotten = await self._evict_ended_tree(candidate)
            except Exception:
                logger.exception("local_session_evict_failed", root_session_id=candidate)
                failed_this_pass.add(candidate)
                if candidate in self._ended_roots:
                    self._ended_roots.pop(candidate, None)
                    self._ended_roots[candidate] = None
                continue
            if forgotten:
                logger.debug(
                    "local_session_evicted",
                    root_session_id=candidate,
                    retained_ended_sessions=len(self._ended_roots),
                )
            elif candidate not in self._sessions.records:
                self._ended_roots.pop(candidate, None)
            elif not self._tree_is_held(candidate):
                failed_this_pass.add(candidate)
                self._ended_roots.pop(candidate, None)
                self._ended_roots[candidate] = None

    async def _evict_ended_tree(self, root_session_id: str) -> bool:
        """Forget one ended unheld root tree under its lock and notify ``on_tree_forgotten``."""
        tree_lock = self._sessions.find_tree_lock(root_session_id)
        root = self._sessions.records.get(root_session_id)
        if root is None or tree_lock is None or root.parent_session_id is not None:
            return False
        if self._tree_is_held(root_session_id):
            return False
        if not root.closed:
            if root.failure is None:
                return False
            await self.dispose_tree(root_session_id)
        async with tree_lock, AsyncExitStack() as held_residencies:
            if self._sessions.records.get(root_session_id) is not root:
                return False
            if self._close_task is not None or self._tree_is_held(root_session_id):
                return False
            tree = self._sessions.tree(root_session_id)
            for member in tree:
                if (residence := self._sessions.find_residency(member.session_id)) is not None:
                    await held_residencies.enter_async_context(residence.lock)
            if self._close_task is not None or self._tree_is_held(root_session_id):
                return False
            if not self._sessions.tree_closed(root_session_id):
                return False
            subagent_ids = tuple(
                member.session_id for member in tree if member is not root
            ) + tuple(child.session_id for child in self._sessions.unloaded_tree(root_session_id))
            self._forget([member.session_id for member in tree])
            self._completion_budgets.pop(root_session_id, None)
        if self._on_tree_forgotten is not None:
            self._on_tree_forgotten(root_session_id, subagent_ids)
        return True

    async def delete_tree(self, session_id: str) -> CatalogDeleteResponse:
        """Delete a root Session and every subagent Session of its tree, with their saved files.

        A tree that runs stops first, as ``app_server/session/cancel`` stops it. Each Session
        of the tree with saved files is locked before anything stops or goes, so one that
        another process holds refuses the whole delete with ``session_in_use`` and nothing
        changes. Files go children first and each journal last, so another delete of the root
        finishes one that failed partway. The deleted Sessions are then unknown here: their
        followers' reads have ended, and a later call gets ``session_not_found``.
        A delete of a Session that is already being deleted waits for it and gets its answer.
        """
        self._ensure_open()
        task = self._deletes.get(session_id)
        if task is None:
            task = asyncio.create_task(
                self._delete_tree(session_id), name=f"local-tree-delete:{session_id}"
            )
            self._deletes[session_id] = task
            task.add_done_callback(lambda _: self._deletes.pop(session_id, None))
        return await finish_local_cleanup(task)

    async def _delete_tree(self, session_id: str) -> CatalogDeleteResponse:
        while True:
            self._ensure_open()
            root = self._sessions.records.get(session_id)
            deleted = (
                await self._delete_held_tree(root)
                if root is not None
                else await self._delete_saved_tree(session_id)
            )
            # ``None``: the tree entered or left memory meanwhile, so look again.
            if deleted is not None:
                # Removed each Session before its parent; reported as the subagents, sorted,
                # then the root, as the local runtime reports a delete.
                return CatalogDeleteResponse(
                    session_id=session_id,
                    tree_session_ids=[*sorted(deleted[:-1]), session_id],
                )

    async def _delete_held_tree(self, root: LocalSessionRecord) -> list[str] | None:
        if root.parent_session_id is not None:
            raise ChildSessionProcedureRefusedError(
                method=_CATALOG_DELETE, backend="local", reason=_DELETE_ITS_ROOT
            )
        tree_lock = self._sessions.tree_lock(root.session_id)
        # The tree lock keeps the tree from leaving memory or starting a child meanwhile.
        async with tree_lock:
            if self._sessions.records.get(root.session_id) is not root:
                return None
            tree = await self._tree_to_delete(root.session_id)
            handed_over = {
                session_id: record.files
                for session_id in tree
                if (record := self._sessions.records.get(session_id)) is not None
                and record.files is not None
            }
            files = await self._lock_tree(tree)
            stopped = self._start_cancel(root, "session deleted")
        try:
            # The cancel disposes the tree under the tree lock, so it is let go meanwhile; a
            # cancelled tree starts no child.
            await stopped
            async with tree_lock:
                await self._remove_tree_files(tree)
                self._forget(
                    [session_id for session_id in tree if session_id in self._sessions.records]
                )
                # A later Session given the same ID must not inherit this tree's budget.
                self._completion_budgets.pop(root.session_id, None)
        except BaseException:
            # A Session still in memory takes its lock back, so no other process opens a tree
            # this manager holds, and another delete of the root finishes this one.
            for session_id, held in handed_over.items():
                record = self._sessions.records.get(session_id)
                if record is not None and record.files is None:
                    record.files = held
                    files.remove(held)
            raise
        finally:
            for held in files:
                held.unlock()
        return tree

    async def _delete_saved_tree(self, session_id: str) -> list[str] | None:
        """Delete a tree that only its saved files hold; it stays out of memory meanwhile.

        A removal that fails partway lets every lock go, so until another delete finishes the
        tree, another process may open its root while a subagent's files are already gone.
        """
        tree_lock = await self._reserve_saved_tree(session_id)
        if tree_lock is None:
            return None
        try:
            tree, files = await self._lock_saved_tree(session_id)
            try:
                await self._remove_tree_files(tree)
            finally:
                for held in files:
                    held.unlock()
        finally:
            tree_lock.release()
            self._sessions.release_tree(session_id)
            self._tree_changes.notify()
        return tree

    async def _lock_saved_tree(self, session_id: str) -> tuple[list[str], list[LocalSessionFiles]]:
        """The saved tree of ``session_id`` and the locks of its Sessions, read again under them.

        Another process that held the root may have saved a new subagent before it let go, so a
        tree that changed once its locks are held is read and locked again.
        """
        while True:
            tree = await self._tree_to_delete(session_id)
            files = await self._lock_tree(tree)
            try:
                unchanged = await self._tree_to_delete(session_id) == tree
                # Another delete may have removed the tree since it was reserved: only a root
                # still saved under its lock is this delete's to finish.
                journal = await asyncio.to_thread(saved_journal, self._journal_factory, session_id)
                if journal is None or await load_saved_journal(journal, session_id) is None:
                    raise SessionControlPlaneError(
                        SESSION_NOT_FOUND, f"Unknown local Session {session_id!r}"
                    )
            except BaseException:
                for held in files:
                    held.unlock()
                raise
            if unchanged:
                return tree, files
            for held in files:
                held.unlock()

    async def _reserve_saved_tree(self, session_id: str) -> asyncio.Lock | None:
        """Reserve and take the tree lock of a saved root, as a start does, so the tree neither
        starts nor reopens meanwhile.

        Returns ``None`` when the tree entered memory, or once a start or reopen of it that held
        the lock ended. A journal alone is enough, so a delete cut off once the read model went
        still finishes.
        """
        async with self._lifecycle_lock:
            self._ensure_open()
            if session_id in self._sessions.records:
                return None
            starting = self._sessions.find_tree_lock(session_id)
            if starting is None:
                journal = (
                    await asyncio.to_thread(saved_journal, self._journal_factory, session_id)
                    if self._storage.serves_saved_sessions
                    else None
                )
                state = (
                    await load_saved_journal(journal, session_id) if journal is not None else None
                )
                if state is None:
                    raise SessionControlPlaneError(
                        SESSION_NOT_FOUND, f"Unknown local Session {session_id!r}"
                    )
                if state.parent_session_id is not None:
                    raise ChildSessionProcedureRefusedError(
                        method=_CATALOG_DELETE, backend="local", reason=_DELETE_ITS_ROOT
                    )
                tree_lock = self._sessions.reserve_tree(session_id)
                await tree_lock.acquire()
                return tree_lock
        async with starting:
            return None

    async def _tree_to_delete(self, root_session_id: str) -> list[str]:
        """The Sessions of this tree, held or only saved, each before its parent: the root last."""
        held_children: dict[str, list[str]] = {}
        for record in self._sessions.tree(root_session_id):
            if record.parent_session_id is not None:
                held_children.setdefault(record.parent_session_id, []).append(record.session_id)
        for child in self._sessions.unloaded_tree(root_session_id):
            held_children.setdefault(child.parent_session_id, []).append(child.session_id)
        return await saved_tree(self._journal_factory, root_session_id, held_children)

    async def _lock_tree(self, tree: list[str]) -> list[LocalSessionFiles]:
        """Hold the lock of each Session of ``tree`` that has saved files, the root first.

        A child its reopen does not lock (``_unlocked_child``) is not locked either: its folder
        stays as it was saved unless the delete removes it. A child whose read model cannot be
        read is locked: a delete reads no read model, so it removes that child too.

        A record that holds its lock hands it over, so the delete keeps it once the tree is
        disposed. Another process holding one refuses with ``session_in_use``, once the locks
        taken are let go and before any record hands its lock over.
        """
        locked: list[LocalSessionFiles] = []
        try:
            for session_id in reversed(tree):
                record = self._sessions.records.get(session_id)
                if record is not None and record.files is not None:
                    continue
                journal = await asyncio.to_thread(saved_journal, self._journal_factory, session_id)
                if journal is None or (
                    session_id != tree[-1] and await _unlocked_for_delete(journal)
                ):
                    continue
                files = self._session_files(journal, session_id)
                # Held, not opened: a refusal of a later lock must leave this Session untouched.
                files.hold(session_id)
                locked.append(files)
        except BaseException:
            for files in locked:
                files.unlock()
            raise
        for session_id in tree:
            record = self._sessions.records.get(session_id)
            if record is not None and record.files is not None:
                locked.append(record.files)
                record.files = None
        return locked

    async def _remove_tree_files(self, tree: list[str]) -> None:
        """Remove the saved files of each Session of ``tree``, in order.

        The root's plan, saved first, lets another delete cut off partway still list them all. A
        lone root needs none. A plan that cannot be saved, as in the read-only target of a linked
        root folder, is logged: the delete goes on without it, and a retry after a later failure
        then lists only the Sessions still saved, so a caller's per-ID cleanup misses the others.
        """
        root_journal = file_journal(self._journal_factory, tree[-1])
        if root_journal is not None and len(tree) > 1:
            try:
                await asyncio.to_thread(write_delete_plan, root_journal.path, tree)
            except OSError as error:
                logger.warning(
                    "local_session_delete_plan_not_saved",
                    session_id=tree[-1],
                    error=str(error),
                )
        for session_id in tree:
            log = self._event_log(session_id)
            if log is not None:
                await log.remove(ignore_symlink_parent=True)
            journal = file_journal(self._journal_factory, session_id)
            if journal is not None:
                await asyncio.to_thread(remove_saved_files, journal.path, session_id)

    async def _dispose_all(
        self, session_ids: list[str], failure: str, *, mode: _CloseMode = "end_with_parent"
    ) -> None:
        """Close these Sessions, children first."""
        errors: list[BaseException] = []
        # Descendants borrow root resources, so close them first.
        for identity in reversed(session_ids):
            try:
                await self._dispose(identity, mode=mode)
            except BaseException as error:
                errors.append(error)
        _raise_cleanup_errors(failure, errors)

    async def _dispose(self, session_id: str, *, mode: _CloseMode = "end") -> bool:
        """Close the Session; ``False`` when it left memory first, which unloaded it as a
        closing manager does, or was forgotten closed."""
        # A parent's Action may dispose this Session: its lines carry this Session's ids only.
        with session_log_ids(session_id):
            residence = self._sessions.find_residency(session_id)
            if residence is None:
                return False
            idle_task = residence.idle_task
            if idle_task is not None:
                idle_task.cancel()
                await asyncio.gather(idle_task, return_exceptions=True)
                # A cancelled task keeps its traceback, and with it the unloaded worker.
                residence.idle_task = None
            async with residence.lock:
                if self._sessions.find_residency(session_id) is not residence:
                    # It left memory while this waited for the lock.
                    return False
                await self._close_residency(residence, mode)
            return True

    async def _close_residency(self, residence: SessionResidency, mode: _CloseMode) -> None:
        """Close what this process holds for the Session; the caller holds ``residence.lock``.

        See ``_CloseMode``. An unload of a Session that no file keeps ends it.
        """
        record = residence.record
        session_id = record.session_id
        if record.closed:
            record.release_files()
            return
        errors: list[BaseException] = []
        unloaded_files = None
        # A Session whose cancel was accepted ends for good, even when the manager closes.
        if (
            mode == "unload"
            and record.files is not None
            and record.root_session_id not in self._cancels
        ):
            unloaded_files, record.files = record.files, None
            record.event_log = None
        execution, residence.worker = residence.worker, None
        unrestored, residence.unrestored_binding = residence.unrestored_binding, None
        for resource in reversed(unrestored.owned_resources if unrestored is not None else ()):
            try:
                await resource.close()
            except BaseException as error:
                errors.append(error)
        try:
            if execution is not None and not execution.closed:
                await execution.dispose()
            elif residence.process_gateway is not None and residence.journal is not None:
                journal = residence.journal
                # Only its process records matter: the Core checkpoint stays unread.
                state = (
                    await load_saved_journal(journal, session_id, without_checkpoint=True)
                    if isinstance(journal, JsonFileSessionJournal)
                    else await journal.load()
                )
                if state is not None:
                    await BackgroundProcessSupervisor(
                        residence.process_gateway, limit=state.process_limit
                    ).dispose(
                        session_id=session_id,
                        records=state.process_records,
                        abandoned_starts=state.abandoned_process_starts,
                    )
        except BaseException as error:
            errors.append(error)
        for resource in reversed(residence.session_resources):
            try:
                await resource.close()
            except BaseException as error:
                errors.append(error)
        residence.session_resources = ()
        residence.journal = None
        try:
            # A Session leaving memory goes on in its files; a closing manager's unload still
            # ends the Session for the clients it is closing.
            await record.terminate(ends=unloaded_files is None or self._close_task is not None)
        finally:
            # Disposal ends this process's write access; another process may reopen.
            record.release_files()
            if unloaded_files is not None:
                unloaded_files.unlock()
        self._log_residency(
            "local_session_unloaded" if unloaded_files is not None else "local_session_disposed",
            record,
        )
        if mode == "end":
            # Disposal cancels a running Turn without a result, so the parent is told.
            self._child_ends.tell(record, "cancelled")
        _raise_cleanup_errors("Local Session disposal failed", errors)

    def _parent_definition(
        self, parent: LocalSessionRecord, request: StartSessionRequest
    ) -> SessionDefinition | None:
        """The parent's definition at the revision its spawn was prepared under, if still held.

        The parent runs the spawn, so it is loaded; its Runtime keeps a revision while an action
        that was prepared under it is pending.
        """
        worker = self._sessions.worker(parent.session_id)
        if worker is None:
            return None
        return worker.agent_definition(request.configuration_revision)

    async def _bind(
        self,
        definition: SessionDefinition,
        workspace: LocalSessionWorkspace | None,
        context: LocalSessionBindingContext,
    ) -> LocalSessionBinding:
        if self._contextual_binding_factory is not None:
            return await self._contextual_binding_factory(definition, workspace, context)
        return await self._binding_factory(definition, workspace)

    async def _open(
        self,
        record: LocalSessionRecord,
        definition: SessionDefinition,
        params: SessionStartParams,
        *,
        conversation: core_protocol.ConversationSeed | None = None,
        seed: ForkCut | None = None,
        retries_unsaved: bool = False,
    ) -> SessionStartResponse:
        # A parent's Action may open this Session: its lines carry this Session's ids only.
        with session_log_ids(record.session_id):
            definition = definition.for_session(record.session_id)
            record.tree_changes = self._tree_changes
            if record.subagent_policy is not None:
                UUID(record.session_id)
                UUID(record.root_session_id)
                if record.parent_session_id is not None:
                    UUID(record.parent_session_id)
            root_residence = self._sessions.find_residency(record.root_session_id)
            binding = await self._bind(
                definition,
                root_residence.workspace if root_residence is not None else None,
                record.binding_context,
            )
            worker: LocalSessionExecution | None = None
            try:
                journal = self._journal_factory(record.session_id)
                if self._event_log_factory is not None:
                    record.event_log = self._event_log_factory(record.session_id)
                if isinstance(journal, JsonFileSessionJournal):
                    record.definition = definition
                    record.files = self._session_files(journal, record.session_id)
                    saved = await record.files.lock(record.session_id)
                    if (
                        (retries_unsaved or record.parent_session_id is not None)
                        and saved is None
                        and (unsaved := await load_saved_journal(journal, record.session_id))
                        is not None
                        and unsaved.parent_session_id == record.parent_session_id
                    ):
                        # An earlier attempt of this start stopped after Core wrote the journal
                        # and before the read model was saved; this one starts from nothing.
                        # A child's ID comes from its parent's spawn, so a journal naming it
                        # under the same parent is such an attempt.
                        await record.files.discard_unsaved_start()
                    # Checked under the lock: a new Session never writes over a saved one's files.
                    if not await self._may_start_over(record, journal):
                        raise LocalSessionProcedureError(
                            f"Session {record.session_id!r} already exists"
                        )
                    record.files.start_over()
                if record.event_log is not None:
                    _, cancellation = await wait_for_owned_task(
                        asyncio.create_task(record.event_log.remove()),
                        failure_note=(
                            f"Removing orphaned event log for local Session "
                            f"{record.session_id!r} failed"
                        ),
                    )
                    if cancellation is not None:
                        raise cancellation
                worker = self._build_execution(
                    record, binding, journal, conversation=conversation, seed=seed
                )
                response = await worker.request(
                    "app_server/session/start",
                    params.model_copy(update={"agent_config": binding.definition.agent_config}),
                    SessionStartResponse,
                )
                await record.save()
            except BaseException as error:
                try:
                    record.discard_unsaved_files()
                except Exception as discard_error:
                    # The start's error is the one raised, and the binding is still cleaned up;
                    # files left only hold a Session that was never saved.
                    logger.warning(
                        "local_session_unsaved_files_not_removed",
                        session_id=record.session_id,
                        error_type=type(discard_error).__name__,
                    )
                await self._cleanup_failed_binding(worker, binding, error)
                raise
            self._admit(record, binding, journal, worker, root=root_residence, reason="created")
            worker.mark_addressable()
            return response

    @staticmethod
    async def _may_start_over(record: LocalSessionRecord, journal: JsonFileSessionJournal) -> bool:
        """Whether a new Session may start on ``journal``: nothing is saved there, or a child's
        earlier attempt of this same start saved it.

        A root never starts over saved files. A child's identity comes from its parent's spawn,
        so files saved for that identity, under that parent and spawn operation, are an earlier
        attempt of this start, which this one completes; anything else, such as a copied folder,
        is another Session's.
        """
        if not await asyncio.to_thread(journal.path.exists):
            return True
        if record.parent_session_id is None:
            return False
        state = await load_saved_journal(journal, record.session_id)
        snapshot = await load_saved_snapshot(journal.path, record.session_id)
        lineage = snapshot.lineage if snapshot is not None else None
        return (
            state is not None
            and state.parent_session_id == record.parent_session_id
            and lineage is not None
            and lineage.parent_session_id == record.parent_session_id
            and lineage.operation_id == record.operation_id
        )

    def _admit(
        self,
        record: LocalSessionRecord,
        binding: LocalSessionBinding,
        journal: SessionJournal | None,
        worker: LocalSessionExecution | None,
        *,
        root: SessionResidency | None,
        reason: Literal["created", "reopened"],
        creation_order: int | None = None,
    ) -> None:
        workspace = root.workspace if root is not None else _root_workspace(binding)
        process_gateway = _binding_process_gateway(binding, workspace)
        # An ended Session has no worker and no journal, so a command cannot reload it.
        # The caller makes the worker addressable, once the Runtime may run.
        residence = SessionResidency(
            record=record,
            definition=binding.definition,
            journal=journal,
            workspace=workspace,
            session_resources=binding.session_resources,
            process_gateway=process_gateway,
            worker=worker,
        )
        residence.released.set()
        residence.unfollowed.set()
        self._sessions.add(residence, creation_order=creation_order)
        self._record_loaded.notify()
        self._tree_changes.notify()
        if worker is not None:
            self._log_residency("local_session_execution_loaded", record, reason=reason)
        self._schedule_idle_release(record, residence, worker)

    def _build_agent_binding(
        self,
        record: LocalSessionRecord,
        definition: SessionDefinition,
        policy: SubagentPolicy | None,
    ) -> AgentRuntimeBinding | None:
        if policy is None:
            return None
        return AgentRuntimeBinding(
            control_plane=self,
            topology=AgentTopology(
                session_id=UUID(record.session_id),
                root_session_id=UUID(record.root_session_id),
                parent_session_id=UUID(record.parent_session_id)
                if record.parent_session_id
                else None,
                agent_path=record.agent_path,
            ),
            policy=policy,
            definition=definition,
            # The Session's own accepted lineage, which its children's requests extend.
            # Unknown ancestry passes none on: the parent check keeps its children unknown.
            lineage=(record.binding_context.lineage or ChildLineage())
            if self._contextual_binding_factory is not None
            else ChildLineage(),
        )

    def _resolve_agents_for_config(
        self,
        record: LocalSessionRecord,
        fallback_definition: SessionDefinition,
        config: AgentHarnessState,
        definition: SessionDefinition | None,
    ) -> tuple[SubagentPolicy | None, AgentRuntimeBinding | None, SessionDefinition | None]:
        if record.subagent_policy is not None or record.parent_session_id is not None:
            return record.subagent_policy, None, definition
        policy = tree_subagent_policy(config, self._subagent_policy)
        if policy is None:
            return None, None, definition
        resolved_definition = (
            definition if definition is not None else fallback_definition.with_agent_config(config)
        )
        return (
            policy,
            self._build_agent_binding(record, resolved_definition, policy),
            resolved_definition,
        )

    def _build_execution(
        self,
        record: LocalSessionRecord,
        binding: LocalSessionBinding,
        journal: SessionJournal,
        *,
        conversation: core_protocol.ConversationSeed | None = None,
        seed: ForkCut | None = None,
    ) -> LocalSessionExecution:
        agents = self._build_agent_binding(record, binding.definition, record.subagent_policy)
        runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler] = (
            binding.runtime_builtin_tools
        )
        if self._session_tools is not None:
            runtime_builtin_tools = {
                **runtime_builtin_tools,
                **self._build_session_tools(record, self._session_tools),
            }
        return LocalSessionExecution(
            completion_provider_factory=(
                binding.completion_provider_factory
                if binding.completion_provider_factory is not None
                else self._completion_provider_factory
            ),
            provider_credentials=binding.provider_credentials,
            registrations=binding.registrations,
            message_files=binding.message_files,
            runtime_builtin_tools=runtime_builtin_tools,
            callback_timeout=self._callback_timeout,
            command_environment=binding.command_environment,
            large_output=binding.large_output,
            bash=binding.bash,
            catalogs=binding.catalogs,
            filesystem=binding.filesystem,
            mcp_host=binding.mcp_host,
            connector_host=binding.connector_host,
            skill_host=binding.skill_host,
            plugin_mount=binding.plugin_mount,
            plugin_catalog=binding.plugin_catalog,
            background_process_handler=binding.background_process_handler,
            sink=self._sink,
            completion_observation_contexts=self._completion_observation_contexts,
            genai_trace_parents=self._genai_trace_parents,
            resources=binding.owned_resources,
            session_id_factory=lambda: record.session_id,
            record=record,
            journal=journal,
            agents=agents,
            resolve_agents=lambda config, definition: self._resolve_agents_for_config(
                record, binding.definition, config, definition
            ),
            intake_limits=self._intake_limits,
            program_policy=self._program_policy,
            wait_policy=self._wait_policy,
            turn_policy=self._turn_policy,
            notification_policy=self._notification_policy,
            process_watcher_policy=self._process_watcher_policy,
            app_tool_call_policy=self._app_tool_call_policy,
            completion_policy=self._completion_policy,
            completion_metadata=binding.completion_metadata,
            conversation=conversation,
            seed=seed,
            on_failure=lambda error: self._child_ends.tell(record, "failed", str(error)),
            drive_when_addressable=True,
            catalogue_fetcher_factory=binding.catalogue_fetcher_factory,
            completion_budget=self._completion_budget(record, binding),
            sandbox=binding.sandbox,
            http_transport_pool=self._http_transport_pool,
        )

    def _build_session_tools(
        self, record: LocalSessionRecord, policy: SessionToolsPolicy
    ) -> dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]:
        """The ``sessions.list`` and ``sessions.read`` handler of one Session of this manager."""
        handler = SessionToolsHandler(
            directory=LocalSessionDirectory(
                self, session_id=record.session_id, root_session_id=record.root_session_id
            ),
            current_session_id=record.session_id,
            policy=policy,
        )
        return {SESSIONS_LIST_TOOL_NAME: handler, SESSIONS_READ_TOOL_NAME: handler}

    def _completion_budget(
        self, record: LocalSessionRecord, binding: LocalSessionBinding
    ) -> CompletionBudget | None:
        """The completion budget this Session's tree shares, None without one."""
        root = record.root_session_id
        if record.parent_session_id is None:
            return self._completion_budgets.setdefault(root, binding.completion_budget)
        return self._completion_budgets.get(root)

    async def _deliver(
        self, session_id: str, command_id: str, command: SessionCommand
    ) -> SessionCommandResult:
        """Admit an agent's command into ``session_id``, reloading it first if needed."""
        async with self._using_execution(session_id, agent_delivery=True) as execution:
            return await execution.send_command(command_id, command)

    async def _reload(
        self, record: LocalSessionRecord, residence: SessionResidency
    ) -> LocalSessionExecution:
        # A parent's Action may reload this Session: its lines carry this Session's ids only.
        with session_log_ids(record.session_id):
            config = record.agent_config
            assert config is not None
            definition = residence.definition.with_agent_config(config)
            journal = residence.journal
            if journal is None:
                raise LocalSessionClosedError("A disposed local Session cannot reload")
            if (binding := residence.unrestored_binding) is not None:
                # Reopened without its Runtime: it restores under the binding of its reopen.
                worker = self._build_execution(record, binding, journal)
                try:
                    await worker.restore(start_actions=True)
                except BaseException as error:
                    # The failed worker closed what the binding owned: a retry binds again.
                    residence.unrestored_binding = None
                    try:
                        await worker.close()
                    except BaseException as cleanup_error:
                        error.add_note(f"Local execution cleanup also failed: {cleanup_error!r}")
                    raise
                residence.unrestored_binding = None
            else:
                binding, worker = await self._restore_worker(
                    record, definition, residence.workspace, journal, reloading=True
                )
            residence.definition = binding.definition
            residence.process_gateway = _binding_process_gateway(binding, residence.workspace)
            residence.worker = worker
            worker.mark_addressable()
            self._log_residency("local_session_execution_loaded", record, reason="command")
            self._schedule_idle_release(record, residence, worker)
            return worker

    async def _restore_worker(
        self,
        record: LocalSessionRecord,
        definition: SessionDefinition,
        workspace: LocalSessionWorkspace | None,
        journal: SessionJournal,
        *,
        reloading: bool = False,
        start_actions: bool = True,
    ) -> tuple[LocalSessionBinding, LocalSessionExecution]:
        """Bind the Session in this process and restore its Runtime from ``journal``.

        A reload borrows the Session's resources, so its binding must open none.
        """
        binding = await self._bind(definition, workspace, record.binding_context)
        worker: LocalSessionExecution | None = None
        try:
            if not reloading:
                # The Runtime restores under the definition the binding built in this process,
                # with the sandbox that this process opened.
                record.agent_config = binding.definition.agent_config
            worker = self._build_execution(record, binding, journal)
            if reloading and binding.session_resources:
                raise ValueError("Reload must borrow existing logical Session resources")
            await worker.restore(start_actions=start_actions)
        except BaseException as error:
            await self._cleanup_failed_binding(worker, binding, error)
            raise
        return binding, worker

    @staticmethod
    async def _cleanup_failed_binding(
        worker: LocalSessionExecution | None, binding: LocalSessionBinding, error: BaseException
    ) -> None:
        resources = binding.session_resources
        if worker is not None:
            try:
                with session_log_ids(worker.record.session_id):
                    await worker.close()
            except BaseException as cleanup_error:
                error.add_note(f"Local execution cleanup also failed: {cleanup_error!r}")
        else:
            resources = (*resources, *binding.owned_resources)
        for resource in reversed(resources):
            try:
                await resource.close()
            except BaseException as cleanup_error:
                error.add_note(f"Local resource cleanup also failed: {cleanup_error!r}")

    def _schedule_idle_release(
        self,
        record: LocalSessionRecord,
        residence: SessionResidency,
        worker: LocalSessionExecution | None,
    ) -> None:
        """Replace the Session's idle wait: one per residency, so none outlives a reload."""
        delay = self._residency_policy.idle_timeout_seconds
        if residence.idle_task is not None:
            residence.idle_task.cancel()
            residence.idle_task = None
        if delay is None or (
            worker is None
            and not self._may_leave_memory(record)
            and not self._may_demote_child(record)
        ):
            return
        residence.idle_task = asyncio.create_task(
            self._release_when_idle(record, residence, worker, delay),
            name=f"local-session-idle:{record.session_id}",
        )

    async def _release_when_idle(
        self,
        record: LocalSessionRecord,
        residence: SessionResidency,
        worker: LocalSessionExecution | None,
        delay: float,
    ) -> None:
        """Unload the execution once safely idle, then let a saved Session leave memory.

        An ended Session has no execution; it only leaves memory.
        """
        with session_log_ids(record.session_id):
            try:
                if worker is not None and not await self._unload_when_idle(
                    record, residence, worker, delay
                ):
                    return
                if self._may_leave_memory(record):
                    await self._leave_memory_when_unwatched(record, residence, delay)
                elif self._may_demote_child(record):
                    await self._demote_child_when_unwatched(record, residence, delay)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                # Unloading only frees memory, so its failure must not fail the Session.
                logger.exception(
                    "local_session_residency_failed",
                    session_id=record.session_id,
                    error_type=type(error).__name__,
                )

    async def _unload_when_idle(
        self,
        record: LocalSessionRecord,
        residence: SessionResidency,
        worker: LocalSessionExecution,
        delay: float,
    ) -> bool:
        """Close the execution once it stays safely idle for ``delay``; ``False`` on close."""
        holds = 0
        while self._close_task is None:
            await worker.wait_until_safely_idle()
            await residence.released.wait()
            await asyncio.sleep(delay)
            async with residence.lock:
                if residence.users or not worker.safely_idle:
                    holds = 0
                    continue
                if worker.sandbox_checkpointing:
                    # Closing would cancel the idle checkpoint, so the Session stays for another
                    # delay; a watcher that missed the change that made it idle takes it up now.
                    worker.wake_sandbox_watcher()
                    holds += 1
                    self._log_residency(
                        "local_session_unload_held",
                        record,
                        reason="sandbox_checkpoint",
                        holds=holds,
                    )
                    continue
                try:
                    await worker.close()
                finally:
                    # A closed worker reloads from the journal on the next command.
                    if worker.closed:
                        residence.worker = None
                self._log_residency("local_session_execution_unloaded", record, reason="idle")
                return True
        return False

    def _may_leave_memory(self, record: LocalSessionRecord) -> bool:
        """Whether this Session can leave memory once unfollowed: a saved root without an
        accepted cancel, whose subagents have ended or are saved too. A later request reopens
        the tree from its files, its subagents with it. A subagent kept unloaded on disk is
        saved and holds no lock: it leaves with its root, and the root's reopen indexes it
        again."""
        return (
            self._storage.serves_saved_sessions
            and record.parent_session_id is None
            and record.files is not None
            and record.session_id not in self._cancels
            and all(
                other.closed or other.files is not None
                for other in self._sessions.tree(record.session_id)
                if other is not record
            )
        )

    async def _leave_memory_when_unwatched(
        self, record: LocalSessionRecord, residence: SessionResidency, delay: float
    ) -> None:
        """Drop an unloaded saved root and its tree from memory and free their locks, once no
        client follows them and each subagent's execution is unloaded too.

        Their files keep them: the next request reopens the tree, and reads meanwhile use their
        files. A subagent unloads after its own idle delay, so a tree whose subagent still runs
        or is followed, or whose parent is still being told that a subagent ended, is checked
        again after another delay.
        """
        session_id = record.session_id
        while self._close_task is None:
            await residence.unfollowed.wait()
            await asyncio.sleep(delay)
            # Not the manager lock: a reload of this Session holds its lock until done, and
            # starts of other Sessions must not wait for it. The tree lock orders this with a
            # manager close, which takes every tree lock, and keeps a child from starting.
            async with (
                self._sessions.tree_lock(session_id),
                residence.lock,
                AsyncExitStack() as held_children,
            ):
                if (
                    self._close_task is not None
                    or residence.worker is not None
                    or residence.users
                    or residence.followers
                    or not self._may_leave_memory(record)
                ):
                    continue
                children = [
                    self._sessions.residency(child.session_id)
                    for child in self._sessions.tree(session_id)
                    if child is not record
                ]
                # A command for a subagent takes only its own residency lock, as in a move.
                for child in children:
                    await held_children.enter_async_context(child.lock)
                if any(
                    child.worker is not None or child.users or child.followers for child in children
                ):
                    continue
                # A parent not told yet of a child's end would wait on that child after a
                # reopen: the notice is sent once, so the tree stays until it is delivered.
                if self._child_ends.telling(
                    {session_id, *(child.record.session_id for child in children)}
                ):
                    continue
                # This task ends here; the disposal must not wait for it.
                residence.idle_task = None
                errors: list[BaseException] = []
                try:
                    # Children borrow the root's workspace, so they close first.
                    for held in (*reversed(children), residence):
                        try:
                            await self._close_residency(held, "unload")
                        except BaseException as error:
                            errors.append(error)
                finally:
                    # The locks are free even when a resource failed to close: the next request
                    # reopens the tree from its files, as after a failed reopen.
                    self._forget([session_id, *(child.record.session_id for child in children)])
                _raise_cleanup_errors("Local Session Tree unload failed", errors)
            self._log_residency("local_session_left_memory", record, reason="idle")
            return

    def _may_demote_child(self, record: LocalSessionRecord) -> bool:
        """Whether this saved child can demote to an unloaded summary once unfollowed."""
        return (
            self._storage.serves_saved_sessions
            and record.parent_session_id is not None
            and record.files is not None
            and record.child_admitted
            and record.name is not None
            and record.state is not None
            and not record.closed
            and record.failure is None
            and record.root_session_id not in self._cancels
            and record.root_session_id not in self._deletes
        )

    async def _demote_child_when_unwatched(
        self, record: LocalSessionRecord, residence: SessionResidency, delay: float
    ) -> None:
        """Demote an idle saved child to an unloaded summary while its root stays held."""
        session_id, root_id = record.session_id, record.root_session_id
        while self._close_task is None:
            await residence.unfollowed.wait()
            await asyncio.sleep(delay)
            if (tree_lock := self._sessions.find_tree_lock(root_id)) is None:
                return
            async with tree_lock, residence.lock:
                if (
                    self._sessions.find_residency(session_id) is not residence
                    or residence.worker is not None
                    or record.failure is not None
                    or record.closed
                ):
                    return
                parent_id, state = record.parent_session_id, record.state
                # No resident child has an unloaded parent, so direct resident children suffice.
                if (
                    self._close_task is not None
                    or residence.users
                    or residence.followers
                    or parent_id is None
                    or state is None
                    or not self._may_demote_child(record)
                    or any(
                        other.parent_session_id == session_id
                        for other in self._sessions.tree(root_id)
                    )
                    or self._child_ends.telling({session_id, parent_id})
                ):
                    continue
                summary = state.session.model_copy(deep=True)
                residence.idle_task = None
                try:
                    await self._close_residency(residence, "unload")
                finally:
                    self._sessions.demote_to_unloaded_child(record, summary)
                    self._tree_changes.notify()
            self._log_residency("local_session_left_memory", record, reason="idle")
            return

    @staticmethod
    def _log_residency(
        event: str,
        record: LocalSessionRecord,
        *,
        reason: Literal["created", "reopened", "command", "idle", "sandbox_checkpoint"]
        | None = None,
        holds: int | None = None,
    ) -> None:
        """``holds`` counts the unload delays in a row an idle Session was held loaded."""
        held = {} if holds is None else {"holds": holds}
        log = (
            logger.warning
            if holds is not None and holds >= _UNLOAD_HOLDS_BEFORE_WARNING
            else logger.info
        )
        with session_log_ids(record.session_id):
            log(
                event,
                session_id=record.session_id,
                root_session_id=record.root_session_id,
                parent_session_id=record.parent_session_id,
                reason=reason,
                **held,
            )

    def _forget(self, session_ids: list[str]) -> None:
        """Let these Sessions go from this manager: they are unknown here afterwards."""
        for session_id in session_ids:
            self._reopen_moves.pop(session_id, None)
            self._ended_roots.pop(session_id, None)
        self._sessions.forget(session_ids)
        for session_id in session_ids:
            self._child_ends.forget(session_id)
        self._tree_changes.notify()

    def _require_record(self, session_id: str) -> LocalSessionRecord:
        return require_record(self._sessions.records, session_id)

    def _require_root(self, session_id: str) -> LocalSessionRecord:
        record = self._require_record(session_id)
        if record.parent_session_id is not None:
            raise LocalSessionProcedureError("This procedure requires a root Session")
        return record

    def _ensure_open(self) -> None:
        if self._close_task is not None:
            raise LocalSessionClosedError("The local Session manager is closed")


@dataclass(frozen=True)
class _LocalForkReceipts:
    """A fork source's receipts on this host, kept and saved with its record."""

    record: LocalSessionRecord

    def receipt(self, key: str) -> ForkReceipt | None:
        return self.record.receipts.forks.get(key)

    async def keep_receipt(
        self, key: str, receipt: ForkReceipt, *, saved_later: bool = False
    ) -> None:
        await _keep_fork_receipt(self.record, key, receipt, saved_later=saved_later)


@dataclass(frozen=True)
class _LocalForkSource(_LocalForkReceipts):
    """A fork's running source on this host."""

    execution: LocalSessionExecution

    @property
    def parent_session_id(self) -> str | None:
        return self.record.parent_session_id

    def agent_config(self) -> AgentHarnessState:
        return _require_agent_config(self.record)

    def session_inputs(self) -> dict[str, JsonValue]:
        if self.record.start_params is None:
            raise LocalSessionProcedureError("The source Session has not started")
        return self.record.start_params.session_inputs

    async def cut(self, after_turn_id: str | None) -> ForkCut:
        return await self.execution.cut_for_fork(after_turn_id)


@dataclass(frozen=True)
class _LocalForkPorts:
    """`ForkPorts` of this host: the source held or run under its residency lock, receipts
    saved with its record, and the fork created as a root Session of this manager."""

    manager: "LocalSessionManager"
    source_id: str
    backend: str = "local"

    @property
    def move(self) -> Callable[[str, str], Awaitable[str | None]] | None:
        return _moved_workdir if self.manager._binds_workdir else None

    @asynccontextmanager
    async def reading_source(self) -> AsyncIterator[_LocalForkReceipts]:
        # Held, so the record stays in memory until a promoted receipt is saved.
        async with self.manager._holding(self.source_id) as (record, _residence):
            yield _LocalForkReceipts(record)

    @asynccontextmanager
    async def running_source(self) -> AsyncIterator[_LocalForkSource]:
        async with self.manager._using_execution(self.source_id) as execution:
            yield _LocalForkSource(execution.record, execution=execution)

    async def fork_exists(self, session_id: str) -> bool:
        return await self.manager._exists(session_id)

    async def read_fork(self, session_id: str) -> SessionForkResponse:
        return await self.manager._fork_response(session_id)

    async def start_fork(self, start: ForkStart) -> SessionForkResponse:
        return await self.manager._start_fork(self.source_id, start)

    def new_session_id(self) -> str:
        factory = self.manager._fork_session_id_factory
        if factory is None:
            return _new_session_id()
        fork_id = factory(self.source_id)
        # Checked before the key's receipt keeps it: a start reads an empty ID as "mint one",
        # a Session with subagents reads its ID as a UUID, and its journal's folder is named
        # after it, so a fork under any other ID would fail again on each repeat of its key.
        if not _is_canonical_uuid(fork_id):
            raise ValueError(
                f"fork_session_id_factory returned {fork_id!r}, which is not a UUID in canonical "
                "form (lowercase, with hyphens)"
            )
        return fork_id


def _new_session_id() -> str:
    """A new Session ID: a UUIDv7, so IDs sort by creation time."""
    return str(uuid7(time.time_ns() // 1_000_000, secrets.randbits(74)))


def _is_canonical_uuid(value: object) -> bool:
    """Whether ``value`` is a string that writes a UUID as ``str(UUID(...))`` writes it."""
    if not isinstance(value, str):
        return False
    try:
        return str(UUID(value)) == value
    except ValueError:
        return False


def _command_failure_may_pass(error: Exception) -> bool:
    """Whether sending an agent's command again may succeed where ``error`` failed.

    A refusal passes only when it says so, or when the recipient could not reload, which a later
    command tries again. A closed Session or manager stays closed, and a refused command is
    refused again. Any other failure, such as a journal write that did not save, has no answer
    from the recipient's Runtime yet.
    """
    if isinstance(error, _FINAL_COMMAND_FAILURES):
        return False
    if isinstance(error, SessionControlPlaneError):
        return error.session_loss is None and (
            error.retryable or error.code == SESSION_RELOAD_FAILED
        )
    return True


def _log_command_failure(
    event: str,
    request: SendSessionCommandRequest,
    error: Exception,
    attempts: int,
    *,
    retry_in_seconds: float | None = None,
) -> None:
    with contextlib.suppress(Exception):  # Diagnostics cannot change the send's outcome.
        logger.warning(
            event,
            request_type=request.type,
            sender_session_id=str(request.sender_session_id),
            recipient_session_id=None
            if isinstance(request, AgentMessageRouting)
            else str(request.recipient_session_id),
            recipient_agent_path=request.recipient_agent_path
            if isinstance(request, AgentMessageRouting)
            else None,
            source_turn_id=request.source_turn_id
            if isinstance(request, AgentResultRouting)
            else None,
            turn_id=str(request.turn_id) if isinstance(request, AgentTaskRouting) else None,
            command_type=request.command.type if isinstance(request, SendCommandRequest) else None,
            operation_id=str(request.command_id),
            attempts=attempts,
            retry_in_seconds=retry_in_seconds,
            code=error.code if isinstance(error, SessionControlPlaneError) else None,
            error_type=type(error).__name__,
            error=str(error),
        )


def _unavailable_session_error(session_id: str) -> SessionControlPlaneError:
    """The refusal of a command for a Session that ended or failed."""
    return SessionControlPlaneError(
        "subagent_unavailable",
        "The local Session is closed or failed",
        session_loss=SessionLoss(session_id=UUID(session_id), reason="execution_not_running"),
    )


def _moved_note(previous: str | None, workdir: str | None) -> str:
    """The note the CLI gives the model after its Session moved to ``workdir``."""
    if previous is None:
        return (
            f"The working directory is now {workdir}. Paths earlier "
            "in this conversation may refer to a previous directory."
        )
    return (
        f"The working directory changed from {previous} to {workdir}. Paths earlier "
        "in this conversation refer to the previous directory."
    )


def _holds_folder_resources(
    residence: SessionResidency, worker: LocalSessionExecution, binding: LocalSessionBinding
) -> bool:
    """Whether the old or the new binding of a root holds resources of its own, which a move
    during a Turn cannot hand over between two steps."""
    return bool(
        residence.session_resources
        or worker.holds_own_resources
        or binding.session_resources
        or binding.owned_resources
        or binding.sandbox is not None
    )


def _moved_tools(workspace: LocalSessionWorkspace) -> MovedTools:
    """The built-in tools, file system and process gateway a root that moves during a Turn
    takes from its new ``workspace``; its process tools stay with the process handler it runs,
    which starts processes through that gateway from then on."""
    return (workspace.runtime_builtin_tools, workspace.filesystem, workspace.process_gateway)


def _binding_process_gateway(
    binding: LocalSessionBinding, workspace: LocalSessionWorkspace
) -> BackgroundProcessGateway | None:
    handler = binding.background_process_handler
    return handler.gateway if handler is not None else workspace.process_gateway


def _root_workspace(binding: LocalSessionBinding) -> LocalSessionWorkspace:
    """The workspace a root's ``binding`` shares with its tree."""
    process = binding.background_process_handler
    return LocalSessionWorkspace(
        definition=binding.definition,
        registrations=binding.registrations,
        runtime_builtin_tools={
            name: handler
            for name, handler in binding.runtime_builtin_tools.items()
            if name not in BUILTIN_PROCESS_TOOLS
        },
        command_environment=binding.command_environment,
        large_output=binding.large_output,
        bash=binding.bash,
        catalogs=binding.catalogs,
        filesystem=binding.filesystem,
        process_gateway=process.gateway if process is not None else None,
        process_limit=process.limit if process is not None else DEFAULT_BACKGROUND_PROCESS_LIMIT,
    )


async def _keep_fork_receipt(
    source: LocalSessionRecord, key: str, receipt: ForkReceipt, *, saved_later: bool = False
) -> None:
    """Record and save how far the fork ``key`` names got.

    A reservation that cannot be saved is undone and raises, so no fork is created without
    it. A later step that cannot be saved stays in memory and is saved with the source's next
    save: until then a repeat after a restart reads the reservation, and finds the fork, or
    starts it again.
    """
    kept = dict(source.receipts.forks)
    source.receipts.keep_fork(key, receipt)
    try:
        await source.save()
    except Exception:
        if not saved_later:
            source.receipts.forks = kept
            raise
        logger.warning(
            "local_session_fork_receipt_not_saved",
            session_id=source.session_id,
            fork_session_id=receipt.session_id,
            step=receipt.step,
            exc_info=True,
        )


def _config_rejection(error: ForkConfigRejectedError) -> LocalSessionConfigRejectedError:
    return LocalSessionConfigRejectedError(str(error), code=error.code, fields=error.fields)


def _require_agent_config(record: LocalSessionRecord) -> AgentHarnessState:
    if record.agent_config is None:
        raise LocalSessionProcedureError("The source Session has no configuration yet")
    return record.agent_config


def _expect[ResultT: SessionModel](
    method: str, result: SessionModel, result_type: type[ResultT]
) -> ResultT:
    if not isinstance(result, result_type):
        raise TypeError(f"Procedure {method!r} expected {result_type.__name__}")
    return result


def _raise_cleanup_errors(failure: str, errors: list[BaseException]) -> None:
    """Raise what a cleanup that went on past its errors met; a cancellation stays one.

    A cancelled cleanup (an event loop shutting down cancels every task) still closes what it
    can, then ends cancelled, so that nothing reports the cancellation as a failure.
    """
    if not errors:
        return
    cancellation = next(
        (error for error in errors if isinstance(error, asyncio.CancelledError)), None
    )
    if cancellation is None:
        raise BaseExceptionGroup(failure, errors)
    for error in errors:
        if error is not cancellation:
            cancellation.add_note(f"{failure}: {error!r}")
    raise cancellation


async def _wait_until_turn_changes(record: LocalSessionRecord, turn_id: str | None) -> None:
    """Return once this Session runs no Turn or another one, or has ended."""
    async with record.condition:
        await record.condition.wait_for(
            lambda: (
                not _runs_turn(record)
                or record.state is None
                or record.state.active_turn_id != turn_id
            )
        )


async def _first_of(waits: list[Awaitable[object]]) -> None:
    """Return once one of ``waits`` is done, and stop the others."""
    tasks = [asyncio.ensure_future(wait) for wait in waits]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def _keeping_folder(params: ConfigWriteParams, workdir: str) -> ConfigWriteParams:
    """``params`` naming the Session's folder as the Session does, for a plain write."""
    config = params.config.model_copy(update={"workdir": workdir})
    return params.model_copy(update={"config": config})


async def _moved_workdir(current: str | None, written: str) -> str | None:
    """The folder a write of ``written`` moves a Session in ``current`` to, or None when it
    names ``current``, under any path. Raises ``LocalSessionConfigRejectedError``
    (``invalid_workdir``) for a path that is not absolute or not a directory."""
    # Compared and saved without `.` or `..` parts, so `/repo/.` names the folder `/repo` does.
    workdir = os.path.normpath(written)
    if not Path(workdir).is_absolute():
        raise LocalSessionConfigRejectedError(
            f"Not an absolute path to a directory: {written}",
            code="invalid_workdir",
            fields=("workdir",),
        )
    if current is not None and await _same_folder(current, workdir):
        return None
    if not await asyncio.to_thread(Path(workdir).is_dir):
        raise LocalSessionConfigRejectedError(
            f"Not an absolute path to a directory: {written}",
            code="invalid_workdir",
            fields=("workdir",),
        )
    return workdir


async def _same_folder(first: str, second: str) -> bool:
    """Whether two paths name one folder, also through a symbolic link, such as `/var` and
    `/private/var` on macOS."""
    first_real, second_real = await asyncio.gather(
        asyncio.to_thread(os.path.realpath, first), asyncio.to_thread(os.path.realpath, second)
    )
    return first_real == second_real


async def _history_moves(record: LocalSessionRecord) -> list[_Move]:
    """The moves ``record``'s saved history holds, oldest first; the entries a reopen left on
    disk are scanned in a worker thread."""
    return await record.read_history(_moves_in)


def _moves_in(state: SessionState, cold: ColdHistory | None) -> list[_Move]:
    history = state.history
    # A relocation checkpoint names its kind in its saved JSON: only those are read back.
    cold_items = cold.matching(b'"checkpointKind":"relocation"') if cold is not None else []
    resident = history.items if history is not None else []
    moves: list[_Move] = []
    entries = sorted(
        (
            entry
            for entry in (*cold_items, *resident)
            if isinstance(entry, CheckpointHistoryEntry) and entry.checkpoint_kind == "relocation"
        ),
        key=lambda entry: entry.index,
    )
    for entry in entries:
        details = entry.details if isinstance(entry.details, dict) else {}
        previous, workdir = details.get("previousWorkdir"), details.get("workdir")
        moves.append(
            (
                entry.created_at,
                previous if isinstance(previous, str) else None,
                workdir if isinstance(workdir, str) else None,
            )
        )
    return moves


def _followed_workdir(workdir: str | None, started_at: int, moves: Sequence[_Move]) -> str | None:
    """The folder a child started at ``started_at`` in ``workdir`` has after its root's
    ``moves``: each move after its start, from the folder the child is in, takes it along.

    Folders compare as the strings a move saved: a child's folder is a copy of its root's.
    """
    for moved_at, previous, moved_to in moves:
        if (moved_at is None or moved_at > started_at) and workdir == previous:
            workdir = moved_to
    return workdir


async def _move_child_records(
    children: list[SessionResidency], previous_workdir: str | None, workdir: str | None
) -> None:
    """Save, in its new folder, each child that worked in its root's previous folder.

    Every such child moves in memory; failed saves raise together once all were tried, so
    the root's read model is not saved after them, and a reopen moves those children.
    """
    errors: list[Exception] = []
    for child in children:
        config = child.record.agent_config
        if config is None or config.workdir != previous_workdir:
            continue
        child.record.agent_config = config.model_copy(update={"workdir": workdir})
        try:
            await child.record.save()
        except Exception as error:
            errors.append(error)
    if errors:
        raise ExceptionGroup("Saving a moved child Session failed", errors)


async def _save_committed_config(record: LocalSessionRecord) -> None:
    """Save the configuration a reopen took from the journal, so the saved files name it too."""
    try:
        await record.save()
    except OSError as error:
        # The journal still holds it, so the next reopen takes it again.
        logger.warning(
            "local_session_committed_config_not_saved",
            session_id=record.session_id,
            error_type=type(error).__name__,
        )


def _saved_its_end(info: InspectedUnloadedChild) -> bool:
    """Whether the files of ``info``'s child and of each of its descendants say it ended."""
    return (
        info.session is not None
        and info.session.status == "terminated"
        and all(_saved_its_end(descendant) for descendant in info.descendants)
    )


def _runs_turn(record: LocalSessionRecord) -> bool:
    # A closed or failed worker can no longer run its Turn, so it frees its slot.
    return (
        not record.closed
        and record.failure is None
        and record.state is not None
        and record.state.active_turn_id is not None
    )


__all__ = [
    "CallingSession",
    "CompletionMetadata",
    "LocalSessionBinding",
    "LocalSessionBindingFactory",
    "LocalSessionManager",
    "LocalSessionWorkspace",
]
