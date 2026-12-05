"""Compose process-local Agents SDK resources around Harness SessionTransport."""

import asyncio
import atexit
import concurrent.futures.thread  # noqa: F401  # registers the thread pools' exit hook first
import inspect
import os
import signal
import threading
import weakref
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable, Iterator, Mapping, Sequence
from contextlib import asynccontextmanager, contextmanager, nullcontext
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

from pydantic import JsonValue

from mistralai.client import Mistral
from mistralai.vibe.harness.app_server.session import (
    CallbacksTreeParams,
    CallbacksTreeResponse,
    ClientTransportStreamItem,
    ContentBlock,
    ContextMessage,
    EmbeddedResourceContentBlock,
    EventsReadParams,
    HistoryImportEntry,
    InitialTurn,
    InstructionsDeleteParams,
    InstructionsDeleteResponse,
    InstructionsUpsertParams,
    InstructionsUpsertResponse,
    MaterializedSkillDefinition,
    SessionClient,
    SessionModel,
    SessionReadParams,
    SessionReadResponse,
    SessionStartParams,
    SessionStartResponse,
    SessionTerminatedError,
    TurnSteerParams,
    TurnSteerResponse,
)
from mistralai.vibe.harness.app_server.session.file_embedding import FileEmbedder
from mistralai.vibe.harness.app_server.session.file_upload import FileUploader
from mistralai.vibe.harness.app_server.session.local import (
    LocalManagerAttachment,
    LocalSessionClosedError,
    LocalSessionResource,
)
from mistralai.vibe.harness.app_server.session.local_event_log import JsonlSessionEventLog
from mistralai.vibe.harness.app_server.session.local_manager import (
    LocalSessionBinding,
    LocalSessionManager,
    LocalSessionWorkspace,
)
from mistralai.vibe.harness.app_server.session.local_record import (
    LocalSessionBindingContext,
    LocalSessionEventCursorError,
    LocalSessionPageCursorError,
    LocalSessionProcedureError,
    LocalSessionRecord,
)
from mistralai.vibe.harness.app_server.session.models.state import ListPageRequest
from mistralai.vibe.harness.app_server.session.procedures.session import SubagentSession, SubagentsListParams
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.agents.control_plane import SessionControlPlaneError
from mistralai.vibe.harness.runtime.agents.policy import SubagentPolicy, tree_subagent_policy
from mistralai.vibe.harness.runtime.capabilities import CallableRegistration, CapabilityRegistrationRegistry
from mistralai.vibe.harness.runtime.capabilities.skills import SkillHost
from mistralai.vibe.harness.runtime.completion import CompletionConfig, CompletionProvider
from mistralai.vibe.harness.runtime.completion.config import build_completion_provider
from mistralai.vibe.harness.runtime.completion.route_catalogue import CatalogueFetcherFactory, no_completion_catalogue
from mistralai.vibe.harness.runtime.configuration import (
    agent_bash_max_timeout,
    build_capability_configuration_from_agent_config,
)
from mistralai.vibe.harness.runtime.hosts.local.journal import JsonFileSessionJournal, in_memory_journal
from mistralai.vibe.harness.runtime.hosts.local.residency import (
    DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY,
    LocalSessionResidencyPolicy,
)
from mistralai.vibe.harness.runtime.hosts.mcp_http import McpHttpCapabilityHost
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.sandbox import (
    InProcessRetry,
    InProcessSandboxExecution,
    SandboxCheckpoints,
    SandboxProvisioningError,
    SandboxResource,
)
from mistralai.vibe.harness.runtime.session.definition import SessionDefinition
from mistralai.vibe.harness.runtime.session.intake import DEFAULT_SESSION_INTAKE_LIMITS, SessionIntakeLimits
from mistralai.vibe.harness.runtime.session.model_wait import DEFAULT_MODEL_WAIT_POLICY, ModelWaitPolicy
from mistralai.vibe.harness.runtime.session.programs import DEFAULT_PROGRAM_EXECUTION_POLICY, ProgramExecutionPolicy
from mistralai.vibe.harness.runtime.session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from mistralai.vibe.harness.runtime.tools.handler import BuiltinToolHandler
from mistralai.vibe.harness.runtime.tools.processes import (
    BUILTIN_PROCESS_TOOLS,
    BackgroundProcessToolHandler,
    build_background_process_tool_handlers,
)
from mistralai.vibe_agents.sdk.app import config as app_config
from mistralai.vibe_agents.sdk.app import preflight
from mistralai.vibe_agents.sdk.assembly import assemble, capabilities, connectors, sandbox_skills
from mistralai.vibe_agents.sdk.assembly import sandbox as sandbox_assembly
from mistralai.vibe_agents.sdk.assembly import session_inputs as session_input_assembly
from mistralai.vibe_agents.sdk.assembly.local_mistral import local_mistral_client
from mistralai.vibe_agents.sdk.assembly.stateful import StateMap
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring import errors as sdk_errors
from mistralai.vibe_agents.sdk.authoring.channels.errors import ChannelError
from mistralai.vibe_agents.sdk.authoring.channels.inbound import freeze_registry
from mistralai.vibe_agents.sdk.authoring.channels.session_inbounds import SessionInboundSender, session_inbound_sender
from mistralai.vibe_agents.sdk.authoring.errors import (
    AgentsError,
    SdkError,
    SessionConfigMismatchError,
    SessionInUseError,
    SessionNotFoundError,
    invalid_cursor,
    invalid_page_cursor,
    public_errors,
    public_iter_errors,
)
from mistralai.vibe_agents.sdk.sandbox.refusal import sandbox_create_refusal
from mistralai.vibe_agents.session_workflow.agent_settings import MAX_PROGRAM_TIMEOUT_SECONDS
from mistralai.vibe_agents.session_workflow.session_inbounds import StoredSessionInbound

from . import completion_attribution, strict_sources, telemetry
from .client_tools import NO_CLIENT_TOOLS, ClientToolRegistry, ClientToolSessionClient
from .local_session_inbounds import LocalSessionInbounds, LocalSessionInboundSender
from .local_tracing import local_genai_tracing
from .procedures import LOCAL_PROCEDURES, AllowlistedSessionTransport
from .session_file_manager import LocalSessionFileManager
from .session_file_stager import SessionFileStager
from .session_files import DEFAULT_SESSION_FILE_POLICY, SessionFilePolicy
from .session_journal import SessionJournals, harness_journals

logger = get_logger(__name__)


def _completion_provider_factory(
    provider: CompletionProvider | None,
) -> Callable[[CompletionConfig], CompletionProvider]:
    """Build each Session's provider from its config, unless one provider answers every Session."""
    if provider is None:
        return build_completion_provider
    return lambda _config: provider


def _catalogue_fetcher_factory(model_overridden: bool) -> CatalogueFetcherFactory | None:
    """``no_completion_catalogue`` when ``agent.override(model=)`` gave the model, else ``None``.

    The overriding model (a ``ScriptedModel`` in a test) is not the one the catalogue describes,
    and a test runs offline. ``None`` keeps the Harness default, which asks the catalogue of the
    agent's model provider.
    """
    return no_completion_catalogue if model_overridden else None


def _validated_session_inputs(
    assembly: assemble.AgentAssembly,
    session_inputs: Mapping[str, contracts.SessionInput] | None,
) -> dict[str, JsonValue]:
    serialized_session_inputs = session_input_assembly.with_omitted_optional_inputs(
        assembly.session_input_classes,
        session_input_assembly.serialize_session_inputs(
            session_inputs,
            declared_classes=assembly.session_input_classes,
        ),
    )
    # Checked before the Sandbox is provisioned: a Session missing a declared
    # input can never run, so it must fail without side effects.
    try:
        session_input_assembly.bind_session_inputs(
            assembly.config, assembly.sandbox, serialized_session_inputs, sandbox_is_live=False
        )
    except ValueError as error:
        raise SdkError(str(error)) from error
    return serialized_session_inputs


class _LocalSessionInUseError(SessionInUseError, SessionControlPlaneError):
    """``SessionInUseError`` that keeps the Harness error's ``code`` for callers that read it."""

    def __init__(self, session_id: str, error: SessionControlPlaneError) -> None:
        SessionControlPlaneError.__init__(
            self, error.code, str(error), retryable=error.retryable, settled=error.settled
        )
        self.session_id = session_id


class _LocalSessionConfigMismatchError(SessionConfigMismatchError, SessionControlPlaneError):
    """``SessionConfigMismatchError`` that keeps the Harness error's ``code`` for callers that read it."""

    def __init__(self, session_id: str, error: SessionControlPlaneError) -> None:
        SessionControlPlaneError.__init__(
            self, error.code, str(error), retryable=error.retryable, settled=error.settled
        )
        self.session_id = session_id


def _reopen_error(session_id: str, error: SessionControlPlaneError) -> Exception:
    """The SDK error for a reopen that the Harness refused, or the Harness error itself."""
    if error.code == "session_in_use":
        return _LocalSessionInUseError(session_id, error)
    if error.code == "session_config_mismatch":
        return _LocalSessionConfigMismatchError(session_id, error)
    if error.code == "session_unreadable":
        return SdkError(str(error))
    ended = _ended_by_block_exit(session_id) if error.code == "session_not_found" else None
    if ended is not None and ended.saved_root == session_id:
        # A saved root that the Harness refuses to reopen, such as one whose read model is missing, keeps the
        # Harness error: telling the caller to reopen it would fail again.
        return error
    # Only a root reopens: the Harness keeps no read model for a subagent's journal.
    return _not_found(error, session_id)


@dataclass(frozen=True, slots=True)
class _RootShare:
    """What a root lends the children that run in its sandbox."""

    hook_sandbox: contracts.HookSandbox
    skill_host: SkillHost | None
    sandbox: SandboxResource
    skill_files: sandbox_skills.SandboxSkillFiles | None
    completion_provider_factory: Callable[[CompletionConfig], CompletionProvider] | None = None
    files: LocalSessionFileManager | None = None
    # The connectors whose credentials the root's effective Git bindings use.
    credential_connector_names: tuple[str, ...] = ()
    agent_description: str | None = None
    # Why the tree's Sessions take no change to their own inbounds, such as an agent that acts as its user.
    session_inbounds_refused: ChannelError | None = None


@dataclass(frozen=True, slots=True)
class _RootStart:
    """What a root brings to its own binding while it starts."""

    assembly: assemble.AgentAssembly
    telemetry: telemetry.LocalSessionTelemetry
    skill_files: sandbox_skills.SandboxSkillFiles | None
    completion_provider_factory: Callable[[CompletionConfig], CompletionProvider] | None


class _RootShareRelease:
    def __init__(self, roots: dict[str, _RootShare], session_id: str) -> None:
        self._roots = roots
        self._session_id = session_id

    async def close(self) -> None:
        self._roots.pop(self._session_id, None)


class _StateRelease:
    """Forget a Session's saved values when the Session is disposed."""

    def __init__(self, values: dict[str, StateMap], session_id: str) -> None:
        self._values = values
        self._session_id = session_id

    async def close(self) -> None:
        self._values.pop(self._session_id, None)


class _SessionInboundsRelease:
    """Forget a root Session's own inbounds when the Session is disposed, unless the test hub routes their events."""

    def __init__(self, inbounds: dict[str, LocalSessionInbounds], session_id: str) -> None:
        self._inbounds = inbounds
        self._session_id = session_id

    async def close(self) -> None:
        inbounds = self._inbounds.get(self._session_id)
        # The hub reads a routed Session's inbounds after its end, to report an event for one as inbound_removed.
        if inbounds is not None and not inbounds.routed:
            del self._inbounds[self._session_id]


class _CredentialNamesRelease:
    """Forget a Session's credential connector names when the Session is disposed."""

    def __init__(self, names: dict[str, tuple[str, ...]], session_id: str) -> None:
        self._names = names
        self._session_id = session_id

    async def close(self) -> None:
        self._names.pop(self._session_id, None)


@asynccontextmanager
async def _closing[ItemT](items: AsyncIterator[ItemT]) -> AsyncIterator[AsyncIterator[ItemT]]:
    """Close ``items`` on exit when it can be closed, as an async generator can."""
    try:
        yield items
    finally:
        aclose = getattr(items, "aclose", None)
        if aclose is not None:
            await aclose()


