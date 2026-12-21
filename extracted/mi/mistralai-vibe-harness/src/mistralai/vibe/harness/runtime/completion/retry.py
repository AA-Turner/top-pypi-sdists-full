"""Retry configuration and stream-open exhaustion errors."""

import json
from enum import StrEnum
from typing import Annotated, Final, Self

from pydantic import Field, JsonValue, model_validator

from ...session_values import EXPERIMENTAL
from ..model import RuntimeModel
from .models import CompletionError, CompletionFailure

# The `CompletionFailure.details` key that says which limit stopped the stream-open retries.
RETRY_STOPPED_BY = "retry_stopped_by"

_BASE_BACKOFF_SECONDS: Final = 0.5
_MAX_BACKOFF_SECONDS: Final = 4.0
_MAX_JITTER_SECONDS: Final = 1.0


class RetryStopReason(StrEnum):
    """The limit that stopped the retries.

    The `stop_reason` log field, and the `retry_stopped_by` detail when the total wait stopped them.
    """

    MAX_ATTEMPTS = "max_attempts"
    MAX_TOTAL_WAIT = "max_total_wait"
    WAKE_WINDOW = "wake_window"


class RetryConfig(RuntimeModel):
    """Provider-owned retry settings for initial stream acquisition.

    Each wait is the backoff, or the provider's Retry-After, plus random jitter. After a
    machine sleep, the local runtime's backoff and wake window replace the configured backoff
    and attempts until the window ends.
    """

    max_attempts: Annotated[int, Field(ge=1)] = 5
    retry_after_max_wait_seconds: Annotated[float, Field(ge=0.5)] = 3600.0
    # Left out of the payload at their defaults: the runtime that parses it may be on an earlier
    # release, which forbids them and reads a missing field as its own default.
    base_backoff_seconds: Annotated[float, Field(ge=0, allow_inf_nan=False)] = Field(
        default=_BASE_BACKOFF_SECONDS,
        exclude_if=lambda seconds: seconds == _BASE_BACKOFF_SECONDS,
        json_schema_extra=EXPERIMENTAL,
    )
    """The backoff before the first retry, doubled for each retry after it."""
    max_backoff_seconds: Annotated[float, Field(ge=0, allow_inf_nan=False)] = Field(
        default=_MAX_BACKOFF_SECONDS,
        exclude_if=lambda seconds: seconds == _MAX_BACKOFF_SECONDS,
        json_schema_extra=EXPERIMENTAL,
    )
    """The longest backoff, at least `base_backoff_seconds`. The jitter is added after it."""
    max_jitter_seconds: Annotated[float, Field(ge=0, allow_inf_nan=False)] = Field(
        default=_MAX_JITTER_SECONDS,
        exclude_if=lambda seconds: seconds == _MAX_JITTER_SECONDS,
        json_schema_extra=EXPERIMENTAL,
    )
    """The most random jitter added to each wait, a Retry-After's included."""
    max_total_wait_seconds: Annotated[float | None, Field(gt=0, allow_inf_nan=False)] = Field(
        default=None, exclude_if=lambda seconds: seconds is None, json_schema_extra=EXPERIMENTAL
    )
    """Stop before a wait that would bring the waits of one stream open past this. Time spent
    in attempts does not count, and a deployed agent does not run the call again. None: no
    limit."""

    @model_validator(mode="after")
    def _check_backoff(self) -> Self:
        # Otherwise every backoff would silently be `max_backoff_seconds`.
        if self.base_backoff_seconds > self.max_backoff_seconds:
            raise ValueError(
                f"base_backoff_seconds ({self.base_backoff_seconds:g}) must not exceed "
                f"max_backoff_seconds ({self.max_backoff_seconds:g})"
            )
        return self


_PROVIDER_ERROR_DETAIL_MAX_CHARS = 500
# Provider error bodies are small; a larger one is read as text, never parsed into objects.
_PROVIDER_ERROR_JSON_MAX_CHARS = 64 * 1024


def provider_error_detail(body: str | None) -> str | None:
    """Return the provider's own explanation from an error response body, if it has one.

    JSON bodies yield their `message`, `detail` or `error` text, the fields the supported
    providers use. A list of validation errors, as FastAPI and pydantic send, reads as
    "msg (loc)" items. An HTML page comes from a proxy or load balancer, not the provider,
    so it yields None; any other body is returned as text. The result is truncated so that
    a large error page cannot flood the failure message.
    """
    if body is None or not (text := body.strip()) or text.startswith("<"):
        return None
    if len(text) > _PROVIDER_ERROR_JSON_MAX_CHARS:
        detail = text
    else:
        try:
            detail = _json_error_text(json.loads(text)) or text
        except (ValueError, RecursionError):
            # A deeply nested body exhausts the recursion limit; it is still readable as text.
            detail = text
    if len(detail) > _PROVIDER_ERROR_DETAIL_MAX_CHARS:
        return detail[: _PROVIDER_ERROR_DETAIL_MAX_CHARS - 3] + "..."
    return detail


