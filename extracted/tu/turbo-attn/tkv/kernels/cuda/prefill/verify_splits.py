# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Determines KV split counts for MTP verify prefill launches."

from __future__ import annotations

import torch

# The Turbo prefill kernel's SMEM tile_n heuristic. The kernel stages bf16 K+V tiles in
# shared memory (≈ 2 * tile_n * head_dim * 2 bytes); above the head-dim
# knee tile_n is halved per head_dim doubling to keep the SMEM budget
# roughly constant.
PREFILL_TILE_N_BASE = 64
PREFILL_TILE_N_FLOOR = 16
PREFILL_SMEM_HEAD_DIM_KNEE = 128


def prefill_tile_n(head_dim: int) -> int:
    """SMEM-budget tile_n for the Turbo prefill kernel at ``head_dim``."""
    if head_dim <= PREFILL_SMEM_HEAD_DIM_KNEE:
        return PREFILL_TILE_N_BASE
    return max(
        PREFILL_TILE_N_FLOOR, PREFILL_TILE_N_BASE // (head_dim // PREFILL_SMEM_HEAD_DIM_KNEE)
    )


# ── MTP-verify split-KV grid sizing ───────────────────────────────────
#
# An MTP verify chunk is decode-shaped: block_m (= K+1) query rows per
# sequence against the full context. Under PackGQA a sequence's M extent is
# ``block_m * gqa_ratio`` rows — ceil of that over tile_m blocks, never shared
# with another sequence — so the unsplit Turbo prefill kernel's grid is
# ``ceil(block_m * gqa / tile_m) x H_kv x B`` CTAs. At B=1, H_kv=4 that is FOUR
# CTAs on a 128-SM device, which no amount of tensor-core throughput can
# rescue. Splitting the KV range restores the grid width; the partials
# are merged by ``tkv.kernels.cuda_fa4_split_combine``.
#
# Cap: partial-O traffic is linear in the split count
# (num_splits * total_q * H_q * D fp32 written and read back), so the
# ceiling trades grid width against the combine's bandwidth.

MTP_PREFILL_SPLITS_MAX = 64

#: tile_m the Turbo prefill dispatcher resolves for the served head-dim classes
#: (``_TILE_DEFAULTS_BY_CLASS`` is (64, ...) for every entry, and the
#: smem shrink loop floors tile_m at ``num_mma_warps * 16 == 64``). Used
#: only to size the split-KV grid; a wrong value costs grid width, never
#: correctness.
PREFILL_VERIFY_TILE_M = 64

#: Resident-CTA target as a multiple of the SM count. The split-KV Turbo prefill kernel's
#: CTA is smem-heavy (1 CTA/SM at D=256), so one wave is the goal.
MTP_PREFILL_WAVES = 1

SM_COUNT_CACHE: dict[int, int] = {}


def sm_count(device) -> int:
    """Multiprocessor count of ``device``, cached per index."""
    idx = device.index if getattr(device, "index", None) is not None else 0
    n = SM_COUNT_CACHE.get(idx)
    if n is None:
        n = int(torch.cuda.get_device_properties(idx).multi_processor_count)
        SM_COUNT_CACHE[idx] = n
    return n


