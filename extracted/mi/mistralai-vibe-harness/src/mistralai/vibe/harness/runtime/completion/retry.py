"""Retry configuration and stream-open exhaustion errors."""

import json
from typing import Annotated

from pydantic import Field, JsonValue

from ..model import RuntimeModel
from .models import CompletionError, CompletionFailure


class RetryConfig(RuntimeModel):
    """Provider-owned retry settings for initial stream acquisition."""

    max_attempts: Annotated[int, Field(ge=1)] = 5
    retry_after_max_wait_seconds: Annotated[float, Field(ge=0.5)] = 3600.0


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
