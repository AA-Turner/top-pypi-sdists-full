import time
from collections.abc import Callable
from enum import StrEnum
from typing import Protocol

import requests

from uncountable.integration.telemetry import Logger

TRANSIENT_STATUS_CODES = frozenset({502, 503, 504})
TRANSIENT_MAX_ATTEMPTS = 4
TRANSIENT_BACKOFF_BASE_SECONDS = 5
_TRANSPORT_ERRORS = (
    requests.exceptions.ReadTimeout,
    requests.exceptions.ConnectionError,
)


class RetryWaitKind(StrEnum):
    TRANSIENT_BACKOFF = "transient_backoff"
    RATE_LIMIT = "rate_limit"


class RequestObserver(Protocol):
    def logical_request_started(self) -> None: ...

    def attempt_started(self) -> None: ...

    def attempt_responded(
        self, *, elapsed_seconds: float, status_code: int
    ) -> None: ...

    def attempt_failed(
        self, *, elapsed_seconds: float, error: BaseException
    ) -> None: ...

    def retry_wait_started(self, *, kind: RetryWaitKind, seconds: float) -> None: ...


def send_with_observer(
    *, send: Callable[[], requests.Response], observer: RequestObserver | None
) -> requests.Response:
    if observer is None:
        return send()
    observer.attempt_started()
    started_at = time.monotonic()
    try:
        response = send()
    except BaseException as error:
        observer.attempt_failed(
            elapsed_seconds=time.monotonic() - started_at,
            error=error,
        )
        raise
    observer.attempt_responded(
        elapsed_seconds=time.monotonic() - started_at,
        status_code=response.status_code,
    )
    return response


def _log_retry(*, logger: Logger | None, attempt: int, failure: str) -> None:
    if logger is not None:
        logger.log_debug(
            f"retrying request after transient failure: {failure}",
            attributes={"attempt": attempt, "max_attempts": TRANSIENT_MAX_ATTEMPTS},
        )


def send_with_transient_retries(
    *,
    send: Callable[[], requests.Response],
    logger: Logger | None,
    backoff_base_secs: int,
    observer: RequestObserver | None = None,
) -> requests.Response:
    for attempt in range(1, TRANSIENT_MAX_ATTEMPTS):
        try:
            response = send_with_observer(send=send, observer=observer)
        except requests.exceptions.SSLError:
            raise
        except _TRANSPORT_ERRORS as error:
            _log_retry(logger=logger, attempt=attempt, failure=type(error).__name__)
        else:
            if response.status_code not in TRANSIENT_STATUS_CODES:
                return response
            _log_retry(
                logger=logger, attempt=attempt, failure=f"HTTP {response.status_code}"
            )
        wait_seconds = backoff_base_secs * 2 ** (attempt - 1)
        if observer is not None:
            observer.retry_wait_started(
                kind=RetryWaitKind.TRANSIENT_BACKOFF, seconds=wait_seconds
            )
        time.sleep(wait_seconds)
    return send_with_observer(send=send, observer=observer)
