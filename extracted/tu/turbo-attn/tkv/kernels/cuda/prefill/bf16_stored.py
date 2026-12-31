# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Stored keys and values as the bf16 prefill kernel reads them: packed codes, row norms and each side's levels.

The query stays bf16 and a stored element is its level times its row's norm, rounded once
(``_turbo_attn_bf16_codec.cuh``)."""

from __future__ import annotations

import weakref
from dataclasses import dataclass

import torch

from tkv.calibrate_online import fp16_grid
from tkv.core import codec_table_revision
from tkv.kernels.persistent_pool import persistent_pool

HEAD_DIMS = (64, 128, 256, 512)
BIT_WIDTHS = (2, 3, 4, 5, 6, 7, 8)
PAIR_BIT_WIDTHS = (2, 3, 4)

# id(centroids) -> (weakref, revision, levels), as turbo_attn_int8's tables.
_levels_cache: dict[int, tuple] = {}


def build_levels(
    centroids: torch.Tensor, bit_width: int, pairs: bool = False
) -> tuple[torch.Tensor, torch.Tensor]:
    """One side's levels: ``(table, lut)``.

    ``table`` is 8 int32 words on the host, the low bytes of up to 16 fp16 levels and then their high bytes. ``lut``
    is every fp16 level on the codebook's device. ``pairs``: a code is two elements wide and names two levels.

    A store fitted before levels were put on the fp16 grid is rounded onto it here."""
    n = 2 * 4**bit_width if pairs else 1 << bit_width
    levels = centroids.detach().float().reshape(-1)
    if levels.numel() != n:
        raise ValueError(f"bit width {bit_width} needs {n} levels, got {levels.numel()}")
    lut = fp16_grid(levels).half()
    if not bool(lut.isfinite().all()):
        raise ValueError("the codebook has a level that no fp16 value is near")
    table = torch.zeros(32, dtype=torch.uint8)
    if bit_width <= 4 and not pairs:
        raw = lut.cpu().contiguous().view(torch.uint8)
        table[:n], table[16 : 16 + n] = raw[0::2], raw[1::2]
    return table.view(torch.int32), lut.contiguous()


def side_levels(
    centroids: torch.Tensor, bit_width: int, pairs: bool = False
) -> tuple[torch.Tensor, torch.Tensor]:
    """:func:`build_levels`, once for each revision of a codebook."""
    try:
        stamp = (bit_width, pairs, codec_table_revision(centroids, "bf16 prefill codebook"))
    except RuntimeError:
        stamp = None
    key = id(centroids)
    hit = _levels_cache.get(key)
    if stamp is not None and hit is not None and hit[0]() is centroids and hit[1] == stamp:
        return hit[2]
    with persistent_pool():
        levels = build_levels(centroids, bit_width, pairs)
    if stamp is None:
        _levels_cache.pop(key, None)
        return levels
    ref = weakref.ref(centroids, lambda _r, k=key: _levels_cache.pop(k, None))
    _levels_cache[key] = (ref, stamp, levels)
    return levels


@dataclass(frozen=True)
class StoredRows:
    """What a launch over stored keys reads beside the packed codes, which it takes as ``k`` and ``v``.

    ``fresh_*`` are set together: keys from ``cached_len`` on are this step's own, read as bf16 from ``fresh_k`` and
    ``fresh_v`` at row ``key + fresh_off``."""

    k_norm: torch.Tensor  # (pages, page size, kv heads) bf16
    v_norm: torch.Tensor
    k_centroids: torch.Tensor
    v_centroids: torch.Tensor
    k_bits: int
    v_bits: int
    k_pairs: bool = False  # one code for two elements, and two levels for a code
    v_pairs: bool = False
    fresh_k: torch.Tensor | None = None  # (rows, kv heads, head dim) bf16
    fresh_v: torch.Tensor | None = None
    cached_len: torch.Tensor | None = None  # (sequences,) int32
    fresh_off: torch.Tensor | None = None

    def launch_args(self) -> tuple:
        """In the order ``bf16_paged_prefill_forward`` takes them, after its other arguments."""
        k_tab, k_lut = side_levels(self.k_centroids, self.k_bits, self.k_pairs)
        v_tab, v_lut = side_levels(self.v_centroids, self.v_bits, self.v_pairs)
        fresh = (self.fresh_k, self.fresh_v, self.cached_len, self.fresh_off)
        if any(x is None for x in fresh) and any(x is not None for x in fresh):
            raise ValueError(
                "a step's own keys need their values, the stored lengths and the offsets"
            )
        return (self.k_norm, self.v_norm, k_tab, v_tab, k_lut, v_lut, *fresh)


def decode_build(head_dim: int) -> tuple[int, int, int]:
    """The build whose work groups decode stored keys themselves: warps that only decode, key and value tiles in
    shared memory at a time, and work groups to an SM.

    At head dim 512 the warps that multiply take all registers of an SM, so they decode as well."""
    return (0, 3, 1) if head_dim == 512 else (4, 4, 1)


def unsupported_reason(
    *,
    head_dim: int,
    k_bits: int,
    v_bits: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
    q_dtype: torch.dtype,
) -> str | None:
    """Why the kernel cannot read these stored keys, or None."""
    if head_dim not in HEAD_DIMS:
        return f"head dim {head_dim} (served: {HEAD_DIMS})"
    if k_bits not in BIT_WIDTHS or v_bits not in BIT_WIDTHS:
        return f"widths K{k_bits} V{v_bits} (served: {BIT_WIDTHS})"
    if (vq_mode_k and k_bits not in PAIR_BIT_WIDTHS) or (
        vq_mode_v and v_bits not in PAIR_BIT_WIDTHS
    ):
        return f"codes of element pairs at widths K{k_bits} V{v_bits} (served: {PAIR_BIT_WIDTHS})"
    if q_dtype != torch.bfloat16:
        return f"queries of {q_dtype}"
    return None
