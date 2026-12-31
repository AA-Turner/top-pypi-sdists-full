"""Lifecycle orchestration for Harness sandboxes."""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine, Sequence
from contextlib import AbstractContextManager, nullcontext, suppress
from dataclasses import dataclass
from typing import Protocol, cast, runtime_checkable

from ...app_server.session import SandboxHarnessState
from ...core import protocol as core_protocol
from ..agents.models import RootSandboxReference
from ..errors import HarnessTurnFailedError
from ..logging import get_logger
from ..process_transport import TransportBackgroundProcessGateway
from ..sandbox_loss import is_sandbox_cannot_start_commands_error, is_sandbox_lost_error
from ..session.configuration import (
    BashMaxTimeoutRefusedError,
    DeclaredBashMaxTimeout,
)
from ..task_ownership import wait_for_owned_task
from ..tools.handler import BuiltinToolHandler
from ..tools.processes import BackgroundProcessToolHandler, process_operation_changes_sandbox
from ..tools.sandbox import BashCommandGuard, builtin_tool_changes_sandbox
from . import drivers
from .activity_errors import (
    is_activity_error,
    is_cancelled_exception,
    is_retryable,
)
from .checkpoints import SandboxCheckpoints, SandboxDriverBinding, SandboxDurability
from .definitions import (
    BashkitNetworkDefinition,
    BashkitSandboxDefinition,
    CommandCeiling,
    CustomSandboxDefinition,
    JsonObject,
    LocalDockerContainerOptions,
    LocalDockerMountDefinition,
    LocalDockerSandboxDefinition,
    LocalHostSandboxDefinition,
    NoSandboxDefinition,
    ReadySandbox,
    SandboxCheckpointing,
    SandboxCheckpointOwner,
    SandboxCommandCeiling,
    SandboxContinuation,
    SandboxDefinition,
    SandboxDriver,
    SandboxExecution,
    SandboxHookDefinition,
    SandboxHookPort,
    SandboxHostPort,
    SandboxPartialResultsReader,
    SandboxProcessReset,
    SandboxProvisioningIdentity,
    SandboxProvisioningStepStage,
    SandboxReplacementReason,
    SandboxRuntimeFolders,
    SandboxUnnamedSignalExit,
    UnprovisionedSandbox,
)
from .files import (
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    normalized_sandbox_root,
)
from .partial_results import show_command_partial_results_at
from .port import (
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxPort,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxTools,
    SandboxTransportSettings,
)
from .processes import SandboxProcessTransport
from .provisioning import (
    SandboxProvisioningError,
    SandboxProvisioningProgressStage,
    SandboxProvisioningStage,
    is_setup_script_failure,
)
from .recovery import ProcessReset, recovering_unstartable_commands

logger = get_logger(__name__)

# How long close and continue-as-new wait for in-flight provisioning before cancelling it.
PROVISIONING_SETTLE_GRACE_SECONDS = 30.0

