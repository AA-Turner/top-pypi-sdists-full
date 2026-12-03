"""The sentinel for an argument the caller did not pass.

A leaf module: it imports nothing else from the package, so ``transport`` and
``domain`` can both name :data:`KEEP` without a cycle.
"""

from __future__ import annotations

# Python internals
from enum import Enum
from typing import Final, Literal


class _Keep(Enum):
    """One member, so :data:`Keep` can type the sentinel and mypy can narrow it."""

    KEEP = "keep"


KEEP: Final = _Keep.KEEP
"""Leaves the field as it is.

It is the default of every optional update argument. `None` clears the field.
"""

Keep = Literal[_Keep.KEEP]
"""The type of :data:`KEEP`, for annotating an update argument: `str | None | Keep`."""
