"""Shared retry rules and deadline for sync and async sandbox activation."""

from __future__ import annotations

from enum import Enum
from time import monotonic
from typing import TYPE_CHECKING, Any

from azure.core.exceptions import HttpResponseError
from azure.core.pipeline.policies import SansIOHTTPPolicy

if TYPE_CHECKING:
    from azure.core.pipeline import PipelineRequest
    from azure.containerapps.sandbox._models import Sandbox

_RESUMABLE_STATES = frozenset({"stopped", "suspended", "idle"})
_TERMINAL_STATES = frozenset({"deleting", "failed"})
_RETRYABLE_STATUSES = frozenset({502, 503, 504})
_RESUME_OPERATION = "_sandbox_resume_operation"


def _is_resource_locked(error: HttpResponseError) -> bool:
    response = error.response
    if response is None:
        return False
    code = response.headers.get("x-ms-error-code") or getattr(error.error, "code", None)
    if code:
        return code == "ResourceLocked"
    # The February API reports the domain code as a ProblemDetails title.
    try:
        body = response.json()
    except (AttributeError, ValueError):
        return False
    return isinstance(body, dict) and body.get("title") == "ResourceLocked"


class _EnsureRunning:
    def __init__(self, sandbox_id: str, timeout: int) -> None:
        self.sandbox_id = sandbox_id
        self.timeout = timeout
        self.deadline = monotonic() + timeout
        self.last_state: str | None = None
        self.last_error: HttpResponseError | None = None
        self.resume_accepted = False

    def timeout_error(self) -> TimeoutError:
        return TimeoutError(
            f"Sandbox {self.sandbox_id} did not reach Running state "
            f"within {self.timeout}s (last state: {self.last_state!r})"
        )

    def remaining(self) -> float:
        remaining = self.deadline - monotonic()
        if remaining <= 0:
            raise self.timeout_error() from self.last_error
        return remaining

    def request_options(self) -> dict[str, Any]:
        self.remaining()
        # A retry of POST must go through a fresh GET, not the pipeline's retry policy.
        return {_RESUME_OPERATION: self, "retry_total": 0}

    def observe(self, sandbox: Sandbox) -> bool:
        reported_state = sandbox.state
        self.last_state = reported_state.value if isinstance(reported_state, Enum) else reported_state
        self.remaining()
        state = (self.last_state or "").lower()
        if state == "running":
            return True
        if self.resume_accepted:
            if state in _TERMINAL_STATES:
                raise RuntimeError(
                    f"Sandbox {self.sandbox_id} entered terminal state '{self.last_state}'"
                )
            return False
        if state in _TERMINAL_STATES:
            raise RuntimeError(
                f"Sandbox {self.sandbox_id} is in '{self.last_state}' state and cannot be resumed."
            )
        if state not in _RESUMABLE_STATES:
            raise RuntimeError(
                f"Sandbox {self.sandbox_id} is in unexpected state '{self.last_state}'."
            )
        if sandbox.state_details is not None and sandbox.state_details.stopped_reason == "Disabled":
            raise RuntimeError(
                f"Sandbox {self.sandbox_id} is administratively disabled "
                "(stopped_reason='Disabled') and cannot be auto-resumed. "
                "To re-enable the sandbox and restore auto-resume capability, "
                "call the enable endpoint (POST /sandboxes/<id>/enable) "
                "or contact your administrator."
            )
        return False

    def record_retryable_error(self, error: HttpResponseError, *, resuming: bool) -> bool:
        if error.status_code in _RETRYABLE_STATUSES or (
            resuming and error.status_code == 409 and _is_resource_locked(error)
        ):
            self.last_error = error
            return True
        return False


class _EnsureRunningRequestPolicy(SansIOHTTPPolicy):
    def on_request(self, request: PipelineRequest) -> None:
        context = request.context
        operation = context.options.pop(_RESUME_OPERATION, context.get(_RESUME_OPERATION))
        if operation is None:
            return
        context[_RESUME_OPERATION] = operation
        remaining = operation.remaining()
        config = getattr(context.transport, "connection_config", None)
        for option, setting in (("connection_timeout", "timeout"), ("read_timeout", "read_timeout")):
            configured = context.options.get(option, getattr(config, setting, None))
            context.options[option] = min(configured, remaining) if isinstance(configured, (int, float)) else remaining
