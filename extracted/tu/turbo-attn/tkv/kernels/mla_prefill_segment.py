# SPDX-License-Identifier: Apache-2.0
"""Unfold a contiguous sequence of paged K4 MLA slots without materializing row indices."""

from __future__ import annotations

import torch
import triton
import triton.language as tl

from tkv.kernels.mla_geometry import supports_k4_latent


@triton.jit(do_not_specialize=["start"])
def _gather_k4_segment(
    cache,
    table,
    centroids,
    rotated,
    rope,
    start,
    PAGE: tl.constexpr,
    PAGE_STRIDE: tl.constexpr,
    SLOT: tl.constexpr,
    TABLE_STRIDE: tl.constexpr,
    NOPE: tl.constexpr,
    ROPE: tl.constexpr,
):
    row = tl.program_id(0)
    pos = row + start
    page = tl.load(table + (pos // PAGE) * TABLE_STRIDE).to(tl.int64)
    slot = cache + page * PAGE_STRIDE + (pos % PAGE) * SLOT
    half_cols = tl.arange(0, NOPE // 2)
    packed = tl.load(slot + half_cols)
    code = tl.interleave(packed & 15, (packed >> 4) & 15)
    cols = tl.arange(0, NOPE)
    scale_ptr = (slot + NOPE // 2).to(tl.pointer_type(tl.bfloat16))
    norm = tl.load(scale_ptr).to(tl.float32)
    tl.store(rotated + row * NOPE + cols, tl.load(centroids + code).to(tl.float32) * norm)
    r = tl.arange(0, ROPE)
    tl.store(rope + row * ROPE + r, tl.load(scale_ptr + 1 + r))


@triton.jit
def _scale_bf16(x, scales, y, NOPE: tl.constexpr):
    row = tl.program_id(0)
    cols = tl.arange(0, NOPE)
    tl.store(
        y + row * NOPE + cols,
        tl.load(x + row * NOPE + cols) * tl.load(scales + cols).to(tl.float32),
    )


def gather_k4_segment(cache, block_table, codec, start: int, length: int):
    """Return contiguous BF16 latent and RoPE tensors for one logical sequence segment."""
    nope, rope = int(codec._nope_dim), int(codec.rope_head_dim)
    layout = codec.shared_kv_slot_layout()
    if (
        not supports_k4_latent(codec._k_bw, nope, rope)
        or codec.norm_bytes != 2
        or cache.dtype != torch.uint8
        or cache.ndim != 3
        or cache.stride(2) != 1
        or cache.shape[2] != layout.slot_bytes
        or layout.k_packed_dim != nope // 2
        or cache.stride(1) % 2
        or cache.stride(0) % 2
        or block_table.ndim != 2
        or block_table.shape[0] != 1
        or block_table.dtype not in (torch.int32, torch.int64)
        or start < 0
        or length <= 0
        or start + length > block_table.shape[1] * cache.shape[1]
    ):
        raise ValueError("expected a valid single-sequence segment in a 512+64 K4 MLA cache")
    rotated = torch.empty((length, nope), dtype=torch.float32, device=cache.device)
    positional = torch.empty((length, rope), dtype=torch.bfloat16, device=cache.device)
    _gather_k4_segment[(length,)](
        cache,
        block_table,
        codec.k_centroids,
        rotated,
        positional,
        start,
        cache.shape[1],
        cache.stride(0),
        cache.stride(1),
        block_table.stride(1),
        nope,
        rope,
    )
    unrotated = torch.mm(rotated, codec.k_R_inv)
    latent = torch.empty_like(rotated, dtype=torch.bfloat16)
    _scale_bf16[(length,)](unrotated, codec.k_per_channel_scale, latent, nope)
    return latent, positional
