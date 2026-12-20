# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Pure-Triton uncompressed BF16/FP16 paged bypass attention kernels.

Used by :class:`tkv.runtime.bypass_bf16.BypassBf16Attend` when
``TKV_ENGINE=triton`` or automatically on non-CUDA accelerators (ROCm / XPU).
Operates directly on the fused ``(num_pages, page_size, 2 * H_kv * D)`` bypass
slab with zero CUDA/``nvcc`` dependency and full CUDA/HIP-graph capturability.
"""

from __future__ import annotations

import torch
import triton
import triton.language as tl

from tkv.kernels.triton_paged_attn import _rocm_safe_stages


@triton.jit
def _triton_bypass_decode_csr_gqa_s1_kernel(
    q_ptr,
    kv_ptr,
    indptr_ptr,
    indices_ptr,
    lpl_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    stride_kv_page,
    stride_kv_tok,
    stride_kv_plane,
    stride_kv_head,
    stride_kv_d,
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
    HEAD_DIM: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    SINGLE_STAGE: tl.constexpr = False,
    HAS_SINK: tl.constexpr = False,
):
    """GQA-grouped Tensor-Core Split-K Stage 1 (or 1-launch single-stage) over CSR bypass KV."""
    b = tl.program_id(0)
    kv_h = tl.program_id(1)
    s = tl.program_id(2)

    g_offs = tl.arange(0, BLOCK_G)
    g_mask = g_offs < GQA_RATIO
    h_offs = kv_h * GQA_RATIO + g_offs
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < HEAD_DIM

    p_start = tl.load(indptr_ptr + b).to(tl.int32)
    p_end = tl.load(indptr_ptr + b + 1).to(tl.int32)
    num_pages = p_end - p_start
    lpl = tl.load(lpl_ptr + b).to(tl.int32)
    seq_len = tl.where(num_pages > 0, (num_pages - 1) * PAGE_SIZE + lpl, 0)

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
        phys_page = tl.load(indices_ptr + p_start + p_idx).to(tl.int64)
        page_base_tok = p_idx * PAGE_SIZE
        kv_page_base = kv_ptr + phys_page * stride_kv_page + kv_h * stride_kv_head

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            tok_mask = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= win_start)

            kv_ptrs = kv_page_base + n_offs[:, None] * stride_kv_tok + d_offs[None, :] * stride_kv_d
            k_tile = tl.load(
                kv_ptrs,
                mask=tok_mask[:, None] & d_mask[None, :],
                other=0.0,
            ).to(q_group.dtype)

            qk = tl.dot(q_group, tl.trans(k_tile)) * scale
            qk = tl.where(tok_mask[None, :], qk, float("-inf"))

            m_ij = tl.max(qk, axis=1)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(tok_mask[None, :], tl.exp(qk - m_new[:, None]), 0.0)

            v_tile = tl.load(
                kv_ptrs + stride_kv_plane,
                mask=tok_mask[:, None] & d_mask[None, :],
                other=0.0,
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
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split[:, None], acc / safe_l[:, None], 0.0)
        tl.store(
            mo_ptrs,
            out_s.to(mid_out_ptr.dtype.element_ty),
            mask=g_mask[:, None] & d_mask[None, :],
        )
    else:
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split[:, None], acc / safe_l[:, None], 0.0)
        lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))
        tl.store(mo_ptrs, out_s, mask=g_mask[:, None] & d_mask[None, :])
        tl.store(ml_ptrs, lse_s, mask=g_mask)


@triton.jit
def _triton_bypass_decode_csr_s1_kernel(
    q_ptr,
    kv_ptr,
    indptr_ptr,
    indices_ptr,
    lpl_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    stride_kv_page,
    stride_kv_tok,
    stride_kv_plane,
    stride_kv_head,
    stride_kv_d,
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
    HEAD_DIM: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    SINGLE_STAGE: tl.constexpr = False,
    HAS_SINK: tl.constexpr = False,
):
    """Per-Q-head Split-K Stage 1 (or 1-launch single-stage) fallback for MHA / head_dim >= 512."""
    b = tl.program_id(0)
    h = tl.program_id(1)
    s = tl.program_id(2)
    kv_h = h // GQA_RATIO

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < HEAD_DIM

    p_start = tl.load(indptr_ptr + b).to(tl.int32)
    p_end = tl.load(indptr_ptr + b + 1).to(tl.int32)
    num_pages = p_end - p_start
    lpl = tl.load(lpl_ptr + b).to(tl.int32)
    seq_len = tl.where(num_pages > 0, (num_pages - 1) * PAGE_SIZE + lpl, 0)

    mo_base = mid_out_ptr + b * stride_mo_b + h * stride_mo_h + s * stride_mo_s
    ml_addr = mid_lse_ptr + b * stride_ml_b + h * stride_ml_h + s * stride_ml_s

    if seq_len <= 0:
        if SINGLE_STAGE:
            tl.store(
                mo_base + d_offs * stride_mo_d,
                tl.zeros([BLOCK_D], dtype=mid_out_ptr.dtype.element_ty),
                mask=d_mask,
            )
        else:
            tl.store(ml_addr, float("-inf"))
            tl.store(
                mo_base + d_offs * stride_mo_d, tl.zeros([BLOCK_D], dtype=tl.float32), mask=d_mask
            )
        return

    win_start = tl.maximum(0, seq_len - SLIDING_WINDOW) if SLIDING_WINDOW > 0 else 0
    first_page = win_start // PAGE_SIZE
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
        phys_page = tl.load(indices_ptr + p_start + p_idx).to(tl.int64)
        page_base_tok = p_idx * PAGE_SIZE
        kv_page_base = kv_ptr + phys_page * stride_kv_page + kv_h * stride_kv_head

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            tok_mask = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= win_start)

            kv_ptrs = kv_page_base + n_offs[:, None] * stride_kv_tok + d_offs[None, :] * stride_kv_d
            k_tile = tl.load(
                kv_ptrs,
                mask=tok_mask[:, None] & d_mask[None, :],
                other=0.0,
            ).to(tl.float32)
            qk = tl.sum(k_tile * q_scaled[None, :], axis=1)
            qk = tl.where(tok_mask, qk, float("-inf"))

            m_ij = tl.max(qk, axis=0)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(tok_mask, tl.exp(qk - m_new), 0.0)

            v_tile = tl.load(
                kv_ptrs + stride_kv_plane,
                mask=tok_mask[:, None] & d_mask[None, :],
                other=0.0,
            ).to(tl.float32)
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
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split, acc / safe_l, 0.0)
        tl.store(
            mo_base + d_offs * stride_mo_d,
            out_s.to(mid_out_ptr.dtype.element_ty),
            mask=d_mask,
        )
    else:
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split, acc / safe_l, 0.0)
        lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))
        tl.store(mo_base + d_offs * stride_mo_d, out_s, mask=d_mask)
        tl.store(ml_addr, lse_s)


@triton.jit
def _triton_bypass_prefill_kernel(
    q_ptr,
    k_ptr,
    v_ptr,
    cu_seqlens_q_ptr,
    seq_lens_ptr,
    bt_ptr,
    sink_ptr,
    tree_mask_ptr,
    out_ptr,
    scale,
    stride_q_tok,
    stride_q_h,
    stride_q_d,
    stride_k_page,
    stride_k_tok,
    stride_k_h,
    stride_k_d,
    stride_v_page,
    stride_v_tok,
    stride_v_h,
    stride_v_d,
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
    GQA_RATIO: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    HEAD_DIM: tl.constexpr,
    BLOCK_M: tl.constexpr,
    BLOCK_N: tl.constexpr,
    BLOCK_D: tl.constexpr,
    CAUSAL: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    HAS_SINK: tl.constexpr,
    HAS_TREE_MASK: tl.constexpr,
):
    """Tiled online FlashAttention prefill over uncompressed paged K/V views."""
    m_block = tl.program_id(0)
    b = tl.program_id(1)
    h = tl.program_id(2)
    kv_h = h // GQA_RATIO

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
    d_mask = d_offs < HEAD_DIM

    q_offset_base = seq_len - n_q
    q_abs_pos = q_offset_base + m_offs
    q_pos_min = q_offset_base + m_start
    q_pos_max = tl.minimum(seq_len - 1, q_offset_base + m_start + BLOCK_M - 1)

    kv_end = tl.minimum(seq_len, q_pos_max + 1) if CAUSAL else seq_len
    if SLIDING_WINDOW > 0:
        kv_start = tl.maximum(0, q_pos_min - SLIDING_WINDOW + 1)
        if not CAUSAL:
            kv_end = tl.minimum(seq_len, q_pos_max + SLIDING_WINDOW)
    else:
        kv_start = 0

    first_page = kv_start // PAGE_SIZE
    end_page = (kv_end + PAGE_SIZE - 1) // PAGE_SIZE

    q_ptrs = (
        q_ptr
        + (q_start + m_offs[:, None]) * stride_q_tok
        + h * stride_q_h
        + d_offs[None, :] * stride_q_d
    )
    q_tile = tl.load(q_ptrs, mask=m_mask[:, None] & d_mask[None, :], other=0.0)

    m_i = tl.full([BLOCK_M], float("-inf"), dtype=tl.float32)
    l_i = tl.zeros([BLOCK_M], dtype=tl.float32)
    acc = tl.zeros([BLOCK_M, BLOCK_D], dtype=tl.float32)

    for p_idx in range(first_page, end_page):
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_base_tok = p_idx * PAGE_SIZE
        k_page_base = k_ptr + phys_page * stride_k_page + kv_h * stride_k_h
        v_page_base = v_ptr + phys_page * stride_v_page + kv_h * stride_v_h

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            k_valid = (n_offs < PAGE_SIZE) & (k_pos < kv_end) & (k_pos >= kv_start)

            k_tile = tl.load(
                k_page_base + n_offs[:, None] * stride_k_tok + d_offs[None, :] * stride_k_d,
                mask=k_valid[:, None] & d_mask[None, :],
                other=0.0,
            ).to(q_tile.dtype)

            qk = tl.dot(q_tile, tl.trans(k_tile)) * scale
            attn_mask = k_valid[None, :]
            if HAS_TREE_MASK:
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

            v_tile = tl.load(
                v_page_base + n_offs[:, None] * stride_v_tok + d_offs[None, :] * stride_v_d,
                mask=k_valid[:, None] & d_mask[None, :],
                other=0.0,
            ).to(q_tile.dtype)

            acc = acc * alpha[:, None] + tl.dot(p.to(v_tile.dtype), v_tile)
            l_i = l_i * alpha + tl.sum(p, axis=1)
            m_i = m_new

    if HAS_SINK:
        sink_val = tl.load(sink_ptr + h).to(tl.float32)
        m_final = tl.maximum(m_i, sink_val)
        scale_old = tl.where(m_i > float("-inf"), tl.exp(m_i - m_final), 0.0)
        acc = acc * scale_old[:, None]
        l_i = l_i * scale_old + tl.exp(sink_val - m_final)

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out = tl.where(l_i[:, None] > 0.0, acc / safe_l[:, None], 0.0)
    out_ptrs = (
        out_ptr
        + (q_start + m_offs[:, None]) * stride_o_tok
        + h * stride_o_h
        + d_offs[None, :] * stride_o_d
    )
    tl.store(out_ptrs, out.to(out_ptr.dtype.element_ty), mask=m_mask[:, None] & d_mask[None, :])


def triton_bypass_decode_csr(
    q: torch.Tensor,
    kv_cache: torch.Tensor,
    *,
    indptr: torch.Tensor,
    indices: torch.Tensor,
    last_page_len: torch.Tensor,
    num_tokens: int,
    num_kv_heads: int,
    head_dim: int,
    page_size: int,
    scale: float,
    out: torch.Tensor,
    mid_out: torch.Tensor | None = None,
    mid_lse: torch.Tensor | None = None,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
    num_splits: int = 8,
) -> None:
    """Split-K (or 1-launch single-stage when ``num_splits == 1``) decode over a bypass slab."""
    from tkv.kernels.triton_paged_attn import _triton_tkv_decode_stage2_kernel

    b = int(num_tokens)
    if b <= 0:
        return
    num_heads = int(q.shape[1])
    gqa_ratio = num_heads // int(num_kv_heads)
    block_d = max(16, triton.next_power_of_2(int(head_dim)))
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0
    splits = max(1, int(num_splits))
    single_stage = splits == 1

    kv_5d = kv_cache.view(
        int(kv_cache.shape[0]), int(page_size), 2, int(num_kv_heads), int(head_dim)
    )
    q_live = q[:b]
    out_live = out[:b]

    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else indptr

    if single_stage:
        s1_out = out_live
        s1_out_s0, s1_out_s1, s1_out_s2, s1_out_s3 = (
            out_live.stride(0),
            out_live.stride(1),
            0,
            out_live.stride(2),
        )
        s1_lse = indptr
        s1_lse_s0 = s1_lse_s1 = s1_lse_s2 = 0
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

    if 2 <= gqa_ratio <= 16 and block_d <= 256:
        block_n = min(max(16, triton.next_power_of_2(page_size)), 32 if block_d >= 256 else 64)
        _triton_bypass_decode_csr_gqa_s1_kernel[(b, int(num_kv_heads), splits)](
            q_live,
            kv_5d,
            indptr,
            indices,
            last_page_len,
            s1_out,
            s1_lse,
            sink_ptr,
            float(scale),
            q_live.stride(0),
            q_live.stride(1),
            q_live.stride(2),
            kv_5d.stride(0),
            kv_5d.stride(1),
            kv_5d.stride(2),
            kv_5d.stride(3),
            kv_5d.stride(4),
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
            PAGE_SIZE=int(page_size),
            HEAD_DIM=int(head_dim),
            BLOCK_D=block_d,
            BLOCK_N=block_n,
            SLIDING_WINDOW=win,
            SINGLE_STAGE=single_stage,
            HAS_SINK=has_sink,
            num_warps=4,
            num_stages=_rocm_safe_stages(2),
        )
    else:
        block_n = (
            min(max(16, triton.next_power_of_2(page_size)), 16)
            if block_d >= 512
            else min(max(16, triton.next_power_of_2(page_size)), 32 if block_d >= 256 else 64)
        )
        _triton_bypass_decode_csr_s1_kernel[(b, num_heads, splits)](
            q_live,
            kv_5d,
            indptr,
            indices,
            last_page_len,
            s1_out,
            s1_lse,
            sink_ptr,
            float(scale),
            q_live.stride(0),
            q_live.stride(1),
            q_live.stride(2),
            kv_5d.stride(0),
            kv_5d.stride(1),
            kv_5d.stride(2),
            kv_5d.stride(3),
            kv_5d.stride(4),
            s1_out_s0,
            s1_out_s1,
            s1_out_s2,
            s1_out_s3,
            s1_lse_s0,
            s1_lse_s1,
            s1_lse_s2,
            splits,
            GQA_RATIO=gqa_ratio,
            PAGE_SIZE=int(page_size),
            HEAD_DIM=int(head_dim),
            BLOCK_D=block_d,
            BLOCK_N=block_n,
            SLIDING_WINDOW=win,
            SINGLE_STAGE=single_stage,
            HAS_SINK=has_sink,
            num_warps=4,
        )

    if single_stage:
        return

    assert mid_out is not None and mid_lse is not None
    block_s = max(1, triton.next_power_of_2(max(splits, int(mid_lse.shape[2]))))
    _triton_tkv_decode_stage2_kernel[(b, num_heads)](
        mid_out,
        mid_lse,
        sink_ptr,
        out_live,
        mid_lse,
        mid_out.stride(0),
        mid_out.stride(1),
        mid_out.stride(2),
        mid_out.stride(3),
        mid_lse.stride(0),
        mid_lse.stride(1),
        mid_lse.stride(2),
        out_live.stride(0),
        out_live.stride(1),
        out_live.stride(2),
        0,
        0,
        splits,
        D_STORE=int(head_dim),
        BLOCK_D=block_d,
        BLOCK_S=block_s,
        HAS_SINK=has_sink,
        RETURN_LSE=False,
        num_warps=8 if block_d >= 512 else 4,
    )


def triton_bypass_prefill(
    q: torch.Tensor,
    k_view: torch.Tensor,
    v_view: torch.Tensor,
    *,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    num_tokens: int,
    num_kv_heads: int,
    head_dim: int,
    page_size: int,
    scale: float,
    causal: bool,
    out: torch.Tensor,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
    ancestor_mask: torch.Tensor | None = None,
) -> None:
    """Tiled online FlashAttention prefill over uncompressed paged K/V views."""
    batch_size = int(seq_lens.shape[0])
    n_tok = int(num_tokens)
    if batch_size <= 0 or n_tok <= 0:
        return
    num_heads = int(q.shape[1])
    gqa_ratio = num_heads // int(num_kv_heads)
    block_d = max(16, triton.next_power_of_2(int(head_dim)))
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0
    max_q = n_tok

    if block_d >= 512:
        block_m, block_n, num_warps, num_stages = 16, 16, 4, 2
    elif block_d >= 256:
        block_m = 16 if max_q <= 16 else 32
        block_n = min(max(16, triton.next_power_of_2(page_size)), 32)
        num_warps, num_stages = 4, 2
    else:
        block_m = 64 if max_q > 32 else (16 if max_q <= 16 else 32)
        block_n = min(max(16, triton.next_power_of_2(page_size)), 64)
        num_warps, num_stages = 4, 3 if max_q > 32 else 2

    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else seq_lens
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

    q_live = q[:n_tok]
    out_live = out[:n_tok]

    _triton_bypass_prefill_kernel[(triton.cdiv(max_q, block_m), batch_size, num_heads)](
        q_live,
        k_view,
        v_view,
        cu_seqlens_q,
        seq_lens,
        block_table,
        sink_ptr,
        tm,
        out_live,
        float(scale),
        q_live.stride(0),
        q_live.stride(1),
        q_live.stride(2),
        k_view.stride(0),
        k_view.stride(1),
        k_view.stride(2),
        k_view.stride(3),
        v_view.stride(0),
        v_view.stride(1),
        v_view.stride(2),
        v_view.stride(3),
        cu_seqlens_q.stride(0),
        seq_lens.stride(0),
        block_table.stride(0),
        block_table.stride(1),
        stride_tm_b,
        stride_tm_q,
        stride_tm_k,
        out_live.stride(0),
        out_live.stride(1),
        out_live.stride(2),
        GQA_RATIO=gqa_ratio,
        PAGE_SIZE=int(page_size),
        HEAD_DIM=int(head_dim),
        BLOCK_M=block_m,
        BLOCK_N=block_n,
        BLOCK_D=block_d,
        CAUSAL=bool(causal),
        SLIDING_WINDOW=win,
        HAS_SINK=has_sink,
        HAS_TREE_MASK=has_tree,
        num_warps=num_warps,
        num_stages=_rocm_safe_stages(num_stages),
    )


@triton.jit
def _triton_varlen_raw_prefill_kernel(
    q_ptr,
    k_ptr,
    v_ptr,
    cu_seqlens_ptr,
    sink_ptr,
    out_ptr,
    scale,
    stride_q_tok,
    stride_q_h,
    stride_q_d,
    stride_k_tok,
    stride_k_h,
    stride_k_d,
    stride_v_tok,
    stride_v_h,
    stride_v_d,
    stride_cu,
    stride_o_tok,
    stride_o_h,
    stride_o_d,
    GQA_RATIO: tl.constexpr,
    HEAD_DIM: tl.constexpr,
    BLOCK_M: tl.constexpr,
    BLOCK_N: tl.constexpr,
    BLOCK_D: tl.constexpr,
    CAUSAL: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    HAS_SINK: tl.constexpr,
):
    """Tiled online FlashAttention over flat varlen raw-bf16/fp16 Q/K/V (first-chunk bypass)."""
    m_block = tl.program_id(0)
    b = tl.program_id(1)
    h = tl.program_id(2)
    kv_h = h // GQA_RATIO

    seq_start = tl.load(cu_seqlens_ptr + b * stride_cu).to(tl.int32)
    seq_end = tl.load(cu_seqlens_ptr + (b + 1) * stride_cu).to(tl.int32)
    seq_len = seq_end - seq_start

    m_start = m_block * BLOCK_M
    if m_start >= seq_len or seq_len <= 0:
        return

    m_offs = m_start + tl.arange(0, BLOCK_M)
    m_mask = m_offs < seq_len
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < HEAD_DIM

    kv_end = tl.minimum(seq_len, m_start + BLOCK_M) if CAUSAL else seq_len
    if SLIDING_WINDOW > 0:
        kv_start = tl.maximum(0, m_start - SLIDING_WINDOW + 1)
        if not CAUSAL:
            kv_end = tl.minimum(seq_len, m_start + BLOCK_M - 1 + SLIDING_WINDOW)
    else:
        kv_start = 0

    q_ptrs = (
        q_ptr
        + (seq_start + m_offs[:, None]) * stride_q_tok
        + h * stride_q_h
        + d_offs[None, :] * stride_q_d
    )
    q_tile = tl.load(q_ptrs, mask=m_mask[:, None] & d_mask[None, :], other=0.0)

    m_i = tl.full([BLOCK_M], float("-inf"), dtype=tl.float32)
    l_i = tl.zeros([BLOCK_M], dtype=tl.float32)
    acc = tl.zeros([BLOCK_M, BLOCK_D], dtype=tl.float32)

    k_head_base = k_ptr + kv_h * stride_k_h
    v_head_base = v_ptr + kv_h * stride_v_h

    for k_start in range(kv_start, kv_end, BLOCK_N):
        n_offs = k_start + tl.arange(0, BLOCK_N)
        k_valid = n_offs < kv_end

        k_tile = tl.load(
            k_head_base
            + (seq_start + n_offs[:, None]) * stride_k_tok
            + d_offs[None, :] * stride_k_d,
            mask=k_valid[:, None] & d_mask[None, :],
            other=0.0,
        ).to(q_tile.dtype)

        qk = tl.dot(q_tile, tl.trans(k_tile)) * scale
        attn_mask = k_valid[None, :]
        if CAUSAL:
            attn_mask = attn_mask & (n_offs[None, :] <= m_offs[:, None])
            if SLIDING_WINDOW > 0:
                attn_mask = attn_mask & (n_offs[None, :] > m_offs[:, None] - SLIDING_WINDOW)
        elif SLIDING_WINDOW > 0:
            attn_mask = attn_mask & (tl.abs(n_offs[None, :] - m_offs[:, None]) < SLIDING_WINDOW)

        qk = tl.where(attn_mask, qk, float("-inf"))
        m_ij = tl.max(qk, axis=1)
        m_new = tl.maximum(m_i, m_ij)
        alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
        p = tl.where(attn_mask, tl.exp(qk - m_new[:, None]), 0.0)

        v_tile = tl.load(
            v_head_base
            + (seq_start + n_offs[:, None]) * stride_v_tok
            + d_offs[None, :] * stride_v_d,
            mask=k_valid[:, None] & d_mask[None, :],
            other=0.0,
        ).to(q_tile.dtype)

        acc = acc * alpha[:, None] + tl.dot(p.to(v_tile.dtype), v_tile)
        l_i = l_i * alpha + tl.sum(p, axis=1)
        m_i = m_new

    if HAS_SINK:
        sink_val = tl.load(sink_ptr + h).to(tl.float32)
        m_final = tl.maximum(m_i, sink_val)
        scale_old = tl.where(m_i > float("-inf"), tl.exp(m_i - m_final), 0.0)
        acc = acc * scale_old[:, None]
        l_i = l_i * scale_old + tl.exp(sink_val - m_final)

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out = tl.where(l_i[:, None] > 0.0, acc / safe_l[:, None], 0.0)
    out_ptrs = (
        out_ptr
        + (seq_start + m_offs[:, None]) * stride_o_tok
        + h * stride_o_h
        + d_offs[None, :] * stride_o_d
    )
    tl.store(out_ptrs, out.to(out_ptr.dtype.element_ty), mask=m_mask[:, None] & d_mask[None, :])


def triton_varlen_raw_prefill(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    cu_seqlens: torch.Tensor,
    out: torch.Tensor,
    *,
    max_seqlen: int,
    scale: float,
    causal: bool = True,
    sliding_window: int = 0,
    attn_sink: torch.Tensor | None = None,
) -> None:
    """Portable pure-Triton varlen raw-bf16 FlashAttention for first-chunk prefill bypass."""
    batch_size = int(cu_seqlens.shape[0]) - 1
    max_q = int(max_seqlen) if int(max_seqlen) > 0 else int(q.shape[0])
    if batch_size <= 0 or max_q <= 0 or int(q.shape[0]) <= 0:
        return

    num_heads = int(q.shape[1])
    num_kv_heads = int(k.shape[1])
    head_dim = int(q.shape[2])
    gqa_ratio = num_heads // num_kv_heads
    block_d = max(16, triton.next_power_of_2(head_dim))
    win = int(sliding_window) if sliding_window is not None and int(sliding_window) > 0 else 0

    if block_d >= 512:
        block_m, block_n, num_warps, num_stages = 16, 16, 4, 2
    elif block_d >= 256:
        block_m = 16 if max_q <= 16 else 32
        block_n, num_warps, num_stages = 32, 4, 2
    else:
        block_m = 64 if max_q > 32 else (16 if max_q <= 16 else 32)
        block_n = 64
        num_warps, num_stages = 4, 3 if max_q > 32 else 2

    has_sink = attn_sink is not None
    sink_ptr = attn_sink if has_sink else cu_seqlens

    _triton_varlen_raw_prefill_kernel[(triton.cdiv(max_q, block_m), batch_size, num_heads)](
        q,
        k,
        v,
        cu_seqlens,
        sink_ptr,
        out,
        float(scale),
        q.stride(0),
        q.stride(1),
        q.stride(2),
        k.stride(0),
        k.stride(1),
        k.stride(2),
        v.stride(0),
        v.stride(1),
        v.stride(2),
        cu_seqlens.stride(0),
        out.stride(0),
        out.stride(1),
        out.stride(2),
        GQA_RATIO=gqa_ratio,
        HEAD_DIM=head_dim,
        BLOCK_M=block_m,
        BLOCK_N=block_n,
        BLOCK_D=block_d,
        CAUSAL=bool(causal),
        SLIDING_WINDOW=win,
        HAS_SINK=has_sink,
        num_warps=num_warps,
        num_stages=_rocm_safe_stages(num_stages),
    )
