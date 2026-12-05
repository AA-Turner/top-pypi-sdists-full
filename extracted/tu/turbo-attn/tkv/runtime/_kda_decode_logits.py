# SPDX-License-Identifier: MIT
# Copyright (c) 2023-2026 Songlin Yang, Yu Zhang, Zhiyuan Li
"""Indexed one-token specialization of FLA's KDA recurrent kernel (see NOTICE)."""

import torch
import triton
import triton.language as tl
from fla.ops.utils.op import exp
from fla.ops.utils.softplus import softplus
from triton.language.extra.cuda import libdevice


@triton.jit
def _step(
    h, q, k, v, g, logit, a, bias, LOWER: tl.constexpr, NORM: tl.constexpr, SCALE: tl.constexpr
):
    if NORM:
        q = q / tl.sqrt(tl.sum(q * q) + 1e-6)
        k = k / tl.sqrt(tl.sum(k * k) + 1e-6)
    q = q * SCALE
    if LOWER is not None:
        decay = LOWER * tl.sigmoid(exp(a) * (g + bias))
    else:
        decay = -exp(a) * softplus(g + bias)
    h *= exp(decay[None, :])
    v -= tl.sum(h * k[None, :], 1)
    # Match aten::sigmoid on FP32, including the rounded division.
    beta = tl.div_rn(1.0, 1.0 + libdevice.exp(-logit))
    v *= beta
    h += v[:, None] * k[None, :]
    out = tl.sum(h * q[None, :], 1)
    return h, out


@triton.jit
def _decode_logits(
    Q,
    K,
    V,
    G,
    BETA,
    A,
    BIAS,
    STATE,
    SLOTS,
    OUT,
    Q_ROW: tl.constexpr,
    K_ROW: tl.constexpr,
    V_ROW: tl.constexpr,
    G_ROW: tl.constexpr,
    BETA_ROW: tl.constexpr,
    BETA_HEAD: tl.constexpr,
    SLOT_STRIDE: tl.constexpr,
    STATE_ROW: tl.constexpr,
    H: tl.constexpr,
    HV: tl.constexpr,
    DK: tl.constexpr,
    DV: tl.constexpr,
    LOWER: tl.constexpr,
    NORM: tl.constexpr,
    SCALE: tl.constexpr,
    BV: tl.constexpr,
):
    pid = tl.program_id(0)
    tiles = tl.cdiv(DV, BV)
    tile = pid % tiles
    head = pid // tiles % HV
    seq = pid // (tiles * HV)
    q_head = head // (HV // H)
    keys = tl.arange(0, DK)
    vals = tile * BV + tl.arange(0, BV)
    slot = tl.load(SLOTS + seq * SLOT_STRIDE).to(tl.int64)
    ptr = STATE + slot * STATE_ROW + head * DV * DK + vals[:, None] * DK + keys[None, :]
    h = tl.load(ptr).to(tl.float32)
    q = tl.load(Q + seq * Q_ROW + q_head * DK + keys).to(tl.float32)
    k = tl.load(K + seq * K_ROW + q_head * DK + keys).to(tl.float32)
    v = tl.load(V + seq * V_ROW + head * DV + vals).to(tl.float32)
    g = tl.load(G + seq * G_ROW + head * DK + keys).to(tl.float32)
    bias = tl.load(BIAS + head * DK + keys).to(tl.float32)
    a = tl.load(A + head).to(tl.float32)
    logit = tl.load(BETA + seq * BETA_ROW + head * BETA_HEAD).to(tl.float32)
    h, out = _step(h, q, k, v, g, logit, a, bias, LOWER, NORM, SCALE)
    tl.store(OUT + (seq * HV + head) * DV + vals, out)
    tl.store(ptr, h)


