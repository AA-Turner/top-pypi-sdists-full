# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Internal ``@triton.jit`` kernels for portable pure-Triton paged-KV attention.

Public launchers live in :mod:`tkv.kernels.triton_paged`. Every kernel takes
separate general strided 4D ``k_cache`` and ``v_cache`` tensors of logical
shape ``(num_blocks, block_size, num_kv_heads, head_dim)`` so callers can pass
zero-copy views of any engine's paged KV layout:

- ``arbi-serve`` 5D NHD slab ``(num_pages, 2, page_size, H_kv, D)`` via
  ``kv_5d[:, 0], kv_5d[:, 1]``;
- vLLM 5D ``(2, num_blocks, block_size, H_kv, D)`` via
  ``kv_cache[0], kv_cache[1]``;
- SGLang / separate contiguous ``(num_blocks, block_size, H_kv, D)`` or
  transposed HND ``(num_blocks, H_kv, block_size, D).transpose(1, 2)``.
"""

from __future__ import annotations

import triton
import triton.language as tl


@triton.jit
def _scatter_kv_kernel(
    k_cache_ptr,
    v_cache_ptr,
    k_ptr,
    v_ptr,
    slot_ptr,
    stride_kc_page,
    stride_kc_tok,
    stride_kc_head,
    stride_kc_d,
    stride_vc_page,
    stride_vc_tok,
    stride_vc_head,
    stride_vc_d,
    stride_k_tok,
    stride_k_head,
    stride_k_d,
    stride_v_tok,
    stride_v_head,
    stride_v_d,
    stride_slot,
    page_size,
    HEAD_DIM: tl.constexpr,
    BLOCK_D: tl.constexpr,
):
    tok_idx = tl.program_id(0)
    head_idx = tl.program_id(1)

    slot = tl.load(slot_ptr + tok_idx * stride_slot).to(tl.int64)
    if slot < 0:
        return

    page_id = slot // page_size
    page_off = slot - page_id * page_size

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < HEAD_DIM

    k_val = tl.load(
        k_ptr + tok_idx * stride_k_tok + head_idx * stride_k_head + d_offs * stride_k_d,
        mask=d_mask,
        other=0.0,
    )
    v_val = tl.load(
        v_ptr + tok_idx * stride_v_tok + head_idx * stride_v_head + d_offs * stride_v_d,
        mask=d_mask,
        other=0.0,
    )

    k_dst = (
        k_cache_ptr
        + page_id * stride_kc_page
        + page_off * stride_kc_tok
        + head_idx * stride_kc_head
        + d_offs * stride_kc_d
    )
    v_dst = (
        v_cache_ptr
        + page_id * stride_vc_page
        + page_off * stride_vc_tok
        + head_idx * stride_vc_head
        + d_offs * stride_vc_d
    )
    tl.store(k_dst, k_val.to(k_cache_ptr.dtype.element_ty), mask=d_mask)
    tl.store(v_dst, v_val.to(v_cache_ptr.dtype.element_ty), mask=d_mask)


@triton.jit
def _paged_decode_stage1_kernel(
    q_ptr,
    k_cache_ptr,
    v_cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    out_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    stride_kc_page,
    stride_kc_tok,
    stride_kc_head,
    stride_kc_d,
    stride_vc_page,
    stride_vc_tok,
    stride_vc_head,
    stride_vc_d,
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
    stride_o_b,
    stride_o_h,
    stride_o_d,
    num_splits,
    GQA_RATIO: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    HEAD_DIM: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    SINGLE_STAGE: tl.constexpr,
    HAS_SINK: tl.constexpr,
):
    b = tl.program_id(0)
    h = tl.program_id(1)
    s = tl.program_id(2)
    kv_h = h // GQA_RATIO

    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < HEAD_DIM

    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    if SINGLE_STAGE:
        out_ptrs = out_ptr + b * stride_o_b + h * stride_o_h + d_offs * stride_o_d
    else:
        mo_base = mid_out_ptr + b * stride_mo_b + h * stride_mo_h + s * stride_mo_s
        ml_addr = mid_lse_ptr + b * stride_ml_b + h * stride_ml_h + s * stride_ml_s

    if seq_len <= 0:
        if SINGLE_STAGE:
            tl.store(
                out_ptrs,
                tl.zeros([BLOCK_D], dtype=tl.float32).to(out_ptr.dtype.element_ty),
                mask=d_mask,
            )
        else:
            tl.store(ml_addr, float("-inf"))
            tl.store(
                mo_base + d_offs * stride_mo_d,
                tl.zeros([BLOCK_D], dtype=tl.float32),
                mask=d_mask,
            )
        return

    if SLIDING_WINDOW > 0:
        win_start = tl.maximum(0, seq_len - SLIDING_WINDOW)
    else:
        win_start = 0

    first_page = win_start // PAGE_SIZE
    num_pages = (seq_len + PAGE_SIZE - 1) // PAGE_SIZE
    if SINGLE_STAGE:
        split_page_start = first_page
        split_page_end = num_pages
    else:
        active_pages = num_pages - first_page
        pages_per_split = tl.cdiv(active_pages, num_splits)
        split_page_start = first_page + s * pages_per_split
        split_page_end = tl.minimum(num_pages, split_page_start + pages_per_split)

    if split_page_start >= split_page_end:
        if SINGLE_STAGE:
            tl.store(
                out_ptrs,
                tl.zeros([BLOCK_D], dtype=tl.float32).to(out_ptr.dtype.element_ty),
                mask=d_mask,
            )
        else:
            tl.store(ml_addr, float("-inf"))
            tl.store(
                mo_base + d_offs * stride_mo_d,
                tl.zeros([BLOCK_D], dtype=tl.float32),
                mask=d_mask,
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
        page_base_tok = p_idx * PAGE_SIZE
        k_page_base = k_cache_ptr + phys_page * stride_kc_page + kv_h * stride_kc_head
        v_page_base = v_cache_ptr + phys_page * stride_vc_page + kv_h * stride_vc_head

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            tok_mask = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= win_start)

            k_ptrs = k_page_base + n_offs[:, None] * stride_kc_tok + d_offs[None, :] * stride_kc_d
            k_tile = tl.load(
                k_ptrs,
                mask=tok_mask[:, None] & d_mask[None, :],
                other=0.0,
            ).to(tl.float32)

            qk = tl.sum(k_tile * q_scaled[None, :], axis=1)
            qk = tl.where(tok_mask, qk, float("-inf"))

            m_ij = tl.max(qk, axis=0)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(tok_mask, tl.exp(qk - m_new), 0.0)

            v_ptrs = v_page_base + n_offs[:, None] * stride_vc_tok + d_offs[None, :] * stride_vc_d
            v_tile = tl.load(
                v_ptrs,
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
            sink_w = tl.where(m_final > float("-inf"), tl.exp(sink_val - m_final), 0.0)
            acc = acc * scale_old
            l_i = l_i * scale_old + sink_w
        valid = l_i > 0.0
        safe_l = tl.where(valid, l_i, 1.0)
        out_vec = tl.where(valid, acc / safe_l, 0.0)
        tl.store(out_ptrs, out_vec.to(out_ptr.dtype.element_ty), mask=d_mask)
    else:
        valid_split = l_i > 0.0
        safe_l = tl.where(valid_split, l_i, 1.0)
        out_s = tl.where(valid_split, acc / safe_l, 0.0)
        lse_s = tl.where(valid_split, m_i + tl.log(safe_l), float("-inf"))

        tl.store(mo_base + d_offs * stride_mo_d, out_s, mask=d_mask)
        tl.store(ml_addr, lse_s)


@triton.jit
def _paged_decode_gqa_stage1_kernel(
    q_ptr,
    k_cache_ptr,
    v_cache_ptr,
    bt_ptr,
    seq_lens_ptr,
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    out_ptr,
    scale,
    stride_q_b,
    stride_q_h,
    stride_q_d,
    stride_kc_page,
    stride_kc_tok,
    stride_kc_head,
    stride_kc_d,
    stride_vc_page,
    stride_vc_tok,
    stride_vc_head,
    stride_vc_d,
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
    stride_o_b,
    stride_o_h,
    stride_o_d,
    num_splits,
    GQA_RATIO: tl.constexpr,
    BLOCK_G: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    HEAD_DIM: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_N: tl.constexpr,
    SLIDING_WINDOW: tl.constexpr,
    SINGLE_STAGE: tl.constexpr,
    HAS_SINK: tl.constexpr,
):
    """GQA-grouped Tensor-Core Split-K Flash-Decoding Stage 1 (or 1-stage direct output).

    Packs all ``GQA_RATIO`` query heads sharing one KV head into a single
    program so each K/V tile is loaded from HBM ONCE per KV head (4x-8x less
    KV HBM traffic than per-Q-head Stage 1) and scored via ``tl.dot``.
    When ``SINGLE_STAGE=True``, folds optional ``attn_sink`` and writes
    directly to ``out_ptr`` in a single kernel launch.
    """
    b = tl.program_id(0)
    kv_h = tl.program_id(1)
    s = tl.program_id(2)

    g_offs = tl.arange(0, BLOCK_G)
    g_mask = g_offs < GQA_RATIO
    h_offs = kv_h * GQA_RATIO + g_offs
    d_offs = tl.arange(0, BLOCK_D)
    d_mask = d_offs < HEAD_DIM

    seq_len = tl.load(seq_lens_ptr + b * stride_sl).to(tl.int32)
    if SINGLE_STAGE:
        out_ptrs = (
            out_ptr + b * stride_o_b + h_offs[:, None] * stride_o_h + d_offs[None, :] * stride_o_d
        )
    else:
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
                out_ptrs,
                tl.zeros([BLOCK_G, BLOCK_D], dtype=tl.float32).to(out_ptr.dtype.element_ty),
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

    if SLIDING_WINDOW > 0:
        win_start = tl.maximum(0, seq_len - SLIDING_WINDOW)
    else:
        win_start = 0

    first_page = win_start // PAGE_SIZE
    num_pages = (seq_len + PAGE_SIZE - 1) // PAGE_SIZE
    if SINGLE_STAGE:
        split_page_start = first_page
        split_page_end = num_pages
    else:
        active_pages = num_pages - first_page
        pages_per_split = tl.cdiv(active_pages, num_splits)
        split_page_start = first_page + s * pages_per_split
        split_page_end = tl.minimum(num_pages, split_page_start + pages_per_split)

    if split_page_start >= split_page_end:
        if SINGLE_STAGE:
            tl.store(
                out_ptrs,
                tl.zeros([BLOCK_G, BLOCK_D], dtype=tl.float32).to(out_ptr.dtype.element_ty),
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
        phys_page = tl.load(bt_ptr + b * stride_bt_b + p_idx * stride_bt_p).to(tl.int64)
        page_base_tok = p_idx * PAGE_SIZE
        k_page_base = k_cache_ptr + phys_page * stride_kc_page + kv_h * stride_kc_head
        v_page_base = v_cache_ptr + phys_page * stride_vc_page + kv_h * stride_vc_head

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            tok_mask = (n_offs < PAGE_SIZE) & (k_pos < seq_len) & (k_pos >= win_start)

            k_ptrs = k_page_base + n_offs[:, None] * stride_kc_tok + d_offs[None, :] * stride_kc_d
            k_tile = tl.load(
                k_ptrs,
                mask=tok_mask[:, None] & d_mask[None, :],
                other=0.0,
            ).to(q_group.dtype)

            qk = tl.dot(q_group, tl.trans(k_tile)) * scale
            qk = tl.where(tok_mask[None, :], qk, float("-inf"))

            m_ij = tl.max(qk, axis=1)
            m_new = tl.maximum(m_i, m_ij)
            alpha = tl.where(m_new > float("-inf"), tl.exp(m_i - m_new), 0.0)
            p = tl.where(tok_mask[None, :], tl.exp(qk - m_new[:, None]), 0.0)

            v_ptrs = v_page_base + n_offs[:, None] * stride_vc_tok + d_offs[None, :] * stride_vc_d
            v_tile = tl.load(
                v_ptrs,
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
            sink_w = tl.where(m_final > float("-inf"), tl.exp(sink_val - m_final), 0.0)
            acc = acc * scale_old[:, None]
            l_i = l_i * scale_old + sink_w
        valid = l_i > 0.0
        safe_l = tl.where(valid, l_i, 1.0)
        out_val = tl.where(valid[:, None], acc / safe_l[:, None], 0.0)
        tl.store(
            out_ptrs,
            out_val.to(out_ptr.dtype.element_ty),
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
def _paged_decode_stage2_kernel(
    mid_out_ptr,
    mid_lse_ptr,
    sink_ptr,
    out_ptr,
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
    num_splits,
    HEAD_DIM: tl.constexpr,
    BLOCK_D: tl.constexpr,
    BLOCK_S: tl.constexpr,
    HAS_SINK: tl.constexpr,
):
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
    d_mask = d_offs < HEAD_DIM
    mo_base = mid_out_ptr + b * stride_mo_b + h * stride_mo_h

    acc = tl.zeros([BLOCK_D], dtype=tl.float32)
    denom = 0.0

    for s in range(0, num_splits):
        lse_s = tl.load(ml_base + s * stride_ml_s)
        w_s = tl.where(lse_s > float("-inf"), tl.exp(lse_s - m_all), 0.0)
        o_s = tl.load(
            mo_base + s * stride_mo_s + d_offs * stride_mo_d,
            mask=d_mask,
            other=0.0,
        )
        acc = acc + w_s * o_s
        denom = denom + w_s

    if HAS_SINK:
        denom = denom + tl.where(m_all > float("-inf"), tl.exp(sink_val - m_all), 0.0)

    out_vec = tl.where(denom > 0.0, acc / tl.where(denom > 0.0, denom, 1.0), 0.0)
    tl.store(
        out_ptr + b * stride_o_b + h * stride_o_h + d_offs * stride_o_d,
        out_vec.to(out_ptr.dtype.element_ty),
        mask=d_mask,
    )


@triton.jit
def _paged_prefill_kernel(
    q_ptr,
    k_cache_ptr,
    v_cache_ptr,
    cu_seqlens_q_ptr,
    seq_lens_ptr,
    bt_ptr,
    sink_ptr,
    out_ptr,
    scale,
    stride_q_tok,
    stride_q_h,
    stride_q_d,
    stride_kc_page,
    stride_kc_tok,
    stride_kc_head,
    stride_kc_d,
    stride_vc_page,
    stride_vc_tok,
    stride_vc_head,
    stride_vc_d,
    stride_cu_q,
    stride_sl,
    stride_bt_b,
    stride_bt_p,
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
    UNIFORM_Q_LEN: tl.constexpr,
):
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
    d_mask = d_offs < HEAD_DIM

    # Bottom-right alignment: query i in 0..n_q-1 sits at key position seq_len - n_q + i.
    q_offset_base = seq_len - n_q
    q_abs_pos = q_offset_base + m_offs

    q_pos_min = q_offset_base + m_start
    q_pos_max = tl.minimum(seq_len - 1, q_offset_base + m_start + BLOCK_M - 1)

    if CAUSAL:
        kv_end = tl.minimum(seq_len, q_pos_max + 1)
    else:
        kv_end = seq_len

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
        k_page_base = k_cache_ptr + phys_page * stride_kc_page + kv_h * stride_kc_head
        v_page_base = v_cache_ptr + phys_page * stride_vc_page + kv_h * stride_vc_head

        for sub in range(0, PAGE_SIZE, BLOCK_N):
            n_offs = sub + tl.arange(0, BLOCK_N)
            k_pos = page_base_tok + n_offs
            k_valid = (n_offs < PAGE_SIZE) & (k_pos < kv_end) & (k_pos >= kv_start)

            k_ptrs = k_page_base + n_offs[:, None] * stride_kc_tok + d_offs[None, :] * stride_kc_d
            k_tile = tl.load(
                k_ptrs,
                mask=k_valid[:, None] & d_mask[None, :],
                other=0.0,
            ).to(q_tile.dtype)

            qk = tl.dot(q_tile, tl.trans(k_tile)) * scale

            attn_mask = k_valid[None, :]
            if CAUSAL:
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

            v_ptrs = v_page_base + n_offs[:, None] * stride_vc_tok + d_offs[None, :] * stride_vc_d
            v_tile = tl.load(
                v_ptrs,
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
        sink_w = tl.exp(sink_val - m_final)
        acc = acc * scale_old[:, None]
        l_i = l_i * scale_old + sink_w

    safe_l = tl.where(l_i > 0.0, l_i, 1.0)
    out = tl.where(l_i[:, None] > 0.0, acc / safe_l[:, None], 0.0)

    out_ptrs = (
        out_ptr
        + (q_start + m_offs[:, None]) * stride_o_tok
        + h * stride_o_h
        + d_offs[None, :] * stride_o_d
    )
    tl.store(out_ptrs, out.to(out_ptr.dtype.element_ty), mask=m_mask[:, None] & d_mask[None, :])
