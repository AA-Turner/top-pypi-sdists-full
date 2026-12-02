# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Load cached and fresh K/V rows into shared memory for hybrid prefill."
# INVARIANT: do NOT add `from __future__ import annotations` — it turns
# all type annotations into strings, which breaks CuTeDSL's @cute.struct
# metaclass (it validates field annotations as real type objects, not
# strings).

import cutlass
import cutlass.cute as cute
from cutlass import Int32, const_expr

from tkv.kernels.loaders.tkv import (
    _resolve_kv_row,
    tkv_dequant_chunk,
    tkv_zero_chunk,
)


@cute.jit
def _hybrid_past_row(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    ni: cutlass.Constexpr,
    write_stage: Int32,
    safe_n: Int32,
    packed_u32_4d: cute.Tensor,
    norms_3d: cute.Tensor,
    centroids: cute.Tensor,
    kv_head_idx: Int32,
    batch_idx: Int32,
    bw: cutlass.Constexpr,
    offset_k: Int32,
    page_table_2d: cute.Tensor | None,
    batch_idx_real: Int32,
    # Group-2 VQ codec: see tkv.kernels.loaders.tkv._vq2_pair_index for the
    # shared pair-field extraction (this is the fresh-diagonal seam's copy of
    # the same past-side dequant).
    vq_mode: cutlass.Constexpr = False,
    pred_d: cute.Tensor | None = None,
    words=None,
):
    """One PAST row: the TKV inline-dequant d-loop (tkv_fill body)."""
    d_iters = cute.size(tKsK, mode=[2])
    _row0, _row1 = _resolve_kv_row(
        kernel_self, safe_n, batch_idx, offset_k, page_table_2d, batch_idx_real, src=packed_u32_4d
    )
    norm = norms_3d[_row0, _row1, kv_head_idx].to(cutlass.Float32)
    for di in cutlass.range_constexpr(d_iters):
        d_global = tKcK[0, ni, di][1]
        _pw = None
        if const_expr(words is not None and bw == 4):
            _pw = words[ni * d_iters + di]
        if const_expr(pred_d is not None):
            if pred_d[0, ni, di]:
                tkv_dequant_chunk(
                    kernel_self,
                    tKsK,
                    ni,
                    di,
                    write_stage,
                    packed_u32_4d,
                    _row0,
                    _row1,
                    kv_head_idx,
                    d_global,
                    norm,
                    centroids,
                    bw,
                    vq_mode,
                    word=_pw,
                )
            else:
                tkv_zero_chunk(kernel_self, tKsK, ni, di, write_stage)
        else:
            tkv_dequant_chunk(
                kernel_self,
                tKsK,
                ni,
                di,
                write_stage,
                packed_u32_4d,
                _row0,
                _row1,
                kv_head_idx,
                d_global,
                norm,
                centroids,
                bw,
                vq_mode,
                word=_pw,
            )


