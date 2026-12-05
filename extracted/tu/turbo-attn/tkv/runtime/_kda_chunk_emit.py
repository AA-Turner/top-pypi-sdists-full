# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
# Derived from flash-linear-attention (MIT), fla/ops/common/chunk_delta_h.py.
# See the flash-linear-attention license in NOTICE.
"""FP32 boundary stores within FLA's key-gated, value-first recurrent scan."""

import triton
import triton.language as tl
from fla.ops.utils.op import exp2


@triton.jit
def _emit_chunk_h(
    k,
    v,
    w,
    v_new,
    gk,
    h,
    h0,
    ht,
    emit_chunk,
    emit_out,
    cu_seqlens,
    chunk_offsets,
    EMIT_ROWS,
    EMIT_STRIDE,
    H: tl.constexpr,
    HV: tl.constexpr,
    K: tl.constexpr,
    V: tl.constexpr,
    BT: tl.constexpr,
    BV: tl.constexpr,
    EMIT_LANES: tl.constexpr,
):
    (i_v, i_nh) = (tl.program_id(0), tl.program_id(1))
    (i_n, i_h) = (i_nh // HV, i_nh % HV)
    (bos, eos) = (
        tl.load(cu_seqlens + i_n).to(tl.int32),
        tl.load(cu_seqlens + i_n + 1).to(tl.int32),
    )
    T = eos - bos
    NT = tl.cdiv(T, BT)
    boh = tl.load(chunk_offsets + i_n).to(tl.int32)
    b_h1 = tl.zeros([BV, 64], dtype=tl.float32)
    if K > 64:
        b_h2 = tl.zeros([BV, 64], dtype=tl.float32)
    if K > 128:
        b_h3 = tl.zeros([BV, 64], dtype=tl.float32)
    if K > 192:
        b_h4 = tl.zeros([BV, 64], dtype=tl.float32)
    h += (boh * HV + i_h).to(tl.int64) * K * V
    v += (bos * HV + i_h).to(tl.int64) * V
    k += (bos * H + i_h // (HV // H)).to(tl.int64) * K
    w += (bos * HV + i_h).to(tl.int64) * K
    v_new += (bos * HV + i_h).to(tl.int64) * V
    h0 = h0 + i_nh * K * V
    ht = ht + i_nh * K * V
    emit_out = emit_out + i_h * K * V
    i_emit = tl.load(emit_chunk + i_n).to(tl.int32)
    s_emit = tl.load(emit_chunk + EMIT_ROWS + i_n).to(tl.int64)
    if EMIT_LANES > 1:
        i_emit2 = tl.load(emit_chunk + 2 * EMIT_ROWS + i_n).to(tl.int32)
        s_emit2 = tl.load(emit_chunk + 3 * EMIT_ROWS + i_n).to(tl.int64)
    else:
        i_emit2 = -1
        s_emit2 = 0
    o_v = i_v * BV + tl.arange(0, BV)
    m_v = o_v < V
    o_k1 = tl.arange(0, 64)
    m_k1 = o_k1 < K
    o_k2 = 64 + o_k1
    m_k2 = o_k2 < K
    o_k3 = 128 + o_k1
    m_k3 = o_k3 < K
    o_k4 = 192 + o_k1
    m_k4 = o_k4 < K
    p_h0_1 = h0 + o_v[:, None] * K + o_k1[None, :]
    m_h0_1 = m_v[:, None] & m_k1[None, :]
    b_h1 += tl.load(p_h0_1, mask=m_h0_1, other=0.0).to(tl.float32)
    if K > 64:
        p_h0_2 = h0 + o_v[:, None] * K + o_k2[None, :]
        m_h0_2 = m_v[:, None] & m_k2[None, :]
        b_h2 += tl.load(p_h0_2, mask=m_h0_2, other=0.0).to(tl.float32)
    if K > 128:
        p_h0_3 = h0 + o_v[:, None] * K + o_k3[None, :]
        m_h0_3 = m_v[:, None] & m_k3[None, :]
        b_h3 += tl.load(p_h0_3, mask=m_h0_3, other=0.0).to(tl.float32)
    if K > 192:
        p_h0_4 = h0 + o_v[:, None] * K + o_k4[None, :]
        m_h0_4 = m_v[:, None] & m_k4[None, :]
        b_h4 += tl.load(p_h0_4, mask=m_h0_4, other=0.0).to(tl.float32)
    for i_t in range(NT):
        i_t_int64 = i_t.to(tl.int64)
        for lane in tl.static_range(EMIT_LANES):
            if tl.where(lane == 0, i_emit, i_emit2) == i_t:
                emit_ptr = emit_out + tl.where(lane == 0, s_emit, s_emit2) * EMIT_STRIDE
                p_em = emit_ptr + o_v[:, None] * K + o_k1[None, :]
                m_em = m_v[:, None] & m_k1[None, :]
                tl.store(p_em, b_h1.to(p_em.dtype.element_ty), mask=m_em)
                if K > 64:
                    p_em = emit_ptr + o_v[:, None] * K + o_k2[None, :]
                    m_em = m_v[:, None] & m_k2[None, :]
                    tl.store(p_em, b_h2.to(p_em.dtype.element_ty), mask=m_em)
                if K > 128:
                    p_em = emit_ptr + o_v[:, None] * K + o_k3[None, :]
                    m_em = m_v[:, None] & m_k3[None, :]
                    tl.store(p_em, b_h3.to(p_em.dtype.element_ty), mask=m_em)
                if K > 192:
                    p_em = emit_ptr + o_v[:, None] * K + o_k4[None, :]
                    m_em = m_v[:, None] & m_k4[None, :]
                    tl.store(p_em, b_h4.to(p_em.dtype.element_ty), mask=m_em)
        o_t = i_t * BT + tl.arange(0, BT)
        m_t = o_t < T
        p_h1 = h + i_t_int64 * HV * K * V + o_v[:, None] * K + o_k1[None, :]
        m_h1 = m_v[:, None] & m_k1[None, :]
        tl.store(p_h1, b_h1.to(p_h1.dtype.element_ty), mask=m_h1)
        if K > 64:
            p_h2 = h + i_t_int64 * HV * K * V + o_v[:, None] * K + o_k2[None, :]
            m_h2 = m_v[:, None] & m_k2[None, :]
            tl.store(p_h2, b_h2.to(p_h2.dtype.element_ty), mask=m_h2)
        if K > 128:
            p_h3 = h + i_t_int64 * HV * K * V + o_v[:, None] * K + o_k3[None, :]
            m_h3 = m_v[:, None] & m_k3[None, :]
            tl.store(p_h3, b_h3.to(p_h3.dtype.element_ty), mask=m_h3)
        if K > 192:
            p_h4 = h + i_t_int64 * HV * K * V + o_v[:, None] * K + o_k4[None, :]
            m_h4 = m_v[:, None] & m_k4[None, :]
            tl.store(p_h4, b_h4.to(p_h4.dtype.element_ty), mask=m_h4)
        p_w = w + o_t[:, None] * (HV * K) + o_k1[None, :]
        b_w = tl.load(p_w, mask=m_t[:, None] & m_k1[None, :], other=0.0)
        b_v = tl.dot(b_w, tl.trans(b_h1).to(b_w.dtype))
        if K > 64:
            p_w = w + o_t[:, None] * (HV * K) + o_k2[None, :]
            b_w = tl.load(p_w, mask=m_t[:, None] & m_k2[None, :], other=0.0)
            b_v += tl.dot(b_w, tl.trans(b_h2).to(b_w.dtype))
        if K > 128:
            p_w = w + o_t[:, None] * (HV * K) + o_k3[None, :]
            b_w = tl.load(p_w, mask=m_t[:, None] & m_k3[None, :], other=0.0)
            b_v += tl.dot(b_w, tl.trans(b_h3).to(b_w.dtype))
        if K > 192:
            p_w = w + o_t[:, None] * (HV * K) + o_k4[None, :]
            b_w = tl.load(p_w, mask=m_t[:, None] & m_k4[None, :], other=0.0)
            b_v += tl.dot(b_w, tl.trans(b_h4).to(b_w.dtype))
        p_v = v + o_t[:, None] * (HV * V) + o_v[None, :]
        b_v = tl.load(p_v, mask=m_t[:, None] & m_v[None, :], other=0.0) - b_v
        p_v = v_new + o_t[:, None] * (HV * V) + o_v[None, :]
        tl.store(p_v, b_v.to(p_v.dtype.element_ty), mask=m_t[:, None] & m_v[None, :])
        last_idx = min((i_t + 1) * BT, T) - 1
        o_k1 = tl.arange(0, 64)
        b_gk_last1 = tl.load(
            gk + (bos + last_idx) * HV * K + i_h * K + o_k1, mask=o_k1 < K, other=0.0
        ).to(tl.float32)
        b_h1 *= exp2(b_gk_last1)[None, :]
        if K > 64:
            o_k2 = 64 + o_k1
            b_gk_last2 = tl.load(
                gk + (bos + last_idx) * HV * K + i_h * K + o_k2, mask=o_k2 < K, other=0.0
            ).to(tl.float32)
            b_h2 *= exp2(b_gk_last2)[None, :]
        if K > 128:
            o_k3 = 128 + o_k1
            b_gk_last3 = tl.load(
                gk + (bos + last_idx) * HV * K + i_h * K + o_k3, mask=o_k3 < K, other=0.0
            ).to(tl.float32)
            b_h3 *= exp2(b_gk_last3)[None, :]
        if K > 192:
            o_k4 = 192 + o_k1
            b_gk_last4 = tl.load(
                gk + (bos + last_idx) * HV * K + i_h * K + o_k4, mask=o_k4 < K, other=0.0
            ).to(tl.float32)
            b_h4 *= exp2(b_gk_last4)[None, :]
        b_v = b_v.to(k.dtype.element_ty)
        p_k = k + o_k1[:, None] + o_t[None, :] * (H * K)
        b_k = tl.load(p_k, mask=m_k1[:, None] & m_t[None, :], other=0.0)
        b_h1 += tl.trans(tl.dot(b_k, b_v))
        if K > 64:
            p_k = k + o_k2[:, None] + o_t[None, :] * (H * K)
            b_k = tl.load(p_k, mask=m_k2[:, None] & m_t[None, :], other=0.0)
            b_h2 += tl.trans(tl.dot(b_k, b_v))
        if K > 128:
            p_k = k + o_k3[:, None] + o_t[None, :] * (H * K)
            b_k = tl.load(p_k, mask=m_k3[:, None] & m_t[None, :], other=0.0)
            b_h3 += tl.trans(tl.dot(b_k, b_v))
        if K > 192:
            p_k = k + o_k4[:, None] + o_t[None, :] * (H * K)
            b_k = tl.load(p_k, mask=m_k4[:, None] & m_t[None, :], other=0.0)
            b_h4 += tl.trans(tl.dot(b_k, b_v))
    for lane in tl.static_range(EMIT_LANES):
        if tl.where(lane == 0, i_emit, i_emit2) == NT:
            emit_ptr = emit_out + tl.where(lane == 0, s_emit, s_emit2) * EMIT_STRIDE
            p_em = emit_ptr + o_v[:, None] * K + o_k1[None, :]
            m_em = m_v[:, None] & m_k1[None, :]
            tl.store(p_em, b_h1.to(p_em.dtype.element_ty), mask=m_em)
            if K > 64:
                p_em = emit_ptr + o_v[:, None] * K + o_k2[None, :]
                m_em = m_v[:, None] & m_k2[None, :]
                tl.store(p_em, b_h2.to(p_em.dtype.element_ty), mask=m_em)
            if K > 128:
                p_em = emit_ptr + o_v[:, None] * K + o_k3[None, :]
                m_em = m_v[:, None] & m_k3[None, :]
                tl.store(p_em, b_h3.to(p_em.dtype.element_ty), mask=m_em)
            if K > 192:
                p_em = emit_ptr + o_v[:, None] * K + o_k4[None, :]
                m_em = m_v[:, None] & m_k4[None, :]
                tl.store(p_em, b_h4.to(p_em.dtype.element_ty), mask=m_em)
    p_ht = ht + o_v[:, None] * K + o_k1[None, :]
    m_ht = m_v[:, None] & m_k1[None, :]
    tl.store(p_ht, b_h1.to(p_ht.dtype.element_ty), mask=m_ht)
    if K > 64:
        p_ht = ht + o_v[:, None] * K + o_k2[None, :]
        m_ht = m_v[:, None] & m_k2[None, :]
        tl.store(p_ht, b_h2.to(p_ht.dtype.element_ty), mask=m_ht)
    if K > 128:
        p_ht = ht + o_v[:, None] * K + o_k3[None, :]
        m_ht = m_v[:, None] & m_k3[None, :]
        tl.store(p_ht, b_h3.to(p_ht.dtype.element_ty), mask=m_ht)
    if K > 192:
        p_ht = ht + o_v[:, None] * K + o_k4[None, :]
        m_ht = m_v[:, None] & m_k4[None, :]
        tl.store(p_ht, b_h4.to(p_ht.dtype.element_ty), mask=m_ht)
