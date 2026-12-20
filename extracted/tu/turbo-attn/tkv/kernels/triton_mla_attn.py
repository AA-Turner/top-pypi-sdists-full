# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Portable pure-Triton MLA (shared-latent) and FP8 Latent-MQA decode kernels.

Reuses ``_load_dequant_tile``, ``_triton_tkv_decode_stage2_kernel``, and
``_rocm_safe_stages`` from :mod:`tkv.kernels.triton_paged_attn` so there is
zero duplication of bit-unpacking, LSE reduction, or ROCm safety guards.
"""

from __future__ import annotations

import torch
import triton
import triton.language as tl

from tkv.core import lane_dim, padded_dim
from tkv.kernels.triton_paged_attn import (
    _load_dequant_tile,
    _rocm_safe_stages,
    _supports_hw_fp8,
    _triton_tkv_decode_stage2_kernel,
)


@triton.jit
def _load_bf16_u8_tile(
    cache_ptr,
    page_byte_base,
    n_offs,
    r_offs,
    k_valid,
    r_mask,
    slot_stride,
    ROPE_OFF: tl.constexpr,
):
    """Portable little-endian bf16 load from a ``uint8`` paged slab -> fp32."""
    tok_base = page_byte_base + n_offs.to(tl.int64)[:, None] * slot_stride + ROPE_OFF
    byte_offs = r_offs.to(tl.int64)[None, :] * 2
    mask = k_valid[:, None] & r_mask[None, :]
    b0 = tl.load(cache_ptr + tok_base + byte_offs, mask=mask, other=0).to(tl.uint32)
    b1 = tl.load(cache_ptr + tok_base + byte_offs + 1, mask=mask, other=0).to(tl.uint32)
    bits = ((b1 << 8) | b0) << 16
    return bits.to(tl.float32, bitcast=True)


@triton.jit
def _decode_fp8_e4m3fn_u8(u8_val):
    """Portable IEEE/OCP FP8 E4M3FN (uint8) -> fp32 without hardware FP8 ISA."""
    u = u8_val.to(tl.uint32)
    sign = (u >> 7) & 1
    exp = (u >> 3) & 0xF
    mant = u & 0x7
    # Normal: (-1)^s * 2^(exp - 7) * (1 + mant / 8)
    # Subnormal (exp == 0): (-1)^s * 2^(-6) * (mant / 8)
    f_norm = ((exp + 120) << 23 | (mant << 20)).to(tl.float32, bitcast=True)
    f_sub = mant.to(tl.float32) * (1.0 / 512.0)
    mag = tl.where(exp == 0, f_sub, f_norm)
    # E4M3FN has no Inf; 0x7F/0xFF are NaN -> clamp to 0.0 for safety.
    mag = tl.where((exp == 15) & (mant == 7), 0.0, mag)
    return tl.where(sign != 0, -mag, mag)


@triton.jit
def _triton_mla_decode_stage1_kernel(
    q_nope_ptr,
    q_pe_ptr,
    cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    k_cent_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    window_span_ptr,
    scale,
    stride_qn_b,
    stride_qn_m,
    stride_qn_h,
    stride_qn_d,
    stride_qp_b,
    stride_qp_m,
    stride_qp_h,
    stride_qp_d,
    page_stride,
    slot_stride,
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
    NUM_HEADS: tl.constexpr,
    BLOCK_M_Q: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    D_NOPE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    D_ROPE: tl.constexpr,
    BLOCK_R: tl.constexpr,
    BLOCK_N: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    NORM_OFF: tl.constexpr,
    ROPE_OFF: tl.constexpr,
    K_BW: tl.constexpr,
    HAS_WINDOW_SPAN: tl.constexpr,
):
    """Split-K Stage 1 for compressed shared-latent MLA (3D decode & 4D MTP verify)."""
    bm = tl.program_id(0)
    h = tl.program_id(1)
    s = tl.program_id(2)

    b = bm // BLOCK_M_Q
    m_q = bm % BLOCK_M_Q

    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    if BLOCK_M_Q > 1:
        if HAS_WINDOW_SPAN:
            w_off = tl.load(window_span_ptr + 0).to(tl.int32)
            w_cnt = tl.load(window_span_ptr + 1).to(tl.int32)
            # Only verify positions owned by this rank in [seq_len - w_cnt, seq_len).
            eff_len = seq_len - w_cnt + tl.minimum(tl.maximum(m_q - w_off + 1, 0), w_cnt)
        else:
            eff_len = seq_len - BLOCK_M_Q + m_q + 1
    else:
        eff_len = seq_len
    eff_len = tl.maximum(eff_len, 0)

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_NOPE
    r_offs = tl.arange(0, BLOCK_R)
    r_mask = r_offs < D_ROPE

    mo_ptrs = (
        mid_out_ptr + bm * stride_mo_b + h * stride_mo_h + s * stride_mo_s + d_offs * stride_mo_d
    )
    ml_ptr = mid_lse_ptr + bm * stride_ml_b + h * stride_ml_h + s * stride_ml_s

    if eff_len <= 0:
        tl.store(mo_ptrs, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask)
        tl.store(ml_ptr, float("-inf"))
        return

    num_pages = (eff_len + PAGE_SIZE - 1) // PAGE_SIZE
    pages_per_split = (num_pages + num_splits - 1) // num_splits
    p_start = s * pages_per_split
    p_end = tl.minimum(p_start + pages_per_split, num_pages)
    if p_start >= p_end:
        tl.store(mo_ptrs, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask)
        tl.store(ml_ptr, float("-inf"))
        return

    qn_vec = tl.load(
        q_nope_ptr + b * stride_qn_b + m_q * stride_qn_m + h * stride_qn_h + d_offs * stride_qn_d,
        mask=d_mask,
        other=0.0,
    ).to(tl.float32)
    qp_vec = tl.load(
        q_pe_ptr + b * stride_qp_b + m_q * stride_qp_m + h * stride_qp_h + r_offs * stride_qp_d,
        mask=r_mask,
        other=0.0,
    ).to(tl.float32)

    m_i = float("-inf")
    l_i = 0.0
    acc = tl.zeros([BLOCK_D], dtype=tl.float32)

    for p_idx in range(p_start, p_end):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_byte_base = phys_page * page_stride
        page_base_tok = p_idx * PAGE_SIZE

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            k_valid = (n_offs < PAGE_SIZE) & (k_pos < eff_len)

            # Shared latent: K_nope == V_nope (kv_h = 0, PACKED_OFF = 0).
            kv_nope = _load_dequant_tile(
                cache_ptr,
                k_cent_ptr,
                page_byte_base,
                n_offs,
                d_offs,
                k_valid,
                d_mask,
                0,
                slot_stride,
                slot_stride,
                PACKED_OFF=0,
                NORM_OFF=NORM_OFF,
                PACKED_DIM=K_PACKED_DIM,
                BW=K_BW,
                VQ_MODE=False,
            )
            k_pe = _load_bf16_u8_tile(
                cache_ptr,
                page_byte_base,
                n_offs,
                r_offs,
                k_valid,
                r_mask,
                slot_stride,
                ROPE_OFF=ROPE_OFF,
            )

            qk = (
                tl.sum(kv_nope * qn_vec[None, :], axis=1) + tl.sum(k_pe * qp_vec[None, :], axis=1)
            ) * scale
            qk = tl.where(k_valid, qk, float("-inf"))

            m_ij = tl.max(qk, axis=0)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(k_valid, tl.exp(qk - m_new), 0.0)

            acc = acc * alpha + tl.sum(p[:, None] * kv_nope, axis=0)
            l_i = l_i * alpha + tl.sum(p, axis=0)
            m_i = m_new

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out_s = tl.where(l_i > 0.0, acc / safe_l, 0.0)
    lse_s = tl.where(l_i > 0.0, m_i + tl.log(safe_l), float("-inf"))
    tl.store(mo_ptrs, out_s, mask=d_mask)
    tl.store(ml_ptr, lse_s)


@triton.jit
def _triton_mla_decode_gqa_stage1_kernel(
    q_nope_ptr,
    q_pe_ptr,
    cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    k_cent_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    scale,
    stride_qn_b,
    stride_qn_h,
    stride_qn_d,
    stride_qp_b,
    stride_qp_h,
    stride_qp_d,
    page_stride,
    slot_stride,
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
    NUM_HEADS: tl.constexpr,
    BLOCK_H: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    D_NOPE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    D_ROPE: tl.constexpr,
    BLOCK_R: tl.constexpr,
    BLOCK_N: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    NORM_OFF: tl.constexpr,
    ROPE_OFF: tl.constexpr,
    K_BW: tl.constexpr,
):
    """GQA-grouped Tensor-Core ``tl.dot`` Split-K Stage 1 for shared-latent MLA decode."""
    b = tl.program_id(0)
    h_blk = tl.program_id(1)
    s = tl.program_id(2)

    h_offs = h_blk * BLOCK_H + tl.arange(0, BLOCK_H)
    h_mask = h_offs < NUM_HEADS
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_NOPE
    r_offs = tl.arange(0, BLOCK_R)
    r_mask = r_offs < D_ROPE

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
        tl.store(
            mo_ptrs,
            tl.zeros([BLOCK_H, BLOCK_D], dtype=tl.float32),
            mask=h_mask[:, None] & d_mask[None, :],
        )
        tl.store(ml_ptrs, tl.full([BLOCK_H], float("-inf"), dtype=tl.float32), mask=h_mask)
        return

    num_pages = (seq_len + PAGE_SIZE - 1) // PAGE_SIZE
    pages_per_split = (num_pages + num_splits - 1) // num_splits
    p_start = s * pages_per_split
    p_end = tl.minimum(p_start + pages_per_split, num_pages)
    if p_start >= p_end:
        tl.store(
            mo_ptrs,
            tl.zeros([BLOCK_H, BLOCK_D], dtype=tl.float32),
            mask=h_mask[:, None] & d_mask[None, :],
        )
        tl.store(ml_ptrs, tl.full([BLOCK_H], float("-inf"), dtype=tl.float32), mask=h_mask)
        return

    qn_blk = tl.load(
        q_nope_ptr
        + b * stride_qn_b
        + h_offs[:, None] * stride_qn_h
        + d_offs[None, :] * stride_qn_d,
        mask=h_mask[:, None] & d_mask[None, :],
        other=0.0,
    )
    qp_blk = tl.load(
        q_pe_ptr + b * stride_qp_b + h_offs[:, None] * stride_qp_h + r_offs[None, :] * stride_qp_d,
        mask=h_mask[:, None] & r_mask[None, :],
        other=0.0,
    )

    m_i = tl.full([BLOCK_H], float("-inf"), dtype=tl.float32)
    l_i = tl.zeros([BLOCK_H], dtype=tl.float32)
    acc = tl.zeros([BLOCK_H, BLOCK_D], dtype=tl.float32)

    for p_idx in range(p_start, p_end):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_byte_base = phys_page * page_stride
        page_base_tok = p_idx * PAGE_SIZE

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            k_valid = (n_offs < PAGE_SIZE) & (k_pos < seq_len)

            kv_nope = _load_dequant_tile(
                cache_ptr,
                k_cent_ptr,
                page_byte_base,
                n_offs,
                d_offs,
                k_valid,
                d_mask,
                0,
                slot_stride,
                slot_stride,
                PACKED_OFF=0,
                NORM_OFF=NORM_OFF,
                PACKED_DIM=K_PACKED_DIM,
                BW=K_BW,
                VQ_MODE=False,
            ).to(qn_blk.dtype)
            k_pe = _load_bf16_u8_tile(
                cache_ptr,
                page_byte_base,
                n_offs,
                r_offs,
                k_valid,
                r_mask,
                slot_stride,
                ROPE_OFF=ROPE_OFF,
            ).to(qp_blk.dtype)

            qk = (tl.dot(qn_blk, tl.trans(kv_nope)) + tl.dot(qp_blk, tl.trans(k_pe))) * scale
            qk = tl.where(k_valid[None, :], qk, float("-inf"))

            m_ij = tl.max(qk, axis=1)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(k_valid[None, :], tl.exp(qk - m_new[:, None]), 0.0)

            acc = acc * alpha[:, None] + tl.dot(p.to(kv_nope.dtype), kv_nope)
            l_i = l_i * alpha + tl.sum(p, axis=1)
            m_i = m_new

    valid_split = l_i > 0.0
    safe_l = tl.where(valid_split, l_i, 1.0)
    out_s = tl.where(valid_split[:, None], acc / safe_l[:, None], 0.0)
    lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))
    tl.store(mo_ptrs, out_s, mask=h_mask[:, None] & d_mask[None, :])
    tl.store(ml_ptrs, lse_s, mask=h_mask)


def triton_mla_decode(
    q_nope_rot: torch.Tensor,
    q_pe: torch.Tensor,
    kv_cache: torch.Tensor,
    k_centroids: torch.Tensor,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    *,
    scale: float,
    page_size: int,
    k_bit_width: int,
    k_packed_dim: int,
    norm_off: int,
    rope_off: int,
    out: torch.Tensor | None = None,
    attn_sink: torch.Tensor | None = None,
    lse_out: torch.Tensor | None = None,
    window_span: torch.Tensor | None = None,
    num_splits: int = 16,
) -> torch.Tensor:
    """Portable pure-Triton MLA decode (3D) & MTP verify (4D) over compressed slots."""
    is_4d = q_nope_rot.dim() == 4
    if is_4d:
        batch_size, block_m_q, num_heads, d_nope = (int(x) for x in q_nope_rot.shape)
        qn = q_nope_rot
        qp = q_pe
    else:
        batch_size, num_heads, d_nope = (int(x) for x in q_nope_rot.shape)
        block_m_q = 1
        qn = q_nope_rot.unsqueeze(1)
        qp = q_pe.unsqueeze(1)

    d_rope = int(qp.shape[-1])
    bm_total = batch_size * block_m_q
    block_d = lane_dim(d_nope)
    block_r = max(16, triton.next_power_of_2(d_rope))
    ps = int(page_size)
    block_n = min(max(16, triton.next_power_of_2(ps)), 32)
    splits = max(1, min(int(num_splits), 32))
    block_s = max(16, triton.next_power_of_2(splits))

    if out is None:
        out = torch.empty(q_nope_rot.shape, dtype=torch.float32, device=q_nope_rot.device)
    out_3d = out.view(bm_total, num_heads, d_nope)

    mid_out = torch.empty(
        (bm_total, num_heads, splits, d_nope), dtype=torch.float32, device=q_nope_rot.device
    )
    mid_lse = torch.empty(
        (bm_total, num_heads, splits), dtype=torch.float32, device=q_nope_rot.device
    )

    page_stride = int(kv_cache.stride(0))
    slot_stride = int(kv_cache.stride(1))
    has_ws = window_span is not None
    ws_ptr = window_span if has_ws else seq_lens

    use_gqa_tc = (not is_4d) and num_heads >= 8
    if use_gqa_tc:
        block_h = 16
        gqa_block_n = 16 if block_d >= 512 else block_n
        qn_3d = q_nope_rot
        qp_3d = q_pe
        _triton_mla_decode_gqa_stage1_kernel[(batch_size, triton.cdiv(num_heads, block_h), splits)](
            qn_3d,
            qp_3d,
            kv_cache,
            block_table,
            seq_lens,
            k_centroids,
            mid_out,
            mid_lse,
            float(scale),
            qn_3d.stride(0),
            qn_3d.stride(1),
            qn_3d.stride(2),
            qp_3d.stride(0),
            qp_3d.stride(1),
            qp_3d.stride(2),
            page_stride,
            slot_stride,
            block_table.stride(0),
            block_table.stride(1),
            seq_lens.stride(0),
            mid_out.stride(0),
            mid_out.stride(1),
            mid_out.stride(2),
            mid_out.stride(3),
            mid_lse.stride(0),
            mid_lse.stride(1),
            mid_lse.stride(2),
            splits,
            NUM_HEADS=num_heads,
            BLOCK_H=block_h,
            PAGE_SIZE=ps,
            D_NOPE=padded_dim(d_nope),
            BLOCK_D=block_d,
            D_ROPE=d_rope,
            BLOCK_R=block_r,
            BLOCK_N=gqa_block_n,
            K_PACKED_DIM=int(k_packed_dim),
            NORM_OFF=int(norm_off),
            ROPE_OFF=int(rope_off),
            K_BW=int(k_bit_width),
            num_warps=4,
            num_stages=_rocm_safe_stages(2),
        )
    else:
        _triton_mla_decode_stage1_kernel[(bm_total, num_heads, splits)](
            qn,
            qp,
            kv_cache,
            block_table,
            seq_lens,
            k_centroids,
            mid_out,
            mid_lse,
            ws_ptr,
            float(scale),
            qn.stride(0),
            qn.stride(1),
            qn.stride(2),
            qn.stride(3),
            qp.stride(0),
            qp.stride(1),
            qp.stride(2),
            qp.stride(3),
            page_stride,
            slot_stride,
            block_table.stride(0),
            block_table.stride(1),
            seq_lens.stride(0),
            mid_out.stride(0),
            mid_out.stride(1),
            mid_out.stride(2),
            mid_out.stride(3),
            mid_lse.stride(0),
            mid_lse.stride(1),
            mid_lse.stride(2),
            splits,
            NUM_HEADS=num_heads,
            BLOCK_M_Q=block_m_q,
            PAGE_SIZE=ps,
            D_NOPE=padded_dim(d_nope),
            BLOCK_D=block_d,
            D_ROPE=d_rope,
            BLOCK_R=block_r,
            BLOCK_N=block_n,
            K_PACKED_DIM=int(k_packed_dim),
            NORM_OFF=int(norm_off),
            ROPE_OFF=int(rope_off),
            K_BW=int(k_bit_width),
            HAS_WINDOW_SPAN=has_ws,
            num_warps=8 if block_d >= 512 else 4,
            num_stages=_rocm_safe_stages(2),
        )

    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else seq_lens
    return_lse = lse_out is not None
    if return_lse:
        assert lse_out is not None
        lse_2d = (
            lse_out.view(bm_total, num_heads)
            if lse_out.is_contiguous()
            else torch.empty((bm_total, num_heads), dtype=torch.float32, device=q_nope_rot.device)
        )
    else:
        lse_2d = mid_lse
    _triton_tkv_decode_stage2_kernel[(bm_total, num_heads)](
        mid_out,
        mid_lse,
        sink_ptr,
        out_3d,
        lse_2d,
        mid_out.stride(0),
        mid_out.stride(1),
        mid_out.stride(2),
        mid_out.stride(3),
        mid_lse.stride(0),
        mid_lse.stride(1),
        mid_lse.stride(2),
        out_3d.stride(0),
        out_3d.stride(1),
        out_3d.stride(2),
        lse_2d.stride(0) if return_lse else 0,
        lse_2d.stride(1) if return_lse else 0,
        splits,
        D_STORE=d_nope,
        BLOCK_D=block_d,
        BLOCK_S=block_s,
        HAS_SINK=has_sink,
        RETURN_LSE=return_lse,
        num_warps=8 if block_d >= 512 else 4,
    )
    if return_lse and lse_out is not None and not lse_out.is_contiguous():
        lse_out.copy_(lse_2d.view_as(lse_out))

    return out


@triton.jit
def _triton_latent_mqa_decode_stage1_kernel(
    q_ptr,
    cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    page_stride,
    slot_stride,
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
    PAGE_SIZE: tl.constexpr,
    D_NOPE: tl.constexpr,
    BLOCK_D: tl.constexpr,
    D_ROPE: tl.constexpr,
    BLOCK_R: tl.constexpr,
    BLOCK_N: tl.constexpr,
    NOPE_OFF: tl.constexpr,
    SCALE_OFF: tl.constexpr,
    ROPE_OFF: tl.constexpr,
    GROUP_SIZE: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    USE_HW_FP8: tl.constexpr,
):
    """Split-K Stage 1 for FP8 E4M3FN / E8M0 shared-latent MQA decode."""
    b = tl.program_id(0)
    h = tl.program_id(1)
    s = tl.program_id(2)

    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < D_NOPE
    r_offs = tl.arange(0, BLOCK_R)
    r_mask = r_offs < D_ROPE

    mo_ptrs = (
        mid_out_ptr + b * stride_mo_b + h * stride_mo_h + s * stride_mo_s + d_offs * stride_mo_d
    )
    ml_ptr = mid_lse_ptr + b * stride_ml_b + h * stride_ml_h + s * stride_ml_s

    if seq_len <= 0:
        tl.store(mo_ptrs, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask)
        tl.store(ml_ptr, float("-inf"))
        return

    kv_start = tl.maximum(0, seq_len - SLIDING_WINDOW) if SLIDING_WINDOW > 0 else 0
    first_page = kv_start // PAGE_SIZE
    end_page = (seq_len + PAGE_SIZE - 1) // PAGE_SIZE
    num_pages = end_page - first_page
    pages_per_split = (num_pages + num_splits - 1) // num_splits
    p_start = first_page + s * pages_per_split
    p_end = tl.minimum(p_start + pages_per_split, end_page)
    if p_start >= p_end:
        tl.store(mo_ptrs, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask)
        tl.store(ml_ptr, float("-inf"))
        return

    qn_vec = tl.load(
        q_ptr + b * stride_q_b + h * stride_q_h + d_offs * stride_q_d,
        mask=d_mask,
        other=0.0,
    ).to(tl.float32)
    qp_vec = tl.load(
        q_ptr + b * stride_q_b + h * stride_q_h + (D_NOPE + r_offs) * stride_q_d,
        mask=r_mask,
        other=0.0,
    ).to(tl.float32)

    m_i = float("-inf")
    l_i = 0.0
    acc = tl.zeros([BLOCK_D], dtype=tl.float32)
    grp_offs = d_offs // GROUP_SIZE

    for p_idx in range(p_start, p_end):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_byte_base = phys_page * page_stride
        page_base_tok = p_idx * PAGE_SIZE

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            k_valid = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= kv_start)
            tok_base = page_byte_base + n_offs.to(tl.int64)[:, None] * slot_stride

            fp8_u8 = tl.load(
                cache_ptr + tok_base + NOPE_OFF + d_offs.to(tl.int64)[None, :],
                mask=k_valid[:, None] & d_mask[None, :],
                other=0,
            )
            e8m0_u8 = tl.load(
                cache_ptr + tok_base + SCALE_OFF + grp_offs.to(tl.int64)[None, :],
                mask=k_valid[:, None] & d_mask[None, :],
                other=127,
            ).to(tl.uint32)
            grp_scale = tl.where(
                e8m0_u8 == 0,
                0.0,
                (e8m0_u8 << 23).to(tl.float32, bitcast=True),
            )
            if USE_HW_FP8:
                kv_nope = fp8_u8.to(tl.float8e4nv, bitcast=True).to(tl.float32) * grp_scale
            else:
                kv_nope = _decode_fp8_e4m3fn_u8(fp8_u8) * grp_scale
            k_pe = _load_bf16_u8_tile(
                cache_ptr,
                page_byte_base,
                n_offs,
                r_offs,
                k_valid,
                r_mask,
                slot_stride,
                ROPE_OFF=ROPE_OFF,
            )

            qk = (
                tl.sum(kv_nope * qn_vec[None, :], axis=1) + tl.sum(k_pe * qp_vec[None, :], axis=1)
            ) * scale
            qk = tl.where(k_valid, qk, float("-inf"))

            m_ij = tl.max(qk, axis=0)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(k_valid, tl.exp(qk - m_new), 0.0)

            acc = acc * alpha + tl.sum(p[:, None] * kv_nope, axis=0)
            l_i = l_i * alpha + tl.sum(p, axis=0)
            m_i = m_new

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out_s = tl.where(l_i > 0.0, acc / safe_l, 0.0)
    lse_s = tl.where(l_i > 0.0, m_i + tl.log(safe_l), float("-inf"))
    tl.store(mo_ptrs, out_s, mask=d_mask)
    tl.store(ml_ptr, lse_s)


def triton_latent_mqa_decode(
    q: torch.Tensor,
    kv_cache: torch.Tensor,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    *,
    scale: float,
    page_size: int,
    rope_head_dim: int,
    group: int,
    out: torch.Tensor | None = None,
    sliding_window: int = 0,
    num_splits: int = 16,
) -> torch.Tensor:
    """Portable pure-Triton Split-K decode over FP8 E4M3FN / E8M0 shared-latent slots."""
    from tkv.kernels.turbo_attn_decode_latent_mqa import latent_slot_layout

    batch_size, num_heads, head_dim = (int(x) for x in q.shape)
    nope_off, scale_off, rope_off, nope_dim = latent_slot_layout(
        head_dim, int(rope_head_dim), int(group)
    )
    block_d = lane_dim(nope_dim)
    block_r = max(16, triton.next_power_of_2(int(rope_head_dim)))
    ps = int(page_size)
    block_n = min(max(16, triton.next_power_of_2(ps)), 32)
    splits = max(1, min(int(num_splits), 32))
    block_s = max(16, triton.next_power_of_2(splits))
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0

    if out is None:
        out = torch.empty((batch_size, num_heads, nope_dim), dtype=q.dtype, device=q.device)

    mid_out = torch.empty(
        (batch_size, num_heads, splits, nope_dim), dtype=torch.float32, device=q.device
    )
    mid_lse = torch.empty((batch_size, num_heads, splits), dtype=torch.float32, device=q.device)

    _triton_latent_mqa_decode_stage1_kernel[(batch_size, num_heads, splits)](
        q,
        kv_cache,
        block_table,
        seq_lens,
        mid_out,
        mid_lse,
        float(scale),
        q.stride(0),
        q.stride(1),
        q.stride(2),
        int(kv_cache.stride(0)),
        int(kv_cache.stride(1)),
        block_table.stride(0),
        block_table.stride(1),
        seq_lens.stride(0),
        mid_out.stride(0),
        mid_out.stride(1),
        mid_out.stride(2),
        mid_out.stride(3),
        mid_lse.stride(0),
        mid_lse.stride(1),
        mid_lse.stride(2),
        splits,
        PAGE_SIZE=ps,
        D_NOPE=nope_dim,
        BLOCK_D=block_d,
        D_ROPE=int(rope_head_dim),
        BLOCK_R=block_r,
        BLOCK_N=block_n,
        NOPE_OFF=int(nope_off),
        SCALE_OFF=int(scale_off),
        ROPE_OFF=int(rope_off),
        GROUP_SIZE=int(group),
        SLIDING_WINDOW=win,
        USE_HW_FP8=_supports_hw_fp8(q.device),
        num_warps=8 if block_d >= 512 else 4,
        num_stages=_rocm_safe_stages(2),
    )

    _triton_tkv_decode_stage2_kernel[(batch_size, num_heads)](
        mid_out,
        mid_lse,
        seq_lens,
        out,
        mid_lse,
        mid_out.stride(0),
        mid_out.stride(1),
        mid_out.stride(2),
        mid_out.stride(3),
        mid_lse.stride(0),
        mid_lse.stride(1),
        mid_lse.stride(2),
        out.stride(0),
        out.stride(1),
        out.stride(2),
        0,
        0,
        splits,
        D_STORE=nope_dim,
        BLOCK_D=block_d,
        BLOCK_S=block_s,
        HAS_SINK=False,
        RETURN_LSE=False,
        num_warps=8 if block_d >= 512 else 4,
    )
    return out
