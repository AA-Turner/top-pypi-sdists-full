# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Shared base and launch setup for TQ attention."
# INVARIANT: do NOT add `from __future__ import annotations` — string-
# typing breaks CuTeDSL's @cute.struct metaclass field validation.

import math
from types import SimpleNamespace

import cutlass
import cutlass.cute as cute
from cutlass import Float32, Int32, const_expr
from cutlass.cutlass_dsl import BaseDSL

from tkv.kernels.cuda.prefill.turbo_attn_cute_load_codec import _TkvLoadMixin
from tkv.kernels.cute import (
    SingleTileScheduler,
    SingleTileVarlenScheduler,
    TileSchedulerArguments,
    assume_tensor_aligned,
    pack_gqa_layout,
)
from tkv.kernels.cute import utils as fa_utils

# Rate oracle for the archived prefill-cost bench (``--oracle``), a
# trace-time constant the bench sets on this module before compiling;
# "" in every other process. "nofillk" / "nofillv" / "nofill": the codec
# producer skips the K / V / both smem fills (stale tiles stay finite);
# "nocompute": the warp-specialised consumer keeps only the ring
# barriers. Each isolates one side of the producer/consumer schedule.
_ORACLE = ""

# BSD-3-Clause attribution. Three pieces of this file derive from
# Dao-AILab/flash-attention's CuTeDSL code: ``__init__``'s attention-shape
# parameter plumbing, ``_check_type`` and ``advance_pipeline``. Nothing
# else does — in particular no mainloop or epilogue is derived; those are
# original in ``turbo_attn_cute.py``.
#   Copyright (c) 2025, Jay Shah, Ganesh Bikshandi, Ying Zhang,
#   Vijay Thakkar, Pradeep Ramani, Tri Dao.
# Full license text: ``tkv/kernels/cute/_fa/LICENSE``.


