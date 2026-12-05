"""Compile SDK-owned sandbox authoring into Vibe Workflow sandbox resources."""

from __future__ import annotations

import copy
import functools
import hashlib
import posixpath
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast, get_args
from uuid import uuid4

import temporalio.exceptions
import temporalio.workflow
from pydantic import JsonValue, TypeAdapter

from mistralai.vibe.harness.app_server.session import SandboxConfig
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.model import validate_saved_state
from mistralai.vibe.harness.runtime.process_transport import TransportBackgroundProcessGateway
from mistralai.vibe.harness.runtime.sandbox import (
    HARNESS_FILES_ROOT,
    BashkitNetworkDefinition,
    BashkitSandboxDefinition,
    CustomSandboxDefinition,
    LocalDockerSandboxDefinition,
    LocalHostSandboxDefinition,
    NoSandboxDefinition,
    SandboxContinuation,
    SandboxDefinition,
    SandboxDriver,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxExecution,
    SandboxFilesFilesystemHandler,
    SandboxHookDefinition,
    SandboxHookPort,
    SandboxHostPort,
    SandboxProcessTransport,
    SandboxProvisioningIdentity,
    SandboxProvisioningStep,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxResource,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    is_setup_script_failure,
    normalized_sandbox_root,
)
from mistralai.vibe.harness.runtime.session.configuration import DeclaredBashMaxTimeout
from mistralai.vibe.harness.runtime.tools import (
    BackgroundProcessToolHandler,
    BuiltinToolHandler,
    build_background_process_tool_handlers,
)
from mistralai.vibe.harness.runtime.tools.handler import FilesystemHandler
from mistralai.vibe_agents.sdk.app.config import KOYEB_SANDBOX_SETUP_FRESH_SANDBOX_ATTEMPTS
from mistralai.vibe_agents.sdk.authoring import contracts, session_input
from mistralai.vibe_agents.sdk.authoring.errors import CodedSessionFailureError, SdkError
from mistralai.vibe_agents.sdk.sandbox.managed import restored_from
from mistralai.vibe_agents.sdk.sandbox.metrics import NOOP_SANDBOX_METRICS, SandboxMetrics
from mistralai.vibe_agents.session_workflow.outputs import WorkspaceSetupFailureCode

from . import effective_settings

if TYPE_CHECKING:
    from mistralai.vibe.harness.runtime.sandbox import SandboxDurability
    from mistralai.vibe_agents.sdk.sandbox.managed import ManagedSandboxDriver
    from mistralai.vibe_agents.sdk.sandbox.proxy_lifecycle import SandboxProxyIdentity

logger = get_logger(__name__)
_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])

type _SandboxHookPoint = Literal["on_create", "on_destroy"]
_SANDBOX_HOOK_POINTS: tuple[_SandboxHookPoint, ...] = get_args(_SandboxHookPoint.__value__)


