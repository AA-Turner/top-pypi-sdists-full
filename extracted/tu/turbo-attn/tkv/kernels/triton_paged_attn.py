# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Pure-Triton compressed paged attention kernels over TKV's rotated KV slabs.

Decompresses 2..8-bit rotated Lloyd-Max KV caches **in registers** (zero
materialized bf16 cache, zero CUDA/``nvcc`` dependency) directly from TKV's
``uint8`` ``(num_pages, page_size, total_bytes)`` paged slab.

Kernels:
  1. ``triton_tkv_decode``: Two-stage Split-K Flash-Decoding with GQA-grouped
     Tensor-Core Stage 1 (4x-8x less compressed KV HBM traffic), per-Q-head
     fallback for MHA / ``head_dim >= 512``, sliding window, exact per-head
     ``attn_sink`` in Stage 2, and zero host sync (100% CUDA/HIP-graph
     capturable).
  2. ``triton_tkv_prefill``: Tiled online FlashAttention over compressed KV
     slabs with bottom-right causal alignment, ``causal=True/False``,
     sliding window, ``attn_sink``, and ``UNIFORM_Q_LEN`` for 100%
     capture-safe MTP / external-drafter verify.
"""

from __future__ import annotations

import os

import torch
import triton
import triton.language as tl

from tkv.core import lane_dim, padded_dim


def _rocm_safe_stages(n: int) -> int:
    """Clamp Triton software-pipelining stages on ROCm/HIP to avoid LDS overflow."""
    return 1 if getattr(torch.version, "hip", None) is not None else int(n)


def _supports_hw_fp8(device: torch.device) -> bool:
    """True when hardware FP8 E4M3FN conversion / Tensor-Core dot is available."""
    if not hasattr(torch, "float8_e4m3fn"):
        return False
    if os.environ.get("TRITON_INTERPRET", "0") == "1":
        return False
    if device.type != "cuda":
        return False
    try:
        cap = torch.cuda.get_device_capability(device)
    except Exception:
        return False
    if getattr(torch.version, "hip", None) is not None:
        return cap >= (9, 4)
    return cap >= (8, 9)


def _prequant_centroids_i8(centroids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Pre-quantize a tiny scalar centroid LUT on device (zero host sync / CG-safe)."""
    c_f32 = centroids.float()
    c_max = c_f32.abs().max().clamp(min=1e-6)
    c_scale = (c_max * (1.0 / 127.0)).reshape(1)
    c_i8 = (c_f32 * (127.0 / c_max)).round().clamp(-127.0, 127.0).to(torch.int8).contiguous()
    return c_i8, c_scale


@triton.jit
def _load_norms(
    cache_ptr,
    page_byte_base,
    n_offs,
    tok_mask,
    kv_h,
    norm_token_stride,
    NORM_OFF: tl.constexpr,
):
    """Load portable little-endian bf16 norms for ``BLOCK_N`` tokens -> fp32."""
    norm_addrs = page_byte_base + n_offs * norm_token_stride + NORM_OFF + kv_h * 2
    n_lo = tl.load(cache_ptr + norm_addrs, mask=tok_mask, other=0).to(tl.uint32)
    n_hi = tl.load(cache_ptr + norm_addrs + 1, mask=tok_mask, other=0).to(tl.uint32)
    norm_u32 = (n_lo | (n_hi << 8)) << 16
    return norm_u32.to(tl.float32, bitcast=True)


@triton.jit
def _load_scalar_codes(
    cache_ptr,
    page_byte_base,
    n_offs,
    d_offs,
    tok_mask,
    d_mask,
    kv_h,
    token_stride,
    PACKED_OFF: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    BW: tl.constexpr,
):
    """Unpack ``(BLOCK_N, BLOCK_D)`` scalar Lloyd-Max integer codes (2..8 bit)."""
    row_base = page_byte_base + n_offs[:, None] * token_stride + PACKED_OFF + kv_h * PACKED_DIM
    mask_2d = tok_mask[:, None] & d_mask[None, :]
    if BW == 4:
        b_idx = d_offs // 2
        shift = (d_offs & 1) * 4
        raw = tl.load(cache_ptr + row_base + b_idx[None, :], mask=mask_2d, other=0).to(tl.int32)
        return (raw >> shift[None, :]) & 0xF
    elif BW == 2:
        b_idx = d_offs // 4
        shift = (d_offs & 3) * 2
        raw = tl.load(cache_ptr + row_base + b_idx[None, :], mask=mask_2d, other=0).to(tl.int32)
        return (raw >> shift[None, :]) & 0x3
    elif BW == 8:
        return tl.load(cache_ptr + row_base + d_offs[None, :], mask=mask_2d, other=0).to(tl.int32)
    else:
        bit0 = d_offs * BW
        b0 = bit0 // 8
        sh = bit0 % 8
        lo = tl.load(
            cache_ptr + row_base + b0[None, :],
            mask=mask_2d & (b0[None, :] < PACKED_DIM),
            other=0,
        ).to(tl.int32)
        hi = tl.load(
            cache_ptr + row_base + (b0[None, :] + 1),
            mask=mask_2d & ((b0[None, :] + 1) < PACKED_DIM),
            other=0,
        ).to(tl.int32)
        return ((lo | (hi << 8)) >> sh[None, :]) & ((1 << BW) - 1)


@triton.jit
def _load_dequant_tile(
    cache_ptr,
    cent_ptr,
    page_byte_base,
    n_offs,
    d_offs,
    tok_mask,
    d_mask,
    kv_h,
    token_stride,
    norm_token_stride,
    PACKED_OFF: tl.constexpr,
    NORM_OFF: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    BW: tl.constexpr,
    VQ_MODE: tl.constexpr,
):
    """Load and dequantize a ``(BLOCK_N, BLOCK_D)`` tile from a TKV uint8 page.

    Supports both scalar Lloyd-Max (``VQ_MODE=False``, 2..8 bit) and Group-2
    2D VQ (``VQ_MODE=True``, 2*BW bits per adjacent coordinate pair).
    Uses portable little-endian uint8 loads for bf16 norms (CUDA, ROCm/HIP, XPU).
    """
    norms = _load_norms(
        cache_ptr,
        page_byte_base,
        n_offs,
        tok_mask,
        kv_h,
        norm_token_stride,
        NORM_OFF=NORM_OFF,
    )

    # Packed code row base per token: (BLOCK_N, 1).
    row_base = page_byte_base + n_offs[:, None] * token_stride + PACKED_OFF + kv_h * PACKED_DIM
    mask_2d = tok_mask[:, None] & d_mask[None, :]

    if VQ_MODE:
        # Adjacent pair index p = d // 2, component (x=0, y=1) = d & 1, width = 2*BW bits.
        p_idx = d_offs // 2
        is_y = d_offs & 1
        if BW == 4:
            # 8 bits per pair = 1 byte per pair.
            p_codes = tl.load(cache_ptr + row_base + p_idx[None, :], mask=mask_2d, other=0).to(
                tl.int32
            )
        elif BW == 2:
            # 4 bits per pair = 2 pairs per byte.
            b_idx = p_idx // 2
            shift = (p_idx & 1) * 4
            raw = tl.load(cache_ptr + row_base + b_idx[None, :], mask=mask_2d, other=0).to(tl.int32)
            p_codes = (raw >> shift[None, :]) & 0xF
        else:
            # General 2*BW-bit pair extraction (e.g. BW=3 -> 6 bits/pair).
            pair_bw: tl.constexpr = 2 * BW
            bit0 = p_idx * pair_bw
            b0 = bit0 // 8
            sh = bit0 % 8
            lo = tl.load(
                cache_ptr + row_base + b0[None, :],
                mask=mask_2d & (b0[None, :] < PACKED_DIM),
                other=0,
            ).to(tl.int32)
            hi = tl.load(
                cache_ptr + row_base + (b0[None, :] + 1),
                mask=mask_2d & ((b0[None, :] + 1) < PACKED_DIM),
                other=0,
            ).to(tl.int32)
            p_codes = ((lo | (hi << 8)) >> sh[None, :]) & ((1 << pair_bw) - 1)
        cents = tl.load(cent_ptr + p_codes * 2 + is_y[None, :], mask=mask_2d, other=0.0).to(
            tl.float32
        )
        return cents * norms[:, None]

    codes = _load_scalar_codes(
        cache_ptr,
        page_byte_base,
        n_offs,
        d_offs,
        tok_mask,
        d_mask,
        kv_h,
        token_stride,
        PACKED_OFF=PACKED_OFF,
        PACKED_DIM=PACKED_DIM,
        BW=BW,
    )
    cents = tl.load(cent_ptr + codes, mask=mask_2d, other=0.0).to(tl.float32)
    return cents * norms[:, None]


