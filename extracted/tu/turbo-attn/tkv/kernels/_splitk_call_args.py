# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Canonical argument definitions for split-K decode kernels."

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from tkv.rel_bias import RelBias

if TYPE_CHECKING:
    from tkv.kernels.loaders import BypassDecodeLoader, TkvDecodeLoader


# ────────────────────────────────────────────────────────────────────
# Single-token (BLOCK_M=1) unified split-K — compile-time variant args.
# ────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class UnifiedSplitKCompileArgs:
    "Compile-time variant arguments for a unified split-K shape."

    gqa_ratio: int
    vec_size: int
    k_bit_width: int
    v_bit_width: int
    range_policy: int
    emit_aging_scores: bool = False
    emit_lse: bool = False
    fuse_q_rot: bool = False
    fuse_oscar_q: bool = False
    fuse_oscar_out: bool = False
    tile_tokens: int = 4  # == turbo_attn_decode.DEFAULT_TILE_TOKENS
    min_blocks_per_sm: int | None = None
    # Per-request batch size, threaded into the batch-aware D>=256
    # min_blocks_per_sm default when min_blocks_per_sm is None. ``None``
    # leaves that resolution context-blind —
    # correct for callers with no per-request batch in scope (artifact
    # naming, the compile-time spill probe) and for any caller that
    # already resolves min_blocks_per_sm to a concrete int itself (e.g.
    # the bypass loader branch), where this value is inert either way.
    batch: int | None = None
    smem_half: int = 0
    reduce_nchunk: int = 1
    prefetch: int = 0
    use_nsmem: bool | None = None
    # Per-side group-2 VQ decode variant (VQ_MODE_K / VQ_MODE_V defines).
    # False everywhere except a caller that resolved
    # TkvDecodeLoader.vq_mode_k / .vq_mode_v == True. Asymmetric configs set
    # exactly one (K=vq2, V=lloyd).
    vq_mode_k: bool = False
    vq_mode_v: bool = False
    # Exact model width. ``None`` means the physical ``vec_size * 32``
    # width; raw bypass tail variants and exact codec heads
    # (``tkv.core.EXACT_HEAD_DIMS``) set it.
    logical_head_dim: int | None = None
    loader_kind: str = "codec"
    # The compiled I/O element type: fp16 rather than bf16 for Q, O and the
    # raw K/V slab. Bypass only — the codec reconstructs through fp32
    # centroids, so it has no element axis to move.
    io_fp16: bool = False
    # The s8-ring build (TQ_RING): only a loader that carries ring tensors.
    ring: int = 0
    # Head-packed phase 1 (TQ_HEADPACK). None resolves from
    # TKV_DECODE_HEADPACK for an eligible build.
    headpack: bool | None = None
    # Query heads per warp (TQ_DECODE_HPW), an autotuned axis. None
    # resolves to one head per warp unless TKV_DECODE_HPW pins it.
    hpw: int | None = None
    # Whether the call's cache copies in 16-byte chunks
    # (turbo_attn_decode.mma_cache_layout_ok); False takes the SIMT body.
    mma_layout_ok: bool = True
    # Attention logit soft-cap (0 = none) and whether the build takes ALiBi
    # slopes: build parameters, named in the kwargs only when set so a plain
    # build's call is the call it always was.
    softcap: float = 0.0
    alibi: bool = False
    relbias: int = 0  # 0 none, 1 factors and a table, 2 per-distance logits
    # The sliding-window direct walk's build (tkv.kernels._swa_direct_gate); named in the
    # kwargs only when set, as the score modifiers are.
    swa_direct: bool = False

    def score_mod_kwargs(self) -> dict:
        """The soft-cap / ALiBi kwargs of the module accessors, empty for a plain build."""
        return {
            **({"softcap": float(self.softcap)} if self.softcap else {}),
            **({"alibi": True} if self.alibi else {}),
            **({"relbias": int(self.relbias)} if self.relbias else {}),
            **({"swa_direct": True} if self.swa_direct else {}),
        }

    def positional(self) -> tuple[int, int, int, int]:
        "Return the positional arguments for module accessors."
        return (self.gqa_ratio, self.vec_size, self.k_bit_width, self.v_bit_width)

    def as_get_module_kwargs(self) -> dict:
        """Keyword-only part for ``_get_unified_splitk_module`` (shape-aware
        default resolution) -- pair with :meth:`positional` for the call."""
        return {
            "range_policy": self.range_policy,
            "emit_aging_scores": self.emit_aging_scores,
            "emit_lse": self.emit_lse,
            "fuse_q_rot": self.fuse_q_rot,
            "fuse_oscar_q": self.fuse_oscar_q,
            "fuse_oscar_out": self.fuse_oscar_out,
            "tile_tokens": int(self.tile_tokens),
            "min_blocks_per_sm": self.min_blocks_per_sm,
            "batch": self.batch,
            "smem_half": int(self.smem_half),
            "reduce_nchunk": int(self.reduce_nchunk),
            "prefetch": int(self.prefetch),
            "use_nsmem": self.use_nsmem,
            "vq_mode_k": bool(self.vq_mode_k),
            "vq_mode_v": bool(self.vq_mode_v),
            "logical_head_dim": self.logical_head_dim,
            "loader_kind": self.loader_kind,
            "io_fp16": bool(self.io_fp16),
            "ring": int(self.ring),
            "headpack": self.headpack,
            "hpw": self.hpw,
            "mma_layout_ok": bool(self.mma_layout_ok),
            **self.score_mod_kwargs(),
        }

    def as_compile_kwargs(self) -> dict:
        "Return compile kwargs, requiring resolved min_blocks_per_sm."
        if self.min_blocks_per_sm is None:
            raise ValueError(
                "UnifiedSplitKCompileArgs.as_compile_kwargs() needs a resolved "
                "min_blocks_per_sm int -- _compile_unified_splitk has no "
                "shape-conditional default (that resolution lives in "
                "_get_unified_splitk_module). Resolve it first, e.g. via "
                "default_decode_min_blocks_per_sm(vec_size)."
            )
        return {
            "range_policy": self.range_policy,
            "emit_aging_scores": self.emit_aging_scores,
            "emit_lse": self.emit_lse,
            "fuse_q_rot": self.fuse_q_rot,
            "fuse_oscar_q": self.fuse_oscar_q,
            "fuse_oscar_out": self.fuse_oscar_out,
            "decode_min_blocks_per_sm": int(self.min_blocks_per_sm),
            "tile_tokens": int(self.tile_tokens),
            "smem_half": int(self.smem_half),
            "reduce_nchunk": int(self.reduce_nchunk),
            "prefetch": int(self.prefetch),
            "use_nsmem": self.use_nsmem,
            "vq_mode_k": bool(self.vq_mode_k),
            "vq_mode_v": bool(self.vq_mode_v),
            "logical_head_dim": self.logical_head_dim,
            "loader_kind": self.loader_kind,
            "io_fp16": bool(self.io_fp16),
            "ring": int(self.ring),
            "headpack": self.headpack,
            "hpw": self.hpw,
            "mma_layout_ok": bool(self.mma_layout_ok),
            **self.score_mod_kwargs(),
        }


