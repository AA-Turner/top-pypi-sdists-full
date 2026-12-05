"""SDK-owned authoring contracts for the Unified Harness runtime."""

from __future__ import annotations

import base64
import contextlib
import contextvars
import functools
import inspect
import logging
import os
import posixpath
import warnings
from collections import Counter
from collections.abc import Awaitable, Callable, Iterator, Mapping, Sequence
from copy import copy, deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, ClassVar, Literal, Protocol, Self, cast, get_args
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    PrivateAttr,
    TypeAdapter,
    ValidationError,
    field_validator,
)

from mistralai.vibe.harness.app_server.session import (
    InstructionsContent,
    InstructionsKey,
    McpHttpSourceConfiguration,
    ToolModelAccess,
)
from mistralai.vibe.harness.app_server.session.models.content import ContentBlock, TextContentBlock
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.capabilities import (
    ActionResultReporter,
    PostAgentTurnHookAccept,
    PostAgentTurnHookReject,
    PostAgentTurnHookRetry,
    PostLlmCallHookAccept,
    PostLlmCallHookReject,
    PostLlmCallHookRetry,
    PreAgentTurnHookContinue,
    PreAgentTurnHookSkip,
    PreLlmCallHookContinue,
    PreLlmCallHookSkip,
    PreToolCallHookContinue,
    PreToolCallHookSkip,
    ProvidedToolInvocationSucceeded,
)
from mistralai.vibe.harness.runtime.hosts.workflows import WorkflowHookPoint
from mistralai.vibe.harness.runtime.model import validate_saved_state
from mistralai.vibe.harness.runtime.sandbox import (
    FileSource,
    ResolvedFile,
    ResolvedFiles,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    inline_file_source,
    normalized_relative_path,
    register_file_resolver,
)
from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.agents_client import api_models
from mistralai.vibe_agents.sdk.app.config import MistralSandboxDefaults
from mistralai.vibe_agents.session_workflow import settings_rules
from mistralai.vibe_agents.session_workflow.agent_settings import (
    LOCAL_SKILLS_FOLDER,
    SKILL_DIRECTORY,
    AgentSettings,
    EgressPolicy,
)
from mistralai.vibe_agents.session_workflow.session_environment import SessionGitProviderIntegration
from mistralai.vibe_agents.session_workflow.settings_rules import SandboxAccess
from mistralai.workflows.plugins.mistralai.connectors import decorator as connector_decorator

from . import connector_selection, hooks, session_input, stateful
from . import tool as tool_authoring
from . import types as authoring_types
from .channels.session_inbounds import SessionChannels, session_channels
from .errors import SdkError, public_errors
from .experimental import warn_experimental
from .keep_open import KeepCallbackOpen
from .sandbox_policy import (
    GitHubBinding,
    HeaderBinding,
    MistralApiBinding,
    Network,
    NetworkMode,
    SandboxHeaderBinding,
    SandboxPolicy,
    WorkspaceHeaderBindings,
    network_blocks,
)
from .secrets import MistralSecret, SecretOrigin, validate_secret_name, workspace_secret_name
from .skills import AllRegistrySkills, RegistrySkill, SandboxWorkspaceSkills

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.assembly.mocked_tools import MockedTool
    from mistralai.vibe_agents.sdk.sandbox.managed import ManagedSandboxBackend

    from .subagent import Subagent

logger = logging.getLogger(__name__)

_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])
_JSON_VALUE: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)

Depends = session_input.Depends
SessionInput = session_input.SessionInput

PermissionMode = authoring_types.PermissionMode
type HarnessTool = tool_authoring.PythonTool[..., Any] | tool_authoring.ClientToolDefinition[Any]
# What `tools=` takes: a plain function becomes a PythonTool, as if decorated with @agents.tool, and a
# client tool stands for its declaration.
type HarnessTools = Sequence[HarnessTool | tool_authoring.ClientTool[..., Any] | Callable[..., Any]]
type HarnessConnector = connector_decorator.ConnectorSlot | connector_selection.AllConnectors


def split_connectors(
    connectors: Sequence[HarnessConnector],
    *,
    owner: str = "Agent",
) -> tuple[tuple[connector_decorator.ConnectorSlot, ...], connector_selection.AllConnectors | None]:
    """Separate connectors named at build time from the run-time discovered set, and check they agree."""

    slots: list[connector_decorator.ConnectorSlot] = []
    discovery: connector_selection.AllConnectors | None = None
    for entry in connectors:
        if isinstance(entry, connector_selection.AllConnectors):
            if discovery is not None:
                raise SdkError(
                    f"{owner} connectors accept at most one all_connectors() selection; "
                    "merge them into one all_connectors(...)"
                )
            discovery = entry
            continue
        if not isinstance(entry, connector_decorator.ConnectorSlot):
            raise TypeError(f"{owner} connectors must be agents.connector(...) or agents.all_connectors(...)")
        slots.append(entry)
    check_connectors(tuple(slots), discovery, owner=owner)
    return tuple(slots), discovery


def check_connectors(
    slots: Sequence[connector_decorator.ConnectorSlot],
    discovery: connector_selection.AllConnectors | None,
    *,
    owner: str = "Agent",
) -> None:
    """Refuse connector declarations that one Session cannot hold together, by the rules in ``settings_rules``."""

    # A ConnectorSlot (its run_as is a str enum) and AllConnectors satisfy the rules' field protocols as they are.
    problem = settings_rules.connector_declaration_error(slots, discovery, owner=owner)
    if problem is not None:
        raise SdkError(problem)


def connectors_need_programmatic_tool_calling(owner: str, *, subagent: bool = False) -> SdkError:
    """The error for connectors on an agent or Subagent whose programmatic tool calling is off."""

    return SdkError(api_models.connectors_need_programmatic_tool_calling_error(owner, subagent=subagent))


def split_skills(
    skills: Sequence[HarnessSkill | SandboxWorkspaceSkills | AllRegistrySkills],
) -> tuple[tuple[HarnessSkill, ...], tuple[SandboxWorkspaceSkills, ...], AllRegistrySkills | None]:
    """Separate explicit skills, sandbox search roots, and Registry discovery."""

    written: list[HarnessSkill] = []
    found: list[SandboxWorkspaceSkills] = []
    discovery: AllRegistrySkills | None = None
    for entry in skills:
        if isinstance(entry, AllRegistrySkills):
            if discovery is not None:
                raise ValueError("Harness skills accept at most one all_registry_skills() selection")
            discovery = entry
            continue
        if isinstance(entry, SandboxWorkspaceSkills):
            found.append(entry)
            continue
        if not isinstance(entry, LocalSkillBundle | RegistrySkill):
            raise TypeError(
                "Harness skills must be agents.LocalSkillBundle, agents.RegistrySkill, agents.SandboxWorkspaceSkills "
                "or agents.all_registry_skills()"
            )
        written.append(entry)
    return tuple(written), tuple(found), discovery


@dataclass(frozen=True, slots=True)
class CallbackSession:
    """The session a callback runs in: its ID and the turn's."""

    id: str
    """The session's ID."""
    turn_id: str
    """The ID of the turn the callback runs in."""

    @property
    def channels(self) -> Annotated[SessionChannels, Field(json_schema_extra=EXPERIMENTAL)]:
        """Experimental. The session's channels: ``ctx.session.channels.inbounds`` adds, lists and removes the
        session's own inbounds, and ``ctx.session.channels.outbounds`` adds, lists, removes and replaces its
        outbounds, from a tool or a hook of a root session. Warns ``ExperimentalWarning`` on first use."""
        warn_experimental("CallbackSession.channels", stacklevel=2)
        return session_channels(self.id)

    def __str__(self) -> str:
        return self.id


# Each sandbox driver maps this root to its own folder outside the workspace.
_HOOK_FILES_ROOT = "/hook-files"
_HOOK_FILES_RESOLVER = "agents-sdk-hook-files"


class _HookFileResolver:
    """Hand a sandbox driver the bytes a Hook is writing, from this process."""

    def __init__(self) -> None:
        self.pending: dict[str, ResolvedFile] = {}

    async def __call__(self, refs: JsonValue) -> ResolvedFiles:
        if not isinstance(refs, str) or (file := self.pending.get(refs)) is None:
            raise RuntimeError("the file a Hook is writing is not known to this process")
        return ResolvedFiles(files=(file,))


_hook_file_resolver = _HookFileResolver()


class _HookSandboxPort(Protocol):
    @property
    def workspace(self) -> str | None: ...

    # False for a port whose first use creates the sandbox, and for one that knows it lost it.
    @property
    def exists(self) -> bool: ...

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult: ...

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult: ...

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult: ...


@dataclass(frozen=True, slots=True)
class SandboxExecutionResult:
    """Output of a command run in the current session sandbox."""

    exit_code: int
    """The command's exit code: ``0`` on success."""
    stdout: str
    """What the command wrote to standard output."""
    stderr: str
    """What the command wrote to standard error."""


class HookSandbox:
    """The session's sandbox, as a hook or tool gets it in ``ctx.sandbox``."""

    def __init__(self) -> None:
        self._port: _HookSandboxPort | None = None
        self._inline_writes = False

    def bind(self, port: _HookSandboxPort, *, inline_writes: bool = False) -> None:
        """Bind the live sandbox.

        Set ``inline_writes`` when the Hook runs in Workflow code. The worker that writes the file
        does not share this process's memory, and a replay must see the same input, so
        ``write_file`` carries the content in the write request.
        """

        self._port = port
        self._inline_writes = inline_writes

    def _exists(self) -> bool:
        return self._port is not None and self._port.exists

    @property
    def is_executable(self) -> bool:
        return self._port is not None and self._port.workspace is not None

    @property
    def workspace(self) -> str | None:
        return self._port.workspace if self._port is not None else None

    async def execute(
        self,
        command: str,
        *,
        cwd: str | None = None,
        timeout_seconds: int | None = None,
        env: Mapping[str, str] | None = None,
    ) -> SandboxExecutionResult:
        """Run a command in the session's sandbox, at most once, and return its exit code and output."""

        result = await self._execute(
            SandboxExecuteRequest(
                command=command,
                operation_name="hook.execute",
                arguments={},
                cwd=cwd or self.workspace or "/workspace",
                timeout_seconds=timeout_seconds,
                retry_mode="at_most_once",
                env=dict(env or {}),
            )
        )
        return SandboxExecutionResult(result.exit_code, result.stdout, result.stderr)

    async def _execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        return await self._require_port().execute(request)

    async def read_file(self, path: str, *, max_bytes: int = 1024 * 1024) -> bytes:
        """Read a whole file from the session's sandbox.

        A relative ``path`` is resolved against the sandbox workspace, ``workspace``. The absolute
        paths you can read depend on the sandbox:

        - ``MistralSandbox`` reads any path in its container, such as ``/tmp/report.txt``.
        - ``LocalDockerSandbox`` and ``DangerousLocalSandbox`` read only paths in the workspace or in
          the folder of ``write_file``'s files. Another path, such as ``/tmp/report.txt`` on
          ``LocalDockerSandbox``, raises ``ValueError``.
        - ``BashkitSandbox`` reads only its own filesystem, where your files are in the workspace or in
          the folder of ``write_file``'s files. Another path raises ``FileNotFoundError``.

        A file larger than ``max_bytes`` is never cut: every sandbox raises an error instead. A missing
        file raises ``FileNotFoundError``.
        """

        port = self._require_port()
        result = await port.read_file(
            SandboxReadFileRequest(
                path=path if path.startswith("/") else f"{port.workspace}/{path}", max_bytes=max_bytes
            )
        )
        return base64.b64decode(result.content_base64)

    async def write_file(self, name: str, content: bytes) -> str:
        """Write ``content`` to a file outside the workspace and return its path in the sandbox.

        ``name`` is a relative path under the folder the sandbox keeps for hook files. Writing the
        same ``name`` again replaces the file. An absolute ``name``, or one that leaves that folder,
        raises ``ValueError``. In a sandbox hook of an agent that ``agents serve`` or ``agents
        deploy`` runs, ``content`` must be UTF-8 text and the request, path included, must fit in
        1 MiB of JSON.
        """

        port = self._require_port()
        path = normalized_relative_path(name)
        if self._inline_writes:
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError as error:
                raise ValueError("A served sandbox hook can write only UTF-8 text with write_file") from error
            written = await port.write_files(
                SandboxWriteFilesRequest(root=_HOOK_FILES_ROOT, source=inline_file_source(path, text))
            )
            return posixpath.join(written.root, path)
        key = uuid4().hex
        _hook_file_resolver.pending[key] = ResolvedFile(path=path, content=content)
        register_file_resolver(_HOOK_FILES_RESOLVER, _hook_file_resolver)
        try:
            written = await port.write_files(
                SandboxWriteFilesRequest(
                    root=_HOOK_FILES_ROOT, source=FileSource(resolver=_HOOK_FILES_RESOLVER, refs=key)
                )
            )
        finally:
            del _hook_file_resolver.pending[key]
        return posixpath.join(written.root, path)

    def _require_port(self) -> _HookSandboxPort:
        if not self.is_executable or self._port is None:
            raise RuntimeError("The current session has no accessible executable sandbox")
        return self._port


def bound_sandbox_port(sandbox: HookSandbox) -> _HookSandboxPort:
    """The sandbox driver behind ``sandbox``, for SDK-owned tools that write files themselves.

    Not part of the authoring API: an authored Hook or tool uses the ``HookSandbox`` methods.
    Raises ``RuntimeError`` when the Session sandbox is not bound or cannot execute.
    """

    return sandbox._require_port()


class CallbackContext:
    """What a callback gets as `ctx`: the session it runs in and the session's sandbox.

    The shared base: a hook method gets a ``HookCallbackContext``, and a tool a ``ToolCallbackContext``.
    """

    def __init__(
        self,
        session: CallbackSession,
        sandbox: HookSandbox | None = None,
        *,
        _max_iterations: int | None = None,
        _agent_settings: Callable[[], AgentSettings] | None = None,
    ) -> None:
        self._session = session
        self._sandbox = sandbox or HookSandbox()
        # The agent's max_iterations, which StructuredOutputHook reads. Private: not part of `ctx`'s API.
        self._max_iterations = _max_iterations
        # Read when a callback asks, so a payload that does not parse fails that callback only.
        # Experimental, so `experimental.agent_settings(ctx)` serves them, not a public attribute.
        self._agent_settings = _agent_settings

    @property
    def session(self) -> CallbackSession:
        """The session the callback runs in."""
        return self._session

    @property
    def sandbox(self) -> HookSandbox:
        """The session's sandbox, to run commands and read and write files.

        ``await ctx.sandbox.execute(command, cwd=None, timeout_seconds=None, env=None)`` runs a command
        once and returns a :class:`SandboxExecutionResult`.
        ``await ctx.sandbox.read_file(path, max_bytes=1048576)`` returns a file's bytes. A relative
        ``path`` is under the workspace. ``MistralSandbox`` reads any absolute path in its container.
        ``LocalDockerSandbox``, ``DangerousLocalSandbox`` and ``BashkitSandbox`` read only files in the
        workspace or in the hook files' folder: another path, such as ``/tmp/report.txt``, raises
        ``ValueError`` (``FileNotFoundError`` on ``BashkitSandbox``). A file larger than ``max_bytes``
        raises an error, and a missing one raises ``FileNotFoundError``.
        ``await ctx.sandbox.write_file(name, content)`` writes bytes to a file in a folder the
        sandbox keeps for hook files, outside the workspace, and returns its path. An absolute
        ``name``, or one that leaves that folder, raises ``ValueError``. In a sandbox hook of an agent
        that ``agents serve`` or ``agents deploy`` runs, ``content`` must be UTF-8 text and the
        request, path included, must fit in 1 MiB of JSON.
        Each method raises ``RuntimeError`` when the session has no sandbox that runs commands, and
        ``ctx.sandbox.is_executable`` says whether it has one. ``experimental.sandbox_exists(ctx)`` says
        whether that sandbox exists now: while it does not, any use of ``ctx.sandbox`` creates it.
        """
        return self._sandbox


