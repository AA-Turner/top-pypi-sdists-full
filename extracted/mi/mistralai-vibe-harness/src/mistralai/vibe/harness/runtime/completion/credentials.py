"""A provider credential the host resolves at each model call, and the wait for one.

The Harness never resolves a provider credential itself: a keyring, a `.env` file or a
sign-in is host product state. A host that owns one passes a `ProviderCredentialProvider`;
without one, the provider reads its API key from the environment as before.

A host answers `ProviderAuthRequired` with reason `unavailable` when the owner of the
credential cannot answer right now, typically because the computer is asleep or has just
woken and has no network yet. Nothing says the credential is bad, so the model call waits
for it, with backoff, before it fails as a retryable `model_credential_unavailable`. Any
other answer ends the wait at once: a ready credential is used, and every other reason
fails the call as an unauthorized one.

The wait has its own budget, separate from the provider retry budget: no request has been
sent yet, so there is nothing for the provider to retry. The budget counts the time the
computer is awake, measured with `time.monotonic`, which does not advance while macOS or
Linux sleeps (on Windows it does, so there a long sleep can spend the wait).
"""

from __future__ import annotations

import asyncio
import time
from asyncio import sleep
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from random import uniform
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal, Protocol

from ..logging import get_logger
from .retry_notices import active_retry_notices

if TYPE_CHECKING:
    from .config import CompletionConfig

logger = get_logger(__name__)

# `unavailable`: the host could not check the credential right now. Unlike the others, it
# may pass on its own, so a model call waits a while for it.
type ProviderAuthReason = Literal["missing", "expired", "rejected", "unavailable"]
type ProviderRejectionReason = Literal["http_unauthorized", "http_forbidden"]

# Shown with the retry notice, as a provider retry shows its HTTP status.
CREDENTIAL_WAIT_DETAIL = "Sign-in not checked yet"
DEFAULT_CREDENTIAL_WAIT_S = 120.0

_INITIAL_DELAY_S = 1.0
_BACKOFF = 2.0
_MAX_DELAY_S = 30.0
_MAX_JITTER_S = 1.0
# The time left for a check: the last wait ends this much before the budget, so the check
# it waited for has time to answer.
_CHECK_S = 5.0
# How long a notice observer may take: it only reports the wait, so it cannot hold it.
_NOTICE_S = 1.0
# The delay reaches its maximum long before this exponent; the cap keeps a large budget
# from overflowing the power.
_MAX_BACKOFF_EXPONENT = 16


@dataclass(frozen=True, slots=True)
class ProviderCredentialSnapshot:
    """One resolution of the provider's credential; never logged or persisted.

    `headers` are sent with each request. `token`, when set and not empty, is sent in the
    provider's own key header (an `Authorization` bearer, or Anthropic's `x-api-key`) unless
    `headers` already set that header.
    """

    token: str | None = field(repr=False)
    headers: Mapping[str, str] = field(repr=False)
    revision: str = field(repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "headers", MappingProxyType(dict(self.headers)))


@dataclass(frozen=True, slots=True)
class ProviderAuthRequired:
    """No usable credential: sign-in is needed, or, for `unavailable`, it could not be
    checked yet. A state, not an error."""

    reason: ProviderAuthReason
    provider: str
    message: str


type ProviderCredentialResult = ProviderCredentialSnapshot | ProviderAuthRequired

# The answer of a first check that does not come within its time: it counts as unavailable.
_UNANSWERED = ProviderAuthRequired(
    reason="unavailable",
    provider="unknown",
    message="The model provider sign-in could not be checked in time.",
)


class ProviderCredentialProvider(Protocol):
    async def resolve(self) -> ProviderCredentialResult: ...

    async def reject(self, *, observed_revision: str, reason: ProviderRejectionReason) -> None: ...


@dataclass(frozen=True, slots=True)
class PerProviderCredentials:
    """A host's credential per model provider, as a host that serves several providers holds them.

    `for_completion` answers the credential of the provider a completion config calls, or None
    for that provider to read its environment key. Every built-in provider reads it, so a
    Session whose calls go to several providers (an agent that compacts on a separate
    compaction model of another provider) sends each call the key of the provider it calls.
    """

    for_completion: Callable[[CompletionConfig], ProviderCredentialProvider | None]


@dataclass(frozen=True, slots=True)
class CredentialWaitNotice:
    """One announced wait, shaped like a provider retry notice."""

    category: Literal["connection"]
    detail: str
    delay_s: float
    retry_attempt: int


type CredentialWaitObserver = Callable[[CredentialWaitNotice | None], Awaitable[None]]


