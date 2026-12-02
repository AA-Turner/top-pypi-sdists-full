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
from typing import TYPE_CHECKING, Annotated, Literal, Self, TypedDict, Unpack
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
    NonNegativeInt,
    WithJsonSchema,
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
    inline_value,
    secret_env_name,
    split_environment,
    validate_secret_bindings,
)
from blokhus_common.wire import LegacyName, WireModel

_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_DOMAIN_LABEL = re.compile(f"^{_LABEL}$")
SIDECAR_NAME_PATTERN = _DOMAIN_LABEL.pattern
_HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
HOST_ALIAS_PATTERN = rf"^{_HOST_LABEL}(?:\.{_HOST_LABEL})*$"
MAX_HOST_ALIASES = 16
MAX_NETWORK_PREFIXES = 16
MAX_NETWORK_GROUPS = 8
# Every network group's member addresses, unless the API configures another range.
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
        # The tailnet, and the node's tailnet and Docker mirror VIPs: a member's
        # prefix would capture its peers' traffic to them.
        "100.64.0.0/10",
        "192.0.2.0/24",
    )
)
_SNAPSHOT_ID = re.compile(r"^[A-Za-z0-9_-]+$")

MAX_SANDBOX_BATCH_SIZE = 256
MAX_SIDECARS = 16
MAX_SANDBOX_GPUS = 8
MAX_VOLUME_MOUNTS = 16
# Each image volume is one more drive and one more Nydus device on the node.
MAX_IMAGE_VOLUMES = 4
MAX_IMAGE_VOLUME_PATH_BYTES = 128
VOLUME_NAME_PATTERN = r"^[a-z0-9][a-z0-9-]{0,62}$"
# vibeFS's id of a volume, which is also a volume name.
VOLUME_ID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
# A ref is one path segment of the vibeFS data plane, which suffixes it with ":".
VOLUME_REF_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"
_RESERVED_MOUNT_ROOTS = ("/dev", "/proc", "/sys")
# The one reserved path a memory volume may take: its VM's shared memory.
SHM_PATH = "/dev/shm"
# A stored reference to an inline volume source value, which the API generates.
INLINE_REFERENCE = re.compile(r"^blokhus:[0-9a-f]{32}$")
MAX_VOLUME_CA_BUNDLE_BYTES = 512 * 1024
type GuestErrorReason = Literal[
    "file_not_found",
    "file_permission_denied",
    "file_invalid_path",
    "upload_body_idle",
    "disk_full",
    "upload_too_large",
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
]
# Longer commands run from a guest memfd rather than argv; this bounds the request.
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
# Batch deletion must name at least one pair; it never matches every sandbox.
type SandboxMetadataSelector = Annotated[SandboxMetadata, Field(min_length=1)]
# A DNS label that resolves to the sidecar in the sandbox and every sidecar.
type SidecarName = Annotated[str, Field(pattern=SIDECAR_NAME_PATTERN)]
# One VM of a sandbox: "" is the sandbox VM, a sidecar name one of its sidecars.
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
# More names that every VM of the sandbox resolves to one VM.
type HostAliases = Annotated[list[_HostName], Field(max_length=MAX_HOST_ALIASES)]


def _unscoped(ip: IPvAnyAddress) -> IPvAnyAddress:
    if isinstance(ip, ipaddress.IPv6Address) and ip.scope_id is not None:
        raise ValueError(f"host alias IP {ip} must not have a zone ID")
    return ip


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


def _distinct_groups(values: list[str]) -> list[str]:
    if len(set(values)) != len(values):
        raise ValueError(f"network groups {values} repeat a name")
    return sorted(values)


