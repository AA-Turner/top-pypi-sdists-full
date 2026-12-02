# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Inline-dequant K/V loading support for the native prefill kernel."
# INVARIANT: do NOT add `from __future__ import annotations` — string-
# typing breaks CuTeDSL's @cute.struct metaclass field validation.

from types import SimpleNamespace

import cutlass
import cutlass.cute as cute
from cutlass import Int32, const_expr

from tkv.kernels.loaders.tkv import (
    tkv_fill,
    tkv_fill_staged,
    tkv_prefetch_block,
    tkv_prefetch_pages,
    tkv_prefetch_words,
    tkv_stage_issue,
)


def build_tkv_cta_loader(
    loader_payload,
    *,
    is_paged: cutlass.Constexpr,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    batch_idx_real: Int32,
):
    "Build the per-CTA TKV loader bundle."
    if const_expr(is_paged):
        k_packed_4d, k_norms_3d, k_centroids, v_packed_4d, v_norms_3d, v_centroids, page_table = (
            loader_payload
        )
    else:
        k_packed_4d, k_norms_3d, k_centroids, v_packed_4d, v_norms_3d, v_centroids = loader_payload
        page_table = None
    return SimpleNamespace(
        k_packed_4d=k_packed_4d,
        k_norms_3d=k_norms_3d,
        k_centroids=k_centroids,
        v_packed_4d=v_packed_4d,
        v_norms_3d=v_norms_3d,
        v_centroids=v_centroids,
        page_table_2d=page_table,
        kv_head_idx=kv_head_idx,
        batch_idx=batch_idx,
        offset_k=offset_k,
        batch_idx_real=batch_idx_real,
    )


class _TkvLoadMixin:
    "Mixin providing TKV inline-dequant K/V load hooks."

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
        """Build the per-CTA TKV loader bundle.

        Unpacks the kernel-boundary tuple and folds in per-CTA
        scalars. See :func:`build_tkv_cta_loader` for the
        body — kept as a free function so the loader format is owned
        by the loader module, not the mixin.
        """
        return build_tkv_cta_loader(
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
        norms=None,
    ):
        """K-load hook: inline-dequant the K SMEM tile from the TKV loader."""
        # The kernel's own per-chunk head-dim predicate, only when its
        # compile-time flag says a tail exists — ``None`` keeps every tail
        # construct in the fill dead for an aligned head_dim.
        from tkv.kernels.cuda.prefill import turbo_attn_cute_base as _base

        if const_expr(_base._ORACLE in ("nofillk", "nofill")):
            return
        pred_d = None
        if const_expr(self.check_hdim_oob):
            pred_d = tKpK
        tkv_fill(
            self,
            tKsK,
            tKcK,
            block,
            smem_pipe_write,
            seqlen,
            loader.k_packed_4d,
            loader.k_norms_3d,
            loader.k_centroids,
            loader.kv_head_idx,
            loader.batch_idx,
            bw=self.k_bit_width,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
            vq_mode=self.vq_mode_k,
            pred_d=pred_d,
            words=words,
            norms_pf=norms,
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
        norms=None,
    ):
        """V-load hook: inline-dequant the V SMEM tile from the TKV loader."""
        from tkv.kernels.cuda.prefill import turbo_attn_cute_base as _base

        if const_expr(_base._ORACLE in ("nofillv", "nofill")):
            return
        # tVpV already carries the O/V two-pass column offset (the
        # kernel folds it into the coordinate tensor per pass), so the
        # V-side predicate needs no pass awareness here.
        pred_d = None
        if const_expr(self.check_hdim_v_oob):
            pred_d = tVpV
        tkv_fill(
            self,
            tVsV,
            tVcV,
            block,
            smem_pipe_write,
            seqlen,
            loader.v_packed_4d,
            loader.v_norms_3d,
            loader.v_centroids,
            loader.kv_head_idx,
            loader.batch_idx,
            bw=self.v_bit_width,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
            vq_mode=self.vq_mode_v,
            pred_d=pred_d,
            words=words,
            norms_pf=norms,
        )

    #: The packed-code ring (``TurboAttnCute.codec_ring``) stages this format's words.
    codec_ring_format = True

    @cute.jit
    def stage_KV(self, ring, block: Int32, stage: Int32, seqlen: Int32, loader):
        """Issue ``block``'s packed K and V rows and norms into ring stage ``stage``."""
        for side in cutlass.range_constexpr(2):
            tkv_stage_issue(
                self,
                (ring.sKw if const_expr(side == 0) else ring.sVw)[None, None, stage],
                (ring.sKn if const_expr(side == 0) else ring.sVn)[None, None, stage],
                block,
                seqlen,
                loader.k_packed_4d if const_expr(side == 0) else loader.v_packed_4d,
                loader.k_norms_3d if const_expr(side == 0) else loader.v_norms_3d,
                loader.kv_head_idx,
                loader.batch_idx,
                loader.offset_k,
                loader.page_table_2d,
                loader.batch_idx_real,
            )

    @cute.jit
    def fill_KV_staged(self, ring, stage: Int32, loader):
        """Dequantize ring stage ``stage`` into the bf16 sK / sV tiles."""
        tkv_fill_staged(
            self,
            ring.tKsK,
            ring.tKcK,
            ring.sKw[None, None, stage],
            ring.sKn[None, None, stage],
            loader.k_centroids,
            loader.kv_head_idx,
            self.k_bit_width,
            self.vq_mode_k,
        )
        tkv_fill_staged(
            self,
            ring.tVsV,
            ring.tVcV,
            ring.sVw[None, None, stage],
            ring.sVn[None, None, stage],
            loader.v_centroids,
            loader.kv_head_idx,
            self.v_bit_width,
            self.vq_mode_v,
        )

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

    @cute.jit
    def prefetch_pages(
        self, tXcX: cute.Tensor, block: Int32, seqlen: Int32, loader, pages: cute.Tensor
    ):
        "Prefetch page indices for the block's rows."
        tkv_prefetch_pages(
            self, tXcX, block, seqlen, loader.page_table_2d, loader.batch_idx_real, pages
        )

    @cute.jit
    def prefetch_block_K(
        self,
        tKcK: cute.Tensor,
        block: Int32,
        seqlen: Int32,
        loader,
        pages: cute.Tensor,
        words: cute.Tensor,
        norms: cute.Tensor,
    ):
        """Second half for K: packed words and row norms of ``block`` into
        registers (see :func:`tkv_prefetch_block`)."""
        tkv_prefetch_block(
            self,
            tKcK,
            block,
            seqlen,
            loader.k_packed_4d,
            loader.k_norms_3d,
            loader.kv_head_idx,
            loader.batch_idx,
            loader.offset_k,
            loader.page_table_2d,
            pages,
            words,
            norms,
        )

    @cute.jit
    def prefetch_block_V(
        self,
        tVcV: cute.Tensor,
        block: Int32,
        seqlen: Int32,
        loader,
        pages: cute.Tensor,
        words: cute.Tensor,
        norms: cute.Tensor,
    ):
        """V-side sibling of :meth:`prefetch_block_K`."""
        tkv_prefetch_block(
            self,
            tVcV,
            block,
            seqlen,
            loader.v_packed_4d,
            loader.v_norms_3d,
            loader.kv_head_idx,
            loader.batch_idx,
            loader.offset_k,
            loader.page_table_2d,
            pages,
            words,
            norms,
        )
