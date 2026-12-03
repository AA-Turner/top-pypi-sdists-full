import ipaddress
import itertools
import json
import posixpath
import re
from collections.abc import Callable, Iterable, Sequence
from contextvars import ContextVar
from dataclasses import dataclass
from enum import Enum, StrEnum
from importlib.resources import files
from types import MappingProxyType
from typing import TYPE_CHECKING, Annotated, Literal, Self, TypedDict, Unpack, get_args
from urllib.parse import urlsplit

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    GetJsonSchemaHandler,
    IPvAnyAddress,
    JsonValue,
    NonNegativeInt,
    field_validator,
    model_validator,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema

from blokhus_common.http_filter import BoundedHttpRequestFilter
from blokhus_common.secrets import (
    DockerRegistrySecret,
    EnvSecret,
    SecretBinding,
    SecretBindingError,
    SecretBindings,
    SecretReference,
    _exact_host,
    bindable_registry_host,
    image_registry_secret,
    secret_env_name,
    split_environment,
    validate_secret_bindings,
)
from blokhus_common.wire import WireModel

_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_DOMAIN_LABEL = re.compile(f"^{_LABEL}$")
SIDECAR_NAME_PATTERN = _DOMAIN_LABEL.pattern
_HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
HOST_ALIAS_PATTERN = rf"^{_HOST_LABEL}(?:\.{_HOST_LABEL})*$"
MAX_HOST_ALIASES = 16
MAX_NETWORK_PREFIXES = 16
MAX_NETWORK_GROUPS = 8
NETWORK_MEMBER_RANGE = "10.250.0.0/16"
_UNROUTED_NETWORKS = tuple(
    ipaddress.IPv4Network(network)
    for network in (
        "0.0.0.0/8",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/16",
        "224.0.0.0/4",
        NETWORK_MEMBER_RANGE,
        # WARNING: A member's prefix over these captures its peers' traffic.
        "100.64.0.0/10",
        "192.0.2.0/24",
    )
)
_SNAPSHOT_ID = re.compile(r"^[A-Za-z0-9_-]+$")
_TAG_NAME = r"[A-Za-z0-9][A-Za-z0-9._-]*(?:/[A-Za-z0-9][A-Za-z0-9._-]*)*"
CHECKPOINT_TAG_PATTERN = f"^{_TAG_NAME}$"
MAX_CHECKPOINT_TAG_LENGTH = 128
CHECKPOINT_TAG_PREFIX = "tag:"

MAX_SANDBOX_BATCH_SIZE = 256
MAX_SIDECARS = 16
MAX_SANDBOX_GPUS = 8
MAX_VOLUME_MOUNTS = 16
MAX_IMAGE_VOLUMES = 4
MAX_IMAGE_VOLUME_PATH_BYTES = 128
VOLUME_NAME_PATTERN = r"^[a-z0-9][a-z0-9-]{0,62}$"
PROJECT_NAME_PATTERN = r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$"
VOLUME_ID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
VOLUME_REF_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"
_RESERVED_MOUNT_ROOTS = ("/dev", "/proc", "/sys")
_PLATFORM_ROOT_PREFIX = "/.blokhus"
SHM_PATH = "/dev/shm"
INLINE_REFERENCE = re.compile(r"^blokhus:[0-9a-f]{32}$")
MAX_VOLUME_CA_BUNDLE_BYTES = 512 * 1024
type GuestErrorReason = Literal[
    "file_not_found",
    "file_permission_denied",
    "file_invalid_path",
    "upload_body_idle",
    "disk_full",
    "upload_too_large",
    "upload_id_unsupported",
    "command_not_found",
    "command_conflict",
    "command_expired",
    "command_cancelled",
    "command_capacity_exceeded",
    "command_too_large",
    "exec_failed",
    "volume_not_found",
    "volume_flush_failed",
    "volume_flush_timeout",
    "volume_daemon_failed",
    "restore_load_timeout",
    "guest_health_timeout",
    "checkpoint_runtime_unavailable",
    "image_registry_rate_limited",
    "api_shutting_down",
    "guest_unresponsive",
    "image_not_found",
    "image_credentials_required",
    "image_volumes_disabled",
    "api_unavailable",
    "gpu_host_fault",
    "resume_failed",
    "held_queue_full",
]
GUEST_ERROR_REASONS: frozenset[str] = frozenset(get_args(GuestErrorReason.__value__))


def read_guest_error_reason(value: JsonValue) -> JsonValue:
    match value:
        case str() if value not in GUEST_ERROR_REASONS:
            return None
        case _:
            return value


MAX_COMMAND_BYTES = 10 * 1024 * 1024
type SandboxEnvironment = dict[str, str]
type SidecarEnvironment = dict[str, str | EnvSecret]
type SandboxMetadata = Annotated[
    dict[
        Annotated[str, Field(min_length=1, max_length=128)],
        Annotated[str, Field(max_length=512)],
    ],
    Field(max_length=100),
]
type SandboxMetadataSelector = Annotated[SandboxMetadata, Field(min_length=1)]
type SidecarName = Annotated[str, Field(pattern=SIDECAR_NAME_PATTERN)]
type MemberName = Annotated[str, Field(pattern=f"^(?:{_LABEL})?$")]
type Port = Annotated[int, Field(ge=1, le=65_535)]
type SandboxUser = Annotated[
    str,
    Field(
        min_length=1,
        description="A user in the sandbox image: a name, a UID or USER:GROUP, "
        "as with docker exec --user.",
    ),
]