class HookSessionSender(Protocol):
    """Send a hook's Session API calls to its own Session, on the host the hook runs on."""

    async def send_context(
        self, *, session_id: str, turn_id: str, idempotency_key: str, context: list[ContentBlock]
    ) -> None:
        """Send one context-only ``turn/steer`` naming the hook's turn ``turn_id``."""
        ...

    async def upsert_instructions(self, *, session_id: str, idempotency_key: str, key: str, content: str) -> None:
        """Send one ``instructions/upsert``."""
        ...

    async def delete_instructions(self, *, session_id: str, idempotency_key: str, key: str) -> None:
        """Send one ``instructions/delete``."""
        ...


class _HookSessionScope:
    """The sender of one Hook call. A task the Hook starts copies the scope, so ending the call empties it."""

    def __init__(self, sender: HookSessionSender) -> None:
        self.sender: HookSessionSender | None = sender


# Set by the host around a Hook call: the Hook sends through the Session API of the host it runs on.
# This keeps the Hook decoupled from the Session API: a Hook holds no transport, and the API has no Hook-specific call.
_hook_session_scope: contextvars.ContextVar[_HookSessionScope | None] = contextvars.ContextVar(
    "_hook_session_scope", default=None
)


@contextlib.contextmanager
def hook_session_sender(sender: HookSessionSender) -> Iterator[None]:
    """Let the Hooks called in this block call their Session with ``sender``, until the block ends."""

    scope = _HookSessionScope(sender)
    token = _hook_session_scope.set(scope)
    try:
        yield
    finally:
        scope.sender = None
        _hook_session_scope.reset(token)


_INSTRUCTIONS_KEY: TypeAdapter[str] = TypeAdapter(InstructionsKey)
_INSTRUCTIONS_CONTENT: TypeAdapter[str] = TypeAdapter(InstructionsContent)


class HookSessionClient:
    """What a hook uses to talk to the session it runs in: ``experimental.hook_session_client(ctx)``."""

    def __init__(self, session_id: str, turn_id: str, hook_call_id: str | None) -> None:
        self._session_id = session_id
        self._turn_id = turn_id
        self._hook_call_id = hook_call_id
        self._sent = 0

    async def send_message(self, *, context: str | Sequence[ContentBlock]) -> None:
        """Send the model context that no user wrote and no transcript shows.

        The session takes it at once, even when the hook
        raises afterwards. The model reads it before its next call in the turn: from
        ``pre_agent_turn``, before the user's message; from any other point, after what the model has
        read so far. When the turn ends first, the next turn's first model call reads it: it never
        starts or extends a turn, so a ``post_agent_turn`` hook that sends it starts none. A retried
        hook call does not send it twice, as long as it sends the same context in the same order.
        Write it as a full statement of the current state: the model keeps every message until a
        compaction summarizes them. For text the model must keep following, use ``upsert_instructions``.

        Raises ``RuntimeError`` when the session refuses it, as a subagent's session does, or, on a
        deployed agent, when the Agents API does not answer in time. It also raises it once the hook
        call has returned, as in a task the hook started.

        Args:
            context: The text, or the content blocks, the model reads.
        """

        send, idempotency_key = self._next_call()
        blocks: list[ContentBlock] = [TextContentBlock(text=context)] if isinstance(context, str) else list(context)
        await send.send_context(
            session_id=self._session_id, turn_id=self._turn_id, idempotency_key=idempotency_key, context=blocks
        )
        # Neither the session history nor its events show the context: this line is its only trace.
        logger.info(
            "Hook context sent to session %s: %d content blocks, idempotency key %s",
            self._session_id,
            len(blocks),
            idempotency_key,
        )

    @public_errors
    async def upsert_instructions(self, key: str, content: str) -> None:
        """Set the instructions held under ``key`` in the hook's session, as ``Session.upsert_instructions`` does.

        The model reads them at its next call: from ``pre_agent_turn``, before the user's message. When
        ``key`` held text, the model reads that the earlier text no longer applies, and after a compaction it
        keeps each key once, with its newest text. A retried hook call does not apply a change twice, as long
        as it makes the same calls in the same order.

        Raises ``ValueError`` for a key or text the session refuses, before anything is sent, and
        ``agents.SessionInstructionsRejectedError`` when the instructions do not fit the room the session
        gives them. Raises ``RuntimeError`` when the session refuses them for another reason, as a subagent's
        session does, when a deployed agent's Agents API does not answer in time, and once the hook call has
        returned.

        Args:
            key: 1 to 128 letters, digits, ``.``, ``_``, ``:`` or ``-``, not starting with ``core.`` or
                ``core:`` in any letter case. The model sees it.
            content: The text, which must not be blank.
        """

        _check_instructions(key=key, content=content)
        send, idempotency_key = self._next_call()
        await send.upsert_instructions(
            session_id=self._session_id, idempotency_key=idempotency_key, key=key, content=content
        )

    @public_errors
    async def delete_instructions(self, key: str) -> None:
        """Delete the instructions held under ``key`` in the hook's session: the model reads that they no longer apply.

        A key that holds no instructions changes nothing. It raises what ``upsert_instructions`` raises.

        Args:
            key: The key the instructions are held under.
        """

        _check_instructions(key=key)
        send, idempotency_key = self._next_call()
        await send.delete_instructions(session_id=self._session_id, idempotency_key=idempotency_key, key=key)

    def _next_call(self) -> tuple[HookSessionSender, str]:
        scope = _hook_session_scope.get()
        if scope is None or self._hook_call_id is None:
            raise RuntimeError("Only a hook that the session calls can call its session")
        send = scope.sender
        if send is None:
            raise RuntimeError("The hook call has returned: it can no longer call its session")
        self._sent += 1
        # Derived from the Hook call, so a retried call sends under the same keys.
        return send, f"hook:{self._hook_call_id}:{self._sent}"


def _check_instructions(*, key: str, content: str | None = None) -> None:
    try:
        _INSTRUCTIONS_KEY.validate_python(key)
        if content is not None:
            _INSTRUCTIONS_CONTENT.validate_python(content)
    except ValidationError as error:
        raise ValueError(f"invalid instructions {key!r}: {error.errors()[0]['msg']}") from None


# What a Hook call shows the user, each kind numbered on its own.
type _HookOutput = Literal["progress", "notice"]


class HookCallbackContext(CallbackContext):
    """What a hook method gets as `ctx`: the session it runs in and the session's sandbox."""

    def __init__(
        self,
        session: CallbackSession,
        sandbox: HookSandbox | None = None,
        *,
        _max_iterations: int | None = None,
        _hook_call_id: str | None = None,
        _agent_settings: Callable[[], AgentSettings] | None = None,
    ) -> None:
        super().__init__(session, sandbox, _max_iterations=_max_iterations, _agent_settings=_agent_settings)
        # Experimental, so `experimental.hook_session_client(ctx)` serves it, not a public attribute.
        self._session_client = HookSessionClient(session.id, session.turn_id, _hook_call_id)
        self._hook_call_id = _hook_call_id
        self._outputs: Counter[_HookOutput] = Counter()

    def _next_key(self, kind: _HookOutput) -> str | None:
        """The key of the call's next output of ``kind``: derived from the Hook call, so a retried call shows the same
        outputs."""
        if self._hook_call_id is None:
            return None
        self._outputs[kind] += 1
        return f"{self._hook_call_id}:{self._outputs[kind]}"


def sandbox_exists(ctx: CallbackContext) -> bool:
    """Return whether the session has a sandbox now, from the ``ctx`` a tool or a hook got.

    A deployed agent's ``MistralSandbox`` is created on its first use. The sandbox does not exist until
    then, nor once the session knows it freed it while idle or lost it; an idle ``BlokhusSandbox`` is paused
    instead, and still exists. A sandbox lost since its last use counts as existing until a use fails.
    While it does not exist, any use of ``ctx.sandbox`` creates it, so a hook that only inspects the sandbox
    already there, such as one that lists its processes, checks this first. Experimental: when the session
    counts a sandbox as gone may change.

    Args:
        ctx: The context the tool or the hook method got.
    """
    if not isinstance(ctx, CallbackContext):
        raise TypeError(f"sandbox_exists() takes a tool's or a hook's ctx, not {type(ctx).__name__}")
    return ctx.sandbox._exists()


def hook_session_client(ctx: HookCallbackContext) -> HookSessionClient:
    """Return the client a hook uses to send the model context and set instructions, from the ``ctx`` its method got.

    A sandbox lifecycle hook's context has none: it raises ``TypeError``.

    Args:
        ctx: The context the hook method got.
    """
    if not isinstance(ctx, HookCallbackContext):
        raise TypeError(f"hook_session_client() takes a hook method's ctx, not {type(ctx).__name__}")
    return ctx._session_client


# The ids of the context a direct call of a tool gets when it passes none.
_LOCAL = "local"


class ToolCallbackContext(CallbackContext):
    """What a tool gets as its first, positional-only parameter: the session, its sandbox and the call.

    A tool takes it by type, under any name: ``def search(ctx: agents.ToolCallbackContext, /, query: str)``.
    The model never sees it. A direct call can pass ``ToolCallbackContext.local()``, or leave it out to
    get that local context. A client tool's answer gets it too, with no sandbox, so the methods of
    ``ctx.sandbox`` raise ``RuntimeError``, as ``update_result`` does.
    """

    def __init__(
        self,
        session: CallbackSession,
        sandbox: HookSandbox | None = None,
        *,
        tool_call_id: str,
        _agent_settings: Callable[[], AgentSettings] | None = None,
    ) -> None:
        super().__init__(session, sandbox, _agent_settings=_agent_settings)
        self._tool_call_id = tool_call_id
        # The running call's own reporter: a context built here has none, so its updates do nothing.
        self._result_reporter: ActionResultReporter | None = None
        self._client_tool_answer = False

    @classmethod
    def _for_running_call(
        cls,
        session: CallbackSession,
        sandbox: HookSandbox | None,
        *,
        tool_call_id: str,
        result_reporter: ActionResultReporter | None,
        agent_settings: Callable[[], AgentSettings] | None = None,
    ) -> "ToolCallbackContext":
        """The context of the call the session runs now, with that call's partial result reporter."""
        context = cls(session, sandbox, tool_call_id=tool_call_id, _agent_settings=agent_settings)
        context._result_reporter = result_reporter
        return context

    @classmethod
    def _for_client_tool_answer(cls, session: CallbackSession, *, tool_call_id: str) -> "ToolCallbackContext":
        """The context of a client tool's answer, which runs in the application, not in a running call."""
        context = cls(session, tool_call_id=tool_call_id)
        context._client_tool_answer = True
        return context

    @property
    def tool_call_id(self) -> str:
        """The ID of the model's call to the tool, as in the session's tool call entry."""
        return self._tool_call_id

    async def update_result(self, result: object) -> None:
        """Show the session's clients this call's result so far, while the tool runs.

        ``result`` is of the kind the tool returns, such as a status line or the output so far for a
        tool that returns text. Each update replaces the previous one as the ``result`` of the call's
        tool result entry; the tool's return then gives the final result. The model reads only the
        final result, and an update is not checked against the tool's ``output_schema``.

        Only the context the session gave the running call updates its result: with
        ``ToolCallbackContext.local()``, or in a tool you call directly, it does nothing. Publishing never
        fails the tool: an update the session cannot publish, or one made after the call ended, is dropped.
        Each update is sent whole, so keep it small.

        Args:
            result: The result so far, of a type the tool may return.

        Raises:
            ValueError: ``result`` is not a value a tool may return, or is an error result.
            RuntimeError: The context is a client tool answer's, which has no running call to update.
        """
        from mistralai.vibe_agents.sdk.assembly import tool_results  # noqa: PLC0415

        if self._client_tool_answer:
            raise RuntimeError(
                "A client tool's answer has no running call whose result it could update: return the answer."
            )
        partial = tool_results.to_provided_tool_result(result, result_schema=None)
        if not isinstance(partial, ProvidedToolInvocationSucceeded):
            raise ValueError("A partial result cannot be an error: raise or return the error when the tool ends.")
        if self._result_reporter is not None:
            await self._result_reporter.update(partial)

    @classmethod
    def local(cls) -> "ToolCallbackContext":
        """A context for a call outside any session: every ID is ``"local"`` and the sandbox is unbound."""
        return cls(CallbackSession(id=_LOCAL, turn_id=_LOCAL), tool_call_id=_LOCAL)


SKILL_ENTRY_FILE = "SKILL.md"


class LocalSkillFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str = Field(min_length=1)
    """The file's path in the skill folder, such as ``SKILL.md`` or ``scripts/run.sh``."""
    content_base64: str
    """The file's bytes, base64-encoded."""
    executable: bool = False
    """Whether the file is written executable, as a script is."""

    @field_validator("content_base64")
    @classmethod
    def validate_content_base64(cls, value: str) -> str:
        try:
            base64.b64decode(value.encode("ascii"), validate=True)
        except (ValueError, UnicodeEncodeError) as exc:
            raise ValueError("content_base64 must be valid base64") from exc
        return value


# Windows has no executable bit: os.access(X_OK) is true for every file there, so a script is
# recognized by its shebang instead.
_HAS_EXECUTABLE_BIT = os.name != "nt"


def _is_executable(path: Path) -> bool:
    if _HAS_EXECUTABLE_BIT:
        return os.access(path, os.X_OK)
    with path.open("rb") as handle:
        return handle.read(2) == b"#!"


class LocalSkillBundle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    files: list[LocalSkillFile] = Field(default_factory=list)
    """The skill's files, its ``SKILL.md`` among them."""
    # The folder `from_directory` read, so the agent's settings can name the skill instead of carrying its files.
    _directory: Path | None = PrivateAttr(default=None)

    @classmethod
    def from_directory(cls, path: str | Path) -> Self:
        """Bundle a skill directory: its SKILL.md and every asset beside it.

        Args:
            path: The skill folder, which holds a ``SKILL.md``.
        """

        root = Path(path)
        if not (root / SKILL_ENTRY_FILE).is_file():
            raise ValueError(f"{root} is not a skill directory: it has no {SKILL_ENTRY_FILE}.")
        files: list[LocalSkillFile] = []
        for entry in sorted(root.rglob("*")):
            if entry.is_dir():
                continue
            if entry.is_symlink() or not entry.is_file():
                raise ValueError(f"skill files must be regular files: {entry}")
            files.append(
                LocalSkillFile(
                    path=entry.relative_to(root).as_posix(),
                    content_base64=base64.b64encode(entry.read_bytes()).decode("ascii"),
                    executable=_is_executable(entry),
                )
            )
        bundle = cls(files=files)
        # Not resolved: a symlinked folder keeps the name that the agent's code gives it.
        bundle._directory = Path(os.path.abspath(root))
        return bundle


