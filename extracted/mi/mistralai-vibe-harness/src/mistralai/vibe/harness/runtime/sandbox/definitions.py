"""Shared contracts for sandbox resources."""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal, Protocol, Self, runtime_checkable

from pydantic import ConfigDict, Field, JsonValue, field_validator, model_validator

from ...session_values import EXPERIMENTAL
from ..model import RuntimeModel
from .files import (
    PREVIOUS_SANDBOX_FILES_ROOT,
    SANDBOX_FILES_ROOT,
    SandboxWriteFilesRequest,
    SandboxWriteFilesResult,
    is_normalized_absolute_posix_path,
    sandbox_paths_overlap,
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


# Docker's own rule for a volume name.
_DOCKER_VOLUME_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]+")
# A POSIX environment variable name.
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# The prefix of the variables the sandbox's helper sets itself (``sandbox_helpers.shell``).
_SANDBOX_ENV_PREFIX = "MISTRALAI_SANDBOX_"
# A memory limit as docker-py's ``parse_bytes`` reads it, and above zero: Docker reads zero as no
# limit.
_DOCKER_MEMORY = r"^([1-9][0-9]*(\.[0-9]+)?|0\.[0-9]*[1-9][0-9]*)([bBkKmMgG]|[kKmMgG][bB])?$"


def _host_path_error(path: str) -> str | None:
    """Why ``path`` is not a host path a bind mount can take, or None when it is one."""
    windows = PureWindowsPath(path)
    if windows.drive:
        # ``PureWindowsPath`` drops ``.`` parts and repeated or trailing separators: a path it
        # rewrites is not normalized, as ``is_normalized_absolute_posix_path`` has it for POSIX.
        if (
            not windows.is_absolute()
            or ".." in windows.parts
            or str(windows) != path.replace("/", "\\")
            or windows == PureWindowsPath(windows.anchor)
        ):
            return f"must be a normalized path other than a drive's root, got {path!r}"
        return None
    if not PurePosixPath(path).is_absolute():
        return f"must be an absolute path on the machine that runs the agent, got {path!r}"
    if not is_normalized_absolute_posix_path(path):
        return f"must be a normalized path other than '/', got {path!r}"
    return None


class LocalDockerMountDefinition(RuntimeModel):
    """Experimental: a host file or folder, or a named Docker volume, mounted in a
    ``LocalDockerSandbox`` container. Build one with ``bind()`` or ``volume()``.

    A named volume is created on first use and kept when the container is removed. Every container
    on the same Docker daemon that mounts it shares it. The model can change what a writable mount
    holds, a host folder's files included: set ``read_only`` unless the agent must write there.
    """

    model_config = ConfigDict(frozen=True, json_schema_extra=EXPERIMENTAL, title="DockerMount")

    type: Literal["bind", "volume"]
    """``"bind"`` for a file or folder of the host, ``"volume"`` for a named Docker volume."""
    source: str
    """The host path of a bind mount, or the name of a volume."""
    target: str
    """The absolute path in the container. It cannot be inside ``/workspace`` or
    ``/tmp/agent-files``, or a folder that contains either, such as ``/tmp``."""
    read_only: bool = False
    """Whether the container can only read the mount. Defaults to ``False``."""

    @classmethod
    def bind(cls, path: str, target: str, *, read_only: bool = False) -> Self:
        """Mount a file or folder of the machine that runs the agent, which must exist.

        Args:
            path: Its absolute path on that machine.
            target: The absolute path in the container.
            read_only: Whether the container can only read it. Defaults to ``False``.
        """
        return cls(type="bind", source=path, target=target, read_only=read_only)

    @classmethod
    def volume(cls, name: str, target: str, *, read_only: bool = False) -> Self:
        """Mount a named Docker volume, created on first use and kept when the container is removed.

        Args:
            name: The volume's name: letters, digits, ``_``, ``.`` and ``-``, at least 2 characters.
            target: The absolute path in the container.
            read_only: Whether the container can only read it. Defaults to ``False``.
        """
        return cls(type="volume", source=name, target=target, read_only=read_only)

    @model_validator(mode="after")
    def _check_source(self) -> Self:
        if self.type == "bind":
            error = _host_path_error(self.source)
            if error is not None:
                raise ValueError(f"a bind mount's path {error}")
        elif _DOCKER_VOLUME_NAME.fullmatch(self.source) is None:
            hint = (
                "; use DockerMount.bind() for a host path"
                if _host_path_error(self.source) is None
                else ""
            )
            raise ValueError(
                "a volume's name must be letters, digits, '_', '.' or '-', "
                f"at least 2 characters, got {self.source!r}{hint}"
            )
        return self

    @field_validator("target")
    @classmethod
    def _check_target(cls, target: str) -> str:
        if not is_normalized_absolute_posix_path(target):
            raise ValueError(
                f"mount target must be an absolute, normalized container path other than '/', "
                f"got {target!r}"
            )
        # The file tools reach these folders from the host or through their own files, which a
        # mount over them would hide.
        for reserved in (DEFAULT_WORKSPACE, SANDBOX_FILES_ROOT, PREVIOUS_SANDBOX_FILES_ROOT):
            if sandbox_paths_overlap(target, reserved):
                raise ValueError(f"mount target {target!r} overlaps {reserved!r}")
        return target