class _LocalSessionNotFoundError(SessionNotFoundError, SessionControlPlaneError):
    """A local session ID this runtime does not know. Still the Harness's ``session_not_found`` error."""

    def __init__(self, session_id: str, error: SessionControlPlaneError) -> None:
        SessionControlPlaneError.__init__(
            self,
            error.code,
            f"Session {session_id} was not found: no session with this ID ran in this process",
            retryable=error.retryable,
            settled=error.settled,
            session_loss=error.session_loss,
        )
        self.session_id = session_id


class _LocalSessionEndedError(sdk_errors.SessionTerminatedError):
    """A local session that the exit of an ``async with agents.local_runtime()`` block ended and freed.

    ``saved_root`` is the root session that the block saved with ``journal_factory=``: the session
    itself, or the root of a subagent. ``None`` when the block saved nothing.
    """

    def __init__(
        self,
        session_id: str,
        *,
        saved_root: str | None,
        ended_in_block: bool = False,
        saved_root_ended_in_block: bool = False,
    ) -> None:
        # A saved root that had already ended or failed in the block reopens to be read only.
        reopen = "read" if saved_root_ended_in_block else "continue"
        if saved_root == session_id:
            message = (
                f"Session {session_id} ended when its async with agents.local_runtime() block exited. Its block "
                f"saved it with journal_factory=: {reopen} it in a new async with agents.local_runtime() block "
                "with the same journal_factory="
            )
        elif saved_root is not None:
            message = (
                f"Session {session_id} ended when its async with agents.local_runtime() block exited. Its block "
                f"saved its root session {saved_root} with journal_factory=: {reopen} {saved_root} in a new "
                "async with agents.local_runtime() block with the same journal_factory=. Only the root reopens: "
                "its subagents from the earlier block stay ended"
            )
        else:
            message = (
                f"Session {session_id} ended when its async with agents.local_runtime() block exited, and the "
                "exit freed it: it can no longer be read or continued. To keep sessions after the block, pass "
                "journal_factory= to agents.local_runtime()"
            )
        super().__init__(message)
        self.session_id = session_id
        self._saved_root = saved_root
        self._ended_in_block = ended_in_block

    @property
    def continues_in_a_new_block(self) -> bool:
        """Whether the block saved this session's tree with journal_factory= before it ended: a new block
        with that journal_factory= continues it, so a cancel has something to do."""
        return self._saved_root is not None and not self._ended_in_block


def _not_found(error: SessionControlPlaneError, session_id: object) -> Exception:
    if error.code != "session_not_found" or not isinstance(session_id, str):
        return error
    ended = _ended_by_block_exit(session_id)
    if ended is not None:
        return _LocalSessionEndedError(
            session_id,
            saved_root=ended.saved_root,
            ended_in_block=ended.ended_in_block,
            saved_root_ended_in_block=ended.saved_root_ended_in_block,
        )
    return _LocalSessionNotFoundError(session_id, error)


class _TreeAttachment(LocalManagerAttachment):
    """Client attachment that lets its runtime know when the last client of a tree detaches.

    With ``end_idle_tree_on_close``, its close also ends its tree at once when no client holds it
    and it has no work left (see ``_AgentsSdkLocalRuntime.end_idle_tree``).

    A session ID the runtime does not know raises ``SessionNotFoundError``, as on a deployment. As on a
    deployment's transport, the errors of its calls are ``AgentsError`` (see ``as_agents_error``).
    """

    def __init__(
        self,
        runtime: "_AgentsSdkLocalRuntime",
        *,
        session_id_factory: Callable[[], str] | None = None,
        definition: SessionDefinition | None = None,
        reopen: Callable[["_TreeAttachment"], Awaitable[None]] | None = None,
        end_idle_tree_on_close: bool = False,
    ) -> None:
        super().__init__(runtime.manager, session_id_factory=session_id_factory, definition=definition)
        self._runtime = runtime
        self._root_session_id: str | None = None
        self._end_idle_tree_on_close = end_idle_tree_on_close
        # The tree a close still has to end once idle; kept until that end succeeds, so a repeated
        # close finishes it.
        self._idle_end_pending: str | None = None
        # Reopens a saved Session before the first use; kept until a reopen succeeds, so a use
        # after a failed one tries again.
        self._reopen = reopen
        self._reopen_lock = asyncio.Lock()

    def hold(self, root_session_id: str) -> None:
        self._root_session_id = root_session_id
        self._runtime._hold_tree(root_session_id)

    async def _reopen_first(self) -> None:
        if self._reopen is None:
            return
        async with self._reopen_lock:
            reopen = self._reopen
            if reopen is None:
                return
            await reopen(self)
            self._reopen = None

    @public_errors
    async def request[ResultT: SessionModel](
        self, method: str, params: SessionModel, result_type: type[ResultT]
    ) -> ResultT:
        await self._reopen_first()
        try:
            return await super().request(method, params, result_type)
        except SessionControlPlaneError as error:
            session_id = getattr(params, "session_id", None) or getattr(params, "parent_session_id", None)
            if (public := _not_found(error, session_id)) is error:
                raise
            raise public from error
        except LocalSessionPageCursorError as error:
            # As on a deployment; still the LocalSessionProcedureError it was, for an except on that class.
            raise invalid_page_cursor(error.cursor, host_class=LocalSessionProcedureError) from error

    @public_iter_errors
    async def read_events(self, params: EventsReadParams) -> AsyncIterator[ClientTransportStreamItem]:
        await self._reopen_first()
        events = super().read_events(params)
        try:
            async for item in events:
                yield item
        except SessionControlPlaneError as error:
            if (public := _not_found(error, params.session_id)) is error:
                raise
            raise public from error
        except LocalSessionEventCursorError as error:
            # As on a deployment; still the LocalSessionProcedureError it was, for an except on that class.
            raise invalid_cursor(
                error.cursor, error.session_id, owner=error.owner, host_class=LocalSessionProcedureError
            ) from error
        finally:
            if isinstance(events, AsyncGenerator):
                await events.aclose()

    @public_iter_errors
    async def watch_callbacks_tree(self, params: CallbacksTreeParams) -> AsyncIterator[CallbacksTreeResponse]:
        await self._reopen_first()
        try:
            trees = super().watch_callbacks_tree(params)
        except SessionControlPlaneError as error:
            if (public := _not_found(error, params.session_id)) is error:
                raise
            raise public from error
        async with _closing(trees) as opened:
            async for tree in opened:
                yield tree

    async def close(self) -> None:
        root_session_id, self._root_session_id = self._root_session_id, None
        if self._end_idle_tree_on_close and root_session_id is not None:
            self._idle_end_pending = root_session_id
        try:
            await super().close()
        finally:
            if root_session_id is not None:
                self._runtime._release_tree(root_session_id)
        if self._idle_end_pending is not None:
            await self._runtime.end_idle_tree(self._idle_end_pending)
            self._idle_end_pending = None