type HarnessSkill = LocalSkillBundle | RegistrySkill


def local_skill_reference(bundle: LocalSkillBundle) -> tuple[Path, str] | None:
    """The ``skills/`` folder that holds the bundle's folder, and the bundle's ``directory`` in the agent's settings.

    ``None`` for a bundle that ``from_directory`` did not read from a folder of a ``skills/`` folder, or from one
    whose name a ``directory`` cannot hold: the settings cannot name it. Only the parent folder's name is checked, not
    where that folder is.
    """

    directory = bundle._directory
    if directory is None or directory.parent.name != LOCAL_SKILLS_FOLDER:
        return None
    reference = f"{LOCAL_SKILLS_FOLDER}/{directory.name}"
    if SKILL_DIRECTORY.fullmatch(reference) is None:
        return None
    return directory.parent, reference


class SerializedUnifiedObject(BaseModel):
    """The saved form of a hook or sandbox: its type, and the JSON data it keeps across turns."""

    # The outermost model being validated decides whether an error prints its input. Restored state
    # can carry a secret origin whose `ref` is a secret pasted by mistake, so this one must hide it.
    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    type: str
    """The type that rebuilds the value, as ``module:QualifiedName``."""
    state: dict[str, JsonValue]
    """The value's saved data: a hook's fields, or what a sandbox hook's
    ``SandboxHook.to_unified_state()`` returns."""
    # A Sandbox's network and header binding travel beside its type-owned state, so no sandbox type,
    # built-in or custom, has to serialize them itself.
    sandbox_policy: SandboxPolicy | None = None


# The policy of the Sandbox that deserialize_unified is rebuilding, which Sandbox.__init__ takes
# in place of its arguments: from_unified_state rebuilds only the type-owned state.
_restored_sandbox_policy: contextvars.ContextVar[tuple[str, SandboxPolicy] | None] = contextvars.ContextVar(
    "_restored_sandbox_policy", default=None
)


class UnifiedSerializable:
    """Small registry-backed serialization contract for Unified Harness authoring."""

    _unified_types: ClassVar[dict[str, type["UnifiedSerializable"]]] = {}

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        UnifiedSerializable._unified_types[unified_type_key(cls)] = cls

    def to_unified_state(self) -> dict[str, JsonValue]:
        """Return the state needed to rebuild this value."""

        return {}

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        """Rebuild a value from state emitted by ``to_unified_state``.

        Args:
            state: The state that ``to_unified_state()`` returned.
        """

        if state:
            raise TypeError(f"{cls.__name__} must override from_unified_state for non-empty state")
        return cls()

    def serialize_unified(self) -> dict[str, JsonValue]:
        _reject_unserialized_extension_state(self)
        return SerializedUnifiedObject(
            type=unified_type_key(type(self)),
            state=_JSON_OBJECT.validate_python(self.to_unified_state()),
        ).model_dump(mode="json")


def deserialize_unified[T: UnifiedSerializable](
    state: Mapping[str, object],
    *,
    expected: type[T],
    default_sandbox_policy: SandboxPolicy | None = None,
    saved: bool = False,
    value_type: type[UnifiedSerializable] | None = None,
) -> T:
    """Restore one registered Unified Harness authoring object.

    ``default_sandbox_policy`` stands in for a sandbox state that carries no policy, such as one an
    earlier worker serialized before a continue-as-new. ``saved`` says an earlier run saved ``state``,
    maybe an older build (Harness ADR 0050): a field this build no longer has is ignored.
    ``value_type`` rebuilds with that class rather than the one registered under the state's type
    name, for a caller that holds the object the state came from: two classes defined by the same
    function share a name, and the one registered last would win.
    """

    serialized = (
        validate_saved_state(SerializedUnifiedObject, state) if saved else SerializedUnifiedObject.model_validate(state)
    )
    if value_type is None:
        value_type = UnifiedSerializable._unified_types.get(serialized.type)
    if value_type is None:
        raise TypeError(f"Unified Harness authoring type {serialized.type!r} is not registered")
    policy = serialized.sandbox_policy or default_sandbox_policy
    token = _restored_sandbox_policy.set(None if policy is None else (serialized.type, policy))
    try:
        restored = value_type.from_unified_state(serialized.state)
    finally:
        _restored_sandbox_policy.reset(token)
    if policy is not None and isinstance(restored, Sandbox) and getattr(restored, "_policy", None) != policy:
        raise TypeError(f"{type(restored).__name__}.from_unified_state must build the sandbox through its constructor")
    if not isinstance(restored, expected):
        raise TypeError(f"Unified state rebuilt {type(restored).__name__}; expected {expected.__name__}")
    return cast(T, restored)


def unified_type_key(value_type: type[object]) -> str:
    return f"{value_type.__module__}:{value_type.__qualname__}"


def _snapshot(value: object) -> object:
    """A deep copy of a constructor argument, or the argument itself when it cannot be copied.

    A JSON value always copies; one that does not is not JSON, and serialization refuses it.
    """

    try:
        return deepcopy(value)
    except Exception:  # noqa: BLE001 - an uncopyable argument must not break constructing the Hook
        return value


def replays_constructor_arguments(value_type: type[UnifiedSerializable]) -> bool:
    """Whether ``value_type`` is rebuilt from its recorded constructor arguments."""

    return issubclass(value_type, SandboxHook) and value_type.to_unified_state is SandboxHook.to_unified_state


# Values compared by value: JSON data, and the sets and tuples a constructor commonly derives from it.
_PLAIN_DATA: TypeAdapter[object] = TypeAdapter(
    JsonValue | frozenset[JsonValue] | set[JsonValue] | tuple[JsonValue, ...]
)


def _same_attributes(value: SandboxHook, rebuilt: SandboxHook) -> bool:
    authored, restored = _authored_attributes(value), _authored_attributes(rebuilt)
    return authored.keys() == restored.keys() and all(
        _same_attribute(authored[name], restored[name]) for name in authored
    )


def _authored_attributes(value: SandboxHook) -> dict[str, object]:
    return {name: field for name, field in vars(value).items() if name != "_constructor_arguments"}


_CONTAINERS = (list, tuple, dict, set, frozenset)


def _same_attribute(authored: object, rebuilt: object) -> bool:
    """Whether a rebuilt attribute holds what the authored one does.

    Plain data, such as a counter, and a value whose type defines equality, such as a generated
    ``UUID``, must be equal. An object that compares by identity, such as a client built from a URL,
    is never equal to a correct rebuild of it, so its type alone shows it was rebuilt; so does a
    container of such objects.
    """

    try:
        return _PLAIN_DATA.validate_python(authored, strict=True) == _PLAIN_DATA.validate_python(rebuilt, strict=True)
    except ValueError:
        pass
    if type(authored) is not type(rebuilt):
        return False
    if isinstance(authored, _CONTAINERS) or type(authored).__eq__ is object.__eq__:
        return True
    try:
        return bool(authored == rebuilt)
    except Exception:  # noqa: BLE001 - equality without a truth value, such as an array's, says nothing
        return True


class Hook(stateful.StatefulModel):
    """Code that runs at points of the agent loop: before and after each turn, model call and tool call.

    Override the points you need; returning ``None`` continues unchanged. A hook is a Pydantic
    model. Its fields are its state: the session keeps their values and every call starts from the
    values the last successful call left. Anything else the hook holds, such as a client, is a
    ``PrivateAttr``, which is never saved. ``__init__`` runs only when you build the hook: each call
    starts from a copy.

    A saved value records its class, and the SDK finds the class again among the modules already
    loaded. Loading a value never imports a module. Define every hook class, and the class of every
    hook kept in a field, at module level, in a module your agent's module imports. Otherwise,
    creating a session fails. Keep hooks held in a field in a list or a tuple. A set raises
    ``SdkError``.

    A field with an alias, such as ``max_calls: int = Field(0, alias="maxCalls")``, takes its name
    when you build the hook, ``Budget(max_calls=5)``, and its alias in the saved value. To build the
    hook by alias too, set ``validate_by_alias=True`` in ``model_config``. Pydantic's own
    ``model_validate`` reads a hook by field name, so it does not load the saved value of a hook
    with an aliased field.

    Args:
        tools: The tools that the hook adds to the agent's tools.
        match_tools: Experimental. The tool IDs whose calls run ``pre_tool_call`` and ``post_tool_call``,
            such as ``["client.refund"]``, or whole namespaces, such as ``["github.*"]``; ``None``, the
            default, runs them for every call. Warns ``ExperimentalWarning`` the first time it is given.
    """

    _tools: tuple[HarnessTool, ...] = PrivateAttr(default=())
    _match_tools: tuple[str, ...] | None = PrivateAttr(default=None)

    def __init__(
        self,
        *,
        tools: Sequence[HarnessTool | tool_authoring.ClientTool[..., Any]] = (),
        match_tools: Annotated[Sequence[str] | None, EXPERIMENTAL] = None,
        **data: Any,
    ) -> None:
        # An old Hook may set attributes before it calls this; Pydantic would drop them.
        early = {} if hasattr(self, "__pydantic_fields_set__") else dict(self.__dict__)
        super().__init__(**data)
        self.__dict__.update(early)
        self._tools = tuple(tool_authoring.declared_tool(tool) for tool in tools)
        self._match_tools = checked_match_tools(match_tools, owner=f"Hook {type(self).__qualname__}")
        if match_tools is not None:
            warn_experimental("match_tools=", stacklevel=2)

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        super().__pydantic_init_subclass__(**kwargs)
        # A field, a ClassVar or a property of that name would all hide Hook.match_tools and skip its checks.
        if "match_tools" in cls.model_fields or "match_tools" in cls.__dict__:
            raise SdkError(
                f"Hook {cls.__qualname__} declares match_tools, which hides Hook.match_tools: "
                f"pass it when you build the hook instead, {cls.__qualname__}(match_tools=['client.my_tool'])"
            )
        init = cls.__dict__.get("__init__")
        if init is not None:
            cls.__init__ = _finish_old_init(init)  # type: ignore[method-assign]
        defined = [name for name in ("to_unified_state", "from_unified_state") if name in cls.__dict__]
        if defined:
            stateful.warn_deprecated(
                f"Hook {cls.__qualname__} defines {' and '.join(defined)}, which Hook no longer has: "
                "declare its state as a field or a PrivateAttr; nothing calls these methods."
            )

    def _set_undeclared(self, name: str, value: Any) -> None:
        cls = type(self)
        if cls.model_fields:
            # Each call runs on a copy rebuilt from the fields, so the attribute would be lost.
            super()._set_undeclared(name, value)
        if (cls, name) not in _WARNED_UNDECLARED:
            _WARNED_UNDECLARED.add((cls, name))
            stateful.warn_deprecated(
                f"Hook {cls.__qualname__} sets the undeclared attribute {name!r}: declare it as a field "
                "or PrivateAttr. Undeclared attributes are never saved: all Sessions of a process share them, or a "
                "call loses them when it ends, and a Workflow agent rejects a Hook that has them when it starts."
            )
        object.__setattr__(self, name, value)

    # Compared and hashed by identity, not by field values, so a Hook can be a set member or dict key.
    def __eq__(self, other: object) -> bool:
        return self is other

    def __hash__(self) -> int:
        return object.__hash__(self)

    @property
    def tools(self) -> Sequence[HarnessTool]:
        """The tools that the hook adds to the agent's tools."""
        return tuple(self._tools)

    @property
    def match_tools(self) -> Annotated[tuple[str, ...] | None, Field(json_schema_extra=EXPERIMENTAL)]:
        """Experimental. The tool IDs whose calls run ``pre_tool_call`` and ``post_tool_call``; ``None`` for
        every call. Warns ``ExperimentalWarning`` on first use.

        Set it when you build the hook: ``DryRunRefunds(match_tools=["client.refund"])``. Each entry is
        a tool ID, as ``PreToolCall.tool_id`` gives it, such as ``"client.refund"`` or
        ``"file_system.bash"``, or a whole namespace, such as ``"github.*"``. A call to any other tool
        runs neither point, and on a deployed agent the hook adds no step to the call. The other
        points run as before. A guardrail runs for every tool call: ``agents.Agent(guardrails=...)``
        raises ``agents.SdkError`` for a hook that sets it.
        """
        warn_experimental("Hook.match_tools", stacklevel=2)
        return self._match_tools

    async def pre_agent_turn(
        self,
        ctx: HookCallbackContext,
        request: hooks.PreAgentTurn,
    ) -> PreAgentTurnHookContinue | PreAgentTurnHookSkip | hooks.HookDecision | None:
        """Runs before each turn, with the user's message in ``request.user_content``.

        The context the turn reads first, such as a child's result, is in
        ``request.context_messages``, which the hook cannot change. A turn that context starts,
        such as a subagent's result or context sent alone, also runs this hook: ``request.input_kind`` is
        then ``"context"`` and ``request.user_content`` is empty. Content the hook returns for it
        joins the turn as context, after the context it started on.

        Return ``hook.PreAgentTurnHookContinue`` to send other content, such as
        ``[*request.user_content, agents.TextContentBlock(text="...")]``, or ``agents.skip`` or
        ``hook.PreAgentTurnHookSkip`` to skip the turn.

        Args:
            ctx: The session the hook runs in and its sandbox.
            request: The turn about to run.
        """
        return PreAgentTurnHookContinue(user_content=request.user_content)

    async def post_agent_turn(
        self,
        ctx: HookCallbackContext,
        result: hooks.PostAgentTurn,
    ) -> PostAgentTurnHookAccept | PostAgentTurnHookRetry | PostAgentTurnHookReject | hooks.HookDecision | None:
        """Runs after each turn, with the model's final answer in ``result``: ``result.text``, ``result.content``.

        Return ``hook.PostAgentTurnHookAccept()`` to keep the answer, or replace its content with
        ``acceptance=hook.ReplaceAssistantContent(content=[agents.TextContentBlock(text="...")])``.
        Return ``agents.retry`` to discard the answer and call the model again with feedback, or
        ``agents.reject`` to end the turn. Each retry calls the model again, a step that counts
        against the agent's ``max_iterations``.

        Args:
            ctx: The session the hook runs in and its sandbox.
            result: The turn that ran, with the model's final answer.
        """
        return PostAgentTurnHookAccept()

    async def pre_llm_call(
        self,
        ctx: HookCallbackContext,
        invocation: hooks.PreLlmCall,
    ) -> PreLlmCallHookContinue | PreLlmCallHookSkip | hooks.HookDecision | None:
        """Runs before each model call. Return ``agents.skip`` or ``hook.PreLlmCallHookSkip`` to end the turn
        without calling the model (``stop_reason="skipped"``).

        Args:
            ctx: The session the hook runs in and its sandbox.
            invocation: The model call about to run.
        """
        return PreLlmCallHookContinue()

    async def post_llm_call(
        self,
        ctx: HookCallbackContext,
        invocation: hooks.PostLlmCall,
    ) -> PostLlmCallHookAccept | PostLlmCallHookRetry | PostLlmCallHookReject | hooks.HookDecision | None:
        """Runs after each model call, with its response in ``invocation``: ``invocation.text``,
        ``invocation.tool_calls``, ``invocation.content``.

        Return ``hook.PostLlmCallHookAccept`` to keep the response or replace its content, as
        ``hook.PostAgentTurnHookAccept`` does, ``agents.retry`` to call the model again with feedback, or
        ``agents.reject`` to end the turn.

        Args:
            ctx: The session the hook runs in and its sandbox.
            invocation: The model call that ran, with its response.
        """
        return PostLlmCallHookAccept()

    async def pre_tool_call(
        self,
        ctx: HookCallbackContext,
        call: hooks.PreToolCall,
    ) -> PreToolCallHookContinue | PreToolCallHookSkip | hooks.HookDecision | None:
        """Runs before each tool call, or only the tools ``match_tools`` names, with the call in ``call``.

        Return ``hook.PreToolCallHookContinue`` to run the tool with other ``effective_arguments``, or
        ``agents.skip`` or ``hook.PreToolCallHookSkip`` to skip the call: the model sees the reason instead.
        The history's tool call entry shows the arguments the hook set; a skipped call keeps the model's.

        Args:
            ctx: The session the hook runs in and its sandbox.
            call: The tool call about to run.
        """
        return PreToolCallHookContinue(effective_arguments=call.arguments)

    async def post_tool_call(
        self,
        ctx: HookCallbackContext,
        result: hooks.PostToolCall,
    ) -> hooks.PostToolCallHookContinue | None:
        """Runs after each tool call, or only the tools ``match_tools`` names, with the call and its result, an
        ``agents.ToolResult``, in ``result``.

        Return ``hook.PostToolCallHookContinue`` with another ``tool_result`` to change what the model gets,
        such as ``agents.ToolResult(content=[agents.TextContentBlock(text="...")])``.

        Args:
            ctx: The session the hook runs in and its sandbox.
            result: The tool call that ran, with its result.
        """
        return hooks.PostToolCallHookContinue(tool_result=result.tool_result)