# A DNS label; sandboxes that name the same group reach each other. Names are
# global, not scoped to a caller.
type NetworkGroupName = Annotated[str, Field(pattern=SIDECAR_NAME_PATTERN)]
type NetworkGroups = Annotated[
    list[NetworkGroupName],
    Field(
        min_length=1,
        max_length=MAX_NETWORK_GROUPS,
        description="Unique group names.",
        json_schema_extra={"uniqueItems": True},
    ),
    AfterValidator(_distinct_groups),
]
# IPv4 CIDRs the group routes to this sandbox, such as its pod CIDR.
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
    # Not the GuestErrorReason values: Go would prefix that enum's constants.
    RESTORE_TIMED_OUT = "restore_timed_out"
    GUEST_HEALTH_TIMED_OUT = "guest_health_timed_out"
    SECRET_NOT_FOUND = "secret_not_found"
    SECRET_INVALID = "secret_invalid"
    OOM_KILLED = "oom_killed"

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
        }[self]
        return f"{(cause or self.message).rstrip('.')}. {next_step}"


class SandboxCondition(BaseModel):
    type: Literal["Failed"]
    reason: SandboxFailureReason
    message: str

    @field_validator("reason", mode="before")
    @classmethod
    def _read_newer_reason(cls, value: str) -> SandboxFailureReason:
        return SandboxFailureReason.read(value)


class CreateSandboxResponse(WireModel):
    model_config = ConfigDict(extra="ignore")
    sandbox_id: Annotated[str, LegacyName("sandboxId")] = Field(min_length=1)
    endpoint_url: Annotated[str | None, LegacyName("endpointURL")]
    phase: SandboxPhase
    created_at: Annotated[str, LegacyName("createdAt")] = Field(min_length=1)


class CreateSandboxBatchItemResponse(CreateSandboxResponse):
    created: bool


class CreateSandboxBatchResponse(BaseModel):
    sandboxes: list[CreateSandboxBatchItemResponse] = Field(default_factory=list)


class CheckpointStatus(WireModel):
    model_config = ConfigDict(extra="ignore")
    checkpoint_id: Annotated[str, LegacyName("checkpointId")]
    state: CheckpointLifecycleState
    source_sandbox_id: Annotated[str, LegacyName("sourceSandboxId")]
    metadata: SandboxMetadata = Field(default_factory=dict)
    parent_checkpoint_id: Annotated[str | None, LegacyName("parentCheckpointId")]
    size_bytes: Annotated[int, LegacyName("sizeBytes")]
    captured_at: Annotated[str, LegacyName("capturedAt")]
    durable_at: Annotated[str | None, LegacyName("durableAt")]
    available_replicas: Annotated[int, LegacyName("availableReplicas")]
    desired_replicas: Annotated[int, LegacyName("desiredReplicas")]
    deletion_started_at: Annotated[str | None, LegacyName("deletionStartedAt")]
    kind: CheckpointKind = CheckpointKind.FULL


class CheckpointListResponse(BaseModel):
    checkpoints: list[CheckpointStatus] = Field(default_factory=list)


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


# Cores or millicores, such as "4" or "500m".
type CpuQuantity = Annotated[str, Field(pattern=r"^\d+(?:\.\d+)?m?$")]
# Bytes, or decimal and binary megabytes and gigabytes, such as "512Mi" or "2G".
type ByteQuantity = Annotated[str, Field(pattern=r"^\d+(?:\.\d+)?(?:Gi|Mi|G|M)?$")]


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
        ge=1,
        le=MAX_SANDBOX_GPUS,
        strict=True,
        exclude_if=lambda v: v is None,
    )
    gpu_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Accelerator type; the API accepts only h100, the default.",
        exclude_if=lambda v: v is None,
    )

    @model_validator(mode="after")
    def validate_gpu_type(self) -> Self:
        if self.gpu_type is not None and self.gpu_count is None:
            raise ValueError("gpu_type requires gpu_count")
        return self


# Sub-millisecond periods would truncate to 0 ms on the wire.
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
    """An invalid mount; its message names the mount, never other request values."""


class VolumeRef(BaseModel):
    name: str
    created_at: str | None = None
    size_bytes: int | None = None


