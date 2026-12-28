# SPDX-License-Identifier: Apache-2.0
"""Rotate the tails of an MLA query and shared key in one launch."""

import torch
import triton
import triton.language as tl


@triton.jit
def _rotate_tail(x, other, lane, cos, sin, WIDTH: tl.constexpr, INTERLEAVED: tl.constexpr):
    if INTERLEAVED:
        negate = lane % 2 == 0
    else:
        negate = lane < WIDTH // 2
    return x.to(tl.float32) * cos + tl.where(negate, -other, other).to(tl.float32) * sin


@triton.jit
def _mla_rope(
    Q,
    K,
    POS,
    COS,
    SIN,
    OUT_Q,
    OUT_K,
    H: tl.constexpr,
    D: tl.constexpr,
    R: tl.constexpr,
    TABLE_ROWS,
    Q_ROW,
    Q_HEAD,
    K_ROW,
    POS_ROW,
    COS_ROW,
    SIN_ROW,
    INTERLEAVED: tl.constexpr,
    ROT_BLOCK: tl.constexpr,
    PREFIX_BLOCK: tl.constexpr,
    DEBUG: tl.constexpr = False,
):
    token = tl.program_id(0).to(tl.int64)
    head = tl.program_id(1)
    lane = tl.arange(0, ROT_BLOCK)
    pos = tl.load(POS + token * POS_ROW).to(tl.int64)
    pos = tl.where(pos < 0, pos + TABLE_ROWS, pos)
    if DEBUG:
        tl.device_assert((pos >= 0) & (pos < TABLE_ROWS), "invalid MLA rotary position")
    valid = (lane < R) & (pos >= 0) & (pos < TABLE_ROWS)
    cos = tl.load(COS + pos * COS_ROW + lane, valid, 0).to(tl.float32)
    sin = tl.load(SIN + pos * SIN_ROW + lane, valid, 0).to(tl.float32)
    if INTERLEAVED:
        partner = lane ^ 1
    else:
        partner = (lane + R // 2) % R
    if head == H:
        key = K + token * K_ROW
        x = tl.load(key + lane, lane < R, 0)
        other = tl.load(key + partner, lane < R, 0)
        tl.store(
            OUT_K + token * R + lane,
            _rotate_tail(x, other, lane, cos, sin, R, INTERLEAVED),
            lane < R,
        )
    else:
        query = Q + token * Q_ROW + head * Q_HEAD
        out = OUT_Q + (token * H + head) * D
        if D > R:
            prefix = tl.arange(0, PREFIX_BLOCK)
            tl.store(out + prefix, tl.load(query + prefix, prefix < D - R, 0), prefix < D - R)
        x = tl.load(query + D - R + lane, lane < R, 0)
        other = tl.load(query + D - R + partner, lane < R, 0)
        tl.store(
            out + D - R + lane, _rotate_tail(x, other, lane, cos, sin, R, INTERLEAVED), lane < R
        )


def try_mla_rope(q, k, positions, cos, sin, *, interleaved):
    """Return packed Q and rotated shared K for supported inference layouts, else None.

    Q ends in an unrotated prefix and a rotary tail. K contains just the one
    shared rotary head. The tables already encode any rotary scaling.
    """
    if q.ndim != 3 or k.ndim != 2 or cos.ndim != 2 or sin.shape != cos.shape:
        return None
    n, heads, width = q.shape
    rows, rotary = cos.shape
    tensors = (q, k, cos, sin)
    dtypes = (torch.float16, torch.bfloat16, torch.float32)
    if (
        not q.is_cuda
        or positions.shape != (n,)
        or positions.dtype not in (torch.int32, torch.int64)
        or any(t.device != q.device for t in (*tensors, positions))
        or any(t.dtype not in dtypes or t.stride(-1) != 1 for t in tensors)
        or k.shape != (n, rotary)
        or not heads
        or not rows
        or not 0 < rotary <= width <= 1024
        or rotary % 2
        or (torch.is_grad_enabled() and any(t.requires_grad for t in tensors))
    ):
        return None
    out_q = torch.empty(q.shape, device=q.device, dtype=q.dtype)
    out_k = torch.empty(k.shape, device=k.device, dtype=k.dtype)
    if n:
        if (
            q.dtype == torch.bfloat16
            and k.dtype == torch.bfloat16
            and cos.dtype == torch.float32
            and sin.dtype == torch.float32
        ):
            from tkv.libtkv import get_mla_glue, load_capi

            capi, glue = load_capi(), get_mla_glue()
            if capi is not None and glue is not None:
                capi.mla_rope_bf16(
                    glue,
                    q,
                    k,
                    positions,
                    cos,
                    sin,
                    out_q,
                    out_k,
                    n,
                    heads,
                    width,
                    rotary,
                    rows,
                    q.stride(0),
                    q.stride(1),
                    k.stride(0),
                    positions.stride(0),
                    cos.stride(0),
                    sin.stride(0),
                    1 if interleaved else 0,
                    1 if positions.dtype == torch.int64 else 0,
                    torch.cuda.current_stream(q.device).cuda_stream,
                )
                return out_q, out_k
        with torch.cuda.device(q.device):
            _mla_rope[(n, heads + 1)](
                q,
                k,
                positions,
                cos,
                sin,
                out_q,
                out_k,
                heads,
                width,
                rotary,
                rows,
                q.stride(0),
                q.stride(1),
                k.stride(0),
                positions.stride(0),
                cos.stride(0),
                sin.stride(0),
                interleaved,
                triton.next_power_of_2(rotary),
                triton.next_power_of_2(max(width - rotary, 1)),
                num_warps=1 if rotary <= 64 else 4,
                enable_fp_fusion=False,
            )
    return out_q, out_k
