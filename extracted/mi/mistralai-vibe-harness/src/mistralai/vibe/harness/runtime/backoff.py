"""The wait between retries of a send the Runtime makes on its own."""

_FIRST_DELAY_SECONDS = 1.0
_MAX_DELAY_SECONDS = 30.0


def capped_backoff_seconds(failed_attempts: int) -> float:
    """Seconds to wait after ``failed_attempts`` failures in a row: 1 s, doubling, at most 30 s."""
    return min(_FIRST_DELAY_SECONDS * 2 ** (failed_attempts - 1), _MAX_DELAY_SECONDS)