type SandboxProvisioningStepRun = Callable[[SandboxHookPort], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class SandboxProvisioningStep:
    """One host-owned provisioning step that runs on the raw sandbox driver."""

    stage: SandboxProvisioningStepStage
    run: SandboxProvisioningStepRun
    # A retryable failure reruns the sequence on a new sandbox, up to this many in total.
    fresh_sandbox_attempts: int = 1
    # Whether this step's own failure is the agent author's code failing, such as a setup
    # script exiting non-zero: another sandbox cannot do better, so the failure is not retryable.
    is_authored_failure: Callable[[BaseException], bool] = lambda error: False


class SandboxProvisioningObserver(Protocol):
    """Hears each provisioning run: its start, every stage it enters, and its outcome.

    A run that retries on a new sandbox enters ``create`` again. Calls are awaited in
    order on the provisioning path, so an observer must not raise. Every run that
    started ends with exactly one of ``provisioning_finished`` and
    ``provisioning_cancelled``.
    """

    async def provisioning_started(self, identity: SandboxProvisioningIdentity) -> None: ...

    async def stage_started(self, stage: SandboxProvisioningProgressStage) -> None: ...

    async def provisioning_finished(self, error: SandboxProvisioningError | None) -> None: ...

    async def provisioning_cancelled(self) -> None:
        """The run was cancelled before its outcome, for example when its Session closed."""
        ...


@runtime_checkable
class BorrowableSandboxDriver(Protocol):
    """A created sandbox driver whose environment child Sessions may borrow."""

    def root_reference(self) -> RootSandboxReference: ...

    async def confirm_present(self) -> None:
        """Raise ``WorkflowSandboxLostError`` only when the provider confirms the sandbox is gone.

        Any other answer counts as present: the child's attach checks the sandbox again.
        """
        ...


@dataclass(frozen=True, slots=True)
class _Unprovisioned:
    """No owned physical sandbox exists; the next attempt creates ``next``."""

    next: SandboxProvisioningIdentity
    # The driver still describes a lost sandbox and must be rebuilt before creating.
    stale_driver: bool = False


@dataclass(frozen=True, slots=True)
class _Candidate:
    """A physical sandbox for ``identity`` exists but has not finished provisioning."""

    identity: SandboxProvisioningIdentity
    # Its deletion failed: it may still exist, but no later attempt may reattach its driver.
    stale_driver: bool = False


@dataclass(frozen=True, slots=True)
class _Ready:
    """A provisioned physical sandbox."""

    identity: SandboxProvisioningIdentity


type _SandboxState = _Unprovisioned | _Candidate | _Ready


class _NoSandboxDriver(SandboxDriver):
    def resolve_files_root(self, namespace: str) -> None:
        normalized_sandbox_root(namespace)
        return None

    @property
    def workspace(self) -> str:
        raise RuntimeError("No sandbox is configured")

    @property
    def state(self) -> JsonObject:
        return {}

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        del identity

    async def delete(self) -> None:
        return None

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        del request
        raise RuntimeError("No sandbox is configured")

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        del request
        raise RuntimeError("No sandbox is configured")

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        del request
        raise RuntimeError("No sandbox is configured")


class _BorrowedSandboxDriver(SandboxDriver):
    """Use a host-owned sandbox without taking responsibility for its lifecycle."""

    def __init__(self, sandbox: SandboxPort) -> None:
        self._sandbox = sandbox

    def resolve_files_root(self, namespace: str) -> None:
        normalized_sandbox_root(namespace)
        return None

    @property
    def workspace(self) -> str:
        return self._sandbox.workspace

    @property
    def state(self) -> JsonObject:
        return {}

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        del identity

    async def delete(self) -> None:
        return None

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        return await self._sandbox.execute(request)

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        return await self._sandbox.read_file(request)

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        del request
        raise RuntimeError("A borrowed sandbox cannot write files: its owner manages its content")


class _RawSandboxPort:
    """The driver itself, for provisioning steps that must not trigger readiness recursively."""

    def __init__(self, driver: SandboxDriver) -> None:
        self._driver = driver

    @property
    def workspace(self) -> str:
        return self._driver.workspace

    @property
    def exists(self) -> bool:
        return True

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        return await self._driver.execute(request)

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        return await self._driver.read_file(request)

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        return await self._driver.write_files(request)


async def _tell_observer(notification: Coroutine[object, object, None]) -> None:
    """Let the observer finish telling a run's start or outcome, then re-raise a cancellation.

    Settlement cancels a run once; landing while the observer publishes, it would cut the
    publish and leave the run's progress open for good.
    """

    _, cancellation = await wait_for_owned_task(
        asyncio.create_task(notification),
        failure_note="Sandbox provisioning observer also failed",
    )
    if cancellation is not None:
        raise cancellation


class SandboxResource:
    """Own one Vibe sandbox, its tool handlers, lifecycle, and continuation state.

    ``compose`` builds the resource without creating a new physical sandbox. Every
    sandbox-backed operation goes through ``ensure_ready``, which runs the
    provisioning sequence once: create, the host-supplied proxy, setup and workspace
    steps, lifecycle hooks, then skills. ``open`` preserves the eager public contract by
    composing and provisioning before it returns.
    """

    def __init__(
        self,
        definition: SandboxDefinition,
        *,
        execution: SandboxExecution,
        config: SandboxHarnessState | None = None,
        restored: SandboxContinuation | None = None,
        host: SandboxHostPort | None = None,
        bash_max_timeout: DeclaredBashMaxTimeout,
        provisioning_timeout_seconds: float | None = None,
        provisioning_steps: Sequence[SandboxProvisioningStep] = (),
        replace_on_loss: bool = True,
        durability: SandboxDurability | None = None,
        transport: SandboxTransportSettings | None = None,
    ) -> None:
        self._definition = definition
        self._execution = execution
        self._transport = SandboxTransportSettings() if transport is None else transport
        self._durability = durability
        self._replace_on_loss = replace_on_loss
        self._config = config
        self._restored = restored
        self._host = host
        self._bash_max_timeout = bash_max_timeout
        self._provisioning_timeout_seconds = provisioning_timeout_seconds
        self._driver: SandboxDriver = _NoSandboxDriver()
        restored_sandbox = restored.sandbox if restored is not None else UnprovisionedSandbox()
        self._state: _SandboxState = _Unprovisioned(
            next=(
                restored_sandbox.next_identity
                if isinstance(restored_sandbox, UnprovisionedSandbox)
                else restored_sandbox.identity.next_attempt()
            )
        )
        self._session_started = False
        self._provisioning: asyncio.Task[None] | None = None
        self._settling: asyncio.Task[None] | None = None
        self._closing: asyncio.Task[None] | None = None
        self._steps = tuple(provisioning_steps)
        self._closed = False
        self._preserve_for_continuation = False
        self._loss_listener: Callable[[SandboxReplacementReason], None] | None = None
        # Deletes of released sandboxes that no caller waits for; close() waits for them.
        self._background_deletes: set[asyncio.Task[None]] = set()
        self._provisioning_observer: SandboxProvisioningObserver | None = None
        self.handlers: dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler] = {}
        self.command_environment: core_protocol.CommandEnvironment = (
            core_protocol.DisabledCommandEnvironment()
        )

    @classmethod
    async def open(
        cls,
        definition: SandboxDefinition,
        *,
        execution: SandboxExecution,
        config: SandboxHarnessState | None = None,
        restored: SandboxContinuation | None = None,
        host: SandboxHostPort | None = None,
        bash_max_timeout: DeclaredBashMaxTimeout,
        provisioning_timeout_seconds: float | None = None,
        provisioning_steps: Sequence[SandboxProvisioningStep] = (),
        replace_on_loss: bool = True,
        durability: SandboxDurability | None = None,
        transport: SandboxTransportSettings | None = None,
    ) -> "SandboxResource":
        """Open an eager sandbox resource, preserving the existing public contract."""

        resource = await cls.compose(
            definition,
            execution=execution,
            config=config,
            restored=restored,
            host=host,
            bash_max_timeout=bash_max_timeout,
            provisioning_timeout_seconds=provisioning_timeout_seconds,
            provisioning_steps=provisioning_steps,
            replace_on_loss=replace_on_loss,
            durability=durability,
            transport=transport,
        )
        await resource.provision_at_open()
        return resource

    @classmethod
    async def compose(
        cls,
        definition: SandboxDefinition,
        *,
        execution: SandboxExecution,
        config: SandboxHarnessState | None = None,
        restored: SandboxContinuation | None = None,
        host: SandboxHostPort | None = None,
        bash_max_timeout: DeclaredBashMaxTimeout,
        provisioning_timeout_seconds: float | None = None,
        provisioning_steps: Sequence[SandboxProvisioningStep] = (),
        replace_on_loss: bool = True,
        durability: SandboxDurability | None = None,
        transport: SandboxTransportSettings | None = None,
    ) -> "SandboxResource":
        """Compose a resource and reattach restored state without creating a new sandbox.

        ``bash_max_timeout`` is the bash maximum the Session's Host declares, as
        ``declared_bash_max_timeout`` resolves it; it has no default, so the sandbox never
        checks another number than the Host runs. A sandbox whose driver has a
        ``SandboxCommandCeiling`` below it is refused before it is created.

        ``execution`` is where the host runs the sandbox: in the calling process, or as a
        Workflow's activities.

        ``durability`` prepares the workspace of each new sandbox and, for a
        ``SandboxCheckpointing`` driver, names the checkpoint a new sandbox is created from.

        ``transport`` is the operator settings the sandbox's tools run under, such as how much
        of a bash command's output they keep; its defaults apply when the Host states none.
        """

        resource = cls(
            definition,
            execution=execution,
            config=config,
            restored=restored,
            host=host,
            bash_max_timeout=bash_max_timeout,
            provisioning_timeout_seconds=provisioning_timeout_seconds,
            provisioning_steps=provisioning_steps,
            replace_on_loss=replace_on_loss,
            durability=durability,
            transport=transport,
        )
        try:
            await resource._compose()
        except BaseException as setup_error:
            await resource._close_after_failure(setup_error)
            raise
        return resource

    @classmethod
    def from_borrowed_sandbox(
        cls,
        sandbox: SandboxPort,
        *,
        execution: SandboxExecution,
        bash_guard: BashCommandGuard | None = None,
        command_environment: core_protocol.CommandEnvironment | None = None,
        bash_max_timeout: DeclaredBashMaxTimeout,
        transport: SandboxTransportSettings | None = None,
    ) -> "SandboxResource":
        """Bind Vibe tool handlers to a sandbox whose owner manages its lifecycle.

        A borrowed sandbox with a ``SandboxCommandCeiling`` refuses a bash maximum
        above it, as ``open`` does.
        """

        resource = cls(
            NoSandboxDefinition(),
            execution=execution,
            bash_max_timeout=bash_max_timeout,
            replace_on_loss=False,
            transport=transport,
        )
        _refuse_bash_max_above_ceiling(sandbox, bash_max_timeout)
        resource._driver = _BorrowedSandboxDriver(sandbox)
        resource._state = _Ready(identity=resource._next_identity())
        resource.command_environment = command_environment or core_protocol.UnixCommandEnvironment()
        resource.handlers = SandboxTools(
            resource,
            resource._transport,
            bash_guard=bash_guard,
            command_environment=resource.command_environment,
            calls=execution,
            runtime_folders=_runtime_folders(sandbox),
        ).handlers
        return resource

    @property
    def execution(self) -> SandboxExecution:
        """Where the host runs this sandbox, which a transport built over it must also use."""
        return self._execution

    @property
    def transport(self) -> SandboxTransportSettings:
        """The Host's settings for this sandbox's tools, which a transport built over it must
        also run under."""
        return self._transport

    @property
    def workspace(self) -> str | None:
        return None if isinstance(self._driver, _NoSandboxDriver) else self._driver.workspace

    def resolve_files_root(self, namespace: str) -> str | None:
        """Map a file namespace to its destination, or None when writes are unsupported."""
        return self._driver.resolve_files_root(namespace)

    @property
    def is_ready(self) -> bool:
        """Whether a physical sandbox exists, or none is configured."""

        return isinstance(self._state, _Ready) or isinstance(self._driver, _NoSandboxDriver)

    def root_reference(self) -> RootSandboxReference | None:
        """Return the identity a child Session may borrow, never provisioning state.

        Provider-specific drivers (for example the SDK's Koyeb driver) opt in by
        implementing ``BorrowableSandboxDriver``. A child reopens the borrowed
        environment through ``open`` with the same definition, minus lifecycle
        hooks and deletion, so it never owns that lifecycle. The caller ensures
        the sandbox is ready first.
        """

        if isinstance(self._driver, _NoSandboxDriver):
            return None
        return self._require_borrowable_driver().root_reference()

    async def ensure_lendable(self) -> None:
        """Make ready the sandbox a child spawned now borrows; replace one confirmed gone.

        Spawning depends on the sandbox as any sandbox-backed operation does: it provisions
        first, and a confirmed loss marks the observed generation lost. The presence check has
        no effect in the sandbox, so after a loss the next generation is provisioned at once.
        ``root_reference`` then names the sandbox to lend.
        """

        await self.ensure_ready()
        if isinstance(self._driver, _NoSandboxDriver):
            return
        observed_generation = self.current_generation
        try:
            await self._require_borrowable_driver().confirm_present()
        except BaseException as error:
            if observed_generation is None or not is_sandbox_lost_error(error):
                raise
            self.mark_lost(observed_generation)
        # Also covers a loss another caller confirmed while this one checked.
        await self.ensure_ready()

    def _require_borrowable_driver(self) -> BorrowableSandboxDriver:
        if not isinstance(self._driver, BorrowableSandboxDriver):
            raise ValueError(
                "Independent Workflow children currently require a borrowable Sandbox or no Sandbox"
            )
        return self._driver

    @property
    def definition(self) -> SandboxDefinition:
        return self._definition

    @property
    def config(self) -> SandboxHarnessState | None:
        if isinstance(self._definition, NoSandboxDefinition):
            return None
        if isinstance(self._definition, CustomSandboxDefinition):
            return self._config
        return SandboxHarnessState(
            type="local",
            options={"definition": self._definition.model_dump(mode="json")},
        )

    @property
    def continuation(self) -> SandboxContinuation:
        """The whole carried state, the checkpoints' included: read it at export only. Per command,
        read `continued_sandbox` or `provider_state`, which leave the checkpoints unread."""

        return SandboxContinuation(
            sandbox=self.continued_sandbox,
            session_started=self._session_started,
            checkpoints=self.carried_checkpoints,
        ).model_copy(update=self._restored.model_extra if self._restored is not None else None)

    @property
    def continued_sandbox(self) -> ReadySandbox | UnprovisionedSandbox:
        """The sandbox part of `continuation`: the ready sandbox, or the generation the next
        provisioning creates."""

        if isinstance(self._state, _Ready):
            return ReadySandbox(
                generation=self._state.identity.generation,
                attempt=self._state.identity.attempt,
                provider_state=self._driver.state,
            )
        next_identity = self._next_identity()
        return UnprovisionedSandbox(
            next_generation=next_identity.generation, next_attempt=next_identity.attempt
        )

    @property
    def provider_state(self) -> JsonObject | None:
        """The ready sandbox's provider state, ``None`` while no sandbox is ready."""

        return self._driver.state if isinstance(self._state, _Ready) else None

    @property
    def carried_checkpoints(self) -> JsonObject | None:
        # A run with no durability forgets the state: its commands went uncounted.
        return self._durability.continuation() if self._durability is not None else None

    @property
    def current_generation(self) -> int | None:
        """The ready generation an operation may observe."""

        return self._state.identity.generation if isinstance(self._state, _Ready) else None

    @property
    def exists(self) -> bool:
        """Whether a sandbox is provisioned now: not before the first, after a loss until the next,
        nor when none is configured (where ``is_ready`` is true)."""

        return self.current_generation is not None

    @property
    def replaces_on_loss(self) -> bool:
        """Whether this resource owns replacement after confirmed loss."""

        return self._replace_on_loss

    def mark_lost(
        self, observed_generation: int, *, reason: SandboxReplacementReason = "lost"
    ) -> None:
        """Forget one confirmed-lost generation without deleting its absent provider resource."""

        if (
            self._closed
            # A borrowed sandbox's owner replaces it; the borrower must never provision its own.
            or not self._replace_on_loss
            or not isinstance(self._state, _Ready)
            or self._state.identity.generation != observed_generation
        ):
            return
        self._forget(self._state, reason)

    def _forget(self, ready: _Ready, reason: SandboxReplacementReason) -> None:
        self._state = _Unprovisioned(next=ready.identity.next_generation(), stale_driver=True)
        # The durability hears every loss itself: no coordinator listens while a local root is
        # unloaded, though its children keep using the sandbox.
        if self._durability is not None:
            self._durability.lost()
        if self._loss_listener is not None:
            self._loss_listener(reason)

    async def release(self) -> bool:
        """Delete the ready sandbox while the Session goes on; return whether one was deleted.

        The next sandbox operation provisions a new generation, exactly as after a confirmed
        loss: the workspace and its processes are gone, and the loss listener hears of it.
        The state changes before the delete, so an operation that arrives meanwhile
        provisions the new generation instead of reaching the sandbox being deleted. A failed
        delete is raised but keeps that change: the old sandbox is no longer used, and the
        provider's lease deletes it.
        """

        cleanup = self._start_release("idle_release")
        if cleanup is None:
            return False
        _, cancellation = await wait_for_owned_task(
            cleanup, failure_note="Sandbox release also failed"
        )
        if cancellation is not None:
            raise cancellation
        return True

    async def replace_unhealthy(self) -> bool:
        """Forget a sandbox that can no longer start processes, as ``release`` does, and return
        without waiting for its delete: the destroy hooks and the provider's delete may take
        minutes in such a sandbox. ``close`` waits for that delete; a failed one is logged."""

        cleanup = self._start_release("unhealthy")
        if cleanup is None:
            return False
        self._background_deletes.add(cleanup)
        cleanup.add_done_callback(self._background_delete_done)
        return True

    def _start_release(self, reason: SandboxReplacementReason) -> asyncio.Task[None] | None:
        if (
            self._closed
            or not self._replace_on_loss
            or not isinstance(self._state, _Ready)
            or self._provisioning is not None
        ):
            return None
        driver = self._driver
        port = self._hook_port()
        self._forget(self._state, reason)
        # One owned task: a cancel during the destroy hooks must not skip the delete, since the
        # state above already forgot this sandbox and close() would no longer delete it.
        return asyncio.create_task(self._delete_released(driver, port))

    def _background_delete_done(self, task: asyncio.Task[None]) -> None:
        self._background_deletes.discard(task)
        if task.cancelled() or (error := task.exception()) is None:
            return
        # The sandbox is already forgotten; the provider's lease deletes it.
        logger.warning(
            "Released sandbox was not deleted",
            error_type=type(error).__name__,
            error=str(error),
        )

    async def _delete_released(self, driver: SandboxDriver, port: SandboxHookPort) -> None:
        if self._hooks:
            with suppress(Exception):
                await self._require_host().on_hooks_destroy(self._hooks, port)
        if self._deletes_on_cleanup:
            await driver.delete()

    @property
    def durability(self) -> SandboxDurability | None:
        return self._durability

    def writing(self) -> AbstractContextManager[None]:
        """Count the block as one change to the sandbox, for a tool that reaches it without this
        resource; ``execute`` and ``write_files`` count their own."""

        return self._durability.writing() if self._durability is not None else nullcontext()

    def on_loss(self, listener: Callable[[SandboxReplacementReason], None]) -> None:
        """Call ``listener`` each time ``mark_lost`` forgets a ready generation."""

        if self._loss_listener is not None:
            raise RuntimeError("Sandbox loss listener is already set")
        self._loss_listener = listener

    def remove_loss_listener(self, listener: Callable[[SandboxReplacementReason], None]) -> None:
        """Stop calling ``listener``, but keep a newer listener set since.

        Compared with ``==``: callers pass a bound method, which is a new object each access.
        """

        if self._loss_listener == listener:
            self._loss_listener = None

    def on_provisioning(self, observer: SandboxProvisioningObserver) -> None:
        """Report every provisioning run that starts after this call to ``observer``."""

        if self._provisioning_observer is not None:
            raise RuntimeError("Sandbox provisioning observer is already set")
        self._provisioning_observer = observer

    @property
    def replacement_pending(self) -> bool:
        """Whether an earlier sandbox of the Session, lost or released, awaits its replacement.

        Only ``mark_lost`` and ``release`` move to the next generation; failed attempts and
        cleanup move to the next attempt of the same one. So a sandbox that is not ready with
        a generation above 1 replaces an earlier one, also after a failed replacement attempt
        and after Continue-As-New.
        """

        # Closing a ready replacement moves it back to unprovisioned with the same generation.
        if self._closed or isinstance(self._state, _Ready):
            return False
        return self._replaces_earlier_sandbox

    def prepare_continuation(self) -> None:
        self._preserve_for_continuation = True

    @property
    def kept_for_continuation(self) -> bool:
        """Whether a next run takes this sandbox, so the Session's checkpoints are still needed."""

        return self._preserve_for_continuation

    async def discard_continuation(self) -> None:
        """Run the cleanup a close for continuation skipped, when no next run takes the sandbox.

        A Host calls this after the close, when it cannot start the next run after all, so the
        sandbox it kept does not wait for a reaper. Does nothing unless the sandbox was kept for a
        continuation.
        """
        if not self._preserve_for_continuation:
            return
        self._preserve_for_continuation = False
        # The close skipped the cleanup: run it once, as the close would have.
        self._closing = asyncio.create_task(self._close_owned_resource())
        _, cancellation = await wait_for_owned_task(
            self._closing,
            failure_note="Sandbox cleanup also failed",
        )
        if cancellation is not None:
            raise cancellation

    async def ensure_ready(self) -> None:
        """Run the provisioning sequence once, shared by every concurrent caller.

        Cancelling one caller does not cancel creation another caller waits on.
        Raises ``SandboxProvisioningError``; the resource then stays unprovisioned,
        and a later call runs the sequence again from a clean sandbox.
        """

        # A closed resource never provisions; an operation then reaches the driver and
        # fails the way it did before lazy creation, for example as an unavailable sandbox.
        if self.is_ready or self._closed:
            return
        if self._provisioning is None:
            # The task copies the context: a first command that shows partial results must not
            # hand its target to the provisioning commands it starts, nor its recovery of the
            # commands the sandbox cannot start, which provisioning does not read.
            with show_command_partial_results_at(None), recovering_unstartable_commands(False):
                self._provisioning = asyncio.create_task(self._provision())
            self._provisioning.add_done_callback(_consume_provisioning_result)
        task = self._provisioning
        # asyncio.wait does not propagate caller cancellation into the shared task.
        # Python 3.14's asyncio.shield logs a later inner failure when its only
        # outer waiter is cancelled, even when the resource retrieves the task result.
        await asyncio.wait({task})
        # Settlement cancels the shared task, not this caller, and an activity step it cancels ends
        # the task with Temporal's cancellation: re-raised, either would end a caller nobody
        # cancelled as cancelled. Settlement can land after the sandbox became ready.
        error = None if task.cancelled() else task.exception()
        cancelled = task.cancelling() > 0 and (
            task.cancelled() or (error is not None and is_cancelled_exception(error))
        )
        if not cancelled:
            task.result()
        elif not self.is_ready:
            raise SandboxProvisioningError(
                "Sandbox provisioning was cancelled before the sandbox was ready",
                stage="timeout",
                retryable=True,
                replacing=self._replaces_earlier_sandbox,
            )

    async def provision_at_open(self) -> None:
        """Provision a composed resource, failing startup the way eager ``open`` does.

        Raises ``SandboxProvisioningError`` with the stage that failed and the message of
        the error that failed it, which is its cause, and closes the resource as a failed
        open closes it.
        """

        failure: SandboxProvisioningError
        try:
            await self.ensure_ready()
            return
        except SandboxProvisioningError as error:
            cause = error.__cause__ or error
            # A timeout's cause is the cancelled step: the provisioning error says what ran out.
            failure = SandboxProvisioningError(
                str(error) if error.stage == "timeout" else str(cause),
                stage=error.stage,
                retryable=error.retryable,
                replacing=error.replacing,
                fresh_sandbox_attempts=error.fresh_sandbox_attempts,
                authored=error.authored,
            )
            failure.__cause__ = cause
        except BaseException as error:
            await self._close_after_failure(error)
            raise
        # The note goes on the error that failed, which carries the earlier delete notes, so a host
        # that shows only that error shows them all.
        await self._close_after_failure(cause)
        # Raised outside the handler, so the error keeps only the cause chain set above.
        raise failure

    async def settle_provisioning(self) -> None:
        """Let in-flight provisioning finish for a bounded grace period, then cancel it.

        Runs before a continuation snapshot and before close, so a half-built
        candidate is never serialized as ready and a completed sandbox is not leaked.
        """

        provisioning = self._provisioning
        if provisioning is None:
            return
        if self._settling is None:
            self._settling = asyncio.create_task(self._settle_owned_provisioning(provisioning))
        settling = self._settling
        _, cancellation = await wait_for_owned_task(
            settling,
            failure_note="Sandbox provisioning settlement also failed",
        )
        if cancellation is not None:
            raise cancellation

    async def _settle_owned_provisioning(self, provisioning: asyncio.Task[None]) -> None:
        try:
            await asyncio.wait({provisioning}, timeout=PROVISIONING_SETTLE_GRACE_SECONDS)
            if not provisioning.done():
                provisioning.cancel()
            # Provisioning reports its own failure to its original waiters. Settlement only
            # owns reaching a terminal state before continuation or cleanup proceeds.
            with suppress(BaseException):
                await provisioning
        finally:
            self._settling = None

    async def _compose(self) -> None:
        if isinstance(self._definition, CustomSandboxDefinition):
            if self._host is None:
                raise RuntimeError("Custom sandbox definition requires a Workflow sandbox host")
            if not (self._restored and self._restored.session_started):
                await self._host.on_session_start()
            self._session_started = True

        restored = self._restored.sandbox if self._restored is not None else None
        restored_state = restored.provider_state if isinstance(restored, ReadySandbox) else None
        self._driver = await self._open_driver(restored_state)
        if isinstance(self._driver, _NoSandboxDriver):
            return
        _refuse_bash_max_above_ceiling(self._driver, self._bash_max_timeout)
        if isinstance(restored, ReadySandbox):
            # A restored sandbox already completed provisioning; create reattaches its driver.
            await self._driver.create(restored.identity)
            self._state = _Ready(identity=restored.identity)
            if self._durability is not None:
                self._durability.reattach(self._driver)
        self._install_handlers()

    async def _provision(self) -> None:
        observer = self._provisioning_observer
        try:
            try:
                # Inside, so a cancellation raised after the start is told still ends that run.
                if observer is not None:
                    await _tell_observer(observer.provisioning_started(self._next_identity()))
                await self._run_provisioning_within_budget(observer)
            except SandboxProvisioningError as error:
                if observer is not None:
                    # The run already failed: its waiters need that failure, not a settlement
                    # cancel that lands while it is published.
                    with suppress(asyncio.CancelledError):
                        await _tell_observer(observer.provisioning_finished(error))
                raise
            except BaseException as error:
                # Temporal's wrapped cancellations count too: ``_run_provisioning`` re-raises
                # them as is.
                if observer is not None and (
                    is_cancelled_exception(error) or isinstance(error, HarnessTurnFailedError)
                ):
                    await _tell_observer(observer.provisioning_cancelled())
                raise
            if observer is not None:
                await _tell_observer(observer.provisioning_finished(None))
        finally:
            self._provisioning = None

    async def _run_provisioning_within_budget(
        self, observer: SandboxProvisioningObserver | None
    ) -> None:
        if self._provisioning_timeout_seconds is None:
            await self._run_provisioning_attempts(observer)
            return
        budget = asyncio.timeout(self._provisioning_timeout_seconds)
        try:
            async with budget:
                await self._run_provisioning_attempts(observer)
        except Exception as error:
            # An activity the expiry cancelled raises Temporal's cancellation, which
            # `asyncio.timeout` does not turn into a `TimeoutError`.
            task = asyncio.current_task()
            if not budget.expired() or (task is not None and task.cancelling()):
                raise
            raise SandboxProvisioningError(
                "Sandbox provisioning exceeded its time budget",
                stage="timeout",
                retryable=True,
                replacing=self._replaces_earlier_sandbox,
            ) from error

    async def _run_provisioning_attempts(
        self, observer: SandboxProvisioningObserver | None
    ) -> None:
        attempt = 1
        while True:
            try:
                await self._run_provisioning(observer)
                return
            except SandboxProvisioningError as error:
                # Only a candidate that was actually deleted may be replaced.
                if (
                    not error.retryable
                    or self._owns_sandbox
                    or attempt >= error.fresh_sandbox_attempts
                ):
                    # The step already had every sandbox it allows: the author's own code fails
                    # the same way on the next one, so a later operation cannot do better.
                    error.retryable = error.retryable and not error.authored
                    raise
                attempt += 1

    async def _run_provisioning(self, observer: SandboxProvisioningObserver | None) -> None:
        stage: SandboxProvisioningStage = "create"
        fresh_sandbox_attempts = 1
        authored: Callable[[BaseException], bool] = _never_authored

        async def enter(next_stage: SandboxProvisioningProgressStage) -> None:
            if observer is not None:
                await observer.stage_started(next_stage)

        try:
            if isinstance(self._state, _Unprovisioned | _Candidate) and self._state.stale_driver:
                # A lost sandbox, or a candidate whose deletion failed, may still be
                # described by the driver; it must never be reattached as restorable.
                self._driver = await self._open_driver(None)
                self._state = _Unprovisioned(next=self._next_identity())
            await enter("create")
            # A driver may run the setup script inside create; its non-zero exit is authored.
            authored = is_setup_script_failure
            await self._create_owned_sandbox()
            port = self._hook_port()
            # Provisioning order: create, proxy, setup and workspace, lifecycle hooks, then skills.
            # A hook sees the workspace that the workspace step prepared, such as restored files.
            for step in self._steps_before_hooks():
                stage, fresh_sandbox_attempts = step.stage, step.fresh_sandbox_attempts
                authored = step.is_authored_failure
                await enter(step.stage)
                await step.run(port)
            if self._hooks:
                stage, fresh_sandbox_attempts = "hooks", 1
                authored = _hook_authored_failure
                await enter("hooks")
                await self._require_host().on_hooks_create(self._hooks, port)
            for step in self._steps_after_hooks():
                stage, fresh_sandbox_attempts = step.stage, step.fresh_sandbox_attempts
                authored = step.is_authored_failure
                await enter(step.stage)
                await step.run(port)
        except BaseException as error:
            await self._discard_candidate(error)
            # The budget's own expiry arrives here as a cancellation; ``_provision`` reports it.
            if is_cancelled_exception(error) or isinstance(error, HarnessTurnFailedError):
                raise
            # A lost candidate was non-retryable only for its own activity, and retryable as an
            # in-process error: a new one can work, unless the next attempt reattaches this one
            # (kept by ``delete_on_cleanup=False``).
            if is_sandbox_lost_error(error):
                retryable = not self._reattaches_candidate
            else:
                retryable = is_retryable(error)
            raise SandboxProvisioningError(
                f"Sandbox provisioning failed during {stage}",
                stage=stage,
                retryable=retryable,
                replacing=self._replaces_earlier_sandbox,
                fresh_sandbox_attempts=fresh_sandbox_attempts,
                authored=authored(error),
            ) from error
        self._state = _Ready(identity=self._require_candidate().identity)

    async def _create_owned_sandbox(self) -> None:
        """Finish physical creation before propagating cancellation, so cleanup can delete it."""

        if isinstance(self._state, _Candidate):
            # A kept candidate (no deletion on cleanup) reattaches under its own identity.
            identity = self._state.identity
        else:
            identity = self._next_identity()
            # A failed create consumes its attempt, so a retry gets a distinct identity.
            self._state = _Unprovisioned(next=identity.next_attempt())
        creation = asyncio.create_task(self._create(identity))
        _, cancellation = await wait_for_owned_task(
            creation,
            failure_note="Sandbox creation also failed",
        )
        self._state = _Candidate(identity=identity)
        if cancellation is not None:
            raise cancellation

    async def _create(self, identity: SandboxProvisioningIdentity) -> None:
        driver = self._driver
        durability = self._durability
        if isinstance(durability, SandboxCheckpoints):
            await durability.find_revived_checkpoint(driver)
        checkpoint_id = durability.restore_from() if durability is not None else None
        if checkpoint_id is not None and isinstance(driver, SandboxCheckpointing):
            # Only the built-in durability records owners; a custom one restores as before.
            owner = (
                durability.restore_owner() if isinstance(durability, SandboxCheckpoints) else None
            )
            if owner is not None and isinstance(driver, SandboxCheckpointOwner):
                await driver.create_from_owned_checkpoint(identity, checkpoint_id, owner)
                return
            await driver.create_from_checkpoint(identity, checkpoint_id)
            return
        await driver.create(identity)

    def _workspace_step(self, durability: SandboxDurability) -> SandboxProvisioningStep:
        async def provision_workspace(sandbox: SandboxHookPort) -> None:
            del sandbox
            await durability.provision(self._driver)

        return SandboxProvisioningStep(
            stage="workspace",
            run=provision_workspace,
            fresh_sandbox_attempts=durability.workspace_attempts,
        )

    def _next_identity(self) -> SandboxProvisioningIdentity:
        if isinstance(self._state, _Unprovisioned):
            return self._state.next
        return self._state.identity.next_attempt()

    @property
    def _replaces_earlier_sandbox(self) -> bool:
        """Whether the next provisioning attempt replaces an earlier sandbox of the Session.

        Only ``mark_lost`` and ``release`` move to the next generation, so any generation above 1
        replaces a lost sandbox or one released while the Session was idle.
        """

        return self._next_identity().generation > 1

    def _require_candidate(self) -> _Candidate:
        if not isinstance(self._state, _Candidate):
            raise RuntimeError("Sandbox provisioning finished without a created candidate")
        return self._state

    @property
    def _owns_sandbox(self) -> bool:
        """Whether a physical sandbox this resource created, or reattached, may still exist."""

        return isinstance(self._state, _Candidate | _Ready)

    @property
    def _reattaches_candidate(self) -> bool:
        """Whether the next provisioning attempt reattaches the current candidate: one that was
        neither deleted nor left behind by a failed delete."""

        return isinstance(self._state, _Candidate) and not self._state.stale_driver

    def _steps_before_hooks(self) -> list[SandboxProvisioningStep]:
        order = ("proxy", "setup", "workspace")
        steps = [step for stage in order for step in self._steps if step.stage == stage]
        if self._durability is not None:
            steps.append(self._workspace_step(self._durability))
        return steps

    def _steps_after_hooks(self) -> list[SandboxProvisioningStep]:
        return [step for step in self._steps if step.stage == "skills"]

    async def _discard_candidate(self, error: BaseException) -> None:
        """Finish deleting the candidate before propagating cancellation, as creation does."""

        deletion = asyncio.create_task(self._delete_created_sandbox())
        try:
            _, cancellation = await wait_for_owned_task(
                deletion,
                failure_note="Sandbox delete also failed",
            )
        except BaseException as cleanup_error:
            # Whatever interrupted deletion, the next attempt must not reattach this driver.
            if isinstance(self._state, _Candidate):
                self._state = _Candidate(identity=self._state.identity, stale_driver=True)
            # A Temporal cancel is an Exception too; it must propagate, not become a note.
            if is_cancelled_exception(cleanup_error):
                raise
            error.add_note(f"Sandbox delete failed: {cleanup_error!r}")
            return
        if cancellation is not None:
            raise cancellation

    async def _close_after_failure(self, error: BaseException) -> None:
        try:
            await self.close()
        except BaseException as cleanup_error:
            error.add_note(f"Sandbox cleanup failed: {cleanup_error!r}")

    def _hook_port(self) -> SandboxHookPort:
        return cast(SandboxHookPort, _RawSandboxPort(self._driver))

    @property
    def _hooks(self) -> tuple[SandboxHookDefinition, ...]:
        return getattr(self._definition, "hooks", ())

    async def _open_driver(self, restored_state: JsonObject | None) -> SandboxDriver:
        driver = await self._build_driver(restored_state)
        # The durability reads the driver before any sandbox exists, as for the notice it tells.
        if not isinstance(driver, _NoSandboxDriver) and isinstance(
            self._durability, SandboxDriverBinding
        ):
            self._durability.bind_driver(driver)
        return driver

    async def _build_driver(self, restored_state: JsonObject | None) -> SandboxDriver:
        match self._definition:
            case NoSandboxDefinition():
                return _NoSandboxDriver()
            case (
                LocalDockerSandboxDefinition()
                | LocalHostSandboxDefinition()
                | BashkitSandboxDefinition()
            ):
                return self._execution.builtin_driver(self._definition, restored_state)
            case CustomSandboxDefinition():
                driver = await self._require_host().open(self._definition, restored_state)
                return driver or _NoSandboxDriver()

    def _install_handlers(self) -> None:
        if isinstance(self._definition, NoSandboxDefinition):
            return
        if isinstance(self._definition, BashkitSandboxDefinition):
            # Read through the lazy `drivers` package, whose import passes a Temporal workflow
            # sandbox through: a plain import here would load a second copy in the sandbox.
            self.handlers = drivers.build_bashkit_tool_handlers(
                cast(SandboxPort, self), replaces_on_loss=self._replace_on_loss
            )
            self.command_environment = core_protocol.InMemoryBashCommandEnvironment()
            return
        self.command_environment = core_protocol.UnixCommandEnvironment()
        self.handlers = SandboxTools(
            self,
            self._transport,
            reads_partial_results=isinstance(self._driver, SandboxPartialResultsReader),
            command_environment=self.command_environment,
            calls=self._execution,
            process_reset=self._process_reset(),
            replace_sandbox=self.replace_unhealthy,
            sandbox_generation=lambda: self.current_generation,
            unnamed_signal_exits=isinstance(self._driver, SandboxUnnamedSignalExit),
            runtime_folders=_runtime_folders(self._driver),
        ).handlers

    def _process_reset(self) -> ProcessReset:
        if not isinstance(self._driver, SandboxProcessReset):
            return "none"
        # Only the owner: a borrower's reset would stop the commands its owner, and the other
        # borrowers, run again after their own reset.
        return "this_session" if self._replace_on_loss else "owning_session"

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        await self.ensure_ready()
        observed_generation = self.current_generation
        counted = self.writing() if _changes_sandbox(request) else nullcontext()
        try:
            with counted:
                return await self._driver.execute(request)
        except BaseException as error:
            await self.answer_loss(error, observed_generation)
            raise

    def build_background_process_handler(self) -> BackgroundProcessToolHandler | None:
        """Bind a fresh Session's process state to this shared physical environment."""
        if not isinstance(self.command_environment, core_protocol.UnixCommandEnvironment):
            return None
        return BackgroundProcessToolHandler(
            TransportBackgroundProcessGateway(
                SandboxProcessTransport(self, self._transport, calls=self._execution)
            )
        )

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        await self.ensure_ready()
        observed_generation = self.current_generation
        try:
            return await self._driver.read_file(request)
        except BaseException as error:
            await self.answer_loss(error, observed_generation)
            raise

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult:
        await self.ensure_ready()
        observed_generation = self.current_generation
        try:
            with self.writing():
                return await self._driver.write_files(request)
        except BaseException as error:
            await self.answer_loss(error, observed_generation)
            raise

    async def answer_loss(self, error: BaseException, observed_generation: int | None) -> None:
        """Move past the generation a failed call observed, when its error is a loss: what every
        caller of the sandbox does, also one that reached it from its own activity.

        A sandbox confirmed gone is forgotten. A sandbox that still exists but can start no command
        is forgotten too and deleted in the background, destroy hooks first (``replace_unhealthy``):
        otherwise it would keep running until its provider's lease ends, and the call would wait
        for hooks that cannot start either. Only the owner does either, and only for the observed
        generation: a borrower leaves its owner's sandbox alone, and a replacement another caller
        already made stays. The call still fails with its own error; a failed delete is left to the
        lease.
        """

        if observed_generation is None:
            return
        if not is_sandbox_cannot_start_commands_error(error):
            if is_sandbox_lost_error(error):
                self.mark_lost(observed_generation)
            return
        if self.current_generation != observed_generation:
            return
        await self.replace_unhealthy()

    async def close(self) -> None:
        if self._closing is None:
            # Closed first, so no new caller starts provisioning while cleanup runs.
            self._closed = True
            self._closing = asyncio.create_task(self._close_owned_resource())
        closing = self._closing
        _, cancellation = await wait_for_owned_task(
            closing,
            failure_note="Sandbox cleanup also failed",
        )
        if cancellation is not None:
            raise cancellation

    async def _close_owned_resource(self) -> None:
        # Each delete runs to its end; a failed one was logged where it ended.
        await asyncio.gather(*self._background_deletes, return_exceptions=True)
        await self.settle_provisioning()
        if self._preserve_for_continuation:
            return
        error: BaseException | None = None
        if self._session_started:
            try:
                await self._require_host().on_session_end()
            except BaseException as cleanup_error:
                error = cleanup_error
        if self._owns_sandbox:
            if self._hooks:
                with suppress(Exception):
                    await self._require_host().on_hooks_destroy(
                        self._hooks,
                        self._hook_port(),
                    )
            try:
                await self._delete_created_sandbox()
            except BaseException as cleanup_error:
                if error is None:
                    error = cleanup_error
                else:
                    error.add_note(f"Sandbox delete failed: {cleanup_error!r}")
        if error is not None:
            raise error

    def _require_host(self) -> SandboxHostPort:
        if self._host is None:
            raise RuntimeError("Sandbox hooks require a Workflow sandbox host")
        return self._host

    @property
    def _deletes_on_cleanup(self) -> bool:
        # A local host driver always runs its delete: it keeps the workspace per
        # ``delete_on_cleanup`` but removes the file roots it owns outside it.
        if isinstance(self._definition, CustomSandboxDefinition):
            return self._definition.delete_on_cleanup
        return True

    async def _delete_created_sandbox(self) -> None:
        # Also gates the delete after a failed on_create hook, so a kept sandbox is never removed.
        if not self._owns_sandbox or not self._deletes_on_cleanup:
            return
        await self._driver.delete()
        self._state = _Unprovisioned(next=self._next_identity())


