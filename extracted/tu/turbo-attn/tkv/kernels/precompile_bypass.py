# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The kernels a ``tkv-bypass`` boot loads, named without a calibration store.

``--kv-cache-dtype auto`` serves raw 16-bit KV through the ``tkv-bypass`` runtime
(``tkv.runtime.bypass_bf16``). That runtime launches the same split-K decode and verify kernels
as the codec, built with ``loader_kind="bypass"``: a different module (``..._ldbypass_dev``)
from the codec's, keyed by no bit width and no calibration. ``tkv.kernels.precompile --bypass``
and ``tkv.kernels.bake_manifest {names,manifest,key,verify} -- --bypass ...`` plan and build
exactly these, where ``--from-store`` plans the codec's.

What a bypass boot requests, and so what is planned here:

* single-token decode: one module per decode pick cell the dispatch can launch for the shape
  (``decode_compile_axes`` for the bypass loader, plus the cell an untuned call resolves to).
  Sliding-window layers launch the SAME full-range module: the window is a launch argument of
  the bypass decode, so no SWA decode module exists to plan;
* MTP verify (``--num-spec-tokens K > 0``): the verify module at ``block_m = 1 + K`` for each
  window kind a layer of the shape has (full always, sliding where the model has sliding layers);
* the shape-independent helpers the launches run from (``precompile`` builds them for every
  deployment: page metadata, prefill split-combine);
* the sparse top-k selection of a model whose config declares a block-sparse (QSA) indexer: the
  indexer selects pages the same way whatever the KV dtype.

