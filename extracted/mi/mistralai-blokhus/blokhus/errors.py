from typing import Annotated, Literal

from blokhus_common.errors import (
    ApiError as ApiError,
    PauseCommittedThenResumed as PauseCommittedThenResumed,
    SandboxNotFound as SandboxNotFound,
    SidecarStartFailed as SidecarStartFailed,
)
from blokhus_common.models import GuestErrorReason
from blokhus_common.wire import LegacyName, WireModel
from pydantic import ConfigDict, Field, JsonValue, TypeAdapter, ValidationError

# Statuses after which the same request may be observed or reattached again.
TRANSIENT_STATUSES = frozenset({408, 429, 502, 503, 504})


class ExecTimeout(WireModel):
    model_config = ConfigDict(frozen=True)
    code: Literal["exec_timeout"] = "exec_timeout"
    cmd: str = ""
    timeout_ms: Annotated[int, LegacyName("timeoutMs")] = 0
    stdout: str = ""
    stderr: str = ""


class OutputLost(WireModel):
    model_config = ConfigDict(frozen=True)
    code: Literal["output_lost"] = "output_lost"
    cmd: str = ""
    exit_code: int = 0
    lost_bytes: dict[str, int] = Field(default_factory=dict)
    stdout: str = ""
    stderr: str = ""


# A command's own failure: it ran too long, or its output was lost.
CommandFailure = ExecTimeout | OutputLost

SandboxErrorDetail = Annotated[
    SandboxNotFound
    | CommandFailure
    | SidecarStartFailed
    | PauseCommittedThenResumed
    | ApiError,
    Field(discriminator="code"),
]

_DETAIL_ADAPTER: TypeAdapter[SandboxErrorDetail] = TypeAdapter(SandboxErrorDetail)


def detail_from_payload(payload: JsonValue, *, status: int) -> SandboxErrorDetail:
    """Parse an API error body; proxies and gateways can answer with anything."""
    try:
        return _DETAIL_ADAPTER.validate_python(payload)
    except ValidationError:
        match payload:
            case {"message": str(message)} if message:
                return ApiError(status=status, message=message)
        return ApiError(status=status, message=str(payload))


class SandboxSDKError(Exception):
    def __init__(
        self,
        detail: SandboxErrorDetail,
        *,
        command_id: str | None = None,
        terminal_code: str | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.command_id = command_id
        self.terminal_code = terminal_code

    def __str__(self) -> str:
        return f"[{self.detail.code}] {self.detail}"

    @property
    def transient(self) -> bool:
        match self.detail:
            # The transport already resent it; see RUNTIME_UNAVAILABLE_RETRIES.
            case ApiError(reason="checkpoint_runtime_unavailable"):
                return False
            case ApiError(status=status):
                return status in TRANSIENT_STATUSES
        return False


class TerminalConnectionError(SandboxSDKError):
    """The existing shell may be reattached; never replay input."""


class TerminalExitedError(SandboxSDKError):
    """The shell no longer exists, with its environment and working directory.
    A new terminal starts a fresh shell."""


class DownloadInterruptedError(SandboxSDKError):
    """The download stream was cut after it started; request the file again."""


class ListenerLostError(SandboxSDKError):
    pass


class UploadNotReplayableError(SandboxSDKError):
    """A retryable upload failure after more than 16 MiB of a one-shot source was
    sent. The source is consumed, so the upload can't be resent: never transient."""

    @property
    def transient(self) -> bool:
        return False


def api_error(
    status: int,
    message: str,
    *,
    reason: GuestErrorReason | None = None,
    command_id: str | None = None,
) -> SandboxSDKError:
    return SandboxSDKError(
        ApiError(status=status, message=message, reason=reason), command_id=command_id
    )