@triton.jit
def _triton_tkv_decode_gqa_stage1_kernel(
    q_ptr,
    cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    k_cent_ptr,
    v_cent_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    page_stride,
    token_stride,
    norm_token_stride,
    stride_bt_b,
    stride_bt_p,
    stride_sl,
    stride_mo_b,
    stride_mo_h,
    stride_mo_s,
    stride_mo_d,
    stride_ml_b,
    stride_ml_h,
    stride_ml_s,
    num_splits,
    GQA_RATIO: tl.constexpr,
    BLOCK_G: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    D_STORE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    K_PACKED_OFF: tl.constexpr,
    K_NORM_OFF: tl.constexpr,
    V_PACKED_OFF: tl.constexpr,
    V_NORM_OFF: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
    VQ_MODE_K: tl.constexpr,
    VQ_MODE_V: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    SINGLE_STAGE: tl.constexpr = False,
    HAS_SINK: tl.constexpr = False,
    RETURN_LSE: tl.constexpr = False,
):
    """GQA-grouped Tensor-Core Split-K Stage 1 (or 1-launch single-stage) with in-register TKV dequant."""
    b = tl.program_id(0)
    kv_h = tl.program_id(1)
    s = tl.program_id(2)

    g_offs = tl.arange(0, BLOCK_G)
    g_mask = g_offs < GQA_RATIO
    h_offs = kv_h * GQA_RATIO + g_offs
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_STORE

    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    mo_ptrs = (
        mid_out_ptr
        + b * stride_mo_b
        + h_offs[:, None] * stride_mo_h
        + s * stride_mo_s
        + d_offs[None, :] * stride_mo_d
    )
    ml_ptrs = mid_lse_ptr + b * stride_ml_b + h_offs * stride_ml_h + s * stride_ml_s

    if seq_len <= 0:
        if SINGLE_STAGE:
            tl.store(
                mo_ptrs,
                tl.zeros([BLOCK_G, BLOCK_D], dtype=mid_out_ptr.dtype.element_ty),
                mask=g_mask[:, None] & d_mask[None, :],
            )
            if RETURN_LSE:
                if HAS_SINK:
                    sink_val = tl.load(sink_ptr + h_offs, mask=g_mask, other=float("-inf")).to(
                        tl.float32
                    )
                    tl.store(ml_ptrs, sink_val, mask=g_mask)
                else:
                    tl.store(
                        ml_ptrs, tl.full([BLOCK_G], float("-inf"), dtype=tl.float32), mask=g_mask
                    )
        else:
            tl.store(ml_ptrs, tl.full([BLOCK_G], float("-inf"), dtype=tl.float32), mask=g_mask)
            tl.store(
                mo_ptrs,
                tl.zeros([BLOCK_G, BLOCK_D], dtype=tl.float32),
                mask=g_mask[:, None] & d_mask[None, :],
            )
        return

    win_start = tl.maximum(0, seq_len - SLIDING_WINDOW) if SLIDING_WINDOW > 0 else 0
    first_page = win_start // PAGE_SIZE
    num_pages = (seq_len + PAGE_SIZE - 1) // PAGE_SIZE
    active_pages = num_pages - first_page
    pages_per_split = tl.cdiv(active_pages, num_splits)
    split_page_start = first_page + s * pages_per_split
    split_page_end = tl.minimum(num_pages, split_page_start + pages_per_split)

    if split_page_start >= split_page_end:
        if SINGLE_STAGE:
            tl.store(
                mo_ptrs,
                tl.zeros([BLOCK_G, BLOCK_D], dtype=mid_out_ptr.dtype.element_ty),
                mask=g_mask[:, None] & d_mask[None, :],
            )
            if RETURN_LSE:
                if HAS_SINK:
                    sink_val = tl.load(sink_ptr + h_offs, mask=g_mask, other=float("-inf")).to(
                        tl.float32
                    )
                    tl.store(ml_ptrs, sink_val, mask=g_mask)
                else:
                    tl.store(
                        ml_ptrs, tl.full([BLOCK_G], float("-inf"), dtype=tl.float32), mask=g_mask
                    )
        else:
            tl.store(ml_ptrs, tl.full([BLOCK_G], float("-inf"), dtype=tl.float32), mask=g_mask)
            tl.store(
                mo_ptrs,
                tl.zeros([BLOCK_G, BLOCK_D], dtype=tl.float32),
                mask=g_mask[:, None] & d_mask[None, :],
            )
        return

    q_ptrs = q_ptr + b * stride_q_b + h_offs[:, None] * stride_q_h + d_offs[None, :] * stride_q_d
    q_group = tl.load(q_ptrs, mask=g_mask[:, None] & d_mask[None, :], other=0.0)

    m_i = tl.full([BLOCK_G], float("-inf"), dtype=tl.float32)
    l_i = tl.zeros([BLOCK_G], dtype=tl.float32)
    acc = tl.zeros([BLOCK_G, BLOCK_D], dtype=tl.float32)

    for p_idx in range(split_page_start, split_page_end):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_byte_base = phys_page * page_stride
        page_base_tok = p_idx * PAGE_SIZE

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            tok_mask = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= win_start)

            k_tile = _load_dequant_tile(
                cache_ptr,
                k_cent_ptr,
                page_byte_base,
                n_offs,
                d_offs,
                tok_mask,
                d_mask,
                kv_h,
                token_stride,
                norm_token_stride,
                PACKED_OFF=K_PACKED_OFF,
                NORM_OFF=K_NORM_OFF,
                PACKED_DIM=K_PACKED_DIM,
                BW=K_BW,
                VQ_MODE=VQ_MODE_K,
            ).to(q_group.dtype)

            qk = tl.dot(q_group, tl.trans(k_tile)) * scale
            qk = tl.where(tok_mask[None, :], qk, float("-inf"))

            m_ij = tl.max(qk, axis=1)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(tok_mask[None, :], tl.exp(qk - m_new[:, None]), 0.0)

            v_tile = _load_dequant_tile(
                cache_ptr,
                v_cent_ptr,
                page_byte_base,
                n_offs,
                d_offs,
                tok_mask,
                d_mask,
                kv_h,
                token_stride,
                norm_token_stride,
                PACKED_OFF=V_PACKED_OFF,
                NORM_OFF=V_NORM_OFF,
                PACKED_DIM=V_PACKED_DIM,
                BW=V_BW,
                VQ_MODE=VQ_MODE_V,
            ).to(q_group.dtype)

            acc = acc * alpha[:, None] + tl.dot(p.to(v_tile.dtype), v_tile)
            l_i = l_i * alpha + tl.sum(p, axis=1)
            m_i = m_new

    if SINGLE_STAGE:
        if HAS_SINK:
            sink_val = tl.load(sink_ptr + h_offs, mask=g_mask, other=float("-inf")).to(tl.float32)
            m_final = tl.maximum(m_i, sink_val)
            scale_old = tl.where(m_i > float("-inf"), tl.exp(m_i - m_final), 0.0)
            acc = acc * scale_old[:, None]
            l_i = l_i * scale_old + tl.where(
                m_final > float("-inf"), tl.exp(sink_val - m_final), 0.0
            )
            m_i = m_final
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split[:, None], acc / safe_l[:, None], 0.0)
        tl.store(
            mo_ptrs,
            out_s.to(mid_out_ptr.dtype.element_ty),
            mask=g_mask[:, None] & d_mask[None, :],
        )
        if RETURN_LSE:
            lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))
            tl.store(ml_ptrs, lse_s, mask=g_mask)
    else:
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split[:, None], acc / safe_l[:, None], 0.0)
        lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))

        tl.store(mo_ptrs, out_s, mask=g_mask[:, None] & d_mask[None, :])
        tl.store(ml_ptrs, lse_s, mask=g_mask)