#: The points of the agent loop a ``Hook`` subclass overrides: the ones the runtime calls.
HOOK_POINTS: tuple[WorkflowHookPoint, ...] = get_args(WorkflowHookPoint.__value__)


_TOOL_CALL_POINTS = ("pre_tool_call", "post_tool_call")


def checked_match_tools(value: Sequence[str] | None, *, owner: str) -> tuple[str, ...] | None:
    """``value`` as a tuple of tool IDs or ``namespace.*``; raises ``SdkError`` for one no call could match."""

    if value is None:
        return None
    label = f"{owner} match_tools"
    # A lone string is a sequence of its letters: refuse it rather than match one-letter IDs.
    if isinstance(value, str) or not isinstance(value, Sequence):
        raise SdkError(f"{label} must be a list of tool IDs, such as ['client.refund']")
    entries = tuple(value)
    if not entries:
        raise SdkError(f"{label} is empty, so the hook would never run at a tool call: pass None for every call")
    for entry in entries:
        if not isinstance(entry, str):
            raise SdkError(f"{label} must hold strings, not {type(entry).__name__}")
        namespace, dot, name = entry.partition(".")
        if not dot or not namespace or not name:
            raise SdkError(
                f"{label} names {entry!r}, which is not a tool ID: a tool ID is `<namespace>.<name>`, "
                f"as PreToolCall.tool_id gives it, such as 'client.{entry}' for your own tool"
            )
        # Each part as the Runtime's ``normalize_core_tool_identifier`` leaves it: another shape never matches.
        if not core_protocol.is_programmatic_identifier(namespace):
            raise SdkError(
                f"{label} names {entry!r}: a namespace holds letters, digits, _ and $ and starts with no digit, as "
                f"PreToolCall.tool_id gives it, such as 'my_server.*' for an MCP server named 'my-server' and "
                f"'_1password.*' for one named '1password'"
            )
        # Only the built-in tools have dots in their name, such as ``builtin.auth.request_sign_in``.
        parts = name.split(".") if namespace == "builtin" else [name]
        if name != "*" and not all(core_protocol.is_programmatic_identifier(part) for part in parts):
            if "*" in name:
                raise SdkError(
                    f"{label} names {entry!r}: give an exact tool ID or a whole namespace such as 'github.*'"
                )
            raise SdkError(
                f"{label} names {entry!r}: a tool name holds letters, digits, _ and $ and starts with no digit, as "
                f"PreToolCall.tool_id gives it, such as 'my_server.fetch_data' for an MCP tool named 'fetch.data'"
            )
    if len(set(entries)) != len(entries):
        raise SdkError(f"{label} names a tool twice: {list(entries)!r}")
    return entries


def hook_match_tools(hook: Hook) -> tuple[str, ...] | None:
    """``hook``'s ``match_tools``, read without the warning the experimental property gives its authors."""

    return hook._match_tools  # noqa: SLF001


def tool_matches(match_tools: tuple[str, ...], tool_id: str) -> bool:
    """Whether a call of ``tool_id`` runs a hook whose ``match_tools`` are ``match_tools``."""

    return any(entry == tool_id or (entry.endswith(".*") and tool_id.startswith(entry[:-1])) for entry in match_tools)


def validate_hook_points(hook: Hook, *, owner: str) -> None:
    """Catch a Hook that would silently never run.

    A method marked ``@typing.override`` that overrides nothing, such as a typo'd hook point,
    raises ``TypeError``: the runtime would never call it. A Hook that overrides no hook point
    and adds no tool gets a warning, because it never runs at all.
    """
    cls = type(hook)
    label = f"{owner} {cls.__qualname__}"
    for klass in cls.__mro__:
        if klass is Hook:
            break
        for name, value in vars(klass).items():
            # `@classmethod`/`@staticmethod` above `@override` keep the marker on the wrapped function.
            function = getattr(value, "__func__", value)
            if not (getattr(value, "__override__", False) or getattr(function, "__override__", False)):
                continue
            if not any(hasattr(base, name) for base in klass.__mro__[1:]):
                raise TypeError(
                    f"{label}.{name} is marked @override but overrides nothing; "
                    f"a Hook runs only its hook points: {', '.join(HOOK_POINTS)}"
                )
    if hook_match_tools(hook) is not None and all(
        getattr(cls, point) is getattr(Hook, point) for point in _TOOL_CALL_POINTS
    ):
        raise SdkError(
            f"{label} sets match_tools but overrides neither pre_tool_call nor post_tool_call, "
            "the only points it narrows"
        )
    if not hook.tools and all(getattr(cls, point) is getattr(Hook, point) for point in HOOK_POINTS):
        logger.warning(
            "%s overrides no hook point and adds no tool, so it never runs; override one of: %s",
            label,
            ", ".join(HOOK_POINTS),
        )


_WARNED_UNDECLARED: set[tuple[type[Hook], str]] = set()


def _finish_old_init(init: Callable[..., None]) -> Callable[..., None]:
    """Wrap a Hook's own ``__init__``, so an old Hook that never calls ``super().__init__()`` still works."""

    @functools.wraps(init)
    def wrapper(self: Hook, *args: Any, **kwargs: Any) -> None:
        init(self, *args, **kwargs)
        if not hasattr(self, "__pydantic_fields_set__"):
            Hook.__init__(self)

    return wrapper


def legacy_hook_reason(hook: Hook) -> str | None:
    """Say why ``hook`` is an old-style Hook, or return ``None`` for a Hook whose state is its fields.

    An old-style Hook has no fields and sets attributes it does not declare. It runs only
    in-process, as one shared object, and nothing of it is saved.
    """

    cls = type(hook)
    undeclared = [
        name
        for name in vars(hook)
        if name not in cls.model_fields
        and not isinstance(inspect.getattr_static(cls, name, None), functools.cached_property)
    ]
    return f"it sets the undeclared attribute {undeclared[0]!r}" if undeclared else None


# Shows a step on the open sandbox progress notice, its content and the code clients may localize, and
# returns whether one is open.
type SandboxProgressStep = Callable[[str, str | None], Awaitable[bool]]


class SandboxCallbackContext:
    """Context a sandbox hook receives in ``on_create`` and ``on_destroy``."""

    def __init__(
        self,
        sandbox: HookSandbox,
        *,
        _agent_settings: Callable[[], AgentSettings] | None = None,
        _progress: SandboxProgressStep | None = None,
    ) -> None:
        self._sandbox = sandbox
        self._agent_settings = _agent_settings
        self._progress = _progress

    @property
    def sandbox(self) -> HookSandbox:
        """The sandbox, to run commands and read and write files in it."""
        return self._sandbox


def agent_settings(ctx: CallbackContext | SandboxCallbackContext) -> AgentSettings:
    """Return the settings of the agent the Session runs, from the ``ctx`` a tool or a hook got.

    The settings are the agent's after the Session's own changes: a Session that sets
    ``agent.environment.header_bindings`` replaces the agent's bindings, and one that sets
    ``agent.model`` or ``agent.reasoning_effort`` replaces the agent's. A subagent gets its root
    Session's sandbox, and its own model and reasoning effort. Experimental: the settings hold only
    the model, the reasoning effort, the kind of the sandbox and the bindings of a Mistral sandbox
    other than an ``agents.HeaderBinding`` for now, and more fields come. A sandbox hook's ``ctx``
    gets only the sandbox's kind and bindings, without the model or the reasoning effort.

    Raises ``RuntimeError`` for a context that runs outside a Session's tool or hook call, such as a
    client tool's answer, an approval callback or ``ToolCallbackContext.local()``.

    Args:
        ctx: The context the tool, the hook method or the sandbox hook got.
    """
    if not isinstance(ctx, CallbackContext | SandboxCallbackContext):
        raise TypeError(f"agent_settings() takes a tool's or a hook's ctx, not {type(ctx).__name__}")
    if ctx._agent_settings is None:
        raise RuntimeError("agent_settings() needs the ctx of a tool or a hook that runs in a Session")
    return ctx._agent_settings()


class SandboxHook(UnifiedSerializable):
    """Code that runs when the sandbox is created and when the session closes.

    ``on_create`` and ``on_destroy`` may declare session inputs with
    ``Annotated[T, agents.Depends()]`` parameters, like tools and hooks.

    On a deployed agent, ``on_create`` and ``on_destroy`` run in the agent loop: use ``ctx.sandbox``
    for commands and files, and ``agents.now()`` and ``agents.sleep()`` for time.

    The arguments a subclass is constructed with are recorded, so a deployed agent rebuilds the
    sandbox hook with the same arguments. They must be JSON values. A subclass that writes its own
    ``to_unified_state`` and ``from_unified_state`` replaces this contract.
    """

    #: Whether the hook changes state outside the workspace that the host would keep, such as the
    #: user's global git configuration. ``DangerousLocalSandbox`` runs on the host and refuses it.
    _changes_host_state: ClassVar[bool] = False
    _constructor_arguments: tuple[tuple[object, ...], dict[str, object]] = ((), {})

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        value = super().__new__(cls)
        # A sandbox hook without a constructor of its own has no arguments to record.
        if cls.__init__ is not object.__init__:
            # A snapshot, so neither the constructor nor the caller can change what a worker replays.
            value._constructor_arguments = (
                tuple(_snapshot(argument) for argument in args),
                {name: _snapshot(argument) for name, argument in kwargs.items()},
            )
        return value

    def to_unified_state(self) -> dict[str, JsonValue]:
        """Return the arguments the sandbox hook was constructed with, which a deployed agent rebuilds it from."""
        args, kwargs = self._replayable_arguments()
        if not args and not kwargs:
            return {}
        return {"args": cast(list[JsonValue], list(args)), "kwargs": cast(dict[str, JsonValue], kwargs)}

    def _replayable_arguments(self) -> tuple[tuple[object, ...], dict[str, object]]:
        """The constructor arguments a worker replays, each checked to be a JSON value as it is.

        A value that would only become JSON by conversion, such as a tuple, is refused: the rebuilt
        value would get a different type.
        """

        args, kwargs = self._constructor_arguments
        if not args and not kwargs:
            return (), {}
        label = f"Sandbox hook {type(self).__name__}"
        try:
            bound = inspect.signature(type(self).__init__).bind(self, *args, **kwargs)
        except TypeError:
            # The constructor rejected these arguments, so the value was never built with them.
            raise TypeError(f"{label} was built with arguments its constructor rejects") from None
        replayed_args, replayed_kwargs = list(bound.args[1:]), dict(bound.kwargs)
        # Checked as replayed: one value per positional, so a ``*args`` tuple is checked item by item.
        named = [
            *(
                (self._positional_name(bound.signature, index), value)
                for index, value in enumerate(replayed_args, start=1)
            ),
            *replayed_kwargs.items(),
        ]
        for name, value in named:
            try:
                _JSON_VALUE.validate_python(value, strict=True)
            except ValueError:
                raise TypeError(
                    f"{label} cannot run on a worker: its constructor argument {name!r} "
                    f"is not a JSON value (got {type(value).__name__})"
                ) from None
        return tuple(replayed_args), replayed_kwargs

    @staticmethod
    def _positional_name(signature: inspect.Signature, index: int) -> str:
        """The parameter the ``index``-th positional (from 1, after ``self``) fills."""

        parameters = list(signature.parameters.values())[1:]
        for position, parameter in enumerate(parameters, start=1):
            if parameter.kind is inspect.Parameter.VAR_POSITIONAL:
                return f"{parameter.name}[{index - position}]"
            if position == index:
                return parameter.name
        return f"#{index}"

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        """Rebuild the sandbox hook by calling its constructor with the recorded arguments.

        Args:
            state: The state that ``to_unified_state()`` returned.
        """
        # A subclass that writes its own state but keeps this rebuilder gets the base contract's error.
        if not replays_constructor_arguments(cls):
            return super().from_unified_state(state)
        if not state:
            return cls()
        args, kwargs = state.get("args"), state.get("kwargs")
        if not isinstance(args, list) or not isinstance(kwargs, dict):
            raise TypeError(f"{cls.__name__} state does not hold its constructor arguments")
        # A subclass constructor takes its own parameters, not the base class's alone.
        return cls(*args, **cast(dict[str, Any], kwargs))

    async def on_create(self, ctx: SandboxCallbackContext) -> None:
        """Runs once when the sandbox is ready, before the agent first uses it. The default does nothing.

        Args:
            ctx: An ``agents.SandboxCallbackContext`` on the sandbox that was created.
        """
        del ctx

    async def on_destroy(self, ctx: SandboxCallbackContext) -> None:
        """Runs once when the session closes. The default does nothing.

        Args:
            ctx: An ``agents.SandboxCallbackContext`` on the session's sandbox, as the session closes.
        """
        del ctx


SANDBOX_ACCESS_LEVELS: tuple[SandboxAccess, ...] = ("none", "files", "full")


def access_covers(supported: SandboxAccess, requested: SandboxAccess) -> bool:
    """Whether a sandbox that serves ``supported`` can give ``requested``: each level includes the lower ones."""

    return SANDBOX_ACCESS_LEVELS.index(requested) <= SANDBOX_ACCESS_LEVELS.index(supported)


