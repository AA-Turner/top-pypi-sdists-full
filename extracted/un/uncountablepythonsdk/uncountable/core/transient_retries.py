import time
from collections.abc import Callable

import requests

from uncountable.integration.telemetry import Logger

TRANSIENT_STATUS_CODES = frozenset({502, 503, 504})
TRANSIENT_MAX_ATTEMPTS = 4
TRANSIENT_BACKOFF_BASE_SECONDS = 5
_TRANSPORT_ERRORS = (
    requests.exceptions.ReadTimeout,
    requests.exceptions.ConnectionError,
)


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
) -> requests.Response:
    for attempt in range(1, TRANSIENT_MAX_ATTEMPTS):
        try:
            response = send()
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
        time.sleep(backoff_base_secs * 2 ** (attempt - 1))
    return send()