class Volume(BaseModel):
    """`None` fields are unknown: vibeFS does not report them, or `mounted_by` was not
    counted for this response."""

    name: str
    # vibeFS's id, which `VolumeMount.volume_id` takes.
    id: str | None = None
    refs: list[str]
    created_at: str | None = None
    # The last commit on any ref.
    updated_at: str | None = None
    # Summed over refs; forked refs share storage, so this can exceed stored bytes.
    size_bytes: int | None = None
    # When the last ref expires, and vibeFS deletes the volume with it.
    expires_at: str | None = None
    # Sandboxes not yet deleted, paused ones included, that mount the volume.
    mounted_by: int | None = None
    labels: dict[str, str] | None = None
    # Each ref of `refs`, in its order.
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


# Plain aliases, so OpenAPI inlines them.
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

    # The vibeFS API base, such as https://api.mistral.ai/v1/fs.
    url: Annotated[str, AfterValidator(_upstream_url)] = Field(max_length=2048)
    token: SecretReference | None = None
    token_value: _TokenValue | None = Field(default=None, repr=False)
    proxy: SecretReference | None = None
    # May embed credentials, such as https://user:password@proxy:3128.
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
    The create's registry secrets don't apply to its pull. Mounted last, it hides
    what boot put at its path, such as the platform's tools at /opt/tools.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["vibefs", "empty_dir", "memory", "image"] = Field(
        default="vibefs",
        exclude_if=_is_vibefs,
        # Keeps the Go SDK's constant names: "image" is also a registry scope.
        json_schema_extra={
            "x-enum-varnames": ["Vibefs", "EmptyDir", "Memory", "ImageVolume"]
        },
    )
    # Required for vibeFS and empty_dir; the Go SDK keeps it a plain string.
    volume: Annotated[str, BeforeValidator(_volume_name)] = Field(
        default="",
        pattern=VOLUME_NAME_PATTERN,
        exclude_if=_is_empty,
        json_schema_extra={"x-go-type-skip-optional-pointer": True},
    )
    volume_id: str | None = Field(
        default=None, pattern=VOLUME_ID_PATTERN, exclude_if=lambda v: v is None
    )
    path: Annotated[str, AfterValidator(_mount_path)] = Field(max_length=1024)
    ref: str = Field(default="main", pattern=VOLUME_REF_PATTERN)
    read_only: bool = False
    # Write-only: sandbox status omits it.
    source: VolumeSource | None = None
    # Memory volumes only.
    size_limit: ByteQuantity | None = None
    # Image volumes only.
    image: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda v: v is None
    )

    if TYPE_CHECKING:

        def __init__(
            self,
            *,
            type: Literal["vibefs", "empty_dir", "memory", "image"] = "vibefs",
            volume: str | Volume = "",
            volume_id: str | None = None,
            path: str,
            ref: str = "main",
            read_only: bool = ...,
            source: VolumeSource | None = None,
            size_limit: str | None = None,
            image: str | None = None,
        ) -> None: ...

    @model_validator(mode="after")
    def validate_type(self) -> Self:
        if self.image is not None and self.type != "image":
            raise VolumeMountError("only image volumes take an image")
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
    set_fields = {
        "volume": bool(mount.volume),
        "volume_id": mount.volume_id is not None,
        "ref": mount.ref != "main",
        "source": mount.source is not None,
        "size_limit": mount.size_limit is not None,
    }
    if fields := [name for name, set_ in set_fields.items() if set_]:
        raise VolumeMountError(
            f"image volume at {mount.path!r} takes no {', '.join(fields)}"
        )
    # The guest's kernel command line carries the path.
    if len(mount.path) > MAX_IMAGE_VOLUME_PATH_BYTES or not re.fullmatch(
        r"(/[A-Za-z0-9_][A-Za-z0-9._-]*)+", mount.path
    ):
        raise VolumeMountError(
            f"image volume path {mount.path!r} must be at most "
            f"{MAX_IMAGE_VOLUME_PATH_BYTES} bytes of [A-Za-z0-9._-/]"
        )
    _unreserved(mount.path)
    # The agent and the hosts file live under /run, which boot leaves in place.
    if mount.path == "/run" or mount.path.startswith("/run/"):
        raise VolumeMountError(f"image volume at {mount.path!r} is under /run")


def _positive(quantity: str) -> bool:
    return any(digit in "123456789" for digit in quantity)


def vibefs_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "vibefs"]