class Sandbox(UnifiedSerializable):
    """The options every sandbox takes: network, secrets, hooks and the tools the model gets.

    ``access`` sets the sandbox tools the model gets: ``"files"`` gives the file tools,
    ``"full"`` adds bash, and ``"none"`` gives neither while tools, hooks and skills
    still use the sandbox. ``None`` gives every level the sandbox supports. A sandbox type declares
    in ``supported_access`` the widest level it serves, and its constructor refuses a wider one.

    ``network`` sets the outbound connections the sandbox can open, and defaults to
    ``Network.none()``. ``header_bindings`` lists the secrets the sandbox gets on those connections. A
    sandbox type declares in ``supported_network`` and ``supported_header_bindings`` what it can
    enforce, and its constructor refuses the rest.

    Args:
        network: The outbound connections the sandbox can open. Defaults to ``Network.none()``.
        header_bindings: The secrets the sandbox gets on those connections.
        hooks: Sandbox hooks, which run when the sandbox is created and when the session closes.
        access: The sandbox tools the model gets: ``"full"``, ``"files"`` or ``"none"``. ``None`` gives
            every level the sandbox supports.
    """

    supported_network: ClassVar[tuple[NetworkMode, ...]] = ()
    """The ``network`` modes that the sandbox type can enforce, such as ``("none", "all")``."""
    supported_header_bindings: ClassVar[tuple[type[BaseModel], ...]] = ()
    """The ``header_bindings`` types that the sandbox type serves."""
    supported_access: ClassVar[SandboxAccess] = "full"
    """The widest ``access`` level that the sandbox type serves."""
    delete_on_cleanup: bool = True
    """Whether the sandbox is deleted when the session closes."""
    supports_background_processes: bool = False
    """Whether the model can keep commands running in the background, through the built-in ``process`` tools."""
    _supports_python = True
    # Whether a root Session checkpoints a sandbox of this type when its host gives no lifecycle.
    _checkpoints_by_default: ClassVar[bool] = False
    _hooks: Sequence[SandboxHook] = ()
    # The access level reaches the Harness through AgentConfig.sandbox_access, so the unified
    # sandbox state, which only rebuilds the sandbox driver, does not carry it.
    _access: SandboxAccess | None = None

    def __init__(
        self,
        *,
        network: Network | None = None,
        header_bindings: Sequence[SandboxHeaderBinding] = (),
        hooks: Sequence[SandboxHook] = (),
        access: SandboxAccess | None = None,
    ) -> None:
        if access is not None and access not in SANDBOX_ACCESS_LEVELS:
            raise ValueError(f"Sandbox access must be one of {SANDBOX_ACCESS_LEVELS}, not {access!r}")
        self._check_access(access)
        restored = _restored_sandbox_policy.get()
        if restored is not None and restored[0] == unified_type_key(type(self)):
            # Consumed once, by the sandbox of the restored type: one that from_unified_state builds
            # on the side, before or after it, keeps its own policy.
            _restored_sandbox_policy.set(None)
            policy = restored[1]
        else:
            policy = SandboxPolicy(network=network or Network.none(), header_bindings=tuple(header_bindings))
        self._check_policy(policy)
        self._policy = policy
        self._hooks = tuple(hooks)
        # The Harness resolves None to the widest level its Host serves, so a narrower sandbox resolves it here.
        self._access = access if access is not None or self.supported_access == "full" else self.supported_access

    @property
    def _acts_for_session_user(self) -> bool:
        """Whether the sandbox borrows the session user's identity at create, so the agent must run on behalf of
        that user (``requires_on_behalf_of``). Off unless a sandbox type declares it, such as a Blokhus sandbox that
        mounts the user's volumes."""
        return False

    def _check_access(self, access: SandboxAccess | None) -> None:
        name = type(self).__name__
        supported = self.supported_access
        if supported not in SANDBOX_ACCESS_LEVELS:
            raise ValueError(f"{name}.supported_access must be one of {SANDBOX_ACCESS_LEVELS}, not {supported!r}")
        if access is not None and not access_covers(supported, access):
            raise ValueError(f"{name} supports access up to {supported!r}, not {access!r}")

    def _check_policy(self, policy: SandboxPolicy) -> None:
        name = type(self).__name__
        mode = policy.network.mode
        if mode not in self.supported_network:
            if not self.supported_network:
                raise ValueError(f"{name} declares no network policy it can enforce; set {name}.supported_network")
            supported = " or ".join(f"network=Network.{supported}()" for supported in self.supported_network)
            raise ValueError(f"{name} does not support Network.{mode}(); pass {supported}")
        seen: set[type[object]] = set()
        for injection in policy.header_bindings:
            injection_type = type(injection)
            if not issubclass(injection_type, self.supported_header_bindings):
                raise ValueError(f"{name} does not support agents.{injection_type.__name__}")
            if injection_type is not HeaderBinding and injection_type in seen:
                raise ValueError(f"{name} accepts at most one agents.{injection_type.__name__}")
            seen.add(injection_type)
        # A binding the network cannot reach would be accepted and then never applied.
        for injection in policy.header_bindings:
            if (blocked := network_blocks(policy.network, injection)) is None:
                continue
            hints = ["network=Network.all()"] if "all" in self.supported_network else []
            if "allow" in self.supported_network and not isinstance(injection, WorkspaceHeaderBindings):
                hints.append("the hosts in Network.allow(hosts=...)")
            fix = f"pass {' or '.join(hints)}" if hints else f"{name} supports no network that reaches it"
            raise ValueError(
                f"{name}: agents.{type(injection).__name__} {blocked}, which Network.{mode}() blocks; {fix}"
            )

    @property
    def network(self) -> Network:
        return self._policy.network

    @property
    def header_bindings(self) -> tuple[SandboxHeaderBinding, ...]:
        return self._policy.header_bindings

    @property
    def secret_names(self) -> tuple[str, ...]:
        """The names of the secrets that ``header_bindings`` picks, in order and without duplicates."""

        return tuple(
            dict.fromkeys(
                injection.secret_name for injection in self.header_bindings if isinstance(injection, HeaderBinding)
            )
        )

    @property
    def secret_origins(self) -> dict[str, SecretOrigin]:
        """Where each secret that ``header_bindings`` names comes from, as the agent's ``secrets`` declare it."""
        return dict(self._policy.secret_origins)

    def _check_secret_origins(self, origins: Mapping[str, SecretOrigin]) -> None:
        """Refuse an origin that this sandbox type cannot resolve for the header binding that names it."""

        del origins

    def bind_secret_origins(self, origins: Mapping[str, SecretOrigin]) -> Self:
        """Return a copy of this sandbox that carries the origin of each secret its ``header_bindings`` names."""

        known = {**self._policy.secret_origins, **origins}
        missing = [name for name in self.secret_names if name not in known]
        if missing:
            raise ValueError(
                f"{type(self).__name__} header_bindings names undeclared secrets {missing}; declare each in "
                "Agent(secrets={name: agents.MistralSecret(...)})"
            )
        needed = {name: known[name] for name in self.secret_names}
        if needed == self._policy.secret_origins:
            return self
        self._check_secret_origins(needed)
        bound = copy(self)
        bound._policy = SandboxPolicy(
            network=self._policy.network, header_bindings=self._policy.header_bindings, secret_origins=needed
        )
        return bound

    @property
    def policy(self) -> SandboxPolicy:
        return self._policy

    def serialize_unified(self) -> dict[str, JsonValue]:
        serialized = SerializedUnifiedObject.model_validate(super().serialize_unified())
        return serialized.model_copy(update={"sandbox_policy": self._policy}).model_dump(mode="json")

    @property
    def hooks(self) -> Sequence[SandboxHook]:
        return tuple(self._hooks)

    @property
    def access(self) -> SandboxAccess | None:
        return self._access

    @property
    def is_executable(self) -> bool:
        """Whether the sandbox gets a driver that runs commands and writes and reads files.

        A sandbox that is not executable, such as ``NoSandbox``, gets no driver: no tools, hooks or files.
        """

        return True

    def _supports_files(self) -> bool:
        """Whether the SDK can write files into the sandbox and read them back, such as skill folders.

        Every driver implements ``write_files()`` and ``read_file()``, so an executable sandbox holds files.
        """

        return self.is_executable


class NoSandbox(Sandbox):
    """Run without a sandbox."""

    supported_network: ClassVar[tuple[NetworkMode, ...]] = ("none",)
    delete_on_cleanup: bool = False

    def __init__(self, *, hooks: Sequence[SandboxHook] = ()) -> None:
        super().__init__(hooks=hooks)

    @property
    def is_executable(self) -> bool:
        return False


def _image_command(sandbox: str, name: str, value: Sequence[str] | None) -> tuple[str, ...] | None:
    """`value` as a tuple; a string, which is a sequence of its characters, is refused."""
    if value is None:
        return None
    if isinstance(value, str | bytes) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{sandbox}({name}=...) takes a list of strings, such as ['/usr/bin/tini', '--']")
    return tuple(value)


# Constructor arguments of MistralSandbox that are not settings of the sandbox itself, or that no Session setting
# carries: the image's command belongs with the image the code picks.
_NOT_AUTHORED_SETTINGS = frozenset(
    {"self", "__class__", "hooks", "network", "egress", "header_bindings", "entrypoint", "cmd", "limit_runtime_memory"}
)