def mtp_verify_closed_form_splits(
    *,
    num_seqs,
    block_m,
    gqa_ratio,
    num_kv_heads,
    tile_m,
    device,
    head_dim=0,
    sliding_window=0,
    spill=False,
) -> tuple[int, int, int]:
    """Returns the clamped MTP verify split count, base CTA count, and target CTA count.

    The count is the most splits whose grid fits the target waves; ``spill=True`` gives the fewest
    that reach it instead, whose grid may spill a partial wave (the sweep races both).
    """
    # A varlen m-block never spans two sequences, so each sequence carries its
    # own ceil(rows / tile_m) blocks: the flat ceil over the whole batch's rows
    # under-counts the grid once a sequence's rows leave a tile part-empty.
    m_blocks = max(1, int(num_seqs)) * max(1, -(-int(block_m) * int(gqa_ratio) // int(tile_m)))
    base_ctas = m_blocks * int(num_kv_heads)
    target = MTP_PREFILL_WAVES * sm_count(device)
    per = max(1, base_ctas)
    splits = max(1, -(-target // per) if spill else target // per)
    if int(sliding_window) > 0 and int(head_dim) > 0:
        # +1 for the straddle: the window's left edge lands mid-tile, so
        # the range covers one more tile than its token count divides into.
        tile_n = prefill_tile_n(int(head_dim))
        splits = min(splits, max(1, -(-(int(sliding_window) + int(block_m)) // tile_n) + 1))
    return max(1, min(splits, MTP_PREFILL_SPLITS_MAX)), base_ctas, target


#: Split counts the sweep times. Powers of two up to the picker's ceiling;
#: the shape's closed-form answer joins the ladder so the table can never
#: lose to the number it replaces.
VERIFY_SPLIT_CANDIDATES: tuple[int, ...] = (1, 2, 4, 8, 16, 32, 64)


def pool_arena_splits(splits: int, *, num_seqs: int, num_kv_heads: int, device) -> int:
    """Partials a pooled verify launch of ``splits`` CTAs per slot reserves.

    One sequence of a skewed batch can take most of the pool's
    ``num_seqs * splits`` CTAs, but never usefully more than one wave of the
    card's (one CTA per SM, ``num_kv_heads`` per split), so the reservation is
    the smallest of those and the ladder's ceiling, never below ``splits``: inside
    what ``split_demand.verify_split_demand`` reserves for the widest rung. ``splits`` itself when
    pooling is off or nothing is shared.
    """
    from tkv.config import tkv_flags

    splits = max(1, int(splits))
    if splits == 1 or int(num_seqs) <= 1 or not tkv_flags().mtp_prefill_split_pool:
        return splits
    from tkv.kernels.cuda.prefill import choice

    return choice.library().pooled_partials(
        splits, int(num_seqs), int(num_kv_heads), sm_count(device)
    )


def _pool_fit(live: list[int], cap: int, arena: int) -> int:
    "The smallest chunk whose takes ``ceil(t / chunk)`` fit ``cap`` with none past ``arena``."
    n_max, total = max(live), sum(live)
    lo = max(1, -(-n_max // max(1, arena)), -(-total // cap))
    hi = max(lo, min(n_max, -(-total // (cap - len(live)))) if cap > len(live) else n_max)
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(-(-t // mid) for t in live) <= cap:
            hi = mid
        else:
            lo = mid + 1
    return lo


def pool_chunks(
    tiles, rows, splits: int, arena_splits: int, wave: int | None = None, grid: int | None = None
) -> list[int]:
    """Key tiles per partial of each sequence of a pooled launch (0 for a dead one): the
    host mirror of ``ni8_pool_build`` in ``_turbo_attn_int8.cu``, for tests and receipts.

    ``tiles`` holds each sequence's walk in key tiles and ``rows`` its query rows. The
    full-block sequences (``rows == max(rows)``) pool ``min(splits, longest)`` CTAs each,
    cut to whole waves of ``wave`` CTAs per KV head, within the partials they alone would
    reserve, or keep their own ``ceil(t / splits)`` when that takes no more CTAs and no
    more whole waves of its longest CTA; the rest take the whole batch's pooled chunk (or the smallest coarser one
    that fits what is left of ``grid`` CTAs, within ``arena_splits``), or their own
    ``ceil(t / splits)`` when that is estimated to finish first.
    """
    tiles, rows = [int(t) for t in tiles], [int(r) for r in rows]
    splits, wave = max(1, int(splits)), int(wave or 0)
    grid = int(grid) if grid else len(tiles) * splits
    top = max(rows, default=0)
    full = [t for t, r in zip(tiles, rows, strict=True) if t > 0 and r == top]
    rest = [t for t, r in zip(tiles, rows, strict=True) if t > 0 and r != top]

    def wave_cap(live: int, per: int) -> int:
        cap = live * per
        if wave and cap > wave:
            cap = cap // wave * wave
        return max(cap, live)

    def fixed_takes(seqs: list[int]) -> int:
        return sum(-(-t // -(-t // splits)) for t in seqs)

    c_full = c_rest = used = 0
    full_fixed = False
    if full:
        pk = min(splits, max(full))
        c_full = _pool_fit(full, wave_cap(len(full), pk), min(int(arena_splits), len(full) * pk))
        used = sum(-(-t // c_full) for t in full)
        w = wave or grid
        c_fix = -(-max(full) // splits)
        n_fix = fixed_takes(full)
        if n_fix <= used and -(-n_fix // w) * c_fix <= -(-used // w) * c_full:
            full_fixed, c_full, used = True, c_fix, fixed_takes(full)
    if rest:
        every = full + rest
        c_rest = _pool_fit(every, wave_cap(len(every), splits), int(arena_splits))
        if sum(-(-t // c_rest) for t in rest) > grid - used:
            c_rest = _pool_fit(rest, grid - used, int(arena_splits))
        w = wave or grid
        busy = min(used, w)

        def finish(c: int, n: int) -> int:
            k0 = k1 = 1
            while (w - busy) * k0 + busy * max(0, (k0 * c - c_full) // c) < n:
                k0 += 1
            while (w - busy) * ((c_full + k1 * c) // c) + busy * k1 < n:
                k1 += 1
            return min(k0 * c, c_full + k1 * c)

        if finish(-(-max(rest) // splits), fixed_takes(rest)) <= finish(
            c_rest, sum(-(-t // c_rest) for t in rest)
        ):
            c_rest = 0
    own_full = 0 if full_fixed else c_full
    return [
        0 if t <= 0 else ((own_full if r == top else c_rest) or -(-t // splits))
        for t, r in zip(tiles, rows, strict=True)
    ]


def pool_chunk(tiles, splits: int, arena_splits: int, wave: int | None = None) -> int:
    """The longest chunk of a pooled launch whose sequences all carry a full block
    (:func:`pool_chunks`)."""
    return max(pool_chunks(tiles, [1] * len(tiles), splits, arena_splits, wave), default=0)
