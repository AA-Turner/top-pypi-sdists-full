# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Hybrid K/V loader and prefill kernel for fresh-diagonal attention."
# INVARIANT: do NOT add `from __future__ import annotations` — string-
# typing breaks CuTeDSL's @cute.struct metaclass field validation.

from types import SimpleNamespace

import cutlass
import cutlass.cute as cute
from cutlass import Int32, const_expr

from tkv.kernels.cuda.prefill.turbo_attn_cute import TurboAttnCute
from tkv.kernels.loaders.hybrid import hybrid_fill
from tkv.kernels.loaders.tkv import tkv_prefetch_words


def build_hybrid_cta_loader(
    loader_payload,
    *,
    is_paged: cutlass.Constexpr,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    batch_idx_real: Int32,
):
    "Build the per-CTA Hybrid loader bundle from the kernel payload."
    from tkv.kernels.cute import assume_tensor_aligned

    if const_expr(is_paged):
        (
            k_packed_4d,
            k_norms_3d,
            k_centroids,
            v_packed_4d,
            v_norms_3d,
            v_centroids,
            fresh_k_4d,
            fresh_v_4d,
            cached_len_1d,
            fresh_off_1d,
            page_table,
        ) = loader_payload
    else:
        (
            k_packed_4d,
            k_norms_3d,
            k_centroids,
            v_packed_4d,
            v_norms_3d,
            v_centroids,
            fresh_k_4d,
            fresh_v_4d,
            cached_len_1d,
            fresh_off_1d,
        ) = loader_payload
        page_table = None
    fresh_k_4d = assume_tensor_aligned(fresh_k_4d)
    fresh_v_4d = assume_tensor_aligned(fresh_v_4d)
    return SimpleNamespace(
        k_packed_4d=k_packed_4d,
        k_norms_3d=k_norms_3d,
        k_centroids=k_centroids,
        v_packed_4d=v_packed_4d,
        v_norms_3d=v_norms_3d,
        v_centroids=v_centroids,
        fresh_k_4d=fresh_k_4d,
        fresh_v_4d=fresh_v_4d,
        cached_len=cached_len_1d[batch_idx_real],
        fresh_off=fresh_off_1d[batch_idx_real],
        fresh_last=cutlass.Int32(cute.size(fresh_k_4d, mode=[1]) - 1),
        page_table_2d=page_table,
        kv_head_idx=kv_head_idx,
        batch_idx=batch_idx,
        offset_k=offset_k,
        batch_idx_real=batch_idx_real,
    )


class _HybridLoadMixin:
    "Override K/V loading to fill shared memory from hybrid sources."

    #: The fresh-diagonal fill switches source per position; it has no staged ring.
    codec_ring_format = False

    @cute.jit
    def _build_loader(
        self,
        loader_payload,
        *,
        kv_head_idx: Int32,
        batch_idx: Int32,
        offset_k: Int32,
        batch_idx_real: Int32,
    ):
        """Build the per-CTA Hybrid loader bundle."""
        return build_hybrid_cta_loader(
            loader_payload,
            is_paged=self.is_paged,
            kv_head_idx=kv_head_idx,
            batch_idx=batch_idx,
            offset_k=offset_k,
            batch_idx_real=batch_idx_real,
        )

    @cute.jit
    def load_K(
        self,
        gmem_tiled_copy: cute.TiledCopy,
        tKgK: cute.Tensor,
        tKsK: cute.Tensor,
        tKcK: cute.Tensor,
        t0KcK: cute.Tensor,
        tKpK: cute.Tensor,
        block: Int32,
        smem_pipe_write: Int32,
        seqlen: Int32,
        need_predicates: cutlass.Constexpr,
        loader=None,
        words=None,
    ):
        "Fill shared memory with hybrid K loads."
        # Head-dim tail predicate: see _TkvLoadMixin.load_K.
        pred_d = None
        if const_expr(self.check_hdim_oob):
            pred_d = tKpK
        hybrid_fill(
            self,
            tKsK,
            tKcK,
            block,
            smem_pipe_write,
            seqlen,
            loader.k_packed_4d,
            loader.k_norms_3d,
            loader.k_centroids,
            loader.fresh_k_4d,
            loader.cached_len,
            loader.fresh_off,
            loader.fresh_last,
            loader.kv_head_idx,
            loader.batch_idx,
            bw=self.k_bit_width,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
            vq_mode=self.vq_mode_k,
            pred_d=pred_d,
            words=words,
        )

    @cute.jit
    def load_V(
        self,
        gmem_tiled_copy: cute.TiledCopy,
        tVgV: cute.Tensor,
        tVsV: cute.Tensor,
        tVcV: cute.Tensor,
        t0VcV: cute.Tensor,
        tVpV: cute.Tensor,
        block: Int32,
        smem_pipe_write: Int32,
        seqlen: Int32,
        need_predicates: cutlass.Constexpr,
        loader=None,
        words=None,
    ):
        """V-load hook: hybrid past-dequant / fresh-read SMEM fill."""
        pred_d = None
        if const_expr(self.check_hdim_v_oob):
            pred_d = tVpV
        hybrid_fill(
            self,
            tVsV,
            tVcV,
            block,
            smem_pipe_write,
            seqlen,
            loader.v_packed_4d,
            loader.v_norms_3d,
            loader.v_centroids,
            loader.fresh_v_4d,
            loader.cached_len,
            loader.fresh_off,
            loader.fresh_last,
            loader.kv_head_idx,
            loader.batch_idx,
            bw=self.v_bit_width,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
            vq_mode=self.vq_mode_v,
            pred_d=pred_d,
            words=words,
        )


class TurboAttnCuteHybrid(_HybridLoadMixin, TurboAttnCute):
    "Split-D prefill kernel with hybrid-format K/V loads."

    @cute.jit
    def prefetch_K(
        self, tKcK: cute.Tensor, block: Int32, seqlen: Int32, loader, words: cute.Tensor
    ):
        """Load the K-side packed words of ``block`` into ``words`` for the
        producer's register prefetch (see :func:`tkv_prefetch_words`)."""
        tkv_prefetch_words(
            self,
            tKcK,
            block,
            seqlen,
            loader.k_packed_4d,
            loader.kv_head_idx,
            loader.batch_idx,
            loader.offset_k,
            loader.page_table_2d,
            loader.batch_idx_real,
            words,
        )

    @cute.jit
    def prefetch_V(
        self, tVcV: cute.Tensor, block: Int32, seqlen: Int32, loader, words: cute.Tensor
    ):
        """V-side sibling of :meth:`prefetch_K`."""
        tkv_prefetch_words(
            self,
            tVcV,
            block,
            seqlen,
            loader.v_packed_4d,
            loader.kv_head_idx,
            loader.batch_idx,
            loader.offset_k,
            loader.page_table_2d,
            loader.batch_idx_real,
            words,
        )