def _json_error_text(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    for key in ("message", "detail", "error"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict) and (nested := _json_error_text(value)):
            return nested
        if isinstance(value, list) and (items := _validation_errors_text(value)):
            return items
    return None


def _validation_errors_text(items: list[object]) -> str | None:
    parts: list[str] = []
    for item in items:
        if isinstance(item, str) and item.strip():
            parts.append(item.strip())
            continue
        if not isinstance(item, dict) or not isinstance(message := item.get("msg"), str):
            continue
        if not message.strip():
            continue
        location = item.get("loc")
        if isinstance(location, list) and location:
            parts.append(f"{message.strip()} ({'.'.join(str(part) for part in location)})")
        else:
            parts.append(message.strip())
    return "; ".join(parts) or None


def provider_failure_message(
    model: str | None, status_code: int | None, detail: str | None = None
) -> str:
    """Return the user-facing message for one failed model provider request.

    The message names the model when it is known, so that a wrong model id is easy to spot,
    and ends with the provider's own explanation when it gave one.
    """
    request = (
        "The model provider request"
        if model is None
        else f"The model provider request for model {model!r}"
    )
    failed = "failed" if status_code is None else f"failed with HTTP status {status_code}"
    if detail is None:
        return f"{request} {failed}."
    return f"{request} {failed}: {detail}"


_RETRIED_SUFFIX = " Retrying did not help."


def retried_failure_message(message: str, attempts: int) -> str:
    """Return `message`, the failure of a call's last attempt, saying it was retried.

    It gives no count: retries nest (stream open, the call, the host's run of the call), so the
    count of one level would be too low. A message that already says it is returned as it is.
    """
    if attempts < 2 or message.endswith(_RETRIED_SUFFIX):
        return message
    if not message.endswith((".", "!", "?")):
        message += "."
    return f"{message}{_RETRIED_SUFFIX}"


def failure_after_retries(failure: CompletionFailure, attempts: int) -> CompletionFailure:
    """Return `failure`, the last of `attempts`, with a message that says the call was retried.

    A failure that is not temporary, or a timeout, keeps its message: no retry was made for it,
    or the time limit may have stopped the retry before it reached the model.
    """
    if not failure.retryable or failure.kind == "timeout":
        return failure
    return failure.model_copy(
        update={"message": retried_failure_message(failure.message, attempts)}
    )


# The `CompletionFailure.details` reason of a call the provider failed with HTTP 500 on as many
# activity attempts in a row as allowed (`http_500_streak_failure`).
REPEATED_PROVIDER_ERROR_REASON = "repeated_provider_error"
_HTTP_500: Final = 500


class Http500Streak(RuntimeModel):
    """The activity attempts in a row whose call the provider failed with HTTP 500.

    `attempt` is the attempt that failed last: only the attempt right after it continues the
    run, so an attempt that ended otherwise, as on a worker crash or a timeout, starts it again.
    """

    attempts: Annotated[int, Field(ge=1)]
    attempt: Annotated[int, Field(ge=1)]


def http_500_streak(
    failure: CompletionFailure, prior: Http500Streak | None, attempt: int
) -> Http500Streak | None:
    """Return the run after `failure`, the temporary failure of activity attempt `attempt`.

    Only an HTTP 500 counts, and any other failure ends the run: an outage's 429, 502, 503 or
    504 is retried for as long as the budget allows.
    """
    if failure.status_code != _HTTP_500:
        return None
    attempts = prior.attempts + 1 if prior is not None and prior.attempt == attempt - 1 else 1
    return Http500Streak(attempts=attempts, attempt=attempt)


def http_500_streak_failure(
    failure: CompletionFailure, streak: Http500Streak | None, max_attempts: int
) -> CompletionFailure | None:
    """Return `failure` as the call's last when `streak` reached `max_attempts` (0: never).

    Such a call is not run again, though budget is left: a request the provider keeps failing
    with HTTP 500 would fail the same way. The failure stays retryable, since a provider outage
    that answers HTTP 500 looks the same and ends. The caller says the call was retried
    (`failure_after_retries`), as for any last attempt.
    """
    if max_attempts < 1 or streak is None or streak.attempts < max_attempts:
        return None
    details: dict[str, JsonValue] = (
        dict(failure.details) if isinstance(failure.details, dict) else {}
    )
    details.update({"reason": REPEATED_PROVIDER_ERROR_REASON, "attempts": streak.attempts})
    message = failure.message
    if not message.endswith((".", "!", "?")):
        message += "."
    return failure.model_copy(
        update={
            "message": (
                f"{message} It failed with HTTP 500 on {streak.attempts} attempts in a row."
            ),
            "details": details,
        }
    )


class StreamOpenRetryExhaustedError(CompletionError):
    """A retryable provider failure after the stream-open attempt budget is exhausted."""

    def __init__(
        self,
        *,
        attempts: int,
        last_status_code: int | None,
        last_wait_seconds: float | None,
        model: str | None = None,
        detail: str | None = None,
        details: JsonValue = None,
    ) -> None:
        self.last_status_code = last_status_code
        self.last_wait_seconds = last_wait_seconds
        message = retried_failure_message(
            provider_failure_message(model, last_status_code, detail), attempts
        )
        super().__init__(
            CompletionFailure(
                kind="provider",
                message=message,
                retryable=True,
                details=details,
                status_code=last_status_code,
            )
        )