async def resolve_credential(
    credentials: ProviderCredentialProvider,
    *,
    wait_s: float,
    notices: CredentialWaitObserver | None = None,
) -> ProviderCredentialResult:
    """Resolve the credential, waiting up to `wait_s` awake seconds while the host reports
    it `unavailable`.

    Each wait is announced through `notices`, and the notice is withdrawn (`None`) once the
    wait ends, whatever ends it. Returns the last answer: a snapshot, another reason, or
    still `unavailable` once the budget is spent. A cancellation propagates at once.

    The budget starts with the first `unavailable` answer. The first check has the whole
    budget, and at least `_CHECK_S`, to answer: one that does not answer by then counts as
    `unavailable` and spends the budget, since the caller holds the stream guard and nothing
    else would end the call. A later check is cut off when the budget runs out and counts as
    still `unavailable`. The waits stop `_CHECK_S` before the budget, so the last check has
    that long to answer; a shorter budget does not wait.
    """
    credential = await _check_again(credentials, _UNANSWERED, timeout_s=max(wait_s, _CHECK_S))
    if not _unavailable(credential):
        return credential
    if credential is _UNANSWERED:
        logger.warning("provider_credential_first_check_timed_out")
        return credential
    retry_notices = active_retry_notices()
    started = time.monotonic()
    attempt = 0
    announced = False
    try:
        while True:
            remaining_s = wait_s - (time.monotonic() - started)
            if not _unavailable(credential) or remaining_s <= _CHECK_S:
                break
            attempt += 1
            delay_s = min(_backoff_delay_s(attempt), remaining_s - _CHECK_S)
            logger.info(
                "provider_credential_unavailable",
                delay_seconds=round(delay_s, 2),
                retry_attempt=attempt,
            )
            sleep_s = (
                await retry_notices.announce(
                    category="connection",
                    detail=CREDENTIAL_WAIT_DETAIL,
                    delay_seconds=delay_s,
                    clock=time.monotonic,
                )
                if retry_notices is not None
                else delay_s
            )
            if notices is not None:
                announced = True
                await _notify(
                    notices,
                    CredentialWaitNotice(
                        category="connection",
                        detail=CREDENTIAL_WAIT_DETAIL,
                        delay_s=delay_s,
                        retry_attempt=attempt,
                    ),
                )
            await sleep(sleep_s)
            credential = await _check_again(
                credentials, credential, timeout_s=wait_s - (time.monotonic() - started)
            )
    finally:
        if announced and notices is not None:
            await _notify(notices, None)
    if retry_notices is not None and attempt > 0:
        # Clear in the background so it does not hold the model request.
        retry_notices.start_clear()
    if _unavailable(credential) and attempt > 0:
        logger.warning(
            "provider_credential_still_unavailable",
            checks=attempt + 1,
            awake_seconds=round(time.monotonic() - started, 2),
        )
    return credential


async def _notify(notices: CredentialWaitObserver, notice: CredentialWaitNotice | None) -> None:
    """Tell `notices` of the wait; an observer that fails, or takes longer than `_NOTICE_S`,
    cannot end or hold the wait or the call."""
    scope = asyncio.timeout(_NOTICE_S)
    try:
        async with scope:
            await notices(notice)
    except Exception as error:
        if scope.expired():
            logger.warning("provider_credential_notice_timed_out", withdrawn=notice is None)
            return
        # Host code: its error can carry a secret, so only its type is logged.
        logger.warning(
            "provider_credential_notice_failed",
            withdrawn=notice is None,
            error_type=type(error).__name__,
        )


async def _check_again(
    credentials: ProviderCredentialProvider,
    unavailable: ProviderCredentialResult,
    *,
    timeout_s: float,
) -> ProviderCredentialResult:
    """Ask again, keeping the last `unavailable` answer when the host does not answer
    within `timeout_s`."""
    scope = asyncio.timeout(max(timeout_s, 0.0))
    try:
        async with scope:
            return await credentials.resolve()
    except TimeoutError:
        if not scope.expired():
            raise
        logger.info("provider_credential_check_timed_out")
        return unavailable


def _unavailable(credential: ProviderCredentialResult) -> bool:
    return isinstance(credential, ProviderAuthRequired) and credential.reason == "unavailable"


def _backoff_delay_s(attempt: int) -> float:
    exponent = min(attempt - 1, _MAX_BACKOFF_EXPONENT)
    delay_s = _INITIAL_DELAY_S * _BACKOFF**exponent
    return min(delay_s + uniform(0, _MAX_JITTER_S), _MAX_DELAY_S)


__all__ = [
    "CREDENTIAL_WAIT_DETAIL",
    "DEFAULT_CREDENTIAL_WAIT_S",
    "CredentialWaitNotice",
    "CredentialWaitObserver",
    "PerProviderCredentials",
    "ProviderAuthReason",
    "ProviderAuthRequired",
    "ProviderCredentialProvider",
    "ProviderCredentialResult",
    "ProviderCredentialSnapshot",
    "ProviderRejectionReason",
    "resolve_credential",
]
