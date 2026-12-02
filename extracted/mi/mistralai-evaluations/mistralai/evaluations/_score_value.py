"""Bounds on a numeric score value returned by a scorer.

A top-level number feeds the run statistics (mean, std, std_error), which square and sum the scores, so a
non-finite or huge number makes them overflow or turn NaN, and the API refuses such a score. A scorer that
returns one gets that score recorded as failed, like a scorer that raises. Same bound and message as the API.
"""

import math
from typing import Any

# With |x| <= 1e100 no run statistic (variance, std_error sums) can overflow a float, even over a billion scores.
MAX_ABS_SCORE_VALUE = 1e100


def score_value_error(value: Any) -> str | None:
    """Why a top-level numeric score is out of bounds (non-finite, too large for a float, or beyond the bound).

    Only a top-level int or float counts, like the numeric statistics: bools and nested JSON pass (None).
    """
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    bound = f"between -{MAX_ABS_SCORE_VALUE:g} and {MAX_ABS_SCORE_VALUE:g}"
    try:
        as_float = float(value)
    except OverflowError:
        return f"a numeric score must be {bound}, got an integer too large for a float"
    if not math.isfinite(as_float):
        return f"a numeric score must be a finite number {bound}, got {value}"
    if abs(as_float) > MAX_ABS_SCORE_VALUE:
        return f"a numeric score must be {bound}, got {as_float:g}"
    return None
