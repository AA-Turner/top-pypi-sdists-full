"""Helpers that narrow the values that a generated model can leave unset.

A leaf module: every entity parses the same few shapes, so the checks are here
and not in each domain module.
"""

from __future__ import annotations

# Python internals
from datetime import datetime
from typing import Any


def text(value: Any) -> str | None:
    """Narrow one of the many strings that the generated model can leave unset.

    Args:
        value: What the payload carries.

    Returns:
        The string, or ``None`` for anything else.
    """
    return value if isinstance(value, str) else None


def whole(value: Any) -> int | None:
    """Narrow a nullable counter that the generated model can leave unset.

    Args:
        value: What the payload carries.

    Returns:
        The integer, or ``None`` for anything else.
    """
    return value if isinstance(value, int) else None


def moment(value: Any) -> datetime | None:
    """Narrow a nullable timestamp that the generated model can leave unset.

    Args:
        value: What the payload carries.

    Returns:
        The datetime, or ``None`` for anything else.
    """
    return value if isinstance(value, datetime) else None


def data(value: Any) -> Any:
    """Narrow a job-defined value that the generated model can leave unset.

    Args:
        value: What the payload carries.

    Returns:
        The value as JSON carried it, or ``None`` when it was unset. It admits
        every JSON shape by type, so a falsy result (``0``, ``false``, ``[]``)
        survives. A truthiness test drops such a result.
    """
    return value if isinstance(value, (str, int, float, list, dict)) else None
