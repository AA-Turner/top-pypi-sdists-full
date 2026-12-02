# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Candidate configurations and ordering rules for the single-token decode sweep."

from __future__ import annotations

import math

# The cell lists live below the runtime (tkv.kernels.decode_cells); the sweep, its tests and the
# benchmarks keep reading them under these names.
from tkv.kernels.decode_cells import HPW as _AUTOTUNE_HPW  # noqa: F401
from tkv.kernels.decode_cells import HPW_TILE_TOKENS as _AUTOTUNE_HPW_TILE_TOKENS  # noqa: F401
from tkv.kernels.decode_cells import MIN_BLOCKS_PER_SM as _AUTOTUNE_MIN_BLOCKS_PER_SM  # noqa: F401
from tkv.kernels.decode_cells import (  # noqa: F401
    MMA_MIN_BLOCKS_PER_SM as _AUTOTUNE_MMA_MIN_BLOCKS_PER_SM,
)
from tkv.kernels.decode_cells import SIMT_KEEPERS as _SIMT_KEEPERS  # noqa: F401
from tkv.kernels.decode_cells import (
    SWA_MMA_MIN_BLOCKS as _AUTOTUNE_SWA_MMA_MIN_BLOCKS,  # noqa: F401
)
from tkv.kernels.decode_cells import (  # noqa: F401
    SWA_MMA_TILE_TOKENS as _AUTOTUNE_SWA_MMA_TILE_TOKENS,
)
from tkv.kernels.decode_cells import SWA_TILE_TOKENS as _AUTOTUNE_SWA_TILE_TOKENS  # noqa: F401
from tkv.kernels.decode_cells import TILE_TOKENS as _AUTOTUNE_TILE_TOKENS  # noqa: F401
from tkv.kernels.decode_cells import (
    decode_compile_axes,
    swa_compile_axes,
    untuned_ladder_cells,
)
from tkv.kernels.turbo_attn_decode import DECODE_HPW_MMA
from tkv.runtime._autotune_cache import _VARIANT_SPLITK, _VARIANT_SWA_SPLITK

# 1 is timed too: where batch x KV heads alone fills the device (64x2048 on a
# 4090) one split is the one-wave grid and needs no phase-2 reduce (the
# attend writes the output itself; 4090, 64x2048: 1/16 attend 48.1 us vs
# 2/8 attend+reduce 56.3).
_AUTOTUNE_SPLITS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
_AUTOTUNE_SWA_SPLITS = (2, 4, 8, 16, 32, 64)
# Split counts above ``_AUTOTUNE_SPLITS`` offered only where a lone sequence
# at long context is timed (:func:`splits_in_cell`). There one sequence x
# the KV heads is the whole grid, so only more splits fill the device; at
# any wider batch or shorter context the grid is already full and the
# extra partials are pure phase-2 cost, so those cells are not billed for
# the candidates.
_AUTOTUNE_WIDE_SPLITS = (512,)
_AUTOTUNE_WIDE_SPLITS_MAX_BATCH = 1
_AUTOTUNE_WIDE_SPLITS_MIN_BUCKET = 16384
# Where the tensor-core body is on the ladder, the SIMT walks (hpw 1, 2) are
# timed beside it only at a lone sequence up to this bucket. Re-timed on a
# 4090 after the short-context tensor-core work (24 cold layers, scattered
# pages, K4V4 vq2, each body's best cell; MiniCPM D=128 GQA 8, D=256 GQA 6,
# ring w=36 off / on), tensor core over SIMT: the tensor core wins every
# cell from 2x1024 and 1x2048 up (by 4-41%), and at 1x1024 everywhere but
# D=256 with the ring, where SIMT still wins by 27% (7.04 vs 8.93 us). So the
# SIMT cells stay only there: batch 1, bucket <= 1024.
_AUTOTUNE_SIMT_MAX_BUCKET = 1024
_AUTOTUNE_SIMT_MAX_BATCH = 1


def _wrapper_arch(wrapper) -> tuple[int, int] | None:
    """Compute capability of the device the wrapper will autotune on."""
    device = getattr(wrapper._core, "_device", None)
    if device is None:
        return None
    import torch

    device = torch.device(device)
    if device.type != "cuda" or not torch.cuda.is_available():
        return None
    return tuple(torch.cuda.get_device_capability(device))


