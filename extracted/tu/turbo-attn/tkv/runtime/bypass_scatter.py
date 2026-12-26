# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Writes K and V token rows into a fused paged KV cache."

from __future__ import annotations

import torch

try:
    import triton
    import triton.language as tl
except ImportError:  # pragma: no cover - CPU-only installs
    triton = None


if triton is not None:
    # A step cut out of a longer one hands over the slots from its first token on, so their address
    # is 16-byte aligned or not by where the cut falls. A second form for that would compile on the
    # first request that needs it.
    @triton.jit(do_not_specialize_on_alignment=["slot_ptr"])
    def _bypass_scatter_kernel(
        k_ptr,
        v_ptr,
        slot_ptr,
        cache_ptr,
        k_row_stride,
        v_row_stride,
        page_stride,
        token_stride,
        page_size,
        num_slots,
        HD: tl.constexpr,
        HEAD_DIM: tl.constexpr,
        BLOCK: tl.constexpr,
    ):
        t = tl.program_id(0)
        h = tl.program_id(1)
        slot = tl.load(slot_ptr + t).to(tl.int64)
        # index_put_'s wrap of a negative index (Python floor division).
        slot = tl.where(slot < 0, slot + num_slots, slot)
        page = slot // page_size
        off = slot - page * page_size
        base = cache_ptr + page * page_stride + off * token_stride
        h_off = h * HEAD_DIM
        cols = tl.arange(0, BLOCK)
        m = cols < HEAD_DIM
        kk = tl.load(k_ptr + t * k_row_stride + h_off + cols, mask=m)
        vv = tl.load(v_ptr + t * v_row_stride + h_off + cols, mask=m)
        tl.store(base + h_off + cols, kk.to(cache_ptr.dtype.element_ty), mask=m)
        tl.store(base + HD + h_off + cols, vv.to(cache_ptr.dtype.element_ty), mask=m)


def bypass_scatter_serves(kv_cache: torch.Tensor, k: torch.Tensor, v: torch.Tensor) -> bool:
    "Whether the tensors and cache support bypass_scatter."
    if triton is None or not kv_cache.is_cuda:
        return False
    if kv_cache.dim() != 3 or kv_cache.stride(2) != 1:
        return False
    for x in (k, v):
        if x.dim() != 3 or x.stride(2) != 1 or x.stride(1) != x.shape[2]:
            return False
    return True


def bypass_scatter(
    kv_cache: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    slot_mapping: torch.Tensor,
    num_tokens: int,
    num_kv_heads: int,
    head_dim: int,
) -> None:
    "Writes K and V token rows into their slots in the fused KV cache."
    n = int(num_tokens)
    if n <= 0:
        return
    h = int(num_kv_heads)
    d = int(head_dim)
    hd = h * d
    _bypass_scatter_kernel[(n, h)](
        k,
        v,
        slot_mapping,
        kv_cache,
        k.stride(0),
        v.stride(0),
        kv_cache.stride(0),
        kv_cache.stride(1),
        int(kv_cache.shape[1]),
        int(kv_cache.shape[0]) * int(kv_cache.shape[1]),
        HD=hd,
        HEAD_DIM=d,
        BLOCK=triton.next_power_of_2(d),
    )