class MistralSandbox(Sandbox):
    """A sandbox Mistral runs for each session, on Mistral Cloud.

    The API key's user needs the ``cloud_user`` role (Mistral Cloud User). Mistral Cloud filters
    outbound traffic by IP address, so ``network`` takes ``Network.none()`` or
    ``Network.all()``. ``egress=EgressPolicy.custom(allow_cidrs=...)`` opens the listed addresses
    on top of ``Network.none()``. Sandbox Proxy serves ``header_bindings``.

    An option you leave out, except ``supports_background_processes``, ``network``, ``egress``,
    ``header_bindings``, ``entrypoint``, ``cmd``, ``limit_runtime_memory``, ``hooks`` and ``access``, reads its
    default from the environment variable ``AGENTS_SDK_MISTRAL_SANDBOX_<OPTION>``, such as
    ``AGENTS_SDK_MISTRAL_SANDBOX_INSTANCE_TYPE``.

    Args:
        image: The container image to run. Defaults to Mistral's public sandbox image.
        supports_background_processes: Whether the model can keep commands running in the background.
            Defaults to ``True`` when you leave out ``image`` and to ``False`` when you pass it.
        instance_type: The instance size, such as ``"small"``, ``"medium"``, ``"large"`` or ``"2xlarge"``.
            Defaults to ``"medium"``.
        region: The region the sandbox runs in. Defaults to ``"nl-north-1"``, the only Mistral Cloud region
            that can block traffic. On a self-hosted Cloud Runtime, defaults to ``"default"``, the region it
            creates. The sandbox API is self-hosted when its host is outside the domains Mistral operates:
            ``AGENTS_SDK_MISTRAL_SANDBOX_API_HOST`` with a sandbox API token, else
            ``AGENTS_SDK_MISTRAL_CLOUD_API_URL``.
        name_prefix: The start of the sandbox's name. Defaults to ``"unknown"``.
        ttl_seconds: How long after its creation Mistral Cloud deletes the sandbox, whatever happens.
            When neither this option nor its environment variable is set, a durable session's sandbox
            lives as long as the session can: until the session's lifetime limit, counted from its first
            run, plus ``AGENTS_SDK_LIMIT_GRACE_SECONDS``. An in-process run's sandbox gets 24 hours.
        idle_timeout_seconds: The seconds idle before the sandbox sleeps. Defaults to ``0``, which
            never sleeps.
        default_exec_timeout_seconds: The time limit of a command that does not set its own.
            Defaults to ``30``, while ``LocalDockerSandbox`` and ``DangerousLocalSandbox`` wait ``600``:
            raise it when a command such as a test run or a ``git clone`` takes longer. A command still
            running at its limit stops, and ends with exit code 124, the output it printed, and
            ``MistralSandbox command timed out after Ns`` on stderr.
        privileged: Whether the container runs privileged. Defaults to ``False``.
        docker_daemon_enabled: Whether to start a Docker daemon in the sandbox, which also makes it
            privileged. Defaults to ``False``.
        docker_daemon_network_mode: The network mode passed to that Docker daemon. Defaults to ``"auto"``.
        enable_light_sleep: Whether the sandbox uses light sleep, which wakes faster than deep sleep.
            Defaults to ``True``.
        setup_script: A shell command run once after the sandbox starts.
        setup_script_timeout_seconds: The time limit of ``setup_script``, and of the Docker daemon's
            start. Defaults to ``300``.
        readiness_max_retries: How many times the SDK probes the started sandbox before it gives up.
            Defaults to ``10``.
        readiness_interval_seconds: The seconds between two readiness probes. Defaults to ``2.0``.
        readiness_probe_timeout_seconds: The time limit of one readiness probe. Defaults to ``5``.
        wait_ready_timeout_seconds: How long the SDK waits for the sandbox to be ready.
            Defaults to ``300``.
        enable_mesh: Whether the Mistral Cloud service mesh is on for the sandbox. Defaults to ``False``.
        network: ``Network.none()``, the default, or ``Network.all()``.
        egress: ``EgressPolicy.custom(allow_cidrs=...)``, the IP addresses to open on top of ``Network.none()``.
        header_bindings: ``GitHubBinding``, ``MistralApiBinding``, ``HeaderBinding`` and
            ``WorkspaceHeaderBindings``, which Sandbox Proxy serves. A ``HeaderBinding`` adds a workspace
            secret, read as the session's user, on HTTPS requests to its host's default port; it takes the
            secret's reference in code, ``MistralSecret.workspace(NAME)``, and cannot be combined with
            ``WorkspaceHeaderBindings``. ``NAME`` is lowercase letters, digits, underscores and hyphens, and
            does not start with a hyphen.
        pre_provisioned_sandbox_id: The ID of a running Mistral Cloud sandbox to use instead of creating one.
        entrypoint: Experimental. The image's ``ENTRYPOINT``, a list such as ``["/usr/bin/tini", "--"]``.
            Without it, Mistral Cloud reads the image's ``ENTRYPOINT`` and ``CMD`` from its registry before it
            starts the sandbox, which for a private image needs a registry secret that can read it; with it,
            Mistral Cloud skips that read and runs this command. The image's ``CMD`` then does not run: pass a
            command in ``cmd``.
            An agent that sets it needs a build when you deploy it with Studio.
        cmd: Experimental. The arguments of ``entrypoint``, a list such as ``["sleep", "infinity"]``. It must not
            exit: the sandbox stops when it does. The image's ``CMD`` fits only if it runs until it is stopped, as
            a server does; a shell such as ``["bash"]`` exits at once, with no input. Needs ``entrypoint``:
            ``cmd`` alone raises ``ValueError``.
        limit_runtime_memory: Experimental. Whether to limit each Node.js process's heap, and each Go process's
            memory, to three quarters of the instance's memory, set as ``NODE_OPTIONS=--max-old-space-size=<MiB>`` and
            ``GOMEMLIMIT=<MiB>MiB`` in the sandbox's environment when it is created, in place of the image's own
            values. Without it, Node.js's heap takes at most half of the instance's memory and no more than about
            4 GiB, and Go sets no limit. A
            ``pre_provisioned_sandbox_id`` sandbox, created already, keeps its own environment. Defaults to ``False``.
    """

    supported_network: ClassVar[tuple[NetworkMode, ...]] = ("none", "all")
    supported_header_bindings: ClassVar[tuple[type[BaseModel], ...]] = (
        GitHubBinding,
        MistralApiBinding,
        HeaderBinding,
        WorkspaceHeaderBindings,
    )

    def __init__(
        self,
        *,
        image: str | None = None,
        supports_background_processes: bool | None = None,
        instance_type: str | None = None,
        region: str | None = None,
        name_prefix: str | None = None,
        ttl_seconds: int | None = None,
        idle_timeout_seconds: int | None = None,
        default_exec_timeout_seconds: int | None = None,
        privileged: bool | None = None,
        docker_daemon_enabled: bool | None = None,
        docker_daemon_network_mode: str | None = None,
        enable_light_sleep: bool | None = None,
        setup_script: str | None = None,
        setup_script_timeout_seconds: int | None = None,
        readiness_max_retries: int | None = None,
        readiness_interval_seconds: float | None = None,
        readiness_probe_timeout_seconds: int | None = None,
        wait_ready_timeout_seconds: int | None = None,
        enable_mesh: bool | None = None,
        network: Network | None = None,
        egress: EgressPolicy | None = None,
        header_bindings: Sequence[SandboxHeaderBinding] = (),
        pre_provisioned_sandbox_id: str | None = None,
        entrypoint: Annotated[Sequence[str] | None, EXPERIMENTAL] = None,
        cmd: Annotated[Sequence[str] | None, EXPERIMENTAL] = None,
        hooks: Sequence[SandboxHook] = (),
        access: SandboxAccess | None = None,
        limit_runtime_memory: Annotated[bool, EXPERIMENTAL] = False,
    ) -> None:
        # What the author passed, before this process's settings fill in the rest. A definition that runs in
        # another process, such as the shared worker, applies that process's settings. Read from the arguments
        # themselves, so a new argument cannot be left out.
        arguments = dict(locals())
        super().__init__(network=network, header_bindings=header_bindings, hooks=hooks, access=access)
        settings_rules.check_mistral_sandbox_network(
            self.network.mode, None if egress is None else (egress.mode, egress.allow_cidrs)
        )
        if entrypoint is not None:
            warn_experimental("entrypoint=", stacklevel=2)
        if cmd is not None:
            warn_experimental("cmd=", stacklevel=2)
        if limit_runtime_memory:
            warn_experimental("limit_runtime_memory=", stacklevel=2)
        # Private while it is experimental.
        self._limit_runtime_memory = limit_runtime_memory
        # The image's ENTRYPOINT and CMD Mistral Cloud runs; None reads them from the image. Private while they
        # are experimental.
        self._entrypoint = _image_command(type(self).__name__, "entrypoint", entrypoint)
        self._cmd = _image_command(type(self).__name__, "cmd", cmd)
        # A CMD alone would still have Mistral Cloud read the image's entrypoint from the registry.
        if self._cmd is not None and self._entrypoint is None:
            raise ValueError(f"{type(self).__name__}(cmd=...) needs entrypoint=...: pass the image's ENTRYPOINT too")
        if self._entrypoint == ():
            raise ValueError(f"{type(self).__name__}(entrypoint=[]) names no command; leave entrypoint out instead")
        self.authored_settings: Mapping[str, Any] = {
            name: value for name, value in arguments.items() if name not in _NOT_AUTHORED_SETTINGS and value is not None
        }
        """The options you passed, before this process's environment fills in the rest."""
        settings = MistralSandboxDefaults()
        self.image = image if image is not None else settings.image
        self.supports_background_processes = (
            image is None if supports_background_processes is None else supports_background_processes
        )
        self.instance_type = instance_type if instance_type is not None else settings.instance_type
        self.region = region if region is not None else settings.region
        self.name_prefix = name_prefix if name_prefix is not None else settings.name_prefix
        self.ttl_seconds = ttl_seconds if ttl_seconds is not None else settings.ttl_seconds
        # An explicit lifetime, from the author or the environment, is honored as is; without one, a
        # durable session's sandbox lives as long as the session can.
        self._ttl_is_explicit = ttl_seconds is not None or "ttl_seconds" in settings.model_fields_set
        self.idle_timeout_seconds = (
            idle_timeout_seconds if idle_timeout_seconds is not None else settings.idle_timeout_seconds
        )
        self.default_exec_timeout_seconds = (
            default_exec_timeout_seconds
            if default_exec_timeout_seconds is not None
            else settings.default_exec_timeout_seconds
        )
        self.privileged = privileged if privileged is not None else settings.privileged
        self.docker_daemon_enabled = (
            docker_daemon_enabled if docker_daemon_enabled is not None else settings.docker_daemon_enabled
        )
        self.docker_daemon_network_mode = (
            docker_daemon_network_mode
            if docker_daemon_network_mode is not None
            else settings.docker_daemon_network_mode
        )
        self.enable_light_sleep = enable_light_sleep if enable_light_sleep is not None else settings.enable_light_sleep
        self.setup_script = setup_script if setup_script is not None else settings.setup_script
        self.setup_script_timeout_seconds = (
            setup_script_timeout_seconds
            if setup_script_timeout_seconds is not None
            else settings.setup_script_timeout_seconds
        )
        self.readiness_max_retries = (
            readiness_max_retries if readiness_max_retries is not None else settings.readiness_max_retries
        )
        self.readiness_interval_seconds = (
            readiness_interval_seconds
            if readiness_interval_seconds is not None
            else settings.readiness_interval_seconds
        )
        self.readiness_probe_timeout_seconds = (
            readiness_probe_timeout_seconds
            if readiness_probe_timeout_seconds is not None
            else settings.readiness_probe_timeout_seconds
        )
        self.wait_ready_timeout_seconds = (
            wait_ready_timeout_seconds
            if wait_ready_timeout_seconds is not None
            else settings.wait_ready_timeout_seconds
        )
        self.enable_mesh = enable_mesh if enable_mesh is not None else settings.enable_mesh

        self.egress = egress
        self.pre_provisioned_sandbox_id = (
            pre_provisioned_sandbox_id
            if pre_provisioned_sandbox_id is not None
            else settings.pre_provisioned_sandbox_id
        )

    def _check_policy(self, policy: SandboxPolicy) -> None:
        super()._check_policy(policy)
        problem = settings_rules.mistral_sandbox_header_bindings_error(
            type(self).__name__,
            [binding for binding in policy.header_bindings if isinstance(binding, HeaderBinding)],
            with_workspace_rules=any(
                isinstance(binding, WorkspaceHeaderBindings) for binding in policy.header_bindings
            ),
        )
        if problem is not None:
            raise ValueError(problem)

    def _check_secret_origins(self, origins: Mapping[str, SecretOrigin]) -> None:
        for name, origin in origins.items():
            if origin.ref is None:
                raise ValueError(
                    f"Secret {name!r} that an agents.HeaderBinding names needs its reference in code: "
                    "pass agents.MistralSecret.workspace(NAME); --secret-binding cannot set it"
                )
            workspace_name = workspace_secret_name(origin)
            if workspace_name is None:
                raise ValueError(
                    f"Secret {name!r} that an agents.HeaderBinding names must be a workspace secret: "
                    "pass agents.MistralSecret.workspace(NAME)"
                )
            if settings_rules.MISTRAL_SANDBOX_SECRET_NAME.fullmatch(workspace_name) is None:
                raise ValueError(
                    f"Secret {name!r} that an agents.HeaderBinding names references a workspace secret whose "
                    "name is not lowercase letters, digits, underscores and hyphens; rename it in the workspace"
                )

    @property
    def egress_policy(self) -> EgressPolicy:
        """The IP-level policy that enforces ``network`` and ``egress`` on Mistral Cloud."""

        if self.egress is not None:
            return self.egress
        return EgressPolicy.allow_all() if self.network.mode == "all" else EgressPolicy.block_all()

    # The Git bindings one Session's creator set in ``agent.environment``; never authored. Experimental.
    _session_git_access: tuple[SessionGitProviderIntegration, ...] = ()

    @property
    def _serves_sandbox_proxy(self) -> bool:
        return bool(self.header_bindings or self._session_git_access)

    def _for_session(
        self, header_bindings: Sequence[SandboxHeaderBinding], git_access: Sequence[SessionGitProviderIntegration]
    ) -> Self:
        """A copy of this sandbox for one Session, whose bindings replace the authored ones.

        Raises ``ValueError`` when the network blocks one of ``header_bindings``.
        """

        policy = SandboxPolicy(network=self._policy.network, header_bindings=tuple(header_bindings))
        self._check_policy(policy)
        session = copy(self)
        session._policy = policy
        session._session_git_access = tuple(git_access)
        return session

    def to_unified_state(self) -> dict[str, JsonValue]:
        return {
            "image": self.image,
            "supports_background_processes": self.supports_background_processes,
            "instance_type": self.instance_type,
            "region": self.region,
            "name_prefix": self.name_prefix,
            "ttl_seconds": self.ttl_seconds,
            "idle_timeout_seconds": self.idle_timeout_seconds,
            "default_exec_timeout_seconds": self.default_exec_timeout_seconds,
            "privileged": self.privileged,
            "docker_daemon_enabled": self.docker_daemon_enabled,
            "docker_daemon_network_mode": self.docker_daemon_network_mode,
            "enable_light_sleep": self.enable_light_sleep,
            "setup_script": self.setup_script,
            "setup_script_timeout_seconds": self.setup_script_timeout_seconds,
            "readiness_max_retries": self.readiness_max_retries,
            "readiness_interval_seconds": self.readiness_interval_seconds,
            "readiness_probe_timeout_seconds": self.readiness_probe_timeout_seconds,
            "wait_ready_timeout_seconds": self.wait_ready_timeout_seconds,
            "enable_mesh": self.enable_mesh,
            "egress": self.egress.model_dump(mode="json") if self.egress is not None else None,
            "pre_provisioned_sandbox_id": self.pre_provisioned_sandbox_id,
            # Only when set, so the state of a sandbox without them stays readable by a build that lacks them.
            **({} if self._entrypoint is None else {"entrypoint": list(self._entrypoint)}),
            **({} if self._cmd is None else {"cmd": list(self._cmd)}),
            **({"limit_runtime_memory": True} if self._limit_runtime_memory else {}),
            "hooks": [hook.serialize_unified() for hook in self.hooks],
        }

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        values = dict(state)
        raw_hooks = values.pop("hooks", [])
        if not isinstance(raw_hooks, list):
            raise TypeError("MistralSandbox state hooks must be a list")
        parsed = _MistralSandboxState.model_validate(values)
        restored = cls._restore(
            image=parsed.image,
            supports_background_processes=parsed.supports_background_processes,
            instance_type=parsed.instance_type,
            region=parsed.region,
            name_prefix=parsed.name_prefix,
            ttl_seconds=parsed.ttl_seconds,
            idle_timeout_seconds=parsed.idle_timeout_seconds,
            default_exec_timeout_seconds=parsed.default_exec_timeout_seconds,
            privileged=parsed.privileged,
            docker_daemon_enabled=parsed.docker_daemon_enabled,
            docker_daemon_network_mode=parsed.docker_daemon_network_mode,
            enable_light_sleep=parsed.enable_light_sleep,
            setup_script=parsed.setup_script,
            setup_script_timeout_seconds=parsed.setup_script_timeout_seconds,
            readiness_max_retries=parsed.readiness_max_retries,
            readiness_interval_seconds=parsed.readiness_interval_seconds,
            readiness_probe_timeout_seconds=parsed.readiness_probe_timeout_seconds,
            wait_ready_timeout_seconds=parsed.wait_ready_timeout_seconds,
            enable_mesh=parsed.enable_mesh,
            egress=parsed.egress,
            pre_provisioned_sandbox_id=parsed.pre_provisioned_sandbox_id,
            entrypoint=parsed.entrypoint,
            cmd=parsed.cmd,
            limit_runtime_memory=parsed.limit_runtime_memory,
            hooks=tuple(
                deserialize_unified(_JSON_OBJECT.validate_python(hook), expected=SandboxHook) for hook in raw_hooks
            ),
        )
        restored.setup_script = parsed.setup_script
        restored.pre_provisioned_sandbox_id = parsed.pre_provisioned_sandbox_id
        return restored

    @classmethod
    def _restore(cls, **options: Any) -> Self:
        return cls(**options)

    def _managed_backend(self) -> "ManagedSandboxBackend":
        from mistralai.vibe_agents.sdk.sandbox.koyeb import KOYEB_BACKEND  # noqa: PLC0415

        return KOYEB_BACKEND


class LocalDockerSandbox(Sandbox):
    """A sandbox in a Docker container on your machine, for development.

    ``network`` defaults to ``Network.none()``: the container has no network but loopback, and
    neither has the setup script. ``Network.all()`` gives it Docker's default network.

    ``default_exec_timeout_seconds`` (600 by default) stops a command sent without a timeout of
    its own, such as a sandbox hook's ``ctx.sandbox.execute(...)``: the command and its children
    get SIGTERM, then SIGKILL 5 seconds later, and it ends with exit code 124. The image needs a
    ``setsid`` command (util-linux or BusyBox).

    Args:
        image: The container image to run, which must provide ``shell``. Defaults to ``python:3.12-bookworm``.
        supports_background_processes: Whether the model can keep commands running in the background.
            Defaults to ``True`` when you leave out ``image`` and to ``False`` when you pass it.
        shell: The shell that runs the agent's commands: ``"bash"``, the default, or ``"sh"``.
        default_exec_timeout_seconds: The time limit of a command that does not set its own. Defaults to ``600``.
        setup_script: A shell command run once after the container starts.
        setup_script_timeout_seconds: The time limit of ``setup_script``. Defaults to ``300``.
        network: ``Network.none()``, the default, or ``Network.all()``.
    """

    supported_network: ClassVar[tuple[NetworkMode, ...]] = ("none", "all")

    def __init__(
        self,
        *,
        image: str | None = None,
        supports_background_processes: bool | None = None,
        shell: Literal["bash", "sh"] | None = None,
        default_exec_timeout_seconds: int | None = None,
        setup_script: str | None = None,
        setup_script_timeout_seconds: int | None = None,
        network: Network | None = None,
        header_bindings: Sequence[SandboxHeaderBinding] = (),
        hooks: Sequence[SandboxHook] = (),
        access: SandboxAccess | None = None,
    ) -> None:
        super().__init__(network=network, header_bindings=header_bindings, hooks=hooks, access=access)
        self.image = image
        self.supports_background_processes = (
            image is None if supports_background_processes is None else supports_background_processes
        )
        self.shell = shell
        self.default_exec_timeout_seconds = default_exec_timeout_seconds
        self.setup_script = setup_script
        self.setup_script_timeout_seconds = setup_script_timeout_seconds

    def to_unified_state(self) -> dict[str, JsonValue]:
        return {
            "image": self.image,
            "supports_background_processes": self.supports_background_processes,
            "shell": self.shell,
            "default_exec_timeout_seconds": self.default_exec_timeout_seconds,
            "setup_script": self.setup_script,
            "setup_script_timeout_seconds": self.setup_script_timeout_seconds,
            "hooks": [hook.serialize_unified() for hook in self.hooks],
        }

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        values = dict(state)
        raw_hooks = values.pop("hooks", [])
        if not isinstance(raw_hooks, list):
            raise TypeError("LocalDockerSandbox state hooks must be a list")
        parsed = _LocalDockerSandboxState.model_validate(values)
        return cls(
            image=parsed.image,
            supports_background_processes=parsed.supports_background_processes,
            shell=parsed.shell,
            default_exec_timeout_seconds=parsed.default_exec_timeout_seconds,
            setup_script=parsed.setup_script,
            setup_script_timeout_seconds=parsed.setup_script_timeout_seconds,
            hooks=tuple(
                deserialize_unified(_JSON_OBJECT.validate_python(hook), expected=SandboxHook) for hook in raw_hooks
            ),
        )


