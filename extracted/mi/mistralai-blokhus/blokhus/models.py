import os
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from blokhus_common.models import (
    CheckpointExport as CheckpointExport,
    CheckpointExportFormat as CheckpointExportFormat,
    CheckpointExportRequest as CheckpointExportRequest,
    CheckpointExportState as CheckpointExportState,
    CheckpointListResponse as CheckpointListResponse,
    CheckpointStatus as CheckpointStatus,
    CreateSandboxBatchItemResponse as CreateSandboxBatchItemResponse,
    CreateSandboxBatchResponse as CreateSandboxBatchResponse,
    CreateSandboxResponse as CreateSandboxResponse,
    ExecResult as ExecResult,
    MemberState as MemberState,
    ProcessInfo as ProcessInfo,
    ProcessList as ProcessList,
    ReadinessProbe as ReadinessProbe,
    SandboxCondition as SandboxCondition,
    SandboxListCursor as SandboxListCursor,
    SandboxListResponse as SandboxListResponse,
    SandboxMetadata as SandboxMetadata,
    SandboxPhase as SandboxPhase,
    SandboxReadiness as SandboxReadiness,
    SandboxResources as SandboxResources,
    SandboxSort as SandboxSort,
    SandboxStatus as SandboxStatus,
    SidecarStatus as SidecarStatus,
    SortDirection as SortDirection,
)
from blokhus_common.resources import (
    HostCpuUsage as HostCpuUsage,
    ResourceAggregate as ResourceAggregate,
    ResourceOom as ResourceOom,
    ResourcePage as ResourcePage,
    ResourcePoint as ResourcePoint,
    ResourceRange as ResourceRange,
)
from blokhus_common.secrets import SecretBinding as SecretBinding
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import errors

try:
    from blokhus_internal import defaults
except ModuleNotFoundError as error:
    if error.name != "blokhus_internal":
        raise
    INTERNAL = False
else:
    INTERNAL = True

_MISTRAL_API_HOST = "api.mistral.ai"
_PUBLIC_API_URL = f"https://{_MISTRAL_API_HOST}/v1/blokhus"


def _regional_routing() -> bool:
    value = os.environ.get("BLOKHUS_REGIONAL_ROUTING")
    if value is None:
        return INTERNAL and defaults.regional_gateway_resolves()
    return value == "1"


def _default_api_url() -> str:
    return defaults.api_url(_regional_routing()) if INTERNAL else _PUBLIC_API_URL


class ClientConfig(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    base_url: str = Field(default_factory=_default_api_url)
    # For callers behind a proxy that cannot resolve the advertised endpoint_url.
    endpoints_via_base_url: bool = Field(
        default_factory=lambda: os.environ.get("BLOKHUS_ENDPOINTS_VIA_API_URL") == "1"
    )
    api_key: str | None = Field(default=None, repr=False)
    placement_node: str | None = None
    poll_interval_s: float = 0.01
    create_timeout_s: float = 900.0
    request_timeout_s: float = 30.0
    connect_timeout_s: float = Field(
        default_factory=lambda data: min(data["request_timeout_s"], 10.0), gt=0
    )
    stream_read_timeout_s: float | None = None
    rollout_wait_timeout_s: float = 94_200.0
    # Command and terminal reattach waits a full-jitter delay below a bound that
    # doubles from initial to max after each failure.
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
    # Output a command stream or terminal keeps for its caller; None keeps all of it.
    # Past the limit the SDK keeps reading; output_truncation picks what stays: the
    # start, the end, or both ("middle", which drops the middle).
    output_limit_bytes: int | None = 32 * 1024 * 1024
    output_truncation: Literal["start", "middle", "end"] = "middle"

    def _mistral_env(self, name: str) -> str | None:
        url = urlsplit(self.base_url)
        mistral = url.scheme == "https" and url.hostname == _MISTRAL_API_HOST
        if "api_key" in self.model_fields_set or (INTERNAL and not mistral):
            return None
        return os.environ.get(name) or None

    @model_validator(mode="after")
    def _default_api_key(self) -> Self:
        if "api_key" not in self.model_fields_set:
            self.__dict__["api_key"] = (
                None
                if self._mistral_env("MISTRAL_SA_TOKEN_PATH")
                else self._mistral_env("MISTRAL_API_KEY")
            )
        return self

    def _authorization(self) -> str | None:
        """Reads the service account token on every call: the kubelet rotates it."""
        path = self._mistral_env("MISTRAL_SA_TOKEN_PATH")
        if path is None:
            return f"Bearer {self.api_key}" if self.api_key else None
        try:
            token = Path(path).read_text().strip()
        except OSError as error:
            raise errors.api_error(
                0,
                "Can't read the service account token at "
                f"MISTRAL_SA_TOKEN_PATH={path}: {error.strerror}",
            ) from error
        if not token:
            raise errors.api_error(
                0, f"The service account token at MISTRAL_SA_TOKEN_PATH={path} is empty"
            )
        return f"Bearer {token}"

    @property
    def read_timeout_s(self) -> float:
        return self.stream_read_timeout_s or self.request_timeout_s

    @property
    def node_recovery_timeout_s(self) -> float:
        return self.request_timeout_s + self.rollout_wait_timeout_s

    @property
    def lifecycle_timeout_s(self) -> float:
        return self.create_timeout_s + self.node_recovery_timeout_s
