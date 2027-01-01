from __future__ import annotations

from typing import Any, cast

__all__ = [
    "AgentChangeCapError",
    "AgentPolicyError",
    "APIConnectionError",
    "APIStatusError",
    "APITimeoutError",
    "AuthenticationError",
    "BypassNeedsPersonError",
    "ConflictError",
    "FileChangedError",
    "HeldDeclinedError",
    "IdempotencyInProgressError",
    "InsufficientScopeError",
    "InvalidRequestError",
    "LegalBlockError",
    "NotFoundError",
    "PayloadError",
    "PermissionDeniedError",
    "PlanRequiredError",
    "PreconditionFailedError",
    "RateLimitError",
    "SailforkError",
    "ServerError",
    "UnexpectedHeldError",
    "error_for",
]


class SailforkError(Exception):
    """Base of every error this package raises."""


class APIConnectionError(SailforkError):
    """The request never got an answer: DNS, TLS, reset or refused."""

    def __init__(self, message: str, *, cause: BaseException | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.__cause__ = cause


class APITimeoutError(APIConnectionError):
    """No answer inside the timeout."""


class APIStatusError(SailforkError):
    """The server answered with an error. One line in `str()`: code, message, hint, request id, doc URL."""

    def __init__(
        self,
        message: str,
        *,
        status: int,
        code: str | None = None,
        param: str | None = None,
        hint: str | None = None,
        doc_url: str | None = None,
        request_id: str | None = None,
        retry_after: float | None = None,
        body: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.param = param
        self.hint = hint
        self.doc_url = doc_url
        self.request_id = request_id
        self.retry_after = retry_after
        self.body = body

    def __str__(self) -> str:
        head = f"{self.code}: {self.message}" if self.code else f"HTTP {self.status}: {self.message}"
        parts = [head]
        if self.param:
            parts.append(f"param: {self.param}")
        if self.hint:
            parts.append(f"hint: {self.hint}")
        if self.request_id:
            parts.append(f"request: {self.request_id}")
        if self.doc_url:
            parts.append(f"docs: {self.doc_url}")
        return " | ".join(" ".join(part.split()) for part in parts)


class InvalidRequestError(APIStatusError):
    """422 `invalid_request`, or a 400 such as an unknown `Sailfork-Version`."""


class AuthenticationError(APIStatusError):
    """401 `unauthenticated` or `invalid_token`."""


class PermissionDeniedError(APIStatusError):
    """403: the caller is known but may not do this."""


class InsufficientScopeError(PermissionDeniedError):
    """The token lacks a scope; `param` names it."""


class AgentPolicyError(PermissionDeniedError):
    """An organization's agent policy refuses this."""


class AgentChangeCapError(APIStatusError):
    """402: the organization's monthly agent change limit is used up. Not retried."""


class PlanRequiredError(APIStatusError):
    """402: the organization's plan does not include this control; an owner moves it to Team. Not retried."""


class HeldDeclinedError(PermissionDeniedError):
    """A person declined the held request; do not ask again until the hold expires."""


class UnexpectedHeldError(APIStatusError):
    """A call not declared as holdable came back held for a person."""


class BypassNeedsPersonError(PermissionDeniedError):
    """Only a person in the browser may do this."""


class NotFoundError(APIStatusError):
    """404."""


class ConflictError(APIStatusError):
    """409 `conflict`."""


class FileChangedError(ConflictError):
    """The file changed under an edit; read it again and retry."""


class IdempotencyInProgressError(ConflictError):
    """The first request under this `Idempotency-Key` is still running."""


class PreconditionFailedError(APIStatusError):
    """412: fetch the current version and retry with its ETag."""


class PayloadError(APIStatusError):
    """413 or 415."""


class RateLimitError(APIStatusError):
    """429; `retry_after` is the seconds the server asked for."""


class ServerError(APIStatusError):
    """5xx: `internal`, `unavailable` or `busy`."""


class LegalBlockError(APIStatusError):
    """451: `disabled` or `region_blocked`."""


_BY_CODE: dict[str, type[APIStatusError]] = {
    "invalid_request": InvalidRequestError,
    "unauthenticated": AuthenticationError,
    "invalid_token": AuthenticationError,
    "insufficient_scope": InsufficientScopeError,
    "not_found": NotFoundError,
    "conflict": ConflictError,
    "file_changed": FileChangedError,
    "idempotency_in_progress": IdempotencyInProgressError,
    "precondition_failed": PreconditionFailedError,
    "payload_too_large": PayloadError,
    "unsupported_media_type": PayloadError,
    "rate_limited": RateLimitError,
    "agent_policy": AgentPolicyError,
    "agent_change_cap": AgentChangeCapError,
    "plan_required": PlanRequiredError,
    "held_declined": HeldDeclinedError,
    "bypass_needs_person": BypassNeedsPersonError,
    "disabled": LegalBlockError,
    "region_blocked": LegalBlockError,
}

_BY_STATUS: dict[int, type[APIStatusError]] = {
    400: InvalidRequestError,
    401: AuthenticationError,
    402: AgentChangeCapError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    412: PreconditionFailedError,
    413: PayloadError,
    415: PayloadError,
    422: InvalidRequestError,
    429: RateLimitError,
    451: LegalBlockError,
}


def error_for(
    status: int,
    body: Any,
    *,
    request_id: str | None = None,
    retry_after: float | None = None,
    text: str = "",
) -> APIStatusError:
    """The typed error for an error response: by `code` when the server sent one, else by status."""
    fields = cast("dict[str, Any]", body) if isinstance(body, dict) else {}
    code = fields.get("code") if isinstance(fields.get("code"), str) else None
    message = fields.get("error") if isinstance(fields.get("error"), str) else None
    cls = _BY_CODE.get(code or "") or _BY_STATUS.get(status) or (ServerError if status >= 500 else APIStatusError)
    return cls(
        message or text.strip()[:300] or f"HTTP {status}",
        status=status,
        code=code,
        param=fields["param"] if isinstance(fields.get("param"), str) else None,
        hint=fields["hint"] if isinstance(fields.get("hint"), str) else None,
        doc_url=fields["docUrl"] if isinstance(fields.get("docUrl"), str) else None,
        request_id=fields["requestId"] if isinstance(fields.get("requestId"), str) else request_id,
        retry_after=retry_after,
        body=body,
    )