# ────────────────────────────────────────────────────────────────────
# Single-token (BLOCK_M=1) unified split-K — kernel-launch positional args.
# ────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class UnifiedSplitKCodecLaunchArgs:
    "Positional arguments for the unified split-K codec kernel."

    loader: TkvDecodeLoader
    num_splits: int
    out: torch.Tensor | None
    sliding_window: int
    aging_scores_out: torch.Tensor | None
    aging_window_start: int
    w_track: int
    lse_out: torch.Tensor | None
    sink_t: torch.Tensor | None
    prescale_t: torch.Tensor | None
    vec_dequant: int
    oscar_q_t: torch.Tensor | None = None
    oscar_out_t: torch.Tensor | None = None
    reduce_groups: int = 1
    # q already carries the OSCAR Q rotation (the pre-transform launch).
    q_prerotated: bool = False
    # Length-balanced work list (tkv.runtime.decode_plan) for num_splits;
    # None runs num_splits CTAs per sequence.
    plan: torch.Tensor | None = None
    # Per-query-head ALiBi slopes: the last argument of an ALiBi build's
    # entry, absent from every other build's.
    alibi_t: torch.Tensor | None = None
    # The relative bias' factors and table (tkv.rel_bias.RelBias, prepared): the last
    # two arguments of a relative-bias build's entry, absent from every other build's.
    rb_t: RelBias | None = None
    # The reduce epilogue's operands (tkv.kernels.reduce_epilogue): the entry's last two arguments on a
    # relative-bias build; None folds nothing.
    rot: torch.Tensor | None = None
    gate: torch.Tensor | None = None

    def call_args(self, q: torch.Tensor) -> tuple:
        ld = self.loader
        return (
            q,
            ld.kv_cache,  # composite-spec aware: kernel reads stride(0)/stride(1) directly
            ld.k_centroids,
            ld.v_centroids,
            ld.paged_kv_indices,
            ld.paged_kv_indptr,
            ld.paged_kv_last_page_len,
            ld.num_kv_heads,
            ld.page_size,
            ld.k_packed_off,
            ld.k_norm_off,
            ld.v_packed_off,
            ld.v_norm_off,
            ld.k_packed_dim,
            ld.v_packed_dim,
            self.num_splits,
            self.out,
            int(self.sliding_window),
            self.aging_scores_out,
            int(self.aging_window_start),
            int(self.w_track),
            self.lse_out,
            self.sink_t,
            self.prescale_t,
            self.oscar_q_t,
            self.oscar_out_t,
            int(self.vec_dequant),
            int(self.reduce_groups),
            ld.ring_q,
            ld.ring_s,
            ld.ring_tag,
            int(ld.ring_w),
            int(ld.ring_entries),
            bool(self.q_prerotated),
            int(ld.norm_stride),
            self.plan,
            *(() if self.alibi_t is None else (self.alibi_t,)),
            *(
                ()
                if self.rb_t is None
                else (self.rb_t.factors, self.rb_t.table, self.rot, self.gate)
            ),
        )