@triton.jit
def _triton_tkv_decode_stage1_kernel(
    q_ptr,
    cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    k_cent_ptr,
    v_cent_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    page_stride,
    token_stride,
    norm_token_stride,
    stride_bt_b,
    stride_bt_p,
    stride_sl,
    stride_mo_b,
    stride_mo_h,
    stride_mo_s,
    stride_mo_d,
    stride_ml_b,
    stride_ml_h,
    stride_ml_s,
    num_splits,
    GQA_RATIO: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    D_STORE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    K_PACKED_OFF: tl.constexpr,
    K_NORM_OFF: tl.constexpr,
    V_PACKED_OFF: tl.constexpr,
    V_NORM_OFF: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
    VQ_MODE_K: tl.constexpr,
    VQ_MODE_V: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    SINGLE_STAGE: tl.constexpr = False,
    HAS_SINK: tl.constexpr = False,
    RETURN_LSE: tl.constexpr = False,
):
    """Per-Q-head Split-K Stage 1 (or 1-launch single-stage) fallback (MHA or head_dim >= 512)."""
    b = tl.program_id(0)
    h = tl.program_id(1)
    s = tl.program_id(2)
    kv_h = h // GQA_RATIO

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_STORE
    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    mo_base = mid_out_ptr + b * stride_mo_b + h * stride_mo_h + s * stride_mo_s
    ml_addr = mid_lse_ptr + b * stride_ml_b + h * stride_ml_h + s * stride_ml_s

    if seq_len <= 0:
        if SINGLE_STAGE:
            tl.store(
                mo_base + d_offs * stride_mo_d,
                tl.zeros([BLOCK_D], dtype=mid_out_ptr.dtype.element_ty),
                mask=d_mask,
            )
            if RETURN_LSE:
                if HAS_SINK:
                    tl.store(ml_addr, tl.load(sink_ptr + h).to(tl.float32))
                else:
                    tl.store(ml_addr, float("-inf"))
        else:
            tl.store(ml_addr, float("-inf"))
            tl.store(
                mo_base + d_offs * stride_mo_d, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask
            )
        return

    win_start = tl.maximum(0, seq_len - SLIDING_WINDOW) if SLIDING_WINDOW > 0 else 0
    first_page = win_start // PAGE_SIZE
    num_pages = (seq_len + PAGE_SIZE - 1) // PAGE_SIZE
    active_pages = num_pages - first_page
    pages_per_split = tl.cdiv(active_pages, num_splits)
    split_page_start = first_page + s * pages_per_split
    split_page_end = tl.minimum(num_pages, split_page_start + pages_per_split)

    if split_page_start >= split_page_end:
        if SINGLE_STAGE:
            tl.store(
                mo_base + d_offs * stride_mo_d,
                tl.zeros([BLOCK_D], dtype=mid_out_ptr.dtype.element_ty),
                mask=d_mask,
            )
            if RETURN_LSE:
                if HAS_SINK:
                    tl.store(ml_addr, tl.load(sink_ptr + h).to(tl.float32))
                else:
                    tl.store(ml_addr, float("-inf"))
        else:
            tl.store(ml_addr, float("-inf"))
            tl.store(
                mo_base + d_offs * stride_mo_d, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask
            )
        return

    q_vec = tl.load(
        q_ptr + b * stride_q_b + h * stride_q_h + d_offs * stride_q_d,
        mask=d_mask,
        other=0.0,
    ).to(tl.float32)
    q_scaled = q_vec * scale

    m_i = float("-inf")
    l_i = 0.0
    acc = tl.zeros([BLOCK_D], dtype=tl.float32)

    for p_idx in range(split_page_start, split_page_end):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_byte_base = phys_page * page_stride
        page_base_tok = p_idx * PAGE_SIZE

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            tok_mask = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= win_start)

            k_tile = _load_dequant_tile(
                cache_ptr,
                k_cent_ptr,
                page_byte_base,
                n_offs,
                d_offs,
                tok_mask,
                d_mask,
                kv_h,
                token_stride,
                norm_token_stride,
                PACKED_OFF=K_PACKED_OFF,
                NORM_OFF=K_NORM_OFF,
                PACKED_DIM=K_PACKED_DIM,
                BW=K_BW,
                VQ_MODE=VQ_MODE_K,
            )
            qk = tl.sum(k_tile * q_scaled[None, :], axis=1)
            qk = tl.where(tok_mask, qk, float("-inf"))

            m_ij = tl.max(qk, axis=0)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(tok_mask, tl.exp(qk - m_new), 0.0)

            v_tile = _load_dequant_tile(
                cache_ptr,
                v_cent_ptr,
                page_byte_base,
                n_offs,
                d_offs,
                tok_mask,
                d_mask,
                kv_h,
                token_stride,
                norm_token_stride,
                PACKED_OFF=V_PACKED_OFF,
                NORM_OFF=V_NORM_OFF,
                PACKED_DIM=V_PACKED_DIM,
                BW=V_BW,
                VQ_MODE=VQ_MODE_V,
            )
            acc = acc * alpha + tl.sum(p[:, None] * v_tile, axis=0)
            l_i = l_i * alpha + tl.sum(p, axis=0)
            m_i = m_new

    if SINGLE_STAGE:
        if HAS_SINK:
            sink_val = tl.load(sink_ptr + h).to(tl.float32)
            m_final = tl.maximum(m_i, sink_val)
            scale_old = tl.where(m_i > float("-inf"), tl.exp(m_i - m_final), 0.0)
            acc = acc * scale_old
            l_i = l_i * scale_old + tl.where(
                m_final > float("-inf"), tl.exp(sink_val - m_final), 0.0
            )
            m_i = m_final
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split, acc / safe_l, 0.0)
        tl.store(
            mo_base + d_offs * stride_mo_d,
            out_s.to(mid_out_ptr.dtype.element_ty),
            mask=d_mask,
        )
        if RETURN_LSE:
            lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))
            tl.store(ml_addr, lse_s)
    else:
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split, acc / safe_l, 0.0)
        lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))
        tl.store(mo_base + d_offs * stride_mo_d, out_s, mask=d_mask)
        tl.store(ml_addr, lse_s)


