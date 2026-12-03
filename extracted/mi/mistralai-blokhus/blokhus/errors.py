from types import MappingProxyType
from typing import Annotated, Literal

from blokhus_common.errors import (
    ApiError as ApiError,
    PauseCommittedThenResumed as PauseCommittedThenResumed,
    SandboxNotFound as SandboxNotFound,
    SidecarStartFailed as SidecarStartFailed,
)
from blokhus_common.models import FailureCause, GuestErrorReason
from blokhus_common.wire import WireModel
from pydantic import ConfigDict, Field, JsonValue, TypeAdapter, ValidationError

TRANSIENT_STATUSES = frozenset({408, 429, 502, 503, 504})


class ExecTimeout(WireModel):
    legacy_names = MappingProxyType({"timeout_ms": "timeoutMs"})

    model_config = ConfigDict(frozen=True)
    code: Literal["exec_timeout"] = "exec_timeout"
    cmd: str = ""
    timeout_ms: int = 0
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


class SandboxLostError(SandboxSDKError):
    """Blokhus lost the sandbox and its state: a platform fault, not the caller's.
    Recreate the sandbox, or restore it from `restore_checkpoint_id` when set."""

    def __init__(self, detail: ApiError, *, command_id: str | None = None) -> None:
        super().__init__(detail, command_id=command_id)
        self._lost = detail

    @property
    def transient(self) -> bool:
        return False

    @property
    def cause(self) -> FailureCause | None:
        return self._lost.cause

    @property
    def lost_reason(self) -> str | None:
        """Why the sandbox was lost, such as `host_rebooted`. Newer APIs may send
        values this SDK doesn't know."""
        return self._lost.lost_reason

    @property
    def restore_checkpoint_id(self) -> str | None:
        return self._lost.restore_checkpoint_id


class UploadNotReplayableError(SandboxSDKError):
    """A retryable upload failure after more than 16 MiB of a one-shot source was
    sent. The source is consumed, so the upload can't be resent: never transient."""

    @property
    def transient(self) -> bool:
        return False


class TransportError(ConnectionError):
    """The connection to the API or a sandbox failed, broke before a complete
    answer, or answered something that is not HTTP."""


class TransportTimeoutError(TimeoutError):
    """A connection or an answer outlived its timeout. An operation's own budget,
    such as a readiness wait, raises the builtin `TimeoutError`."""


TokenRefusalReason = Literal["token_file", "exchange", "subject", "command"]


class TokenRefusedError(Exception):
    """A request a fenced client (`ClientConfig.required_subject`) did not send:
    it holds no valid token of the subject for the request's origin. Nothing
    reached the API, so a refused create allocated nothing."""

    def __init__(self, message: str, reason: TokenRefusalReason) -> None:
        super().__init__(message)
        self.reason = reason


def error_from_detail(detail: SandboxErrorDetail) -> SandboxSDKError:
    match detail:
        case ApiError(cause="platform", lost_reason=str()):
            return SandboxLostError(detail)
    return SandboxSDKError(detail)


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