def empty_dir_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "empty_dir"]


def memory_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "memory"]


def image_mounts(mounts: Iterable[VolumeMount] | None) -> list[VolumeMount]:
    return [mount for mount in mounts or () if mount.type == "image"]


def _volume_mounts(mounts: list[VolumeMount]) -> list[VolumeMount]:
    if len(image_mounts(mounts)) > MAX_IMAGE_VOLUMES:
        raise VolumeMountError(f"a VM mounts at most {MAX_IMAGE_VOLUMES} images")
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
    if child.type == "memory" and parent.type in ("vibefs", "empty_dir"):
        raise VolumeMountError(
            f"memory volume {child.path!r} can't be under the {parent.type} mount "
            f"{parent.path!r}: a restart of the vibeFS daemon would unmount it"
        )
    if child.type != "image":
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


def parents_first(mounts: Sequence[VolumeMount]) -> list[VolumeMount]:
    return sorted(
        mounts,
        key=lambda mount: sum(_nested(mount.path, other.path) for other in mounts),
    )


def _unambiguous_sources(mounts: Sequence[VolumeMount]) -> None:
    """A VM's gateway routes its requests by volume and ref only, so every mount of one
    volume ref in a VM must name the same source, or none."""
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

    ready: bool = Field(description="The readiness probe passed once.")
    healthy: bool = Field(
        description="The latest probe verdict under its failure threshold."
    )
    exit_code: Annotated[int | None, LegacyName("exitCode")] = Field(
        default=None,
        description="Set once a sidecar's service exits; -1 when the sidecar VM "
        "was lost. The sandbox VM runs no service.",
        exclude_if=lambda value: value is None,
    )
    error: str | None = Field(
        default=None,
        description="Why the VM became ready without a guarantee, such as other VMs "
        "that can't yet reach its ports at localhost, or why a lost sidecar VM "
        "stopped, such as running out of memory.",
        exclude_if=lambda value: value is None,
    )


class SidecarStatus(WireModel):
    """A sidecar's stored spec; `/ready` reports its live state."""

    image: str
    # Stored specs omit unset optional fields.
    entrypoint: list[str] | None = None
    command: list[str] | None = None
    ports: list[int]
    resources: SandboxResources
    readiness_probe: Annotated[ReadinessProbe | None, LegacyName("readinessProbe")] = (
        None
    )
    docker: bool = False
    cgroup_delegation: bool = False
    secrets: list[SecretBinding] = Field(default_factory=list)
    volumes: list[VolumeMount] = Field(default_factory=list)


