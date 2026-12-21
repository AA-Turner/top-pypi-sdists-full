"""Per-call HTTP MCP credential models and single-401 replay runner."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from http import HTTPStatus
from types import MappingProxyType
from typing import Annotated, Literal, Protocol

from pydantic import ConfigDict, Field

from ..capabilities.mcp_credentials import validate_http_headers
from ..capabilities.models import McpHttpSourceConfiguration
from ..capabilities.plugins.mcp import (
    McpCredentialRejectedError,
    McpCredentialUnavailableError,
    McpOAuthRequiredError,
)
from ..http import shown_origin
from ..logging import get_logger
from ..model import RuntimeModel

logger = get_logger(__name__)

type McpHttpAuthReason = Literal["missing", "expired", "rejected", "unavailable"]
type McpHttpRejectionReason = Literal["http_unauthorized", "http_forbidden"]


class McpHttpCredentialPolicy(RuntimeModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    resolve_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 10.0
    reject_timeout_seconds: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 5.0


DEFAULT_MCP_HTTP_CREDENTIAL_POLICY = McpHttpCredentialPolicy()


@dataclass(frozen=True, slots=True)
class McpHttpCredentialSnapshot:
    headers: Mapping[str, str] = field(repr=False)
    revision: str = field(repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "headers", MappingProxyType(dict(self.headers)))


@dataclass(frozen=True, slots=True)
class McpHttpAuthRequired:
    reason: McpHttpAuthReason
    message: str
    oauth: bool = False


type McpHttpCredentialResult = McpHttpCredentialSnapshot | McpHttpAuthRequired


class McpHttpCredentialProvider(Protocol):
    async def resolve(self, source: McpHttpSourceConfiguration) -> McpHttpCredentialResult: ...

    async def reject(
        self,
        source: McpHttpSourceConfiguration,
        *,
        observed_revision: str,
        reason: McpHttpRejectionReason,
    ) -> None:
        """Record a 401/403 refusal for the credential at `observed_revision`."""


async def run_with_credentials[ResultT](
    source: McpHttpSourceConfiguration,
    credentials: McpHttpCredentialProvider,
    policy: McpHttpCredentialPolicy,
    operation: Callable[[dict[str, str]], Awaitable[ResultT]],
    refusal_status: Callable[[McpCredentialRejectedError], Literal[401, 403] | None],
) -> ResultT:
    log = {"source_id": source.id, "source_name": source.name, "server": shown_origin(source.url)}

    async def _bounded[T](
        timeout: float, event: str, call: Callable[[], Awaitable[T]], **fields: object
    ) -> tuple[bool, T | None]:
        scope = asyncio.timeout(timeout)
        try:
            async with scope:
                return True, await call()
        except Exception as error:
            # Host code: its error can carry a secret, so only its type is logged.
            suffix = "timed_out" if scope.expired() else "failed"
            extra = {} if scope.expired() else {"error_type": type(error).__name__}
            logger.warning(f"{event}_{suffix}", **log, **fields, **extra)
            return False, None

    async def _resolve() -> tuple[McpHttpCredentialSnapshot, dict[str, str]]:
        ok, result = await _bounded(
            policy.resolve_timeout_seconds,
            "mcp_http_credential_resolution",
            lambda: credentials.resolve(source),
        )
        if ok and isinstance(result, McpHttpAuthRequired):
            if result.reason == "unavailable":
                raise McpCredentialUnavailableError(result.message) from None
            if result.oauth:
                raise McpOAuthRequiredError(result.message, host_managed=True) from None
            raise McpCredentialRejectedError(result.message) from None
        if ok and isinstance(result, McpHttpCredentialSnapshot):
            # Validate before HTTPX, which quotes illegal header values in its errors.
            if (validated := validate_http_headers(result.headers)) is not None:
                return result, validated
            msg = "host credential has invalid or duplicate headers"
        else:
            if ok:
                logger.warning(
                    "mcp_http_credential_resolution_failed",
                    **log,
                    error_type=f"UnexpectedResult:{type(result).__name__}",
                )
            msg = "host credential could not be resolved"
        raise McpCredentialUnavailableError(f"MCP source {source.name!r}: {msg}") from None

    async def _reject(
        revision: str, reason: McpHttpRejectionReason, status: Literal[401, 403]
    ) -> None:
        await _bounded(
            policy.reject_timeout_seconds,
            "mcp_http_credential_rejection",
            lambda: credentials.reject(source, observed_revision=revision, reason=reason),
            status_code=status,
        )

    credential, headers = await _resolve()
    replayed = False
    while True:
        try:
            return await operation(headers)
        except McpCredentialRejectedError as error:
            if isinstance(error, McpOAuthRequiredError):
                error.host_managed = True
            if (status := refusal_status(error)) is None:
                raise
            reason: McpHttpRejectionReason = (
                "http_unauthorized" if status == HTTPStatus.UNAUTHORIZED else "http_forbidden"
            )
            await _reject(credential.revision, reason, status)
            if replayed or status == HTTPStatus.FORBIDDEN:
                raise
            replacement, replacement_headers = await _resolve()
            if replacement.revision == credential.revision:
                raise
            credential, headers, replayed = replacement, replacement_headers, True
            # Revisions may derive from the secret: never logged.
            logger.info("mcp_http_credential_replay", **log)


__all__ = [
    "DEFAULT_MCP_HTTP_CREDENTIAL_POLICY",
    "McpHttpAuthReason",
    "McpHttpAuthRequired",
    "McpHttpCredentialPolicy",
    "McpHttpCredentialProvider",
    "McpHttpCredentialResult",
    "McpHttpCredentialSnapshot",
    "McpHttpRejectionReason",
]
