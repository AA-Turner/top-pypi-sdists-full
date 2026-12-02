# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Additive low-rank relative-position bias and the per-token attention sink.

Two per-call score inputs the attention kernels take beside the static
per-head sink and the build-time soft-cap / ALiBi:

``RelBias``
    A bias added to the logit after the softmax scale: ``logit = (q . k) *
    scale + bias``. The bias of query token ``t``, query head ``h`` and key
    position ``j`` is ``sum_k factors[t, h, k] * table[k, d]`` with ``d =
    pos_t - pos_j``, and 0 when ``d`` is outside ``[0, extent)``: zero, not
    clamped and not ``-inf``. The causal mask and a sliding window apply
    separately. ``factors`` is per query token and head, ``table`` is shared by
    every head of the layer.

per-token sink
    One extra raw (unscaled) logit per (token, query head), a ``[T, Hq]`` fp32
    tensor added to the softmax denominator with a zero value. The existing
    static sink is ``[Hq]``; both forms go through the same ``attn_sink``
    argument (:func:`prepare_attn_sink`).

``reference_attention`` is the pure-torch statement of both, for tests and for
numerics baselines.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import torch

#: Rank of the factorisation. The kernels are built for this one value.
REL_BIAS_RANK = 16


class RelBias(NamedTuple):
    """The additive relative bias of one attention call.

    ``factors``: ``[T, Hq, R]`` (fp32 or bf16), one row per query token in the
    packed order of ``q`` (decode: one per sequence; verify: ``batch * block_m``
    rows, sequence-major; prefill: one per packed token). ``table``: ``[R, E]``
    (fp32 or bf16), ``R == REL_BIAS_RANK``. ``extent``: ``E``, the width of the
    window the bias covers; keys more than ``extent - 1`` positions back get
    no bias.
    """

    factors: torch.Tensor
    table: torch.Tensor
    extent: int


def refuse_unsupported_inputs(
    fn_name: str,
    why: str,
    *,
    rel_bias: RelBias | None = None,
    token_sink: bool = False,
) -> None:
    "Raise, naming ``fn_name`` and what it was given, when a route cannot take the new inputs."
    given = [
        name
        for name, present in (("rel_bias", rel_bias is not None), ("[T, Hq] attn_sink", token_sink))
        if present
    ]
    if given:
        raise NotImplementedError(f"{fn_name}: {' and '.join(given)} not supported: {why}")


def require_rel_bias_alone(
    rel_bias: RelBias | None, softcap: float, alibi_slopes: object, fn_name: str
) -> None:
    "Refuse the relative bias beside soft-capping or ALiBi: no served model combines them."
    if rel_bias is not None and (softcap or alibi_slopes is not None):
        raise NotImplementedError(
            f"{fn_name}: rel_bias with softcap or alibi_slopes is not supported (the kernels "
            "build one score modifier per module; rel_bias is exclusive with the other two)"
        )


def is_logits_form(rel_bias: RelBias) -> bool:
    "Whether ``rel_bias`` carries its per-distance logits (:func:`from_logits`) instead of factors and a table."
    return rel_bias.table.numel() == 0


def rel_bias_form(rel_bias: RelBias | None) -> int:
    """The build form a decode launch needs: 0 no bias, 1 factors and a table, 2 per-distance logits.

    The logits form is a build of its own: a runtime branch beside the factors loop costs the verify
    loaders registers (a spill), so each form compiles only the code it reads.
    """
    if rel_bias is None:
        return 0
    return 2 if is_logits_form(rel_bias) else 1


def from_logits(logits: torch.Tensor) -> RelBias:
    """A bias given as its logits ``[T, Hq, E]``: ``logits[t, h, d] = sum_k factors[t, h, k] * table[k, d]``,
    evaluated by :func:`tkv.rel_logits.rel_logits` (the kernels' own fma chain, so every route reads the
    bits it would have computed). Any rank; the decode and prefill routes (CuTe and int8) take this form at
    every rank, the factors form only at :data:`REL_BIAS_RANK`.
    """
    return RelBias(logits, logits.new_empty(0), int(logits.shape[-1]))