@dataclass(frozen=True)
class UnifiedSplitKBypassLaunchArgs:
    "Positional arguments for the unified split-K bypass kernel."

    loader: BypassDecodeLoader
    num_splits: int
    out: torch.Tensor | None
    sliding_window: int
    lse_out: torch.Tensor | None
    sink_t: torch.Tensor | None
    prescale_t: torch.Tensor | None
    reduce_groups: int = 1
    # Length-balanced work list (tkv.runtime.decode_plan) for num_splits;
    # None runs num_splits CTAs per sequence.
    plan: torch.Tensor | None = None
    alibi_t: torch.Tensor | None = None
    # The relative bias' factors and table (tkv.rel_bias.RelBias, prepared): the last
    # two arguments of a relative-bias build's entry, absent from every other build's.
    rb_t: RelBias | None = None
    # The reduce epilogue's operands (tkv.kernels.reduce_epilogue): the entry's last two arguments on a
    # relative-bias build; None folds nothing.
    rot: torch.Tensor | None = None
    gate: torch.Tensor | None = None

    def call_args(self, q: torch.Tensor) -> tuple:
        ld = self.loader
        return (
            q,
            ld.kv_cache,  # composite-spec aware: kernel reads stride(0)/stride(1) directly
            ld.paged_kv_indices,
            ld.paged_kv_indptr,
            ld.paged_kv_last_page_len,
            ld.num_kv_heads,
            ld.page_size,
            ld.k_off,
            ld.v_off,
            self.num_splits,
            self.out,
            int(self.sliding_window),
            self.lse_out,
            self.sink_t,
            self.prescale_t,
            int(self.reduce_groups),
            self.plan,
            float(getattr(ld, "q_scale", 1.0)),
            *(() if self.alibi_t is None else (self.alibi_t,)),
            *(
                ()
                if self.rb_t is None
                else (self.rb_t.factors, self.rb_t.table, self.rot, self.gate)
            ),
        )