class DangerousLocalSandbox(Sandbox):
    """Runs commands directly in the process that runs the agent, with no isolation.

    There is no container: the model's commands run on your machine as the user of that process.
    Use it only for local development and CI, never in production.

    Commands reach every network your machine reaches, so the sandbox's ``network`` is always
    ``Network.all()``.

    ``workspace`` is the host folder where commands run and the agent reads and writes files.
    Without it, the sandbox creates a new folder under
    ``~/.cache/mistral-vibe-harness-local-host/``. A relative ``workspace`` is resolved
    against the working folder of the process that runs the agent.

    ``delete_on_cleanup`` deletes the workspace when the session closes. It defaults to
    ``True`` without ``workspace`` and to ``False`` with one, so the sandbox never deletes
    your folder unless you ask. A workspace to delete must be absolute and must not contain
    your home folder or the process's working folder; the session fails at start otherwise.

    Args:
        shell: The shell that runs the agent's commands: ``"bash"``, the default, or ``"sh"``.
        default_exec_timeout_seconds: The time limit of a command that does not set its own. Defaults to ``600``.
        workspace: The host folder where commands run. Defaults to a new folder under
            ``~/.cache/mistral-vibe-harness-local-host/``.
        delete_on_cleanup: Whether the workspace is deleted when the session closes. Defaults to ``True``
            without ``workspace`` and to ``False`` with one.
    """

    supported_network: ClassVar[tuple[NetworkMode, ...]] = ("all",)
    supports_background_processes: bool = True

    def __init__(
        self,
        *,
        shell: Literal["bash", "sh"] | None = None,
        default_exec_timeout_seconds: int | None = None,
        workspace: str | None = None,
        delete_on_cleanup: bool | None = None,
        network: Network | None = None,
        header_bindings: Sequence[SandboxHeaderBinding] = (),
        hooks: Sequence[SandboxHook] = (),
        access: SandboxAccess | None = None,
    ) -> None:
        # A value that is not a SandboxHook is left to the Harness, which names it.
        if refused := [
            type(hook).__name__ for hook in hooks if isinstance(hook, SandboxHook) and hook._changes_host_state
        ]:
            raise ValueError(
                f"DangerousLocalSandbox runs on the host, so it refuses {', '.join(refused)}: "
                "it would change the host user's own configuration"
            )
        if network is not None:
            if network.mode != "all":
                raise ValueError(
                    "DangerousLocalSandbox runs on the host, so it always has the host's network and "
                    "cannot enforce another policy: remove the network argument"
                )
            warnings.warn(
                "DangerousLocalSandbox(network=...) is deprecated: the sandbox always has the host's "
                "network, Network.all(). Leave the argument out.",
                DeprecationWarning,
                stacklevel=2,
            )
        # The host's network cannot be restricted, so it is the only policy this sandbox has.
        super().__init__(
            network=Network.all() if network is None else network,
            header_bindings=header_bindings,
            hooks=hooks,
            access=access,
        )
        warnings.warn(
            "DangerousLocalSandbox runs model-generated commands directly on the host with "
            "no isolation. Use for local development and CI only.",
            stacklevel=2,
        )
        self.shell = shell
        self.default_exec_timeout_seconds = default_exec_timeout_seconds
        self.workspace = workspace
        self.delete_on_cleanup = workspace is None if delete_on_cleanup is None else delete_on_cleanup

    def to_unified_state(self) -> dict[str, JsonValue]:
        return {
            "shell": self.shell,
            "default_exec_timeout_seconds": self.default_exec_timeout_seconds,
            "workspace": self.workspace,
            "delete_on_cleanup": self.delete_on_cleanup,
            "hooks": [hook.serialize_unified() for hook in self.hooks],
        }

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        values = dict(state)
        raw_hooks = values.pop("hooks", [])
        if not isinstance(raw_hooks, list):
            raise TypeError("DangerousLocalSandbox state hooks must be a list")
        parsed = _DangerousLocalSandboxState.model_validate(values)
        return cls(
            shell=parsed.shell,
            default_exec_timeout_seconds=parsed.default_exec_timeout_seconds,
            workspace=parsed.workspace,
            delete_on_cleanup=parsed.delete_on_cleanup,
            hooks=tuple(
                deserialize_unified(_JSON_OBJECT.validate_python(hook), expected=SandboxHook) for hook in raw_hooks
            ),
        )


class BashkitSandbox(Sandbox):
    """A sandbox that runs the model's shell commands in the agent's process, through the Bashkit bash
    interpreter, with no container and no Python. Its network is none by default.

    A command without ``timeout_seconds`` gets 300 seconds.

    Private and loopback addresses stay refused even when ``network`` allows them. Set
    ``block_private_ips=False`` to reach a service on your machine, for example in local tests.

    ``instance_id`` names the sandbox's folders on your machine, under the system's temporary
    folder, together with each session's ID. A session reopened with the same ``instance_id``, by
    this process or a new one, finds its folders again. Without ``instance_id``, the folders are
    named after the session alone.

    Args:
        instance_id: A name for the sandbox's folders, together with each session's ID.
        network: ``Network.none()``, the default, ``Network.all()`` or ``Network.allow(hosts=...)``.
        block_private_ips: Whether private and loopback addresses stay refused whatever ``network`` allows.
    """

    supported_network: ClassVar[tuple[NetworkMode, ...]] = ("none", "all", "allow")
    _supports_python = False

    def __init__(
        self,
        *,
        instance_id: str | None = None,
        network: Network | None = None,
        block_private_ips: bool = True,
        header_bindings: Sequence[SandboxHeaderBinding] = (),
        hooks: Sequence[SandboxHook] = (),
        access: SandboxAccess | None = None,
    ) -> None:
        super().__init__(network=network, header_bindings=header_bindings, hooks=hooks, access=access)
        self.instance_id = instance_id
        self.block_private_ips = block_private_ips

    def to_unified_state(self) -> dict[str, JsonValue]:
        return {
            "instance_id": self.instance_id,
            "block_private_ips": self.block_private_ips,
            "hooks": [hook.serialize_unified() for hook in self.hooks],
        }

    @classmethod
    def from_unified_state(cls, state: dict[str, JsonValue]) -> Self:
        values = dict(state)
        raw_hooks = values.pop("hooks", [])
        if not isinstance(raw_hooks, list):
            raise TypeError("BashkitSandbox state hooks must be a list")
        parsed = _BashkitSandboxState.model_validate(values)
        return cls(
            instance_id=parsed.instance_id,
            block_private_ips=parsed.block_private_ips,
            hooks=tuple(
                deserialize_unified(_JSON_OBJECT.validate_python(hook), expected=SandboxHook) for hook in raw_hooks
            ),
        )


_FILE_METHODS = ("write_files", "read_file")