class _AgentsSdkLocalRuntime:
    """Local manager that hosts Session Trees; attachments borrow its execution lifetime.

    ``completion_provider`` answers the model calls of every Session that does not bring its own.
    With ``dispose_idle_trees``, a tree that has no client attached and no work left is closed
    and frees its sandbox; its Sessions stay readable but take no new command. ``keep_idle_trees``
    turns that off for the rest of the runtime's life.
    """

    def __init__(
        self,
        *,
        subagent_policy: SubagentPolicy | None = None,
        residency_policy: LocalSessionResidencyPolicy = DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        callback_timeout: timedelta | None = None,
        completion_provider: CompletionProvider | None = None,
        dispose_idle_trees: bool = False,
        file_policy: SessionFilePolicy = DEFAULT_SESSION_FILE_POLICY,
        event_log_directory: Path | str | None = None,
        journal_factory: SessionJournals | None = None,
    ) -> None:
        if callback_timeout is not None and callback_timeout <= timedelta(0):
            raise ValueError("callback_timeout must be positive")
        self._closed = False
        self._dispose_idle_trees = dispose_idle_trees
        self._subagent_policy = subagent_policy
        self._program_policy = program_policy
        # Attached clients per root, and the task that closes a tree once nothing holds it.
        self._attached: dict[str, int] = {}
        self._disposals: dict[str, asyncio.Task[None]] = {}
        self._disposing: set[str] = set()
        # Per Session kept by ``start_kept_session``: the task that lets its tree go once its root
        # fails or the tree ends.
        self._kept_tree_watches: dict[str, asyncio.Task[None]] = {}
        # The roots whose tree ``start_kept_session`` still holds.
        self._kept_roots: set[str] = set()
        # The roots of ``agent.run`` trees: they close once their Turns end, even with a
        # background process still running, which the close stops.
        self._run_roots: set[str] = set()
        self.capability_resolver = capabilities.WorkflowCapabilityResolver()
        self._file_policy = file_policy
        self._journals = journal_factory
        self._journal_factory = harness_journals(journal_factory) if journal_factory is not None else in_memory_journal
        # Resolved: a later os.chdir does not split one Session tree's log across directories, and
        # "app/../logs" and the absolute "logs" path compare equal in _process_runtime.
        self._event_log_directory = Path(event_log_directory).resolve() if event_log_directory is not None else None
        # The reopen of each saved Session that is reopening, by Session ID; callers share it.
        self._reopens: dict[str, asyncio.Future[bool]] = {}
        self._starting: dict[str, _RootStart] = {}
        # Children run in their root's sandbox, so their Hooks reach the root's Hook sandbox
        # and their skills are read from the files the root wrote there.
        self._roots: dict[str, _RootShare] = {}
        # Root Sessions started with an idempotency key, by key: the start's task.
        self._starts_by_key: dict[str, asyncio.Future[Any]] = {}
        # The saved values of each subagent Session's stateful objects (a root Session's live in its
        # assembly). A Session that is unloaded and loaded again binds again, and keeps its values.
        self._values: dict[str, StateMap] = {}
        # The credential connectors each Session was bound with, so its children apply its policy
        # to them. A Session that is unloaded and loaded again keeps them.
        self._credential_connector_names: dict[str, tuple[str, ...]] = {}
        # The own inbounds of each root Session that changed them, by Session ID: kept until the Session is disposed;
        # for one whose events the test hub routes, for the runtime's lifetime, so that a later event for one can be
        # told apart from one no inbound matches.
        self._session_inbounds: dict[str, LocalSessionInbounds] = {}
        tracing = local_genai_tracing(self._root_agent_description)
        self.manager = LocalSessionManager(
            completion_provider_factory=_completion_provider_factory(completion_provider),
            contextual_binding_factory=self._bind,
            event_log_factory=(
                JsonlSessionEventLog.in_directory(self._event_log_directory)
                if self._event_log_directory is not None
                else None
            ),
            journal_factory=self._journal_factory,
            subagent_policy=subagent_policy,
            residency_policy=residency_policy,
            program_policy=program_policy,
            wait_policy=wait_policy,
            turn_policy=turn_policy,
            intake_limits=intake_limits,
            # The same setting as on a served or deployed worker, so approvals wait as long here.
            callback_timeout=(
                callback_timeout if callback_timeout is not None else app_config.get_app_settings().callback_timeout
            ),
            sink=tracing,
            genai_trace_parents=tracing.trace_parent if tracing is not None else None,
        )

    def _root_agent_description(self, session_id: str) -> str | None:
        share = self._roots.get(session_id)
        return share.agent_description if share is not None else None

    def session_inbounds(self, session_id: str) -> LocalSessionInbounds:
        """The own inbounds of the root Session ``session_id`` (``ctx.session.channels.inbounds``), and its origin,
        created empty on first use: for a change.

        Kept until the Session is disposed, or, once ``routed`` is set, past the Session's end, until the test hub
        forgets them (``forget_session_inbounds``) or this runtime closes. A Session reopened from its journal starts
        with none: they are not saved.
        """
        inbounds = self._session_inbounds.get(session_id)
        if inbounds is None:
            inbounds = self._session_inbounds[session_id] = LocalSessionInbounds()
        return inbounds

    def forget_session_inbounds(self, session_id: str) -> None:
        """Forget the own inbounds of the root Session ``session_id``: for the test hub, once its block ends."""
        self._session_inbounds.pop(session_id, None)

    def session_inbounds_if_any(self, session_id: str) -> LocalSessionInbounds | None:
        """The own inbounds of the root Session ``session_id``, as ``session_inbounds()``, or None when it holds none
        and has changed none: a read that creates nothing."""
        return self._session_inbounds.get(session_id)

    def __deepcopy__(self, memo: dict[int, object]) -> "_AgentsSdkLocalRuntime":
        # Copying an authored Agent must preserve its live application binding.
        memo[id(self)] = self
        return self

    async def create_session(
        self,
        assembly: assemble.AgentAssembly,
        *,
        session_id: str,
        history: list[HistoryImportEntry] | None = None,
        session_inputs: Mapping[str, contracts.SessionInput] | None = None,
        completion_provider: CompletionProvider | None = None,
        initial_turn: InitialTurn | None = None,
        client_tools: ClientToolRegistry = NO_CLIENT_TOOLS,
        end_idle_tree_on_close: bool = False,
        session_inbounds: Sequence[StoredSessionInbound] = (),
    ) -> SessionClient:
        """Start a root Session, with ``initial_turn`` as its first Turn when given, and attach a client.

        Closing the client only detaches it: the Session and its children run until this runtime
        closes, or until the tree is idle and unattached when ``dispose_idle_trees`` is set. With
        ``end_idle_tree_on_close``, a tree that is idle and unattached once this client closes
        ends before the close returns (see ``end_idle_tree``). ``completion_provider`` answers
        the model calls of the whole tree, in place of the runtime's own. The Session starts
        holding ``session_inbounds`` as its own (see ``session_inbounds()``).
        """
        serialized_session_inputs = _validated_session_inputs(assembly, session_inputs)
        # Read before the start, so that a bad value raises before a Session exists.
        strict = strict_sources.strict_sources()
        if completion_provider is None:
            preflight.require_usable_model_keys(assembly.config)
        skill_files = _prepare_skill_files(assembly)
        session_telemetry = telemetry.LocalSessionTelemetry()
        self._starting[session_id] = _RootStart(
            assembly,
            session_telemetry,
            skill_files,
            _completion_provider_factory(completion_provider) if completion_provider is not None else None,
        )
        attachment = _TreeAttachment(
            self,
            session_id_factory=lambda: session_id,
            definition=assembly.harness_definition,
            end_idle_tree_on_close=end_idle_tree_on_close,
        )
        attachment.hold(session_id)
        client: SessionClient | None = None
        if session_inbounds:
            # Before the Session exists: a Tool of its first Turn may add one.
            self.session_inbounds(session_id).start(session_inbounds)
        try:
            response = await attachment.request(
                "app_server/session/start",
                SessionStartParams(
                    agent_config=assembly.config,
                    history=list(history or ()),
                    session_inputs=serialized_session_inputs,
                    initial_turn=initial_turn,
                    keyed_instructions=list(assembly.start_instructions),
                ),
                SessionStartResponse,
            )
            client = ClientToolSessionClient(
                AllowlistedSessionTransport(attachment, backend="local", procedures=LOCAL_PROCEDURES),
                client_tools=client_tools,
            )
            await client.adopt_session_snapshot(response.state, response.last_event_id)
            await strict_sources.raise_if_sources_left_out(response, attachment, strict=strict)
        except BaseException as error:
            try:
                if client is not None:
                    await client.close()
                else:
                    await attachment.close()
            except BaseException as cleanup_error:
                error.add_note(f"Session client cleanup failed: {cleanup_error!r}")
            if session_inbounds:
                # No Session holds them.
                self._session_inbounds.pop(session_id, None)
            raise
        finally:
            self._starting.pop(session_id, None)
        session_telemetry.session_started(session_id, agent_name=assembly.config.name)
        return client

    async def start_kept_session(
        self,
        assembly: assemble.AgentAssembly,
        *,
        session_id: str,
        history: list[HistoryImportEntry] | None = None,
        session_inputs: Mapping[str, contracts.SessionInput] | None = None,
        completion_provider: CompletionProvider | None = None,
        initial_turn: InitialTurn | None = None,
        session_inbounds: Sequence[StoredSessionInbound] = (),
    ) -> str | None:
        """Start a root Session that runs until it is cancelled or this runtime closes, with no client attached.

        ``initial_turn`` starts the Session with that message as its first Turn, whose ID this
        returns; without it, this returns ``None``.

        A kept tree is never closed as idle: a program reaches it by its ID at any later time.
        If the root's worker fails, the root takes no command again, so the tree is let go: it
        closes as idle, sandbox included, once no client holds it and its subagents are idle,
        unless ``keep_idle_trees`` keeps it.
        A cancelled tree has already closed, and is let go too.
        """
        client = await self.create_session(
            assembly,
            session_id=session_id,
            history=history,
            session_inputs=session_inputs,
            completion_provider=completion_provider,
            initial_turn=initial_turn,
            session_inbounds=session_inbounds,
        )
        self._keep_tree(session_id)
        turns = client.state.turns.items if client.state.turns is not None else []
        await client.close()
        return turns[0].id if initial_turn is not None and turns else None

    def _keep_tree(self, root_session_id: str) -> None:
        # Released only once the root fails or the tree ends, so the tree stays held once its
        # clients detach.
        self._hold_tree(root_session_id)
        self._kept_roots.add(root_session_id)
        self._kept_tree_watches[root_session_id] = asyncio.get_running_loop().create_task(
            self._release_kept_tree_when_it_ends(root_session_id), name=f"agents-sdk-local-kept-tree:{root_session_id}"
        )

    async def _release_kept_tree_when_it_ends(self, root_session_id: str) -> None:
        try:
            record = self.manager.record(root_session_id)
            while True:
                # Take the signal before reading, so a change made after the read still wakes this.
                changed = record.tree_changes.changed()
                if record.closed or record.failure is not None:
                    break
                await changed.wait()
            self._kept_roots.discard(root_session_id)
            self._release_tree(root_session_id)
        finally:
            if self._kept_tree_watches.get(root_session_id) is asyncio.current_task():
                del self._kept_tree_watches[root_session_id]

    async def start_once[T](self, idempotency_key: str, start: Callable[[], Awaitable[T]]) -> T:
        """Return what ``start`` returned for ``idempotency_key``, and call ``start`` on first use.

        A later call with the key returns the first Session, whatever it asks for (ADR 0049). A start
        that fails or is cancelled frees its key. A caller that stops waiting does not stop the start,
        which other callers of the key share.
        """
        started = self._starts_by_key.get(idempotency_key)
        if started is None:
            started = asyncio.ensure_future(start())
            self._starts_by_key[idempotency_key] = started

            def forget_failed_start(task: asyncio.Future[Any]) -> None:
                if (task.cancelled() or task.exception() is not None) and self._starts_by_key.get(
                    idempotency_key
                ) is task:
                    del self._starts_by_key[idempotency_key]

            started.add_done_callback(forget_failed_start)
        return await asyncio.shield(started)

    def bind_session(
        self,
        session_id: str,
        *,
        reassemble: Callable[[], assemble.AgentAssembly] | None = None,
        completion_provider: CompletionProvider | None = None,
    ) -> _TreeAttachment:
        """Return a transport to a Session of this runtime by its ID, without reading the Session.

        The transport keeps the Session's tree from being closed as idle until it closes. An ID
        this runtime does not know binds too: the first request for it fails as not found. An ID
        bound before its Session exists does not hold the Session's tree.

        With ``reassemble``, and a ``journal_factory`` on this runtime, the first use of the
        transport reopens the Session that an earlier process saved under an ID this runtime
        does not know, as ``reopen_saved`` does with ``completion_provider``, and holds its tree.
        """
        try:
            root_session_id = self.manager.record(session_id).root_session_id
        except SessionControlPlaneError as error:
            if error.code != "session_not_found":
                raise
        else:
            attachment = _TreeAttachment(self)
            attachment.hold(root_session_id)
            return attachment
        if reassemble is None or self._journals is None:
            return _TreeAttachment(self)

        async def reopen(attachment: _TreeAttachment) -> None:
            if await self.reopen_saved(session_id, reassemble, completion_provider=completion_provider):
                attachment.hold(session_id)

        return _TreeAttachment(self, reopen=reopen)

    async def reopen_saved(
        self,
        session_id: str,
        reassemble: Callable[[], assemble.AgentAssembly],
        *,
        completion_provider: CompletionProvider | None = None,
    ) -> bool:
        """Reopen the root Session that an earlier process saved under ``session_id``, and keep it.

        Return ``False``, and do nothing, when this runtime knows the ID already, or when nothing
        is saved under it. ``reassemble`` builds the Agent again; it runs only for a reopen.
        ``completion_provider`` answers the model calls of the reopened tree, in place of the
        runtime's own, as in ``create_session``. Calls for one ID share one reopen. The reopened
        tree is kept until this runtime closes, as ``start_kept_session`` keeps its own: closing
        it as idle would save it as ended.

        Raises ``SessionInUseError`` when another process holds the Session, and
        ``SessionConfigMismatchError`` when ``reassemble`` builds another Agent than the saved one.
        """
        if self._journals is None:
            return False
        if self._closed:
            raise SdkError(f"The local runtime closed, so it cannot reopen session {session_id}")
        if self._knows(session_id):
            return False
        reopening = self._reopens.get(session_id)
        if reopening is None:
            reopening = asyncio.ensure_future(self._reopen_saved(session_id, reassemble, completion_provider))
            self._reopens[session_id] = reopening

            def forget(task: asyncio.Future[bool]) -> None:
                if self._reopens.get(session_id) is task:
                    del self._reopens[session_id]

            reopening.add_done_callback(forget)
        try:
            return await asyncio.shield(reopening)
        except asyncio.CancelledError:
            # ``close()`` cancelled the shared reopen, not this caller's task: say why.
            if reopening.cancelled() and self._closed:
                current = asyncio.current_task()
                if current is None or not current.cancelling():
                    raise SdkError(f"The local runtime closed while it reopened session {session_id}") from None
            raise

    async def _reopen_saved(
        self,
        session_id: str,
        reassemble: Callable[[], assemble.AgentAssembly],
        completion_provider: CompletionProvider | None,
    ) -> bool:
        try:
            journal = self._journal_factory(session_id)
        except ValueError:
            # The ID cannot name a journal, so no Session is saved under it.
            return False
        try:
            saved = await journal.load()
        except ValueError as error:
            raise SdkError(f"The saved local Session {session_id!r} cannot be read") from error
        if saved is None:
            return False
        assembly = reassemble()
        # Session inputs are fixed for the Session's lifetime, so the new sandbox's
        # hooks get the saved values, as the restored Runtime's tools and hooks do.
        try:
            session_input_assembly.bind_session_inputs(
                assembly.config, assembly.sandbox, saved.session_inputs, sandbox_is_live=False
            )
        except ValueError as input_error:
            raise SdkError(str(input_error)) from input_error
        if completion_provider is None:
            preflight.require_usable_model_keys(assembly.config)
        self._starting[session_id] = _RootStart(
            assembly,
            telemetry.LocalSessionTelemetry(),
            _prepare_skill_files(assembly),
            _completion_provider_factory(completion_provider) if completion_provider is not None else None,
        )
        try:
            await self.manager.reopen(session_id, assembly.harness_definition)
        except SessionControlPlaneError as error:
            mapped = _reopen_error(session_id, error)
            if mapped is error:
                raise
            raise mapped from error
        finally:
            self._starting.pop(session_id, None)
        # A Session saved as ended reopens closed: it serves reads, and has no tree to keep.
        if not self.manager.record(session_id).closed:
            self._keep_tree(session_id)
        return True

    def session_roots(self) -> list[tuple[str, str, bool]]:
        """The IDs of the Sessions this runtime lists, root Sessions and their subagents, oldest first,
        each with its root Session's ID and whether it has ended or failed; none once closed."""
        try:
            return [
                (
                    session_id,
                    (record := self.manager.record(session_id)).root_session_id,
                    record.closed or record.failure is not None,
                )
                for session_id in self.manager.listed_session_ids()
            ]
        except LocalSessionClosedError:
            return []

    def check_mocked_tools(self, session_id: str, mocks: Mapping[str, object]) -> None:
        """Raise ``SdkError`` when a live Session runs with other mocks than ``mocks``, its handle's.

        A Session keeps the mocks its tree started with, so a handle with other mocks, or none, would
        call other tools than its agent declares. An ID this runtime does not know raises nothing.
        """

        try:
            root_session_id = self.manager.record(session_id).root_session_id
        except SessionControlPlaneError as error:
            if error.code != "session_not_found":
                raise
            return
        started_with = self.capability_resolver.mocked_tools_of(root_session_id)
        if started_with != dict(mocks):
            other_functions = bool(mocks) and started_with.keys() == dict(mocks).keys()
            raise SdkError(
                f"Session {session_id} runs with "
                + (f"the mocked tools {sorted(started_with)}" if started_with else "no mocked tools")
                + ", and this handle's agent has "
                + (
                    "other functions for them"
                    if other_functions
                    else (f"the mocked tools {sorted(mocks)}" if mocks else "none")
                )
                + ": a session keeps the mocks it started with. Use the agent that started it"
            )

    def _knows(self, session_id: str) -> bool:
        try:
            self.manager.record(session_id)
        except SessionControlPlaneError as error:
            if error.code != "session_not_found":
                raise
            return False
        return True

    async def get_session(
        self,
        session_id: str,
        *,
        client_tools: ClientToolRegistry = NO_CLIENT_TOOLS,
        reassemble: Callable[[], assemble.AgentAssembly] | None = None,
        completion_provider: CompletionProvider | None = None,
    ) -> SessionClient:
        """Attach to a Session of this runtime, or reopen one that an earlier process saved.

        ``reassemble`` builds the Agent again for ``session_id``; it runs only for a reopen, whose
        model calls ``completion_provider`` answers when given. Without it, only a Session this
        runtime already holds can attach.
        """
        attachment = self.bind_session(session_id, reassemble=reassemble, completion_provider=completion_provider)
        client: SessionClient | None = None
        try:
            snapshot = await attachment.request(
                "app_server/session/read", SessionReadParams(session_id=session_id), SessionReadResponse
            )
            client = ClientToolSessionClient(
                AllowlistedSessionTransport(attachment, backend="local", procedures=LOCAL_PROCEDURES),
                client_tools=client_tools,
            )
            await client.adopt_session_snapshot(snapshot.state, snapshot.last_event_id)
        except BaseException:
            if client is not None:
                await client.close()
            else:
                await attachment.close()
            raise
        return client

    def _hold_tree(self, root_session_id: str) -> None:
        self._attached[root_session_id] = self._attached.get(root_session_id, 0) + 1
        # A tree already closing stays closed; the new client can still read it.
        if root_session_id not in self._disposing and (task := self._disposals.pop(root_session_id, None)):
            task.cancel()

    def _release_tree(self, root_session_id: str) -> None:
        remaining = self._attached.get(root_session_id, 0) - 1
        if remaining > 0:
            self._attached[root_session_id] = remaining
            return
        self._attached.pop(root_session_id, None)
        self._schedule_idle_disposal(root_session_id)

    def _schedule_idle_disposal(self, root_session_id: str) -> None:
        if (
            not self._dispose_idle_trees
            or self._closed
            or root_session_id in self._disposals
            or self._attached.get(root_session_id)
        ):
            return
        try:
            root = self.manager.record(root_session_id)
        except Exception:
            # The root never started, or the manager is closed.
            return
        if root.closed:
            self._run_roots.discard(root_session_id)
            return
        self._disposals[root_session_id] = asyncio.get_running_loop().create_task(
            self._dispose_when_idle(root_session_id), name=f"agents-sdk-local-tree-dispose:{root_session_id}"
        )

    def keep_idle_trees(self) -> None:
        """Close no tree as idle from now on, and stop the idle closes still waiting for a tree.

        An ``async with agents.local_runtime()`` block calls it on entry: its exit closes every
        tree, so until then a tree that no client holds can still be driven. A tree already
        closing stays closed.
        """
        self._dispose_idle_trees = False
        for root_session_id, task in list(self._disposals.items()):
            if root_session_id not in self._disposing:
                del self._disposals[root_session_id]
                task.cancel()

    async def _dispose_when_idle(self, root_session_id: str) -> None:
        task = asyncio.current_task()
        try:
            await self._close_tree(root_session_id, forget=False)
        except LocalSessionClosedError:
            return
        except Exception:
            logger.exception("agents_sdk_local_tree_dispose_failed", root_session_id=root_session_id)
        finally:
            if self._disposals.get(root_session_id) is task:
                del self._disposals[root_session_id]

    async def end_finished_tree(self, root_session_id: str) -> None:
        """Close a tree whose work ended now, sandbox included.

        Its Sessions stay readable until the event loop stops, as every ended local Session. A tree
        that a client still holds, that this runtime no longer knows, or that it keeps once idle
        (``keep_idle_trees``), is left as it is. An error closing the sandbox raises.
        """
        # Fast path: ``_close_tree`` checks ``_dispose_idle_trees`` again after its wait.
        if self._closed or not self._dispose_idle_trees or self._attached.get(root_session_id):
            return
        try:
            await self._settle_idle_disposal(root_session_id)
            try:
                if self.manager.record(root_session_id).closed:
                    # Already ended, for example by its client's close.
                    return
            except SessionControlPlaneError as error:
                if error.code != "session_not_found":
                    raise
                return
            await self._close_tree(root_session_id, forget=False)
        except BaseException:
            # A caller that stops waiting before the tree closed leaves it to the idle disposal.
            self._schedule_idle_disposal(root_session_id)
            raise

    async def end_idle_tree(self, root_session_id: str) -> None:
        """Close a tree that no client holds and that has no work left now, sandbox included.

        The idle close would end it a moment later; this ends it before returning. A tree that
        still works is left to the idle close, and a tree this runtime keeps (``keep_idle_trees``,
        ``start_kept_session``) is left as it is. An error closing the sandbox raises.
        """
        if not self._idle_and_unattached(root_session_id):
            return
        try:
            await self._settle_idle_disposal(root_session_id)
            # A client may have attached, a turn started, or the idle close ended the tree meanwhile.
            if not self._idle_and_unattached(root_session_id):
                self._schedule_idle_disposal(root_session_id)
                return
            # Idle now, so this closes the tree without waiting.
            await self._close_tree(root_session_id, forget=False)
        except BaseException:
            # A caller that stops waiting before the tree closed leaves it to the idle disposal.
            self._schedule_idle_disposal(root_session_id)
            raise

    async def _settle_idle_disposal(self, root_session_id: str) -> None:
        """Wait for the idle close of this tree if it is closing the tree, or stop it if it still waits."""
        idle_disposal = self._disposals.get(root_session_id)
        if idle_disposal is None:
            return
        if root_session_id in self._disposing:
            # Already closing: let it finish, still listed so that the runtime's close awaits it; it
            # logs its own errors.
            await asyncio.shield(idle_disposal)
            return
        del self._disposals[root_session_id]
        idle_disposal.cancel()
        await asyncio.gather(idle_disposal, return_exceptions=True)

    def _idle_and_unattached(self, root_session_id: str) -> bool:
        if self._closed or not self._dispose_idle_trees or self._attached.get(root_session_id):
            return False
        try:
            # A tree the idle close already ended has nothing left to end.
            return not self.manager.record(root_session_id).closed and self.manager.tree_is_idle(root_session_id)
        except (LocalSessionClosedError, SessionControlPlaneError):
            return False

    def close_after_turns(self, root_session_id: str) -> None:
        """Close this tree once its Turns end and no client holds it, even if work outlives them."""
        self._run_roots.add(root_session_id)

    async def _close_tree(self, root_session_id: str, *, forget: bool) -> None:
        """Close the tree once no client holds it, and with ``forget`` drop its Sessions.

        An ``agent.run`` tree closes once its Turns end; any other tree waits until it is idle.
        """
        if root_session_id in self._run_roots:
            await self.manager.wait_until_turns_end(root_session_id)
        else:
            await self.manager.wait_until_tree_idle(root_session_id)
        # A client may have attached meanwhile, or an agents.local_runtime() block opened.
        if self._attached.get(root_session_id) or not self._dispose_idle_trees:
            return
        self._disposing.add(root_session_id)
        try:
            await self.manager.dispose_tree(root_session_id)
            self._run_roots.discard(root_session_id)
            if forget:
                await self.manager.forget_tree(root_session_id)
                self.capability_resolver.unregister_provider(root_session_id)
        finally:
            self._disposing.discard(root_session_id)

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def journals(self) -> SessionJournals | None:
        """Where this runtime saves its root Sessions, fixed when it was built; ``None`` keeps them in memory."""
        return self._journals

    @property
    def program_policy(self) -> ProgramExecutionPolicy:
        """The program limits of every Session of this runtime, fixed when it was built."""
        return self._program_policy

    @property
    def event_log_directory(self) -> Path | None:
        """Where this runtime writes the event log of each Session, fixed when it was built; ``None`` writes none."""
        return self._event_log_directory

    def open_sessions(self) -> dict[str, list[str]]:
        """Per open tree that something still holds, its Sessions not yet closed.

        A tree counts while a client holds it, while ``start_kept_session`` keeps it, or while one
        of its Sessions runs a Turn. An idle tree that nothing holds does not count: it is closing
        already, or ``keep_idle_trees`` keeps it until the runtime's close ends it. Keys are root
        Session IDs; each value lists the root first, then its open subagents.
        """
        trees: dict[str, list[str]] = {}
        for root_session_id in dict.fromkeys([*self._attached, *self._kept_roots, *self._roots]):
            if not self._session_is_open(root_session_id):
                continue
            links = list(self._subagent_links([root_session_id]))
            if (
                root_session_id not in self._attached
                and root_session_id not in self._kept_roots
                and not self._runs_a_turn(root_session_id)
                and not any(link.session.status == "running" for link in links)
            ):
                continue
            children = (str(link.session.id) for link in links)
            trees[root_session_id] = [
                root_session_id,
                *(session_id for session_id in children if self._session_is_open(session_id)),
            ]
        return trees

    def has_sandbox(self, root_session_id: str) -> bool:
        """Whether the tree of ``root_session_id`` runs in a sandbox; ``False`` for ``NoSandbox``."""
        share = self._roots.get(root_session_id)
        return share is not None and share.sandbox.config is not None

    def _runs_a_turn(self, session_id: str) -> bool:
        # A failed Session runs nothing more, even with its Turn left open: its tree closes as idle.
        record = self.manager.record(session_id)
        return (
            not record.closed
            and record.failure is None
            and record.state is not None
            and record.state.active_turn_id is not None
        )

    def _session_is_open(self, session_id: str) -> bool:
        try:
            return not self.manager.record(session_id).closed
        except Exception:
            # The Session never started, or the manager is closed.
            return False

    def running_subagents(self) -> list[SubagentSession]:
        """The subagents of this runtime's trees that still run a Turn, at any depth."""
        return [link for link in self._subagent_links(list(self._roots)) if link.session.status == "running"]

    def _subagent_links(self, parents: list[str]) -> Iterator[SubagentSession]:
        # Every subagent below ``parents``, at any depth.
        while parents:
            parent_id = parents.pop()
            cursor: str | None = None
            while True:
                page = self.manager.list_subagents(
                    SubagentsListParams(parent_session_id=parent_id, page=ListPageRequest(cursor=cursor))
                )
                for link in page.items:
                    parents.append(str(link.session.id))
                    yield link
                cursor = page.next_cursor
                if cursor is None:
                    break

    async def close(self) -> None:
        self._closed = True
        # A start whose callers stopped waiting still runs: stop it before the manager closes.
        stopping: list[asyncio.Future[str] | asyncio.Future[None] | asyncio.Future[bool]] = [
            *self._disposals.values(),
            *self._kept_tree_watches.values(),
            *(start for start in self._starts_by_key.values() if not start.done()),
            *(reopen for reopen in self._reopens.values() if not reopen.done()),
        ]
        # A task of a closed loop never runs again, so it cannot be cancelled or awaited.
        disposals = tuple(task for task in stopping if not task.get_loop().is_closed())
        self._disposals.clear()
        self._kept_tree_watches.clear()
        for task in disposals:
            task.cancel()
        await asyncio.gather(*disposals, return_exceptions=True)
        await self.manager.close()

    def _uploader_for(self, session_id: str) -> FileUploader | None:
        record = self._upload_record(session_id)
        share = self._roots.get(record.root_session_id)
        if share is None:
            return None
        if share.files is not None:
            return SessionFileStager(share.files, self._validate_session)
        if share.sandbox.config is not None:
            return None
        embedder = FileEmbedder()

        async def embed(
            session_id: str,
            source: str | Path | bytes | AsyncIterator[bytes],
            *,
            name: str | None,
            media_type: str | None,
        ) -> EmbeddedResourceContentBlock:
            self._validate_session(session_id)
            result = await embedder(session_id, source, name=name, media_type=media_type)
            self._validate_session(session_id)
            return result

        return embed

    def _validate_session(self, session_id: str) -> None:
        record = self._upload_record(session_id)
        record.validate_public_procedure("upload_file")
        if record.closed or record.failure is not None:
            raise SessionTerminatedError("The local Session is closed or failed")

    def _upload_record(self, session_id: str) -> LocalSessionRecord:
        try:
            return self.manager.record(session_id)
        except SessionControlPlaneError as error:
            if (public := _not_found(error, session_id)) is error:
                raise
            raise public from error

    async def _bind(
        self,
        definition: SessionDefinition,
        root: LocalSessionWorkspace | None,
        context: LocalSessionBindingContext,
    ) -> LocalSessionBinding:
        owned: list[LocalSessionResource] = []
        session_resources: list[LocalSessionResource] = []
        handlers: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]
        # The manager binds each Session under its own ID.
        session_id = definition.session_id
        if session_id is None:
            raise ValueError("Local definition requires a Session identity")
        # Only a root's Runtime coordinates its sandbox; children borrow it.
        root_sandbox: SandboxResource | None = None
        if root is None:
            start = self._starting[session_id]
            assembly, session_telemetry, skill_files = start.assembly, start.telemetry, start.skill_files
            completion_provider_factory = start.completion_provider_factory
            credential_connector_names = assembly.credential_connector_names
            registrations = _sending_session_calls(
                assembly.registrations,
                definition,
                session_id,
                _LocalHookSessionSender(self.manager),
                LocalSessionInboundSender(
                    self._session_inbounds,
                    session_id=session_id,
                    agent_name=assembly.agent_name,
                    declared=assembly.declared_inbound_ids,
                    refused=assembly.session_inbounds_refused,
                ),
            )
            # The inbound classes a tool may add, built from the copy of the registry: those imported by now.
            freeze_registry()
            # A new Session and a saved one that reopens to continue both open their sandbox here.
            # Without its package the create fails late: a MistralSandbox after 6 attempts, a minute in.
            preflight.require_sandbox_package(assembly.sandbox.authored)
            root_skills = sandbox_skills.RootSkills(skill_files) if skill_files is not None else None
            sandbox = await sandbox_assembly.open_sandbox_resource(
                assembly.sandbox,
                execution=_in_process_sandbox_execution(),
                bash_max_timeout=agent_bash_max_timeout(definition.agent_config),
                skills=root_skills.provisioning_step() if root_skills is not None else None,
                durability=_sandbox_checkpoints(
                    assembly.sandbox.authored,
                    tree_subagent_policy(definition.agent_config, self._subagent_policy),
                    session_id,
                ),
            )
            root_sandbox = sandbox
            # Local Sessions stay eager.
            failure: BaseException | None = None
            try:
                await sandbox.provision_at_open()
            except SandboxProvisioningError as error:
                # In-process, the agent gets the error that failed the sandbox, as its own code raised it.
                failure = error.__cause__ or error
                # A refused create raises Temporal's ApplicationError here; its message says what
                # to fix, and a served Session ends failed with the same message.
                refusal = sandbox_create_refusal(failure)
                if refusal is not None:
                    raise AgentsError(refusal) from failure
            if failure is not None:
                # Raised outside the handler, so the error keeps its own context.
                raise failure
            try:
                skills = await _serve_root_skills(skill_files, root_skills, sandbox)
                journal = self._journal_factory(session_id)
                files = (
                    # A saved Session keeps its uploads beside its journal, so a reopen finds them.
                    await LocalSessionFileManager.for_saved_sandbox(
                        sandbox, journal.path.with_name(f"{journal.path.stem}.files"), self._file_policy
                    )
                    if isinstance(journal, JsonFileSessionJournal)
                    else LocalSessionFileManager.for_sandbox(sandbox, self._file_policy)
                )
            except BaseException as error:
                try:
                    await sandbox.close()
                except BaseException as cleanup_error:
                    error.add_note(f"Sandbox cleanup failed: {cleanup_error!r}")
                raise
            hook_sandbox = assembly.hook_sandbox
            hook_sandbox.bind(sandbox)
            session_skill_host = skills.host
            self._roots[session_id] = _RootShare(
                hook_sandbox,
                session_skill_host,
                sandbox,
                skill_files,
                completion_provider_factory,
                files,
                credential_connector_names,
                assembly.agent_description,
                session_inbounds_refused=assembly.session_inbounds_refused,
            )
            session_resources.extend(
                (
                    sandbox,
                    session_telemetry,
                    _RootShareRelease(self._roots, session_id),
                    _SessionInboundsRelease(self._session_inbounds, session_id),
                )
            )
            if files is not None:
                session_resources.append(files)
            definition = definition.with_runtime_sandbox(sandbox=sandbox.config, workdir=sandbox.workspace)
            if skills.host is not None:
                definition = definition.model_copy(
                    update={"agent_config": sandbox_skills.with_skill_catalog(definition.agent_config, skills.catalog)}
                )
            process_composition = sandbox_assembly.compose_background_process_session(sandbox, assembly.sandbox)
            handlers = sandbox_skills.with_skill_file_hints(process_composition.runtime_builtin_tools, skills.catalog)
            environment = sandbox.command_environment
            large_output = sandbox_assembly.compose_large_output(
                sandbox,
                sandbox_assembly.default_large_output_policy(sandbox),
                session_id=session_id,
            )
            process_handler = process_composition.handler
        else:
            share = self._roots.get(root.definition.session_id) if root.definition.session_id is not None else None
            if share is not None and root.definition.session_id == session_id:
                # A root that reloads after an idle unload binds again over its own sandbox.
                root_sandbox = share.sandbox
            files = share.files if share is not None else None
            hook_sandbox = share.hook_sandbox if share is not None else contracts.HookSandbox()
            completion_provider_factory = share.completion_provider_factory if share is not None else None
            # A reload keeps the names of the Session's first bind, even once its parent is disposed.
            bound_names = (
                self._credential_connector_names.get(definition.session_id)
                if definition.session_id is not None
                else None
            )
            credential_connector_names = (
                bound_names
                if bound_names is not None
                else _credential_connector_names(definition, share, context, self._credential_connector_names)
            )
            definition, session_skill_host = await _serve_child_skills(definition, share)
            registrations = (
                root.registrations
                if root.definition.session_id == definition.session_id
                else _sending_session_calls(
                    self.capability_resolver.build_capability_registrations(
                        definition, sandbox=hook_sandbox, values=self._session_values(definition, session_resources)
                    ),
                    definition,
                    session_id,
                    _LocalHookSessionSender(self.manager),
                    # A subagent's Session holds no inbound: its sender refuses each change, first for its tree's
                    # refusal, as a served Session does.
                    LocalSessionInboundSender(
                        None,
                        session_id=session_id,
                        # Never read: the sender refuses every change before it builds one.
                        agent_name="",
                        declared=(),
                        refused=share.session_inbounds_refused if share is not None else None,
                    ),
                )
            )
            definition = definition.with_runtime_sandbox(
                sandbox=root.definition.agent_config.sandbox, workdir=root.definition.agent_config.workdir
            )
            handlers = {
                name: handler
                for name, handler in root.runtime_builtin_tools.items()
                if name not in BUILTIN_PROCESS_TOOLS
            }
            environment = root.command_environment
            large_output = _child_large_output(definition, root, share)
            process_handler = (
                BackgroundProcessToolHandler(
                    root.process_gateway,
                    limit=root.process_limit,
                )
                if root.process_gateway is not None
                else None
            )
            if process_handler is not None:
                handlers = {**handlers, **build_background_process_tool_handlers(process_handler)}
        affinity_id = definition.session_id if root is None else root.definition.session_id
        if affinity_id is not None:
            definition = definition.model_copy(
                update={"agent_config": assemble.with_completion_affinity(definition.agent_config, affinity_id)}
            )
        mcp_host = McpHttpCapabilityHost()
        connector_resource = None
        try:
            slots = self.capability_resolver.build_connector_slots(definition)
            discovery = self.capability_resolver.build_connector_discovery(definition)
            if self.capability_resolver.requires_connector_host(definition, credential_connector_names):
                connector_config = connectors.runtime_connector_configuration(
                    build_capability_configuration_from_agent_config(definition.agent_config).connectors,
                    credential_connector_names,
                )
                connector_resource = connectors.AgentsSdkConnectorResource.from_local_environment(
                    slots,
                    discovery=discovery,
                    configuration=connector_config,
                    http_mcp_host=mcp_host,
                    credential_connector_names=credential_connector_names,
                    session_connectors=(
                        _LocalSessionConnectors(self.manager, definition.session_id)
                        if definition.session_id is not None
                        else None
                    ),
                )
                owned.append(connector_resource)
            if definition.session_id is not None and definition.session_id not in self._credential_connector_names:
                # Written once the first bind succeeded; the Session's disposal forgets them.
                self._credential_connector_names[definition.session_id] = credential_connector_names
                session_resources.append(
                    _CredentialNamesRelease(self._credential_connector_names, definition.session_id)
                )
            return LocalSessionBinding(
                definition=definition,
                message_files=files,
                registrations=registrations,
                runtime_builtin_tools=handlers,
                command_environment=environment,
                large_output=large_output.policy,
                filesystem=large_output.filesystem,
                mcp_host=self.capability_resolver.mocked_tools_host(
                    definition.capability_provider_id, connector_resource or mcp_host
                ),
                connector_host=None
                if connector_resource is None
                else self.capability_resolver.mocked_connectors_host(
                    definition.capability_provider_id, connector_resource
                ),
                skill_host=session_skill_host,
                background_process_handler=process_handler,
                owned_resources=tuple(owned),
                session_resources=tuple(session_resources),
                completion_provider_factory=completion_provider_factory,
                catalogue_fetcher_factory=_catalogue_fetcher_factory(completion_provider_factory is not None),
                completion_metadata=_completion_metadata(definition, context),
                sandbox=root_sandbox,
            )
        except BaseException as error:
            for resource in reversed([*session_resources, *owned]):
                try:
                    await resource.close()
                except BaseException as cleanup_error:
                    error.add_note(f"Local resource cleanup also failed: {cleanup_error!r}")
            raise

    def _session_values(self, definition: SessionDefinition, session_resources: list[LocalSessionResource]) -> StateMap:
        session_id = definition.session_id
        if session_id is None:
            return StateMap()
        values = self._values.get(session_id)
        if values is None:
            values = self._values[session_id] = StateMap()
            session_resources.append(_StateRelease(self._values, session_id))
        return values