class SandboxReadiness(BaseModel):
    """Live probe and service state; nothing is known before the sandbox runs."""

    ready: bool = Field(description="The sandbox and every sidecar are ready.")
    health: MemberState
    sidecars: dict[str, MemberState] = Field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class VmMemoryCharge:
    """Host memory each VM costs beyond its request.

    The node-agent's default too; each node publishes the charge it admits with in its
    capacity snapshots, and API placement charges that node the same.
    """

    # Restored idle guests keep ~22 MiB private (THP rounding included); workload
    # memory, page cache included, counts against the workload's limit in the guest.
    guest_base_mib: int
    # Firecracker's private memory outside guest RAM, slot kernel memory and page
    # tables: p99 81 MiB per VM under the chaos mix.
    vmm_mib: int
    # x86 guests spend 64 bytes of struct page per 4 KiB page of hotplugged RAM.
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
    # A blocked name also blocks its subdomains.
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
# Seconds without guest activity before the sandbox pauses; 0 never.
type PauseAfterIdleSeconds = Annotated[
    int, Field(ge=0, le=MAX_TTL_SECONDS, strict=True)
]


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
    """Registry secrets authenticate Docker pulls, so they need a Docker VM."""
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

    The VM runs ``entrypoint``, else the image ENTRYPOINT, followed by
    ``command``, else by the image CMD unless ``entrypoint`` is set, as the
    image USER; this matches ``docker run --entrypoint`` and a Kubernetes
    ``command`` without ``args``. Secrets apply to this sidecar only. A sidecar
    that sets neither ``block_network`` nor an ``outbound_*`` list inherits the
    sandbox's network policy; other unset fields use server defaults.
    """

    image: str = Field(min_length=1, max_length=512)
    # An empty entrypoint clears the image's.
    entrypoint: list[str] | None = Field(default=None, max_length=256)
    command: list[str] | None = Field(default=None, min_length=1)
    env: SidecarEnvironment = Field(default_factory=dict)
    ports: list[Port] = Field(default_factory=list, max_length=64)
    resources: SandboxResources | None = None
    readiness_probe: ReadinessProbe | None = None
    docker: bool = Field(default=False, strict=True, exclude_if=lambda value: not value)
    kvm: bool = Field(default=False, strict=True, exclude_if=lambda value: not value)
    # Commands get a writable cgroup namespace and keep CAP_SYS_ADMIN.
    cgroup_delegation: bool = Field(
        default=False, strict=True, exclude_if=lambda value: not value
    )
    # False drops the platform's /opt/tools from a VM that mounts no images.
    platform_tools: bool = Field(
        default=True, strict=True, exclude_if=lambda value: value
    )
    secrets: SecretBindings = Field(default_factory=list)
    volumes: VolumeMounts | None = None
    aliases: HostAliases | None = None
    exits: bool = Field(
        default=False,
        strict=True,
        exclude_if=lambda value: not value,
        description="Runs once to completion. A non-zero exit fails the create; "
        "resumes, forks and copies don't run it again.",
    )
    after: After = Field(default_factory=dict, exclude_if=lambda value: not value)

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


MAX_SETUP_FILES = 4096
MAX_SETUP_FILE_BYTES = 8 * 1024 * 1024
MAX_SETUP_TIMEOUT_SECONDS = 3600


class SetupFile(WireModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, ser_json_bytes="base64", val_json_bytes="base64"
    )

    path: str = Field(min_length=2, max_length=4096, pattern=r"^/")
    # Base64 on the wire, standard or URL-safe.
    content: Annotated[bytes, WithJsonSchema({"type": "string", "format": "byte"})]
    mode: int = Field(default=0o644, ge=0, le=0o7777)


class SandboxSetup(WireModel):
    """A deterministic setup that runs once per key, then restores from its snapshot.

    The key covers the resolved image, resources, Docker/KVM, `script`, `env` and
    the files; the setup runs as the image USER. The network policy, env, secrets,
    user, metadata and TTL of each create always come from that create, never from
    the snapshot.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    script: str = Field(min_length=1, max_length=MAX_COMMAND_BYTES)
    files: list[SetupFile] = Field(default_factory=list, max_length=MAX_SETUP_FILES)
    env: SandboxEnvironment = Field(default_factory=dict)
    timeout_seconds: int = Field(default=900, ge=1, le=MAX_SETUP_TIMEOUT_SECONDS)

    @model_validator(mode="after")
    def validate_files(self) -> Self:
        size = sum(len(file.content) for file in self.files)
        if size > MAX_SETUP_FILE_BYTES:
            raise ValueError(
                f"setup files total {size} bytes; the limit is {MAX_SETUP_FILE_BYTES}"
            )
        paths = [posixpath.normpath(file.path) for file in self.files]
        if len(set(paths)) != len(paths):
            raise ValueError("setup file paths must be unique")
        return self


class SetupState(StrEnum):
    RUNNING = "running"
    SEEDED = "seeded"
    RESTORED = "restored"
    FAILED = "failed"


class SandboxSetupStatus(WireModel):
    key: str
    state: SetupState
    error: str | None = None


