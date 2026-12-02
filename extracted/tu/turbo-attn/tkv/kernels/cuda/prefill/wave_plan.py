# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Selects a prefill layout plan using estimated launch costs."

from __future__ import annotations

import heapq
from collections.abc import Sequence
from dataclasses import dataclass

#: Plan names, also the probe arms' pins (``tile["wave_plan"]``).
NARROW, WIDE, COMPOSED = "narrow", "wide", "composed"
PLANS = (NARROW, WIDE, COMPOSED)


@dataclass(frozen=True)
class WaveCosts:
    """One build's pricing: measured per-tile ``a`` and per-CTA ``b`` (us) and
    its resident CTAs per SM."""

    per_tile: float
    per_cta: float
    ctas_per_sm: int

    def time(self, m_tiles: Sequence[int], items_per_mb: int, sms: int) -> float:
        """Makespan of a launch of the m-blocks ``m_tiles`` (key tiles each, in
        hand-out order), ``items_per_mb`` CTAs per m-block, on this build's slots."""
        if not m_tiles:
            return 0.0
        slots = max(1, int(sms) * max(1, int(self.ctas_per_sm)))
        free = [0.0] * slots  # a heap of the times each slot frees
        end = 0.0
        for t in m_tiles:
            cost = self.per_cta + self.per_tile * max(0, int(t))
            for _ in range(max(1, int(items_per_mb))):
                done = heapq.heappop(free) + cost
                heapq.heappush(free, done)
                end = max(end, done)
        return end


@dataclass(frozen=True)
class WavePlan:
    "Describes a layout plan and its predicted costs."

    kind: str
    wide_m_blocks: int = 0
    predicted_us: tuple[tuple[str, float], ...] = ()

    def parts(self) -> tuple[tuple[bool, int], ...]:
        "Returns the plan's launches in execution order."
        if self.kind == COMPOSED:
            return ((True, self.wide_m_blocks), (False, -self.wide_m_blocks))
        return ((self.kind == WIDE, 0),)


def composed_wide_m_blocks(m_blocks: int, items_per_mb: int, wide_slots: int) -> int:
    "Returns the number of m-blocks assigned to WIDE in a composed plan."
    m, ipm, slots = int(m_blocks), max(1, int(items_per_mb)), max(1, int(wide_slots))
    f = (m * ipm // slots) * slots // ipm
    return f if 0 < f < m else 0


def choose_wave_plan(
    *,
    m_tiles: Sequence[int],
    items_per_mb: int,
    sms: int,
    narrow: WaveCosts,
    wide: WaveCosts,
) -> WavePlan:
    "Chooses the lowest-cost layout plan for the given grid."
    tiles = list(m_tiles)
    m, ipm = len(tiles), max(1, int(items_per_mb))
    wide_slots = int(sms) * max(1, int(wide.ctas_per_sm))
    opts = [(NARROW, narrow.time(tiles, ipm, sms), 0)]
    # A WIDE grid runs alone only in whole WIDE waves: a part-empty last wave
    # leaves its SMs one CTA, half the rows the wave was priced at, which a
    # per-CTA price cannot see (and the cost measurement cannot resolve the
    # few percent it decides). A grid that is not whole waves is composed.
    if (m * ipm) % wide_slots == 0:
        opts.append((WIDE, wide.time(tiles, ipm, sms), 0))
    f = composed_wide_m_blocks(m, ipm, wide_slots)
    if f:
        t = wide.time(tiles[:f], ipm, sms) + narrow.time(tiles[f:], ipm, sms) + narrow.per_cta
        opts.append((COMPOSED, t, f))
    best = min(opts, key=lambda o: o[1])  # min keeps the first of equal times
    return WavePlan(
        kind=best[0],
        wide_m_blocks=best[2],
        predicted_us=tuple((name, round(t, 3)) for name, t, _ in opts),
    )


def m_block_tiles(
    *,
    total_q: int,
    gqa: int,
    tile_m: int,
    tile_n: int,
    keys: int,
    causal: bool,
    window_left: int = -1,
    kv_lo: int = 0,
    kv_hi: int = 0,
    splits: int = 1,
) -> list[int]:
    "Returns key-tile counts for each m-block in launch order."
    q0 = int(keys) - int(total_q)
    m = -(-int(total_q) * int(gqa) // int(tile_m))
    end = int(kv_hi) if int(kv_hi) > 0 else int(keys)
    out = []
    for fm in range(m):
        r0 = (m - 1 - fm) * int(tile_m)
        t_first = r0 // int(gqa)
        t_last = min(int(total_q), -(-(r0 + int(tile_m)) // int(gqa)))
        hi = min(end, q0 + t_last if causal else int(keys))
        lo = int(kv_lo)
        if int(window_left) >= 0:
            lo = max(lo, q0 + t_first - int(window_left))
        tiles = max(0, -(-hi // int(tile_n)) - max(0, lo) // int(tile_n))
        out.append(-(-tiles // max(1, int(splits))))
    return out


__all__ = [
    "COMPOSED",
    "NARROW",
    "PLANS",
    "WIDE",
    "WaveCosts",
    "WavePlan",
    "choose_wave_plan",
    "composed_wide_m_blocks",
    "m_block_tiles",
]