@dataclass(frozen=True, slots=True)
class _LocalSessionConnectors:
    """Reads the connectors a unified search call of a loaded Session searches, from the state its Runtime holds."""

    manager: LocalSessionManager
    session_id: str

    def __call__(self) -> tuple[connectors.UnifiedSearchConnector, ...] | None:
        state = self.manager.runtime_state(self.session_id)

        return None if state is None else connectors.session_unified_search_connectors(state)


@dataclass(frozen=True, slots=True)
class _LocalHookSessionSender:
    """A Hook's calls to its own Session, through the Session API as any client calls it.

    A subagent's Session refuses them.
    """

    manager: LocalSessionManager

    async def send_context(
        self, *, session_id: str, turn_id: str, idempotency_key: str, context: list[ContentBlock]
    ) -> None:
        # A steer of context only never starts or extends a Turn, so a post-agent Hook cannot loop.
        await self.manager.request(
            session_id,
            "app_server/session/turn/steer",
            TurnSteerParams(
                session_id=session_id,
                expected_turn_id=turn_id,
                idempotency_key=idempotency_key,
                context_messages=[ContextMessage(content=context)],
            ),
            TurnSteerResponse,
        )

    async def upsert_instructions(self, *, session_id: str, idempotency_key: str, key: str, content: str) -> None:
        await self.manager.request(
            session_id,
            "app_server/session/instructions/upsert",
            InstructionsUpsertParams(session_id=session_id, idempotency_key=idempotency_key, key=key, content=content),
            InstructionsUpsertResponse,
        )

    async def delete_instructions(self, *, session_id: str, idempotency_key: str, key: str) -> None:
        await self.manager.request(
            session_id,
            "app_server/session/instructions/delete",
            InstructionsDeleteParams(session_id=session_id, idempotency_key=idempotency_key, key=key),
            InstructionsDeleteResponse,
        )


