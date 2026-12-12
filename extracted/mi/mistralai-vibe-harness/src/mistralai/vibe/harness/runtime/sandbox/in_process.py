"""Run a built-in sandbox driver's calls in the calling process."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import tenacity

from .activity_errors import is_non_retryable
from .port import SandboxFileNotFoundError


@dataclass(frozen=True, slots=True)
class InProcessRetry:
    """How often, and how far apart, the calling process retries a failed sandbox call.

    The defaults are a Workflow host's for a sandbox activity; a host that has its own settings
    passes them.
    """

    attempts: int = 3
    backoff_multiplier: float = 2.0


async def call_in_process[R](
    call: Callable[[], Awaitable[R]], *, retry: InProcessRetry, at_most_once: bool = False
) -> R:
    """Run ``call``, and retry it as ``retry`` says unless ``at_most_once``.

    A missing file is not retried: another attempt cannot make it appear. Neither is a failure its
    raiser marked non-retryable, such as a skill a retry cannot fix.
    """

    retrying = tenacity.AsyncRetrying(
        retry=tenacity.retry_if_exception(_is_retryable),
        stop=tenacity.stop_after_attempt(1 if at_most_once else retry.attempts),
        wait=tenacity.wait_exponential(multiplier=retry.backoff_multiplier),
        reraise=True,
    )

    async def attempt() -> R:
        return await call()

    # Tenacity awaits only an async function: a lambda's coroutine would come back unawaited.
    return await retrying(attempt)


def _is_retryable(error: BaseException) -> bool:
    return (
        isinstance(error, Exception)
        and not isinstance(error, SandboxFileNotFoundError)
        and not is_non_retryable(error)
    )


__all__ = ["InProcessRetry", "call_in_process"]