def prepare_rel_bias(
    rel_bias: RelBias | None,
    *,
    num_tokens: int,
    num_qo_heads: int,
    device: torch.device,
    fn_name: str,
    allow_logits: bool = False,
) -> RelBias | None:
    """Validate a ``RelBias`` and return it as contiguous fp32 tensors on ``device``.

    With ``allow_logits`` a bias already evaluated per distance (:func:`from_logits`: ``factors`` is
    ``[T, Hq, E]`` and ``table`` empty) passes through; a route that cannot read that form leaves it off and
    refuses it by name.

    fp32 inputs already on ``device`` and contiguous are returned as they are
    (no copy), so a caller that keeps its table fp32 pays nothing per layer.
    """
    if rel_bias is None:
        return None
    if not isinstance(rel_bias, RelBias):
        raise TypeError(f"{fn_name}: rel_bias must be a tkv.rel_bias.RelBias, got {type(rel_bias)}")
    r, p = rel_bias.factors, rel_bias.table
    if is_logits_form(rel_bias):
        if not allow_logits:
            raise NotImplementedError(
                f"{fn_name}: rel_bias given as per-distance logits (from_logits); this route reads "
                "factors and a table"
            )
        if r.dim() != 3 or tuple(r.shape[:2]) != (num_tokens, num_qo_heads) or r.shape[2] <= 0:
            raise ValueError(
                f"{fn_name}: rel_bias logits must be [T={num_tokens}, Hq={num_qo_heads}, E], "
                f"got {tuple(r.shape)}"
            )
        if int(rel_bias.extent) != r.shape[2] or r.dtype != torch.float32 or r.device != device:
            raise ValueError(
                f"{fn_name}: rel_bias logits must be fp32 on {device} with extent == E "
                f"(extent {rel_bias.extent}, shape {tuple(r.shape)}, {r.dtype}, {r.device})"
            )
        return RelBias(r.detach().contiguous(), p, int(rel_bias.extent))
    if r.dim() != 3 or tuple(r.shape) != (num_tokens, num_qo_heads, r.shape[-1]):
        raise ValueError(
            f"{fn_name}: rel_bias.factors must be [T={num_tokens}, Hq={num_qo_heads}, "
            f"R={REL_BIAS_RANK}], got {tuple(r.shape)}"
        )
    if r.shape[-1] != REL_BIAS_RANK:
        raise ValueError(
            f"{fn_name}: rel_bias rank {r.shape[-1]} != {REL_BIAS_RANK}; the kernels are built "
            f"for rank {REL_BIAS_RANK} only"
        )
    if p.dim() != 2 or p.shape[0] != REL_BIAS_RANK:
        raise ValueError(
            f"{fn_name}: rel_bias.table must be [R={REL_BIAS_RANK}, E], got {tuple(p.shape)}"
        )
    if int(rel_bias.extent) != p.shape[1] or p.shape[1] <= 0:
        raise ValueError(
            f"{fn_name}: rel_bias.extent {rel_bias.extent} != table width {p.shape[1]}"
        )
    for name, t in (("factors", r), ("table", p)):
        if t.dtype not in (torch.float32, torch.bfloat16):
            raise ValueError(f"{fn_name}: rel_bias.{name} must be fp32 or bf16, got {t.dtype}")
        if t.device != device:
            raise ValueError(f"{fn_name}: rel_bias.{name} is on {t.device}, q is on {device}")
    return RelBias(
        r.detach().to(dtype=torch.float32).contiguous(),
        p.detach().to(dtype=torch.float32).contiguous(),
        int(rel_bias.extent),
    )


