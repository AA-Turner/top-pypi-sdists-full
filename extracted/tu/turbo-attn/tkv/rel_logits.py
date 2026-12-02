# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The relative bias evaluated per distance, ahead of the attention launch.

The decode and prefill kernels (every route that takes a ``rel_bias``) add ``sum_k factors[t, h, k] * table[k, d]`` to a score whose key sits ``d`` back from the
query. Evaluated inside the kernel that is ``R`` factor loads and ``R`` table loads per scored key; the sum
depends only on ``(t, h, d)``, so it can be evaluated once per call over the ``E`` distances the bias covers
(:func:`rel_logits`) and the kernel then reads one float. A caller cannot know which route a call takes (a
decode-shaped step may be served by a prefill kernel after the logits were filled), so every route reads it. The producer runs the kernel's own chain, one
``fma`` per rank step from a zero accumulator in rank order, so the floats are the ones the kernel would have
computed and the attention output is bit for bit the factors form's.

When it pays: the producer costs ``T * Hq * E * R`` fmas and ``T * Hq * E * 4`` bytes written, a function of the
extent and not of the context, so against a kernel that scores ``min(ctx, E)`` biased keys per head it wins
from the first scored key it replaces ``R`` loads for, as long as the launch is not added: a caller that
already runs a kernel over the call's factors folds the chain into it (:func:`rel_logits_chain` is that
body). :func:`worth_precomputing` is the byte-budget half of the rule.
"""

from __future__ import annotations

import torch
import triton
import triton.language as tl

from tkv.rel_bias import RelBias, from_logits

__all__ = ["rel_logits", "rel_logits_chain", "worth_precomputing"]

#: Largest logits tensor (bytes) a call precomputes: past this the writes and the kernel's reads of them
#: cost more than the dot they replace (a large batch of long-extent rows).
MAX_LOGITS_BYTES = 8 << 20


@triton.jit
def rel_logits_chain(r_base, p_base, d, d_mask, E, RANK: tl.constexpr):
    """``sum_k r[k] * p[k, d]`` for the distances ``d`` as the decode kernels evaluate it: ``fma`` per rank step,
    rank order, from zero. Callable from any Triton kernel that has the factors row and the table."""
    acc = tl.zeros_like(d.to(tl.float32))
    for k in tl.static_range(RANK):
        rk = tl.load(r_base + k)
        pk = tl.load(p_base + k * E + d, d_mask, 0.0)
        acc = tl.math.fma(rk, pk, acc)
    return acc


@triton.jit
def _rel_logits_kernel(R, P, OUT, E, RANK: tl.constexpr, BLOCK: tl.constexpr):
    row = tl.program_id(0)
    d = tl.program_id(1) * BLOCK + tl.arange(0, BLOCK)
    mask = d < E
    acc = rel_logits_chain(R + row * RANK, P, d, mask, E, RANK)
    tl.store(OUT + row.to(tl.int64) * E + d, acc, mask)


def worth_precomputing(num_tokens: int, num_qo_heads: int, extent: int) -> bool:
    "Whether the logits tensor of a call fits the byte budget (the half of the rule that depends on the call)."
    return num_tokens * num_qo_heads * extent * 4 <= MAX_LOGITS_BYTES


def rel_logits(rel_bias: RelBias, out: torch.Tensor | None = None) -> RelBias:
    """The per-distance form of ``rel_bias`` (factors ``[T, Hq, R]`` fp32, table ``[R, E]`` fp32, any ``R``).

    ``out`` is an optional ``[T, Hq, E]`` fp32 buffer to write into (a persistent one keeps a captured graph's
    addresses fixed).
    """
    r, p = rel_bias.factors, rel_bias.table
    t, h, rank = r.shape
    e = p.shape[1]
    if (
        r.dtype != torch.float32
        or p.dtype != torch.float32
        or not r.is_contiguous()
        or not p.is_contiguous()
    ):
        raise ValueError("rel_logits: factors and table must be contiguous fp32")
    if out is None:
        out = torch.empty((t, h, e), dtype=torch.float32, device=r.device)
    block = 256
    _rel_logits_kernel[(t * h, triton.cdiv(e, block))](r, p, out, e, RANK=rank, BLOCK=block)
    return from_logits(out)