class _TurboAttnCuteBase(_TkvLoadMixin):
    """Shared TQ-attention base — ``TurboAttnCute``'s base class."""

    def __init__(
        self,
        dtype: type[cutlass.Numeric],
        head_dim: int,
        head_dim_v: int | None = None,
        qhead_per_kvhead: int = 1,
        is_causal: bool = False,
        is_local: bool = False,
        pack_gqa: bool = True,
        tile_m: int = 128,
        tile_n: int = 128,
        num_stages: int = 1,
        num_threads: int = 128,
        mask_mod=None,
        tree_mask: bool = False,
        q_subtile_factor: int | None = None,
        *,
        bit_width: int = 4,
        k_bit_width: int = None,
        v_bit_width: int = None,
        is_paged: bool = False,
        paged_block_size: int = 32,
        # Tile-scheduler features (vendored cute-DSL
        # TileSchedulerArguments constexpr fields). Reorder tile
        # execution only — math unchanged.
        #   lpt: longest-processing-time scheduling.
        #   element_size: bytes-per-K/V-element used to compute
        #     kv_block_size for the L2-bucket selection in
        #     SingleTileVarlenScheduler. The vendored default (=2,
        #     bf16) over-counts tkv's packed KV, which carries 2-8 bits
        #     per element, biasing toward too-small nheads_in_l2.
        lpt: bool = False,
        element_size: int = 2,
        # Per-side group-2 VQ codec variant (bw==4 only). False everywhere
        # except a caller whose loader resolved TkvLoader.vq_mode_k /
        # .vq_mode_v == True. load_K reads vq_mode_k, load_V reads vq_mode_v
        # (see turbo_attn_cute_load_codec / turbo_attn_cute_load_hybrid) so K and V dequant pick the VQ
        # table vs the scalar Lloyd table independently. ``vq_mode`` is the
        # derived family switch.
        vq_mode_k: bool = False,
        vq_mode_v: bool = False,
        # Split-KV fan-out. 1 (default) = one CTA per (m_block, kv_head,
        # seq) walks the whole KV range and writes the final O.
        # >1 = each CTA walks 1/num_splits of the KV blocks
        # and writes an fp32 PARTIAL (O, LSE) pair that a separate
        # combine pass merges. The split count is a compile-time
        # constexpr: it selects the epilogue (final vs partial) and is
        # folded into the kernel cache key by the dispatcher.
        num_splits: int = 1,
        # Attention logit soft-cap (``cap * tanh(s / cap)``, 0 = off) and
        # per-head ALiBi bias. Both are constexprs: they pick the score
        # transform compiled into the softmax and ride in the dispatcher's
        # cache key only when set, so a model with neither compiles the
        # kernel it always did. The slopes arrive as the last aux tensor.
        softcap: float = 0.0,
        alibi: bool = False,
        # Additive low-rank relative bias (tkv.rel_bias.RelBias): ``rel_bias`` selects
        # the bias in the score transform, ``rel_bias_extent`` is its window E (both
        # constexprs, in the dispatcher's cache key only when set). The factors and the
        # table arrive as the last two aux tensors, after the ancestor mask and the
        # ALiBi slopes. ``token_sink`` makes ``learnable_sink`` a per-token [T, Hq]
        # tensor rather than the per-head [Hq] vector.
        rel_bias: bool = False,
        rel_bias_extent: int = 0,
        token_sink: bool = False,
    ):
        self.dtype = dtype
        # head_dim is padded up to a multiple of 16 (the smem / MMA
        # k-block granularity). check_hdim_oob / check_hdim_v_oob gate the
        # ``pred=`` of every K/V/O copy: without them a head_dim that is
        # not a multiple of 16 reads past its own tail.
        hdim_multiple_of = 16
        self.tile_hdim = int(math.ceil(head_dim / hdim_multiple_of) * hdim_multiple_of)
        head_dim_v = head_dim_v if head_dim_v is not None else head_dim
        self.tile_hdimv = int(math.ceil(head_dim_v / hdim_multiple_of) * hdim_multiple_of)
        self.check_hdim_oob = head_dim != self.tile_hdim
        self.check_hdim_v_oob = head_dim_v != self.tile_hdimv
        self.qhead_per_kvhead = qhead_per_kvhead
        self.is_causal = is_causal
        self.is_local = is_local
        self.pack_gqa = pack_gqa
        self.tile_m = tile_m
        self.tile_n = tile_n
        self.num_threads = num_threads
        self.num_stages = num_stages
        self.q_subtile_factor = q_subtile_factor
        self.softcap = float(softcap)
        self.alibi = bool(alibi)
        self.rel_bias = bool(rel_bias)
        self.rel_bias_extent = int(rel_bias_extent)
        self.token_sink = bool(token_sink)
        # A marker, not a callable: its presence moves the softmax scale
        # out of the folded exp2 constant (compute_softmax_scale_log2).
        self.score_mod = True if (self.softcap != 0.0 or self.alibi or self.rel_bias) else None
        self.mask_mod = mask_mod
        # Ancestors-only masking over the trailing ``seqlen_q`` keys, for a
        # speculative-decode TREE: siblings are alternatives for one slot and
        # must not see each other. Composes with (does not replace) causal —
        # it only removes further entries, so the causal n-block clamp still
        # bounds the scan. The relation arrives as an aux tensor.
        self.tree_mask = bool(tree_mask)
        self.arch = BaseDSL._get_dsl().get_arch_enum()
        self.k_bit_width = k_bit_width if k_bit_width is not None else bit_width
        self.v_bit_width = v_bit_width if v_bit_width is not None else bit_width
        self.vq_mode_k = bool(vq_mode_k)
        self.vq_mode_v = bool(vq_mode_v)
        self.vq_mode = self.vq_mode_k or self.vq_mode_v
        # The CuTeDSL loader (tkv/kernels/loaders/tkv.py::tkv_fill)
        # supports the full TKV codec range. Byte-aligned widths
        # (2/4/8) take dedicated fast paths; bitstream widths (3/5/6/7)
        # take the per-element funnel-shift path. constexpr-DCE per bw
        # keeps one PTX body per (k_bw, v_bw) cell.
        assert 2 <= self.k_bit_width <= 8, (
            f"k_bit_width must be in [2, 8] (TKV codec range), got {self.k_bit_width}"
        )
        assert 2 <= self.v_bit_width <= 8, (
            f"v_bit_width must be in [2, 8] (TKV codec range), got {self.v_bit_width}"
        )
        self.bit_width = bit_width
        self.k_n_centroids = 1 << self.k_bit_width
        self.v_n_centroids = 1 << self.v_bit_width
        self.n_centroids = max(self.k_n_centroids, self.v_n_centroids)
        # Paged TQ indexing. When True, _tq_load reads from the raw
        # paged cache via on-the-fly page_table lookup, eliminating the
        # Python-side index_select + contiguous reshape on the hot path.
        self.is_paged = is_paged
        self.paged_block_size = paged_block_size
        self.lpt = bool(lpt)
        self.element_size = int(element_size)
        # Producer/consumer warp specialization. Defined here so
        # _prepare_launch can key the num_*_threads attributes on it.
        self.warp_spec = False
        self.num_splits = int(num_splits)
        assert self.num_splits >= 1, f"num_splits must be >= 1, got {num_splits}"
        # ``split_kv`` is the constexpr the kernel body and the epilogue
        # branch on. Keep it derived, never set independently, so the
        # epilogue choice can never disagree with the launch geometry.
        self.split_kv = self.num_splits > 1

    def _check_type(
        self,
        mQ_type,
        mK_type,
        mV_type,
        mO_type,
        mLSE_type,
        mCuSeqlensQ_type,
        mCuSeqlensK_type,
        mSeqUsedQ_type,
        mSeqUsedK_type,
    ):
        """Dtype contract for the kernel's tensor arguments."""
        if const_expr(not (mQ_type == mK_type == mV_type == mO_type)):
            raise TypeError("All tensors must have the same data type")
        if const_expr(mQ_type not in [cutlass.Float16, cutlass.BFloat16]):
            raise TypeError("Only Float16 or BFloat16 is supported")
        if const_expr(mLSE_type not in [None, Float32]):
            raise TypeError("LSE tensor must be Float32")
        if const_expr(mCuSeqlensQ_type not in [None, Int32]):
            raise TypeError("cu_seqlens_q tensor must be Int32")
        if const_expr(mCuSeqlensK_type not in [None, Int32]):
            raise TypeError("cu_seqlens_k tensor must be Int32")
        if const_expr(mSeqUsedQ_type not in [None, Int32]):
            raise TypeError("seqused_q tensor must be Int32")
        if const_expr(mSeqUsedK_type not in [None, Int32]):
            raise TypeError("seqused_k tensor must be Int32")

    @cute.jit
    def advance_pipeline(self, pipeline_index):
        return pipeline_index + 1 if pipeline_index < self.num_stages - 1 else 0

    def _varlen_total_q(self, total_q_unpadded):
        "Returns the scheduler's varlen query-row count, accounting for packed GQA."
        assert total_q_unpadded is not None, (
            "varlen prefill (mCuSeqlensQ given) requires total_q_unpadded — "
            "mQ's row count is tile_m-padded and would oversize the grid"
        )
        qhead_per_kvhead_packgqa = self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1
        return qhead_per_kvhead_packgqa * total_q_unpadded

    def _prepare_launch(
        self,
        mQ: cute.Tensor,
        mK: cute.Tensor,
        mV: cute.Tensor,
        mO: cute.Tensor,
        mLSE: cute.Tensor | None,
        softmax_scale: Float32,
        mCuSeqlensQ: cute.Tensor | None,
        mCuSeqlensK: cute.Tensor | None,
        mSeqUsedQ: cute.Tensor | None,
        mSeqUsedK: cute.Tensor | None,
        total_q_unpadded,
        aux_tensors,
    ):
        "Prepares shared attention arguments for the kernel launch."
        self._check_type(
            *(
                t.element_type if t is not None else None
                for t in (mQ, mK, mV, mO, mLSE, mCuSeqlensQ, mCuSeqlensK, mSeqUsedQ, mSeqUsedK)
            )
        )
        tiled_mma_qk, tiled_mma_pv = self._get_tiled_mma()
        self.num_mma_threads = tiled_mma_pv.size
        if self.warp_spec:
            # Producer/consumer split: K/V/Q G2S copies are partitioned
            # over the producer warp group (num_threads -
            # num_mma_threads = 128); the epilogue runs on the consumer
            # group only.
            self.num_producer_threads = self.num_threads - self.num_mma_threads
            self.num_Q_load_threads = self.num_producer_threads
            self.num_epilogue_threads = self.num_mma_threads
        else:
            # Uniform CTA: every thread fills and loads Q. Under dual O
            # groups (``TurboAttnCute.dual_o``) each group runs its own
            # epilogue over its own MMA tiling.
            self.num_producer_threads = self.num_threads
            self.num_Q_load_threads = self.num_threads
            self.num_epilogue_threads = self.num_mma_threads
        self._setup_attributes()
        SharedStorage = self._get_shared_storage_cls()
        mQ, mK, mV, mO = (assume_tensor_aligned(t) for t in (mQ, mK, mV, mO))
        QO_layout_transpose = [1, 3, 2, 0] if const_expr(mCuSeqlensQ is None) else [0, 2, 1]
        KV_layout_transpose = [1, 3, 2, 0] if const_expr(mCuSeqlensK is None) else [0, 2, 1]
        mQ, mO = (
            cute.make_tensor(t.iterator, cute.select(t.layout, mode=QO_layout_transpose))
            for t in (mQ, mO)
        )
        mK, mV = (
            cute.make_tensor(t.iterator, cute.select(t.layout, mode=KV_layout_transpose))
            for t in (mK, mV)
        )
        if const_expr(mLSE is not None):
            LSE_layout_transpose = [2, 1, 0] if const_expr(mCuSeqlensQ is None) else [1, 0]
            mLSE = cute.make_tensor(
                mLSE.iterator, cute.select(mLSE.layout, mode=LSE_layout_transpose)
            )
        if const_expr(self.pack_gqa):
            nheads_kv = mK.shape[2]
            mQ = pack_gqa_layout(mQ, self.qhead_per_kvhead, nheads_kv, head_idx=2)
            mO = pack_gqa_layout(mO, self.qhead_per_kvhead, nheads_kv, head_idx=2)
            if const_expr(mLSE is not None):
                mLSE = pack_gqa_layout(mLSE, self.qhead_per_kvhead, nheads_kv, head_idx=1)
        if const_expr(mCuSeqlensQ is not None or mSeqUsedQ is not None):
            TileScheduler = SingleTileVarlenScheduler
        else:
            TileScheduler = SingleTileScheduler
        num_batch = mCuSeqlensQ.shape[0] - 1 if const_expr(mCuSeqlensQ is not None) else mQ.shape[3]
        tile_sched_args = TileSchedulerArguments(
            # cute.size() first: under pack_gqa mQ.shape[0] is the nested
            # (qhead_per_kvhead, S_q) tuple and CuTe's tuple ceil_div only
            # matches ceil(size/tile_m) when tile_m % ratio == 0 — for
            # non-divisible ratios (GQA-7) it would under-count blocks.
            num_block=cute.ceil_div(cute.size(mQ.shape[0]), self.tile_m),
            num_head=cute.size(mQ.shape[2]),
            num_batch=num_batch,
            num_splits=self.num_splits,
            seqlen_k=0,
            headdim=mQ.shape[1],
            headdim_v=mV.shape[1],
            total_q=self._varlen_total_q(total_q_unpadded)
            if const_expr(mCuSeqlensQ is not None)
            else cute.size(mQ.shape[0]) * cute.size(mQ.shape[3]),
            tile_shape_mn=(self.tile_m, self.tile_n),
            qhead_per_kvhead_packgqa=self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1,
            mCuSeqlensQ=mCuSeqlensQ,
            mSeqUsedQ=mSeqUsedQ,
            # TKV scheduler features (constexpr — compile-time elided
            # at their defaults). Active only on
            # SingleTileVarlenScheduler; SingleTileScheduler ignores them.
            lpt=self.lpt,
            element_size=self.element_size,
            # Split-KV: the scheduler already carries the plumbing on
            # BOTH static schedulers -- grid.y becomes num_head *
            # num_splits (SingleTileScheduler) or num_splits
            # (SingleTileVarlenScheduler), and get_current_work returns
            # the split index in tile_idx[3].
            is_split_kv=self.split_kv,
        )
        tile_sched_params = TileScheduler.to_underlying_arguments(tile_sched_args)
        grid_dim = TileScheduler.get_grid_shape(tile_sched_params)
        softmax_scale_log2, softmax_scale = fa_utils.compute_softmax_scale_log2(
            softmax_scale, self.score_mod
        )
        fastdiv_mods = fa_utils.compute_fastdiv_mods(
            mQ, mK, self.qhead_per_kvhead, self.pack_gqa, aux_tensors
        )
        return SimpleNamespace(
            mQ=mQ,
            mK=mK,
            mV=mV,
            mO=mO,
            mLSE=mLSE,
            tiled_mma_qk=tiled_mma_qk,
            tiled_mma_pv=tiled_mma_pv,
            SharedStorage=SharedStorage,
            tile_sched_params=tile_sched_params,
            grid_dim=grid_dim,
            TileScheduler=TileScheduler,
            softmax_scale_log2=softmax_scale_log2,
            softmax_scale=softmax_scale,
            fastdiv_mods=fastdiv_mods,
        )
