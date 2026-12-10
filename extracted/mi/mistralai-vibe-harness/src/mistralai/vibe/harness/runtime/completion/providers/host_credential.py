"""A host's provider credential, as every built-in provider reads it for one model call.

The call resolves the credential once, before its first request, waiting while the host cannot
check it yet. A request the provider refuses with HTTP 401 is sent once more, and only when the
host then answers with a credential of another revision; a 403, or a second refusal, is told to
the host and fails the call.
"""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from typing import Final

from ...logging import get_logger
from ..credentials import (
    DEFAULT_CREDENTIAL_WAIT_S,
    CredentialWaitObserver,
    ProviderAuthRequired,
    ProviderCredentialProvider,
    ProviderCredentialSnapshot,
    resolve_credential,
)
from ..first_output import active_stream_guard
from ..models import CompletionError, CompletionFailure
from .utils import StreamHTTPError

logger = get_logger(__name__)

# How long the host may take to hear that its credential was refused. The stream guard is
# held meanwhile, so without this limit a host that never answers would hold the call.
_REJECT_S: Final = 5.0


def _hold_stream_guard() -> None:
    """Lift the stream guard's limits while the call waits on the host, not the model.

    The next attempt starts the first-output wait again.
    """
    guard = active_stream_guard.get()
    if guard is not None:
        guard.hold()


def stream_http_status(error: BaseException) -> int | None:
    """The HTTP status a built-in provider's stream open failed with, if any."""
    return error.status_code if isinstance(error, StreamHTTPError) else None


def credential_headers(
    credential: ProviderCredentialSnapshot | None,
    token_header: Callable[[str], Mapping[str, str]],
) -> dict[str, str]:
    """The headers `credential` authorizes a request with; none without a host credential.

    Its own headers, and its token in the provider's header (`token_header`) unless they already
    set that header. A credential with neither, or an empty token, sends no key, as a provider
    without one takes.
    """
    if credential is None:
        return {}
    headers = dict(credential.headers)
    if not credential.token:
        return headers
    token_headers = token_header(credential.token)
    names = {name.lower() for name in headers}
    if names.isdisjoint(name.lower() for name in token_headers):
        headers.update(token_headers)
    return headers


class HostCredential:
    """The host's credential of one provider, for that provider's model calls."""

    def __init__(
        self,
        credentials: ProviderCredentialProvider,
        *,
        provider: str,
        wait_s: float = DEFAULT_CREDENTIAL_WAIT_S,
        notices: CredentialWaitObserver | None = None,
    ) -> None:
        self._credentials = credentials
        # Names this provider's log events, such as `mistral_credential_replay`.
        self._provider = provider
        self._wait_s = wait_s
        self._notices = notices

    async def open_with_replay[ResultT](
        self,
        open_stream: Callable[[ProviderCredentialSnapshot], Awaitable[ResultT]],
        status_of: Callable[[BaseException], int | None],
    ) -> ResultT:
        """Open the call's stream with the credential, replaying once a 401 its host replaced.

        A credential can expire while its request waits, for example across a sleep. A 401 is
        told to the host, and the request is sent once more only when the host answers with a
        credential of another revision: an unchanged one, such as a static key, a 403, another
        reason or a second 401 fail the call as before.
        """
        credential = await self.resolve()
        try:
            return await open_stream(credential)
        except Exception as error:
            status = status_of(error)
            if status not in (401, 403):
                raise
            if status == 403:
                await self.reject(credential, status)
                raise
            # The host is told of the 401 either way; without a new revision it fails.
            replacement = await self.replacement(credential)
            if replacement is None:
                raise
        try:
            return await open_stream(replacement)
        except Exception as error:
            status = status_of(error)
            if status in (401, 403):
                await self.reject(replacement, status)
            raise

    async def resolve(self) -> ProviderCredentialSnapshot:
        """Take the host's credential for this model call, waiting while it is unavailable.

        Before the provider's retries, so the wait does not spend their budget, and with the
        stream guard held, so the wait is not taken for a silent model: the first attempt
        starts the first-output wait again.
        """
        _hold_stream_guard()
        credential: ProviderCredentialSnapshot | ProviderAuthRequired | None = None
        error_type = ""
        try:
            credential = await resolve_credential(
                self._credentials, wait_s=self._wait_s, notices=self._notices
            )
        except Exception as error:
            error_type = type(error).__name__
        if credential is None:
            # A host's credential owner may not fail the Turn with an untyped error, nor put its
            # error, which can carry secrets, in the Turn's public failure, the log, or the
            # exception chain: the failure is raised outside the handler, so nothing chains it.
            logger.warning(f"{self._provider}_credential_resolution_failed", error_type=error_type)
            raise CompletionError(
                CompletionFailure(
                    kind="provider",
                    message="The model provider credential could not be resolved.",
                    retryable=False,
                )
            )
        if isinstance(credential, ProviderAuthRequired):
            if credential.reason == "unavailable":
                raise CompletionError(
                    CompletionFailure(
                        kind="credential_unavailable",
                        message=credential.message,
                        retryable=True,
                    )
                )
            raise CompletionError(
                CompletionFailure(
                    kind="provider",
                    message=credential.message,
                    retryable=False,
                    status_code=401,
                )
            )
        return credential

    async def replacement(
        self, refused: ProviderCredentialSnapshot
    ) -> ProviderCredentialSnapshot | None:
        """Tell the host its credential got a 401 and take a replacement of another revision.

        None when the host has none; a replacement still unavailable after the wait fails
        the call as retryable.
        """
        # The host may refresh the credential when told: that is not the model's silence.
        _hold_stream_guard()
        await self.reject(refused, 401)
        try:
            replacement = await self.resolve()
        except CompletionError as error:
            if error.failure.kind == "credential_unavailable":
                raise
            return None
        if replacement.revision == refused.revision:
            return None
        # Revisions are host-chosen strings that may derive from the secret: never logged.
        logger.info(f"{self._provider}_credential_replay")
        return replacement

    async def reject(self, credential: ProviderCredentialSnapshot, status_code: int) -> None:
        """Tell the host the provider refused the credential, so it is not sent again.

        A host that fails to hear it, or takes longer than `_REJECT_S`, cannot replace the
        call's typed refusal with an untyped error or hold the call: the failure is logged
        and the caller goes on as if it had heard.
        """
        # The host's answer is not the model's silence, after a 403 or a second refusal too.
        _hold_stream_guard()
        scope = asyncio.timeout(_REJECT_S)
        try:
            async with scope:
                await self._credentials.reject(
                    observed_revision=credential.revision,
                    reason="http_unauthorized" if status_code == 401 else "http_forbidden",
                )
        except Exception as error:
            if scope.expired():
                logger.warning(
                    f"{self._provider}_credential_rejection_timed_out", status_code=status_code
                )
                return
            # Host code: its error can carry a secret, so only its type is logged.
            logger.warning(
                f"{self._provider}_credential_rejection_failed",
                status_code=status_code,
                error_type=type(error).__name__,
            )


__all__ = [
    "HostCredential",
    "credential_headers",
    "stream_http_status",
]