def _sending_session_calls(
    registrations: CapabilityRegistrationRegistry,
    definition: SessionDefinition,
    session_id: str,
    hook_sender: contracts.HookSessionSender,
    inbound_sender: SessionInboundSender,
) -> CapabilityRegistrationRegistry:
    """Let each Tool and Hook of ``definition`` change its Session's own inbounds with ``inbound_sender``, and each
    Hook call its Session with ``hook_sender``, as on a worker."""

    kinds = {
        capability.binding_id: capability.kind
        for capability in definition.capabilities
        if capability.kind in ("tool", "hook")
    }
    return CapabilityRegistrationRegistry(
        _with_session_senders(
            registration, session_id, inbound_sender, hook_sender if kinds[reference.id] == "hook" else None
        )
        if isinstance(registration, CallableRegistration) and reference.id in kinds
        else registration
        for reference, registration in registrations.items()
    )


def _with_session_senders(
    registration: CallableRegistration,
    session_id: str,
    inbound_sender: SessionInboundSender,
    hook_sender: contracts.HookSessionSender | None,
) -> CallableRegistration:
    call = registration.callable

    # A Tool takes its arguments as keywords, a Hook its invocation.
    async def invoke(*args: object, **kwargs: object) -> object:
        with (
            contracts.hook_session_sender(hook_sender) if hook_sender is not None else nullcontext(),
            session_inbound_sender(inbound_sender, session_id=session_id),
        ):
            result = call(*args, **kwargs)
            return await result if inspect.isawaitable(result) else result

    return CallableRegistration(reference=registration.reference, callable=invoke)