def _never_authored(error: BaseException) -> bool:
    del error
    return False


def _hook_authored_failure(error: BaseException) -> bool:
    """Whether a hook raised itself: any failed activity under it is the platform's failure, and
    so is a lost Sandbox, which an in-process host raises with no activity around it."""

    if is_sandbox_lost_error(error):
        return False
    current: BaseException | None = error
    while current is not None:
        if is_activity_error(current) and not is_setup_script_failure(current):
            return False
        current = current.__cause__
    return True


def _consume_provisioning_result(task: asyncio.Future[None]) -> None:
    """Retrieve a detached provisioning failure after every waiter was cancelled."""

    if task.cancelled():
        return
    task.exception()


def _refuse_bash_max_above_ceiling(sandbox: object, declared: DeclaredBashMaxTimeout) -> None:
    if not isinstance(sandbox, SandboxCommandCeiling):
        return
    ceiling = sandbox.command_ceiling()
    if declared.seconds > ceiling.seconds:
        raise BashMaxTimeoutRefusedError(
            declared,
            ceiling_seconds=ceiling.seconds,
            holder=ceiling.holder,
            reason=ceiling.reason,
        )


def _runtime_folders(sandbox: object) -> tuple[str, ...]:
    """The folders a ``SandboxRuntimeFolders`` sandbox runs from, each checked as a sandbox root."""
    if not isinstance(sandbox, SandboxRuntimeFolders):
        return ()
    return tuple(normalized_sandbox_root(folder) for folder in sandbox.runtime_folders)


