"""Shared contracts for sandbox resources."""

from dataclasses import dataclass
from typing import Annotated, Literal, Protocol, runtime_checkable

from pydantic import ConfigDict, Field, JsonValue

from ..model import RuntimeModel
from .files import (
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
)
from .port import (
    SandboxCalls,
    SandboxPort,
)
from .provisioning import (
    SandboxProvisioningError,
    SandboxProvisioningStage,
)

DEFAULT_WORKSPACE = "/workspace"
JsonObject = dict[str, JsonValue]


class SandboxHookDefinition(RuntimeModel):
    """Opaque SDK hook state rebuilt by a host-supplied callback."""

    state: JsonObject


class NoSandboxDefinition(RuntimeModel):
    type: Literal["none"] = "none"


class LocalDockerSandboxDefinition(RuntimeModel):
    """A Docker container on the worker's machine.

    ``network`` is ``"all"`` for Docker's default network and ``"none"`` for a container with
    no network but loopback.
    """

    type: Literal["local_docker"] = "local_docker"
    network: Literal["none", "all"] = "all"
    image: str | None = None
    shell: Literal["bash", "sh"] | None = None
    default_exec_timeout_seconds: Annotated[int, Field(ge=1)] | None = None
    setup_script: str | None = None
    setup_script_timeout_seconds: Annotated[int, Field(ge=1)] | None = None
    hooks: tuple[SandboxHookDefinition, ...] = ()


class LocalHostSandboxDefinition(RuntimeModel):
    """Dev/CI-only host-local executor: runs commands directly in the worker process.

    ``workspace`` is a caller folder to run in; ``None`` runs in a fresh folder the sandbox
    owns. ``delete_on_cleanup`` removes the workspace when the Session closes. ``instance_id``
    names the folders the sandbox owns, such as the served skills and uploads, outside a
    Workflow; a local Session sets it from its id, so a reopen in a new process gets the same
    paths. ``None`` picks new folders each time the sandbox opens.
    """

    type: Literal["local_host"] = "local_host"
    shell: Literal["bash", "sh"] | None = None
    default_exec_timeout_seconds: Annotated[int, Field(ge=1)] | None = None
    workspace: str | None = None
    delete_on_cleanup: bool = True
    instance_id: str | None = None
    hooks: tuple[SandboxHookDefinition, ...] = ()


class BashkitNetworkDefinition(RuntimeModel):
    """Serializable Bashkit network configuration owned by the runtime."""

    allow: tuple[str, ...] = ()
    allow_all: bool = False
    block_private_ips: bool = True
    credentials: tuple[JsonObject, ...] = ()


class BashkitSandboxDefinition(RuntimeModel):
    type: Literal["bashkit"] = "bashkit"
    instance_id: str
    network: BashkitNetworkDefinition | None = None
    hooks: tuple[SandboxHookDefinition, ...] = ()


class CustomSandboxDefinition(RuntimeModel):
    """Opaque SDK-owned authoring state behind Vibe request and result types."""

    type: Literal["custom"] = "custom"
    state: JsonObject
    executable: bool
    delete_on_cleanup: bool = True
    hooks: tuple[SandboxHookDefinition, ...] = ()


type BuiltinSandboxDefinition = (
    LocalDockerSandboxDefinition | LocalHostSandboxDefinition | BashkitSandboxDefinition
)
"""A sandbox the Runtime's own drivers run, on the host that runs the Session."""

type SandboxDefinition = Annotated[
    NoSandboxDefinition
    | LocalDockerSandboxDefinition
    | LocalHostSandboxDefinition
    | BashkitSandboxDefinition
    | CustomSandboxDefinition,
    Field(discriminator="type"),
]


@dataclass(frozen=True, slots=True)
class SandboxProvisioningIdentity:
    """Which provisioning attempt of which generation a physical sandbox belongs to."""

    generation: int
    attempt: int

    def next_attempt(self) -> "SandboxProvisioningIdentity":
        return SandboxProvisioningIdentity(generation=self.generation, attempt=self.attempt + 1)

    def next_generation(self) -> "SandboxProvisioningIdentity":
        return SandboxProvisioningIdentity(generation=self.generation + 1, attempt=1)


class UnprovisionedSandbox(RuntimeModel):
    """The next provisioning attempt creates this generation."""

    type: Literal["unprovisioned"] = "unprovisioned"
    next_generation: int = Field(default=1, ge=1)
    next_attempt: int = Field(default=1, ge=1)

    @property
    def next_identity(self) -> SandboxProvisioningIdentity:
        return SandboxProvisioningIdentity(
            generation=self.next_generation, attempt=self.next_attempt
        )


