# SPDX-License-Identifier: Apache-2.0
"""Conservative boot-time choice for a fixed compact verify graph."""

from __future__ import annotations

import math
from statistics import median

# Same incumbent margin as the verify split race. Each compact CTA reads
# exactly one 64-key tile. Neither constant depends on a model or GPU.
_MARGIN = 0.02
_TILE = 64


def race_lengths(capacity: int, block_m: int) -> tuple[int, ...]:
    """Return total KV lengths, including the verify rows, up to the graph limit."""
    if block_m <= 0 or capacity < block_m:
        return ()
    # Cover the shortest legal chain, full and partial tiles around the
    # recent window, the middle of the range, and the final partial/full tile.
    lengths = {block_m, 127, 128, 129, 255, (capacity + block_m) // 2, capacity - 1, capacity}
    return tuple(sorted(n for n in lengths if block_m <= n <= capacity))


def choose_compact(samples: dict[int, dict[str, list[float]]], splits: int) -> bool:
    """Require a clear win at every sampled length for one compact split count.

    Both arms must be timed in the same units and paired by round. The caller
    supplies the complete sweep from race_lengths and guards the graph's
    capacity at dispatch. Missing or invalid measurements keep stock.
    """
    if not samples or splits <= 0:
        return False
    for length, arms in samples.items():
        if not 0 < length <= splits * _TILE:
            return False
        stock = arms.get("stock", [])
        compact = arms.get("compact", [])
        if len(stock) < 3 or len(stock) != len(compact):
            return False
        if any(t <= 0 or not math.isfinite(t) for times in (stock, compact) for t in times):
            return False
        bound = 1.0 - _MARGIN
        if median(compact) >= bound * median(stock):
            return False
        # Ratios cancel clock drift shared by a pair. Require three quarters
        # of pairs to win and leave one median absolute deviation of headroom.
        ratios = [c / s for c, s in zip(compact, stock, strict=True)]
        if 4 * sum(r < bound for r in ratios) < 3 * len(ratios):
            return False
        center = median(ratios)
        if center + median(abs(r - center) for r in ratios) >= bound:
            return False
    return True