def _is_none(value: object) -> bool:
    return value is None


def _is_false(value: bool) -> bool:
    return not value


class LocalDockerContainerOptions(RuntimeModel):
    """How the container runs besides its image. Each option left unset keeps Docker's default.

    ``user`` is Docker's ``--user``, such as ``"1000:1000"``; it runs the agent's commands, the
    setup script and the file writes. ``memory`` is Docker's ``--memory``, such as ``"4g"``.
    Experimental: ``drop_privileges`` drops every Linux capability and blocks gaining new
    privileges, such as through ``sudo``; without ``user`` the commands still run as root.

    Experimental: ``env`` is set on the container, so the setup script and every command see it;
    a command's own environment wins for a name both set. ``mounts`` are host paths or named
    volumes mounted in the container.
    """

    # Each left out of the payload while unset, so a worker built before it, whose models refuse
    # unknown fields, still reads the options of a sandbox that does not set it.
    user: str | None = Field(default=None, exclude_if=_is_none)
    # A decimal part, a unit in either case, and an optional "b" after k, m or g: "1.5g", "4GB".
    memory: Annotated[str, Field(pattern=_DOCKER_MEMORY)] | None = Field(
        default=None, exclude_if=_is_none
    )
    # Docker's lower bound: a smaller value rounds to ``nano_cpus=0``, which Docker reads as no
    # limit.
    cpus: Annotated[float, Field(ge=0.01)] | None = Field(default=None, exclude_if=_is_none)
    pids_limit: Annotated[int, Field(ge=1)] | None = Field(default=None, exclude_if=_is_none)
    drop_privileges: bool = Field(
        default=False, exclude_if=_is_false, json_schema_extra=EXPERIMENTAL
    )
    env: dict[str, str] = Field(default_factory=dict, json_schema_extra=EXPERIMENTAL)
    mounts: tuple[LocalDockerMountDefinition, ...] = Field(
        default=(), json_schema_extra=EXPERIMENTAL
    )

    @field_validator("env")
    @classmethod
    def _check_env(cls, env: dict[str, str]) -> dict[str, str]:
        for name in env:
            if _ENV_NAME.fullmatch(name) is None:
                raise ValueError(
                    f"env name {name!r} must be a letter or '_' followed by letters, digits or '_'"
                )
            if name.startswith(_SANDBOX_ENV_PREFIX):
                raise ValueError(f"env name {name!r} is reserved for the sandbox")
            if name == "PATH":
                raise ValueError(
                    "env cannot set PATH: each command runs in a login shell, which resets it. "
                    "Install a program with image= or setup_script=, or mount it as one file, "
                    "such as target='/usr/local/bin/mytool'"
                )
        return env

    @model_validator(mode="after")
    def _check_mount_targets(self) -> Self:
        targets = [mount.target for mount in self.mounts]
        if len(set(targets)) != len(targets):
            raise ValueError("mount targets must be unique")
        return self


def is_default_container(options: LocalDockerContainerOptions) -> bool:
    """Whether ``options`` set nothing. Left out of the payload then, so a worker built before
    these options existed, whose models refuse unknown fields, still reads it."""
    return options == LocalDockerContainerOptions()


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
    container: LocalDockerContainerOptions = Field(
        default_factory=LocalDockerContainerOptions, exclude_if=is_default_container
    )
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
    "LocalDockerContainerOptions",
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