class CreateSandboxRequest(_NetworkPolicyRequest):
    image: str | None = Field(default=None, min_length=1, max_length=512)
    resources: SandboxResources | None = None
    docker: bool = Field(default=False, strict=True)
    kvm: bool = Field(default=False, strict=True)
    env: SandboxEnvironment = Field(default_factory=dict)
    metadata: SandboxMetadata = Field(default_factory=dict)
    sidecars: dict[SidecarName, Sidecar] = Field(
        default_factory=dict, max_length=MAX_SIDECARS
    )
    readiness_probe: ReadinessProbe | None = None
    after: After = Field(default_factory=dict, exclude_if=lambda value: not value)
    # Commands may mount FUSE filesystems through the guest agent.
    fuse: bool = Field(default=False, strict=True)
    # Commands get a writable cgroup namespace and keep CAP_SYS_ADMIN.
    cgroup_delegation: bool = Field(
        default=False, strict=True, exclude_if=lambda value: not value
    )
    # False drops the platform's /opt/tools from a VM that mounts no images.
    platform_tools: bool = Field(
        default=True, strict=True, exclude_if=lambda value: value
    )
    secrets: SecretBindings = Field(default_factory=list)
    ttl_seconds: TtlSeconds | None = None
    pause_after_idle_s: PauseAfterIdleSeconds | None = None
    volumes: VolumeMounts | None = None
    setup: SandboxSetup | None = None
    user: SandboxUser | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    aliases: HostAliases | None = None
    host_aliases: list[HostAlias] | None = None
    network_groups: NetworkGroups | None = None
    network_prefixes: NetworkPrefixes | None = None

    @model_validator(mode="after")
    def validate_names(self) -> Self:
        """Every VM's hosts file maps each sidecar name and alias to one VM."""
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
        vibefs = vibefs_mounts(self.volumes) + empty_dir_mounts(self.volumes)
        if self.setup is not None and (
            self.sidecars or vibefs or self.fuse or self.network_groups
        ):
            raise ValueError(
                "setup supports no sidecars, volumes, fuse or network_groups"
            )
        if self.setup is not None and any(map(inline_value, self.secrets)):
            raise SecretBindingError("setup supports no inline secret values")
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
        """A sandbox keeps one value per volume ref and field, for every VM."""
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
    # Every child joins the groups; only a single child takes prefixes.
    network_groups: NetworkGroups | None = None
    network_prefixes: NetworkPrefixes | None = None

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
    resources: SandboxResources | None = None
    docker: bool | None = Field(default=None, strict=True)
    kvm: bool | None = Field(default=None, strict=True)
    volumes: VolumeMounts | None = None
    # False drops the platform's /opt/tools from a VM that mounts no images.
    platform_tools: bool = Field(
        default=True, strict=True, exclude_if=lambda value: value
    )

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

    snapshot_id: str = Field(min_length=1, max_length=128, pattern=_SNAPSHOT_ID.pattern)
    # Fresh inline source values for the snapshot's mounts; others keep its own.
    volume_credentials: list[UpdateVolumeCredentialsRequest] = Field(
        default_factory=list, max_length=MAX_VOLUME_MOUNTS
    )
    # False boots new VMs from the snapshot's files, without its memory or processes;
    # unset restores memory if the snapshot has it (a "full" one, not a "disk" one).
    restore_memory: bool | None = Field(default=None, strict=True)
    # Only for copies without memory; unset fields and the disk keep the snapshot's.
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


# The body's fields select the source: `snapshot_id` or an image.
CreateSandboxBatchRequest = CreateImageBatchRequest | CreateSnapshotBatchRequest


class SnapshotSandboxRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # "disk" saves the files alone while the sandbox keeps running.
    kind: Literal["disk"] = "disk"
    # Merged over the sandbox's metadata on the checkpoint.
    metadata: SandboxMetadata = Field(default_factory=dict)
    ttl_seconds: CheckpointTtlSeconds | None = None


