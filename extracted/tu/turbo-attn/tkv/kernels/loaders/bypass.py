# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Loads raw bf16/fp16 KV data into shared memory."
# INVARIANT: do NOT add `from __future__ import annotations` — turning
# annotations into strings breaks CuTeDSL's @cute.struct metaclass.

import cutlass
import cutlass.cute as cute
from cutlass import Int32, const_expr

from tkv.kernels.loaders.tkv import _resolve_kv_row
from tkv.kernels.loaders.tkv import kv_row as _kv_row


@cute.jit
def bypass_fill(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    block: Int32,
    smem_pipe_write: Int32,
    seqlen: Int32,
    kv_4d: cute.Tensor,  # flat: (B, S_kv, H_kv, D) or paged: (NB, BS, H_kv, D) bf16/fp16
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32 = 0,
    page_table_2d: cute.Tensor | None = None,
    batch_idx_real: Int32 = 0,
):
    "Fills shared memory with raw bf16/fp16 KV data."
    write_stage = smem_pipe_write if const_expr(kernel_self.num_stages > 1) else 0

    n_iters = cute.size(tKsK, mode=[1])
    d_iters = cute.size(tKsK, mode=[2])
    vec = cute.size(tKsK, mode=[0])
    assert vec * kernel_self.dtype.width == 128, (
        f"bypass_fill assumes 128-bit value chunks, got vec={vec} x {kernel_self.dtype.width}-bit"
    )
    # The SMEM tile spans tile_hdim / tile_hdimv, which the kernel pads
    # up to a multiple of 16; ``kv_4d``'s head-dim axis carries the
    # unpadded value. Columns in [head_dim, tile_hdim) have no source
    # element: read them and the gather walks into the next KV head (or
    # past the tensor on the last one).
    d_limit = cute.size(kv_4d, mode=[3])
    hdim_tail: cutlass.Constexpr = kernel_self.check_hdim_oob or kernel_self.check_hdim_v_oob

    for ni in cutlass.range_constexpr(n_iters):
        n = tKcK[0, ni, 0][0]
        global_n = block * kernel_self.tile_n + n
        # See tkv_fill for the rationale on the lower clamp — varlen
        # seqlen=0 CTAs would otherwise step negative because we bypass
        # the tKpK predicate path.
        safe_n = cutlass.max(cutlass.min(global_n, seqlen - 1), Int32(0))
        _row0, _row1 = _resolve_kv_row(
            kernel_self, safe_n, batch_idx, offset_k, page_table_2d, batch_idx_real, src=kv_4d
        )
        for di in cutlass.range_constexpr(d_iters):
            d_global = tKcK[0, ni, di][1]
            if const_expr(hdim_tail):
                for v in cutlass.range_constexpr(vec):
                    # Branchless: clamp the gather to the last real column
                    # (so no thread reads past the head), then scale the
                    # tail columns to zero. In-range elements round-trip
                    # bf16 -> f32 -> bf16 exactly, so the emitted values
                    # are bit-identical to the unpredicated body.
                    _d = d_global + v
                    _keep = cutlass.min(cutlass.max(d_limit - _d, Int32(0)), Int32(1))
                    _val = kv_4d[_row0, _row1, kv_head_idx, cutlass.min(_d, d_limit - 1)]
                    tKsK[v, ni, di, write_stage] = (
                        _val.to(cutlass.Float32) * _keep.to(cutlass.Float32)
                    ).to(kernel_self.dtype)
            else:
                for v in cutlass.range_constexpr(vec):
                    # Source is already in kernel dtype — no decode step.
                    # The outer .to(kernel_self.dtype) is a constexpr
                    # identity in that case but keeps the body
                    # robust if a caller passes fp16 source into a
                    # bf16 kernel (or vice versa).
                    val = kv_4d[_row0, _row1, kv_head_idx, d_global + v]
                    tKsK[v, ni, di, write_stage] = val.to(kernel_self.dtype)


@cute.jit
def bypass_fill_async(
    kernel_self,
    tKsK: cute.Tensor,
    tKcK: cute.Tensor,
    block: Int32,
    smem_pipe_write: Int32,
    seqlen: Int32,
    kv_4d: cute.Tensor,  # flat: (B, S_kv, H_kv, D) or paged: (NB, BS, H_kv, D) bf16/fp16
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32 = 0,
    page_table_2d: cute.Tensor | None = None,
    batch_idx_real: Int32 = 0,
):
    "Asynchronously copies raw bf16/fp16 KV data into shared memory. The caller handles copy synchronization."
    from cutlass.cute.nvgpu import cpasync as _cpasync

    from tkv.kernels.cute import assume_tensor_aligned

    # Make the 16B alignment of every row provable to the DSL so the
    # 128-bit cp.async atom is accepted: with D % 8 == 0 every stride
    # of the (B/NB, S/BS, H_kv, D) view is a multiple of 8 elements
    # (holds for all production layouts incl. the fused-slab views).
    kv_4d = assume_tensor_aligned(kv_4d)

    write_stage = smem_pipe_write if const_expr(kernel_self.num_stages > 1) else 0

    n_iters = cute.size(tKsK, mode=[1])
    d_iters = cute.size(tKsK, mode=[2])
    vec: cutlass.Constexpr = cute.size(tKsK, mode=[0])
    assert vec * kernel_self.dtype.width == 128, (
        f"bypass_fill_async assumes 128-bit value chunks, got vec={vec} "
        f"x {kernel_self.dtype.width}-bit"
    )

    atom_async = cute.make_copy_atom(
        _cpasync.CopyG2SOp(cache_mode=_cpasync.LoadCacheMode.GLOBAL),
        kernel_self.dtype,
        num_bits_per_copy=128,
    )

    # Head-dim tail. The SMEM tile spans tile_hdim / tile_hdimv (padded
    # up to a multiple of 16); ``kv_4d``'s head-dim axis carries the
    # unpadded value, so columns in [head_dim, tile_hdim) have no source
    # element and the chunk address walks into the next KV head — or past
    # the tensor on the last one. head_dim is a multiple of ``vec`` (the
    # dispatcher rejects anything else), so a chunk is either wholly in
    # range or wholly out: predicating the whole cp.async off zero-fills
    # the tail, which the QK contraction then reads as an exact zero.
    d_limit = cute.size(kv_4d, mode=[3])
    hdim_tail: cutlass.Constexpr = kernel_self.check_hdim_oob or kernel_self.check_hdim_v_oob
    if const_expr(hdim_tail):
        pred_d = cute.make_rmem_tensor(
            cute.make_layout((vec, (1,)), stride=(0, (0,))), cutlass.Boolean
        )

    for ni in cutlass.range_constexpr(n_iters):
        kv_row = _kv_row(
            kernel_self, block, tKcK[0, ni, 0][0], seqlen, kv_4d, kv_head_idx, batch_idx,
            offset_k, page_table_2d, batch_idx_real,
        )  # fmt: skip
        for di in cutlass.range_constexpr(d_iters):
            d_global = tKcK[0, ni, di][1]
            if const_expr(hdim_tail):
                d_safe = cutlass.min(d_global, d_limit - vec)
                src = cute.local_tile(kv_row, (vec,), (d_safe // vec,))
                pred_d[0, 0] = d_global < d_limit
                cute.copy(atom_async, src, tKsK[None, ni, di, write_stage], pred=pred_d)
            else:
                src = cute.local_tile(kv_row, (vec,), (d_global // vec,))
                cute.copy(atom_async, src, tKsK[None, ni, di, write_stage])
