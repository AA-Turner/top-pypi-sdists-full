"""Private connection from a capability activity to its Session sandbox."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Literal, NoReturn

from pydantic import BaseModel, Field, JsonValue

from mistralai.vibe.harness.runtime.hosts.workflows.sandbox_driver_activities import LocalDockerActivities
from mistralai.vibe.harness.runtime.sandbox import (
    LocalDockerSandboxDefinition,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    SandboxResource,
    SandboxWriteFilesRequest,
    WorkflowSandboxCommandPreparationError,
)
from mistralai.vibe.harness.runtime.sandbox.drivers import LocalDockerSandboxDriver
from mistralai.vibe.harness.runtime.sandbox_loss import is_sandbox_lost_error
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.sandbox.blokhus import BlokhusCapabilitySandbox
from mistralai.vibe_agents.sdk.sandbox.koyeb import KoyebCapabilitySandbox

CapabilitySandbox = Annotated[KoyebCapabilitySandbox | BlokhusCapabilitySandbox, Field(discriminator="type")]

SANDBOX_NEEDED_ERROR_TYPE = "AgentsSdkHookSandboxNeeded"


class SandboxNeeded(BaseException):
    """A Hook used a sandbox that does not exist yet.

    A BaseException, so the Hook's own `except Exception` cannot keep it from ending the Hook's run.
    """


class _DeferredPort:
    def __init__(self, workspace: str) -> None:
        self._workspace = workspace

    @property
    def workspace(self) -> str:
        return self._workspace

    @property
    def exists(self) -> bool:
        return False

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        raise SandboxNeeded

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        raise SandboxNeeded

    async def write_files(self, request: SandboxWriteFilesRequest) -> NoReturn:
        raise SandboxNeeded


class DeferredCapabilitySandbox(BaseModel):
    """A Hook's sandbox before it exists: the Hook's first use of it asks the Workflow to create it."""

    type: Literal["deferred"] = "deferred"
    workspace: str
    propagate_sandbox_loss: bool = False

    async def attach(self) -> _DeferredPort:
        return _DeferredPort(self.workspace)


HookSandboxConnection = Annotated[
    KoyebCapabilitySandbox | BlokhusCapabilitySandbox | DeferredCapabilitySandbox, Field(discriminator="type")
]


def from_workflow_sandbox(
    authored: contracts.MistralSandbox,
    resource: SandboxResource,
    *,
    propagate_sandbox_loss: bool = False,
) -> CapabilitySandbox:
    state = resource.continuation.provider_state
    generation = resource.current_generation
    if state is None or generation is None:
        raise RuntimeError("MistralSandbox has no active connection state")
    return authored._managed_backend().capability_connection(
        authored,
        state,
        generation=generation,
        propagate_sandbox_loss=propagate_sandbox_loss,
    )


class SessionSandboxAccess:
    """One Session's sandbox: the resource decides whether it owns replacement."""

    def __init__(
        self,
        authored: contracts.MistralSandbox,
        resource: SandboxResource,
        prepare: Callable[[], Awaitable[None]] | None,
    ) -> None:
        self._authored = authored
        self._resource = resource
        self._prepare = prepare

    async def connect(self) -> CapabilitySandbox:
        """Connect to the current generation, provisioning it when none is ready. For sandbox tools only."""

        while True:
            await self._resource.ensure_ready()
            generation = self._resource.current_generation
            if generation is None:
                raise RuntimeError("MistralSandbox has no active connection state")
            await self._prepare_generation(generation)
            # A concurrent operation can replace the sandbox while preparation yields.
            if self._resource.current_generation == generation:
                return self._connection()

    async def connect_existing(self) -> CapabilitySandbox | None:
        """Connect to the sandbox that exists now, never provisioning one: a Hook's connection.

        None when no sandbox exists, when it is lost while the connection is prepared, or when preparing it
        failed: a Hook that then uses the sandbox runs again on a connection prepared once more.
        """

        while True:
            generation = self._resource.current_generation
            if generation is None:
                return None
            try:
                await self._prepare_generation(generation)
            except BaseException as error:
                if isinstance(error, WorkflowSandboxCommandPreparationError):
                    return None
                if not is_sandbox_lost_error(error):
                    raise
                # Connect to a replacement a concurrent operation made ready, else to none. A borrowed
                # sandbox's loss leaves its generation current: its owner replaces it.
                if self._resource.current_generation in (None, generation):
                    return None
                continue
            # A concurrent operation can replace the sandbox while preparation yields: connect to the new one.
            if self._resource.current_generation == generation:
                return self._connection()

    async def _prepare_generation(self, generation: int) -> None:
        if self._prepare is None:
            return
        try:
            await self._prepare()
        except BaseException as error:
            if is_sandbox_lost_error(error):
                self._resource.mark_lost(generation)
            raise

    def _connection(self) -> CapabilitySandbox:
        return from_workflow_sandbox(
            self._authored,
            self._resource,
            propagate_sandbox_loss=self._resource.replaces_on_loss,
        )

    def deferred(self) -> DeferredCapabilitySandbox:
        """The connection a Hook gets while no sandbox exists."""

        workspace = self._resource.workspace
        if workspace is None:
            raise RuntimeError("MistralSandbox has no workspace")
        return DeferredCapabilitySandbox(workspace=workspace)

    def mark_lost(self, connection: CapabilitySandbox) -> None:
        self._resource.mark_lost(connection.generation)