def _changes_sandbox(request: SandboxExecuteRequest) -> bool:
    """Whether a request may change what the sandbox holds; an operation no tool declares may."""

    name = request.operation_name
    declared = builtin_tool_changes_sandbox(name)
    if declared is None:
        declared = process_operation_changes_sandbox(name)
    return True if declared is None else declared


__all__ = [
    "PROVISIONING_SETTLE_GRACE_SECONDS",
    "BashkitNetworkDefinition",
    "BorrowableSandboxDriver",
    "BashkitSandboxDefinition",
    "CommandCeiling",
    "CustomSandboxDefinition",
    "LocalDockerContainerOptions",
    "LocalDockerMountDefinition",
    "LocalDockerSandboxDefinition",
    "LocalHostSandboxDefinition",
    "NoSandboxDefinition",
    "ReadySandbox",
    "SandboxCommandCeiling",
    "SandboxHookDefinition",
    "SandboxPartialResultsReader",
    "SandboxProvisioningError",
    "SandboxProvisioningIdentity",
    "SandboxProvisioningObserver",
    "SandboxProvisioningStep",
    "SandboxProvisioningStepRun",
    "UnprovisionedSandbox",
    "SandboxHostPort",
    "SandboxContinuation",
    "SandboxDefinition",
    "SandboxResource",
]
