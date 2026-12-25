# SPDX-License-Identifier: Apache-2.0
"Attention over K/V computed fresh for each forward, quantised on the fly."

from __future__ import annotations

import logging
import math

import torch

logger = logging.getLogger(__name__)

#: THE ROUTE'S CROSSOVER: the mean segment length (keys) from which a call takes
#: the int8 build. The int8 call pays one encode pass over Q, K and V -- a
#: bandwidth cost per token -- and saves on the attention itself, a cost per
#: key each query attends; so it wins once segments are long enough. Measured
#: on the RTX 4090 (``benchmarks/fresh_int8/bench_fresh_int8.py --sweep --small
#: --graph``): it loses at 300-1000 keys per segment (where the int8 mainloop
#: alone is no faster than the whole bf16 kernel), is mixed at 1024-1600 and
#: wins from 2048 on, rising to ~1.8x at 16k. Read from host shapes only
#: (``total_k / segments``, a lower bound on the keys an average query
#: attends), so the choice needs no device read and is fixed for a captured
#: shape. ``quantized=True`` takes the int8 build regardless.
INT8_MIN_MEAN_KEYS = 2048
#: ``rope=(cos, sin)`` may be pair-resolution ``(tokens, D / 2)`` tables (one
#: angle per interleaved pair), read in place of ``(tokens, D)``'s repeats.
ROPE_PAIR_TABLES = True

_LOGGED: set[str] = set()


def _log_fallback_once(reason: str) -> None:
    if reason in _LOGGED:
        return
    _LOGGED.add(reason)
    logger.info("[tkv attend_fresh_quantized] bf16 bypass: %s", reason)


def _bounds(cu: torch.Tensor) -> list[int]:
    return [int(x) for x in cu.tolist()]


def hadamard(n: int, device, dtype=torch.float32) -> torch.Tensor:
    "Return the normalised Sylvester Walsh-Hadamard matrix of size n."
    h = torch.ones(1, 1, dtype=dtype, device=device)
    while h.shape[0] < n:
        h = torch.cat([torch.cat([h, h], 1), torch.cat([h, -h], 1)], 0)
    return h / math.sqrt(n)


def _segments(cu_q, cu_k):
    bq, bk = _bounds(cu_q), _bounds(cu_k)
    if len(bq) != len(bk):
        raise ValueError("cu_seqlens_q and cu_seqlens_k describe different batch sizes")
    return list(zip(bq[:-1], bq[1:], bk[:-1], bk[1:], strict=True))


def _mask(lq: int, lk: int, causal: bool, device) -> torch.Tensor | None:
    if not causal:
        return None
    # Query t sits at key position lk - lq + t (the prefill alignment).
    pos = torch.arange(lq, device=device)[:, None] + (lk - lq)
    return torch.arange(lk, device=device)[None, :] > pos


def attention_reference(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    cu_seqlens: torch.Tensor,
    cu_seqlens_k: torch.Tensor | None = None,
    causal: bool = False,
    softmax_scale: float | None = None,
) -> torch.Tensor:
    """fp32 output of exact (fp64 arithmetic) segment attention on the given inputs."""
    cu_k = cu_seqlens if cu_seqlens_k is None else cu_seqlens_k
    scale = q.shape[-1] ** -0.5 if softmax_scale is None else float(softmax_scale)
    g = q.shape[1] // k.shape[1]
    out = torch.zeros(q.shape, dtype=torch.float32, device=q.device)
    for a, b, ka, kb in _segments(cu_seqlens, cu_k):
        if b == a or kb == ka:
            continue
        qq = q[a:b].double().transpose(0, 1)
        kk = k[ka:kb].double().repeat_interleave(g, 1).transpose(0, 1)
        vv = v[ka:kb].double().repeat_interleave(g, 1).transpose(0, 1)
        s = qq @ kk.transpose(-1, -2) * scale
        m = _mask(b - a, kb - ka, causal, q.device)
        if m is not None:
            s = s.masked_fill(m, float("-inf"))
        out[a:b] = (s.softmax(-1).nan_to_num(0.0) @ vv).transpose(0, 1).float()
    return out


