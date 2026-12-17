"""Resource owner for one long-lived Workflow-hosted Harness Session."""

from collections.abc import Awaitable, Callable

from ....core import protocol as core_protocol
from ...capabilities.registrations import CapabilityRegistrationRegistry
from ...sandbox import (
    SandboxDefinition,
    SandboxHostPort,
    SandboxResource,
)
from ...session.commands import ContextMessage, SessionCommandResult
from ...session.configuration import DeclaredBashMaxTimeout
from ...session.runtime import SessionRuntime
from ...session.state import RuntimeSessionState
from .continuation_state import ContinuationState
from .harness_definition import WorkflowHarnessDefinition
from .sandbox_driver_activities import WORKFLOW_SANDBOX_EXECUTION
from .session import WorkflowSessionHost

type WorkflowSessionHostBuilder = Callable[
    [
        WorkflowHarnessDefinition,
        SandboxResource,
        RuntimeSessionState | None,
    ],
    tuple[WorkflowSessionHost, CapabilityRegistrationRegistry],
]


class WorkflowHostedSession:
    """Own one Workflow Session Host, Runtime, and sandbox resource."""

    def __init__(
        self,
        *,
        host: WorkflowSessionHost,
        runtime: SessionRuntime,
        sandbox: SandboxResource,
        carried_fields: dict[str, object] | None = None,
    ) -> None:
        self._host = host
        self._runtime = runtime
        self._sandbox = sandbox
        # Fields another build added to the restored state, written back on the next export.
        self._carried_fields = carried_fields
        self._closed = False

    @property
    def runtime(self) -> SessionRuntime:
        return self._runtime

    @classmethod
    async def open(
        cls,
        *,
        harness_definition: WorkflowHarnessDefinition,
        sandbox_definition: SandboxDefinition,
        session_id: str,
        host_builder: WorkflowSessionHostBuilder,
        bash_max_timeout: DeclaredBashMaxTimeout,
        restored: ContinuationState | None = None,
        sandbox_host: SandboxHostPort | None = None,
    ) -> "WorkflowHostedSession":
        """Open the sandbox, then the Host ``host_builder`` builds on it.

        ``bash_max_timeout`` is the bash maximum the built Host runs, resolved once with
        ``declared_bash_max_timeout``: the sandbox checks it as it opens, and a Host that
        runs another maximum is refused, so the two never check different numbers.
        """
        harness_definition = harness_definition.for_session(session_id)
        sandbox = await SandboxResource.open(
            sandbox_definition,
            execution=WORKFLOW_SANDBOX_EXECUTION,
            restored=restored.sandbox if restored is not None else None,
            host=sandbox_host,
            bash_max_timeout=bash_max_timeout,
        )
        runtime: SessionRuntime | None = None

        try:
            harness_definition = harness_definition.with_runtime_sandbox(
                sandbox=sandbox.config,
                workdir=sandbox.workspace,
            )
            host, registrations = host_builder(
                harness_definition,
                sandbox,
                restored.runtime if restored is not None else None,
            )
            if host.bash_max_timeout.seconds != bash_max_timeout.seconds:
                raise ValueError(
                    f"The sandbox opened for {bash_max_timeout.setting} "
                    f"({bash_max_timeout.seconds}s), but the Host runs "
                    f"{host.bash_max_timeout.setting} ({host.bash_max_timeout.seconds}s): "
                    "the sandbox and the host must check the same maximum."
                )
            runtime = await host.open(
                agent_config=harness_definition.agent_config,
                registrations=registrations,
                session_id=session_id,
            )
            return cls(
                host=host,
                runtime=runtime,
                sandbox=sandbox,
                carried_fields=restored.model_extra if restored is not None else None,
            )
        except BaseException as setup_error:
            if runtime is not None:
                try:
                    await runtime.close()
                except BaseException as cleanup_error:
                    setup_error.add_note(f"Runtime cleanup failed: {cleanup_error!r}")

            try:
                await sandbox.close()
            except BaseException as cleanup_error:
                setup_error.add_note(f"Sandbox cleanup failed: {cleanup_error!r}")
            raise

    async def close(self) -> None:
        """Logically close this Session before releasing its root-owned environment.

        Unlike continuation export, closing disposes the Runtime: it stops the
        Session's background processes and commits their final status. A lost
        sandbox leaves them committed as orphaned. Sandbox cleanup always runs,
        and a disposal failure stays primary.
        """
        if self._closed:
            return
        self._closed = True
        runtime_error: BaseException | None = None

        try:
            await self._runtime.dispose()
        except BaseException as error:
            runtime_error = error

        try:
            await self._sandbox.close()
        except BaseException as error:
            if runtime_error is None:
                runtime_error = error
            else:
                runtime_error.add_note(f"Sandbox cleanup failed: {error!r}")

        if runtime_error is not None:
            raise runtime_error

    async def discard_continuation(self) -> None:
        """Release the sandbox an exported continuation kept, when no next run will take it.

        A Host that cannot start the next run after all, for example because Temporal would refuse
        its input, calls this so the kept sandbox is deleted rather than left to a reaper. The
        Runtime stays closed, as the export left it.

        TODO: stop the Runtime's background processes and stdio MCP servers
        too. The export closed the Runtime without disposing it, and `dispose` refuses a closed
        Runtime, so they run until the sandbox goes: at once for an owned sandbox, which this
        deletes, but not in a borrowed one (a child's, in its root's sandbox) or a custom sandbox
        kept on cleanup.
        """
        await self._sandbox.discard_continuation()

    async def export_continuation(
        self,
        *,
        settle_inbound: Callable[[], Awaitable[None]] | None = None,
    ) -> ContinuationState:
        """Release execution, settle arrivals during cleanup, then snapshot once.

        A product Workflow with asynchronous command handlers supplies its drain
        here so cleanup cannot leave admitted input or publication work behind.
        """
        if self._closed:
            raise RuntimeError("cannot export a continuation from a closed Workflow-hosted Session")
        self._closed = True

        try:
            await self._runtime.close()
            # Snapshot only after detached provisioning has either finished or discarded
            # its candidate, so continuation state matches the preserved sandbox.
            await self._sandbox.settle_provisioning()
            sandbox = self._sandbox.continuation
        except BaseException as export_error:
            try:
                await self._sandbox.close()
            except BaseException as cleanup_error:
                export_error.add_note(f"Sandbox cleanup failed: {cleanup_error!r}")
            raise
        self._sandbox.prepare_continuation()
        await self._sandbox.close()
        if settle_inbound is not None:
            await settle_inbound()
        # Signals may buffer input while resource cleanup awaits. Snapshot last.
        runtime = self._runtime.state.without_model_input()
        durability = self._sandbox.durability
        if runtime.pending_session_commands and durability is not None:
            # The next run answers them without counting them, and one buffered once the Runtime
            # closed was never counted: count them, so the next idle period checkpoints their work.
            durability.activity()
        # A command settled while closing counts in the checkpoints' state: read it last.
        sandbox = sandbox.model_copy(update={"checkpoints": self._sandbox.carried_checkpoints})
        return ContinuationState(runtime=runtime, sandbox=sandbox).model_copy(
            update=self._carried_fields
        )

    async def admit(
        self,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        acknowledge_acceptance: Callable[[], Awaitable[None]],
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
    ) -> SessionCommandResult:
        return await self._host.admit_turn_start(
            self._runtime,
            content,
            turn_id=turn_id,
            acknowledge_acceptance=acknowledge_acceptance,
            idempotency_key=idempotency_key,
            message_entry_id=message_entry_id,
            context_messages=context_messages,
        )

    async def run(
        self,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
    ) -> list[core_protocol.ContentBlock]:
        try:
            output = await self._host.run_turn_on_runtime(
                self._runtime,
                content,
                turn_id=turn_id,
                idempotency_key=idempotency_key,
                message_entry_id=message_entry_id,
                context_messages=context_messages,
            )
        except BaseException as turn_error:
            try:
                await self.resolve()
            except BaseException as resolution_error:
                turn_error.add_note(
                    f"Pending active-Turn command resolution also failed: {resolution_error!r}"
                )
            raise
        await self.resolve()
        return output

    async def resolve(self) -> None:
        await self._host.resolve_pending_active_turn_commands(self._runtime)


__all__ = [
    "WorkflowHostedSession",
    "ContinuationState",
    "WorkflowSessionHostBuilder",
]