class ReadySandbox(RuntimeModel):
    """A live physical sandbox, created by one provisioning attempt of one generation."""

    type: Literal["ready"] = "ready"
    generation: int = Field(ge=1)
    attempt: int = Field(default=1, ge=1)
    provider_state: JsonObject

    @property
    def identity(self) -> SandboxProvisioningIdentity:
        return SandboxProvisioningIdentity(generation=self.generation, attempt=self.attempt)


type SandboxProvisioningState = Annotated[
    UnprovisionedSandbox | ReadySandbox,
    Field(discriminator="type"),
]


class SandboxContinuation(RuntimeModel):
    """Recoverable sandbox state carried across Workflow continue-as-new."""

    # Continue-as-new can hand this state to another build: keep the fields it added, as
    # Harness Core ADR 0019 (persisted shapes are compatible both ways) asks.
    model_config = ConfigDict(extra="allow")

    sandbox: SandboxProvisioningState = Field(default_factory=UnprovisionedSandbox)
    session_started: bool = False

    @property
    def provider_state(self) -> JsonObject | None:
        return self.sandbox.provider_state if isinstance(self.sandbox, ReadySandbox) else None


type SandboxProvisioningStepStage = Literal["proxy", "setup", "workspace", "skills"]


class SandboxDriver(SandboxPort, Protocol):
    def resolve_files_root(self, namespace: str) -> str | None:
        """Map an absolute-path namespace to a write root, or None if unsupported."""
        ...

    @property
    def state(self) -> JsonObject: ...

    async def create(self, identity: SandboxProvisioningIdentity) -> None:
        """Create a sandbox for ``identity``, or reattach to the one in restored state.

        A driver whose provider names sandboxes derives the name from ``identity``, so
        every generation and attempt gets a distinct name. Other drivers ignore it.
        """
        ...

    async def delete(self) -> None: ...

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult: ...


class SandboxExecution(SandboxCalls, Protocol):
    """Where a host runs a sandbox: in the calling process, or as a Workflow's activities."""

    def builtin_driver(
        self, definition: BuiltinSandboxDefinition, restored_state: JsonObject | None
    ) -> SandboxDriver:
        """The driver of a built-in sandbox, its calls run where this host runs them."""
        ...


@dataclass(frozen=True, slots=True)
class CommandCeiling:
    """The longest a sandbox can run one command, and why."""

    seconds: int
    holder: str
    """What has the limit, such as "the test sandbox"."""
    reason: str
    """Why, and how to raise it."""


@runtime_checkable
class SandboxCommandCeiling(Protocol):
    """A sandbox that cannot run a command past a limit of its own.

    A driver implements this only for a real per-command limit of its sandbox, the same
    on every host, such as a provider's exec timeout. The sandbox's lifetime is no such
    limit: a sandbox deleted mid-command fails its Session anyway. A driver without one
    runs a command as long as asked. The Session's sandbox refuses at open a bash maximum
    above it.
    """

    def command_ceiling(self) -> CommandCeiling: ...


@runtime_checkable
class SandboxPartialResultsReader(Protocol):
    """A sandbox that reads the helper's partial result frames while its command runs.

    Only such a sandbox is asked for frames: they carry the command's output base64-encoded, so a
    redaction that matches secrets in stderr misses them. Its ``execute`` feeds the helper's stderr
    to ``SandboxPartialResults`` as it arrives and removes the frames from the stderr it returns,
    in the activity that runs the command, so no frame reaches the Workflow history. It opens
    ``SandboxPartialResults`` with the redaction it applies to the final result, so the partial
    results it publishes mask the same secrets.
    """

    reads_partial_results: Literal[True]


@runtime_checkable
class SandboxProcessReset(Protocol):
    """A sandbox alone on its host: one machine or container, one user, one Session tree.

    When such a sandbox can no longer start processes, as when its file table is full, the
    sandbox tools stop the processes the tools' commands started there, and run the failed call
    again. Those processes carry ``COMMAND_MARKER_ENV`` in their environment; the sandbox's own,
    such as its daemons, and the helper's never do. The reset stops every process with the marker
    that it can see, so implement this only for a driver whose sandbox runs alone on its host as
    one user, for the Sessions of one tree: never for one on the worker's machine, nor one whose
    host or user other sandboxes share. Only the resource that owns the sandbox resets it, and its
    reset also stops the commands of the Sessions that borrow the sandbox: none of them can run
    either.
    """

    resets_processes: Literal[True]


@runtime_checkable
class SandboxUnnamedSignalExit(Protocol):
    """A sandbox whose executor reports a command killed by a signal as exit code -1, without
    naming the signal, as Go's ``ExitCode()`` does.

    On other sandboxes, -1 is SIGHUP, as a local process reports it.
    """

    reports_unnamed_signals: Literal[True]