class PauseSandboxRequest(WireModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ttl_seconds: CheckpointTtlSeconds | None = None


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
    groups: list[str] = Field(
        description="Unique, sorted by name.", json_schema_extra={"uniqueItems": True}
    )
    # Stable for the sandbox's life, across pauses and moves.
    address: str
    prefixes: list[str] = Field(default_factory=list)
    # The guest's MTU on routes into the group; set once the group is placed.
    mtu: int | None = None
    error: str | None = Field(
        default=None, description="Members whose hosts don't route to this sandbox yet."
    )


class SandboxStatus(WireModel):
    sandbox_id: Annotated[str, LegacyName("sandboxId")]
    endpoint_url: Annotated[str | None, LegacyName("endpointURL")] = None
    metadata: SandboxMetadata = Field(default_factory=dict)
    phase: SandboxPhase
    node: str | None
    created_at: Annotated[str | None, LegacyName("createdAt")] = None
    image: str | None = None
    resources: SandboxResources
    docker: bool = False
    kvm: bool = False
    secrets: list[SecretBinding] = Field(default_factory=list)
    readiness_probe: Annotated[ReadinessProbe | None, LegacyName("readinessProbe")] = (
        None
    )
    fuse: bool = False
    cgroup_delegation: bool = False
    sidecars: dict[str, SidecarStatus] = Field(default_factory=dict)
    slot: int | None = None
    snapshot_id: Annotated[str | None, LegacyName("snapshotId")] = None
    conditions: list[SandboxCondition] = Field(default_factory=list)
    expires_at: str | None = None
    # Set until the sandbox first runs and its `expires_at` clock starts.
    pending_ttl_seconds: int | None = None
    # Why an unassigned Pending sandbox has not started, such as no node with room.
    pending_reason: str | None = None
    deleted_at: str | None = None
    created_by: str | None = None
    origin: str | None = None
    pause_after_idle_s: int | None = None
    volumes: list[VolumeMount] = Field(default_factory=list)
    setup: SandboxSetupStatus | None = None
    user: str | None = None
    network: SandboxNetwork | None = None


# Seconds until vibeFS deletes the ref, even while it is mounted.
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
    # The `cursor` of the next page; `None` on the last page.
    next_cursor: str | None = None
    # Volumes matching the filter, across pages; `None` with a label filter.
    total: int | None = None
    # Known sizes of matching volumes, summed; `None` with a label filter.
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


class PrincipalQuota(BaseModel):
    principal: str
    quota: QuotaLimits
    # False when `quota` is the configured default.
    custom: bool
    updated_by: str | None = None
    updated_at: str | None = None
    # Over `quota.window_seconds`, in whole hours; `None` without ClickHouse.
    usage: QuotaUsage | None = None


# `utilization` is a principal's highest share of any limit; usage columns sort by
# usage, `edited` by when the principal's own quota was last set.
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
    # Unix seconds of the hour's start.
    at: int
    # Reserved during this hour.
    hourly: QuotaUsage
    # Reserved over the quota's window ending with this hour.
    window: QuotaUsage


class PrincipalUsageHistory(BaseModel):
    principal: str
    quota: QuotaLimits
    points: list[QuotaUsagePoint]


class PrincipalQuotaListResponse(BaseModel):
    default: QuotaLimits
    quotas: list[PrincipalQuota]
    # Creates over quota are refused; otherwise only counted and logged.
    enforced: bool = False


class _Cursor(WireModel):
    direction: SortDirection
    sandbox_id: Annotated[str, LegacyName("sandboxId")] = Field(
        min_length=1, max_length=128
    )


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
    sandboxes: list[SandboxStatus] = Field(default_factory=list)
    next_cursor: Annotated[SandboxListCursor | None, LegacyName("nextCursor")] = None


class DeleteSandboxBatchRequest(WireModel):
    model_config = ConfigDict(extra="forbid")

    # User labels: an open map by design.
    metadata: SandboxMetadataSelector


class DeleteSandboxBatchResponse(BaseModel):
    count: int = Field(description="Number of newly accepted sandbox deletions.")
    complete: bool = Field(
        description="False when the deadline left matching sandboxes; the "
        "reconciler accepts their deletion without another request."
    )


class SandboxOverviewNodeResponse(WireModel):
    node_id: Annotated[str, LegacyName("nodeId")]
    sandbox_count: Annotated[int, LegacyName("sandboxCount")]
    cpu_millis: Annotated[int, LegacyName("cpuMillis")]
    memory_mib: Annotated[int, LegacyName("memoryMiB")]


class SandboxOverviewPendingStarts(BaseModel):
    threshold_seconds: int
    count: int
    clusters: dict[str, int]
    oldest_seconds: float | None = None


class SandboxOverviewResponse(WireModel):
    phase_counts: Annotated[dict[SandboxPhase, int], LegacyName("phaseCounts")]
    checkpoint_count: Annotated[int, LegacyName("checkpointCount")]
    cpu_millis: Annotated[int, LegacyName("cpuMillis")]
    memory_mib: Annotated[int, LegacyName("memoryMiB")]
    nodes: list[SandboxOverviewNodeResponse]
    pending_starts: SandboxOverviewPendingStarts | None = None


# Seconds from creation to the first READY of the sandboxes created in the span
# whose first start was in the tier.
class SandboxStatsTti(BaseModel):
    p50_seconds: float
    p95_seconds: float
    p99_seconds: float
    count: int


# cold: the node built the image's factory for the first start; None without any.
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
    # Of sandboxes created in the window, like the top lists.
    failed: int


class SandboxStatsResponse(SandboxStatsTotals):
    bucket_seconds: int
    # Complete buckets only; the totals also count the current one.
    buckets: list[SandboxStatsBucket]
    # The equally long window just before.
    previous: SandboxStatsTotals
    failures: list[SandboxStatsCount]
    images: list[SandboxStatsCount]
    principals: list[SandboxStatsCount]
    created_via: list[SandboxStatsCount]


# Sandbox events per second in [since, until), Unix seconds. Each row is
# [t, kind, origin, cluster, cause, n]; its middle four index `kinds`, `origins`,
# `clusters` and `causes`. Cluster "" is not placed yet.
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


class NodeCapacityResponse(WireModel):
    node_id: Annotated[str, LegacyName("nodeId")]
    cluster_id: Annotated[str, LegacyName("clusterId")]
    node_session_id: Annotated[str, LegacyName("nodeSessionId")]
    available_cpu_millis: Annotated[int, LegacyName("availableCpuMillis")]
    available_memory_mib: Annotated[int, LegacyName("availableMemoryMiB")]
    available_disk_mib: Annotated[int, LegacyName("availableDiskMiB")]
    available_slots: Annotated[int, LegacyName("availableSlots")]
    starts_in_flight: Annotated[int, LegacyName("startsInFlight")]
    starts_queued: Annotated[int, LegacyName("startsQueued")]
    draining: bool
    cordoned: bool = False


class NodeCapacityListResponse(BaseModel):
    nodes: list[NodeCapacityResponse]


class SandboxExecCommand(WireModel):
    model_config = ConfigDict(extra="forbid")

    cmd: str
    timeout_ms: Annotated[int | None, LegacyName("timeoutMs")] = Field(
        default=None, gt=0, le=MAX_EXEC_SEQUENCE_TIMEOUT_MS
    )
    cwd: str | None = None
    env: dict[str, str] = Field(default_factory=dict)
    # Runs as this user instead of the image USER, as `docker exec --user`.
    user: str | None = Field(
        default=None, min_length=1, exclude_if=lambda value: value is None
    )


class ExecResult(WireModel):
    stdout: str = ""
    stderr: str = ""
    exit_code: Annotated[int, LegacyName("exitCode")] = 0
    stdout_lost_bytes: Annotated[int, LegacyName("stdoutLostBytes")] = 0
    stderr_lost_bytes: Annotated[int, LegacyName("stderrLostBytes")] = 0
    oom_killed: Annotated[bool, LegacyName("oomKilled")] = Field(
        default=False,
        description="The kernel's OOM killer killed the command's own process. "
        "A kill of a process that the command started might not be reported.",
    )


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
    ok: Literal[True] = True
    bytes: int
    user: str | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description="The user the file was written as; absent when it was written "
        "as the image USER.",
    )


class FileContent(BaseModel):
    """A byte range of a file, as text."""

    path: str
    encoding: Literal["utf-8", "base64"] = Field(
        description="`base64` if the content is not valid UTF-8."
    )
    content: str
    offset: int
    next_offset: int = Field(description="Use as `offset` to read more.")
    eof: bool = Field(description="`content` includes the end of the file.")
    size_bytes: int | None