def _s8_rows(x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Per-row symmetric s8 codes (as fp32) and fp32 scales, rounding to nearest even."""
    amax = x.abs().amax(-1, keepdim=True)
    inv = torch.where(amax > 0, 127.0 / amax, torch.zeros_like(amax))
    return (x * inv).round().clamp(-127, 127), amax / 127.0


def codec_rows(x: torch.Tensor, bits: int) -> tuple[torch.Tensor, torch.Tensor]:
    "Encode rows of the rotated input at the specified bit width; return codes and scales."
    if int(bits) == 8:
        return _s8_rows(x)
    from tkv.kernels.cuda.prefill.turbo_attn_int8_fresh import codec_tables

    bnd, codes = codec_tables(x.shape[-1], bits, "cpu")
    bnd = bnd.view(torch.float32)[: (1 << bits) - 1].to(x.device)
    table = codes.view(torch.int8).float().to(x.device)
    n = x.norm(dim=-1, keepdim=True)
    u = torch.where(n > 0, x / n, torch.zeros_like(x))
    c = table[torch.searchsorted(bnd, u.contiguous(), right=False)]
    cc = (c * c).sum(-1, keepdim=True)
    scale = torch.where(cc > 0, (x * c).sum(-1, keepdim=True) / cc, torch.zeros_like(cc))
    return c, scale.clamp_min(0.0)


def smoothing_sample(seq_len: int, head_dim: int) -> list[int]:
    "Return key positions sampled to compute the K smoothing vector."
    kpb = 256 // (head_dim // 32)
    n_s = min(seq_len, kpb)
    return [i * seq_len // n_s for i in range(n_s)]


def fresh_quantized_reference(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    cu_seqlens: torch.Tensor,
    cu_seqlens_k: torch.Tensor | None = None,
    causal: bool = False,
    softmax_scale: float | None = None,
    k_bits: int = 8,
    v_bits: int = 8,
    smooth_k: bool = True,
) -> torch.Tensor:
    "Compute fresh-quantized segment attention in torch, returning fp32 output."
    cu_k = cu_seqlens if cu_seqlens_k is None else cu_seqlens_k
    d = q.shape[-1]
    scale = d**-0.5 if softmax_scale is None else float(softmax_scale)
    g = q.shape[1] // k.shape[1]
    h = hadamard(d, q.device)
    out = torch.zeros(q.shape, dtype=torch.float32, device=q.device)
    for a, b, ka, kb in _segments(cu_seqlens, cu_k):
        if b == a or kb == ka:
            continue
        kf = k[ka:kb].float()
        mean = kf[smoothing_sample(kb - ka, d)].sum(0) / len(smoothing_sample(kb - ka, d))
        if not smooth_k:
            mean = torch.zeros_like(mean)
        qc, qs = _s8_rows(q[a:b].float() @ h)
        kc, ks = codec_rows((kf - mean) @ h, k_bits)
        vc, vs = codec_rows(v[ka:kb].float() @ h, v_bits)
        kc, ks, vc, vs = (x.repeat_interleave(g, 1) for x in (kc, ks, vc, vs))
        s = torch.einsum("nhd,mhd->hnm", qc.double(), kc.double()).float()
        s = s * qs.permute(1, 0, 2) * ks.permute(1, 2, 0) * scale
        m = _mask(b - a, kb - ka, causal, q.device)
        if m is not None:
            s = s.masked_fill(m, float("-inf"))
        p = (s - s.amax(-1, keepdim=True)).exp().nan_to_num(0.0)
        denom = p.sum(-1, keepdim=True)
        pw = p * vs.permute(1, 2, 0)
        unit = pw.amax(-1, keepdim=True).clamp_min(1e-30) / 255.0
        pu = (pw / unit).round() * unit
        o = torch.einsum("hnm,mhd->nhd", pu, vc) / denom.permute(1, 0, 2).clamp_min(1e-30)
        out[a:b] = o @ h
    return out


def qk_prologue_reference(q, k, qk_norm=None, rope=None):
    "Apply RMSNorm and interleaved-pair RoPE to Q and K in torch."
    if qk_norm is None and rope is None:
        return q, k
    if rope is not None and rope[0].shape[-1] * 2 == q.shape[-1]:
        # Pair-resolution tables: the same angles, one per interleaved pair.
        rope = (rope[0].repeat_interleave(2, -1), rope[1].repeat_interleave(2, -1))
    out = []
    for x, w in (
        (q, None if qk_norm is None else qk_norm[0]),
        (k, None if qk_norm is None else qk_norm[1]),
    ):
        y = x.float()
        if w is not None:
            y = torch.nn.functional.rms_norm(y, (y.shape[-1],), w.float(), qk_norm[2])
        if rope is not None:
            cos, sin = rope
            re, im = y.reshape(*y.shape[:-1], -1, 2).unbind(-1)
            rot = torch.stack([-im, re], dim=-1).flatten(-2)
            n = y.shape[0]
            y = y * cos[:n, None, :] + rot * sin[:n, None, :]
        out.append(y.to(x.dtype))
    return out[0], out[1]


def bypass_attention(q, k, v, cu_q, cu_k, max_q, max_k, causal, scale, out):
    """Unpaged bf16/fp16 attention via built-in PyTorch SDPA on packed varlen
    ``(tokens, heads, D)``: the route's fallback and the benchmarks' baseline
    (zero CuTeDSL dependency)."""
    nq, nk = int(q.shape[0]), int(k.shape[0])
    head_dim = int(q.shape[2])
    if nq == 0 or nk == 0:
        if out is None:
            return q.new_zeros(q.shape)
        out.zero_()
        return out
    enable_gqa = q.shape[1] != k.shape[1]
    if (
        cu_q.numel() == 2
        and cu_k.numel() == 2
        and int(max_q) == nq
        and int(max_k) == nk
        and (not causal or nq == nk)
    ):
        res = (
            torch.nn.functional.scaled_dot_product_attention(
                q.unsqueeze(0).transpose(1, 2),
                k.unsqueeze(0).transpose(1, 2),
                v.unsqueeze(0).transpose(1, 2),
                is_causal=causal,
                scale=scale,
                enable_gqa=enable_gqa,
            )
            .transpose(1, 2)
            .squeeze(0)
        )
    elif (
        q.is_cuda
        and q.dtype in (torch.float16, torch.bfloat16)
        and head_dim <= 256
        and head_dim % 8 == 0
    ):
        from torch.nn.attention.varlen import varlen_attn

        qc = q if q.stride(-1) == 1 else q.contiguous()
        kc = k if k.stride(-1) == 1 else k.contiguous()
        vc = v if v.stride(-1) == 1 else v.contiguous()
        win = (-1, 0) if causal else (-1, -1)
        res = varlen_attn(
            qc,
            kc,
            vc,
            cu_q.to(torch.int32),
            cu_k.to(torch.int32),
            int(max_q),
            int(max_k),
            scale=scale,
            window_size=win,
            enable_gqa=enable_gqa,
        )
    else:
        res = torch.zeros_like(q)
        for a, b, ka, kb in _segments(cu_q, cu_k):
            if b == a or kb == ka:
                continue
            lq, lk = b - a, kb - ka
            use_is_causal = causal and lq == lk
            seg_mask = None
            if causal and lq != lk:
                pos = torch.arange(lq, device=q.device)[:, None] + (lk - lq)
                seg_mask = torch.arange(lk, device=q.device)[None, :] <= pos
            seg_out = torch.nn.functional.scaled_dot_product_attention(
                q[a:b].transpose(0, 1).unsqueeze(0),
                k[ka:kb].transpose(0, 1).unsqueeze(0),
                v[ka:kb].transpose(0, 1).unsqueeze(0),
                attn_mask=seg_mask,
                is_causal=use_is_causal,
                scale=scale,
                enable_gqa=enable_gqa,
            ).squeeze(0)
            res[a:b].copy_(seg_out.transpose(0, 1))
    if out is None:
        return res
    out.copy_(res)
    return out


def attend_fresh_quantized(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    cu_seqlens: torch.Tensor,
    max_seqlen: int,
    cu_seqlens_k: torch.Tensor | None = None,
    max_seqlen_k: int | None = None,
    causal: bool = False,
    softmax_scale: float | None = None,
    out: torch.Tensor | None = None,
    scratch: torch.Tensor | None = None,
    quantized: bool | None = None,
    k_bits: int = 8,
    v_bits: int = 8,
    smooth_k: bool = True,
    qk_norm: tuple[torch.Tensor, torch.Tensor, float] | None = None,
    rope: tuple[torch.Tensor, torch.Tensor] | None = None,
) -> torch.Tensor:
    "Compute attention over packed Q and fresh K/V, quantising K/V on the fly. Supports variable-length segments, causal masking, and optional Q/K normalization and RoPE."
    cu_k = cu_seqlens if cu_seqlens_k is None else cu_seqlens_k
    max_k = int(max_seqlen if max_seqlen_k is None else max_seqlen_k)
    if not q.is_cuda:
        q, k = qk_prologue_reference(q, k, qk_norm, rope)
        res = fresh_quantized_reference(
            q, k, v, cu_seqlens=cu_seqlens, cu_seqlens_k=cu_k, causal=causal,
            softmax_scale=softmax_scale, k_bits=k_bits, v_bits=v_bits, smooth_k=smooth_k,
        ).to(q.dtype)  # fmt: skip
        if out is None:
            return res
        out.copy_(res)
        return out
    from tkv.kernels.cuda.prefill.turbo_attn_int8_fresh import (
        fresh_key_refusal,
        fresh_unsupported_reason,
        turbo_attn_int8_fresh_varlen,
    )

    if cu_seqlens.dtype != torch.int32 or cu_k.dtype != torch.int32:
        raise ValueError("cu_seqlens must be int32 on the device (no host conversion here)")
    reason = fresh_unsupported_reason(q, k, v) or fresh_key_refusal(max_k)
    if reason is None and quantized is None:
        segments = max(1, int(cu_k.shape[0]) - 1)
        if int(k.shape[0]) < INT8_MIN_MEAN_KEYS * segments:
            reason = f"mean segment under {INT8_MIN_MEAN_KEYS} keys (the measured int8 crossover)"
    elif quantized is False:
        reason = "quantized=False"
    if reason is not None:
        _log_fallback_once(reason)
        q, k = qk_prologue_reference(q, k, qk_norm, rope)
        return bypass_attention(
            q, k, v, cu_seqlens, cu_k, int(max_seqlen), max_k, causal, softmax_scale, out
        )
    return turbo_attn_int8_fresh_varlen(
        q, k, v, cu_seqlens, cu_k, max_seqlen_k=max_k, causal=causal,
        softmax_scale=softmax_scale, out=out, scratch=scratch, k_bits=k_bits, v_bits=v_bits,
        smooth_k=smooth_k, qk_norm=qk_norm, rope=rope,
    )  # fmt: skip


@torch.library.custom_op("tkv::attend_fresh_quantized", mutates_args=())
def _attend_fresh_quantized_op(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    cu_seqlens_k: torch.Tensor,
    max_seqlen_q: int,
    max_seqlen_k: int,
    causal: bool,
    softmax_scale: float,
    quantized: bool | None = None,
    k_bits: int = 8,
    v_bits: int = 8,
) -> torch.Tensor:
    return attend_fresh_quantized(
        q, k, v, cu_seqlens=cu_seqlens_q, max_seqlen=max_seqlen_q, cu_seqlens_k=cu_seqlens_k,
        max_seqlen_k=max_seqlen_k, causal=causal, softmax_scale=softmax_scale, quantized=quantized,
        k_bits=k_bits, v_bits=v_bits,
    )  # fmt: skip


@_attend_fresh_quantized_op.register_fake
def _(
    q,
    k,
    v,
    cu_seqlens_q,
    cu_seqlens_k,
    max_seqlen_q,
    max_seqlen_k,
    causal,
    softmax_scale,
    quantized=None,
    k_bits=8,
    v_bits=8,
):
    return torch.empty_like(q)