class LocalDockerCapabilitySandbox(BaseModel):
    """A ``LocalDockerSandbox``'s connection, for stdio MCP activities only: test and local-dev infrastructure.

    Hooks and sandbox tools do not take it: they keep reaching only Mistral sandboxes.
    """

    type: Literal["local_docker"] = "local_docker"
    definition: LocalDockerSandboxDefinition
    state: dict[str, JsonValue] = Field(repr=False)
    generation: int = Field(default=1, ge=1)
    propagate_sandbox_loss: bool = False

    async def attach(self) -> LocalDockerSandboxDriver:
        # Inside this activity, the driver's Docker activities run as plain calls, on this worker.
        return LocalDockerSandboxDriver(self.definition, self.state, calls=LocalDockerActivities())


McpSandboxConnection = Annotated[
    KoyebCapabilitySandbox | BlokhusCapabilitySandbox | LocalDockerCapabilitySandbox,
    Field(discriminator="type"),
]


class McpSandboxAccess:
    """The Session sandbox that stdio MCP activities run their servers in."""

    def __init__(
        self,
        resource: SandboxResource,
        connect: Callable[[], Awaitable[McpSandboxConnection]],
        connect_existing: Callable[[], Awaitable[McpSandboxConnection | None]],
    ) -> None:
        self._resource = resource
        self._connect = connect
        self._connect_existing = connect_existing

    @classmethod
    def for_session(
        cls, authored: contracts.Sandbox, resource: SandboxResource, capability: SessionSandboxAccess | None
    ) -> "McpSandboxAccess | None":
        """The access for ``authored``, or None for a sandbox that cannot run a stdio server."""

        if capability is not None:
            return cls(resource, capability.connect, capability.connect_existing)
        definition = resource.definition
        if not isinstance(authored, contracts.LocalDockerSandbox) or not isinstance(
            definition, LocalDockerSandboxDefinition
        ):
            return None

        def local_docker_connection() -> McpSandboxConnection | None:
            generation = resource.current_generation
            state = resource.continuation.provider_state
            if generation is None or state is None:
                return None
            return LocalDockerCapabilitySandbox(
                definition=definition,
                state=state,
                generation=generation,
                propagate_sandbox_loss=resource.replaces_on_loss,
            )

        async def connect_local_docker() -> McpSandboxConnection:
            await resource.ensure_ready()
            connection = local_docker_connection()
            if connection is None:
                raise RuntimeError("LocalDockerSandbox has no active connection state")
            return connection

        async def connect_existing_local_docker() -> McpSandboxConnection | None:
            return local_docker_connection()

        return cls(resource, connect_local_docker, connect_existing_local_docker)

    async def connect(self) -> McpSandboxConnection:
        """Connect to the current sandbox, provisioning it when none is ready, as for a sandbox tool."""

        return await self._connect()

    async def connect_existing(self) -> McpSandboxConnection | None:
        """Connect to the sandbox that exists now, or None: never provisions one, as stopping needs none."""

        return await self._connect_existing()

    def mark_lost(self, connection: McpSandboxConnection) -> None:
        self._resource.mark_lost(connection.generation)


async def open_activity_sandbox(connection: HookSandboxConnection | None) -> contracts.HookSandbox:
    sandbox = contracts.HookSandbox()
    if connection is None:
        return sandbox
    sandbox.bind(await connection.attach())
    return sandbox


__all__ = [
    "SANDBOX_NEEDED_ERROR_TYPE",
    "CapabilitySandbox",
    "DeferredCapabilitySandbox",
    "HookSandboxConnection",
    "KoyebCapabilitySandbox",
    "LocalDockerCapabilitySandbox",
    "McpSandboxAccess",
    "McpSandboxConnection",
    "SandboxNeeded",
    "SessionSandboxAccess",
    "from_workflow_sandbox",
    "open_activity_sandbox",
]