def _program_policy(timeout_seconds: float | None) -> ProgramExecutionPolicy:
    """Return the program limits for a ``program_timeout_seconds`` value, or the defaults for ``None``."""
    if timeout_seconds is None:
        return DEFAULT_PROGRAM_EXECUTION_POLICY
    # NaN fails both comparisons, and infinity is above the maximum.
    if isinstance(timeout_seconds, bool) or not 0 < timeout_seconds <= MAX_PROGRAM_TIMEOUT_SECONDS:
        raise SdkError(
            f"program_timeout_seconds must be greater than 0 and at most {MAX_PROGRAM_TIMEOUT_SECONDS} "
            f"(4 hours), got {timeout_seconds!r}"
        )
    return DEFAULT_PROGRAM_EXECUTION_POLICY.with_timeout_seconds(timeout_seconds)


@dataclass(slots=True)
class _LoopRuntime:
    runtime: _AgentsSdkLocalRuntime
    # Closes the runtime when its loop shuts down. A loop keeps only weak references to its tasks.
    closer: asyncio.Task[None]
    # The thread that runs the loop.
    thread: threading.Thread
    # Resolved when the runtime is closed before its loop shuts down, so the closer ends quietly.
    released: asyncio.Future[None]
    # The open ``async with agents.local_runtime()`` blocks; the outermost one's exit closes the runtime.
    open_blocks: int = 0


@dataclass(frozen=True, slots=True)
class _EndedSession:
    """A Session that a block's exit ended: ``saved_root`` is the root Session that the block saved with
    ``journal_factory=``, or ``None`` when it saved nothing."""

    saved_root: str | None
    # The Session had already ended or failed in the block: a cancel has nothing to do.
    ended_in_block: bool = False
    # So had its saved root: a new block reopens the root to be read only.
    saved_root_ended_in_block: bool = False


# One runtime per event loop: its Sessions, locks and tasks belong to the loop that started them.
# A forked child gets an empty registry: the parent's loops and Sessions do not run there.
_PROCESS_RUNTIMES: dict[asyncio.AbstractEventLoop, _LoopRuntime] = {}
_PROCESS_RUNTIMES_LOCK = threading.Lock()
# The runtimes that a block's exit took out of the registry and is closing; the lock guards it too.
_CLOSING_RUNTIMES: list[tuple[asyncio.AbstractEventLoop, _LoopRuntime]] = []
# Per event loop, the Sessions that a block's exit ended, oldest first, each with the root Session that
# its block saved with ``journal_factory=``, if any; the lock guards it too. A read or command on one raises
# ``SessionTerminatedError`` instead of not found. A loop keeps the newest IDs only, about 250 bytes each at most.
# Weak keys: a loop that asyncio.run closed is freed with its entry, without waiting for the next runtime.
_ENDED_SESSIONS: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, dict[str, _EndedSession]] = (
    weakref.WeakKeyDictionary()
)
_MAX_ENDED_SESSIONS_PER_LOOP = 10_000
# How long the exit hook waits for a loop running in a daemon thread to close its runtime.
_EXIT_CLOSE_TIMEOUT_SECONDS = 10.0
# The closes that a loop's shutdown or the exit hook runs on runtimes already out of the registry; the
# lock guards it. A SIGTERM during one ends the process once the last one ends, so the sandboxes go first.
_FINAL_CLOSES = 0
# Those of them that run in the main thread, which the SIGTERM handler would interrupt.
_MAIN_FINAL_CLOSES = 0
_SIGTERM_WAITING = False
# Set by the first SIGTERM: the SDK's handler is never set again in this process, so a second SIGTERM
# ends it at once, even in a program that runs several event loops one after the other, such as pytest.
_SIGTERM_RECEIVED = False


def _process_runtime(
    *,
    program_policy: ProgramExecutionPolicy | None = None,
    journals: SessionJournals | None = None,
    event_log_directory: Path | None = None,
) -> _AgentsSdkLocalRuntime:
    """Return the local runtime of the running event loop, and start it on first use.

    Its Session Trees run until the loop shuts down, as ``asyncio.run`` does when it returns, or
    until the process exits, or until ``_close_process_runtime`` closes it. Closing a client only
    detaches it; a tree with no client and no work left is closed and stays readable, except a tree
    that ``start_kept_session`` keeps, and except while an ``async with agents.local_runtime()`` block
    is open.

    ``program_policy`` starts the runtime with these program limits; a runtime that already runs
    with other limits raises ``SdkError``. Without it, the runtime starts with the defaults.
    ``journals`` starts the runtime saving its root Sessions there, with the same rule: a runtime
    that already runs with other journals, or none, raises ``SdkError``. ``event_log_directory``
    starts it writing each Session's event log there, with the same rule.
    """

    loop = asyncio.get_running_loop()
    with _PROCESS_RUNTIMES_LOCK:
        for closed_loop in [other for other in _PROCESS_RUNTIMES if other.is_closed()]:
            _let_go_of_closed_loop_runtime(_PROCESS_RUNTIMES.pop(closed_loop))
        for closing in [entry for entry in _CLOSING_RUNTIMES if entry[0].is_closed()]:
            _CLOSING_RUNTIMES.remove(closing)
            _let_go_of_closed_loop_runtime(closing[1])
        for closed_loop in [other for other in _ENDED_SESSIONS if other.is_closed()]:
            del _ENDED_SESSIONS[closed_loop]
        current = _PROCESS_RUNTIMES.get(loop)
        if current is not None and not current.runtime.closed:
            if program_policy is not None and program_policy != current.runtime.program_policy:
                raise SdkError(
                    "This event loop's local runtime already runs with program_timeout_seconds="
                    f"{_timeout_seconds(current.runtime.program_policy):g}; set program_timeout_seconds "
                    "before the loop's first local session, or leave the async with agents.local_runtime() "
                    f"block first to start a runtime with {_timeout_seconds(program_policy):g}"
                )
            if journals is not None and journals != current.runtime.journals:
                raise SdkError(
                    "This event loop's local runtime already runs with "
                    f"{_journals_text(current.runtime.journals)}; set journal_factory before the loop's first "
                    "local session, or leave the async with agents.local_runtime() block first to start a "
                    f"runtime with journal_factory={journals!r}"
                )
            if event_log_directory is not None and event_log_directory.resolve() != current.runtime.event_log_directory:
                raise SdkError(
                    "This event loop's local runtime already runs with "
                    f"{_event_log_text(current.runtime.event_log_directory)}; set event_log_directory before the "
                    "loop's first local session, or leave the async with agents.local_runtime() block first to "
                    f"start a runtime with event_log_directory={str(event_log_directory)!r}"
                )
            return current.runtime
        runtime = _AgentsSdkLocalRuntime(
            dispose_idle_trees=True,
            program_policy=program_policy or DEFAULT_PROGRAM_EXECUTION_POLICY,
            journal_factory=journals,
            event_log_directory=event_log_directory,
        )
        _exit_through_cleanup_on_sigterm()
        released: asyncio.Future[None] = loop.create_future()
        closer = loop.create_task(
            _close_on_loop_shutdown(loop, runtime, released), name="agents-sdk-local-runtime-close"
        )
        _PROCESS_RUNTIMES[loop] = _LoopRuntime(runtime, closer, threading.current_thread(), released)
        return runtime


def _running_process_runtime() -> _AgentsSdkLocalRuntime | None:
    """Return the local runtime of the running event loop if it has one, without starting it.

    Outside an event loop, return ``None``.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return None
    with _PROCESS_RUNTIMES_LOCK:
        current = _PROCESS_RUNTIMES.get(loop)
    return current.runtime if current is not None and not current.runtime.closed else None


def _enter_process_runtime(
    *,
    program_policy: ProgramExecutionPolicy | None = None,
    journals: SessionJournals | None = None,
    event_log_directory: Path | None = None,
) -> _AgentsSdkLocalRuntime:
    """Return the running event loop's local runtime as ``_process_runtime`` does, and count one more
    open ``async with agents.local_runtime()`` block on it.

    From then on the runtime closes no idle tree: the outermost block's exit closes them all.
    """
    runtime = _process_runtime(
        program_policy=program_policy, journals=journals, event_log_directory=event_log_directory
    )
    runtime.keep_idle_trees()
    loop = asyncio.get_running_loop()
    with _PROCESS_RUNTIMES_LOCK:
        _PROCESS_RUNTIMES[loop].open_blocks += 1
    return runtime


async def _exit_process_runtime() -> None:
    """Count one open block less, and close the runtime when the outermost block exits."""
    loop = asyncio.get_running_loop()
    with _PROCESS_RUNTIMES_LOCK:
        current = _PROCESS_RUNTIMES.get(loop)
        if current is not None and current.open_blocks > 1:
            current.open_blocks -= 1
            return
    await _close_process_runtime()


async def _close_process_runtime() -> None:
    """Close the running event loop's local runtime: every Session it holds, their subagents and
    their sandboxes. The next ``_process_runtime`` call starts a new runtime, which does not know
    these Sessions: a read or command on one raises ``SessionTerminatedError``.
    """
    loop = asyncio.get_running_loop()
    with _PROCESS_RUNTIMES_LOCK:
        current = _PROCESS_RUNTIMES.get(loop)
        if current is None:
            return
        # Listed before the runtime leaves the registry, so a failing listing leaves it whole.
        sessions = current.runtime.session_roots()
        entry = (loop, current)
        # Listed as closing before it leaves the registry: the SIGTERM handler reads both without the lock.
        _CLOSING_RUNTIMES.append(entry)
        del _PROCESS_RUNTIMES[loop]
        # Remembered before the close starts: a read while it runs starts no runtime, or a new one, and
        # must already refuse these Sessions as ended rather than not found. A Session that a caller
        # holding this runtime starts from here on is not remembered: a read of it is not found.
        _remember_ended_sessions(loop, sessions, saved=current.runtime.journals is not None)
    # Out of the registry before the close starts: a block entered while it runs starts a new runtime
    # instead of joining this one. Until the close ends, its closer still waits for ``released`` and the
    # exit hook still finds it in ``_CLOSING_RUNTIMES``, so loop shutdown and process exit close it.
    # A cancel of the block's exit (a second Ctrl-C, a timeout, a failing TaskGroup sibling) must not
    # stop the close partway: the close runs in its own task and is awaited to the end, then the cancel
    # goes on. A SIGTERM waits for it too, as for a loop shutdown's close: its SystemExit would make
    # ``asyncio.run`` cancel the close's task. Once the runtime left ``_CLOSING_RUNTIMES``, the end of
    # ``_final_close`` sends that SIGTERM again, as after a loop shutdown's close.
    closing = asyncio.ensure_future(current.runtime.close())
    cancel: asyncio.CancelledError | None = None
    try:
        with _final_close():
            try:
                while not closing.done():
                    try:
                        await asyncio.wait((closing,))
                    except asyncio.CancelledError as error:
                        cancel = error
            finally:
                with _PROCESS_RUNTIMES_LOCK:
                    # The exit hook, or a reset after fork, may have taken it already.
                    _CLOSING_RUNTIMES[:] = [other for other in _CLOSING_RUNTIMES if other is not entry]
    finally:
        if not current.released.done():
            current.released.set_result(None)
        _restore_sigterm_when_no_runtime()
    if cancel is not None:
        # The cancel goes on; an error of the close is kept as its cause.
        raise cancel from (None if closing.cancelled() else closing.exception())
    closing.result()


def _remember_ended_sessions(
    loop: asyncio.AbstractEventLoop, sessions: list[tuple[str, str, bool]], *, saved: bool
) -> None:
    # The caller holds the lock.
    ended = _ENDED_SESSIONS.setdefault(loop, {})
    closed_ids = {session_id: closed for session_id, _, closed in sessions}
    for session_id, root_session_id, closed in sessions:
        ended.pop(session_id, None)
        ended[session_id] = _EndedSession(
            saved_root=root_session_id if saved else None,
            ended_in_block=closed,
            saved_root_ended_in_block=saved and closed_ids.get(root_session_id, False),
        )
    for oldest in list(ended)[: max(0, len(ended) - _MAX_ENDED_SESSIONS_PER_LOOP)]:
        del ended[oldest]


def _refuse_if_freed_by_block_exit(session_id: str) -> None:
    """Raise ``SessionTerminatedError`` for a session that a block's exit freed, while the loop runs no
    local runtime.

    Starting a runtime to refuse it would bind the loop to a runtime without journal_factory=, which a
    later block with journal_factory= could then not start.
    """
    if _running_process_runtime() is not None:
        return
    ended = _ended_by_block_exit(session_id)
    if ended is not None:
        raise _LocalSessionEndedError(
            session_id,
            saved_root=ended.saved_root,
            ended_in_block=ended.ended_in_block,
            saved_root_ended_in_block=ended.saved_root_ended_in_block,
        )


def _ended_by_block_exit(session_id: str) -> _EndedSession | None:
    """How the running event loop's block exit ended ``session_id``; ``None`` if no block's exit of this
    loop ended it."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return None
    with _PROCESS_RUNTIMES_LOCK:
        return _ENDED_SESSIONS.get(loop, {}).get(session_id)


