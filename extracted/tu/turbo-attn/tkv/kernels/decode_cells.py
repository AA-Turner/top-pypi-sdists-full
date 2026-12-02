# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Which single-token decode kernel cells exist, per attention shape.

A cell is ``(tile_tokens, min_blocks_per_sm, hpw)``: one compiled decode module. This is knowledge of
the kernel family (what the dispatch can launch and what a bake must build), so it lives below the
runtime. The runtime's decode sweep (``tkv.runtime._autotune_ladder``) times these cells and holds
the state that picks among them; the bake planners (``decode_variant_grid``, ``precompile_bypass``)
read the same lists, so what a sweep can pick and what is built cannot drift.
"""

from __future__ import annotations

from tkv.kernels.turbo_attn_decode import (
    DECODE_HPW_MMA,
    DECODE_MMA_MIN_BLOCKS_PER_SM,
    LEGACY_MIN_BLOCKS_PER_SM,
    SHARED_TILE_TOKENS,
    SWEPT_MIN_BLOCKS_PER_SM,
    _resolve_use_nsmem,
    decode_hpw_override,
    decode_mma_allowed,
    resolve_decode_hpw,
    sm120_bypass_mma_spill_cell,
    swa_decode_variant_flags,
)

#: The no-table tensor-core pick's tile (the runtime's ``_static_mma_pick``); an untuned launch
#: names this cell, so a bake builds it.
STATIC_MMA_TILE_TOKENS = 16

#: The single-token decode's ``tile_tokens`` ladder — an ALIAS of
#: :data:`~tkv.kernels.turbo_attn_decode.SHARED_TILE_TOKENS`, not a second
#: list. Decode sweeps these widths either way; under
#: ``TKV_TILE_WIDTH_INVARIANT`` ``mtp_tile_tokens_candidates`` returns the
#: same constant, which is what lets a verify launch and the c=1 decode of
#: one token name one width. Two mirrored literals would let the ladders
#: drift disjoint, so this stays one object.
TILE_TOKENS = SHARED_TILE_TOKENS
# The SWA ladder's one SIMT cell runs at this fixed tile; its tensor-core
# cells sweep SWA_MMA_TILE_TOKENS.
SWA_TILE_TOKENS = 4
# __launch_bounds__ minBlocks: a register-pressure cliff whose sign flips
# with head_dim, so per-shape. Each value adds one .so per tile_tokens.
MIN_BLOCKS_PER_SM = SWEPT_MIN_BLOCKS_PER_SM
# The tensor-core body is timed at the kernel's own default only: its
# minBlocks hint moved no MiniCPM cell (4090, D=128 GQA 8, 35 cells) by more
# than 0.55%, and each value is one more .so per tile width to bake and time.
MMA_MIN_BLOCKS_PER_SM = (DECODE_MMA_MIN_BLOCKS_PER_SM,)
# Which SIMT cells a codec shape keeps beside the tensor-core body, per
# ``(vec_size, gqa_ratio)``. Those cells are timed only at that one
# short-context cell (above), and every other cell of every table picks among
# the tensor-core cells. So a SIMT cell that never wins there is a build no
# table can ever name: each costs one .so per width combo, rotation fusion,
# LSE and ring state in every bake (#1443 W5). A shape not listed here keeps
# every SIMT cell, so a new model is never worse than the full field.
# Measured per shape x ring on a 4090 and an RTX 4000 Ada (benchmarks: the
# production sweep with every candidate's timing dumped); a cell is kept if it
# is the best SIMT cell at batch 1, bucket 1024 for either ring state, or
# within 2% of it.
SIMT_KEEPERS: dict[tuple[int, int], tuple[tuple[int, int, int], ...]] = {
    # Measured 2026-10-03 on a 4090 (201 GPU1), every K/V width {2,4,8} x ring
    # {off, 128}: the smallest set whose best cell at batch 1, bucket 1024 is
    # within 1% of the full field's (worst loss in each comment).
    (8, 6): ((4, 0, 1), (16, 3, 1)),  # D=256 GQA 6 (Qwen3.8): worst 0.48%
    # D=256 GQA 4 (Qwen3.5): worst 0.13%. (8, 0, 1) stays because the shipped
    # 4090 table (vllm_qwen35_4090_tkv0641.json) picks it at a 1x1024 cell.
    (8, 4): ((8, 0, 1), (8, 3, 1), (16, 3, 1)),
    # D=128 GQA 8 (MiniCPM5): SIMT still wins 1x1024 at every width (by 22-34%
    # ring off, up to 159% ring on), so one SIMT cell stays: worst 0.04%.
    (4, 8): ((16, 3, 1),),
}
# Query heads per warp (TQ_DECODE_HPW). Like minBlocks an occupancy axis
# and bitwise inert: a CTA of 32 * gqa / hpw threads trades warps for
# registers, and which side wins moves with batch x context. Each value
# above 1 is crossed with its own, narrower tile ladder — the widths where
# it can win — because every width costs one .so per minBlocks hint and
# one cold-boot compile; ``benchmarks/bench_decode_dense_step.py --sweep``
# is what measures whether a width belongs on it.
#: DECODE_HPW_MMA (the tensor-core body) rides this axis at every width:
#: under it the width selects warps per CTA, not a tile.
HPW = (1, 2, DECODE_HPW_MMA)
HPW_TILE_TOKENS = (4, 8)
#: The sliding-window entry's tensor-core builds: the tile axis picks warps
#: per CTA (``tq_decode_mma_warps``). A window is a few hundred tokens, so
#: which CTA width fills the device moves with batch x KV heads; the hinted
#: builds (held to fewer registers) never won a cell, so only the unhinted
#: one is built. ``benchmarks/bench_decode_swa_mma.py`` measures both axes.
#: Width 2 is the head-dim-sliced walk (``tq_decode_mma_sliced``): the CTA's
#: warps share each sub-tile, one per 64 head dims, which is what a lone
#: sequence at few KV heads needs; a build it does not apply to runs one warp.
SWA_MMA_TILE_TOKENS = (2, *SHARED_TILE_TOKENS)
SWA_MMA_MIN_BLOCKS = (0,)


def decode_compile_axes(
    gqa_ratio: int,
    vec_size: int,
    *,
    loader_kind: str = "codec",
    arch: tuple[int, int] | None = None,
    emit_aging_scores: bool = False,
    fuse_q_rot: bool = False,
) -> list[tuple[int, int, int]]:
    "Return compile configurations the full-attention sweep can select for this shape."
    forced = decode_hpw_override()
    pool = (forced,) if forced else HPW
    if not decode_mma_allowed():
        pool = tuple(h for h in pool if h != DECODE_HPW_MMA) or (1,)
    use_nsmem = _resolve_use_nsmem(int(vec_size), None)
    out: list[tuple[int, int, int]] = []
    for h in pool:
        wide = h in (1, DECODE_HPW_MMA) or forced
        tiles = TILE_TOKENS if wide else HPW_TILE_TOKENS
        for tt in tiles:
            got = resolve_decode_hpw(
                h,
                int(gqa_ratio),
                tile_tokens=int(tt),
                use_nsmem=use_nsmem,
                emit_aging_scores=emit_aging_scores,
                loader_kind=loader_kind,
                vec_size=int(vec_size),
                fuse_q_rot=bool(fuse_q_rot),
            )
            if got != h and not forced:
                continue
            # On Blackwell, a one-warp (TT=4) D=256 bypass/MMA build spills
            # 8 bytes for every tested GQA shape (4/6/8) with CUDA 13.0.
            # It is not a useful autotune candidate: the adjacent two-warp
            # build is spill-free. Keep the codec arm and other architectures
            # on their measured ladders; the SM120 codegen gate covers this
            # loader-specific exclusion.
            if arch is not None and sm120_bypass_mma_spill_cell(
                arch,
                is_bypass=loader_kind == "bypass",
                head_dim=int(vec_size) * 32,
                gqa_ratio=int(gqa_ratio),
                tile_tokens=int(tt),
                hpw=int(got),
            ):
                continue
            mbs = MMA_MIN_BLOCKS_PER_SM if got == DECODE_HPW_MMA else MIN_BLOCKS_PER_SM
            for mb in mbs:
                cell = (int(tt), int(mb), int(got))
                if cell not in out:
                    out.append(cell)
    return _keep_winnable_simt(out, int(gqa_ratio), int(vec_size), loader_kind, forced)


def _keep_winnable_simt(
    cells: list[tuple[int, int, int]], gqa_ratio: int, vec_size: int, loader_kind: str, forced: int
) -> list[tuple[int, int, int]]:
    "Filter SIMT candidates according to measured keepers for this shape."
    keep = SIMT_KEEPERS.get((vec_size, gqa_ratio))
    if (
        keep is None
        or forced
        or loader_kind != "codec"
        or not any(h == DECODE_HPW_MMA for _tt, _mb, h in cells)
    ):
        return cells
    return [c for c in cells if c[2] == DECODE_HPW_MMA or c in keep]


def swa_compile_axes(
    gqa_ratio: int | None = None,
    vec_size: int | None = None,
    *,
    loader_kind: str = "codec",
) -> list[tuple[int, int, int]]:
    "Return compile configurations the sliding-window sweep can select for this shape."
    cands = [(SWA_TILE_TOKENS, LEGACY_MIN_BLOCKS_PER_SM, 1)] + [
        (int(tt), int(mb), DECODE_HPW_MMA)
        for tt in SWA_MMA_TILE_TOKENS
        for mb in SWA_MMA_MIN_BLOCKS
    ]
    if gqa_ratio is None or vec_size is None:
        return cands
    forced = decode_hpw_override()
    sh, _rc, _pf = swa_decode_variant_flags()
    out: list[tuple[int, int, int]] = []
    for tt, mb, h in cands:
        got = resolve_decode_hpw(
            h,
            int(gqa_ratio),
            tile_tokens=int(tt),
            use_nsmem=_resolve_use_nsmem(int(vec_size), None),
            emit_aging_scores=False,
            loader_kind=loader_kind,
            vec_size=int(vec_size),
            smem_half=sh,
        )
        if (got != h and not forced) or (tt < 4 and got != DECODE_HPW_MMA):
            continue
        if (tt, mb, got) not in out:
            out.append((tt, mb, got))
    return out


def untuned_ladder_cells() -> list[tuple[int, int, int]]:
    "The SIMT cells of the sweep's context-free ladder (no wrapper to read a shape from)."
    return [(tt, mb, 1) for tt in TILE_TOKENS for mb in MIN_BLOCKS_PER_SM]
