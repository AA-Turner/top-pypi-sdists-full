"""The page bounds of every listing tool.

They are shared, so that no listing returns too many rows to the agent.
"""

from __future__ import annotations

#: Default number of rows per page, and the maximum.
PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


def page(limit: int) -> int:
    """Clamp a requested page size.

    Args:
        limit: What the caller asked for.

    Returns:
        A page size between 1 and :data:`MAX_PAGE_SIZE`.
    """
    return max(1, min(limit, MAX_PAGE_SIZE))


def skip(offset: int) -> int:
    """Clamp a requested offset, because a negative offset has no meaning.

    Args:
        offset: What the caller asked for.

    Returns:
        The offset, floored at 0.
    """
    return max(0, offset)


__all__ = ["MAX_PAGE_SIZE", "PAGE_SIZE", "page", "skip"]