class SandboxHookFailedError(CodedSessionFailureError, RuntimeError):
    """A sandbox hook's on_create raised in a Workflow-hosted Session, which must fail rather than retry."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code=WorkspaceSetupFailureCode.SANDBOX_HOOK_FAILED)


@dataclass(frozen=True, slots=True)
class BackgroundProcessSessionComposition:
    handler: BackgroundProcessToolHandler | None
    runtime_builtin_tools: dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler]


@dataclass(frozen=True, slots=True)
class LargeOutputComposition:
    policy: core_protocol.LargeOutputPolicy
    filesystem: FilesystemHandler | None


class AgentsSdkSandbox(SandboxHostPort):
    """Bridge SDK-owned authoring into Vibe-owned sandbox resources."""

    def __init__(
        self,
        definition: SandboxDefinition,
        authored: contracts.Sandbox,
        *,
        config: SandboxConfig | None,
        proxy_identity: SandboxProxyIdentity | None = None,
        terminal_hook_failures: bool = False,
        metrics: SandboxMetrics = NOOP_SANDBOX_METRICS,
        session_deadline_unix_seconds: float | None = None,
    ) -> None:
        self.definition = definition
        self._session_deadline_unix_seconds = session_deadline_unix_seconds
        self.config = config
        self._authored = authored
        self._proxy_identity = proxy_identity
        self._terminal_hook_failures = terminal_hook_failures
        self._metrics = metrics
        self._custom: contracts.CustomSandbox | None = None
        self._managed_driver: ManagedSandboxDriver | None = None
        self._session_inputs: Mapping[str, JsonValue] = {}
        self._progress: contracts.SandboxProgressStep | None = None

    def show_progress_with(self, step: contracts.SandboxProgressStep) -> None:
        """Let sandbox hooks show their steps on the Session's sandbox progress notice, through ``step``."""
        self._progress = step

    def bind_session_inputs(self, session_inputs: Mapping[str, JsonValue], *, sandbox_is_live: bool) -> None:
        """Bind the inputs sandbox hooks receive, checking them against every declaration.

        Raises ``ValueError`` when a declared input is missing or does not rebuild into
        its class: sandbox hooks are SDK-owned and absent from the Agent Configuration
        the Harness validates. A live sandbox already ran ``on_create``, so its inputs
        are not checked again: checking them against changed classes could strand it.
        """

        if not sandbox_is_live:
            for consumer, declarations in sandbox_hook_session_input_consumers(self._authored):
                session_input.rebuild_session_inputs(consumer, declarations, session_inputs)
        self._session_inputs = session_inputs

    @property
    def authored(self) -> contracts.Sandbox:
        """The sandbox as the agent declares it."""

        return self._authored

    @property
    def supports_background_processes(self) -> bool:
        """Whether the provider can run the bundled process helper without restrictions."""

        return self._authored.supports_background_processes

    def _session_custom(self) -> contracts.CustomSandbox:
        """This Session's own ``CustomSandbox``, made from the agent's on first use.

        The agent's instance is a template shared by every Session the agent runs: what a
        Session's ``create()`` stores on ``self`` must not reach another Session. A resumed
        Session's is made from its saved state in ``open()`` instead.
        """

        if self._custom is not None:
            return self._custom
        # Every caller has checked that the agent's sandbox is a CustomSandbox, which compile_sandbox
        # always gives a CustomSandboxDefinition.
        authored = cast(contracts.CustomSandbox, self._authored)
        try:
            self._custom = session_custom_sandbox(authored, cast(CustomSandboxDefinition, self.definition).state)
        except Exception as error:
            name = type(authored).__name__
            error.add_note(
                f"While rebuilding {name} for a new Session: each Session runs on its own instance, "
                f"rebuilt from the agent's with {name}.from_unified_state(to_unified_state())."
            )
            raise
        return self._custom

    async def on_session_start(self) -> None:
        if isinstance(self._authored, contracts.CustomSandbox):
            await self._session_custom().on_session_start()

    async def on_session_end(self) -> None:
        if isinstance(self._authored, contracts.CustomSandbox):
            await self._session_custom().on_session_end()

    async def open(
        self,
        definition: CustomSandboxDefinition,
        restored_state: dict[str, JsonValue] | None,
    ) -> SandboxDriver | None:
        del definition
        if isinstance(self._authored, contracts.MistralSandbox):
            self._managed_driver = self._authored._managed_backend().driver(
                self._authored,
                restored_state,
                proxy_identity=self._proxy_identity,
                metrics=self._metrics,
                session_deadline_unix_seconds=self._session_deadline_unix_seconds,
            )
            return self._managed_driver
        if not isinstance(self._authored, contracts.CustomSandbox):
            return None
        custom = (
            self._session_custom()
            if restored_state is None
            else session_custom_sandbox(self._authored, restored_state, saved=True)
        )
        self._custom = custom
        return _ExecutableSandboxDriver(custom) if custom.is_executable else None

    async def prepare_capability_sandbox_access(self) -> None:
        if self._managed_driver is not None:
            await self._managed_driver.ensure_proxy_credentials()

    def provisioning_steps(self) -> tuple[SandboxProvisioningStep, ...]:
        """Build the provider steps that complete a new managed sandbox."""

        if not isinstance(self._authored, contracts.MistralSandbox):
            return ()
        steps: list[SandboxProvisioningStep] = []
        if self._authored._serves_sandbox_proxy:

            async def configure_proxy(sandbox: SandboxHookPort) -> None:
                del sandbox
                current = self._managed_driver
                if current is None:
                    raise RuntimeError("Managed sandbox provisioning driver is unavailable")
                await current.configure_new_proxy()

            steps.append(SandboxProvisioningStep(stage="proxy", run=configure_proxy))
        if self._authored.setup_script:

            async def run_setup_script(sandbox: SandboxHookPort) -> None:
                del sandbox
                current = self._managed_driver
                if current is None:
                    raise RuntimeError("Managed sandbox provisioning driver is unavailable")
                await current.run_setup_script()

            steps.append(
                SandboxProvisioningStep(
                    stage="setup",
                    run=run_setup_script,
                    fresh_sandbox_attempts=KOYEB_SANDBOX_SETUP_FRESH_SANDBOX_ATTEMPTS,
                    is_authored_failure=is_setup_script_failure,
                )
            )
        return tuple(steps)

    async def on_hooks_create(
        self,
        hooks: tuple[SandboxHookDefinition, ...],
        sandbox: SandboxHookPort,
    ) -> None:
        # A sandbox restored from a checkpoint holds what the hooks did on the sandbox it was saved from.
        if self._managed_driver is not None and restored_from(self._managed_driver.state) is not None:
            return
        context = _sandbox_callback_context(sandbox, self._authored, progress=self._progress)
        for hook in _hooks_from_definitions(hooks):
            try:
                await hook.on_create(context, **self._hook_session_inputs(hook, "on_create"))
            except Exception as error:
                # A local Session raises the hook's own exception.
                if not self._terminal_hook_failures:
                    raise
                # A cancel must still cancel the Workflow. A nondeterminism error is
                # recoverable by redeploying, so the Workflow task must retry.
                if temporalio.exceptions.is_cancelled_exception(error):
                    raise
                if isinstance(error, temporalio.workflow.NondeterminismError):
                    raise
                # The message reaches the Workflow output and the control plane, so it names only
                # identifiers; the worker logs the full error when it ends the Session.
                raise SandboxHookFailedError(
                    f"Sandbox hook {type(hook).__name__}.on_create failed with {type(error).__name__}"
                ) from error

    async def on_hooks_destroy(
        self,
        hooks: tuple[SandboxHookDefinition, ...],
        sandbox: SandboxHookPort,
    ) -> None:
        context = _sandbox_callback_context(sandbox, self._authored)
        for hook in reversed(_hooks_from_definitions(hooks)):
            try:
                await hook.on_destroy(context, **self._hook_session_inputs(hook, "on_destroy"))
            except Exception as error:
                # Cleanup continues for the other hooks.
                logger.warning("Sandbox hook on_destroy failed", hook=type(hook).__name__, exc_info=error)

    def _hook_session_inputs(self, hook: contracts.SandboxHook, point: _SandboxHookPoint) -> dict[str, object]:
        declarations = _sandbox_hook_declarations(hook, point)
        if not declarations:
            return {}
        return session_input.rebuild_session_inputs(
            _sandbox_hook_label(hook, point), declarations, self._session_inputs
        )


