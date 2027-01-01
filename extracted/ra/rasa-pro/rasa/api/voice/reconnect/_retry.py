"""Retry policy for replacing a dropped ASR or TTS provider connection.

A provider websocket can drop mid-call for reasons that fix themselves on the
next connection attempt: a network blip, a load-balancer reset, a missed
keepalive. Engines use this module to decide whether such an error is worth
another attempt and to pace those attempts, so a transient drop costs the
caller a short pause instead of the call.
"""

import asyncio
import random
import time
from typing import Awaitable, Callable, Optional

import aiohttp
import structlog

from rasa.api.voice.reconnect._constants import RETRYABLE_STATUSES
from rasa.api.voice.reconnect._errors import ReconnectAttemptsExhausted
from rasa.shared.exceptions import RasaException
from rasa.tracing import voice as voice_tracing

logger = structlog.get_logger(__name__)


async def reconnect_with_backoff(
    connect_once: Callable[[], Awaitable[None]],
    *,
    max_attempts: int,
    initial_backoff: float,
    max_backoff: float,
    attempt_timeout: float,
    component: str,
) -> None:
    """Call ``connect_once`` until it succeeds or the attempts run out.

    The wait between attempts happens outside ``connect_once``, so callers can
    hold their engine lock only for the connect itself and keep audio
    producers unblocked during the backoff. Each attempt is abandoned after
    ``attempt_timeout`` and counts as a retryable failure.

    Takes the settings as plain values rather than a config object, so any
    version of the ``reconnect`` config can drive it.

    Args:
        connect_once: Replaces the dead connection with a new one.
        max_attempts: Attempts before giving up; ``0`` makes none.
        initial_backoff: Seconds to wait before the second attempt.
        max_backoff: Upper bound in seconds for the wait between attempts.
        attempt_timeout: Seconds one attempt may take before it counts as
            failed.
        component: Log event prefix, e.g. ``"asr.deepgram"``.

    Raises:
        ReconnectAttemptsExhausted: If every attempt failed with a retryable
            error, including when ``max_attempts`` is ``0``.
        Exception: The first non-retryable error from ``connect_once``.
    """
    started_at = time.monotonic()
    last_error: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        error = await _run_attempt(
            connect_once, attempt, initial_backoff, max_backoff, attempt_timeout
        )
        if error is None:
            logger.info(
                f"{component}.reconnect.succeeded",
                attempt=attempt,
                downtime_ms=round((time.monotonic() - started_at) * 1000),
            )
            voice_tracing.get_current_reconnect_recorder().on_finished(
                "succeeded", attempt
            )
            return
        last_error = error
        if not is_retryable_connect_error(error):
            logger.error(
                f"{component}.reconnect.failed",
                attempt=attempt,
                downtime_ms=round((time.monotonic() - started_at) * 1000),
                error_type=type(error).__name__,
                error=str(error),
            )
            voice_tracing.get_current_reconnect_recorder().on_finished(
                "failed", attempt
            )
            raise error
        logger.warning(
            f"{component}.reconnect.attempt_failed",
            attempt=attempt,
            max_attempts=max_attempts,
            error_type=type(error).__name__,
            error=str(error),
        )

    logger.error(
        f"{component}.reconnect.exhausted",
        max_attempts=max_attempts,
        downtime_ms=round((time.monotonic() - started_at) * 1000),
    )
    voice_tracing.get_current_reconnect_recorder().on_finished(
        "exhausted", max_attempts
    )
    raise ReconnectAttemptsExhausted(
        f"{component}: gave up after {max_attempts} reconnect attempts"
    ) from last_error


def is_retryable_connect_error(error: BaseException) -> bool:
    """Return whether a failed (re)connect attempt is worth repeating.

    Network failures, timeouts, rate limiting and provider 5xx responses are
    retryable. Authentication and validation failures are not: repeating them
    only delays the inevitable and hammers the provider.

    Engines that wrap provider errors in a Rasa error, e.g.
    ``ConnectionException`` or ``TTSError``, are judged by the wrapped cause.
    """
    if isinstance(error, RasaException):
        cause = error.__cause__
        return cause is not None and is_retryable_connect_error(cause)
    if isinstance(error, aiohttp.ClientResponseError):
        return error.status in RETRYABLE_STATUSES
    return isinstance(
        error,
        (
            OSError,
            EOFError,
            asyncio.TimeoutError,
            aiohttp.ClientConnectionError,
        ),
    )


def calculate_reconnect_delay(
    attempt: int, initial_backoff: float, max_backoff: float
) -> float:
    """Return the seconds to wait before reconnect attempt ``attempt`` (1-based).

    The first attempt is immediate, since most drops reconnect on the first
    try. Later attempts back off exponentially, capped at ``max_backoff``,
    with jitter so concurrent calls that lost the provider at the same moment
    do not reconnect in lockstep.
    """
    if attempt <= 1:
        return 0.0
    backoff = initial_backoff * 2 ** (attempt - 2)
    return min(max_backoff, backoff) * random.uniform(0.5, 1.0)


async def _run_attempt(
    connect_once: Callable[[], Awaitable[None]],
    attempt: int,
    initial_backoff: float,
    max_backoff: float,
    attempt_timeout: float,
) -> Optional[Exception]:
    """Wait out the backoff, then connect once.

    Returns:
        The error the attempt failed with, or ``None`` if it connected.
    """
    delay = calculate_reconnect_delay(attempt, initial_backoff, max_backoff)
    voice_tracing.get_current_reconnect_recorder().on_backoff(attempt, delay)
    await asyncio.sleep(delay)
    try:
        with voice_tracing.get_current_reconnect_recorder().attempt(
            attempt, attempt_timeout
        ):
            await asyncio.wait_for(connect_once(), attempt_timeout)
    except Exception as error:
        return error
    return None