def synthetic_rel_bias(like: RelBias, num_tokens: int) -> RelBias:
    """A bias shaped for ``num_tokens`` query tokens, with ``like``'s head count, rank, extent,
    dtypes and device, and the table itself (shared by every token).

    For a caller that launches the kernel on its own query batch (the autotune sweep, a prewarm):
    the call's real factors belong to the call's tokens, and the kernel refuses any other count.
    The factors are small random values: the kernel's cost does not depend on them, only on the
    build and the extent.
    """
    t, h, r = like.factors.shape
    if is_logits_form(like):
        g = torch.Generator(device=like.factors.device).manual_seed(0)
        logits = torch.randn(
            num_tokens, h, r, generator=g, device=like.factors.device, dtype=torch.float32
        )
        return from_logits(logits * 0.1)
    g = torch.Generator(device=like.factors.device).manual_seed(0)
    factors = (
        torch.randn(num_tokens, h, r, generator=g, device=like.factors.device, dtype=torch.float32)
        * 0.1
    ).to(like.factors.dtype)
    return RelBias(factors, like.table, like.extent)


def rel_bias_matrix(
    rel_bias: RelBias,
    q_pos: torch.Tensor,
    k_pos: torch.Tensor,
) -> torch.Tensor:
    """Dense bias ``[T, Hq, S]`` (fp32) for query positions ``q_pos[T]``, key positions ``k_pos[S]``.

    The reference the kernels are held to: it materialises what they compute
    per KV tile.
    """
    r = rel_bias.factors.float()
    p = rel_bias.table.float()
    d = q_pos.long()[:, None] - k_pos.long()[None, :]
    inside = (d >= 0) & (d < rel_bias.extent)
    cols = p[:, d.clamp(0, rel_bias.extent - 1)]  # [R, T, S]
    bias = torch.einsum("thr,rts->ths", r, cols)
    return torch.where(inside[:, None, :], bias, torch.zeros((), dtype=bias.dtype))


def reference_attention(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    scale: float,
    q_pos: torch.Tensor,
    k_pos: torch.Tensor | None = None,
    rel_bias: RelBias | None = None,
    attn_sink: torch.Tensor | None = None,
    sliding_window: int = 0,
    causal: bool = True,
) -> torch.Tensor:
    """fp32 attention of one sequence with the optional bias and sink.

    ``q`` ``[T, Hq, D]`` at positions ``q_pos[T]``; ``k``/``v`` ``[S, Hkv, D]`` at
    ``k_pos[S]`` (default ``arange(S)``). ``Hq`` must be a multiple of ``Hkv``
    (any ratio, 3 included). ``attn_sink`` is ``[Hq]`` or ``[T, Hq]``. The sink
    is a raw logit in the denominator with a zero value. ``sliding_window`` W
    keeps keys with ``pos_t - pos_j < W``.
    """
    t, hq, _ = q.shape
    s, hkv, _ = k.shape
    if hq % hkv:
        raise ValueError(f"reference_attention: Hq={hq} is not a multiple of Hkv={hkv}")
    group = hq // hkv
    if k_pos is None:
        k_pos = torch.arange(s, device=q.device)
    kf = k.float().repeat_interleave(group, dim=1)
    vf = v.float().repeat_interleave(group, dim=1)
    logits = torch.einsum("thd,shd->hts", q.float(), kf) * scale
    if rel_bias is not None:
        logits = logits + rel_bias_matrix(rel_bias, q_pos, k_pos).permute(1, 0, 2)
    d = q_pos.long()[:, None] - k_pos.long()[None, :]
    keep = torch.ones_like(d, dtype=torch.bool)
    if causal:
        keep &= d >= 0
    if sliding_window > 0:
        keep &= d < sliding_window
    logits = logits.masked_fill(~keep[None], -math.inf)
    if attn_sink is not None:
        sink = attn_sink.float()
        sink = sink[None, :, None].expand(t, hq, 1) if sink.dim() == 1 else sink[:, :, None]
        logits = torch.cat([logits, sink.permute(1, 0, 2)], dim=-1)
        probs = torch.softmax(logits, dim=-1)[..., :-1]
    else:
        probs = torch.softmax(logits, dim=-1)
    probs = torch.nan_to_num(probs, nan=0.0)
    return torch.einsum("hts,shd->thd", probs, vf)