The bypass runtime attaches no recent ring and no codec fusion, so neither is a planned axis. Its
prefill is the CuTeDSL kernel the boot warms, which no manifest names.
"""

from __future__ import annotations

import os
from functools import partial
from typing import NamedTuple

from tkv.config import tkv_flags
from tkv.kernels._splitk_call_args import UnifiedSplitKCompileArgs
from tkv.kernels._turbo_attn_decode_common import resolve_bypass_vec_size
from tkv.kernels.decode_cells import decode_compile_axes
from tkv.kernels.turbo_attn_decode import (
    _RANGE_FULL,
    DECODE_HPW_MMA,
    DEFAULT_TILE_TOKENS,
    LEGACY_MIN_BLOCKS_PER_SM,
    _get_unified_splitk_module,
    _get_unified_splitk_mtp_module,
    bypass_mtp_compile_args,
    mtp_block_m_ceiling,
    mtp_reduce_nwarps_candidates,
    resolve_decode_hpw,
    resolve_decode_variant_flags,
)

#: The bit-width axis is moot for bypass (no codec); the kernel template still keys on it for its
#: shared-memory math, and the launch pins it here (``tq_splitk_batch_decode``).
_PINNED_BITS = 4


class BypassShape(NamedTuple):
    "One rank's attention shape: what names a bypass decode module."

    gqa_ratio: int
    vec_size: int
    head_dim: int
    sliding: bool


def shape_of(head_dim: int, gqa_ratio: int, *, sliding: bool) -> BypassShape:
    "The shape of a layer kind of ``head_dim``; its vector width is the bypass launch's own."
    vec = resolve_bypass_vec_size(head_dim, "precompile --bypass")
    return BypassShape(gqa_ratio, vec, head_dim, sliding)


def build_arch() -> tuple[int, int] | None:
    "The one arch a bake builds for, ``(major, minor)``, or ``None`` to ask the device."
    raw = tkv_flags().build_arch or os.environ.get("TORCH_CUDA_ARCH_LIST", "")
    raw = raw.split(";")[0].strip().removesuffix("+PTX")
    if not raw:
        return None
    major, _, minor = raw.partition(".")
    return int(major), int(minor or 0)


def _default_cell(gqa: int, vec: int) -> tuple[int, int, int] | None:
    """The cell an untuned bypass call launches, when the dispatch keeps it on the tensor-core
    body, else ``None`` (it then launches a cell the ladder already holds)."""
    got = resolve_decode_hpw(
        DECODE_HPW_MMA,
        gqa,
        tile_tokens=DEFAULT_TILE_TOKENS,
        use_nsmem=False,
        emit_aging_scores=False,
        loader_kind="bypass",
        vec_size=vec,
        fuse_q_rot=False,
    )
    if got != DECODE_HPW_MMA:
        return None
    return DEFAULT_TILE_TOKENS, LEGACY_MIN_BLOCKS_PER_SM, DECODE_HPW_MMA


def score_mod_forms(score_mod: dict) -> list[dict]:
    """The score-modifier axes of every build a deployment of ``score_mod`` warms.

    A relative-bias model serves its bias as factors and a table (relbias=1) or as per-distance values
    (relbias=2); each is a build of its own, because a runtime branch between them costs the verify loaders
    registers. Every other model has the one build.
    """
    return [score_mod, {**score_mod, "relbias": 2}] if score_mod.get("relbias") else [score_mod]


def decode_compile_args(
    shape: BypassShape, *, arch: tuple[int, int] | None, score_mod: dict
) -> list[UnifiedSplitKCompileArgs]:
    "The decode modules a bypass boot of ``shape`` can request."
    sh, rc, pf = resolve_decode_variant_flags(shape.vec_size)
    cells = list(
        decode_compile_axes(shape.gqa_ratio, shape.vec_size, loader_kind="bypass", arch=arch)
    )
    default = _default_cell(shape.gqa_ratio, shape.vec_size)
    if default is not None and default not in cells:
        cells.append(default)
    return [
        UnifiedSplitKCompileArgs(
            gqa_ratio=shape.gqa_ratio,
            vec_size=shape.vec_size,
            k_bit_width=_PINNED_BITS,
            v_bit_width=_PINNED_BITS,
            range_policy=_RANGE_FULL,
            tile_tokens=int(tt),
            min_blocks_per_sm=int(mb),
            smem_half=sh,
            reduce_nchunk=rc,
            prefetch=pf,
            logical_head_dim=shape.head_dim,
            loader_kind="bypass",
            hpw=int(hpw),
            **form,
        )
        for form in score_mod_forms(score_mod)
        for tt, mb, hpw in cells
    ]


def verify_compile_args(shape: BypassShape, *, spec_tokens: int, score_mod: dict) -> list:
    "The MTP verify modules of a bypass boot that drafts ``spec_tokens`` tokens."
    block_m = 1 + int(spec_tokens)
    # Past the split-K ceiling the verify chunk takes the prefill route, which no verify module
    # serves.
    if int(spec_tokens) <= 0 or block_m > int(mtp_block_m_ceiling()):
        return []
    return [
        bypass_mtp_compile_args(
            shape.gqa_ratio,
            shape.vec_size,
            shape.head_dim,
            block_m,
            sliding_window=window,
            reduce_nwarps=rw,
            **form,
        )
        for form in score_mod_forms(score_mod)
        for window in ((0, 1) if shape.sliding else (0,))
        for rw in mtp_reduce_nwarps_candidates()
    ]


def entries(
    shapes: list[BypassShape], *, spec_tokens: int, arch: tuple[int, int] | None, score_mod: dict
) -> list[tuple[str, object, None]]:
    "``(label, build, None)`` per module, as ``precompile._run_entries`` takes them."
    out: list[tuple[str, object, None]] = []
    for shape in shapes:
        for c in decode_compile_args(shape, arch=arch, score_mod=score_mod):
            label = (
                f"  bypass split-K g{c.gqa_ratio} v{c.vec_size} d{shape.head_dim} "
                f"tt{c.tile_tokens} mb{c.min_blocks_per_sm} hpw{c.hpw}"
            )
            build = partial(_get_unified_splitk_module, *c.positional(), **c.as_get_module_kwargs())
            out.append((label, build, None))
        for c in verify_compile_args(shape, spec_tokens=spec_tokens, score_mod=score_mod):
            label = (
                f"  bypass verify g{c.gqa_ratio} v{c.vec_size} d{shape.head_dim} "
                f"m{c.block_m} tt{c.tile_tokens} rng{c.range_policy}"
            )
            build = partial(
                _get_unified_splitk_mtp_module, *c.positional(), **c.as_get_module_kwargs()
            )
            out.append((label, build, None))
    return out