@triton.jit
def _triton_tkv_decode_stage2_kernel(
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    out_ptr,
    lse_out_ptr,
    stride_mo_b,
    stride_mo_h,
    stride_mo_s,
    stride_mo_d,
    stride_ml_b,
    stride_ml_h,
    stride_ml_s,
    stride_o_b,
    stride_o_h,
    stride_o_d,
    stride_lo_b,
    stride_lo_h,
    num_splits,
    D_STORE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_S: tl.constexpr,
    HAS_SINK: tl.constexpr,
    RETURN_LSE: tl.constexpr = False,
):
    """Exact Split-K LSE reduction + optional per-head learned attention sink."""
    b = tl.program_id(0)
    h = tl.program_id(1)

    s_offs = tl.arange(0, BLOCK_S)
    s_mask = s_offs < num_splits
    ml_base = mid_lse_ptr + b * stride_ml_b + h * stride_ml_h
    lse_vec = tl.load(ml_base + s_offs * stride_ml_s, mask=s_mask, other=float("-inf"))
    m_max = tl.max(lse_vec, axis=0)

    if HAS_SINK:
        sink_val = tl.load(sink_ptr + h).to(tl.float32)
        m_all = tl.maximum(m_max, sink_val)
    else:
        sink_val = float("-inf")
        m_all = m_max

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_STORE
    mo_base = mid_out_ptr + b * stride_mo_b + h * stride_mo_h

    acc = tl.zeros([BLOCK_D], dtype=tl.float32)
    denom = 0.0
    for s in range(0, num_splits):
        lse_s = tl.load(ml_base + s * stride_ml_s)
        w_s = tl.where(lse_s > float("-inf"), tl.exp(lse_s - m_all), 0.0)
        o_s = tl.load(mo_base + s * stride_mo_s + d_offs * stride_mo_d, mask=d_mask, other=0.0)
        acc = acc + w_s * o_s
        denom = denom + w_s

    if HAS_SINK:
        denom = denom + tl.where(m_all > float("-inf"), tl.exp(sink_val - m_all), 0.0)

    safe_d = tl.where(denom > 0.0, denom, 1.0)
    out_vec = tl.where(denom > 0.0, acc / safe_d, 0.0)
    tl.store(
        out_ptr + b * stride_o_b + h * stride_o_h + d_offs * stride_o_d,
        out_vec.to(out_ptr.dtype.element_ty),
        mask=d_mask,
    )
    if RETURN_LSE:
        lse_all = tl.where(denom > 0.0, m_all + tl.log(safe_d), float("-inf"))
        tl.store(lse_out_ptr + b * stride_lo_b + h * stride_lo_h, lse_all)


@triton.jit
def _quant_sym_i8(x_f32):
    """Portable symmetric per-row dynamic int8 quantization (no CUDA-only intrinsics)."""
    row_max = tl.maximum(tl.max(tl.abs(x_f32), axis=1), 1e-6)
    scale = row_max * (1.0 / 127.0)
    q = x_f32 * (127.0 / row_max[:, None])
    q_round = tl.where(q >= 0.0, q + 0.5, q - 0.5)
    q_clamped = tl.minimum(tl.maximum(q_round, -127.0), 127.0)
    return q_clamped.to(tl.int8), scale


