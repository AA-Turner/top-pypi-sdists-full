# SPDX-License-Identifier: Apache-2.0
"""Single-sequence verify over bounded paged TKV4. Shares the int8 split arena."""

import triton
import triton.language as tl

from tkv.kernels.cuda.prefill.compact_launch import launch_compact
from tkv.kernels.cuda.prefill.split_scratch import get_split_scratch


@triton.jit
def _merge(parts, lse, out, G: tl.constexpr, D: tl.constexpr):
    row = tl.program_id(0)
    split = row * G + tl.arange(0, G)
    dim = tl.program_id(1) * 32 + tl.arange(0, 32)
    z = tl.load(lse + split)
    # Unused splits only write LSE. Their partials may be uninitialised.
    live = z != -float("inf")
    vals = tl.load(parts + split[:, None] * D + dim[None, :], live[:, None], 0.0)
    peak = tl.max(z, 0)
    weight = tl.where(live, tl.exp(z - peak), 0.0)
    result = tl.sum(vals * weight[:, None], 0) / tl.maximum(tl.sum(weight, 0), 1.0e-20)
    tl.store(out + row * D + dim, result)


def run(q, cache, table, cu_k, *, kt, vt, k_unit, v_unit, scale, ring, splits, out):
    """Launch the prewarmed pair. The caller selects the candidate before capture."""
    rows, heads, dim = q.shape
    if (
        out.shape != q.shape
        or out.dtype != q.dtype
        or not out.is_contiguous()
        or out.device != q.device
    ):
        raise ValueError("compact verify requires a matching contiguous output")
    if splits <= 0 or splits & (splits - 1):
        raise ValueError("compact merge requires power-of-two splits")
    parts, lse = get_split_scratch(
        num_splits=splits,
        num_tokens=rows,
        num_heads=heads,
        head_dim=dim,
        device=q.device,
        fill=False,
    )
    launch_compact(
        q,
        cache,
        kt,
        vt,
        table,
        parts,
        lse,
        cu_k,
        splits=splits,
        sm=scale,
        k_unit=k_unit,
        v_unit=v_unit,
        ring=ring,
    )
    _merge[(rows * heads, dim // 32)](parts, lse, out, splits, dim, num_warps=1)
    return out


def launch(q, cache, table, cu_k, *, kc, vc, scale, ring, splits, out=None):
    """Reuse the exact calibrated lookup tables of the native INT8 reader."""
    import torch

    from tkv.kernels.cuda.prefill.turbo_attn_int8 import _luts

    kt, _, k_unit, _, _ = _luts(kc, vq_mode=True, bit_width=4)
    vt, _, v_unit, _, _ = _luts(vc, vq_mode=True, bit_width=4)
    return run(
        q,
        cache,
        table,
        cu_k,
        kt=kt,
        vt=vt,
        k_unit=k_unit,
        v_unit=v_unit,
        scale=scale,
        ring=ring,
        splits=splits,
        out=out if out is not None else torch.empty_like(q),
    )