class CustomSandbox(Sandbox):
    """A sandbox you implement, for a provider the SDK does not ship.

    Override ``create()`` and ``execute()``, and ``delete()`` when the sandbox needs cleaning up.

    Declare in ``supported_network`` and ``supported_header_bindings`` what the sandbox enforces, and
    read ``self.network`` and ``self.header_bindings`` in ``create()``. The SDK refuses any other
    policy, ``Network.none()`` included, so a subclass that declares nothing cannot be built.

    Override ``write_files()`` and ``read_file()`` to let the sandbox receive files from the SDK, such as
    skill folders.
    """

    @property
    def workspace(self) -> str:
        """The folder the agent works in: ``/workspace``."""
        return "/workspace"

    def _supports_files(self) -> bool:
        # Its driver forwards to the author's methods, so it also needs write_files() and read_file() overridden.
        overrides = all(getattr(type(self), name) is not getattr(CustomSandbox, name) for name in _FILE_METHODS)
        return self.is_executable and overrides

    async def create(self) -> str:
        """Create the sandbox and return its workspace: the folder the agent works in, such as ``/workspace``."""
        raise NotImplementedError(f"{type(self).__name__}.create() is not implemented")

    async def delete(self) -> None:
        """Delete the sandbox. The default does nothing."""
        return None

    async def execute(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult:
        """Run ``request.command`` in ``request.cwd``, with ``request.env`` and within
        ``request.timeout_seconds``, and return its result.

        It runs in Workflow code: do the I/O in your own activity.

        Args:
            request: The command to run, its folder, environment and time limit.
        """
        raise NotImplementedError(f"{type(self).__name__}.execute() is not implemented")

    async def read_file(
        self,
        request: SandboxReadFileRequest,
    ) -> SandboxReadFileResult:
        """Return the file that ``request`` names. Optional, as ``write_files()`` is.

        Args:
            request: The file to read.
        """
        raise NotImplementedError(f"{type(self).__name__}.read_file() is not implemented")

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        """Write the files of ``request.source`` under ``request.root``, and return where they are.

        Optional: without it and ``read_file()``, the sandbox cannot hold skill folders. Like
        ``execute()``, this method runs in Workflow code, so pass ``request.source`` to your own
        activity and call ``resolve_file_source(source)`` there: the source holds references, and
        only the activity sees the bytes. With ``request.replace``, delete what the root holds first.

        Args:
            request: The files to write and the folder to write them under.
        """

        del request
        raise NotImplementedError(f"{type(self).__name__} cannot receive files from the SDK: implement write_files()")

    async def on_session_start(self) -> None:
        """Called when a session that uses the sandbox starts. The default does nothing."""
        return None

    async def on_session_end(self) -> None:
        """Called when a session that uses the sandbox ends. The default does nothing."""
        return None


def uses_default_rebuilder(value_type: type[UnifiedSerializable]) -> bool:
    """Whether ``value_type`` keeps the default ``from_unified_state``, which rebuilds a value with no state."""

    return inspect.getattr_static(value_type, "from_unified_state") is inspect.getattr_static(
        UnifiedSerializable, "from_unified_state"
    )


def _reject_unserialized_extension_state(value: UnifiedSerializable) -> None:
    value_type = type(value)
    if isinstance(value, SandboxHook):
        default_rebuilder = inspect.getattr_static(SandboxHook, "from_unified_state")
        custom_rebuilder = inspect.getattr_static(value_type, "from_unified_state") is not default_rebuilder
        custom_serializer = not replays_constructor_arguments(value_type)
        # Either one alone would rebuild from state the other does not write.
        if custom_serializer and not custom_rebuilder:
            raise TypeError(f"{value_type.__name__} implements to_unified_state but not from_unified_state")
        if custom_rebuilder and not custom_serializer:
            raise TypeError(f"{value_type.__name__} implements from_unified_state but not to_unified_state")
        if custom_serializer:
            return
        # Raises when an argument is not JSON, naming the argument.
        state = value.to_unified_state()
        try:
            rebuilt = type(value).from_unified_state(state)
        except Exception as error:
            raise TypeError(
                f"{value_type.__name__} cannot be rebuilt: its constructor raised {type(error).__name__} "
                "when called again with its arguments"
            ) from error
        if not _same_attributes(value, rebuilt):
            raise TypeError(
                f"{value_type.__name__} holds state its constructor arguments do not rebuild; "
                "set it in the constructor or implement Unified Harness serialization"
            )
        return
    if not isinstance(value, CustomSandbox):
        return
    state = {name: field for name, field in vars(value).items() if name not in {"_hooks", "_access", "_policy"}}
    uses_default_serializer = value_type.to_unified_state is UnifiedSerializable.to_unified_state
    uses_default_deserializer = uses_default_rebuilder(value_type)

    if state and (uses_default_serializer or uses_default_deserializer):
        raise TypeError(
            f"{value_type.__name__} has instance state but does not implement Unified Harness serialization"
        )


class Harness:
    """SDK-owned capability collection compiled by the Unified Harness runtime."""

    def __init__(
        self,
        *,
        sandbox: Sandbox | None = None,
        tools: HarnessTools | None = None,
        guardrails: Sequence[Hook] | None = None,
        hooks: Sequence[Hook] | None = None,
        connectors: Sequence[HarnessConnector] | None = None,
        skills: Sequence[HarnessSkill | SandboxWorkspaceSkills | AllRegistrySkills] | None = None,
        mcps: dict[str, McpHttpSourceConfiguration] | None = None,
        secrets: Mapping[str, SecretOrigin] | None = None,
        file_uploads: bool = False,
    ) -> None:
        self._sandbox = sandbox or NoSandbox()
        self._secrets = _checked_secret_origins(secrets or {}, read_by_sandbox=_secrets_read_by(self._sandbox))
        self._file_uploads = file_uploads
        # Set by experimental.with_mocked_tools(): the MCP and connector tools answered by a mock, by tool ID.
        self._mocked_tools: dict[str, MockedTool] = {}
        self._sandbox = self._sandbox.bind_secret_origins(self._secrets)
        self._tools = tool_authoring.authored_tools(() if tools is None else tools)
        self._guardrails = tuple(guardrails or ())
        self._hooks = tuple(hooks or ())
        self._connectors, self._connector_discovery = split_connectors(connectors or ())
        self._skills, self._workspace_skills, self._skill_discovery = split_skills(skills or ())
        self._mcps = {name: source.model_copy(deep=True) for name, source in (mcps or {}).items()}
        if any(not isinstance(guardrail, Hook) for guardrail in self._guardrails):
            raise TypeError("Harness guardrails must subclass agents.Hook")
        if any(not isinstance(hook, Hook) for hook in self._hooks):
            raise TypeError("Harness hooks must subclass agents.Hook")
        for guardrail in self._guardrails:
            validate_hook_points(guardrail, owner="Harness guardrail")
            if hook_match_tools(guardrail) is not None:
                raise SdkError(
                    f"Harness guardrail {type(guardrail).__qualname__} sets match_tools: a guardrail runs for "
                    "every tool call, so a wrong ID never lets a call past it. Check the tool in pre_tool_call."
                )
        for hook in self._hooks:
            validate_hook_points(hook, owner="Harness hook")
        if any(not isinstance(hook, SandboxHook) for hook in self._sandbox.hooks):
            raise TypeError("Sandbox hooks must subclass agents.SandboxHook")

    @property
    def sandbox(self) -> Sandbox:
        return self._sandbox

    @property
    def secrets(self) -> dict[str, SecretOrigin]:
        """The origin of each secret, by name."""

        return dict(self._secrets)

    @property
    def tools(self) -> Sequence[HarnessTool]:
        return tuple(self._tools)

    @property
    def guardrails(self) -> Sequence[Hook]:
        return tuple(self._guardrails)

    @property
    def hooks(self) -> Sequence[Hook]:
        return tuple(self._hooks)

    @property
    def connectors(self) -> Sequence[connector_decorator.ConnectorSlot]:
        return tuple(self._connectors)

    @property
    def connector_discovery(self) -> connector_selection.AllConnectors | None:
        return self._connector_discovery

    @property
    def skills(self) -> Sequence[HarnessSkill]:
        """The explicitly authored skills the SDK writes into the sandbox."""

        return tuple(self._skills)

    @property
    def skill_discovery(self) -> AllRegistrySkills | None:
        """Select Registry skills to discover when the root Session starts."""

        return self._skill_discovery

    @property
    def workspace_skills(self) -> Sequence[SandboxWorkspaceSkills]:
        """Where the SDK finds the skills already in the sandbox."""

        return tuple(self._workspace_skills)

    @property
    def mcps(self) -> dict[str, McpHttpSourceConfiguration]:
        return {name: source.model_copy(deep=True) for name, source in self._mcps.items()}

    @property
    def file_uploads(self) -> bool:
        """Experimental: whether a deployed agent can copy files uploaded to its Session into its sandbox.

        The worker then gives the agent the ``materialize_resource`` tool. It needs a ``MistralSandbox``:
        see ``file_uploads_issue``.
        """

        return self._file_uploads

    def with_file_uploads(self) -> Self:
        """A copy of this Harness with ``file_uploads`` on, every other capability kept as it is."""

        copied = copy(self)
        copied._file_uploads = True
        return copied

    def _with_mocked_tools(self, mocks: Mapping[str, MockedTool]) -> Self:
        """A copy of this Harness that also answers ``mocks``, every other capability kept as it is."""

        copied = copy(self)
        copied._mocked_tools = {**self._mocked_tools, **mocks}
        return copied

    def copy_for_isolation(self) -> Self:
        return deepcopy(self)

    def _with_settings(
        self,
        *,
        sandbox: Sandbox,
        connectors: Sequence[HarnessConnector],
        mcps: dict[str, McpHttpSourceConfiguration],
        skills: Sequence[HarnessSkill | SandboxWorkspaceSkills | AllRegistrySkills] | None = None,
    ) -> Self:
        """A copy of this Harness with another sandbox, connectors and MCP servers, and other skills unless
        ``skills`` is ``None``; its code kept as it is."""

        copied = self.with_sandbox(sandbox)
        copied._connectors, copied._connector_discovery = split_connectors(connectors)
        copied._mcps = {name: source.model_copy(deep=True) for name, source in mcps.items()}
        if skills is not None:
            copied._skills, copied._workspace_skills, copied._skill_discovery = split_skills(skills)
        return copied

    def with_sandbox(self, sandbox: Sandbox) -> Self:
        """A copy of this Harness that runs on ``sandbox``, bound to this Harness's secrets; every other capability
        kept as it is.

        Raises:
            ValueError: A ``HeaderBinding`` of ``sandbox`` names a secret that this Harness does not declare as a
                workspace secret.
        """

        if any(not isinstance(hook, SandboxHook) for hook in sandbox.hooks):
            raise TypeError("Sandbox hooks must subclass agents.SandboxHook")
        copied = copy(self)
        copied._sandbox = sandbox.bind_secret_origins(self._secrets)
        return copied


def file_uploads_issue(harness: Harness) -> str | None:
    """Why a deployed worker cannot serve ``harness``'s file uploads; None when it can, or they are off.

    Only a ``MistralSandbox`` reaches tool activities, so only it can receive an uploaded file. Subagents run
    in their root's sandbox and inherit its tools, so the root's ``harness`` is the only one to check. A local
    run never gets the tool whatever the sandbox, so ``agents deploy`` and ``agents serve`` check this, not
    the ``Harness`` constructor.
    """

    if not harness.file_uploads or isinstance(harness.sandbox, MistralSandbox):
        return None
    return (
        f"Agent(file_uploads=True) needs environment=MistralSandbox(), but the agent's environment is "
        f"{type(harness.sandbox).__name__}: only a MistralSandbox can receive uploaded files"
    )


def _secrets_read_by(sandbox: Sandbox) -> frozenset[str]:
    return frozenset(sandbox.secret_names) if isinstance(sandbox, MistralSandbox) else frozenset()


def _checked_secret_origins(
    secrets: Mapping[str, object], *, read_by_sandbox: frozenset[str] = frozenset()
) -> dict[str, SecretOrigin]:
    # Errors name the secret, never its value: a raw value passed by mistake must not reach logs.
    checked: dict[str, SecretOrigin] = {}
    for name, origin in secrets.items():
        validate_secret_name(name)
        if not isinstance(origin, MistralSecret):
            raise TypeError(
                f"Secret {name!r} must be an agents.MistralSecret, "
                f"not a {type(origin).__name__}; pass where the value comes from, never the value"
            )
        if isinstance(origin, MistralSecret) and not origin.worker_env and name not in read_by_sandbox:
            raise ValueError(
                f"Secret {name!r} is a MistralSecret without worker_env=True that no agents.HeaderBinding of a "
                "MistralSandbox names; set worker_env=True to give it to the worker, or name it in a HeaderBinding"
            )
        checked[name] = origin
    return checked


def requires_on_behalf_of(harness: Harness, subagents: Sequence[Subagent] | None = None) -> bool:
    """Whether this agent tree acts on behalf of the user who starts a session.

    Authored capabilities that borrow that user's identity require the
    workflow must run ``on_behalf_of``:

    - connectors left at the default ``run_as="auto"`` resolve their credentials
      from the session user. A ``run_as="deployment"`` connector uses the
      deployment's own service identity instead, and the compiler rejects mixed
      ``run_as`` values within one agent, so the check is all-or-nothing across
      the connectors one agent declares. ``all_connectors()`` discovery always
      uses the session user's identity, including when ``auto_auth=False``.
    - ``all_registry_skills()`` reads the Registry catalog and skill contents with the
      session user's identity.
    - an agent opted in with ``Agent(file_uploads=True)`` reads uploads with the session user's
      exchanged credential.
    - a Mistral-owned tool marked with ``_mark_acts_for_user``, such as ``experimental.pattern.tool.analyze_image``,
      calls Mistral as the session user.
    - a sandbox with a GitHub or Mistral API binding, or the Sandbox Proxy admin config, gets
      short-lived credentials for the session user; without it the sandbox would run with the
      deployment's identity.
    - an ``experimental.BlokhusSandbox`` with ``volumes`` mounts the session user's volumes, with
      credentials issued to that user only.

    Every child Session in the tree runs as the user who started its root, so a
    ``subagents`` entry, or one nested in it, whose own connectors or tools borrow that
    user's identity makes the whole tree need it.
    """
    return bool(user_identity_features(harness, subagents))


def user_identity_features(harness: Harness | None, subagents: Sequence[Subagent] | None = None) -> list[str]:
    """What in this agent tree borrows the session user's identity, named as the author wrote it.

    Empty when nothing does; requires_on_behalf_of is whether it is not empty.
    """
    features: list[str] = []
    if harness is not None:
        if _connectors_act_for_user(harness.connectors, harness.connector_discovery):
            features.append("connectors with run_as='auto' or all_connectors()")
        if harness.skill_discovery is not None:
            features.append("all_registry_skills()")
        if harness.file_uploads:
            features.append("Agent(file_uploads=True)")
        if _tools_act_for_user(harness.tools):
            features.append(
                "a tool that calls Mistral as the session user, such as experimental.pattern.tool.analyze_image"
            )
        if any(
            isinstance(binding, GitHubBinding | MistralApiBinding | WorkspaceHeaderBindings)
            for binding in harness.sandbox.header_bindings
        ):
            features.append("a sandbox GitHub, Mistral API or Sandbox Proxy admin binding")
        if isinstance(harness.sandbox, MistralSandbox) and any(
            isinstance(binding, HeaderBinding) for binding in harness.sandbox.header_bindings
        ):
            features.append("a HeaderBinding on a MistralSandbox")
        if harness.sandbox._acts_for_session_user:
            features.append("an experimental.BlokhusSandbox with volumes")
    pending = list(subagents or ())
    while pending:
        layer = pending.pop()
        if _connectors_act_for_user(layer.connectors or (), layer.connector_discovery):
            features.append("a subagent's connectors with run_as='auto' or all_connectors()")
            break
        if _tools_act_for_user(layer.tools or ()):
            features.append("a subagent's tool that calls Mistral as the session user")
            break
        pending.extend(layer.subagents or ())
    return features


def subagents_can_share_sandbox(sandbox: Sandbox) -> bool:
    """Whether child Sessions can share this Sandbox with their root.

    Children inherit the root's Sandbox by borrowing it, and only the Mistral Sandbox can
    be borrowed today. A Sandbox that cannot execute gives children nothing to borrow.
    """
    # A new shareable Sandbox also needs its files root and workspace in session_binding._skill_files_root and
    # session_binding._borrowed_workspace.
    return isinstance(sandbox, MistralSandbox) or not sandbox.is_executable


def _connectors_act_for_user(
    slots: Sequence[connector_decorator.ConnectorSlot],
    discovery: connector_selection.AllConnectors | None,
) -> bool:
    if discovery is not None:
        return True
    return bool(slots) and all(slot.run_as.value == "auto" for slot in slots)


# Set on a Mistral-owned tool whose calls act as the session user.
_ACTS_FOR_USER = "_acts_for_user"


def _mark_acts_for_user[T: tool_authoring.PythonTool[..., Any]](tool: T) -> T:
    """Make an agent tree that has ``tool`` run on behalf of the session user, and return ``tool``.

    Internal, not public API: for Mistral-owned tools that call Mistral as the session user, such as
    ``experimental.pattern.tool.analyze_image``. See ``requires_on_behalf_of``.
    """

    # The instance __dict__ directly: a tool refuses every change once it is built.
    vars(tool)[_ACTS_FOR_USER] = True
    return tool


def _tools_act_for_user(tools: Sequence[HarnessTool]) -> bool:
    return any(isinstance(tool, tool_authoring.PythonTool) and vars(tool).get(_ACTS_FOR_USER) is True for tool in tools)


class RemoteMCP(McpHttpSourceConfiguration):
    """An MCP server the agent reaches over HTTP, declared under a name in ``Agent(mcps=...)``.

    Each of its tools has the ID ``<namespace>.<tool name>``, such as ``github.create_issue``:
    permission rules, approvals and hooks name the tool by it. Two servers of one agent cannot
    share a namespace or an ``id``, so give each its own key in ``mcps=``.

    A misspelled keyword raises ``TypeError``, and a bad value raises ``SdkError`` naming the
    argument. Defining the agent raises ``SdkError`` for two servers in one namespace, or for a
    namespace that the built-in tools or the SDK's own tools hold.
    """

    def __init__(
        self,
        *,
        url: str,
        auth_header_env_vars: Mapping[str, str] | None = None,
        model_access: ToolModelAccess | None = None,
        disabled_tools: Sequence[str] | None = None,
        startup_timeout_seconds: float | None = None,
        tool_timeout_seconds: float | None = None,
        namespace: str | None = None,
        id: str | None = None,  # noqa: A002 - the Harness field's name
        name: str | None = None,
    ) -> None:
        """Declare a remote MCP server.

        Args:
            url: The server's ``http://`` or ``https://`` endpoint.
            auth_header_env_vars: Header name to the name of the environment variable that holds the
                header's full value, read where the agent runs.
            model_access: How the model reaches the server's tools, an ``agents.ToolModelAccess``:
                ``"direct"``, ``"programmatic"`` or ``"both"``. Unset, it is ``"direct"`` for an agent without
                programs and ``"programmatic"`` otherwise.
            disabled_tools: The server's own names of tools to leave out.
            startup_timeout_seconds: How long listing the server's tools may take. Defaults to 30.
            tool_timeout_seconds: How long one tool call may take. Defaults to 300.
            namespace: The namespace of the server's tools. Defaults to its key in ``mcps``.
            id: The server's ID, which ``Notice.source`` and ``ContextMessage.source`` give for it.
                Defaults to its key in ``mcps``.
            name: The server's name in the messages the model gets about it, such as when its tools
                cannot be used. Defaults to its key in ``mcps``.
        """

        # Only what the author passed, so an omitted argument stays out of ``model_fields_set``:
        # assembly reads that to tell an unset ``model_access`` from an explicit one.
        declared = {
            "url": url,
            "auth_header_env_vars": auth_header_env_vars,
            "model_access": model_access,
            "disabled_tools": disabled_tools,
            "startup_timeout_seconds": startup_timeout_seconds,
            "tool_timeout_seconds": tool_timeout_seconds,
            "namespace": namespace,
            "id": id,
            "name": name,
        }
        try:
            super().__init__(**{field: value for field, value in declared.items() if value is not None})
        except ValidationError as error:
            raise SdkError(f"Invalid RemoteMCP: {_validation_problems(error)}") from None

    @field_validator("url")
    @classmethod
    def _require_http_url(cls, value: str) -> str:
        return settings_rules.http_url(value)


# Pydantic would show each field's camelCase wire alias; the keywords ``__init__`` takes are snake_case.
_init_signature = inspect.signature(RemoteMCP.__init__)
RemoteMCP.__signature__ = _init_signature.replace(parameters=list(_init_signature.parameters.values())[1:])


def _validation_problems(error: ValidationError) -> str:
    """Word ``error`` by argument name: the Harness model reports its camelCase wire aliases."""

    by_alias = {field.alias or name: name for name, field in RemoteMCP.model_fields.items()}
    problems = []
    for problem in error.errors(include_url=False):
        # Only the first part is an argument; the rest are the author's own dict keys and list indexes.
        location = [
            str(by_alias.get(str(part), part) if index == 0 else part) for index, part in enumerate(problem["loc"])
        ]
        message = problem["msg"].removeprefix("Value error, ")
        problems.append(f"{'.'.join(location)}: {message}" if location else message)
    return "; ".join(problems)


State = SerializedUnifiedObject


class _MistralSandboxState(BaseModel):
    image: str
    supports_background_processes: bool = True
    instance_type: str
    region: str
    name_prefix: str
    ttl_seconds: int
    idle_timeout_seconds: int
    default_exec_timeout_seconds: int
    privileged: bool
    docker_daemon_enabled: bool
    docker_daemon_network_mode: str
    enable_light_sleep: bool
    setup_script: str | None
    setup_script_timeout_seconds: int
    readiness_max_retries: int
    readiness_interval_seconds: float
    readiness_probe_timeout_seconds: int
    wait_ready_timeout_seconds: int
    enable_mesh: bool
    egress: EgressPolicy | None = None
    pre_provisioned_sandbox_id: str | None
    # Absent from the state of a sandbox that sets neither, or that was serialized before they existed.
    entrypoint: tuple[str, ...] | None = None
    cmd: tuple[str, ...] | None = None
    limit_runtime_memory: bool = False


class _LocalDockerSandboxState(BaseModel):
    image: str | None
    supports_background_processes: bool = True
    shell: Literal["bash", "sh"] | None
    default_exec_timeout_seconds: int | None
    setup_script: str | None
    setup_script_timeout_seconds: int | None


class _DangerousLocalSandboxState(BaseModel):
    shell: Literal["bash", "sh"] | None
    default_exec_timeout_seconds: int | None
    workspace: str | None = None
    delete_on_cleanup: bool | None = None


class _BashkitSandboxState(BaseModel):
    instance_id: str | None
    block_private_ips: bool = True


__all__ = [
    "BashkitSandbox",
    "CallbackContext",
    "CallbackSession",
    "KeepCallbackOpen",
    "HookCallbackContext",
    "CustomSandbox",
    "DangerousLocalSandbox",
    "Harness",
    "HarnessSkill",
    "EgressPolicy",
    "Hook",
    "SandboxExecutionResult",
    "LocalDockerSandbox",
    "LocalSkillBundle",
    "LocalSkillFile",
    "MistralSandbox",
    "NoSandbox",
    "PermissionMode",
    "RemoteMCP",
    "UnifiedSerializable",
    "Sandbox",
    "SandboxCallbackContext",
    "SandboxHook",
    "SerializedUnifiedObject",
    "State",
    "ToolCallbackContext",
    "deserialize_unified",
    "file_uploads_issue",
    "requires_on_behalf_of",
    "user_identity_features",
    "check_connectors",
    "connectors_need_programmatic_tool_calling",
    "split_connectors",
    "split_skills",
    "subagents_can_share_sandbox",
]
