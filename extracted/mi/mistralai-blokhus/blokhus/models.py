from collections.abc import Awaitable, Callable, Mapping
from typing import Annotated, Literal

from blokhus_common.audit import (
    AuditEvent as AuditEvent,
    AuditKind as AuditKind,
    AuditPage as AuditPage,
)
from blokhus_common.commands import COMMAND_HEARTBEAT_SECONDS
from blokhus_common.logs import (
    CommandUsage as CommandUsage,
    LogPage as LogPage,
    LogProcess as LogProcess,
    LogProcessPage as LogProcessPage,
    LogRecord as LogRecord,
)
from blokhus_common.models import (
    Caller as Caller,
    CheckpointExport as CheckpointExport,
    CheckpointExportFormat as CheckpointExportFormat,
    CheckpointExportRequest as CheckpointExportRequest,
    CheckpointExportState as CheckpointExportState,
    CheckpointListResponse as CheckpointListResponse,
    CheckpointStatus as CheckpointStatus,
    CheckpointTag as CheckpointTag,
    CheckpointTagListResponse as CheckpointTagListResponse,
    CreateSandboxBatchItemResponse as CreateSandboxBatchItemResponse,
    CreateSandboxBatchResponse as CreateSandboxBatchResponse,
    CreateSandboxResponse as CreateSandboxResponse,
    ExecResult as ExecResult,
    MemberState as MemberState,
    ProcessInfo as ProcessInfo,
    ProcessList as ProcessList,
    ReadinessProbe as ReadinessProbe,
    SandboxCondition as SandboxCondition,
    SandboxEvent as SandboxEvent,
    SandboxEventCategory as SandboxEventCategory,
    SandboxEventPage as SandboxEventPage,
    SandboxListCursor as SandboxListCursor,
    SandboxListResponse as SandboxListResponse,
    SandboxMetadata as SandboxMetadata,
    SandboxPhase as SandboxPhase,
    SandboxReadiness as SandboxReadiness,
    SandboxResources as SandboxResources,
    SandboxSort as SandboxSort,
    SandboxStatus as SandboxStatus,
    SetCheckpointTagRequest as SetCheckpointTagRequest,
    SidecarStatus as SidecarStatus,
    SortDirection as SortDirection,
)
from blokhus_common.resources import (
    HostCpuUsage as HostCpuUsage,
    ResourceAggregate as ResourceAggregate,
    ResourceDisk as ResourceDisk,
    ResourceOom as ResourceOom,
    ResourcePage as ResourcePage,
    ResourcePoint as ResourcePoint,
    ResourceRange as ResourceRange,
)
from blokhus_common.secrets import SecretBinding as SecretBinding
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from . import _auth
from ._version import __version__


class FileTokenSource(BaseModel):
    """The token in `path`, reread at each request, as a kubelet rotates it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["file"] = "file"
    path: str


class ExchangeTokenSource(BaseModel):
    """An RFC 8693 token exchange at `token_endpoint`: the subject token, read
    from `subject_token_file` at each exchange or given as `subject_token`, for a
    token whose audience is `audience`, else the request's origin."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["exchange"] = "exchange"
    token_endpoint: str
    subject_token_type: str
    subject_token_file: str | None = None
    subject_token: str | None = Field(default=None, repr=False)
    audience: str | None = None


class CommandTokenSource(BaseModel):
    """A credential helper: `command` runs with the request's origin in
    `BLOKHUS_TOKEN_AUDIENCE` and prints an OAuth token response (`access_token`,
    `expires_in`, optionally `token_type: "Bearer"`) on stdout. The engine runs it
    on its own threads at a token's acquisition and renewal only, with the
    environment of the client's creation, in its own process group without a
    terminal (stdin is /dev/null, Ctrl-C does not reach it), and kills the whole
    group after `timeout_s`. Its first line of stderr may appear in errors."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["command"] = "command"
    command: list[str]
    timeout_s: float = Field(default=10.0, gt=0)


TokenSource = Annotated[
    FileTokenSource | ExchangeTokenSource | CommandTokenSource,
    Field(discriminator="type"),
]


class TokenDiscovery(BaseModel):
    """Where a 401 gets a token: after a challenge whose protected-resource
    metadata names the request's origin and lists `authorization_server`, from
    `source`; the request is resent once with it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    authorization_server: str
    source: TokenSource


class ClientConfig(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    base_url: str = Field(default_factory=_auth.default_api_url)
    api_key: str | None = Field(
        default_factory=lambda data: _auth.default_api_key(data["base_url"]), repr=False
    )
    placement_node: str | None = None
    token_source: TokenSource | None = None
    token_discovery: TokenDiscovery | None = None
    required_subject: str | None = None
    headers_provider: (
        Callable[[], Mapping[str, str] | Awaitable[Mapping[str, str]]] | None
    ) = Field(default=None, exclude=True, repr=False)
    poll_interval_s: float = 0.01
    create_timeout_s: float = 900.0
    request_timeout_s: float = 30.0
    connect_timeout_s: float = Field(
        default_factory=lambda data: min(data["request_timeout_s"], 10.0), gt=0
    )
    stream_read_timeout_s: float | None = None
    stream_keepalive_s: float = Field(default=COMMAND_HEARTBEAT_SECONDS, gt=0)
    start_answer_timeout_s: float = Field(default=20.0, gt=0)
    rollout_wait_timeout_s: float = 94_200.0
    unreachable_timeout_s: float = Field(default=300.0, gt=0)
    reattach_backoff_initial_s: float = 0.1
    reattach_backoff_max_s: float = 2.0
    tunnel_reconnect_refusal_s: float = 60.0
    tunnel_mux_max_sandboxes: int = 8
    tunnel_mux_load_fraction: float = 0.75
    tunnel_listener_slots: int = 3
    tunnel_mux_idle_close_s: float = 30.0
    tunnel_max_stream_window_bytes: int = 16 * 1024 * 1024
    tunnel_mux_window_budget_bytes: int = 64 * 1024 * 1024
    tunnel_resume: bool = True
    tunnel_resume_timeout_s: float = 120.0
    tunnel_settle_grace_s: float = 2.0
    tunnel_reattach_per_s: float = 200.0
    tunnel_resend_window_factor: float = 2.0
    tunnel_mux_queued_bytes: int = 64 * 1024 * 1024
    output_limit_bytes: int | None = 32 * 1024 * 1024
    output_truncation: Literal["start", "middle", "end"] = "middle"

    def engine_settings(self) -> dict[str, JsonValue]:
        """This config as the engine reads it, with the routing this package
        resolves. Without an API key the engine reads the Mistral token variables
        itself; an explicit `api_key=None` reaches it as null, which reads none."""
        keyed = self.api_key is not None or "api_key" in self.model_fields_set
        return {
            **self.model_dump(mode="json", exclude=None if keyed else {"api_key"}),
            "sdk_version": __version__,
            "regional_routing": _auth.regional_routing(),
        }

    @property
    def read_timeout_s(self) -> float:
        return self.stream_read_timeout_s or self.request_timeout_s

    @property
    def node_recovery_timeout_s(self) -> float:
        return self.request_timeout_s + self.rollout_wait_timeout_s

    @property
    def lifecycle_timeout_s(self) -> float:
        return self.create_timeout_s + self.node_recovery_timeout_s
