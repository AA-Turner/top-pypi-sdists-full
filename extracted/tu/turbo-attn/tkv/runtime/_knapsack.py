# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Exact multiple-choice knapsack for per-slot KV widths."

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence

import numpy as np

Slot = tuple[str, str]


def additive_knapsack(
    *,
    slots: Sequence[Slot],
    alphabet: Sequence[int],
    delta: Mapping[Slot, Mapping[int, float]],
    cost: Callable[[Slot, int], int],
    budget_bytes: int,
    base_bytes_excluded: int = 0,
) -> tuple[dict[Slot, int], float]:
    "Find the minimum-cost admissible slot-width allocation within a byte budget. Raises ValueError if no allocation fits."
    budget = budget_bytes - base_bytes_excluded
    costs = {(s, w): int(cost(s, w)) for s in slots for w in alphabet if w in delta[s]}
    g = 0
    for c in costs.values():
        g = math.gcd(g, c)
    g = g or 1
    cap = budget // g
    if cap < 0:
        raise ValueError("the fixed per-token overhead alone exceeds the budget")
    n = len(slots)
    # best[i][b] = min objective over the first i slots at exactly b byte units
    best = np.full((n + 1, cap + 1), float("inf"))
    choice = np.zeros((n + 1, cap + 1), dtype=np.int16)
    best[0, 0] = 0.0
    for i, s in enumerate(slots):
        for w in alphabet:
            if w not in delta[s]:
                continue
            c = costs[(s, w)] // g
            if c > cap:
                continue
            cand = best[i, : cap + 1 - c] + float(delta[s][w])
            better = cand < best[i + 1, c:]
            best[i + 1, c:][better] = cand[better]
            choice[i + 1, c:][better] = w
    b = int(np.argmin(best[n]))
    if not np.isfinite(best[n, b]):
        raise ValueError("no admissible allocation fits the budget")
    obj = float(best[n, b])
    widths: dict[Slot, int] = {}
    for i in range(n, 0, -1):
        w = int(choice[i, b])
        widths[slots[i - 1]] = w
        b -= costs[(slots[i - 1], w)] // g
    return widths, obj
