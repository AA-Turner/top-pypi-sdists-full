# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Portable pure-Triton paged-KV attention kernels (NVIDIA CUDA + AMD ROCm).

Zero CUDA C++ / ``nvcc`` / engine-specific dependencies — relies solely on
Triton and PyTorch. Operates on general strided 4D ``k_cache`` and ``v_cache``
tensors of logical shape ``(num_blocks, block_size, num_kv_heads, head_dim)``,
making it directly usable with zero copies across:

- ``arbi-serve`` 5D NHD slab ``(num_pages, 2, page_size, H_kv, D)`` via
  ``k_cache=kv_5d[:, 0], v_cache=kv_5d[:, 1]``;
- vLLM 5D ``(2, num_blocks, block_size, H_kv, D)`` via
  ``k_cache=kv_cache[0], v_cache=kv_cache[1]``;
- SGLang / separate contiguous ``(num_blocks, block_size, H_kv, D)`` or
  transposed HND ``(num_blocks, H_kv, block_size, D).transpose(1, 2)``.

Public API:
  1. :func:`scatter_kv_triton` — fused K/V scatter skipping negative padding
     slots on-device (zero host sync, 100% CUDA/HIP-graph capturable).
  2. :func:`paged_decode_triton` — Flash-Decoding with a 1-launch direct-output
     fast-path when ``num_splits == 1`` and two-stage Split-K when
     ``num_splits > 1``, supporting native GQA, sliding-window masking,
     per-head learned attention sinks, arbitrary ``head_dim`` up to 512+, and
     zero host sync (100% CUDA/HIP-graph capturable).
  3. :func:`paged_prefill_triton` — tiled online FlashAttention for prefill,
     chunked prefill, non-causal attention, and MTP chain verify with
     bottom-right causal alignment, sliding-window masking, GQA, arbitrary
     ``head_dim``, and per-head learned attention sinks.