def _journals_text(journals: SessionJournals | None) -> str:
    return "no journal_factory, so its sessions are not saved" if journals is None else f"journal_factory={journals!r}"


def _event_log_text(directory: Path | None) -> str:
    return (
        "no event_log_directory, so it writes no event log"
        if directory is None
        else (f"event_log_directory={str(directory)!r}")
    )


def _timeout_seconds(policy: ProgramExecutionPolicy) -> float:
    return policy.elapsed_budget_ms / 1000


async def _close_on_loop_shutdown(
    loop: asyncio.AbstractEventLoop, runtime: _AgentsSdkLocalRuntime, released: asyncio.Future[None]
) -> None:
    # Shutting a loop down cancels its pending tasks. This one then closes the runtime's Sessions
    # and their sandboxes while the loop still runs. When the runtime is closed before that, it
    # ends without doing anything.
    # A loop closed without shutting down never cancels this task, and never runs it again.
    try:
        await released
    except asyncio.CancelledError:
        with _final_close():
            with _PROCESS_RUNTIMES_LOCK:
                current = _PROCESS_RUNTIMES.get(loop)
                if current is not None and current.runtime is runtime:
                    del _PROCESS_RUNTIMES[loop]
            _warn_about_open_sessions(runtime)
            _warn_about_stopped_subagents(runtime)
            await _close_quietly(runtime)
        _restore_sigterm_when_no_runtime()
        raise


def _warn_about_open_sessions(runtime: _AgentsSdkLocalRuntime) -> None:
    # A session left open, with a client or from `agent.start_session()`, or one still running a
    # turn nobody waits for, stays open, with its tree's sandbox if it has one, until the loop shuts down.
    try:
        trees = runtime.open_sessions()
        in_sandbox = sum(len(tree) for root_session_id, tree in trees.items() if runtime.has_sandbox(root_session_id))
    except Exception:
        logger.exception("agents_sdk_local_runtime_sessions_unreadable")
        return
    if not trees:
        return
    session_ids = [session_id for tree in trees.values() for session_id in tree]
    sandboxes = f" ({in_sandbox} with a sandbox)" if in_sandbox else ""
    logger.warning(
        "agents_sdk_local_runtime_closed_open_sessions",
        open_trees=len(trees),
        root_session_ids=list(trees),
        session_ids=session_ids,
        detail=f"the event loop shut down while {len(session_ids)} session(s) were still open{sandboxes}, because a "
        "client or `agent.start_session()` held them or a turn still ran, so they were closed with it: "
        f"{', '.join(session_ids)}. Cancel each root session when you are done with it, with "
        "`await session.cancel()`, which ends its subagents too, and close each session client you opened",
    )


def _warn_about_stopped_subagents(runtime: _AgentsSdkLocalRuntime) -> None:
    # `agent.run` returns without waiting for subagents, so a script can end while one still works.
    try:
        running = runtime.running_subagents()
    except Exception:
        logger.exception("agents_sdk_local_runtime_subagents_unreadable")
        return
    if not running:
        return
    logger.warning(
        "agents_sdk_local_runtime_stopped_running_subagents",
        subagents=[
            {"name": link.name, "agent_path": link.agent_path, "session_id": str(link.session.id)} for link in running
        ],
        detail="the event loop shut down while these subagents still ran a turn, so they were stopped mid-turn. "
        "agent.run(...) does not wait for subagents: tell the root model to wait for the results it needs "
        "(its `wait` tool), or keep the event loop running until they finish",
    )


async def _close_quietly(runtime: _AgentsSdkLocalRuntime) -> None:
    try:
        await runtime.close()
    except Exception:
        logger.exception("agents_sdk_local_runtime_close_failed")


def _let_go_of_closed_loop_runtime(current: _LoopRuntime) -> None:
    # A loop closed without shutting down never ran its closer. The runtime's tasks belong to that
    # loop and never run again, so no other loop can close its Sessions; the registry lets it go.
    # The closer is then collected while pending, which the warning already reports.
    current.closer._log_destroy_pending = False  # type: ignore[attr-defined]
    logger.warning(
        "agents_sdk_local_runtime_loop_closed",
        detail="an event loop closed without shutting down; its local Sessions were not closed. "
        "Use asyncio.run, or cancel the loop's tasks before closing it",
    )


def _reset_after_fork() -> None:
    global _PROCESS_RUNTIMES_LOCK
    # The parent may have held the lock while it forked.
    _PROCESS_RUNTIMES_LOCK = threading.Lock()
    _PROCESS_RUNTIMES.clear()
    _CLOSING_RUNTIMES.clear()
    _ENDED_SESSIONS.clear()
    global _FINAL_CLOSES, _MAIN_FINAL_CLOSES, _SIGTERM_WAITING, _SIGTERM_RECEIVED
    _FINAL_CLOSES = 0
    _MAIN_FINAL_CLOSES = 0
    _SIGTERM_WAITING = False
    _SIGTERM_RECEIVED = False
    # The child holds no runtime, so a SIGTERM handler that the SDK set ends it as before.
    _restore_sigterm_when_no_runtime()


def _close_process_runtimes_at_exit() -> None:
    # A loop that is never shut down, such as a notebook's, still holds its runtime at exit.
    with _final_close():
        _close_runtimes_at_exit()


def _close_runtimes_at_exit() -> None:
    with _PROCESS_RUNTIMES_LOCK:
        runtimes = [*_PROCESS_RUNTIMES.items(), *_CLOSING_RUNTIMES]
        _PROCESS_RUNTIMES.clear()
        _CLOSING_RUNTIMES.clear()
    for loop, current in runtimes:
        try:
            if loop.is_running():
                _close_on_running_loop_at_exit(loop, current)
                continue
            if loop.is_closed():
                _let_go_of_closed_loop_runtime(current)
                continue
            current.closer.cancel()
            loop.run_until_complete(asyncio.gather(current.closer, return_exceptions=True))
        except Exception:
            logger.exception("agents_sdk_local_runtime_close_failed")


def _close_on_running_loop_at_exit(loop: asyncio.AbstractEventLoop, current: _LoopRuntime) -> None:
    # A daemon thread stops with the process, so its loop closes the runtime now. A loop in a
    # non-daemon thread may still have work to do: it keeps its runtime and closes it when it shuts
    # down, though a close that needs a worker thread then fails, logged, as the pools have stopped.
    if not current.thread.daemon:
        return
    closing = asyncio.run_coroutine_threadsafe(_cancel_closer(current.closer), loop)
    try:
        closing.result(timeout=_EXIT_CLOSE_TIMEOUT_SECONDS)
    except TimeoutError:
        closing.cancel()
        logger.warning(
            "agents_sdk_local_runtime_loop_running_at_exit",
            thread=current.thread.name,
            detail="the process exited while an event loop still ran in a daemon thread, and its local Sessions "
            f"did not close within {_EXIT_CLOSE_TIMEOUT_SECONDS:g} s. Shut the loop down before the process exits",
        )


async def _cancel_closer(closer: asyncio.Task[None]) -> None:
    closer.cancel()
    await asyncio.gather(closer, return_exceptions=True)


def _exit_through_cleanup_on_sigterm() -> None:
    """Make SIGTERM exit the process with ``SystemExit``, as Ctrl-C does with ``KeyboardInterrupt``,
    so the loop's shutdown and the exit hook close the local Sessions and remove their sandboxes.

    SIGTERM's default action (``kill``, ``pkill``, a container or CI stop) ends the process at once:
    no ``finally``, no loop shutdown, no ``atexit``, and each ``LocalDockerSandbox`` container keeps
    running. Only from the main thread, which alone can set a handler, and only while SIGTERM has its
    default action: a program, or the ``agents`` CLI, that handles SIGTERM itself keeps its handler.
    Once the main thread holds no local runtime, ``_restore_sigterm_when_no_runtime`` gives SIGTERM its
    default action back. Once a SIGTERM was received, the handler is never set again: a second one ends the
    process at once.
    """
    if threading.current_thread() is not threading.main_thread():
        return
    if _SIGTERM_RECEIVED:
        return
    if signal.getsignal(signal.SIGTERM) is not signal.SIG_DFL:
        return
    signal.signal(signal.SIGTERM, _exit_on_sigterm)


def _restore_sigterm_when_no_runtime() -> None:
    """Give SIGTERM its default action back when no local runtime of the main thread is open or
    closing, if the SDK set the handler: code that runs after the main thread's last runtime closed,
    and a forked child, end on SIGTERM at once, as before. So does a runtime that another thread
    still runs: a ``SystemExit`` in the main thread would wait for that thread to end."""
    if threading.current_thread() is not threading.main_thread():
        return
    if _main_thread_runtime_left():
        return
    if signal.getsignal(signal.SIGTERM) is _exit_on_sigterm:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)


def _main_thread_runtime_left() -> bool:
    main = threading.main_thread()
    return (
        any(not loop.is_closed() and current.thread is main for loop, current in list(_PROCESS_RUNTIMES.items()))
        or any(current.thread is main for _, current in list(_CLOSING_RUNTIMES))
        or _MAIN_FINAL_CLOSES > 0
    )


def _local_runtime_left() -> bool:
    # Without the lock: the SIGTERM handler calls it in the main thread, which may hold the lock already.
    # The registry changes keep a runtime listed in one of these until its close ends.
    return _local_runtime_open() or _FINAL_CLOSES > 0