@triton.jit
def _triton_tkv_prefill_kernel(
    q_ptr,
    cache_ptr,
    cu_seqlens_q_ptr,
    seq_lens_ptr,
    kv_end_lens_ptr,
    bt_ptr,
    k_cent_ptr,
    v_cent_ptr,
    k_cent_scale_ptr,
    v_cent_scale_ptr,
    sink_ptr,
    tree_mask_ptr,
    out_ptr,
    lse_out_ptr,
    scale,
    stride_q_tok,
    stride_q_h,
    stride_q_d,
    page_stride,
    token_stride,
    norm_token_stride,
    stride_cu_q,
    stride_sl,
    stride_bt_b,
    stride_bt_p,
    stride_tm_b,
    stride_tm_q,
    stride_tm_k,
    stride_o_tok,
    stride_o_h,
    stride_o_d,
    stride_lse_tok,
    stride_lse_h,
    GQA_RATIO: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    D_STORE: tl.constexpr,
    BLOCK_M: tl.constexpr,
    BLOCK_N: tl.constexpr,
    BLOCK_D: tl.constexpr,
    K_PACKED_OFF: tl.constexpr,
    K_NORM_OFF: tl.constexpr,
    V_PACKED_OFF: tl.constexpr,
    V_NORM_OFF: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
    VQ_MODE_K: tl.constexpr,
    VQ_MODE_V: tl.constexpr,
    CAUSAL: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    HAS_SINK: tl.constexpr,
    UNIFORM_Q_LEN: tl.constexpr,
    HAS_TREE_MASK: tl.constexpr,
    USE_INT8_DOT: tl.constexpr,
    USE_FP8_DOT: tl.constexpr,
    RETURN_LSE: tl.constexpr,
    HAS_KV_CAP: tl.constexpr = False,
):
    """Tiled online FlashAttention over compressed TKV paged slabs."""
    m_block = tl.program_id(0)
    b = tl.program_id(1)
    h = tl.program_id(2)
    kv_h = h // GQA_RATIO

    if UNIFORM_Q_LEN > 0:
        q_start = b * UNIFORM_Q_LEN
        n_q = UNIFORM_Q_LEN
    else:
        q_start = tl.load(cu_seqlens_q_ptr + b * stride_cu_q).to(tl.int32)
        q_end = tl.load(cu_seqlens_q_ptr + (b + 1) * stride_cu_q).to(tl.int32)
        n_q = q_end - q_start
    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)

    m_start = m_block * BLOCK_M
    if m_start >= n_q or seq_len <= 0:
        return

    m_offs = m_start + tl.arange(0, BLOCK_M)
    m_mask = m_offs < n_q
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_STORE

    q_offset_base = seq_len - n_q
    q_abs_pos = q_offset_base + m_offs
    q_pos_min = q_offset_base + m_start
    q_pos_max = tl.minimum(seq_len - 1, q_offset_base + m_start + BLOCK_M - 1)

    kv_cap = tl.load(kv_end_lens_ptr + b * stride_sl).to(tl.int32) if HAS_KV_CAP else seq_len
    kv_end = tl.minimum(kv_cap, q_pos_max + 1) if CAUSAL else kv_cap
    if SLIDING_WINDOW > 0:
        kv_start = tl.maximum(0, q_pos_min - SLIDING_WINDOW + 1)
        if not CAUSAL:
            kv_end = tl.minimum(kv_cap, q_pos_max + SLIDING_WINDOW)
    else:
        kv_start = 0

    first_page = kv_start // PAGE_SIZE
    end_page = tl.where(kv_end > kv_start, (kv_end + PAGE_SIZE - 1) // PAGE_SIZE, first_page)

    q_ptrs = (
        q_ptr
        + (q_start + m_offs[:, None]) * stride_q_tok
        + h * stride_q_h
        + d_offs[None, :] * stride_q_d
    )
    q_tile = tl.load(q_ptrs, mask=m_mask[:, None] & d_mask[None, :], other=0.0)
    if USE_INT8_DOT:
        q_i8, q_scale = _quant_sym_i8(q_tile.to(tl.float32))
        if not VQ_MODE_K:
            k_cent_scale = tl.load(k_cent_scale_ptr).to(tl.float32) * scale
        if BLOCK_N >= 32 and not VQ_MODE_V:
            v_cent_scale = tl.load(v_cent_scale_ptr).to(tl.float32)
    elif USE_FP8_DOT:
        q_fp8 = tl.minimum(tl.maximum(q_tile.to(tl.float32), -448.0), 448.0).to(tl.float8e4nv)

    m_i = tl.full([BLOCK_M], float("-inf"), dtype=tl.float32)
    l_i = tl.zeros([BLOCK_M], dtype=tl.float32)
    acc = tl.zeros([BLOCK_M, BLOCK_D], dtype=tl.float32)

    for p_idx in range(first_page, end_page):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_byte_base = phys_page * page_stride
        page_base_tok = p_idx * PAGE_SIZE

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            k_valid = (n_offs < PAGE_SIZE) & (k_pos < kv_end) & (k_pos >= kv_start)

            if USE_INT8_DOT and not VQ_MODE_K:
                k_norms = _load_norms(
                    cache_ptr,
                    page_byte_base,
                    n_offs,
                    k_valid,
                    kv_h,
                    norm_token_stride,
                    NORM_OFF=K_NORM_OFF,
                )
                k_codes = _load_scalar_codes(
                    cache_ptr,
                    page_byte_base,
                    n_offs,
                    d_offs,
                    k_valid,
                    d_mask,
                    kv_h,
                    token_stride,
                    PACKED_OFF=K_PACKED_OFF,
                    PACKED_DIM=K_PACKED_DIM,
                    BW=K_BW,
                )
                k_i8 = tl.load(
                    k_cent_ptr + k_codes, mask=k_valid[:, None] & d_mask[None, :], other=0
                ).to(tl.int8)
                qk_i32 = tl.dot(q_i8, tl.trans(k_i8), out_dtype=tl.int32)
                qk = qk_i32.to(tl.float32) * (q_scale[:, None] * (k_norms[None, :] * k_cent_scale))
            else:
                k_f32 = _load_dequant_tile(
                    cache_ptr,
                    k_cent_ptr,
                    page_byte_base,
                    n_offs,
                    d_offs,
                    k_valid,
                    d_mask,
                    kv_h,
                    token_stride,
                    norm_token_stride,
                    PACKED_OFF=K_PACKED_OFF,
                    NORM_OFF=K_NORM_OFF,
                    PACKED_DIM=K_PACKED_DIM,
                    BW=K_BW,
                    VQ_MODE=VQ_MODE_K,
                )
                if USE_INT8_DOT:
                    k_i8, k_scale = _quant_sym_i8(k_f32)
                    qk_i32 = tl.dot(q_i8, tl.trans(k_i8), out_dtype=tl.int32)
                    qk = qk_i32.to(tl.float32) * (q_scale[:, None] * k_scale[None, :] * scale)
                elif USE_FP8_DOT:
                    k_fp8 = tl.minimum(tl.maximum(k_f32, -448.0), 448.0).to(tl.float8e4nv)
                    qk = tl.dot(q_fp8, tl.trans(k_fp8)) * scale
                else:
                    qk = tl.dot(q_tile, tl.trans(k_f32.to(q_tile.dtype))) * scale

            attn_mask = k_valid[None, :]
            if HAS_TREE_MASK:
                # Prefix keys (k_pos < q_offset_base) are visible to all verify nodes;
                # verify-block keys (k_pos >= q_offset_base) obey ancestor_mask[q_local, k_local].
                in_verify = k_pos[None, :] >= q_offset_base
                k_local = tl.maximum(k_pos - q_offset_base, 0)
                k_in_block = (k_pos >= q_offset_base) & (k_pos < seq_len)
                tm_ptrs = (
                    tree_mask_ptr
                    + b * stride_tm_b
                    + m_offs[:, None] * stride_tm_q
                    + k_local[None, :] * stride_tm_k
                )
                tm_val = tl.load(tm_ptrs, mask=m_mask[:, None] & k_in_block[None, :], other=0)
                attn_mask = attn_mask & ((~in_verify) | (tm_val != 0))
                if SLIDING_WINDOW > 0:
                    attn_mask = attn_mask & (k_pos[None, :] > q_abs_pos[:, None] - SLIDING_WINDOW)
            elif CAUSAL:
                attn_mask = attn_mask & (k_pos[None, :] <= q_abs_pos[:, None])
                if SLIDING_WINDOW > 0:
                    attn_mask = attn_mask & (k_pos[None, :] > q_abs_pos[:, None] - SLIDING_WINDOW)
            elif SLIDING_WINDOW > 0:
                attn_mask = attn_mask & (
                    tl.abs(k_pos[None, :] - q_abs_pos[:, None]) < SLIDING_WINDOW
                )

            qk = tl.where(attn_mask, qk, float("-inf"))
            m_ij = tl.max(qk, axis=1)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(attn_mask, tl.exp(qk - m_new[:, None]), 0.0)

            if USE_INT8_DOT and BLOCK_N >= 32 and not VQ_MODE_V:
                v_norms = _load_norms(
                    cache_ptr,
                    page_byte_base,
                    n_offs,
                    k_valid,
                    kv_h,
                    norm_token_stride,
                    NORM_OFF=V_NORM_OFF,
                )
                v_codes = _load_scalar_codes(
                    cache_ptr,
                    page_byte_base,
                    n_offs,
                    d_offs,
                    k_valid,
                    d_mask,
                    kv_h,
                    token_stride,
                    PACKED_OFF=V_PACKED_OFF,
                    PACKED_DIM=V_PACKED_DIM,
                    BW=V_BW,
                )
                v_i8 = tl.load(
                    v_cent_ptr + v_codes, mask=k_valid[:, None] & d_mask[None, :], other=0
                ).to(tl.int8)
                p_i8, p_scale = _quant_sym_i8(p * v_norms[None, :])
                pv = tl.dot(p_i8, v_i8, out_dtype=tl.int32).to(tl.float32) * (
                    p_scale[:, None] * v_cent_scale
                )
                acc = acc * alpha[:, None] + pv
            else:
                v_f32 = _load_dequant_tile(
                    cache_ptr,
                    v_cent_ptr,
                    page_byte_base,
                    n_offs,
                    d_offs,
                    k_valid,
                    d_mask,
                    kv_h,
                    token_stride,
                    norm_token_stride,
                    PACKED_OFF=V_PACKED_OFF,
                    NORM_OFF=V_NORM_OFF,
                    PACKED_DIM=V_PACKED_DIM,
                    BW=V_BW,
                    VQ_MODE=VQ_MODE_V,
                )
                if USE_INT8_DOT and BLOCK_N >= 32:
                    p_i8, p_scale = _quant_sym_i8(p)
                    v_max = tl.maximum(tl.max(tl.abs(v_f32)), 1e-6)
                    v_scale = v_max * (1.0 / 127.0)
                    vq = v_f32 * (127.0 / v_max)
                    v_i8 = tl.minimum(
                        tl.maximum(tl.where(vq >= 0.0, vq + 0.5, vq - 0.5), -127.0), 127.0
                    ).to(tl.int8)
                    pv = tl.dot(p_i8, v_i8, out_dtype=tl.int32).to(tl.float32) * (
                        p_scale[:, None] * v_scale
                    )
                    acc = acc * alpha[:, None] + pv
                elif USE_FP8_DOT and BLOCK_N >= 32:
                    p_fp8 = (p * 256.0).to(tl.float8e4nv)
                    v_fp8 = tl.minimum(tl.maximum(v_f32, -448.0), 448.0).to(tl.float8e4nv)
                    acc = acc * alpha[:, None] + tl.dot(p_fp8, v_fp8) * (1.0 / 256.0)
                else:
                    v_tile = v_f32.to(q_tile.dtype)
                    acc = acc * alpha[:, None] + tl.dot(p.to(v_tile.dtype), v_tile)
            l_i = l_i * alpha + tl.sum(p, axis=1)
            m_i = m_new

    if HAS_SINK:
        sink_val = tl.load(sink_ptr + h).to(tl.float32)
        m_final = tl.maximum(m_i, sink_val)
        scale_old = tl.where(m_i > float("-inf"), tl.exp(m_i - m_final), 0.0)
        acc = acc * scale_old[:, None]
        l_i = l_i * scale_old + tl.exp(sink_val - m_final)
        m_i = m_final

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out = tl.where(l_i[:, None] > 0.0, acc / safe_l[:, None], 0.0)

    out_ptrs = (
        out_ptr
        + (q_start + m_offs[:, None]) * stride_o_tok
        + h * stride_o_h
        + d_offs[None, :] * stride_o_d
    )
    tl.store(out_ptrs, out.to(out_ptr.dtype.element_ty), mask=m_mask[:, None] & d_mask[None, :])
    if RETURN_LSE:
        lse_val = tl.where(l_i > 0.0, m_i + tl.log(safe_l), float("-inf"))
        tl.store(
            lse_out_ptr + (q_start + m_offs) * stride_lse_tok + h * stride_lse_h,
            lse_val,
            mask=m_mask,
        )


def _resolve_layout_strides(
    kv_cache: torch.Tensor,
    num_kv_heads: int,
    k_pd: int,
    v_pd: int,
    layout_offsets: tuple[int, int, int, int, int, int],
) -> tuple[int, int, int]:
    """Return ``(page_stride, code_stride, norm_stride)`` for ``kv_cache``."""
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    del layout_offsets
    page_size = int(kv_cache.shape[1])
    total_bytes = int(kv_cache.shape[2])
    lay = fused_cs_layout(num_kv_heads, k_pd, v_pd, page_size=page_size)
    raw_norm_stride = int(lay.get("norm_stride", 0))
    code_stride = total_bytes - raw_norm_stride
    norm_stride = raw_norm_stride or total_bytes
    return page_size * total_bytes, code_stride, norm_stride


def triton_tkv_decode(
    q_rot: torch.Tensor,
    kv_cache: torch.Tensor,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    output: torch.Tensor,
    mid_out: torch.Tensor | None,
    mid_lse: torch.Tensor | None,
    *,
    num_kv_heads: int,
    head_dim: int,
    k_bw: int,
    v_bw: int,
    layout_offsets: tuple[int, int, int, int, int, int],
    scale: float,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
    num_splits: int = 8,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    lse_out: torch.Tensor | None = None,
) -> None:
    """Split-K (or 1-launch single-stage when ``num_splits == 1``) Flash-Decoding over TKV slabs."""
    batch_size = int(seq_lens.shape[0])
    if batch_size <= 0:
        return

    num_heads = int(q_rot.shape[1])
    page_size = int(kv_cache.shape[1])
    d_store = padded_dim(head_dim)
    block_d = lane_dim(head_dim)
    gqa_ratio = num_heads // int(num_kv_heads)
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0
    splits = max(1, int(num_splits))
    single_stage = splits == 1

    k_po, k_no, v_po, v_no, k_pd, v_pd = (int(x) for x in layout_offsets)
    page_stride, code_stride, norm_stride = _resolve_layout_strides(
        kv_cache, int(num_kv_heads), k_pd, v_pd, layout_offsets
    )

    has_sink = attn_sink is not None
    return_lse = lse_out is not None
    sink_ptr = attn_sink if has_sink else seq_lens

    if single_stage:
        s1_out = output
        s1_out_s0, s1_out_s1, s1_out_s2, s1_out_s3 = (
            output.stride(0),
            output.stride(1),
            0,
            output.stride(2),
        )
        s1_lse = lse_out if return_lse else seq_lens
        s1_lse_s0 = lse_out.stride(0) if return_lse else 0
        s1_lse_s1 = lse_out.stride(1) if return_lse else 0
        s1_lse_s2 = 0
    else:
        assert mid_out is not None and mid_lse is not None
        s1_out = mid_out
        s1_out_s0, s1_out_s1, s1_out_s2, s1_out_s3 = (
            mid_out.stride(0),
            mid_out.stride(1),
            mid_out.stride(2),
            mid_out.stride(3),
        )
        s1_lse = mid_lse
        s1_lse_s0, s1_lse_s1, s1_lse_s2 = mid_lse.stride(0), mid_lse.stride(1), mid_lse.stride(2)

    use_gqa_tc = 2 <= gqa_ratio <= 16 and block_d <= 256
    if use_gqa_tc:
        block_n = min(max(16, triton.next_power_of_2(page_size)), 32 if block_d >= 256 else 64)
        grid_s1 = (batch_size, int(num_kv_heads), splits)
        _triton_tkv_decode_gqa_stage1_kernel[grid_s1](
            q_rot,
            kv_cache,
            block_table,
            seq_lens,
            k_centroids,
            v_centroids,
            s1_out,
            s1_lse,
            sink_ptr,
            float(scale),
            q_rot.stride(0),
            q_rot.stride(1),
            q_rot.stride(2),
            page_stride,
            code_stride,
            norm_stride,
            block_table.stride(0),
            block_table.stride(1),
            seq_lens.stride(0),
            s1_out_s0,
            s1_out_s1,
            s1_out_s2,
            s1_out_s3,
            s1_lse_s0,
            s1_lse_s1,
            s1_lse_s2,
            splits,
            GQA_RATIO=gqa_ratio,
            BLOCK_G=16,
            PAGE_SIZE=page_size,
            D_STORE=d_store,
            BLOCK_D=block_d,
            BLOCK_N=block_n,
            K_PACKED_OFF=k_po,
            K_NORM_OFF=k_no,
            V_PACKED_OFF=v_po,
            V_NORM_OFF=v_no,
            K_PACKED_DIM=k_pd,
            V_PACKED_DIM=v_pd,
            K_BW=int(k_bw),
            V_BW=int(v_bw),
            VQ_MODE_K=bool(vq_mode_k),
            VQ_MODE_V=bool(vq_mode_v),
            SLIDING_WINDOW=win,
            SINGLE_STAGE=single_stage,
            HAS_SINK=has_sink,
            RETURN_LSE=return_lse,
            num_warps=4,
            num_stages=_rocm_safe_stages(2),
        )
    else:
        block_n = (
            min(max(16, triton.next_power_of_2(page_size)), 16)
            if block_d >= 512
            else min(max(16, triton.next_power_of_2(page_size)), 32 if block_d >= 256 else 64)
        )
        grid_s1 = (batch_size, num_heads, splits)
        _triton_tkv_decode_stage1_kernel[grid_s1](
            q_rot,
            kv_cache,
            block_table,
            seq_lens,
            k_centroids,
            v_centroids,
            s1_out,
            s1_lse,
            sink_ptr,
            float(scale),
            q_rot.stride(0),
            q_rot.stride(1),
            q_rot.stride(2),
            page_stride,
            code_stride,
            norm_stride,
            block_table.stride(0),
            block_table.stride(1),
            seq_lens.stride(0),
            s1_out_s0,
            s1_out_s1,
            s1_out_s2,
            s1_out_s3,
            s1_lse_s0,
            s1_lse_s1,
            s1_lse_s2,
            splits,
            GQA_RATIO=gqa_ratio,
            PAGE_SIZE=page_size,
            D_STORE=d_store,
            BLOCK_D=block_d,
            BLOCK_N=block_n,
            K_PACKED_OFF=k_po,
            K_NORM_OFF=k_no,
            V_PACKED_OFF=v_po,
            V_NORM_OFF=v_no,
            K_PACKED_DIM=k_pd,
            V_PACKED_DIM=v_pd,
            K_BW=int(k_bw),
            V_BW=int(v_bw),
            VQ_MODE_K=bool(vq_mode_k),
            VQ_MODE_V=bool(vq_mode_v),
            SLIDING_WINDOW=win,
            SINGLE_STAGE=single_stage,
            HAS_SINK=has_sink,
            RETURN_LSE=return_lse,
            num_warps=4,
        )

    if single_stage:
        return

    assert mid_out is not None and mid_lse is not None
    block_s = max(1, triton.next_power_of_2(max(splits, int(mid_lse.shape[2]))))
    lse_dst = lse_out if return_lse else mid_lse
    stride_lo_b = lse_out.stride(0) if return_lse else 0
    stride_lo_h = lse_out.stride(1) if return_lse else 0
    grid_s2 = (batch_size, num_heads)
    _triton_tkv_decode_stage2_kernel[grid_s2](
        mid_out,
        mid_lse,
        sink_ptr,
        output,
        lse_dst,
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
        stride_lo_b,
        stride_lo_h,
        splits,
        D_STORE=d_store,
        BLOCK_D=block_d,
        BLOCK_S=block_s,
        HAS_SINK=has_sink,
        RETURN_LSE=return_lse,
        num_warps=8 if block_d >= 512 else 4,
    )


def triton_tkv_prefill(
    q_rot: torch.Tensor,
    kv_cache: torch.Tensor,
    cu_seqlens_q: torch.Tensor | None,
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    output: torch.Tensor,
    *,
    num_kv_heads: int,
    head_dim: int,
    k_bw: int,
    v_bw: int,
    layout_offsets: tuple[int, int, int, int, int, int],
    scale: float,
    max_query_len: int,
    causal: bool = True,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
    uniform_q_len: int = 0,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    ancestor_mask: torch.Tensor | None = None,
    use_int8_dot: bool = True,
    use_fp8_dot: bool = False,
    lse_out: torch.Tensor | None = None,
    kv_end_lens: torch.Tensor | None = None,
) -> None:
    """Tiled online FlashAttention over TKV compressed paged KV slabs."""
    batch_size = int(seq_lens.shape[0])
    max_q = int(max_query_len)
    if batch_size <= 0 or max_q <= 0:
        return

    num_heads = int(q_rot.shape[1])
    page_size = int(kv_cache.shape[1])
    d_store = padded_dim(head_dim)
    block_d = lane_dim(head_dim)
    gqa_ratio = num_heads // int(num_kv_heads)
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0

    k_po, k_no, v_po, v_no, k_pd, v_pd = (int(x) for x in layout_offsets)
    page_stride, code_stride, norm_stride = _resolve_layout_strides(
        kv_cache, int(num_kv_heads), k_pd, v_pd, layout_offsets
    )

    if block_d >= 512:
        block_m, block_n, num_warps, num_stages = 16, 16, 4, 2
    elif block_d >= 256:
        block_m = 16 if max_q <= 16 else 32
        block_n = min(max(16, triton.next_power_of_2(page_size)), 32)
        num_warps, num_stages = 4, 2
    else:
        if max_q >= 256:
            block_m, num_warps, num_stages = 64, 4, 3
        elif max_q > 32:
            block_m, num_warps, num_stages = 64, 4, 2
        else:
            block_m = 16 if max_q <= 16 else 32
            num_warps, num_stages = 4, 2
        block_n = min(max(16, triton.next_power_of_2(page_size)), 64)

    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else seq_lens
    u_q = max(0, int(uniform_q_len))
    cu_q_ptr = seq_lens if (u_q > 0 or cu_seqlens_q is None) else cu_seqlens_q

    has_tree = ancestor_mask is not None
    if has_tree:
        tm = ancestor_mask.contiguous()
        if tm.dim() == 2:
            stride_tm_b, stride_tm_q, stride_tm_k = 0, tm.stride(0), tm.stride(1)
        elif tm.dim() == 3:
            stride_tm_b, stride_tm_q, stride_tm_k = tm.stride(0), tm.stride(1), tm.stride(2)
        else:
            raise ValueError(f"ancestor_mask must be 2D or 3D, got {tuple(tm.shape)}")
    else:
        tm = seq_lens
        stride_tm_b = stride_tm_q = stride_tm_k = 0

    return_lse = lse_out is not None
    lse_ptr = lse_out if return_lse else seq_lens
    stride_lse_tok = lse_out.stride(0) if return_lse else 0
    stride_lse_h = lse_out.stride(1) if return_lse else 0
    has_kv_cap = kv_end_lens is not None
    kv_end_ptr = kv_end_lens if has_kv_cap else seq_lens

    # FP8 E4M3FN Tensor Core / MFMA tl.dot takes precedence when explicitly requested and supported.
    eff_fp8_dot = bool(use_fp8_dot) and block_d >= 32 and _supports_hw_fp8(q_rot.device)
    # int8 Tensor Core / MFMA tl.dot requires K >= 32 (BLOCK_D >= 32) and GPU execution.
    eff_int8_dot = (not eff_fp8_dot) and bool(use_int8_dot) and block_d >= 32 and q_rot.is_cuda

    if eff_int8_dot and not vq_mode_k:
        k_cent_arg, k_cent_scale_arg = _prequant_centroids_i8(k_centroids)
    else:
        k_cent_arg, k_cent_scale_arg = k_centroids, k_centroids

    if eff_int8_dot and block_n >= 32 and not vq_mode_v:
        v_cent_arg, v_cent_scale_arg = _prequant_centroids_i8(v_centroids)
    else:
        v_cent_arg, v_cent_scale_arg = v_centroids, v_centroids

    grid = (triton.cdiv(max_q, block_m), batch_size, num_heads)
    _triton_tkv_prefill_kernel[grid](
        q_rot,
        kv_cache,
        cu_q_ptr,
        seq_lens,
        kv_end_ptr,
        block_table,
        k_cent_arg,
        v_cent_arg,
        k_cent_scale_arg,
        v_cent_scale_arg,
        sink_ptr,
        tm,
        output,
        lse_ptr,
        float(scale),
        q_rot.stride(0),
        q_rot.stride(1),
        q_rot.stride(2),
        page_stride,
        code_stride,
        norm_stride,
        cu_q_ptr.stride(0),
        seq_lens.stride(0),
        block_table.stride(0),
        block_table.stride(1),
        stride_tm_b,
        stride_tm_q,
        stride_tm_k,
        output.stride(0),
        output.stride(1),
        output.stride(2),
        stride_lse_tok,
        stride_lse_h,
        GQA_RATIO=gqa_ratio,
        PAGE_SIZE=page_size,
        D_STORE=d_store,
        BLOCK_M=block_m,
        BLOCK_N=block_n,
        BLOCK_D=block_d,
        K_PACKED_OFF=k_po,
        K_NORM_OFF=k_no,
        V_PACKED_OFF=v_po,
        V_NORM_OFF=v_no,
        K_PACKED_DIM=k_pd,
        V_PACKED_DIM=v_pd,
        K_BW=int(k_bw),
        V_BW=int(v_bw),
        VQ_MODE_K=bool(vq_mode_k),
        VQ_MODE_V=bool(vq_mode_v),
        CAUSAL=bool(causal),
        SLIDING_WINDOW=win,
        HAS_SINK=has_sink,
        UNIFORM_Q_LEN=u_q,
        HAS_TREE_MASK=has_tree,
        USE_INT8_DOT=eff_int8_dot,
        USE_FP8_DOT=eff_fp8_dot,
        RETURN_LSE=return_lse,
        HAS_KV_CAP=has_kv_cap,
        num_warps=num_warps,
        num_stages=_rocm_safe_stages(num_stages),
    )


@triton.jit
def _triton_tkv_block_sparse_kernel(
    q_ptr,
    cache_ptr,
    cu_seqlens_q_ptr,
    seq_lens_ptr,
    bt_ptr,
    sparse_ids_ptr,
    k_cent_ptr,
    v_cent_ptr,
    sink_ptr,
    out_ptr,
    scale,
    stride_q_tok,
    stride_q_h,
    stride_q_d,
    page_stride,
    token_stride,
    norm_token_stride,
    stride_cu_q,
    stride_sl,
    stride_bt_b,
    stride_bt_p,
    stride_sp_q,
    stride_sp_k,
    stride_o_tok,
    stride_o_h,
    stride_o_d,
    num_seqs,
    k_sparse,
    GQA_RATIO: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    SPARSE_BLOCK_SIZE: tl.constexpr,
    D_STORE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    K_PACKED_OFF: tl.constexpr,
    K_NORM_OFF: tl.constexpr,
    V_PACKED_OFF: tl.constexpr,
    V_NORM_OFF: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
    VQ_MODE_K: tl.constexpr,
    VQ_MODE_V: tl.constexpr,
    CAUSAL: tl.constexpr,
    HAS_SINK: tl.constexpr,
):
    """Per-query-token O(k_sparse) block-sparse attention reusing ``_load_dequant_tile``."""
    q_tok = tl.program_id(0)
    h = tl.program_id(1)
    kv_h = h // GQA_RATIO

    # Binary search cu_seqlens_q to find sequence index b for q_tok.
    lo = 0
    hi = num_seqs
    for _ in range(0, 16):
        mid = (lo + hi) >> 1
        mid_start = tl.load(cu_seqlens_q_ptr + mid * stride_cu_q).to(tl.int32)
        lo = tl.where(mid_start <= q_tok, mid, lo)
        hi = tl.where(mid_start <= q_tok, hi, mid)
    b = lo
    q_start = tl.load(cu_seqlens_q_ptr + b * stride_cu_q).to(tl.int32)
    q_end = tl.load(cu_seqlens_q_ptr + (b + 1) * stride_cu_q).to(tl.int32)
    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    q_abs_pos = (seq_len - (q_end - q_start)) + (q_tok - q_start)

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_STORE
    q_vec = tl.load(
        q_ptr + q_tok * stride_q_tok + h * stride_q_h + d_offs * stride_q_d,
        mask=d_mask,
        other=0.0,
    ).to(tl.float32)

    m_i = float("-inf")
    l_i = 0.0
    acc = tl.zeros([BLOCK_D], dtype=tl.float32)
    num_blocks = (seq_len + SPARSE_BLOCK_SIZE - 1) // SPARSE_BLOCK_SIZE

    for s_idx in range(0, k_sparse):
        blk_id = tl.load(sparse_ids_ptr + q_tok * stride_sp_q + s_idx * stride_sp_k).to(tl.int32)
        if blk_id >= 0 and blk_id < num_blocks:
            blk_base = blk_id * SPARSE_BLOCK_SIZE
            for sub in range(0, SPARSE_BLOCK_SIZE, BLOCK_N):
                n_sub = sub + tl.arange(0, BLOCK_N)
                k_pos = blk_base + n_sub
                k_valid = (n_sub < SPARSE_BLOCK_SIZE) & (k_pos < seq_len)
                if CAUSAL:
                    k_valid = k_valid & (k_pos <= q_abs_pos)
                # Map logical token position to physical page (all tokens in a sub-tile
                # of width <= PAGE_SIZE starting on a page boundary share one page).
                p_idx = (blk_base + sub) // PAGE_SIZE
                phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
                page_byte_base = phys_page * page_stride
                page_offs = k_pos - p_idx * PAGE_SIZE
                k_valid = k_valid & (page_offs >= 0) & (page_offs < PAGE_SIZE)

                k_f32 = _load_dequant_tile(
                    cache_ptr,
                    k_cent_ptr,
                    page_byte_base,
                    page_offs,
                    d_offs,
                    k_valid,
                    d_mask,
                    kv_h,
                    token_stride,
                    norm_token_stride,
                    PACKED_OFF=K_PACKED_OFF,
                    NORM_OFF=K_NORM_OFF,
                    PACKED_DIM=K_PACKED_DIM,
                    BW=K_BW,
                    VQ_MODE=VQ_MODE_K,
                )
                qk = tl.sum(k_f32 * q_vec[None, :], axis=1) * scale
                qk = tl.where(k_valid, qk, float("-inf"))
                m_ij = tl.max(qk, axis=0)
                m_new = tl.maximum(m_i, m_ij)
                alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
                p = tl.where(k_valid, tl.exp(qk - m_new), 0.0)

                v_f32 = _load_dequant_tile(
                    cache_ptr,
                    v_cent_ptr,
                    page_byte_base,
                    page_offs,
                    d_offs,
                    k_valid,
                    d_mask,
                    kv_h,
                    token_stride,
                    norm_token_stride,
                    PACKED_OFF=V_PACKED_OFF,
                    NORM_OFF=V_NORM_OFF,
                    PACKED_DIM=V_PACKED_DIM,
                    BW=V_BW,
                    VQ_MODE=VQ_MODE_V,
                )
                acc = acc * alpha + tl.sum(p[:, None] * v_f32, axis=0)
                l_i = l_i * alpha + tl.sum(p, axis=0)
                m_i = m_new

    if HAS_SINK:
        sink_val = tl.load(sink_ptr + h).to(tl.float32)
        m_final = tl.maximum(m_i, sink_val)
        scale_old = tl.where(m_i > float("-inf"), tl.exp(m_i - m_final), 0.0)
        acc = acc * scale_old
        l_i = l_i * scale_old + tl.exp(sink_val - m_final)

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out = tl.where(l_i > 0.0, acc / safe_l, 0.0)
    tl.store(
        out_ptr + q_tok * stride_o_tok + h * stride_o_h + d_offs * stride_o_d,
        out.to(out_ptr.dtype.element_ty),
        mask=d_mask,
    )


def triton_tkv_block_sparse_prefill(
    q_rot: torch.Tensor,
    kv_cache: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    sparse_ids: torch.Tensor,
    sparse_block_size: int,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    output: torch.Tensor,
    *,
    num_kv_heads: int,
    head_dim: int,
    k_bw: int,
    v_bw: int,
    layout_offsets: tuple[int, int, int, int, int, int],
    scale: float,
    causal: bool = True,
    attn_sink: torch.Tensor | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
) -> None:
    """O(k_sparse) block-sparse compressed paged attention in pure Triton."""
    total_q = int(q_rot.shape[0])
    num_seqs = int(seq_lens.shape[0])
    k_sparse = int(sparse_ids.shape[1])
    if total_q <= 0 or num_seqs <= 0 or k_sparse <= 0:
        return

    num_heads = int(q_rot.shape[1])
    page_size = int(kv_cache.shape[1])
    d_store = padded_dim(head_dim)
    block_d = lane_dim(head_dim)
    gqa_ratio = num_heads // int(num_kv_heads)
    k_po, k_no, v_po, v_no, k_pd, v_pd = (int(x) for x in layout_offsets)
    page_stride, code_stride, norm_stride = _resolve_layout_strides(
        kv_cache, int(num_kv_heads), k_pd, v_pd, layout_offsets
    )
    bs = int(sparse_block_size)
    block_n = min(max(16, triton.next_power_of_2(min(bs, page_size))), 64)
    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else seq_lens

    _triton_tkv_block_sparse_kernel[(total_q, num_heads)](
        q_rot,
        kv_cache,
        cu_seqlens_q,
        seq_lens,
        block_table,
        sparse_ids,
        k_centroids,
        v_centroids,
        sink_ptr,
        output,
        float(scale),
        q_rot.stride(0),
        q_rot.stride(1),
        q_rot.stride(2),
        page_stride,
        code_stride,
        norm_stride,
        cu_seqlens_q.stride(0),
        seq_lens.stride(0),
        block_table.stride(0),
        block_table.stride(1),
        sparse_ids.stride(0),
        sparse_ids.stride(1),
        output.stride(0),
        output.stride(1),
        output.stride(2),
        num_seqs,
        k_sparse,
        GQA_RATIO=gqa_ratio,
        PAGE_SIZE=page_size,
        SPARSE_BLOCK_SIZE=bs,
        D_STORE=d_store,
        BLOCK_D=block_d,
        BLOCK_N=block_n,
        K_PACKED_OFF=k_po,
        K_NORM_OFF=k_no,
        V_PACKED_OFF=v_po,
        V_NORM_OFF=v_no,
        K_PACKED_DIM=k_pd,
        V_PACKED_DIM=v_pd,
        K_BW=int(k_bw),
        V_BW=int(v_bw),
        VQ_MODE_K=bool(vq_mode_k),
        VQ_MODE_V=bool(vq_mode_v),
        CAUSAL=bool(causal),
        HAS_SINK=has_sink,
        num_warps=4,
        num_stages=_rocm_safe_stages(2),
    )