# ────────────────────────────────────────────────────────────────────
# MTP (BLOCK_M=2..12) unified split-K — compile-time variant args.
# ────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class MtpUnifiedSplitKCompileArgs:
    "Compile-time variant arguments for an MTP split-K shape."

    gqa_ratio: int
    vec_size: int
    k_bit_width: int
    v_bit_width: int
    block_m: int
    range_policy: int
    tile_tokens: int | None = None
    emit_aging_scores: bool = False
    emit_lse: bool = False
    fuse_q_rot: bool = False
    fuse_oscar_q: bool = False
    fuse_oscar_out: bool = False
    reduce_nwarps: int = 1
    # Verify rows per CTA; None == the whole block_m-row block in one CTA.
    row_tile: int | None = None
    # Per-side group-2 VQ decode variant (VQ_MODE_K / VQ_MODE_V defines) —
    # the MTP counterpart of the same two fields on
    # :class:`UnifiedSplitKCompileArgs`. MTP compiles the SAME .cu source
    # as single-token decode and pulls in the same VQ-generic dequant arms,
    # so the axis is one pair of defines, not a second implementation.
    # False everywhere except a caller that resolved
    # TkvDecodeLoader.vq_mode_k / .vq_mode_v == True; the bypass branch has
    # no codec and leaves both False.
    vq_mode_k: bool = False
    vq_mode_v: bool = False
    logical_head_dim: int | None = None
    loader_kind: str = "codec"
    # The compiled I/O element type: fp16 rather than bf16 for Q, O and the
    # raw K/V slab. Bypass only — the codec reconstructs through fp32
    # centroids, so it has no element axis to move.
    io_fp16: bool = False
    # The s8-ring build (TQ_RING): only a loader that carries ring tensors.
    ring: int = 0
    # Whether the call's cache copies in 16-byte chunks
    # (turbo_attn_decode.mma_cache_layout_ok); False takes the SIMT body.
    mma_layout_ok: bool = True
    # Attention logit soft-cap (0 = none) and whether the build takes ALiBi
    # slopes: build parameters, named in the kwargs only when set so a plain
    # build's call is the call it always was.
    softcap: float = 0.0
    alibi: bool = False
    relbias: int = 0  # 0 none, 1 factors and a table, 2 per-distance logits
    # The launch card's stream-K choice (turbo_attn_decode.verify_streamk_on);
    # None lets the build ask the current device.
    streamk: bool | None = None
    # Its arithmetic (turbo_attn_decode.verify_block_int8); None: not a stream-K launch.
    streamk_int8: bool | None = None

    def score_mod_kwargs(self) -> dict:
        """The soft-cap / ALiBi kwargs of the module accessors, empty for a plain build."""
        return {
            **({"softcap": float(self.softcap)} if self.softcap else {}),
            **({"alibi": True} if self.alibi else {}),
            **({"relbias": int(self.relbias)} if self.relbias else {}),
        }

    def positional(self) -> tuple[int, int, int, int]:
        "Return positional arguments for MTP module accessors."
        return (self.gqa_ratio, self.vec_size, self.k_bit_width, self.v_bit_width)

    def as_get_module_kwargs(self) -> dict:
        """Keyword-only part for ``_get_unified_splitk_mtp_module`` /
        ``_compile_unified_splitk_mtp`` (both take the same keyword set).
        Pair with :meth:`positional` for the call."""
        return {
            "block_m": self.block_m,
            "tile_tokens": self.tile_tokens,
            "range_policy": self.range_policy,
            "emit_aging_scores": self.emit_aging_scores,
            "emit_lse": self.emit_lse,
            "fuse_q_rot": self.fuse_q_rot,
            "fuse_oscar_q": self.fuse_oscar_q,
            "fuse_oscar_out": self.fuse_oscar_out,
            "reduce_nwarps": int(self.reduce_nwarps),
            "row_tile": self.row_tile,
            "vq_mode_k": bool(self.vq_mode_k),
            "vq_mode_v": bool(self.vq_mode_v),
            "logical_head_dim": self.logical_head_dim,
            "loader_kind": self.loader_kind,
            "io_fp16": bool(self.io_fp16),
            "ring": int(self.ring),
            "mma_layout_ok": bool(self.mma_layout_ok),
            **self.score_mod_kwargs(),
            **({} if self.streamk is None else {"streamk": bool(self.streamk)}),
            **({} if self.streamk_int8 is None else {"streamk_int8": bool(self.streamk_int8)}),
        }


