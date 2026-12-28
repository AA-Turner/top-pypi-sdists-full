# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Selects a prefill layout plan using estimated launch costs."

from __future__ import annotations

import ctypes
from collections.abc import Sequence
from dataclasses import dataclass

from tkv.kernels.cuda.prefill import choice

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
        tiles = choice.int64s(m_tiles)
        return choice.library().makespan(
            tiles, len(tiles), int(items_per_mb), int(sms), self._struct()
        )

    def _struct(self) -> choice.WaveCosts:
        return choice.WaveCosts(self.per_tile, self.per_cta, int(self.ctas_per_sm))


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
    return choice.library().composed_wide_m_blocks(
        int(m_blocks), int(items_per_mb), int(wide_slots)
    )


def choose_wave_plan(
    *,
    m_tiles: Sequence[int],
    items_per_mb: int,
    sms: int,
    narrow: WaveCosts,
    wide: WaveCosts,
) -> WavePlan:
    "Chooses the lowest-cost layout plan for the given grid."
    tiles, got = choice.int64s(m_tiles), choice.WavePlan()
    choice.library().waves(
        tiles, len(tiles), int(items_per_mb), int(sms), narrow._struct(), wide._struct(), got
    )
    return WavePlan(
        kind=PLANS[got.kind],
        wide_m_blocks=got.wide_m_blocks,
        predicted_us=tuple((PLANS[i], round(us, 3)) for i, us in enumerate(got.us) if us >= 0),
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
    ask = choice.Walk(
        int(total_q), int(gqa), int(keys), int(causal), int(window_left), int(kv_lo), int(kv_hi),
        int(splits), int(tile_m), int(tile_n),
    )  # fmt: skip
    n = -(-ask.total_q * ask.gqa // ask.tile_m)
    out = (ctypes.c_int64 * n)()
    if choice.library().m_block_tiles(ask, out, n) != n:
        raise RuntimeError(f"the grid of {total_q} rows does not hold {n} m-blocks")
    return list(out)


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
