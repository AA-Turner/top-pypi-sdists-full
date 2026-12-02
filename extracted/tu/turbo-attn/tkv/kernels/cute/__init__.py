# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Re-exports CuTeDSL attention primitives used by the kernels."

from __future__ import annotations

# ── quack.layout_utils (separate pip dep, not part of the substrate) ─────
from quack import layout_utils

# ── top-level submodules ─────────────────────────────────────────────────
# ``utils`` (fa_utils: predicate_k, make_tiled_copy_A/B, compute_*_mods, ...).
# ``ampere_helpers`` — SM80 gemm helpers (gemm / gemm_rs / get_smem_layout_atom).
from tkv.kernels.cute._fa import ampere_helpers, utils
from tkv.kernels.cute._fa.block_info import BlockInfo

# ── block_sparsity ───────────────────────────────────────────────────────
from tkv.kernels.cute._fa.block_sparsity import BlockSparseTensors

# ── cute_dsl_utils ───────────────────────────────────────────────────────
from tkv.kernels.cute._fa.cute_dsl_utils import assume_tensor_aligned, to_cute_tensor

# ── mask / softmax / seqlen_info / block_info / named_barrier ─────────────
from tkv.kernels.cute._fa.mask import AttentionMask
from tkv.kernels.cute._fa.named_barrier import NamedBarrierFwd

# ── pack_gqa ─────────────────────────────────────────────────────────────
from tkv.kernels.cute._fa.pack_gqa import PackGQA, pack_gqa_layout
from tkv.kernels.cute._fa.seqlen_info import SeqlenInfoQK
from tkv.kernels.cute._fa.softmax import Softmax

# ── tile_scheduler ───────────────────────────────────────────────────────
from tkv.kernels.cute._fa.tile_scheduler import (
    SingleTileScheduler,
    SingleTileVarlenScheduler,
    TileSchedulerArguments,
)

# ── persistent CuTeDSL compile cache ─────────────────────────────────────
# Armed on import of this seam because it is the import gateway for every
# CuTeDSL consumer in the repo (the prefill dispatch and standalone
# benches all import through it), so every ``cute.compile`` — under any
# host engine — runs with the boot-persistent, content-addressed compile
# cache engaged.  The call is at the BOTTOM of this module (imports stay
# at top per E402); arming is required before the first ``cute.compile``,
# not before ``cutlass`` import — the DSL re-reads ``CUTE_DSL_CACHE_DIR``
# on every cache access.
from tkv.kernels.cute_dsl_cache import arm_cutedsl_compile_cache

__all__ = [
    # mask / softmax / seqlen_info / block_info / named_barrier
    "AttentionMask",
    "BlockInfo",
    "NamedBarrierFwd",
    "SeqlenInfoQK",
    "Softmax",
    # block_sparsity
    "BlockSparseTensors",
    # cute_dsl_utils
    "assume_tensor_aligned",
    "to_cute_tensor",
    # pack_gqa
    "PackGQA",
    "pack_gqa_layout",
    # tile_scheduler
    "SingleTileScheduler",
    "SingleTileVarlenScheduler",
    "TileSchedulerArguments",
    # submodules
    "utils",
    "ampere_helpers",
    # quack
    "layout_utils",
]

# Arm the persistent CuTeDSL compile cache for every consumer of this
# seam (see the import-block comment above).
arm_cutedsl_compile_cache()