"""

from __future__ import annotations

import torch
import triton

from tkv.kernels.triton_paged_kernels import (
    _paged_decode_gqa_stage1_kernel,
    _paged_decode_stage1_kernel,
    _paged_decode_stage2_kernel,
    _paged_prefill_kernel,
    _scatter_kv_kernel,
)

__all__ = [
    "scatter_kv_triton",
    "paged_decode_triton",
    "paged_prefill_triton",
]


def _rocm_safe_stages(n: int) -> int:
    """Clamp Triton software-pipelining stages on ROCm/HIP to avoid LDS overflow."""
    return 1 if getattr(torch.version, "hip", None) is not None else int(n)


def _validate_kv_caches(k_cache: torch.Tensor, v_cache: torch.Tensor) -> tuple[int, int, int]:
    """Validate 4D strided KV cache shapes and return ``(block_size, num_kv_heads, head_dim)``."""
    if k_cache.ndim != 4 or v_cache.ndim != 4:
        raise ValueError(
            "k_cache and v_cache must be 4D (num_blocks, block_size, num_kv_heads, head_dim), "
            f"got {k_cache.ndim}D and {v_cache.ndim}D"
        )
    if tuple(k_cache.shape) != tuple(v_cache.shape):
        raise ValueError(
            "k_cache and v_cache must have identical shapes, "
            f"got {tuple(k_cache.shape)} and {tuple(v_cache.shape)}"
        )
    return int(k_cache.shape[1]), int(k_cache.shape[2]), int(k_cache.shape[3])


def scatter_kv_triton(
    k_cache: torch.Tensor,
    v_cache: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    slot_mapping: torch.Tensor,
    num_tokens: int | None = None,
    page_size: int | None = None,
) -> None:
    """Scatter ``k[:num_tokens]`` and ``v[:num_tokens]`` into strided 4D KV caches.

    Skips negative padding slots (``slot < 0``) on-device with zero host sync,
    making this 100% CUDA/HIP-graph capturable.

    Args:
        k_cache: ``(num_blocks, block_size, num_kv_heads, head_dim)`` key cache
            (arbitrary strides).
        v_cache: ``(num_blocks, block_size, num_kv_heads, head_dim)`` value
            cache (arbitrary strides).
        k: ``(>= num_tokens, num_kv_heads, head_dim)`` key tensor.
        v: ``(>= num_tokens, num_kv_heads, head_dim)`` value tensor.
        slot_mapping: ``(>= num_tokens,)`` int32/int64 flat token slot indices.
        num_tokens: Number of leading tokens to scatter (defaults to ``k.shape[0]``).
        page_size: Optional override check for token slots per block (defaults to
            ``k_cache.shape[1]``).
    """
    block_size, num_kv_heads, head_dim = _validate_kv_caches(k_cache, v_cache)
    if page_size is not None and int(page_size) != block_size:
        raise ValueError(f"page_size ({page_size}) does not match k_cache.shape[1] ({block_size})")

    n_tok = int(k.shape[0]) if num_tokens is None else int(num_tokens)
    if n_tok <= 0:
        return

    block_d = max(16, triton.next_power_of_2(head_dim))
    num_warps = 8 if block_d >= 512 else 4

    grid = (n_tok, num_kv_heads)
    _scatter_kv_kernel[grid](
        k_cache,
        v_cache,
        k,
        v,
        slot_mapping,
        k_cache.stride(0),
        k_cache.stride(1),
        k_cache.stride(2),
        k_cache.stride(3),
        v_cache.stride(0),
        v_cache.stride(1),
        v_cache.stride(2),
        v_cache.stride(3),
        k.stride(0),
        k.stride(1),
        k.stride(2),
        v.stride(0),
        v.stride(1),
        v.stride(2),
        slot_mapping.stride(0),
        block_size,
        HEAD_DIM=head_dim,
        BLOCK_D=block_d,
        num_warps=num_warps,
    )


def paged_decode_triton(
    q: torch.Tensor,
    k_cache: torch.Tensor,
    v_cache: torch.Tensor,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    output: torch.Tensor,
    mid_out: torch.Tensor | None = None,
    mid_lse: torch.Tensor | None = None,
    *,
    scale: float,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
    num_splits: int = 1,
) -> None:
    """Flash-Decoding over general strided 4D paged K/V caches.

    When ``num_splits == 1``, runs a single-stage (1-launch) direct-output fast
    path that folds optional ``attn_sink`` and writes directly to ``output``
    without touching ``mid_out``/``mid_lse`` or launching Stage 2. When
    ``num_splits > 1``, runs two-stage Split-K Flash-Decoding.

    Zero host sync (reads ``seq_lens`` and ``block_table`` directly on-device),
    making both paths 100% CUDA/HIP-graph capturable.

    Args:
        q: ``(B, H_q, D)`` query tensor.
        k_cache: ``(num_blocks, block_size, H_kv, D)`` paged key cache.
        v_cache: ``(num_blocks, block_size, H_kv, D)`` paged value cache.
        block_table: ``(>= B, max_blocks)`` int32/int64 physical block table.
        seq_lens: ``(B,)`` int32/int64 KV sequence lengths.
        output: ``(B, H_q, D)`` destination tensor.
        mid_out: ``(>= B, >= H_q, >= num_splits, >= D)`` fp32 split-K scratch
            (optional when ``num_splits == 1``).
        mid_lse: ``(>= B, >= H_q, >= num_splits)`` fp32 split-K LSE scratch
            (optional when ``num_splits == 1``).
        scale: Attention softmax scale (typically ``1 / sqrt(D)``).
        sliding_window: Window size (``<= 0`` disables sliding window).
        attn_sink: Optional ``(H_q,)`` fp32 per-head learned sink logits.
        num_splits: Number of KV splits along the block dimension (``>= 1``).
    """
    page_size, num_kv_heads, head_dim = _validate_kv_caches(k_cache, v_cache)
    batch_size = int(seq_lens.shape[0])
    if batch_size <= 0:
        return

    num_heads = int(q.shape[1])
    if num_heads % num_kv_heads != 0:
        raise ValueError(
            f"num_heads ({num_heads}) must be divisible by num_kv_heads ({num_kv_heads})"
        )
    gqa_ratio = num_heads // num_kv_heads
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0
    splits = max(1, int(num_splits))
    single_stage = splits == 1
    has_sink = attn_sink is not None

    if not single_stage and (mid_out is None or mid_lse is None):
        raise ValueError("paged_decode_triton requires mid_out and mid_lse when num_splits > 1")

    mo_arg = mid_out if mid_out is not None else output
    ml_arg = mid_lse if mid_lse is not None else seq_lens
    mo_s0, mo_s1, mo_s2, mo_s3 = (
        (mid_out.stride(0), mid_out.stride(1), mid_out.stride(2), mid_out.stride(3))
        if mid_out is not None
        else (0, 0, 0, 0)
    )
    ml_s0, ml_s1, ml_s2 = (
        (mid_lse.stride(0), mid_lse.stride(1), mid_lse.stride(2))
        if mid_lse is not None
        else (0, 0, 0)
    )
    sink_ptr = attn_sink if has_sink else output

    block_d = max(16, triton.next_power_of_2(head_dim))
    use_gqa_tc = 2 <= gqa_ratio <= 16 and block_d <= 256
    if use_gqa_tc:
        block_g = 16
        if block_d >= 256:
            block_n = min(max(16, triton.next_power_of_2(page_size)), 32)
            num_stages_s1 = _rocm_safe_stages(2)
        else:
            block_n = min(max(16, triton.next_power_of_2(page_size)), 64)
            num_stages_s1 = _rocm_safe_stages(2)
        grid_s1 = (batch_size, num_kv_heads, splits)
        _paged_decode_gqa_stage1_kernel[grid_s1](
            q,
            k_cache,
            v_cache,
            block_table,
            seq_lens,
            mo_arg,
            ml_arg,
            sink_ptr,
            output,
            float(scale),
            q.stride(0),
            q.stride(1),
            q.stride(2),
            k_cache.stride(0),
            k_cache.stride(1),
            k_cache.stride(2),
            k_cache.stride(3),
            v_cache.stride(0),
            v_cache.stride(1),
            v_cache.stride(2),
            v_cache.stride(3),
            block_table.stride(0),
            block_table.stride(1),
            seq_lens.stride(0),
            mo_s0,
            mo_s1,
            mo_s2,
            mo_s3,
            ml_s0,
            ml_s1,
            ml_s2,
            output.stride(0),
            output.stride(1),
            output.stride(2),
            splits,
            GQA_RATIO=gqa_ratio,
            BLOCK_G=block_g,
            PAGE_SIZE=page_size,
            HEAD_DIM=head_dim,
            BLOCK_D=block_d,
            BLOCK_N=block_n,
            SLIDING_WINDOW=win,
            SINGLE_STAGE=single_stage,
            HAS_SINK=single_stage and has_sink,
            num_warps=4,
            num_stages=num_stages_s1,
        )
    else:
        if block_d >= 512:
            block_n = min(max(16, triton.next_power_of_2(page_size)), 16)
            num_warps_s1 = 4
        elif block_d >= 256:
            block_n = min(max(16, triton.next_power_of_2(page_size)), 32)
            num_warps_s1 = 4
        else:
            block_n = min(max(16, triton.next_power_of_2(page_size)), 64)
            num_warps_s1 = 4

        grid_s1 = (batch_size, num_heads, splits)
        _paged_decode_stage1_kernel[grid_s1](
            q,
            k_cache,
            v_cache,
            block_table,
            seq_lens,
            mo_arg,
            ml_arg,
            sink_ptr,
            output,
            float(scale),
            q.stride(0),
            q.stride(1),
            q.stride(2),
            k_cache.stride(0),
            k_cache.stride(1),
            k_cache.stride(2),
            k_cache.stride(3),
            v_cache.stride(0),
            v_cache.stride(1),
            v_cache.stride(2),
            v_cache.stride(3),
            block_table.stride(0),
            block_table.stride(1),
            seq_lens.stride(0),
            mo_s0,
            mo_s1,
            mo_s2,
            mo_s3,
            ml_s0,
            ml_s1,
            ml_s2,
            output.stride(0),
            output.stride(1),
            output.stride(2),
            splits,
            GQA_RATIO=gqa_ratio,
            PAGE_SIZE=page_size,
            HEAD_DIM=head_dim,
            BLOCK_D=block_d,
            BLOCK_N=block_n,
            SLIDING_WINDOW=win,
            SINGLE_STAGE=single_stage,
            HAS_SINK=single_stage and has_sink,
            num_warps=num_warps_s1,
        )

    if single_stage:
        return

    assert mid_out is not None and mid_lse is not None
    # Size BLOCK_S from the persistent scratch capacity so Stage 2 compiles once
    # across warmup and CUDA-graph capture even when num_splits varies.
    max_splits_cap = max(splits, int(mid_lse.shape[2]))
    block_s = max(1, triton.next_power_of_2(max_splits_cap))
    num_warps_s2 = 8 if block_d >= 512 else 4

    grid_s2 = (batch_size, num_heads)
    _paged_decode_stage2_kernel[grid_s2](
        mid_out,
        mid_lse,
        sink_ptr,
        output,
        mid_out.stride(0),
        mid_out.stride(1),
        mid_out.stride(2),
        mid_out.stride(3),
        mid_lse.stride(0),
        mid_lse.stride(1),
        mid_lse.stride(2),
        output.stride(0),
        output.stride(1),
        output.stride(2),
        splits,
        HEAD_DIM=head_dim,
        BLOCK_D=block_d,
        BLOCK_S=block_s,
        HAS_SINK=has_sink,
        num_warps=num_warps_s2,
    )


def paged_prefill_triton(
    q: torch.Tensor,
    k_cache: torch.Tensor,
    v_cache: torch.Tensor,
    cu_seqlens_q: torch.Tensor | None,
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    output: torch.Tensor,
    *,
    scale: float,
    max_query_len: int,
    causal: bool = True,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
    uniform_q_len: int = 0,
) -> None:
    """Tiled online FlashAttention over general strided 4D paged K/V caches.

    Handles full prefill, chunked prefill, non-causal attention, and MTP chain
    verify with bottom-right causal alignment and zero host sync.

    Args:
        q: ``(total_q_tokens, H_q, D)`` packed query tensor.
        k_cache: ``(num_blocks, block_size, H_kv, D)`` paged key cache.
        v_cache: ``(num_blocks, block_size, H_kv, D)`` paged value cache.
        cu_seqlens_q: ``(B + 1,)`` int32/int64 cumulative query lengths (or
            ``None`` when ``uniform_q_len > 0``).
        seq_lens: ``(B,)`` int32/int64 total KV sequence lengths.
        block_table: ``(>= B, max_blocks)`` int32/int64 physical block table.
        output: ``(total_q_tokens, H_q, D)`` destination tensor.
        scale: Attention softmax scale.
        max_query_len: Upper bound on per-sequence query length (Python int).
        causal: Whether to apply bottom-right causal masking.
        sliding_window: Window size (``<= 0`` disables sliding window).
        attn_sink: Optional ``(H_q,)`` fp32 per-head learned sink logits.
        uniform_q_len: If ``> 0``, every sequence in the batch has this exact
            query length (skips ``cu_seqlens_q`` loads for CUDA-graph MTP).
    """
    page_size, num_kv_heads, head_dim = _validate_kv_caches(k_cache, v_cache)
    batch_size = int(seq_lens.shape[0])
    max_q = int(max_query_len)
    if batch_size <= 0 or max_q <= 0:
        return

    num_heads = int(q.shape[1])
    if num_heads % num_kv_heads != 0:
        raise ValueError(
            f"num_heads ({num_heads}) must be divisible by num_kv_heads ({num_kv_heads})"
        )
    gqa_ratio = num_heads // num_kv_heads
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0

    block_d = max(16, triton.next_power_of_2(head_dim))
    if block_d >= 512:
        block_m = 16
        block_n = 16
        num_warps = 4
        num_stages = _rocm_safe_stages(2)
    elif block_d >= 256:
        block_m = 16 if max_q <= 16 else 32
        block_n = min(max(16, triton.next_power_of_2(page_size)), 32)
        num_warps = 4
        num_stages = _rocm_safe_stages(2)
    else:
        if max_q >= 256:
            block_m = 128
            block_n = min(max(16, triton.next_power_of_2(page_size)), 64)
            num_warps = 8
            num_stages = _rocm_safe_stages(3)
        elif max_q > 32:
            block_m = 64
            block_n = min(max(16, triton.next_power_of_2(page_size)), 64)
            num_warps = 4
            num_stages = _rocm_safe_stages(3)
        else:
            block_m = 16 if max_q <= 16 else 32
            block_n = min(max(16, triton.next_power_of_2(page_size)), 64)
            num_warps = 4
            num_stages = _rocm_safe_stages(2)

    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else seq_lens
    u_q = max(0, int(uniform_q_len))
    cu_q_ptr = seq_lens if (u_q > 0 or cu_seqlens_q is None) else cu_seqlens_q

    grid = (triton.cdiv(max_q, block_m), batch_size, num_heads)
    _paged_prefill_kernel[grid](
        q,
        k_cache,
        v_cache,
        cu_q_ptr,
        seq_lens,
        block_table,
        sink_ptr,
        output,
        float(scale),
        q.stride(0),
        q.stride(1),
        q.stride(2),
        k_cache.stride(0),
        k_cache.stride(1),
        k_cache.stride(2),
        k_cache.stride(3),
        v_cache.stride(0),
        v_cache.stride(1),
        v_cache.stride(2),
        v_cache.stride(3),
        cu_q_ptr.stride(0),
        seq_lens.stride(0),
        block_table.stride(0),
        block_table.stride(1),
        output.stride(0),
        output.stride(1),
        output.stride(2),
        GQA_RATIO=gqa_ratio,
        PAGE_SIZE=page_size,
        HEAD_DIM=head_dim,
        BLOCK_M=block_m,
        BLOCK_N=block_n,
        BLOCK_D=block_d,
        CAUSAL=bool(causal),
        SLIDING_WINDOW=win,
        HAS_SINK=has_sink,
        UNIFORM_Q_LEN=u_q,
        num_warps=num_warps,
        num_stages=num_stages,
    )