# ────────────────────────────────────────────────────────────────────
# MTP (BLOCK_M=2..12) unified split-K — kernel-launch positional args.
# ────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class MtpUnifiedSplitKCodecLaunchArgs:
    "Positional arguments for the MTP split-K codec kernel."

    loader: TkvDecodeLoader
    num_splits: int
    out: torch.Tensor | None
    sliding_window: int
    aging_scores_out: torch.Tensor | None
    aging_window_start: int
    w_track: int
    lse_out: torch.Tensor | None
    sink_t: torch.Tensor | None
    prescale_t: torch.Tensor | None
    vec_dequant: int
    oscar_q_t: torch.Tensor | None = None
    oscar_out_t: torch.Tensor | None = None
    reduce_nwarps: int = 1
    page_token_mask: torch.Tensor | None = None
    alibi_t: torch.Tensor | None = None
    # The relative bias' factors and table (tkv.rel_bias.RelBias, prepared): the last
    # two arguments of a relative-bias build's entry, absent from every other build's.
    rb_t: RelBias | None = None
    # The reduce epilogue's operands (tkv.kernels.reduce_epilogue): the entry's last two arguments on a
    # relative-bias build; None folds nothing.
    rot: torch.Tensor | None = None
    gate: torch.Tensor | None = None

    def call_args(self, q: torch.Tensor) -> tuple:
        ld = self.loader
        return (
            q,
            ld.kv_cache,  # composite-spec aware: kernel reads stride(0)/stride(1) directly
            ld.k_centroids,
            ld.v_centroids,
            ld.paged_kv_indices,
            ld.paged_kv_indptr,
            ld.paged_kv_last_page_len,
            ld.num_kv_heads,
            ld.page_size,
            ld.k_packed_off,
            ld.k_norm_off,
            ld.v_packed_off,
            ld.v_norm_off,
            ld.k_packed_dim,
            ld.v_packed_dim,
            self.num_splits,
            self.out,
            int(self.sliding_window),
            self.aging_scores_out,
            int(self.aging_window_start),
            int(self.w_track),
            self.lse_out,
            self.sink_t,
            self.prescale_t,
            self.oscar_q_t,
            self.oscar_out_t,
            int(self.vec_dequant),
            ld.ring_q,
            ld.ring_s,
            ld.ring_tag,
            int(ld.ring_w),
            int(ld.ring_entries),
            int(ld.norm_stride),
            int(self.reduce_nwarps),
            self.page_token_mask,
            *(() if self.alibi_t is None else (self.alibi_t,)),
            *(
                ()
                if self.rb_t is None
                else (self.rb_t.factors, self.rb_t.table, self.rot, self.gate)
            ),
        )


@dataclass(frozen=True)
class MtpUnifiedSplitKBypassLaunchArgs:
    """Positional argument tuple for ``mod.tq_decode_splitk_mtp_bypass(...)``."""

    loader: BypassDecodeLoader
    num_splits: int
    out: torch.Tensor | None
    sliding_window: int
    lse_out: torch.Tensor | None
    sink_t: torch.Tensor | None
    prescale_t: torch.Tensor | None
    reduce_nwarps: int = 1
    alibi_t: torch.Tensor | None = None
    # The relative bias' factors and table (tkv.rel_bias.RelBias, prepared): the last
    # two arguments of a relative-bias build's entry, absent from every other build's.
    rb_t: RelBias | None = None
    # The reduce epilogue's operands (tkv.kernels.reduce_epilogue): the entry's last two arguments on a
    # relative-bias build; None folds nothing.
    rot: torch.Tensor | None = None
    gate: torch.Tensor | None = None

    def call_args(self, q: torch.Tensor) -> tuple:
        ld = self.loader
        return (
            q,
            ld.kv_cache,  # composite-spec aware: kernel reads stride(0)/stride(1) directly
            ld.paged_kv_indices,
            ld.paged_kv_indptr,
            ld.paged_kv_last_page_len,
            ld.num_kv_heads,
            ld.page_size,
            ld.k_off,
            ld.v_off,
            self.num_splits,
            self.out,
            int(self.sliding_window),
            self.lse_out,
            self.sink_t,
            self.prescale_t,
            float(getattr(ld, "q_scale", 1.0)),
            int(self.reduce_nwarps),
            *(() if self.alibi_t is None else (self.alibi_t,)),
            *(
                ()
                if self.rb_t is None
                else (self.rb_t.factors, self.rb_t.table, self.rot, self.gate)
            ),
        )
