# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Torch reference implementations of trained-quant operations and fused pipelines."

from __future__ import annotations

import torch

from tkv.latent.quant import (  # noqa: F401  (re-exported for the kernel tests)
    DSV4_FP4_INDEX,
    E2M1_MAGNITUDES,
    E2M1_MIDPOINTS,
    FP4_AMAX_FLOOR,
    FP4_E2M1_MAX,
    FP8_AMAX_FLOOR,
    FP8_E4M3_MAX,
    BlockFormat,
    Element,
    ScaleRule,
    e2m1_roundtrip_unit,
    pow2_ceil_scale,
)

#: Channels one lane owns. The kernels fix it so the pooling load is a
#: ``float4`` and the Hadamard's first two butterfly stages stay in registers.
PER_LANE = 4


def _fp8(group: int) -> BlockFormat:
    return BlockFormat(Element.FP8_E4M3, group, ScaleRule.POW2_DIV)


def _grouped(x: torch.Tensor, group: int) -> torch.Tensor:
    width = x.shape[-1]
    if width % group != 0:
        raise ValueError(f"last dim {width} is not a multiple of the group width {group}")
    return x.reshape(*x.shape[:-1], width // group, group)


def fp8_group_scale(x: torch.Tensor, group: int) -> torch.Tensor:
    "Return the FP8 scale for each channel group."
    return _fp8(group).scales(x).unsqueeze(-1)


def fp8_quantize(x: torch.Tensor, group: int) -> tuple[torch.Tensor, torch.Tensor]:
    """``(payload, scale)`` — the E4M3 codes (grouped) and their power-of-two scale."""
    payload, scale = _fp8(group).quantize(x)
    payload = _grouped(payload.view(torch.float8_e4m3fn), group)
    return payload, scale.float().unsqueeze(-1)


def fp8_roundtrip(x: torch.Tensor, group: int) -> torch.Tensor:
    "Quantize and dequantize values using grouped FP8 E4M3."
    return _fp8(group).roundtrip(x)


def fp4_roundtrip(x: torch.Tensor, group: int) -> torch.Tensor:
    "Quantize and dequantize values using grouped E2M1."
    return BlockFormat(Element.FP4_E2M1, group, ScaleRule.POW2_DIV, signed_zero=False).roundtrip(x)


def hadamard_transform(x: torch.Tensor) -> torch.Tensor:
    """Sylvester-ordered Walsh-Hadamard transform of the last dim, times
    ``width ** -0.5``."""
    width = x.shape[-1]
    if width & (width - 1):
        raise ValueError(f"last dim {width} is not a power of two")
    out = x.float().reshape(-1, width)
    step = 1
    while step < width:
        out = out.reshape(-1, width // (2 * step), 2, step)
        low, high = out[:, :, 0, :], out[:, :, 1, :]
        out = torch.cat([low + high, low - high], dim=-1).reshape(-1, width)
        step *= 2
    return (out * width**-0.5).reshape(x.shape).to(x.dtype)


def apply_interleaved_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    "Apply interleaved rotary embedding to channel pairs."
    x32 = x.float()
    pairs = x32.unflatten(-1, (-1, 2))
    even, odd = pairs[..., 0], pairs[..., 1]
    c = cos.float().unflatten(-1, (-1, 2))[..., 0]
    s = sin.float().unflatten(-1, (-1, 2))[..., 0]
    rotated = torch.stack([even * c - odd * s, even * s + odd * c], dim=-1)
    return rotated.flatten(-2).to(x.dtype)


def encode_slot(latent: torch.Tensor, *, head_dim: int, rope: int, group: int) -> torch.Tensor:
    "Encode latents into packed slots."
    from tkv.kernels.turbo_attn_decode_latent_mqa import _trained_layout

    return _trained_layout(head_dim, rope, group).encode(latent)


def _xor_butterfly_sum(v: torch.Tensor) -> torch.Tensor:
    "Sum values across lanes using an XOR butterfly."
    lanes = v.shape[-1]
    off = lanes >> 1
    while off > 0:
        idx = torch.arange(lanes, device=v.device) ^ off
        v = v + v.index_select(-1, idx)
        off >>= 1
    return v[..., 0]


def block_sum_of_squares(v: torch.Tensor) -> torch.Tensor:
    "Compute the sum of squares across the last dimension."
    width = v.shape[-1]
    threads = width // PER_LANE
    lead = v.shape[:-1]
    per_lane = v.reshape(*lead, threads, PER_LANE).float()
    acc = torch.zeros(*lead, threads, dtype=torch.float32, device=v.device)
    for j in range(PER_LANE):
        acc = acc + per_lane[..., j] * per_lane[..., j]
    warps = threads // 32
    acc = _xor_butterfly_sum(acc.reshape(*lead, warps, 32))
    total = torch.zeros(*lead, dtype=torch.float32, device=v.device)
    for w in range(warps):
        total = total + acc[..., w]
    return total


def gate_pool(pool_kv: torch.Tensor, pool_score: torch.Tensor) -> torch.Tensor:
    "Compute a softmax-gated pool across the window axis."
    span = pool_kv.shape[1]
    kv = pool_kv.float()
    score = pool_score.float()
    mx = score.amax(dim=1)
    den = torch.zeros_like(mx)
    for s in range(span):
        den = den + torch.exp(score[:, s] - mx)
    acc = torch.zeros_like(mx)
    for s in range(span):
        acc = acc + kv[:, s] * (torch.exp(score[:, s] - mx) / den)
    return acc


def _rsqrt_rn(x: torch.Tensor) -> torch.Tensor:
    "Compute the correctly rounded fp32 reciprocal square root."
    return (1.0 / torch.sqrt(x.double())).float()


def compress_store_reference(
    pool_kv: torch.Tensor,
    pool_score: torch.Tensor,
    norm_weight: torch.Tensor,
    cos_table: torch.Tensor,
    sin_table: torch.Tensor,
    entry_pos: torch.Tensor,
    *,
    rope_head_dim: int,
    group: int,
    eps: float,
) -> torch.Tensor:
    """The compress kernel's whole arithmetic: ``(entries, slot_bytes)`` uint8."""
    width = pool_kv.shape[-1]
    pooled = gate_pool(pool_kv, pool_score)
    var = block_sum_of_squares(pooled) / float(width)
    rstd = _rsqrt_rn(var + eps).unsqueeze(-1)
    entry = norm_weight.float() * (pooled * rstd)

    pos = entry_pos.long()
    head, tail = entry[..., :-rope_head_dim], entry[..., -rope_head_dim:]
    tail = apply_interleaved_rope(tail, cos_table[pos], sin_table[pos])
    finalized = torch.cat([fp8_roundtrip(head, group), tail], dim=-1)
    return encode_slot(finalized, head_dim=width, rope=rope_head_dim, group=group)


def indexer_q_reference(
    q: torch.Tensor,
    cos_table: torch.Tensor,
    sin_table: torch.Tensor,
    positions: torch.Tensor,
    *,
    rope_head_dim: int,
    fp4_group: int,
) -> torch.Tensor:
    "Compute the indexer-query kernel\u2019s reference output."
    pos = positions.long()
    cos = cos_table[pos].unsqueeze(-2)
    sin = sin_table[pos].unsqueeze(-2)
    head, tail = q[..., :-rope_head_dim], q[..., -rope_head_dim:]
    tail = apply_interleaved_rope(tail, cos, sin)
    rotated = torch.cat([head, tail], dim=-1)
    return fp4_roundtrip(hadamard_transform(rotated), fp4_group)
