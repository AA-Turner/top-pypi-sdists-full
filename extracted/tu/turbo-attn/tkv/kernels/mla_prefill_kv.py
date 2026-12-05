# SPDX-License-Identifier: Apache-2.0
"""Materialize MLA's projected K/V and shared positional key in the prefill loader layout."""

from __future__ import annotations

import torch
import triton
import triton.language as tl


@triton.jit
def _prepare_mla_prefill_kv(
    projected,
    rope,
    key,
    value,
    nrows,
    p_token,
    p_head,
    p_lane: tl.constexpr,
    r_token,
    r_lane: tl.constexpr,
    HEADS: tl.constexpr,
    NOPE: tl.constexpr,
    ROPE: tl.constexpr,
    VALUE: tl.constexpr,
    BLOCK_ROWS: tl.constexpr,
    BLOCK_D: tl.constexpr,
):
    # One program spans neighboring (token, head) rows. Only RoPE uses a shared head.
    row = tl.program_id(0).to(tl.int64) * BLOCK_ROWS + tl.arange(0, BLOCK_ROWS)
    token = row // HEADS
    head = row % HEADS
    lane = tl.arange(0, BLOCK_D)
    valid = row[:, None] < nrows
    source = projected + (token * p_token + head * p_head)[:, None]
    k_nope = tl.load(source + lane[None, :] * p_lane, valid & (lane[None, :] < NOPE), other=0)
    k_pos = tl.load(
        rope + token[:, None] * r_token + (lane[None, :] - NOPE) * r_lane,
        valid & (lane[None, :] >= NOPE) & (lane[None, :] < NOPE + ROPE),
        other=0,
    )
    v = tl.load(source + (NOPE + lane[None, :]) * p_lane, valid & (lane[None, :] < VALUE), other=0)
    k = tl.where(
        lane[None, :] < NOPE, k_nope.to(key.dtype.element_ty), k_pos.to(key.dtype.element_ty)
    )
    out_idx = row[:, None] * (NOPE + ROPE) + lane[None, :]
    out_mask = valid & (lane[None, :] < NOPE + ROPE)
    tl.store(key + out_idx, k, out_mask)
    tl.store(value + out_idx, v.to(value.dtype.element_ty), out_mask)


def prepare_mla_prefill_kv(
    projected_kv: torch.Tensor,
    k_rope: torch.Tensor,
    nope_head_dim: int,
    *,
    dtype: torch.dtype,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Write contiguous `[1, tokens, heads, nope + rope]` K/V tensors in one kernel.

    `projected_kv` holds each head's concatenated non-positional key and value. The
    shared `[tokens, rope]` positional key may be a strided view into the latent cache.
    The value occupies its leading lanes and the remaining lanes are zero.
    """
    if projected_kv.ndim != 3 or k_rope.ndim != 2:
        raise ValueError(
            "expected projected_kv [tokens, heads, nope+value] and k_rope [tokens, rope]"
        )
    tokens, heads, width = projected_kv.shape
    if k_rope.shape[0] != tokens or heads < 1:
        raise ValueError(
            "projected_kv and k_rope need matching token counts and a positive head count"
        )
    if not projected_kv.is_cuda or projected_kv.device != k_rope.device:
        raise ValueError("projected_kv and k_rope must be on the same CUDA device")
    supported = (torch.float16, torch.bfloat16, torch.float32)
    if projected_kv.dtype not in supported or k_rope.dtype not in supported:
        raise TypeError("MLA prefill K/V inputs must be fp16, bf16, or fp32")
    if dtype not in (torch.float16, torch.bfloat16):
        raise TypeError("MLA prefill K/V output must be fp16 or bf16")
    rope_dim = k_rope.shape[1]
    head_dim = nope_head_dim + rope_dim
    v_dim = width - nope_head_dim
    if nope_head_dim <= 0 or rope_dim <= 0 or v_dim <= 0 or v_dim > head_dim:
        raise ValueError("invalid MLA head dimensions for a padded value and concatenated key")

    shape = (1, tokens, heads, head_dim)
    k = torch.empty(shape, dtype=dtype, device=projected_kv.device)
    v = torch.empty_like(k)
    if tokens:
        with torch.cuda.device(projected_kv.device):
            _prepare_mla_prefill_kv[(triton.cdiv(tokens * heads, 8),)](
                projected_kv,
                k_rope,
                k,
                v,
                tokens * heads,
                *projected_kv.stride(),
                *k_rope.stride(),
                heads,
                nope_head_dim,
                rope_dim,
                v_dim,
                BLOCK_ROWS=8,
                BLOCK_D=triton.next_power_of_2(head_dim),
            )
    return k, v