class _ExecutableSandboxDriver(SandboxDriver):
    def __init__(self, sandbox: contracts.CustomSandbox) -> None:
        self._sandbox = sandbox
        self._workspace = sandbox.workspace

    @property
    def workspace(self) -> str:
        return self._workspace

    @property
    def state(self) -> dict[str, JsonValue]:
        return _JSON_OBJECT.validate_python(self._sandbox.serialize_unified())

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        del identity
        self._workspace = await self._sandbox.create()

    async def delete(self) -> None:
        await self._sandbox.delete()

    async def execute(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult:
        return await self._sandbox.execute(request)

    async def read_file(
        self,
        request: SandboxReadFileRequest,
    ) -> SandboxReadFileResult:
        return await self._sandbox.read_file(request)

    def resolve_files_root(self, namespace: str) -> None:
        normalized_sandbox_root(namespace)
        return None

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        written = await self._sandbox.write_files(request)
        # Skill and hook paths are joined to this root, so author code must return a real sandbox folder.
        return written.model_copy(update={"root": normalized_sandbox_root(written.root)})


def _sandbox_callback_context(
    sandbox: SandboxHookPort,
    authored: contracts.Sandbox,
    *,
    progress: contracts.SandboxProgressStep | None = None,
) -> contracts.SandboxCallbackContext:
    """Give lifecycle hooks the sandbox API an authored Hook gets, the Session's settings, and the
    sandbox progress notice to show their steps on (``on_create`` only)."""

    hook_sandbox = contracts.HookSandbox()
    hook_sandbox.bind(sandbox, inline_writes=temporalio.workflow.in_workflow())
    return contracts.SandboxCallbackContext(
        hook_sandbox,
        _agent_settings=functools.partial(effective_settings.of_sandbox, authored),
        _progress=progress,
    )


def session_custom_sandbox(
    authored: contracts.CustomSandbox, state: Mapping[str, object], *, saved: bool = False
) -> contracts.CustomSandbox:
    """A Session's own instance of the agent's ``authored`` sandbox, from ``state``.

    ``state`` is what the agent's sandbox serializes to, for a new Session, or what a Session saved
    before it resumed (``saved``). A sandbox that implements ``from_unified_state()`` is rebuilt
    with it, by its own class rather than the one registered under its name. One that keeps the
    default holds no state of its own (serialization refuses one that does), so a shallow copy is the
    same sandbox, and its constructor, which may need arguments, is not called again; a resumed one
    takes the policy it saved. Either takes the agent's access level, which the state does not carry.
    """

    if contracts.uses_default_rebuilder(type(authored)):
        custom = copy.copy(authored)
        if saved:
            policy = validate_saved_state(contracts.SerializedUnifiedObject, state).sandbox_policy
            if policy is not None:
                custom._policy = policy
    else:
        custom = contracts.deserialize_unified(
            state,
            expected=contracts.CustomSandbox,
            default_sandbox_policy=authored.policy,
            saved=saved,
            value_type=type(authored),
        )
    custom._access = authored._access
    return custom


def check_custom_sandbox_rebuildable(authored: contracts.Sandbox) -> None:
    """Fail, before any Session runs, for a custom sandbox a Session could not get its own instance of.

    Each new Session rebuilds the agent's sandbox from what it serializes to; a sandbox whose
    ``from_unified_state()`` cannot read what its ``to_unified_state()`` writes would fail every one.
    """

    if not isinstance(authored, contracts.CustomSandbox):
        return
    try:
        session_custom_sandbox(authored, _JSON_OBJECT.validate_python(authored.serialize_unified()))
    except Exception as error:
        name = type(authored).__name__
        raise SdkError(
            f"Sandbox {name} cannot be rebuilt from its saved state: {type(error).__name__}: {error}. "
            f"Each session runs on its own instance, rebuilt with {name}.from_unified_state(to_unified_state()): "
            "save there everything the sandbox needs, constructor arguments included."
        ) from error


def compile_sandbox(
    authored: contracts.Sandbox,
    *,
    proxy_identity: SandboxProxyIdentity | None = None,
    session_id: str | None = None,
    terminal_hook_failures: bool = False,
    metrics: SandboxMetrics = NOOP_SANDBOX_METRICS,
    session_deadline_unix_seconds: float | None = None,
) -> AgentsSdkSandbox:
    """Compile SDK-owned sandbox authoring into one Vibe resource definition.

    ``terminal_hook_failures`` turns an ``on_create`` error into ``SandboxHookFailedError``,
    which a Workflow-hosted Session maps to a terminal failure instead of retrying its
    Workflow task. Without it, the hook's own exception propagates.

    ``session_deadline_unix_seconds`` is the last moment the Session can run. A managed
    sandbox without an explicit lifetime lives until then, a replacement included.
    """

    hooks = tuple(
        SandboxHookDefinition(state=_JSON_OBJECT.validate_python(hook.serialize_unified())) for hook in authored.hooks
    )
    match authored:
        case contracts.NoSandbox():
            definition: SandboxDefinition = NoSandboxDefinition()
        case contracts.MistralSandbox():
            definition = CustomSandboxDefinition(
                state=_JSON_OBJECT.validate_python(authored.serialize_unified()),
                executable=True,
                hooks=hooks,
            )
        case contracts.LocalDockerSandbox():
            definition = LocalDockerSandboxDefinition(
                network="none" if authored.network.mode == "none" else "all",
                image=authored.image,
                shell=authored.shell,
                default_exec_timeout_seconds=authored.default_exec_timeout_seconds,
                setup_script=authored.setup_script,
                setup_script_timeout_seconds=authored.setup_script_timeout_seconds,
                hooks=hooks,
            )
        case contracts.DangerousLocalSandbox():
            definition = LocalHostSandboxDefinition(
                shell=authored.shell,
                default_exec_timeout_seconds=authored.default_exec_timeout_seconds,
                workspace=authored.workspace,
                delete_on_cleanup=authored.delete_on_cleanup,
                # A Session's served files keep their paths when a new process reopens it.
                instance_id=None if session_id is None else hashlib.sha256(session_id.encode()).hexdigest()[:20],
                hooks=hooks,
            )
        case contracts.BashkitSandbox():
            definition = BashkitSandboxDefinition(
                instance_id=_session_instance_id(authored.instance_id, session_id),
                network=_bashkit_network(authored),
                hooks=hooks,
            )
        case contracts.CustomSandbox():
            definition = CustomSandboxDefinition(
                state=_JSON_OBJECT.validate_python(authored.serialize_unified()),
                executable=authored.is_executable,
                delete_on_cleanup=authored.delete_on_cleanup,
                hooks=hooks,
            )
        case _:
            raise TypeError(f"Unified Harness does not support sandbox {type(authored).__name__}")
    config = (
        None
        if isinstance(authored, contracts.NoSandbox)
        else SandboxConfig(
            type="managed" if authored.is_executable else "local",
            options={
                "agents_sdk_state": _JSON_OBJECT.validate_python(authored.serialize_unified()),
                effective_settings.SANDBOX_OPTIONS_KEY: effective_settings.of_sandbox(authored).model_dump(mode="json"),
            },
        )
    )
    return AgentsSdkSandbox(
        definition,
        authored,
        config=config,
        proxy_identity=proxy_identity,
        terminal_hook_failures=terminal_hook_failures,
        metrics=metrics,
        session_deadline_unix_seconds=session_deadline_unix_seconds,
    )


def needs_sandbox_at_open(authored: contracts.Sandbox, *, scans_workspace_skills: bool) -> bool:
    """Whether a Session must create its sandbox before the first model completion.

    A ``MistralSandbox`` is created on its first use, and its setup script and hooks run
    then, as they do for a replacement sandbox. It is created at open when it names a
    running sandbox to use, or when the skill catalog needs a scan of the sandbox; any
    other sandbox is too. Reads only configuration, so it answers the same on every
    replay and after Continue-As-New.
    """

    if not isinstance(authored, contracts.MistralSandbox):
        return True
    return bool(authored.pre_provisioned_sandbox_id) or scans_workspace_skills


async def open_sandbox_resource(
    sandbox_host: AgentsSdkSandbox,
    *,
    execution: SandboxExecution,
    bash_max_timeout: DeclaredBashMaxTimeout,
    restored: SandboxContinuation | None = None,
    provisioning_timeout_seconds: float | None = None,
    skills: SandboxProvisioningStep | None = None,
    durability: SandboxDurability | None = None,
) -> SandboxResource:
    """Compose a root resource with its provider steps, without provisioning it.

    ``skills`` writes the root's skills into each sandbox the resource provisions, after the hooks.
    """

    return await SandboxResource.compose(
        sandbox_host.definition,
        execution=execution,
        config=sandbox_host.config,
        restored=restored,
        host=sandbox_host,
        bash_max_timeout=bash_max_timeout,
        provisioning_timeout_seconds=provisioning_timeout_seconds,
        provisioning_steps=(*sandbox_host.provisioning_steps(), *((skills,) if skills is not None else ())),
        durability=durability,
    )


def sandbox_hook_session_input_consumers(
    authored: contracts.Sandbox,
) -> list[tuple[str, Mapping[str, type[session_input.SessionInput]]]]:
    """Name each sandbox hook point with the Session inputs its signature declares."""

    # Hooks run only once a sandbox is provisioned: NoSandbox and a non-executable
    # CustomSandbox never fire them, so their declarations require nothing.
    if not authored.is_executable:
        return []
    return [
        (
            _sandbox_hook_label(hook, point),
            _sandbox_hook_declarations(hook, point),
        )
        for hook in authored.hooks
        for point in _SANDBOX_HOOK_POINTS
    ]


def _sandbox_hook_declarations(
    hook: contracts.SandboxHook, point: _SandboxHookPoint
) -> Mapping[str, type[session_input.SessionInput]]:
    return session_input.method_session_inputs(contracts.SandboxHook, hook, point)


def _sandbox_hook_label(hook: contracts.SandboxHook, point: _SandboxHookPoint) -> str:
    return f"sandbox hook {type(hook).__name__}.{point}"


def build_background_process_handler(
    sandbox: SandboxResource,
) -> BackgroundProcessToolHandler | None:
    """Build process tooling only for sandboxes with an operating-system shell."""

    if isinstance(
        sandbox.command_environment,
        (
            core_protocol.DisabledCommandEnvironment,
            core_protocol.InMemoryBashCommandEnvironment,
        ),
    ):
        return None
    return BackgroundProcessToolHandler(
        TransportBackgroundProcessGateway(SandboxProcessTransport(sandbox, calls=sandbox.execution))
    )


def compose_background_process_session(
    sandbox: SandboxResource,
    sandbox_host: AgentsSdkSandbox,
    *,
    enabled: bool = True,
) -> BackgroundProcessSessionComposition:
    """Compose sandbox tools with process support when the Session permits it."""

    handler = (
        build_background_process_handler(sandbox) if enabled and sandbox_host.supports_background_processes else None
    )
    runtime_builtin_tools = dict(sandbox.handlers)
    if handler is not None:
        runtime_builtin_tools.update(build_background_process_tool_handlers(handler))
    return BackgroundProcessSessionComposition(
        handler=handler,
        runtime_builtin_tools=runtime_builtin_tools,
    )


def default_large_output_policy(sandbox: SandboxResource) -> core_protocol.LargeOutputPolicy:
    """Save an oversized tool result as a sandbox file the model can read back.

    A sandbox that cannot hold files keeps the Harness default: the result is truncated in place.
    """

    if sandbox.resolve_files_root(HARNESS_FILES_ROOT) is None:
        return core_protocol.DisabledLargeOutputPolicy()
    return core_protocol.FilesystemLargeOutputPolicy()


def compose_large_output(
    sandbox: SandboxResource,
    policy: core_protocol.LargeOutputPolicy,
    *,
    session_id: str,
) -> LargeOutputComposition:
    """Bind ``policy`` to a writer that keeps each Session's files apart in a shared sandbox."""

    if policy.mode != "filesystem":
        return LargeOutputComposition(policy=policy, filesystem=None)
    return LargeOutputComposition(
        policy=policy,
        filesystem=SandboxFilesFilesystemHandler(sandbox, root=posixpath.join(HARNESS_FILES_ROOT, session_id)),
    )


def _hooks_from_definitions(
    hooks: tuple[SandboxHookDefinition, ...],
) -> list[contracts.SandboxHook]:
    return [
        cast(
            contracts.SandboxHook,
            contracts.deserialize_unified(
                cast(dict[str, object], definition.state),
                expected=contracts.SandboxHook,
            ),
        )
        for definition in hooks
    ]


def _bashkit_network(authored: contracts.BashkitSandbox) -> BashkitNetworkDefinition | None:
    # Bashkit refuses every connection when it gets no network, and matches each allowed entry as
    # a URL prefix, scheme included. An allowed host is reached over HTTPS only, so nothing the
    # sandbox sends to it, a bound header included, travels in clear text.
    network = authored.network
    if network.mode == "none":
        return None
    if network.mode == "all":
        return BashkitNetworkDefinition(allow_all=True, block_private_ips=authored.block_private_ips)
    return BashkitNetworkDefinition(
        allow=tuple(f"https://{host}" for host in network.hosts),
        block_private_ips=authored.block_private_ips,
    )


def _session_instance_id(instance_id: str | None, session_id: str | None) -> str:
    # One authored sandbox serves every Session of its agent. Bashkit keys its host folders by
    # instance, so each Session gets its own: otherwise one Session's close deletes another's files.
    if session_id is None:
        return instance_id or str(uuid4())
    session_key = hashlib.sha256(session_id.encode()).hexdigest()
    if instance_id is None:
        # Named after the Session alone, so a new process that reopens it gets the same folders.
        return session_key[:20]
    return f"{instance_id}-{session_key[:12]}"


__all__ = [
    "AgentsSdkSandbox",
    "BackgroundProcessSessionComposition",
    "SandboxHookFailedError",
    "build_background_process_handler",
    "compile_sandbox",
    "compose_background_process_session",
    "needs_sandbox_at_open",
    "open_sandbox_resource",
    "sandbox_hook_session_input_consumers",
]