@cute.jit
def _hybrid_fresh_chunk(
    kernel_self,
    tKsK: cute.Tensor,
    ni: cutlass.Constexpr,
    di: cutlass.Constexpr,
    write_stage: Int32,
    kv_row: cute.Tensor,
    d_global: Int32,
):
    "Copy a chunk of a fresh K/V row into shared memory."
    vec = cute.size(tKsK, mode=[0])
    _rF = cute.make_rmem_tensor(vec, kernel_self.dtype)
    _src = cute.local_tile(kv_row, (vec,), (d_global // vec,))
    cute.autovec_copy(_src, _rF)
    # Source dtype equals the kernel dtype by dispatcher contract, so the
    # chunk goes back out as one vector store.
    tKsK[None, ni, di, write_stage].store(_rF.load())


@cute.jit
def _hybrid_fresh_row(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    ni: cutlass.Constexpr,
    write_stage: Int32,
    safe_n: Int32,
    fresh_kv_4d: cute.Tensor,
    fresh_off: Int32,
    fresh_last: Int32,
    kv_head_idx: Int32,
    pred_d: cute.Tensor | None = None,
):
    "Load one fresh K/V row into shared memory."
    d_iters = cute.size(tKsK, mode=[2])
    fresh_row = cutlass.max(cutlass.min(safe_n + fresh_off, fresh_last), Int32(0))
    _kv_row = fresh_kv_4d[0, fresh_row, kv_head_idx, None]
    for di in cutlass.range_constexpr(d_iters):
        d_global = tKcK[0, ni, di][1]
        if const_expr(pred_d is not None):
            if pred_d[0, ni, di]:
                _hybrid_fresh_chunk(kernel_self, tKsK, ni, di, write_stage, _kv_row, d_global)
            else:
                tkv_zero_chunk(kernel_self, tKsK, ni, di, write_stage)
        else:
            _hybrid_fresh_chunk(kernel_self, tKsK, ni, di, write_stage, _kv_row, d_global)


@cute.jit
def hybrid_fill(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    block: Int32,
    smem_pipe_write: Int32,
    seqlen: Int32,
    packed_u32_4d: cute.Tensor,  # flat: (B, S_kv, H_kv, pd/4) or paged: (NB, BS, H_kv, pd/4) int32
    norms_3d: cute.Tensor,  # flat: (B, S_kv, H_kv) or paged: (NB, BS, H_kv) bfloat16
    centroids: cute.Tensor,  # (n_centroids,) float32
    fresh_kv_4d: cute.Tensor,  # (1, total_fresh, H_kv, D) bf16/fp16, codec-rotated basis
    cached_len: Int32,  # per-seq past length (hoisted per-CTA scalar)
    fresh_off: Int32,  # cu_seqlens_q[b] - cached_len[b] (hoisted per-CTA scalar)
    fresh_last: Int32,  # total_fresh - 1 (hoisted per-CTA scalar)
    kv_head_idx: Int32,
    batch_idx: Int32,
    bw: cutlass.Constexpr = 4,
    offset_k: Int32 = 0,
    page_table_2d: cute.Tensor | None = None,
    batch_idx_real: Int32 = 0,
    vq_mode: cutlass.Constexpr = False,
    # Head-dim tail predicate — same contract as tkv_fill's ``pred_d``.
    pred_d: cute.Tensor | None = None,
    words=None,
):
    "Fill shared memory from cached or fresh K/V rows."
    write_stage = smem_pipe_write if const_expr(kernel_self.num_stages > 1) else 0

    n_iters = cute.size(tKsK, mode=[1])

    tile_lo = block * kernel_self.tile_n
    tile_hi = tile_lo + kernel_self.tile_n

    # Tile-level source split. Row clamp rationale (both sources): the
    # TQ/hybrid loader bypasses the tKpK predicate path, so out-of-range
    # tile columns (and varlen wasted-grid seqlen=0 CTAs) must be clamped
    # to a valid row before any direct indexing (see tkv_fill).
    #
    # Pure-past guard: every row's ``safe_n <= min(tile_hi - 1, seqlen - 1)
    # < cached_len``. Pure-current guard additionally needs
    # ``cached_len < seqlen`` so the upper clamp cannot land a row back
    # below the seam (and the seqlen=0 wasted-grid rows, where
    # cached_len == seqlen == 0, fall to the fresh loop via the clamp).
    if tile_hi <= cached_len:
        for ni in cutlass.range_constexpr(n_iters):
            n = tKcK[0, ni, 0][0]
            global_n = tile_lo + n
            safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
            _hybrid_past_row(
                kernel_self,
                tKsK,
                tKcK,
                ni,
                write_stage,
                safe_n,
                packed_u32_4d,
                norms_3d,
                centroids,
                kv_head_idx,
                batch_idx,
                bw,
                offset_k,
                page_table_2d,
                batch_idx_real,
                vq_mode,
                pred_d,
                words=words,
            )
    elif tile_lo >= cached_len and cached_len < seqlen:
        for ni in cutlass.range_constexpr(n_iters):
            n = tKcK[0, ni, 0][0]
            global_n = tile_lo + n
            safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
            _hybrid_fresh_row(
                kernel_self,
                tKsK,
                tKcK,
                ni,
                write_stage,
                safe_n,
                fresh_kv_4d,
                fresh_off,
                fresh_last,
                kv_head_idx,
                pred_d,
            )
    else:
        # Seam-straddling tile (at most one per sequence) — and the
        # seqlen=0 wasted-grid CTAs when cached_len == 0.
        for ni in cutlass.range_constexpr(n_iters):
            n = tKcK[0, ni, 0][0]
            global_n = tile_lo + n
            safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
            if safe_n < cached_len:
                _hybrid_past_row(
                    kernel_self,
                    tKsK,
                    tKcK,
                    ni,
                    write_stage,
                    safe_n,
                    packed_u32_4d,
                    norms_3d,
                    centroids,
                    kv_head_idx,
                    batch_idx,
                    bw,
                    offset_k,
                    page_table_2d,
                    batch_idx_real,
                    vq_mode,
                    pred_d,
                    words=words,
                )
            else:
                _hybrid_fresh_row(
                    kernel_self,
                    tKsK,
                    tKcK,
                    ni,
                    write_stage,
                    safe_n,
                    fresh_kv_4d,
                    fresh_off,
                    fresh_last,
                    kv_head_idx,
                    pred_d,
                )
