# SPDX-License-Identifier: Apache-2.0
"""Build and launch the single-sequence, TKV4 VQ2 compact verify kernel."""

from __future__ import annotations

import os
from functools import cache

import torch

from tkv.kernels import _devmod

_SOURCE = os.path.join(os.path.dirname(__file__), "_compact_verify.cu")


def compile_compact(head_dim: int, page_size: int) -> str:
    """Return the device-only variant path, including on GPU-less bake hosts."""
    if head_dim not in (128, 256) or page_size not in (4, 128):
        raise ValueError(f"unsupported compact verify dimensions {head_dim=}, {page_size=}")
    return _devmod.compile_device_kernel(
        cu_path=_SOURCE,
        cache_name=f"tkv_compact_verify_d{head_dim}_p{page_size}_v1",
        defines={"TKV_DIM": head_dim, "TKV_PAGE": page_size},
        kernel_label="compact verify",
        params_repr=f"{head_dim=}, {page_size=}",
        extra_include_paths=[os.path.dirname(_devmod.__file__)],
    )


@cache
def _prepared(head_dim: int, page_size: int, device_index: int):
    # Preloading is per CUDA context even when the bound module is shared.
    if torch.cuda.is_current_stream_capturing():
        raise RuntimeError("prepare_compact must run on this device before graph capture")
    path = compile_compact(head_dim, page_size)
    mod = _devmod.aux_variant("compact_verify", path)
    mod.preload()
    return mod


def prepare_compact(head_dim: int, page_size: int):
    """Preload the module on the current CUDA device before capture."""
    return _prepared(head_dim, page_size, torch.cuda.current_device())


def launch_compact(
    q: torch.Tensor,
    cache: torch.Tensor,
    kt: torch.Tensor,
    vt: torch.Tensor,
    table: torch.Tensor,
    parts: torch.Tensor,
    lse: torch.Tensor,
    cu_k: torch.Tensor,
    *,
    splits: int,
    sm: float,
    k_unit: float,
    v_unit: float,
    ring=None,
) -> None:
    """Write compact partials for a causal chain with one sequence.

    The caller supplies valid page IDs and cumulative lengths, and exclusive
    scratch. The split scratch is physically token/head/split ordered here.
    """
    if q.ndim != 3 or cache.ndim != 3 or not q.is_cuda:
        raise ValueError("compact verify requires CUDA Q[T,H,D] and cache[pages,page,bytes]")
    module = prepare_compact(q.shape[-1], cache.shape[1])
    fields = ring.loader_fields() if ring is not None else None
    module.compact_verify(
        q,
        cache,
        kt,
        vt,
        table,
        parts,
        lse,
        cu_k,
        splits,
        sm,
        k_unit,
        v_unit,
        fields["ring_q"] if fields else None,
        fields["ring_s"] if fields else None,
        fields["ring_tag"] if fields else None,
        fields["ring_w"] if fields else 0,
        fields["ring_entries"] if fields else 0,
    )


def launch_compact_merge(
    parts: torch.Tensor,
    lse: torch.Tensor,
    out: torch.Tensor,
    *,
    splits: int,
    page_size: int,
) -> None:
    """Merge compact verify split partials into ``out`` with Blackwell PDL."""
    module = prepare_compact(out.shape[-1], page_size)
    module.compact_verify_merge(parts, lse, out, splits)
