"""Checks on loosely typed values."""

from __future__ import annotations

import math


def finite_number(value: object) -> float | None:
    """`value` when it is a finite number; a bool is not one, though Python counts it as an int."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
        return value
    return None