def _local_runtime_open() -> bool:
    # A runtime in the registry or closing by a block's exit, not one that a final close closes.
    return any(not loop.is_closed() for loop in list(_PROCESS_RUNTIMES)) or bool(_CLOSING_RUNTIMES)


def _sigterm_waits_for_a_close() -> bool:
    # A SIGTERM waits for the final closes when one runs in the main thread, which a SystemExit would
    # stop partway, or when no other runtime is open: the process then ends by the signal after them.
    # With a runtime open and the closes in other threads, it exits through the cleanup at once, which
    # closes that runtime; the process still waits for the other threads, and their closes, as it exits.
    return _MAIN_FINAL_CLOSES > 0 or (_FINAL_CLOSES > 0 and not _local_runtime_open())


@contextmanager
def _final_close() -> Iterator[None]:
    """Count a close that a loop's shutdown or the exit hook runs on a runtime already out of the
    registry. A SIGTERM that ``_sigterm_waits_for_a_close`` holds waits, with the SDK's handler set, and
    the last one to end sends it again, from any thread: the handler, in the main thread, then exits
    through the cleanup that closes the main thread's runtimes, or ends the process by the signal when
    none is left."""
    global _FINAL_CLOSES, _MAIN_FINAL_CLOSES, _SIGTERM_WAITING
    in_main = threading.current_thread() is threading.main_thread()
    with _PROCESS_RUNTIMES_LOCK:
        # The main thread's count first: a SIGTERM between the two already waits for this close.
        if in_main:
            _MAIN_FINAL_CLOSES += 1
        _FINAL_CLOSES += 1
    try:
        yield
    finally:
        with _PROCESS_RUNTIMES_LOCK:
            _FINAL_CLOSES -= 1
            if in_main:
                _MAIN_FINAL_CLOSES -= 1
            last = _FINAL_CLOSES == 0
        if last and _SIGTERM_WAITING:
            _SIGTERM_WAITING = False
            # The handler is still set, so the signal reaches the main thread even when this close ran
            # in another thread, and whether or not the main thread runs an event loop at that moment.
            os.kill(os.getpid(), signal.SIGTERM)


def _exit_on_sigterm(signum: int, frame: object) -> None:
    """End the process through the local runtimes' cleanup, or by the signal when none is left.

    The last runtime may have closed in a thread other than the main one, which cannot give SIGTERM
    its default action back: the handler then does what the default action does. While a loop's
    shutdown or the exit hook closes the last runtimes, that action waits until they are closed; so
    does the exit while such a close runs in the main thread. While it waits, the handler stays set:
    the last close sends the signal again, and a second SIGTERM meanwhile ends the process at once.

    While the main thread runs its event loop, ``SystemExit`` is raised by the loop between two of its
    callbacks, as asyncio does for Ctrl-C: each task then waits at an ``await``. Raised inside a task's
    step instead, it can break that task's own cleanup, whose error then replaces the exit status.
    ``asyncio.run`` then cancels each task, and the loop's shutdown closes the runtime's Sessions.
    """
    del frame
    global _SIGTERM_WAITING, _SIGTERM_RECEIVED
    _SIGTERM_RECEIVED = True
    if _SIGTERM_WAITING:
        # A second SIGTERM while the closes that the first one waits for run: the default action.
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        os.kill(os.getpid(), signum)
        return
    # A second SIGTERM while the Sessions close ends the process at once, as a second Ctrl-C does. Only
    # while the handler is still the SDK's: a program handler that chains to it keeps its place.
    ours = signal.getsignal(signal.SIGTERM) is _exit_on_sigterm
    if ours:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
    if _sigterm_waits_for_a_close():
        # A SystemExit now would stop a close partway: the last close to end sends the signal again.
        # Set before the check below: a close ending in another thread meanwhile sees it and sends it.
        _SIGTERM_WAITING = True
        if _sigterm_waits_for_a_close():
            if ours:
                # Set again, so that signal comes back here in the main thread, even from another thread.
                signal.signal(signal.SIGTERM, _exit_on_sigterm)
            return
        _SIGTERM_WAITING = False
    if not _local_runtime_left():
        # The default action, also under a program handler that chains to this one: sent to that
        # handler again, the signal would come back here without end.
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        os.kill(os.getpid(), signum)
        return
    # 143, the status a shell reports for a process that SIGTERM ended.
    exit_status = 128 + signum
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        raise SystemExit(exit_status) from None
    loop.call_soon_threadsafe(_raise_system_exit, loop, exit_status, True)


def _raise_system_exit(loop: asyncio.AbstractEventLoop, exit_status: int, first: bool) -> None:
    """Raise the SIGTERM's ``SystemExit`` from the loop, once that cannot stop the loop's shutdown.

    The first call waits one turn of the loop: a task that ended in the turn the signal landed in, such
    as ``asyncio.run``'s main coroutine, has queued its done callbacks after this one, and the one that
    ``run_until_complete`` waits for stops the loop. A ``SystemExit`` before it would leave that
    callback queued, to stop the shutdown's own ``run_until_complete`` before the runtime is closed.
    Once the shutdown cancelled the runtime's closer, it waits for the closer to start its close, which
    then sends the signal again when it ends, as for a SIGTERM during a close.
    """
    global _SIGTERM_WAITING
    if _MAIN_FINAL_CLOSES > 0:
        _SIGTERM_WAITING = True
        if signal.getsignal(signal.SIGTERM) is signal.SIG_DFL:
            # The handler gave SIGTERM its default action back; the last close sends it again, here.
            signal.signal(signal.SIGTERM, _exit_on_sigterm)
        return
    current = _PROCESS_RUNTIMES.get(loop)
    if first or (current is not None and current.closer.cancelling() and not current.closer.done()):
        loop.call_soon(_raise_system_exit, loop, exit_status, False)
        return
    raise SystemExit(exit_status)


def _register_exit_close() -> None:
    # Closing a sandbox can use worker threads, and the thread pools stop before ``atexit``
    # handlers run. Threading's own exit hooks run before that, last registered first, so this
    # hook must come after the thread pools' own, which their module registers on import.
    register = getattr(threading, "_register_atexit", None)
    if register is None:
        atexit.register(_close_process_runtimes_at_exit)
        return
    try:
        register(_close_process_runtimes_at_exit)
    except RuntimeError:
        # The interpreter is already shutting down.
        atexit.register(_close_process_runtimes_at_exit)


_register_exit_close()
if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_after_fork)


@dataclass(frozen=True, slots=True)
class _ServedSkills:
    catalog: list[MaterializedSkillDefinition]
    host: SkillHost | None


def _prepare_skill_files(assembly: assemble.AgentAssembly) -> sandbox_skills.SandboxSkillFiles | None:
    """Prepare the tree's skill files before anything opens, or ``None`` when the tree has no skills.

    Local skills are validated here. Registry skills are fetched by the sandbox write itself.
    """

    if assembly.skills is None:
        return None
    return sandbox_skills.SandboxSkillFiles.prepare(
        assembly.skills.skills,
        resolver=_SKILL_FILE_RESOLVER,
        subagent_skills=assembly.skills.subagents,
        workspace=assembly.skills.workspace,
        discovery=assembly.skills.discovery is not None,
    )


async def _serve_root_skills(
    files: sandbox_skills.SandboxSkillFiles | None,
    root: sandbox_skills.RootSkills | None,
    sandbox: SandboxResource,
) -> _ServedSkills:
    # The sandbox's skills provisioning step wrote the files and holds their catalog.
    if files is None or root is None:
        return _ServedSkills(catalog=[], host=None)
    catalog = root.catalog
    return _ServedSkills(
        catalog=catalog,
        host=sandbox_skills.SandboxSkillHost(sandbox, resolver=files.resolver, catalog=catalog, writer=sandbox),
    )


def _completion_metadata(definition: SessionDefinition, context: LocalSessionBindingContext) -> dict[str, str] | None:
    """The Session ids a deployed worker puts on each model call, so usage is attributed to this Session too.

    Telemetry off drops them, as it drops the worker's attribution.
    """
    if definition.session_id is None or not app_config.get_app_settings().telemetry_enabled:
        return None
    return completion_attribution.completion_attribution(
        session_id=definition.session_id,
        principal=None,
        parent_session_id=context.parent_session_id,
    ).metadata


def _credential_connector_names(
    definition: SessionDefinition,
    share: _RootShare | None,
    context: LocalSessionBindingContext,
    bound: Mapping[str, tuple[str, ...]],
) -> tuple[str, ...]:
    """The credential connectors a Session bound in its root's workspace may sign in to.

    A root reloading in its own workspace keeps the root's names. A child applies its parent's
    policy, as a deployed worker does for each layer, to its parent's own names. The policy is the
    parent's definition its spawn was prepared under, so a pending spawn keeps its restrictions
    after the root's settings change. A child whose ancestry or parent is unknown offers no new
    sign-in; its Git bindings and existing credentials are untouched.
    """

    if context.parent_session_id is None:
        return share.credential_connector_names if share is not None else ()
    parent_names = bound.get(context.parent_session_id)
    if context.lineage is None or context.parent_definition is None or parent_names is None:
        return ()
    return assemble.child_credential_connector_names(
        context.parent_definition.agent_config.connectors,
        parent_names,
        cleared=definition.agent_config.connectors is None,
    )


def _child_large_output(
    definition: SessionDefinition, root: LocalSessionWorkspace, share: _RootShare | None
) -> sandbox_assembly.LargeOutputComposition:
    """Keep the root's policy, and write a child's large tool results into a folder of its own."""

    if share is None or root.large_output.mode != "filesystem":
        return sandbox_assembly.LargeOutputComposition(policy=root.large_output, filesystem=None)
    if definition.session_id is None:
        raise ValueError("Local child definition requires a Session identity")
    return sandbox_assembly.compose_large_output(share.sandbox, root.large_output, session_id=definition.session_id)


async def _serve_child_skills(
    definition: SessionDefinition, share: _RootShare | None
) -> tuple[SessionDefinition, SkillHost | None]:
    """Serve a child's skills from its root's sandbox.

    A child that inherits already has its parent's catalog and reads through the root's host. A
    child with its own skills writes them into a folder of its own in the root's sandbox. A tree
    without skills has no skill host, and the Harness refuses skill sources without one.
    """

    sources = definition.agent_config.skill_sources
    if share is None:
        return definition, None
    if not sources or share.skill_files is None:
        return definition, share.skill_host
    if definition.session_id is None:
        raise ValueError("Local child definition requires a Session identity")
    catalog = await share.skill_files.write_declared(share.sandbox, sources, session_id=definition.session_id)
    definition = definition.model_copy(
        update={"agent_config": sandbox_skills.with_skill_catalog(definition.agent_config, catalog)}
    )
    return definition, share.skill_host


@asynccontextmanager
async def _local_registry_client() -> AsyncIterator[Mistral]:
    registry = local_mistral_client("AI Registry skills")
    try:
        yield registry.client
    finally:
        await registry.http.aclose()


# One resolver for the process: its name keeps it, so every Session registers this same object.
_SKILL_FILE_RESOLVER = sandbox_skills.SkillFileResolver(
    sandbox_skills.LOCAL_SKILL_FILE_RESOLVER, _local_registry_client
)


__all__: list[str] = []


def _sandbox_checkpoints(
    authored: contracts.Sandbox, subagent_policy: SubagentPolicy | None, session_id: str
) -> SandboxCheckpoints | None:
    """A Blokhus sandbox restores its latest checkpoint when lost, as on a worker, and for the same trees."""
    # The coordinator sees only direct children, so a deeper tree could write while it checkpoints.
    if not authored._checkpoints_by_default or (subagent_policy is not None and subagent_policy.children_can_spawn):
        return None
    return SandboxCheckpoints.from_continuation(None, session_id=session_id)


def _in_process_sandbox_execution() -> InProcessSandboxExecution:
    """Retry a sandbox call as the Workflows SDK retries an activity run outside a Workflow."""
    from mistralai.workflows.core.config.config import config  # noqa: PLC0415

    worker = config.worker
    backoff = (
        worker.local_retry_backoff_coefficient
        if worker.local_retry_backoff_coefficient is not None
        else worker.retry_policy_backoff_coefficient
    )
    return InProcessSandboxExecution(
        InProcessRetry(attempts=worker.retry_policy_max_attempts, backoff_multiplier=backoff)
    )