def decode(q, k, v, g, beta, state, slots, A_log, dt_bias, lower_bound, use_qk_l2norm_in_kernel):
    batch, _, heads, dk = q.shape
    hv, dv = v.shape[-2:]
    if (
        q.shape[1] != 1
        or k.shape != q.shape
        or dk != 128
        or dv != 128
        or hv % heads
        or v.shape[:2] != (batch, 1)
        or g.shape != (batch, 1, hv, dk)
        or beta.shape != (batch, 1, hv)
        or slots.shape != (batch,)
        or state.shape[1:] != (hv, dv, dk)
        or A_log.numel() != hv
        or dt_bias.numel() != hv * dk
    ):
        raise ValueError(
            "raw-beta KDA requires 128-wide single-token heads and indexed [V,K] state"
        )

    # Conv splits share a packed channel plane inside each row, while successive
    # rows may be separated by sibling planes. Keep those inter-row strides.
    def plane(t):
        return t if t.stride(-1) == 1 and t.stride(-2) == t.shape[-1] else t.contiguous()

    q, k, v, g = (plane(t) for t in (q, k, v, g))
    if state.stride()[1:] != (dv * dk, dk, 1):
        raise ValueError("KDA state requires contiguous heads and [V,K] matrices within each slot")
    output = torch.empty(v.shape, device=v.device, dtype=v.dtype)
    if batch:
        _decode_logits[(batch * hv * (dv // 32),)](
            q,
            k,
            v,
            g,
            beta,
            A_log.contiguous(),
            dt_bias.contiguous(),
            state,
            slots,
            output,
            q.stride(0),
            k.stride(0),
            v.stride(0),
            g.stride(0),
            beta.stride(0),
            beta.stride(2),
            slots.stride(0),
            state.stride(0),
            heads,
            hv,
            dk,
            dv,
            lower_bound,
            use_qk_l2norm_in_kernel,
            dk**-0.5,
            32,
            num_warps=4,
            num_stages=2,
        )
    return output


@triton.jit
def _linear_chain(
    Q,
    K,
    V,
    G,
    B,
    STATE,
    DEST,
    SLOTS,
    STEPS,
    A,
    BIAS,
    OUT,
    STRIDES: tl.constexpr,
    H: tl.constexpr,
    T: tl.constexpr,
    DK: tl.constexpr,
    DV: tl.constexpr,
    BV: tl.constexpr,
    LOWER: tl.constexpr,
    COMMIT: tl.constexpr,
    EMIT: tl.constexpr,
    REPLAY_K,
    REPLAY_V,
    REPLAY_B,
    REPLAY_G,
    REPLAY_DEPTH: tl.constexpr,
    FOLD: tl.constexpr,
    PENDING,
    PARITY,
    ALT_K,
    ALT_B,
    ALT_G,
):
    row, head, tile = tl.program_id(0), tl.program_id(1), tl.program_id(2)
    slot = tl.load(SLOTS + row).to(tl.int64)
    if slot <= 0:
        if EMIT:
            vals = tile * BV + tl.arange(0, BV)
            for t in range(T):
                tl.store(OUT + ((row * T + t) * H + head) * DV + vals, 0)
        return
    steps = tl.load(STEPS + row) if COMMIT else T
    if steps <= 0:
        return
    keys = tl.arange(0, DK)
    vals = tile * BV + tl.arange(0, BV)
    h_offset = slot * STRIDES[10] + head * DV * DK + vals[:, None] * DK + keys[None, :]
    h = tl.load(STATE + h_offset).to(tl.float32)
    a = tl.load(A + head).to(tl.float32)
    bias = tl.load(BIAS + head * DK + keys).to(tl.float32)
    if FOLD:
        # Each value tile owns its old V entries. K, beta and the per-channel
        # gate are shared across tiles, so next-step saves use the other bank.
        if tl.load(PARITY + slot) == 0:
            prev_k, prev_b, prev_g = REPLAY_K, REPLAY_B, REPLAY_G
            next_k, next_b, next_g = ALT_K, ALT_B, ALT_G
        else:
            prev_k, prev_b, prev_g = ALT_K, ALT_B, ALT_G
            next_k, next_b, next_g = REPLAY_K, REPLAY_B, REPLAY_G
        pending = tl.load(PENDING + slot)
        for t in range(pending):
            p = (slot * REPLAY_DEPTH + t) * H + head
            k = tl.load(prev_k + p * DK + keys).to(tl.float32)
            v = tl.load(REPLAY_V + p * DV + vals).to(tl.float32)
            g = tl.load(prev_g + p * DK + keys).to(tl.float32)
            beta = tl.load(prev_b + p).to(tl.float32)
            h, _ = _step(
                h, tl.full((DK,), 0, tl.float32), k, v, g, beta, a, bias, LOWER, True, DK**-0.5
            )
            h = h.to(STATE.dtype.element_ty).to(tl.float32)
        if pending > 0:
            tl.store(STATE + h_offset, h)
    else:
        next_k, next_b, next_g = REPLAY_K, REPLAY_B, REPLAY_G
    for t in range(steps):
        raw_k = tl.load(K + row * STRIDES[2] + t * STRIDES[3] + head * DK + keys)
        k = raw_k.to(tl.float32)
        raw_v = tl.load(V + row * STRIDES[4] + t * STRIDES[5] + head * DV + vals)
        v = raw_v.to(tl.float32)
        raw_g = tl.load(G + row * STRIDES[6] + t * STRIDES[7] + head * DK + keys)
        g = raw_g.to(tl.float32)
        raw_beta = tl.load(B + row * STRIDES[8] + t * STRIDES[9] + head)
        beta = raw_beta.to(tl.float32)
        if REPLAY_DEPTH:
            replay_head = (slot * REPLAY_DEPTH + t) * H + head
            # Each value tile owns its own V slice. Only one writes the shared K, gate and beta.
            tl.store(REPLAY_V + replay_head * DV + vals, raw_v)
            if tile == 0:
                tl.store(next_k + replay_head * DK + keys, raw_k)
                tl.store(next_g + replay_head * DK + keys, raw_g)
                tl.store(next_b + replay_head, raw_beta)
        if EMIT:
            q = tl.load(Q + row * STRIDES[0] + t * STRIDES[1] + head * DK + keys).to(tl.float32)
        else:
            q = tl.full((DK,), 0, tl.float32)
        h, y = _step(h, q, k, v, g, beta, a, bias, LOWER, True, DK**-0.5)
        h = h.to(STATE.dtype.element_ty).to(tl.float32)
        if EMIT:
            tl.store(OUT + ((row * T + t) * H + head) * DV + vals, y)
    if COMMIT:
        tl.store(DEST + h_offset, h)


def linear_chain(
    q,
    k,
    v,
    g,
    beta,
    state,
    slots,
    A_log,
    dt_bias,
    lower_bound,
    *,
    steps=None,
    destination=None,
    replay_kvba=None,
    fold=None,
):
    """Score every candidate without changing the base or commit the accepted prefix per row."""
    batch, tokens, heads, dk = k.shape
    dv = v.shape[-1]
    if (
        dk != 128
        or dv != 128
        or v.shape != k.shape
        or g.shape != k.shape
        or beta.shape != k.shape[:-1]
    ):
        raise ValueError("KDA chain requires 128-wide symmetric heads and scalar beta logits")
    if q is not None and q.shape != k.shape:
        raise ValueError("KDA chain queries must match the key shape")
    if state.shape[1:] != (heads, dv, dk) or not state.is_contiguous():
        raise ValueError("KDA chain expects a contiguous [slot,H,V,K] base")
    if slots.shape != (batch,) or slots.stride(0) != 1:
        raise ValueError("KDA chain requires one contiguous physical slot index per input row")
    if (steps is None) != (destination is None) or (q is None and destination is None):
        raise ValueError(
            "KDA commit requires per-row lengths and a destination, verify requires queries"
        )
    if destination is not None and (
        destination.shape != state.shape
        or destination.stride() != state.stride()
        or steps.shape != (batch,)
        or not steps.is_contiguous()
    ):
        raise ValueError("KDA commit destination or step count geometry differs from its base")
    if (
        any(
            x.stride(-1) != 1 or x.stride(-2) != dk
            for x in (k, v, g) + ((q,) if q is not None else ())
        )
        or beta.stride(-1) != 1
    ):
        raise ValueError("KDA chain requires contiguous head and channel axes")
    emit = q is not None
    query = q if emit else k
    replay_depth = 0
    replay_buffers = (None, None, None, None)
    if replay_kvba is not None:
        if not emit or steps is not None or len(replay_kvba) != 4:
            raise ValueError("KDA replay save requires scoring and four replay buffers")
        replay_buffers = replay_kvba
        replay_depth = replay_buffers[0].size(1)
        if replay_depth < tokens:
            raise ValueError("KDA replay depth is smaller than the verify chain")
        for dst, src in zip(replay_buffers, (k, v, beta, g), strict=True):
            expected = (state.size(0), replay_depth, *src.shape[2:])
            if (
                dst.shape != expected
                or dst.device != src.device
                or dst.dtype != src.dtype
                or not dst.is_contiguous()
            ):
                raise ValueError("invalid KDA replay buffer geometry, device or dtype")
    fold_buffers = (None,) * 5
    if fold is not None:
        if not replay_depth:
            raise ValueError("KDA folded verification requires replay storage")
        pending, parity, alt_k, alt_b, alt_g = fold
        for counter in (pending, parity):
            if (
                counter.shape != (state.size(0),)
                or counter.dtype != torch.int32
                or counter.device != state.device
                or not counter.is_contiguous()
            ):
                raise ValueError("KDA fold counters must be contiguous per-slot device int32")
        for alt, home in zip(
            (alt_k, alt_b, alt_g),
            (replay_buffers[0], replay_buffers[2], replay_buffers[3]),
            strict=True,
        ):
            if (
                alt.shape != home.shape
                or alt.dtype != home.dtype
                or alt.device != home.device
                or not alt.is_contiguous()
                or alt.data_ptr() == home.data_ptr()
            ):
                raise ValueError("KDA fold needs distinct matching alternate replay buffers")
        fold_buffers = fold
    out = torch.empty(v.shape, dtype=v.dtype, device=v.device) if emit else v
    strides = tuple(s for x in (query, k, v, g, beta) for s in x.stride()[:2]) + (state.stride(0),)
    _linear_chain[(batch, heads, dv // 32)](
        query,
        k,
        v,
        g,
        beta,
        state,
        destination if destination is not None else state,
        slots,
        steps if steps is not None else slots,
        A_log,
        dt_bias,
        out,
        strides,
        heads,
        tokens,
        dk,
        dv,
        32,
        lower_bound,
        steps is not None,
        emit,
        *replay_buffers,
        replay_depth,
        fold is not None,
        *fold_buffers,
        num_warps=4,
        num_stages=2,
    )
    return out if emit else None