class SidecarCondition(StrEnum):
    READY = "ready"
    EXITED = "exited"

    @classmethod
    def __get_pydantic_json_schema__(
        cls, schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        json_schema = handler.resolve_ref_schema(handler(schema))
        varnames = ["SidecarConditionReady", "SidecarConditionExited"]
        return json_schema | {"x-enum-varnames": varnames}


type After = Annotated[
    dict[SidecarName, SidecarCondition],
    Field(
        max_length=MAX_SIDECARS,
        description="Sidecars to wait for before this VM starts: 'exited' for a "
        "sidecar with exits=true, once it exited with code 0; else 'ready', once its "
        "readiness probe passed, or it started if it has none.",
    ),
]
_HostName = Annotated[str, Field(pattern=HOST_ALIAS_PATTERN, max_length=253)]
type HostAliases = Annotated[list[_HostName], Field(max_length=MAX_HOST_ALIASES)]


def _unscoped(ip: IPvAnyAddress) -> IPvAnyAddress:
    if isinstance(ip, ipaddress.IPv6Address) and ip.scope_id is not None:
        raise ValueError(f"host alias IP {ip} must not have a zone ID")
    return ip


type TrustedCaUrls = Annotated[
    list[Annotated[str, Field(pattern=r"^http://[^/?#\s]+(/\S*)?$", max_length=2048)]],
    Field(
        max_length=MAX_SIDECARS,
        description="Plain-HTTP URLs of PEM CA certificates, typically served by a "
        "sidecar, that the sandbox VM and its containers trust. The VM fetches them "
        "when it starts, retrying for up to 30 seconds.",
    ),
]


class HostAlias(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ip: Annotated[IPvAnyAddress, AfterValidator(_unscoped)]
    hostnames: list[_HostName]


def _network_prefix(value: str) -> str:
    try:
        network = ipaddress.IPv4Network(value)
    except ValueError:
        raise ValueError(
            f"network prefix {value!r} must be an IPv4 network without host bits, "
            "such as 10.244.0.0/24"
        ) from None
    for reserved in _UNROUTED_NETWORKS:
        if network.overlaps(reserved):
            raise ValueError(
                f"network prefix {network} overlaps {reserved}, which Blokhus "
                "reserves for guest, member, node service or unroutable addresses"
            )
    return str(network)


def _disjoint_prefixes(values: list[str]) -> list[str]:
    networks = [ipaddress.IPv4Network(value) for value in values]
    for index, network in enumerate(networks):
        for other in networks[:index]:
            if network.overlaps(other):
                raise ValueError(f"network prefixes {other} and {network} overlap")
    return values


def _distinct(values: list[str]) -> list[str]:
    if len(set(values)) != len(values):
        raise ValueError(f"{values} repeat a name")
    return sorted(values)


type NetworkGroupName = Annotated[str, Field(pattern=SIDECAR_NAME_PATTERN)]
type NetworkGroups = Annotated[
    list[NetworkGroupName],
    Field(
        min_length=1,
        max_length=MAX_NETWORK_GROUPS,
        description="Unique group names.",
        json_schema_extra={"uniqueItems": True},
    ),
    AfterValidator(_distinct),
]
type Regions = Annotated[
    list[Annotated[str, Field(pattern=SIDECAR_NAME_PATTERN)]],
    Field(
        min_length=1,
        max_length=16,
        description=(
            "Blokhus cluster IDs the sandbox may run in, for its whole life; unset "
            "places it in any cluster that takes automatic placement."
        ),
        json_schema_extra={"uniqueItems": True},
    ),
    AfterValidator(_distinct),
]
type Architecture = Annotated[
    Literal["amd64", "arm64"],
    Field(
        description=(
            "The CPU architecture, as Kubernetes' kubernetes.io/arch, of the hosts "
            "the sandbox and its copies run on; unset takes the server's default."
        )
    ),
]
type QosClass = Annotated[
    Literal["shared", "dedicated"],
    Field(
        description=(
            "The hosts the sandbox and its copies run on and how it shares their "
            "CPUs. dedicated runs it only on hosts that run nothing but dedicated "
            "sandboxes, each vCPU on a whole physical core of its own, with CPU and "
            "memory requests equal to their limits and never overcommitted. A last "
            "resort, only for work that needs precise CPU timings: capacity is small "
            "and starts wait while it is full. Unset is shared."
        )
    ),
]
type GuestKernel = Annotated[
    Literal["latest", "latest_tracing"],
    Field(
        description=(
            "The guest kernel the VM boots. latest is Blokhus's current guest kernel "
            "and moves with releases. latest_tracing is the same kernel with tracefs, "
            "kprobes, kretprobes, tracepoints and BPF tracing with BTF (no "
            "fentry/fexit, no uprobes); it costs every VM booting it 12.8 MB of "
            "available RAM, 234 ms of boot, and 2.7% on fork, 2.5% on pipes and 5.6% "
            "on syscalls. Forks, resumes and copies keep the kernel."
        )
    ),
]
type NetworkPrefixes = Annotated[
    list[Annotated[str, AfterValidator(_network_prefix)]],
    Field(max_length=MAX_NETWORK_PREFIXES),
    AfterValidator(_disjoint_prefixes),
]


def _check_network_prefixes(
    groups: list[str] | None, prefixes: list[str] | None
) -> None:
    if prefixes and not groups:
        raise ValueError("network_prefixes need network_groups")


class CheckpointLifecycleState(str, Enum):
    LOCAL = "LOCAL"
    DURABLE = "DURABLE"
    DELETING = "DELETING"


class CheckpointKind(StrEnum):
    """A full checkpoint has the VM's memory; a disk one only its writable disk, and
    sandboxes created from it boot without memory."""

    FULL = "full"
    DISK = "disk"


class SandboxPhase(str, Enum):
    PENDING = "Pending"
    RUNNING = "Running"
    PAUSING = "Pausing"
    PAUSED = "Paused"
    TERMINATING = "Terminating"
    TERMINATED = "Terminated"
    FAILED = "Failed"


class SandboxFailureReason(StrEnum):
    NODE_LOST = "node_lost"
    LIFECYCLE_FAILED = "lifecycle_failed"
    SIDECAR_START_FAILED = "sidecar_start_failed"
    CAPACITY_UNAVAILABLE = "capacity_unavailable"
    CHECKPOINT_UNRESTORABLE = "checkpoint_unrestorable"
    VOLUME_SOURCE_UNAUTHORIZED = "volume_source_unauthorized"
    RESTORE_TIMED_OUT = "restore_timed_out"
    GUEST_HEALTH_TIMED_OUT = "guest_health_timed_out"
    SECRET_NOT_FOUND = "secret_not_found"
    SECRET_INVALID = "secret_invalid"
    OOM_KILLED = "oom_killed"
    GUEST_EXITED = "guest_exited"
    SIDECAR_EXITED = "sidecar_exited"

    @classmethod
    def read(cls, value: str) -> "SandboxFailureReason":
        """A newer release's reason reads as lifecycle_failed: rollbacks need no SQL."""
        return cls(value) if value in cls else cls.LIFECYCLE_FAILED

    @property
    def message(self) -> str:
        return {
            self.NODE_LOST: "Sandbox host is no longer available.",
            self.LIFECYCLE_FAILED: "Sandbox lifecycle operation failed.",
            self.SIDECAR_START_FAILED: "A sidecar failed to start.",
            self.CAPACITY_UNAVAILABLE: "The pinned host has no room for this sandbox.",
            self.CHECKPOINT_UNRESTORABLE: "The checkpoint cannot be restored on "
            "this release.",
            self.VOLUME_SOURCE_UNAUTHORIZED: "An external vibeFS refused a volume "
            "source's token.",
            self.RESTORE_TIMED_OUT: "The node timed out restoring the sandbox VM.",
            self.GUEST_HEALTH_TIMED_OUT: "The sandbox guest did not become healthy in "
            "time.",
            self.SECRET_NOT_FOUND: "A workspace secret the sandbox binds does not "
            "exist.",
            self.SECRET_INVALID: "A bound workspace secret's value is invalid.",
            self.OOM_KILLED: "The sandbox ran out of memory and its VM stopped.",
            self.GUEST_EXITED: "The sandbox's guest powered off and its VM stopped.",
            self.SIDECAR_EXITED: "A sidecar's service exited; the sandbox still runs.",
        }[self]

    def describe(self, cause: str | None) -> str:
        """The recorded cause, or the generic message, and what to do next."""
        next_step = {
            self.NODE_LOST: "Delete the sandbox and create a new one.",
            self.LIFECYCLE_FAILED: "Delete the sandbox and create a new one.",
            self.SIDECAR_START_FAILED: "Check the sidecar's image, entrypoint, "
            "and command, then delete the sandbox and create a new one.",
            self.CAPACITY_UNAVAILABLE: "Delete the sandbox, then retry later or "
            "create it without a pinned node.",
            self.CHECKPOINT_UNRESTORABLE: "Delete the sandbox; retrying the same "
            "checkpoint will not succeed.",
            self.VOLUME_SOURCE_UNAUTHORIZED: "Fix the secret that the source's token "
            "references, then delete the sandbox and create a new one.",
            self.RESTORE_TIMED_OUT: "Delete the sandbox and create a new one.",
            self.GUEST_HEALTH_TIMED_OUT: "Delete the sandbox and create a new one.",
            self.SECRET_NOT_FOUND: "Create the secret or fix its name, then delete "
            "the sandbox and create a new one.",
            self.SECRET_INVALID: "Fix the secret's value, then delete the sandbox and "
            "create a new one.",
            self.OOM_KILLED: "Raise resources.memory_limit or use less memory; tmpfs "
            "and /dev/shm count against the limit. Then delete the sandbox and create "
            "a new one.",
            self.GUEST_EXITED: "Don't power off the guest; delete the sandbox and "
            "create a new one.",
            self.SIDECAR_EXITED: "Check the sidecar's logs, then delete the sandbox "
            "and create a new one.",
        }[self]
        return f"{(cause or self.message).rstrip('.')}. {next_step}"


class SandboxLostReason(StrEnum):
    HOST_FAILED = "host_failed"
    HOST_REBOOTED = "host_rebooted"
    HOST_DISK_FAILED = "host_disk_failed"
    HOST_UNREACHABLE = "host_unreachable"
    HOST_RESET = "host_reset"
    HOST_RECLAIMED = "host_reclaimed"
    RUNTIME_LOST = "runtime_lost"
    ROOTFS_LOST = "rootfs_lost"
    RUNTIME_UNMANAGED = "runtime_unmanaged"
    CHECKPOINT_LOST = "checkpoint_lost"

    @classmethod
    def read(cls, value: str) -> "SandboxLostReason":
        return cls(value) if value in cls else cls.HOST_FAILED

    def describe(self, restore_checkpoint_id: str | None) -> str:
        what = {
            self.HOST_FAILED: "the sandbox's host failed",
            self.HOST_REBOOTED: "the sandbox's host rebooted unexpectedly",
            self.HOST_DISK_FAILED: "the sandbox's host lost its local disk",
            self.HOST_UNREACHABLE: "the sandbox's host stopped responding or was "
            "removed",
            self.HOST_RESET: "the sandbox's host lost its node state",
            self.HOST_RECLAIMED: "the sandbox's GPU host was reclaimed by a "
            "higher-priority owner",
            self.RUNTIME_LOST: "the sandbox's VM stopped running on its host",
            self.ROOTFS_LOST: "the server of the sandbox's root filesystem image "
            "died on its host",
            self.RUNTIME_UNMANAGED: "its host's current software cannot manage it",
            self.CHECKPOINT_LOST: "the sandbox's checkpoint was lost with its host",
        }[self]
        hint = (
            "Recreate it."
            if restore_checkpoint_id is None
            else f"Recreate it, or restore it from checkpoint {restore_checkpoint_id}."
        )
        return (
            f"Sandbox lost: {what}. This is a Blokhus platform fault, and the "
            f"sandbox's state is lost. {hint}"
        )


type FailureCause = Literal["platform"]


def read_failure_cause(value: str | None) -> FailureCause | None:
    return "platform" if value == "platform" else None


class SandboxCondition(BaseModel):
    type: Literal["Failed", "SidecarExited"]
    reason: SandboxFailureReason
    message: str
    cause: FailureCause | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    lost_reason: str | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    restore_checkpoint_id: str | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    _read_cause = field_validator("cause", mode="before")(read_failure_cause)

    @field_validator("reason", mode="before")
    @classmethod
    def _read_newer_reason(cls, value: str) -> SandboxFailureReason:
        return SandboxFailureReason.read(value)


class CreateSandboxResponse(WireModel):
    legacy_names = MappingProxyType({
        "sandbox_id": "sandboxId",
        "endpoint_url": "endpointURL",
        "created_at": "createdAt",
    })

    model_config = ConfigDict(extra="ignore")
    sandbox_id: str = Field(min_length=1)
    endpoint_url: str | None
    phase: SandboxPhase
    created_at: str = Field(min_length=1)


class CreateSandboxBatchItemResponse(CreateSandboxResponse):
    created: bool


class CreateSandboxBatchResponse(BaseModel):
    sandboxes: list[CreateSandboxBatchItemResponse] = Field(default_factory=list)


type CudaState = Literal["preserved", "discarded"]
"""A GPU checkpoint's CUDA state. "discarded": the pause killed every process holding
a GPU device; the other processes resume, the CUDA ones do not."""


class TerminatedProcess(WireModel):
    """A process a `discard_cuda_state` pause killed. `pid` is in the sandbox's PID
    namespace; `command` is its command line, at most 256 bytes."""

    model_config = ConfigDict(extra="ignore")
    pid: int
    command: str


type CheckpointStorage = Literal["remote", "local"]


class CheckpointStatus(WireModel):
    legacy_names = MappingProxyType({
        "checkpoint_id": "checkpointId",
        "source_sandbox_id": "sourceSandboxId",
        "parent_checkpoint_id": "parentCheckpointId",
        "size_bytes": "sizeBytes",
        "captured_at": "capturedAt",
        "durable_at": "durableAt",
        "available_replicas": "availableReplicas",
        "desired_replicas": "desiredReplicas",
        "deletion_started_at": "deletionStartedAt",
    })

    model_config = ConfigDict(extra="ignore")
    checkpoint_id: str
    state: CheckpointLifecycleState
    source_sandbox_id: str
    metadata: SandboxMetadata = Field(default_factory=dict)
    parent_checkpoint_id: str | None
    size_bytes: int
    captured_at: str
    durable_at: str | None
    available_replicas: int
    desired_replicas: int
    deletion_started_at: str | None
    kind: CheckpointKind = CheckpointKind.FULL
    cuda_state: CudaState | None = None
    """GPU checkpoints only."""
    terminated_processes: list[TerminatedProcess] = Field(default_factory=list)
    """The processes a "discarded" pause killed, at most 64."""
    storage: CheckpointStorage = "remote"
    """"local" while the checkpoint stays on its node: asked for, or kept there by its
    sidecars or GPU state."""
    node_bound_reason: str | None = None
    """Why the checkpoint resumes only on its node, even once it is durable."""
    project: str | None = None
    """The project of the checkpoint's source sandbox; `None` for a personal one."""


class _CheckpointCursor(BaseModel):
    captured_at: AwareDatetime
    checkpoint_id: str = Field(min_length=1, max_length=256)


type CheckpointListCursor = _CheckpointCursor


class CheckpointListResponse(BaseModel):
    checkpoints: list[CheckpointStatus] = Field(default_factory=list)
    next_cursor: CheckpointListCursor | None = None


class CheckpointExportFormat(StrEnum):
    OCI = "oci"


class CheckpointExportState(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class CheckpointExportErrorCode(StrEnum):
    REGISTRY_UNAUTHORIZED = "registry_unauthorized"
    REGISTRY_UNREACHABLE = "registry_unreachable"
    BASE_UNAVAILABLE = "base_unavailable"
    EXPORT_FAILED = "export_failed"
    EXPORT_INTERRUPTED = "export_interrupted"


class CheckpointExportRequest(WireModel):
    """Push the checkpoint's disk to `image` (`host/repo:tag`): the layers of the
    image it started from, by digest, and one layer of the files written over them.
    `secret` holds credentials that may push to `image`.
    """

    model_config = ConfigDict(extra="forbid")

    format: CheckpointExportFormat
    image: str = Field(min_length=1, max_length=512, pattern=r"^[^@\s]+$")
    secret: DockerRegistrySecret | None = None

    @model_validator(mode="after")
    def validate_secret(self) -> Self:
        if self.secret is None:
            return self
        if self.secret.host != bindable_registry_host(self.image):
            raise SecretBindingError(
                f"the secret is for {self.secret.host}, not for the registry of "
                f"{self.image}"
            )
        if self.secret.username is None:
            raise SecretBindingError("export secrets need a username")
        return self


class CheckpointExportError(BaseModel):
    code: CheckpointExportErrorCode
    message: str


class CheckpointExport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    export_id: str
    snapshot_id: str
    format: CheckpointExportFormat
    image: str
    state: CheckpointExportState
    digest: str | None = None
    error: CheckpointExportError | None = None


def _normalize_domain(value: str) -> str:
    domain = value.strip().lower()
    if domain == "*":
        return domain
    wildcard = domain.startswith("*.")
    hostname = domain[2:] if wildcard else domain
    if hostname.endswith("."):
        hostname = hostname[:-1]
    if not hostname or len(hostname) > 253:
        raise ValueError("domain policy entries must be valid DNS names")
    if "://" in hostname or "/" in hostname or ":" in hostname:
        raise ValueError(
            "domain policy entries must not contain a scheme, path, or port"
        )
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise ValueError("IP literals belong in outbound_cidr_allowlist")
    if any(_DOMAIN_LABEL.fullmatch(label) is None for label in hostname.split(".")):
        raise ValueError("domain policy entries must be valid DNS names")
    return f"*.{hostname}" if wildcard else hostname


def _normalize_ipv4_network(value: str) -> str:
    try:
        network = ipaddress.ip_network(value.strip(), strict=False)
    except ValueError as exc:
        raise ValueError("CIDR allowlist entries must be valid networks") from exc
    if network.version != 4:
        raise ValueError("IPv6 outbound CIDRs are not supported by sandbox networking")
    return str(network)


_QUANTITY_PATTERN = (
    r"^\+?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+|[KMGTPE]i|[numkMGTPE])?$"
)
type CpuQuantity = Annotated[str, Field(pattern=_QUANTITY_PATTERN)]
type ByteQuantity = Annotated[str, Field(pattern=_QUANTITY_PATTERN)]


class SandboxResources(WireModel):
    """Unset quantities use server defaults."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    cpu_request: CpuQuantity | None = None
    cpu_limit: CpuQuantity | None = None
    memory_request: ByteQuantity | None = None
    memory_limit: ByteQuantity | None = None
    disk_request: ByteQuantity | None = None
    disk_limit: ByteQuantity | None = None
    gpu_count: int | None = Field(
        default=None,
        ge=0,
        le=MAX_SANDBOX_GPUS,
        strict=True,
        exclude_if=lambda v: v is None,
    )
    """Whole GPUs the sandbox owns. 0 places it on a GPU host without one: its `gpu`
    commands wait for a GPU from the host's queue."""
    gpu_type: str | None = Field(
        default=None, min_length=1, max_length=64, exclude_if=lambda v: v is None
    )
    """Accelerator type: h100, the default, gb300, l40, or b200."""

    @model_validator(mode="after")
    def validate_gpu_type(self) -> Self:
        if self.gpu_type is not None and self.gpu_count is None:
            raise ValueError("gpu_type requires gpu_count")
        return self


type _ProbePeriod = Annotated[float, Field(ge=0.001, le=3600)]
type _ProbeThreshold = Annotated[int, Field(ge=1, le=1000)]


def _is_zero(value: float) -> bool:
    return value == 0


def _is_one(value: int) -> bool:
    return value == 1


class Probe(WireModel):
    """A readiness and health check that the guest runs inside its VM.

    TCP passes on connect, HTTP on a 2xx or 3xx response to GET of `path`, and
    exec on exit code 0. Build one with `Probe.tcp`, `Probe.http`, or
    `Probe.exec`; `initial_delay`, `interval` and `timeout` are in seconds.
    As in Kubernetes, the first probe runs `initial_delay` after the service
    starts, a pass makes the VM ready and healthy, and `failure_threshold`
    consecutive failures make it unhealthy.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    interval: _ProbePeriod = 1.0
    timeout: _ProbePeriod = 1.0
    initial_delay: float = Field(default=0, ge=0, le=3600, exclude_if=_is_zero)
    failure_threshold: _ProbeThreshold = Field(default=1, exclude_if=_is_one)

    @staticmethod
    def tcp(port: int, **timing: Unpack["ProbeTiming"]) -> "TcpProbe":
        return TcpProbe(port=port, **timing)

    @staticmethod
    def http(
        port: int, path: str = "/", **timing: Unpack["ProbeTiming"]
    ) -> "HttpProbe":
        return HttpProbe(port=port, path=path, **timing)

    @staticmethod
    def exec(command: list[str], **timing: Unpack["ProbeTiming"]) -> "ExecProbe":
        return ExecProbe(command=command, **timing)


class ProbeTiming(TypedDict, total=False):
    interval: float
    timeout: float
    initial_delay: float
    failure_threshold: int


class TcpProbe(Probe):
    kind: Literal["tcp"] = "tcp"
    port: Port


class HttpProbe(Probe):
    kind: Literal["http"] = "http"
    port: Port
    path: str = Field(default="/", pattern=r"^/", max_length=2048)


class ExecProbe(Probe):
    kind: Literal["exec"] = "exec"
    command: list[str] = Field(min_length=1, max_length=64)


type ReadinessProbe = Annotated[
    TcpProbe | HttpProbe | ExecProbe, Field(discriminator="kind")
]


class VolumeMountError(ValueError):
    pass


class VolumeRef(BaseModel):
    name: str
    created_at: str | None = None
    size_bytes: int | None = None


class Volume(BaseModel):
    """`None` fields are unknown: vibeFS does not report them, or `mounted_by` was not
    counted for this response."""

    name: str
    id: str | None = None
    refs: list[str]
    created_at: str | None = None
    updated_at: str | None = None
    size_bytes: int | None = None
    expires_at: str | None = None
    mounted_by: int | None = None
    labels: dict[str, str] | None = None
    ref_details: list[VolumeRef] | None = None


def _mount_path(path: str) -> str:
    if (
        not path.startswith("/")
        or path.startswith("//")
        or posixpath.normpath(path) != path
        or path == "/"
    ):
        raise VolumeMountError(
            f"mount path {path!r} must be absolute, normalized, and not /"
        )
    if path != SHM_PATH:
        _unreserved(path)
    return path


def _guest_mount_path(path: str) -> str:
    _mount_path(path)
    if path.startswith(_PLATFORM_ROOT_PREFIX):
        raise VolumeMountError(
            f"mount path {path!r} is a platform path: "
            f"{_PLATFORM_ROOT_PREFIX}* names at the root are reserved"
        )
    return path


def _unreserved(path: str) -> None:
    if any(
        path == root or path.startswith(f"{root}/") for root in _RESERVED_MOUNT_ROOTS
    ):
        raise VolumeMountError(
            f"mount path {path!r} is under {', '.join(_RESERVED_MOUNT_ROOTS)}"
        )


def _volume_name(volume: str | Volume) -> str:
    match volume:
        case Volume(name=name):
            return name
        case str():
            return volume


def _upstream_url(value: str) -> str:
    try:
        parts = urlsplit(value)
        port = parts.port
        host = parts.hostname or ""
        _exact_host(host)
    except ValueError:
        raise VolumeMountError(
            "volume source url must be https with a DNS name host"
        ) from None
    if (
        parts.scheme != "https"
        or host.endswith(".")
        or port == 0
        or parts.username is not None
        or parts.query
        or parts.fragment
    ):
        raise VolumeMountError(
            "volume source url must be https without credentials, query or fragment"
        )
    return value.rstrip("/")


def _proxy_url(value: str) -> str:
    try:
        parts = urlsplit(value)
        port = parts.port
        host = parts.hostname or ""
        _exact_host(host)
    except ValueError:
        raise VolumeMountError(
            "volume source proxy_value must be http(s) with a DNS name host"
        ) from None
    if (
        parts.scheme not in ("http", "https")
        or host.endswith(".")
        or port == 0
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
    ):
        raise VolumeMountError(
            "volume source proxy_value must be http(s) without path, query or fragment"
        )
    return value


def _ca_bundle(value: str) -> str:
    if len(value.encode()) > MAX_VOLUME_CA_BUNDLE_BYTES:
        raise VolumeMountError(
            f"volume source ca_bundle exceeds {MAX_VOLUME_CA_BUNDLE_BYTES} bytes"
        )
    if "-----BEGIN CERTIFICATE-----" not in value:
        raise VolumeMountError("volume source ca_bundle must be PEM certificates")
    return value


_TokenValue = Annotated[str, Field(min_length=1, max_length=8192, pattern=r"^[!-~]+$")]
_ProxyValue = Annotated[str, Field(max_length=4096), AfterValidator(_proxy_url)]


class VolumeSource(WireModel):
    """An external vibeFS that serves the volume, instead of Blokhus's own.

    The node's secret gateway calls `url` with the bearer token, through the http(s)
    CONNECT proxy URL when set, trusting `ca_bundle` for the upstream's TLS. Each
    credential is a secret reference (`token`, `proxy`: `secret:workspace:NAME` or
    `cluster:ID`, as for secret bindings) or a value (`token_value`, `proxy_value`),
    which the API stores encrypted and never returns. The sandbox never sees either.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    url: Annotated[str, AfterValidator(_upstream_url)] = Field(max_length=2048)
    token: SecretReference | None = None
    token_value: _TokenValue | None = Field(default=None, repr=False)
    proxy: SecretReference | None = None
    proxy_value: _ProxyValue | None = Field(default=None, repr=False)
    ca_bundle: Annotated[str, AfterValidator(_ca_bundle)] | None = None

    @model_validator(mode="after")
    def validate_credentials(self) -> Self:
        if (self.token is None) == (self.token_value is None):
            raise VolumeMountError(
                "volume source needs exactly one of token and token_value"
            )
        if self.proxy is not None and self.proxy_value is not None:
            raise VolumeMountError("volume source takes proxy or proxy_value, not both")
        return self


class UpdateVolumeCredentialsRequest(WireModel):
    """New inline source values for every mount of `volume` at `ref` whose source
    was created with values; mounts created with the same value share it."""

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    volume: str = Field(pattern=VOLUME_NAME_PATTERN)
    ref: str = Field(default="main", pattern=VOLUME_REF_PATTERN)
    token_value: _TokenValue | None = Field(default=None, repr=False)
    proxy_value: _ProxyValue | None = Field(default=None, repr=False)

    @model_validator(mode="after")
    def validate_values(self) -> Self:
        if self.token_value is None and self.proxy_value is None:
            raise VolumeMountError("pass token_value, proxy_value, or both")
        return self


def _is_vibefs(value: str) -> bool:
    return value == "vibefs"


def _is_empty(value: str) -> bool:
    return not value


class VolumeMount(WireModel):
    """A vibeFS volume ref mounted in a VM; `volume` also takes a `Volume`.

    Every sandbox that mounts a ref shares its files: the last writer of a path
    wins, and other sandboxes see writes within about 2 seconds.

    `volume_id` mounts a volume by its `Volume.id` in place of `volume`, and takes no
    `source`.

    `type="empty_dir"` mounts a volume the sandbox owns, as a Kubernetes `emptyDir`:
    `volume` names it within the sandbox only, and every VM of the sandbox that
    mounts the name shares it. It starts empty, copies of a checkpoint start from
    the checkpointed files, and it is deleted with the sandbox. It takes no `ref` or
    `source`.

    `type="memory"` mounts a tmpfs of `size_limit` instead, as a Kubernetes
    `emptyDir` with `medium: Memory`: it takes no `volume`, `ref`, `read_only` or
    `source`, may also mount at /dev/shm, and lives in its VM's memory, so it
    counts against the VM's memory limit and is never shared with another VM.

    `type="image"` mounts the filesystem of `image`, read-only unless `read_only` is
    false, as a Kubernetes image volume; the VM never runs the image. It takes no
    `volume`, `ref` or `source`. A writable one's writes go to the VM's disk, as
    writes to its root do, but a checkpoint export leaves them out. With a sandbox
    `user` whose group is not root, a writable one gets that group as a Kubernetes
    `fsGroup`: its files belong to the group, which can read and write them,
    directories are setgid, and regular files lose their setuid and setgid bits.
    The group is the user's in the image's /etc/passwd, or the `USER:GROUP` one; a
    numeric user without an entry there and without a group gets none.
    With `sub_path`, an absolute directory of the image read without following
    symlinks, it mounts that directory instead, as a Kubernetes `subPath`.
    The create's registry secrets don't apply to its pull. Mounted last, it hides
    what boot put at its path, such as the platform's tools at /opt/tools.

    `type="checkpoint"` starts `path` with the files the sandbox of `checkpoint_id`
    wrote under `sub_path`, `path` by default, over the image's: the VM boots the
    checkpoint's disk with only those files kept, so they are ordinary writable files
    of its root, not a separate filesystem. Files the checkpoint's image shipped there
    are not carried over, and `sub_path` is read without following symlinks. A VM's
    checkpoint volumes all name one checkpoint, and it keeps that checkpoint's disk
    limit. It takes no `volume`, `ref`, `read_only`,
    `source` or `image`.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal[
        "vibefs", "empty_dir", "memory", "image", "checkpoint", "host_path"
    ] = Field(
        default="vibefs",
        exclude_if=_is_vibefs,
        json_schema_extra={
            "x-enum-varnames": [
                "Vibefs",
                "EmptyDir",
                "Memory",
                "ImageVolume",
                "CheckpointVolume",
                "HostPathVolume",
            ]
        },
    )
    volume: Annotated[str, BeforeValidator(_volume_name)] = Field(
        default="",
        pattern=VOLUME_NAME_PATTERN,
        exclude_if=_is_empty,
        json_schema_extra={"x-go-type-skip-optional-pointer": True},
    )
    volume_id: str | None = Field(
        default=None, pattern=VOLUME_ID_PATTERN, exclude_if=lambda v: v is None
    )
    path: Annotated[str, AfterValidator(_guest_mount_path)] = Field(max_length=1024)
    ref: str = Field(default="main", pattern=VOLUME_REF_PATTERN)
    read_only: bool = False
    source: VolumeSource | None = None
    size_limit: ByteQuantity | None = None
    image: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda v: v is None
    )
    checkpoint_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        pattern=_SNAPSHOT_ID.pattern,
        exclude_if=lambda v: v is None,
    )
    sub_path: str | None = Field(default=None, exclude_if=lambda v: v is None)
    host_path: str | None = Field(
        default=None, max_length=1024, exclude_if=lambda v: v is None
    )
    group: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z0-9._][A-Za-z0-9._-]{0,31}$",
        exclude_if=lambda v: v is None,
    )

    if TYPE_CHECKING:

        def __init__(
            self,
            *,
            type: Literal[
                "vibefs", "empty_dir", "memory", "image", "checkpoint", "host_path"
            ] = "vibefs",
            volume: str | Volume = "",
            volume_id: str | None = None,
            path: str,
            ref: str = "main",
            read_only: bool = ...,
            source: VolumeSource | None = None,
            size_limit: str | None = None,
            image: str | None = None,
            checkpoint_id: str | None = None,
            sub_path: str | None = None,
            host_path: str | None = None,
            group: str | None = None,
        ) -> None: ...

    @model_validator(mode="after")
    def validate_type_fields(self) -> Self:
        if self.image is not None and self.type != "image":
            raise VolumeMountError("only image volumes take an image")
        if self.type != "host_path" and (
            self.host_path is not None or self.group is not None
        ):
            raise VolumeMountError("only host_path volumes take a host_path or group")
        if self.type != "checkpoint" and self.checkpoint_id is not None:
            raise VolumeMountError("only checkpoint volumes take a checkpoint_id")
        if self.type not in ("checkpoint", "image") and self.sub_path is not None:
            raise VolumeMountError("only checkpoint and image volumes take a sub_path")
        return self

    @model_validator(mode="after")
    def validate_type(self) -> Self:
        match self.type:
            case "vibefs":
                _volume_or_id(self)
                if self.size_limit is not None:
                    raise VolumeMountError("only memory volumes take a size_limit")
                _unreserved(self.path)
            case "empty_dir":
                if not self.volume:
                    raise VolumeMountError(f"empty_dir at {self.path!r} needs a volume")
                set_fields = {
                    "ref": self.ref != "main",
                    "volume_id": self.volume_id is not None,
                    "source": self.source is not None,
                    "size_limit": self.size_limit is not None,
                }
                if fields := [name for name, set_ in set_fields.items() if set_]:
                    raise VolumeMountError(
                        f"empty_dir at {self.path!r} takes no {', '.join(fields)}"
                    )
                _unreserved(self.path)
            case "memory":
                if self.size_limit is None or not _positive(self.size_limit):
                    raise VolumeMountError(
                        f"memory volume at {self.path!r} needs a positive size_limit"
                    )
                set_fields = {
                    "volume": bool(self.volume),
                    "volume_id": self.volume_id is not None,
                    "ref": self.ref != "main",
                    "read_only": self.read_only,
                    "source": self.source is not None,
                }
                if fields := [name for name, set_ in set_fields.items() if set_]:
                    raise VolumeMountError(
                        f"memory volume at {self.path!r} takes no {', '.join(fields)}"
                    )
            case "image":
                _image_volume(self)
                if "read_only" not in self.model_fields_set:
                    object.__setattr__(self, "read_only", True)
            case "checkpoint":
                _checkpoint_volume(self)
            case "host_path":
                _host_path_volume(self)
        return self


def _volume_or_id(mount: "VolumeMount") -> None:
    if mount.volume_id is None:
        if not mount.volume:
            raise VolumeMountError(f"mount at {mount.path!r} needs a volume")
        return
    if mount.volume not in {"", mount.volume_id}:
        raise VolumeMountError(f"mount at {mount.path!r} takes a volume or a volume_id")
    if mount.source is not None:
        raise VolumeMountError(f"mount of volume_id at {mount.path!r} takes no source")


def _image_volume(mount: "VolumeMount") -> None:
    if mount.image is None:
        raise VolumeMountError(f"image volume at {mount.path!r} needs an image")
    _takes_no_volume(mount, "image volume")
    _boot_path("image volume", mount.path)
    _sub_path("image volume", mount.sub_path)


def _checkpoint_volume(mount: "VolumeMount") -> None:
    if mount.checkpoint_id is None:
        raise VolumeMountError(
            f"checkpoint volume at {mount.path!r} needs a checkpoint_id"
        )
    set_fields = {
        "volume": bool(mount.volume),
        "volume_id": mount.volume_id is not None,
        "ref": mount.ref != "main",
        "read_only": mount.read_only,
        "source": mount.source is not None,
        "size_limit": mount.size_limit is not None,
    }
    if fields := [name for name, set_ in set_fields.items() if set_]:
        raise VolumeMountError(
            f"checkpoint volume at {mount.path!r} takes no {', '.join(fields)}"
        )
    _boot_path("checkpoint volume", mount.path)
    _sub_path("checkpoint volume", mount.sub_path)


def _sub_path(kind: str, sub_path: str | None) -> None:
    if sub_path is not None:
        if posixpath.normpath(sub_path) != sub_path:
            raise VolumeMountError(f"{kind} sub_path {sub_path!r} must be normalized")
        _boot_path(f"{kind} sub_path", sub_path)


def _boot_path(kind: str, path: str) -> None:
    if len(path) > MAX_IMAGE_VOLUME_PATH_BYTES or not re.fullmatch(
        r"(/[A-Za-z0-9._-]+)+", path
    ):
        raise VolumeMountError(
            f"{kind} {path!r} must be at most "
            f"{MAX_IMAGE_VOLUME_PATH_BYTES} bytes of [A-Za-z0-9._-/]"
        )
    _unreserved(path)
    if path == "/run" or path.startswith("/run/"):
        raise VolumeMountError(f"{kind} {path!r} is under /run")


def _host_path_volume(mount: "VolumeMount") -> None:
    if mount.host_path is None or "\0" in mount.host_path:
        raise VolumeMountError(f"host_path volume at {mount.path!r} needs a host_path")
    _mount_path(mount.host_path)
    _takes_no_volume(mount, "host_path volume")
    _unreserved(mount.path)


def _takes_no_volume(mount: "VolumeMount", kind: str) -> None:
    set_fields = {
        "volume": bool(mount.volume),
        "volume_id": mount.volume_id is not None,
        "ref": mount.ref != "main",
        "source": mount.source is not None,
        "size_limit": mount.size_limit is not None,
    }
    if fields := [name for name, set_ in set_fields.items() if set_]:
        raise VolumeMountError(f"{kind} at {mount.path!r} takes no {', '.join(fields)}")


def _positive(quantity: str) -> bool:
    number = re.split(r"[^+.\d]", quantity, maxsplit=1)[0]
    return any(digit in "123456789" for digit in number)


def vibefs_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "vibefs"]


def empty_dir_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "empty_dir"]


def memory_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "memory"]


def image_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "image"]


def checkpoint_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "checkpoint"]


def host_path_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "host_path"]


def _volume_mounts(mounts: list[VolumeMount]) -> list[VolumeMount]:
    if len(image_mounts(mounts)) > MAX_IMAGE_VOLUMES:
        raise VolumeMountError(f"a VM mounts at most {MAX_IMAGE_VOLUMES} images")
    _checkpoint_mounts(checkpoint_mounts(mounts))
    for parent, child in itertools.permutations(mounts, 2):
        if child.path == parent.path:
            raise VolumeMountError(f"two volume mounts share the path {child.path!r}")
        if _nested(child.path, parent.path):
            _nestable(parent, child)
    _unambiguous_sources(mounts)
    return mounts


def _nested(path: str, parent: str) -> bool:
    return path.startswith(f"{parent}/")


def _nestable(parent: VolumeMount, child: VolumeMount) -> None:
    if parent.type == "memory":
        raise VolumeMountError(
            f"{child.type} mount {child.path!r} can't be under the memory volume "
            f"{parent.path!r}: memory volumes mount last, over what is under them"
        )
    if child.type == "memory" and parent.type in ("vibefs", "empty_dir", "host_path"):
        raise VolumeMountError(
            f"memory volume {child.path!r} can't be under the {parent.type} mount "
            f"{parent.path!r}: a restart of the vibeFS daemon would unmount it"
        )
    if child.type == "checkpoint":
        raise VolumeMountError(
            f"checkpoint volume {child.path!r} can't be under the {parent.type} mount "
            f"{parent.path!r}: its files are on the root disk, under the mount"
        )
    if child.type != "image":
        return
    if parent.type == "checkpoint":
        return
    if parent.type != "image":
        raise VolumeMountError(
            f"image volume {child.path!r} can't be under the {parent.type} mount "
            f"{parent.path!r}: image volumes mount at boot, before it"
        )
    if parent.read_only:
        raise VolumeMountError(
            f"image volume {child.path!r} can't be under the read-only image volume "
            f"{parent.path!r}: Blokhus can't check that its image has the directory"
        )
    if not child.read_only:
        raise VolumeMountError(
            f"writable image volume {child.path!r} can't be under the writable image "
            f"volume {parent.path!r}: their overlay states would nest on the disk"
        )


def _checkpoint_mounts(mounts: list[VolumeMount]) -> None:
    if len(mounts) > MAX_IMAGE_VOLUMES:
        raise VolumeMountError(
            f"a VM mounts at most {MAX_IMAGE_VOLUMES} checkpoint volumes"
        )
    if len({mount.checkpoint_id for mount in mounts}) > 1:
        raise VolumeMountError("a VM's checkpoint volumes all name one checkpoint")
    if sum(len(mount.path) + len(mount.sub_path or "") for mount in mounts) > 256:
        raise VolumeMountError(
            "a VM's checkpoint volume paths and sub_paths take at most 256 bytes"
        )
    sub_paths = [mount.sub_path or mount.path for mount in mounts]
    for path, other in itertools.permutations(sub_paths, 2):
        if path == other or _nested(path, other):
            raise VolumeMountError(
                f"checkpoint volume sub_paths {other!r} and {path!r} overlap"
            )


def parents_first(mounts: Sequence[VolumeMount]) -> list[VolumeMount]:
    return sorted(
        mounts,
        key=lambda mount: sum(_nested(mount.path, other.path) for other in mounts),
    )


def _unambiguous_sources(mounts: Sequence[VolumeMount]) -> None:
    sources: dict[tuple[str, str], VolumeSource | None] = {}
    for mount in mounts:
        key = (mount.volume, mount.ref)
        if sources.setdefault(key, mount.source) != mount.source:
            raise VolumeMountError(
                f"mounts of volume {mount.volume!r} at ref {mount.ref!r} name "
                "different sources"
            )


type VolumeMounts = Annotated[
    list[VolumeMount],
    Field(max_length=MAX_VOLUME_MOUNTS),
    AfterValidator(_volume_mounts),
]


class MemberState(WireModel):
    """One VM's live state; without a probe it is ready and healthy once it runs."""

    legacy_names = MappingProxyType({"exit_code": "exitCode"})

    ready: bool
    """The readiness probe passed once."""
    healthy: bool
    """The latest probe verdict under its failure threshold."""
    exit_code: int | None = Field(default=None, exclude_if=lambda value: value is None)
    """Set once a sidecar's service exits; -1 when the sidecar VM was lost. The sandbox
    VM runs no service."""
    error: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """Why the VM became ready without a guarantee, such as other VMs that can't yet
    reach its ports at localhost, or why a lost sidecar VM stopped, such as running
    out of memory."""


class SidecarStatus(WireModel):
    """A sidecar's stored spec; `/ready` reports its live state."""

    legacy_names = MappingProxyType({"readiness_probe": "readinessProbe"})

    image: str
    entrypoint: list[str] | None = None
    command: list[str] | None = None
    ports: list[int]
    resources: SandboxResources
    readiness_probe: ReadinessProbe | None = None
    docker: bool = False
    cgroup_delegation: bool = False
    secrets: list[SecretBinding] = Field(default_factory=list)
    volumes: list[VolumeMount] = Field(default_factory=list)


class SandboxReadiness(BaseModel):
    """Live probe and service state; nothing is known before the sandbox runs."""

    model_config = ConfigDict(use_attribute_docstrings=True)

    ready: bool
    """The sandbox and every sidecar are ready."""
    health: MemberState
    sidecars: dict[str, MemberState] = Field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class VmMemoryCharge:
    guest_base_mib: int
    vmm_mib: int
    metadata_divisor: int

    def charge_mib(self, memory_limit_mib: int) -> int:
        return (
            self.guest_base_mib
            + self.vmm_mib
            + -(-memory_limit_mib // self.metadata_divisor)
        )


def _shared_charge[T](cls: Callable[..., T], name: str) -> T:
    raw = files("blokhus_common").joinpath(name).read_text(encoding="utf-8")
    try:
        fields = json.loads(raw)
        if not all(type(value) is int and value >= 0 for value in fields.values()):
            raise ValueError("every field must be a non-negative integer")
        return cls(**fields)
    except (AttributeError, TypeError, ValueError) as error:
        raise ValueError(f"the embedded {name} must parse: {error}") from error


VM_MEMORY_CHARGE = _shared_charge(VmMemoryCharge, "vm_memory_charge.json")


def _domains(values: list[str]) -> list[str]:
    domains = {_normalize_domain(value) for value in values}
    return ["*"] if "*" in domains else sorted(domains)


def _blocked_domains(values: list[str]) -> list[str]:
    return _domains([value.strip().lower().removeprefix("*.") for value in values])


def _tailnet_services(values: list[str]) -> list[str]:
    services = {value.strip().lower().removesuffix(".") for value in values}
    if any(
        len(service) > 253
        or any(_DOMAIN_LABEL.fullmatch(label) is None for label in service.split("."))
        for service in services
    ):
        raise ValueError(
            "tailnet_services entries must be service names such as 'grafana-mcp' "
            "or their tailnet hostnames, without a wildcard, scheme, or port"
        )
    return sorted(services)


_CidrList = Annotated[
    list[str],
    AfterValidator(lambda values: sorted({_normalize_ipv4_network(v) for v in values})),
]
_DomainList = Annotated[list[str], AfterValidator(_domains)]
_BlockedDomainList = Annotated[list[str], AfterValidator(_blocked_domains)]
_TailnetServiceList = Annotated[list[str], AfterValidator(_tailnet_services)]


MAX_TTL_SECONDS = 2**31 - 1
type TtlSeconds = Annotated[int, Field(ge=1, le=MAX_TTL_SECONDS, strict=True)]
MAX_CHECKPOINT_TTL_SECONDS = 7 * 24 * 3600
type CheckpointTtlSeconds = Annotated[
    int, Field(ge=1, le=MAX_CHECKPOINT_TTL_SECONDS, strict=True)
]
type PauseAfterIdleSeconds = Annotated[
    int, Field(ge=0, le=MAX_TTL_SECONDS, strict=True)
]


class SetCheckpointTagRequest(WireModel):
    """With `expected_checkpoint_id`, moves the tag only from that checkpoint. A tag
    already at `checkpoint_id` is renewed either way, so a resent move succeeds."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    checkpoint_id: str = Field(
        min_length=1, max_length=128, pattern=_SNAPSHOT_ID.pattern
    )
    expected_checkpoint_id: str | None = Field(
        default=None, min_length=1, max_length=128, pattern=_SNAPSHOT_ID.pattern
    )
    ttl_seconds: CheckpointTtlSeconds = MAX_CHECKPOINT_TTL_SECONDS


class CheckpointTag(BaseModel):
    """`metadata` is the tagged checkpoint's, and `cluster` the cluster it was taken
    in, where a copy of it restores without a download from another cluster."""

    model_config = ConfigDict(extra="ignore")

    name: str
    checkpoint_id: str
    expires_at: str
    metadata: SandboxMetadata
    cluster: str | None = None


class CheckpointTagListResponse(BaseModel):
    tags: list[CheckpointTag]
    next_cursor: str | None = None


class _NetworkPolicyRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    block_network: bool | None = None
    outbound_cidr_allowlist: _CidrList | None = None
    outbound_domain_allowlist: _DomainList | None = None
    outbound_domain_blocklist: _BlockedDomainList | None = None
    http_block_filter: BoundedHttpRequestFilter | None = None
    tailnet_services: _TailnetServiceList | None = None

    @model_validator(mode="after")
    def validate_network_policy(self) -> Self:
        restrictions = (
            self.outbound_cidr_allowlist,
            self.outbound_domain_allowlist,
            self.outbound_domain_blocklist,
            self.http_block_filter,
            self.tailnet_services,
        )
        if self.block_network and any(value is not None for value in restrictions):
            raise ValueError(
                "block_network cannot be combined with outbound network lists, "
                "HTTP filters, or tailnet_services"
            )
        if self.outbound_domain_blocklist is not None and any(
            value is not None
            for value in (self.outbound_cidr_allowlist, self.outbound_domain_allowlist)
        ):
            raise ValueError(
                "outbound_domain_blocklist cannot be combined with outbound allowlists"
            )
        return self


PLATFORM_HELPER: ContextVar[bool] = ContextVar("platform_helper", default=False)


def _validate_registry_secrets(
    image: str | None,
    secrets: SecretBindings,
    *,
    docker: bool,
    owner: str,
    volumes: Sequence[VolumeMount] | None,
) -> None:
    for binding in secrets:
        for path in binding.config_paths if binding.type == "docker_registry" else ():
            for mount in volumes or ():
                if path == mount.path or path.startswith(f"{mount.path}/"):
                    raise VolumeMountError(
                        f"registry config path {path!r} is in the volume mounted at "
                        f"{mount.path!r}"
                    )
    scopes = {binding.scope for binding in secrets if binding.type == "docker_registry"}
    if not docker and "both" in scopes:
        raise SecretBindingError(
            f"{owner} cannot bind registry secrets with scope='both'; use scope='image'"
        )
    if not docker and "docker" in scopes:
        raise SecretBindingError(
            f"{owner} cannot bind registry secrets with scope='docker'"
        )
    image_registry_secret(image, secrets)


class Sidecar(_NetworkPolicyRequest):
    """A service VM beside the sandbox, reachable by name and alias on every port.

    The VM runs `entrypoint`, else the image ENTRYPOINT, followed by
    `command`, else by the image CMD unless `entrypoint` is set, as the
    image USER; this matches `docker run --entrypoint` and a Kubernetes
    `command` without `args`. Secrets apply to this sidecar only. A sidecar
    that sets neither `block_network` nor an `outbound_*` list inherits the
    sandbox's network policy; other unset fields use server defaults.
    """

    image: str = Field(min_length=1, max_length=512)
    entrypoint: list[str] | None = Field(default=None, max_length=256)
    command: list[str] | None = Field(default=None, min_length=1)
    env: SidecarEnvironment = Field(default_factory=dict)
    ports: list[Port] = Field(default_factory=list, max_length=64)
    resources: SandboxResources | None = None
    readiness_probe: ReadinessProbe | None = None
    docker: bool = Field(default=False, strict=True, exclude_if=lambda value: not value)
    kvm: bool = Field(default=False, strict=True, exclude_if=lambda value: not value)
    kernel: GuestKernel = Field(
        default="latest", exclude_if=lambda value: value == "latest"
    )
    cgroup_delegation: bool = Field(
        default=False, strict=True, exclude_if=lambda value: not value
    )
    platform_tools: bool = Field(
        default=True, strict=True, exclude_if=lambda value: value
    )
    secrets: SecretBindings = Field(default_factory=list)
    volumes: VolumeMounts | None = None
    aliases: HostAliases | None = None
    exits: bool = Field(default=False, strict=True, exclude_if=lambda value: not value)
    """Runs once to completion. A non-zero exit fails the create; resumes, forks and
    copies don't run it again."""
    after: After = Field(default_factory=dict, exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def validate_checkpoint_volumes(self) -> Self:
        if checkpoint_mounts(self.volumes):
            raise VolumeMountError("sidecars take no checkpoint volumes")
        return self

    @model_validator(mode="after")
    def validate_exits(self) -> Self:
        if self.exits and (self.ports or self.readiness_probe or self.aliases):
            raise ValueError(
                "a sidecar with exits=true takes no ports, probe or aliases"
            )
        return self

    @model_validator(mode="after")
    def validate_secrets(self) -> Self:
        validate_secret_bindings(self.secrets, self.env)
        for name in split_environment(self.env)[1]:
            secret_env_name(name)
        _validate_registry_secrets(
            self.image,
            self.secrets,
            docker=self.docker,
            owner="sidecars without Docker",
            volumes=self.volumes,
        )
        return self

    @model_validator(mode="after")
    def validate_entrypoint(self) -> Self:
        if self.entrypoint == [] and self.command is None:
            raise ValueError("an empty entrypoint needs a command")
        return self


class CreateSandboxRequest(_NetworkPolicyRequest):
    image: str | None = Field(default=None, min_length=1, max_length=512)
    resources: SandboxResources | None = None
    docker: bool = Field(default=False, strict=True)
    kvm: bool = Field(default=False, strict=True)
    kernel: GuestKernel = Field(
        default="latest", exclude_if=lambda value: value == "latest"
    )
    env: SandboxEnvironment = Field(default_factory=dict)
    metadata: SandboxMetadata = Field(default_factory=dict)
    sidecars: dict[SidecarName, Sidecar] = Field(
        default_factory=dict, max_length=MAX_SIDECARS
    )
    readiness_probe: ReadinessProbe | None = None
    after: After = Field(default_factory=dict, exclude_if=lambda value: not value)
    fuse: bool = Field(default=False, strict=True)
    cgroup_delegation: bool = Field(
        default=False, strict=True, exclude_if=lambda value: not value
    )
    platform_tools: bool = Field(
        default=True, strict=True, exclude_if=lambda value: value
    )
    secrets: SecretBindings = Field(default_factory=list)
    ttl_seconds: TtlSeconds | None = None
    pause_after_idle_s: PauseAfterIdleSeconds | None = None
    volumes: VolumeMounts | None = None
    user: SandboxUser | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    aliases: HostAliases | None = None
    host_aliases: list[HostAlias] | None = None
    trusted_ca_urls: TrustedCaUrls = Field(
        default_factory=list, exclude_if=lambda value: not value
    )
    network_groups: NetworkGroups | None = None
    project: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        exclude_if=lambda value: value is None,
    )
    """The project to create the sandbox in, available after the control-plane
    switch; `None` creates it in the caller's personal project."""
    network_prefixes: NetworkPrefixes | None = None
    regions: Regions | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    architecture: Architecture | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    qos_class: QosClass | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def validate_names(self) -> Self:
        names = [
            *(self.aliases or ()),
            *(
                name
                for sidecar_name, sidecar in self.sidecars.items()
                for name in (sidecar_name, *(sidecar.aliases or ()))
            ),
        ]
        seen: set[str] = set()
        for name in names:
            if name.lower() == "localhost" or name.lower() in seen:
                raise ValueError(f"name {name!r} is localhost or used by two VMs")
            seen.add(name.lower())
        return self

    @model_validator(mode="after")
    def validate_secrets(self) -> Self:
        vibefs = [
            m
            for m in self.volumes or ()
            if m.type in ("vibefs", "empty_dir", "host_path")
        ]
        _check_network_prefixes(self.network_groups, self.network_prefixes)
        if self.fuse and vibefs:
            raise ValueError("fuse and volumes cannot be combined on one sandbox yet")
        validate_secret_bindings(self.secrets, self.env)
        _validate_registry_secrets(
            self.image,
            self.secrets,
            docker=self.docker,
            owner="sandboxes without Docker",
            volumes=self.volumes,
        )
        return self

    @model_validator(mode="after")
    def validate_after(self) -> Self:
        waits = {"": self.after} | {
            name: sidecar.after for name, sidecar in self.sidecars.items()
        }
        for name, after in waits.items():
            for target, condition in after.items():
                sidecar = self.sidecars.get(target)
                if sidecar is None or target == name:
                    raise ValueError(f"after names {target!r}, not another sidecar")
                if (condition == SidecarCondition.EXITED) != sidecar.exits:
                    raise ValueError(
                        f"wait for {target!r} to be 'exited' when it sets exits=true, "
                        "else 'ready'"
                    )
        order: list[str] = []
        while len(order) < len(self.sidecars):
            ready = [
                name
                for name, sidecar in self.sidecars.items()
                if name not in order and set(sidecar.after) <= set(order)
            ]
            if not ready:
                cycle = sorted(set(self.sidecars) - set(order))
                raise ValueError(f"sidecars {cycle} wait on each other in a cycle")
            order.extend(ready)
        return self

    @model_validator(mode="after")
    def validate_source_values(self) -> Self:
        sidecar_mounts = (m for s in self.sidecars.values() for m in s.volumes or ())
        values: dict[tuple[str, str, str], str] = {}
        for mount in (*(self.volumes or ()), *sidecar_mounts):
            if mount.source is None:
                continue
            for field, value in (
                ("token", mount.source.token_value),
                ("proxy", mount.source.proxy_value),
            ):
                key = (mount.volume, mount.ref, field)
                if value is not None and values.setdefault(key, value) != value:
                    raise VolumeMountError(
                        f"mounts of volume {mount.volume!r} at ref {mount.ref!r} pass "
                        f"different {field} values"
                    )
        return self


class _BatchRequest(_NetworkPolicyRequest):
    count: int = Field(ge=1, le=MAX_SANDBOX_BATCH_SIZE)
    env: SandboxEnvironment | None = None
    metadata: SandboxMetadata = Field(default_factory=dict)
    secrets: SecretBindings = Field(default_factory=list)
    ttl_seconds: TtlSeconds | None = None
    user: SandboxUser | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    pause_after_idle_s: PauseAfterIdleSeconds | None = None
    network_groups: NetworkGroups | None = None
    network_prefixes: NetworkPrefixes | None = None
    regions: Regions | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    project: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        exclude_if=lambda value: value is None,
    )
    """The project to create the sandboxes in, available after the control-plane
    switch; `None` is the snapshot source's project, or the caller's personal
    project for an image."""

    @model_validator(mode="after")
    def validate_secrets(self) -> Self:
        validate_secret_bindings(self.secrets, self.env)
        _check_network_prefixes(self.network_groups, self.network_prefixes)
        if self.network_prefixes and self.count != 1:
            raise ValueError("network_prefixes need count=1")
        return self


class CreateImageBatchRequest(_BatchRequest):
    """Create a bounded fan-out from an image; every child gets the same mounts."""

    image: str | None = Field(default=None, min_length=1, max_length=512)
    architecture: Architecture | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    qos_class: QosClass | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    resources: SandboxResources | None = None
    docker: bool | None = Field(default=None, strict=True)
    kvm: bool | None = Field(default=None, strict=True)
    kernel: GuestKernel = Field(
        default="latest", exclude_if=lambda value: value == "latest"
    )
    volumes: VolumeMounts | None = None
    platform_tools: bool = Field(
        default=True, strict=True, exclude_if=lambda value: value
    )
    gang: bool = Field(default=False, strict=True, exclude_if=lambda value: not value)
    """Start every child on a whole GPU host of its own, or none of them; join them in
    one network group; delete them all once one fails or is deleted. Child `i` gets
    `NODE_RANK=i`, `NNODES`, `MASTER_ADDR` (child 0's network group address) and
    `MASTER_PORT`."""

    @model_validator(mode="after")
    def validate_gang(self) -> Self:
        if not self.gang:
            return self
        if self.count < 2 or self.resources is None or not self.resources.gpu_count:
            raise ValueError("gang needs count of at least 2 and resources.gpu_count")
        return self

    @model_validator(mode="after")
    def validate_registry_secrets(self) -> Self:
        _validate_registry_secrets(
            self.image,
            self.secrets,
            docker=self.docker is True,
            owner="sandboxes without Docker",
            volumes=self.volumes,
        )
        return self


class CreateSnapshotBatchRequest(_BatchRequest):
    """Create a bounded fan-out from a durable snapshot; it fixes the resources unless
    the copies boot from its disk alone."""

    snapshot_id: str = Field(
        min_length=1,
        max_length=len(CHECKPOINT_TAG_PREFIX) + MAX_CHECKPOINT_TAG_LENGTH,
        pattern=f"^(?:[A-Za-z0-9_-]+|{CHECKPOINT_TAG_PREFIX}{_TAG_NAME})$",
    )
    """A checkpoint ID, or `tag:<name>` for the checkpoint that the caller's tag points
    to when the request arrives."""
    volume_credentials: list[UpdateVolumeCredentialsRequest] = Field(
        default_factory=list, max_length=MAX_VOLUME_MOUNTS
    )
    restore_memory: bool | None = Field(default=None, strict=True)
    resources: SandboxResources | None = None

    @model_validator(mode="after")
    def validate_registry_secrets(self) -> Self:
        if self.resources is not None and self.restore_memory:
            raise ValueError("resources need a restore without memory")
        if any(
            binding.type == "docker_registry" and binding.scope != "docker"
            for binding in self.secrets
        ):
            raise SecretBindingError(
                "snapshot creates inherit their image; registry secrets need "
                "scope='docker'"
            )
        return self


CreateSandboxBatchRequest = CreateImageBatchRequest | CreateSnapshotBatchRequest


class SnapshotSandboxRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["disk"] = "disk"
    metadata: SandboxMetadata = Field(default_factory=dict)
    ttl_seconds: CheckpointTtlSeconds | None = None


class PauseSandboxRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ttl_seconds: CheckpointTtlSeconds | None = None
    storage: CheckpointStorage = "remote"
    discard_cuda_state: bool = False
    """GPU sandboxes only. CUDA processes are killed; non-CUDA processes resume. The
    checkpoint saves no device memory."""


class ResumeSandboxRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    secrets: SecretBindings = Field(default_factory=list)
    """Each replaces the paused sandbox's binding with the same `env` or registry
    `host`, keeping its placeholder, or adds one; the sandbox keeps its others."""

    @model_validator(mode="after")
    def validate_registry_secrets(self) -> Self:
        if any(
            binding.type == "docker_registry" and binding.scope != "docker"
            for binding in self.secrets
        ):
            raise SecretBindingError(
                "a resume keeps its image; registry secrets need scope='docker'"
            )
        return self


class ResumeSandboxResponse(WireModel):
    """The answer to a resume with `secrets`; APIs that predate them answer without
    a body, having ignored the secrets."""

    model_config = ConfigDict(extra="ignore")

    rebound: list[str] = Field(min_length=1)
    """Keys of the stored bindings: `env:NAME`, `registry:HOST`, `git_signing`, or
    `workload_identity:CLOUD`."""


class SnapshotSandboxResponse(WireModel):
    model_config = ConfigDict(extra="ignore")
    snapshot_id: str
    kind: CheckpointKind


class SetSandboxTtlRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ttl_seconds: TtlSeconds | None


class SetSandboxMemoryRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_limit: ByteQuantity


type SandboxSort = Literal[
    "sandbox_id", "status", "resources", "node", "created_at", "metadata"
]
type SortDirection = Literal["asc", "desc"]


MAX_EXEC_SEQUENCE_TIMEOUT_MS = 86_400_000


class SandboxNetwork(WireModel):
    groups: list[str] = Field(json_schema_extra={"uniqueItems": True})
    """Unique, sorted by name."""
    address: str
    prefixes: list[str] = Field(default_factory=list)
    mtu: int | None = None
    error: str | None = None
    """Members whose hosts don't route to this sandbox yet."""


class SandboxStatus(WireModel):
    legacy_names = MappingProxyType({
        "sandbox_id": "sandboxId",
        "endpoint_url": "endpointURL",
        "created_at": "createdAt",
        "readiness_probe": "readinessProbe",
        "snapshot_id": "snapshotId",
    })

    sandbox_id: str
    endpoint_url: str | None = None
    metadata: SandboxMetadata = Field(default_factory=dict)
    phase: SandboxPhase
    node: str | None
    created_at: str | None = None
    image: str | None = None
    resources: SandboxResources
    docker: bool = False
    kvm: bool = False
    kernel: GuestKernel = "latest"
    secrets: list[SecretBinding] = Field(default_factory=list)
    readiness_probe: ReadinessProbe | None = None
    fuse: bool = False
    cgroup_delegation: bool = False
    sidecars: dict[str, SidecarStatus] = Field(default_factory=dict)
    slot: int | None = None
    snapshot_id: str | None = None
    conditions: list[SandboxCondition] = Field(default_factory=list)
    expires_at: str | None = None
    pending_ttl_seconds: int | None = None
    pending_reason: str | None = None
    deleted_at: str | None = None
    created_by: str | None = None
    origin: str | None = None
    pause_after_idle_s: int | None = None
    volumes: list[VolumeMount] = Field(default_factory=list)
    user: str | None = None
    network: SandboxNetwork | None = None
    cuda_state: CudaState | None = None
    """The CUDA state of the checkpoint the sandbox last paused to or was restored
    from."""
    node_bound_reason: str | None = None
    """Why a paused sandbox resumes only on its node, whatever its pause's storage:
    its checkpoint stays there and is lost with the node."""
    qos_class: QosClass = "shared"
    project: str | None = None
    """`None` for a personal sandbox."""
    resume_failure: str | None = None
    """Why the last resume failed, a platform fault. The sandbox stays paused on its
    checkpoint; resuming it again clears this."""


type VolumeTtlSeconds = Annotated[int, Field(ge=1, le=MAX_TTL_SECONDS, strict=True)]


class CreateVolumeRequest(WireModel):
    """Create a volume with an empty `main` ref.

    With `exist_ok`, an existing volume is returned unchanged, its TTL included.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(pattern=VOLUME_NAME_PATTERN)
    exist_ok: bool = False
    ttl_seconds: VolumeTtlSeconds | None = None


class CreateVolumeRefRequest(WireModel):
    """Branch ref `name` from the current files of `from_ref`.

    With `exist_ok`, an existing ref is kept unchanged, its TTL included.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(pattern=VOLUME_REF_PATTERN)
    from_ref: str = Field(default="main", pattern=VOLUME_REF_PATTERN)
    exist_ok: bool = False
    ttl_seconds: VolumeTtlSeconds | None = None


class SyncVolumesRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    timeout_ms: int = Field(default=30_000, ge=1, le=600_000)


type VolumeSort = Literal["name", "size_bytes", "updated_at", "created_at"]


class VolumeListResponse(BaseModel):
    volumes: list[Volume]
    next_cursor: str | None = None
    total: int | None = None
    total_size_bytes: int | None = None


type QuotaHours = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class QuotaLimits(WireModel):
    """Limits on reserved resources over a sliding window of `window_seconds`;
    `None` is unlimited. Enforced only on creates, and only with `quota_enforced`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    window_seconds: int = Field(default=30 * 86_400, ge=3_600, le=366 * 86_400)
    cpu_hours: QuotaHours | None = None
    memory_gib_hours: QuotaHours | None = None
    disk_gib_hours: QuotaHours | None = None


class QuotaUsage(BaseModel):
    cpu_hours: float
    memory_gib_hours: float
    disk_gib_hours: float


class Caller(BaseModel):
    subject: str
    kind: Literal["user", "service"]
    organization: str | None = None
    """`org:<id>` for Mistral Cloud callers, `mistral` for Mistral's own; `None` from
    an API older than projects."""
    groups: list[str] = Field(default_factory=list)
    """The groups that `group:` project members match."""


type ProjectRole = Literal["viewer", "user", "editor", "owner"]
"""Each role includes the ones before it."""


class Project(WireModel):
    project_id: str
    organization: str
    """`mistral` or `org:<id>`, as `Caller.organization`."""
    name: str
    created_by: str | None
    created_at: str
    role: ProjectRole | None
    """The caller's effective role."""


class ProjectListResponse(BaseModel):
    projects: list[Project]


class CreateProjectRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(max_length=63, pattern=PROJECT_NAME_PATTERN)
    """Unique in the caller's organization."""


class UpdateProjectRequest(CreateProjectRequest):
    pass


class ProjectBinding(WireModel):
    member: str
    """A subject, `group:<name>` for a group, or `*` for every human user of the
    project's organization."""
    role: ProjectRole
    updated_by: str | None
    updated_at: str


class ProjectBindingListResponse(BaseModel):
    bindings: list[ProjectBinding]


class PutProjectBindingRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    member: str = Field(min_length=1)
    role: ProjectRole


class PrincipalQuota(BaseModel):
    principal: str
    quota: QuotaLimits
    custom: bool
    updated_by: str | None = None
    updated_at: str | None = None
    usage: QuotaUsage | None = None


type QuotaSort = Literal[
    "utilization",
    "principal",
    "window",
    "cpu_hours",
    "memory_gib_hours",
    "disk_gib_hours",
    "edited",
]


class QuotaUsagePoint(BaseModel):
    at: int
    hourly: QuotaUsage
    window: QuotaUsage


class PrincipalUsageHistory(BaseModel):
    principal: str
    quota: QuotaLimits
    points: list[QuotaUsagePoint]


class PrincipalQuotaListResponse(BaseModel):
    default: QuotaLimits
    quotas: list[PrincipalQuota]
    enforced: bool = False


class _Cursor(WireModel):
    legacy_names = MappingProxyType({"sandbox_id": "sandboxId"})

    direction: SortDirection
    sandbox_id: str = Field(min_length=1, max_length=128)


class _TextCursor(_Cursor):
    sort: Literal["sandbox_id", "node", "metadata"]
    value: str


class _StatusCursor(_Cursor):
    sort: Literal["status"]
    value: int = Field(ge=0, le=6)


class _ResourcesCursor(_Cursor):
    sort: Literal["resources"]
    value: Annotated[list[NonNegativeInt], Field(min_length=2, max_length=2)]


class _CreatedAtCursor(_Cursor):
    sort: Literal["created_at"]
    value: AwareDatetime


type SandboxListCursor = Annotated[
    _TextCursor | _StatusCursor | _ResourcesCursor | _CreatedAtCursor,
    Field(discriminator="sort"),
]


class SandboxListResponse(WireModel):
    legacy_names = MappingProxyType({"next_cursor": "nextCursor"})

    sandboxes: list[SandboxStatus] = Field(default_factory=list)
    next_cursor: SandboxListCursor | None = None


class DeleteSandboxBatchRequest(WireModel):
    model_config = ConfigDict(extra="forbid")

    metadata: SandboxMetadataSelector


class DeleteSandboxBatchResponse(BaseModel):
    model_config = ConfigDict(use_attribute_docstrings=True)

    count: int
    """Number of newly accepted sandbox deletions."""
    complete: bool
    """False when the deadline left matching sandboxes; the reconciler accepts their
    deletion without another request."""


class SandboxOverviewNodeResponse(WireModel):
    legacy_names = MappingProxyType({
        "node_id": "nodeId",
        "sandbox_count": "sandboxCount",
        "cpu_millis": "cpuMillis",
        "memory_mib": "memoryMiB",
    })

    node_id: str
    sandbox_count: int
    cpu_millis: int
    memory_mib: int


class SandboxOverviewPendingStarts(BaseModel):
    threshold_seconds: int
    count: int
    clusters: dict[str, int]
    oldest_seconds: float | None = None


class SandboxOverviewResponse(WireModel):
    legacy_names = MappingProxyType({
        "phase_counts": "phaseCounts",
        "checkpoint_count": "checkpointCount",
        "cpu_millis": "cpuMillis",
        "memory_mib": "memoryMiB",
    })

    phase_counts: dict[SandboxPhase, int]
    checkpoint_count: int
    cpu_millis: int
    memory_mib: int
    nodes: list[SandboxOverviewNodeResponse]
    pending_starts: SandboxOverviewPendingStarts | None = None


class SandboxStatsTti(BaseModel):
    p50_seconds: float
    p95_seconds: float
    p99_seconds: float
    count: int


class SandboxStatsTtiTiers(BaseModel):
    tti_hot: SandboxStatsTti | None
    tti_cold: SandboxStatsTti | None


class SandboxStatsBucket(SandboxStatsTtiTiers):
    start_ms: int
    created: int
    terminated: int
    failed: int


class SandboxStatsCount(BaseModel):
    value: str
    count: int


class SandboxStatsTotals(SandboxStatsTtiTiers):
    created: int
    terminated: int
    failed: int


class SandboxStatsResponse(SandboxStatsTotals):
    bucket_seconds: int
    buckets: list[SandboxStatsBucket]
    previous: SandboxStatsTotals | None
    failures: list[SandboxStatsCount]
    images: list[SandboxStatsCount]
    principals: list[SandboxStatsCount]
    created_via: list[SandboxStatsCount]


type SandboxEventCategory = Literal["lifecycle", "command", "file", "access"]


class SandboxEvent(BaseModel):
    """One thing that happened to or in a sandbox. Fields its kind doesn't set are
    null; `details` holds the rest, such as a command's text, cwd and exit code."""

    model_config = ConfigDict(use_attribute_docstrings=True)

    time: AwareDatetime
    kind: str
    """`created`, `ready`, `paused`, `command`, `file_uploaded`, `terminal_opened`...;
    new kinds can appear."""
    category: str
    """lifecycle, command, file or access; new categories can appear."""
    state: str | None = None
    cause: str | None = None
    """By kind: `failed`, the failure reason; `requeued`, the node's refusal kind;
    `ttl_set`, user, cleared, started (the create's TTL armed at its first ready),
    activity (30 minutes out) or terminal (24 hours out); `pausing`, idle;
    `paused`, restore_failed; `resuming`, the sandbox route whose call woke it
    (commands, files, terminals, resume...), empty when no route did;
    `ready`, pause_aborted; `stopping`, user, ttl, batch,
    void or reclaim (a higher-priority owner took its GPU host); `terminated`, as
    `stopping` or node_retired; `node_lost`, checkpoint_lost."""
    actor: str | None = None
    """Who made the request: the user ID it was made as; null for the platform."""
    client: str | None = None
    """python, go, typescript, mcp, ui or http."""
    subject: str | None = None
    """What it acted on: a command ID ('' for exec), path, PID, terminal session ID,
    guest port or checkpoint ID."""
    outcome: str | None = None
    """ok, error (nonzero exit), oom, cancelled, timeout, failed or rejected (a 4xx the
    request caused, such as a missing file); null while unknown."""
    duration_ms: int | None = None
    bytes: int | None = None
    expires_at: AwareDatetime | None = None
    """The TTL deadline after this event, when the event knows it."""
    details: dict[str, JsonValue] = Field(default_factory=dict)
    """By kind: the first `ready`, its start tier and path; `requeued`, the refusing
    node, its error and the room it reported; `ttl_set` by a user, `ttl_seconds`;
    `command`, its text with likely secrets masked, cwd, user and sidecar;
    `command_finished`, `exit_code`; `terminal_opened`, `resumed` for a reattach."""


class SandboxEventPage(BaseModel):
    model_config = ConfigDict(use_attribute_docstrings=True)

    events: list[SandboxEvent]
    next_cursor: str | None
    """Pass it back as `before` for older events; null when there are no more."""


class SandboxFlowResponse(BaseModel):
    since: int
    until: int
    bucket_seconds: int
    kinds: list[str]
    origins: list[str]
    clusters: list[str]
    causes: list[str]
    rows: list[list[int]]
    latency_kinds: list[str] = Field(default_factory=list)
    latency: list[list[int]] = Field(default_factory=list)
    fleet_latency: list[list[int]] = Field(default_factory=list)
    starts: list[list[int]] = Field(default_factory=list)
    latency_window: list[list[int]] = Field(default_factory=list)
    fleet_latency_window: list[list[int]] = Field(default_factory=list)


class NodeResponse(BaseModel):
    node_id: str
    cluster_id: str
    node_session_id: str
    runtime_profile: str
    kubernetes_node_name: str
    kubernetes_cluster: str | None = None
    last_registered_at: AwareDatetime
    total_gpus: int | None = None
    available_gpus: int | None = None


class NodeListResponse(BaseModel):
    nodes: list[NodeResponse]


class SandboxExecCommand(WireModel):
    legacy_names = MappingProxyType({"timeout_ms": "timeoutMs"})

    model_config = ConfigDict(extra="forbid")

    cmd: str
    timeout_ms: int | None = Field(default=None, gt=0, le=MAX_EXEC_SEQUENCE_TIMEOUT_MS)
    cwd: str | None = None
    env: dict[str, str] = Field(default_factory=dict)
    user: str | None = Field(
        default=None, min_length=1, exclude_if=lambda value: value is None
    )


class ExecResult(WireModel):
    legacy_names = MappingProxyType({
        "exit_code": "exitCode",
        "stdout_lost_bytes": "stdoutLostBytes",
        "stderr_lost_bytes": "stderrLostBytes",
        "oom_killed": "oomKilled",
    })

    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    stdout_lost_bytes: int = 0
    stderr_lost_bytes: int = 0
    oom_killed: bool = False
    """The kernel's OOM killer killed the command's own process. A kill of a process
    that the command started might not be reported."""


class SandboxProcessSignalRequest(WireModel):
    model_config = ConfigDict(extra="forbid")

    signal: str = Field(min_length=1)


class SandboxProcessInputRequest(WireModel):
    model_config = ConfigDict(extra="forbid")

    data: str


class ProcessInfo(BaseModel):
    pid: int
    cmd: list[str]
    running: bool
    process_id: str | None = None


class ProcessList(BaseModel):
    processes: list[ProcessInfo]


class Ok(BaseModel):
    ok: Literal[True] = True


class FileWrite(BaseModel):
    model_config = ConfigDict(use_attribute_docstrings=True)

    ok: Literal[True] = True
    bytes: int
    user: str | None = Field(default=None, exclude_if=lambda value: value is None)
    """The user the file was written as; absent when it was written as the image
    USER."""


class FileContent(BaseModel):
    """A byte range of a file, as text."""

    model_config = ConfigDict(use_attribute_docstrings=True)

    path: str
    encoding: Literal["utf-8", "base64"]
    """`base64` if the content is not valid UTF-8."""
    content: str
    offset: int
    next_offset: int
    """Use as `offset` to read more."""
    eof: bool
    """`content` includes the end of the file."""
    size_bytes: int | None
