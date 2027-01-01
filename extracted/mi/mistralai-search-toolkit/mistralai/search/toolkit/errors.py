"""Search toolkit base exception."""


def is_retryable_exception(exc: BaseException) -> bool:
    """Check if an exception chain contains a retryable error.

    Walks the ``__cause__`` chain looking for the first exception with an
    ``is_retryable`` property and returns its value.  Returns ``True``
    (assume retryable) when no exception in the chain has an opinion —
    this preserves backward-compatible retry behavior.
    """
    current: BaseException | None = exc
    while current is not None:
        if hasattr(current, "is_retryable"):
            return bool(current.is_retryable)
        current = current.__cause__
    return True


def root_cause(exc: Exception) -> Exception:
    """Walk the ``__cause__`` chain and return the deepest exception."""
    seen: set[int] = set()
    while exc.__cause__ is not None and id(exc.__cause__) not in seen:
        seen.add(id(exc))
        exc = exc.__cause__  # type: ignore[assignment]
    return exc


class SearchToolkitException(Exception):
    """Base exception for all search toolkit errors."""

    pass