def _wrapper_vec_size(wrapper) -> int:
    "Return the decode kernel lane width for the wrapper's head."
    from tkv.core import lane_dim
    from tkv.runtime._autotune_timing import _is_bypass

    head = int(wrapper._core._head_size)
    return max(1, -(-head // 32) if _is_bypass(wrapper) else lane_dim(head) // 32)


def _wrapper_compile_axes(wrapper) -> list[tuple[int, int, int]]:

    from tkv.runtime._autotune_timing import _is_bypass

    core = wrapper._core
    return decode_compile_axes(
        int(core._num_heads) // max(1, int(core._num_kv_heads)),
        _wrapper_vec_size(wrapper),
        loader_kind="bypass" if _is_bypass(wrapper) else "codec",
        arch=_wrapper_arch(wrapper),
        fuse_q_rot=bool(getattr(core, "_fuse_q_rot", False)),
    )


def splits_in_cell(splits: int, batch: int, bucket: int) -> bool:
    """Whether the ``(batch, bucket)`` cell times ``splits``."""
    if int(splits) <= _AUTOTUNE_SPLITS[-1]:
        return True
    return (
        int(batch) <= _AUTOTUNE_WIDE_SPLITS_MAX_BATCH
        and int(bucket) >= _AUTOTUNE_WIDE_SPLITS_MIN_BUCKET
    )


def hpw_in_cell(hpw: int, bucket: int, mma_offered: bool, batch: int = 1) -> bool:
    "Whether the cell times the specified heads-per-warp value."
    return (
        not mma_offered
        or int(hpw) == DECODE_HPW_MMA
        or (int(bucket) <= _AUTOTUNE_SIMT_MAX_BUCKET and int(batch) <= _AUTOTUNE_SIMT_MAX_BATCH)
    )


def _decode_ladder(sw: int, wrapper=None) -> list[tuple[str, int, int, int, int]]:
    "Return candidate configurations for a single-token sweep cell."
    if sw > 0:
        if wrapper is None:
            swa_axes = swa_compile_axes()
        else:
            core = wrapper._core
            swa_axes = swa_compile_axes(
                int(core._num_heads) // max(1, int(core._num_kv_heads)),
                _wrapper_vec_size(wrapper),
            )
        return [
            (_VARIANT_SWA_SPLITK, n, tt, mb, h)
            for n in _AUTOTUNE_SWA_SPLITS
            for tt, mb, h in swa_axes
        ]
    axes = _wrapper_compile_axes(wrapper) if wrapper is not None else untuned_ladder_cells()
    splits = (*_AUTOTUNE_SPLITS, *_AUTOTUNE_WIDE_SPLITS)
    return [(_VARIANT_SPLITK, n, tt, mb, h) for n in splits if n > 0 for tt, mb, h in axes]


def _seeded_ladder_order(
    ladder: list[tuple[str, int, int, int, int]],
    seed: tuple[str, int, int, int, int] | None,
) -> list[tuple[str, int, int, int, int]]:
    "Order a cell's candidate ladder for timing."
    if seed is None:
        return sorted(ladder, key=lambda c: (-c[1], c[2], c[3], c[4]))
    _, s_splits, s_tt, s_mb, s_hpw = seed
    s_log = math.log2(max(1, s_splits))
    return sorted(
        ladder,
        key=lambda c: (
            abs(math.log2(max(1, c[1])) - s_log),
            c[2] != s_tt,
            c[4] != s_hpw,
            c[3] != s_mb,
        ),
    )


def _held_pick(
    tied: list[tuple[str, int, int, int, int]], default: tuple[str, int, int, int, int] | None
) -> tuple[str, int, int, int, int]:
    "Select a candidate among statistically indistinguishable choices, preferring the default when tied."
    if default is not None and default in tied:
        return default
    if default is not None:
        d_log = math.log2(max(1, default[1]))
        return min(
            tied,
            key=lambda c: (
                abs(math.log2(max(1, c[1])) - d_log),
                c[1] < default[1],  # equidistant on the log ladder: prefer >=
                c[2],
                c[3],
                c[4],
                c[0],
            ),
        )
    return min(tied, key=lambda c: (-c[1], c[2], c[3], c[4], c[0]))