type SandboxReplacementReason = Literal["lease_expired", "lost", "idle_release", "unhealthy"]
"""``lease_expired``: the Session replaced a sandbox whose lease ran out before new work.
``lost``: a sandbox operation confirmed the provider lost it. ``idle_release``: the Session
freed its sandbox after its sandbox idle time. ``unhealthy``: the Session replaced a sandbox that
could no longer start processes."""


type SandboxCheckpointTrigger = Literal["change", "idle"]
"""``change``: a change ended while the Session was busy. ``idle``: the Session went idle."""


class SandboxCheckpointRequest(RuntimeModel):
    """What a checkpoint is taken under: a retry with the same key gets the same checkpoint."""

    idempotency_key: str = Field(min_length=1)
    session_id: str
    # The Session's count of changes to the sandbox that the checkpoint holds.
    change_generation: int = Field(ge=0)
    # Why it is taken now: after a change while the Session is busy, or because it went idle.
    trigger: SandboxCheckpointTrigger


@runtime_checkable
class SandboxCheckpointing(Protocol):
    """A sandbox whose provider checkpoints its disk while it runs, and creates a sandbox from a
    checkpoint.

    A driver implements this to have the Session checkpoint its sandbox and, after a loss,
    create the replacement from the last checkpoint.
    """

    @property
    def sandbox_id(self) -> str | None:
        """The provider's id of the current sandbox; None before one is created."""
        ...

    @property
    def restored_from(self) -> str | None:
        """The checkpoint the current sandbox was created from; None for an empty one."""
        ...

    async def checkpoint(self, request: SandboxCheckpointRequest) -> str:
        """Checkpoint the current sandbox, which keeps running; return the checkpoint's id."""
        ...

    async def create_from_checkpoint(
        self, identity: SandboxProvisioningIdentity, checkpoint_id: str
    ) -> None:
        """Create the sandbox of ``identity`` from the checkpoint, as ``create`` does otherwise.

        A provider that refuses the checkpoint, as when it expired, creates the sandbox empty;
        ``restored_from`` then says so.
        """
        ...


@runtime_checkable
class SandboxPausing(Protocol):
    """A sandbox that can be paused instead of deleted, keeping its files, memory and processes."""

    async def pause(self) -> str:
        """Pause the current sandbox; return the checkpoint it is paused on."""
        ...

    async def resume(self) -> None:
        """Resume the current sandbox; one already running stays as it is."""
        ...


class SandboxHookPort(SandboxPort, Protocol):
    """The live sandbox a lifecycle hook receives: a sandbox port that also writes files."""

    # A lifecycle hook runs on a sandbox that exists.
    @property
    def exists(self) -> bool: ...

    async def write_files(self, request: SandboxWriteFilesRequest) -> SandboxWriteFilesResult: ...


class SandboxHostPort(Protocol):
    """Live sandbox behavior supplied by the Workflow host."""

    async def on_session_start(self) -> None: ...

    async def on_session_end(self) -> None: ...

    async def open(
        self,
        definition: CustomSandboxDefinition,
        restored_state: JsonObject | None,
    ) -> SandboxDriver | None: ...

    async def on_hooks_create(
        self,
        hooks: tuple[SandboxHookDefinition, ...],
        sandbox: SandboxHookPort,
    ) -> None: ...

    async def on_hooks_destroy(
        self,
        hooks: tuple[SandboxHookDefinition, ...],
        sandbox: SandboxHookPort,
    ) -> None: ...


__all__ = [
    "BashkitNetworkDefinition",
    "BashkitSandboxDefinition",
    "BuiltinSandboxDefinition",
    "CommandCeiling",
    "CustomSandboxDefinition",
    "LocalDockerSandboxDefinition",
    "LocalHostSandboxDefinition",
    "NoSandboxDefinition",
    "ReadySandbox",
    "SandboxCheckpointRequest",
    "SandboxCheckpointTrigger",
    "SandboxCheckpointing",
    "SandboxCommandCeiling",
    "SandboxExecution",
    "SandboxPausing",
    "SandboxPartialResultsReader",
    "SandboxProcessReset",
    "SandboxReplacementReason",
    "SandboxHookDefinition",
    "SandboxProvisioningError",
    "SandboxProvisioningIdentity",
    "SandboxProvisioningStage",
    "SandboxProvisioningState",
    "SandboxProvisioningStepStage",
    "UnprovisionedSandbox",
    "SandboxHookPort",
    "SandboxHostPort",
    "SandboxContinuation",
    "SandboxDefinition",
]
