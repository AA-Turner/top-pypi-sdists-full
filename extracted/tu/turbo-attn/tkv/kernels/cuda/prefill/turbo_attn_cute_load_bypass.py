# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Bypass-loader mixins for Turbo prefill K/V loads."
# INVARIANT: do NOT add `from __future__ import annotations` — string-
# typing breaks CuTeDSL's @cute.struct metaclass field validation.

from types import SimpleNamespace

import cutlass
import cutlass.cute as cute
from cutlass import Int32, const_expr  # noqa: F401  (const_expr available for callers)

from tkv.kernels.loaders.bypass import bypass_fill, bypass_fill_async


def build_bypass_cta_loader(
    loader_payload,
    *,
    is_paged: cutlass.Constexpr,
    kv_head_idx: Int32,
    batch_idx: Int32,
    offset_k: Int32,
    batch_idx_real: Int32,
):
    "Build the per-CTA Bypass loader bundle."
    if const_expr(is_paged):
        k_kv_4d, v_kv_4d, page_table = loader_payload
    else:
        k_kv_4d, v_kv_4d = loader_payload
        page_table = None
    return SimpleNamespace(
        k_kv_4d=k_kv_4d,
        v_kv_4d=v_kv_4d,
        page_table_2d=page_table,
        kv_head_idx=kv_head_idx,
        batch_idx=batch_idx,
        offset_k=offset_k,
        batch_idx_real=batch_idx_real,
    )


class _BypassLoadMixin:
    "K/V load overrides for the Turbo prefill kernel."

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
        "Build the per-CTA Bypass loader bundle."
        return build_bypass_cta_loader(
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
        "Fill the K shared-memory tile using the Bypass loader."
        bypass_fill(
            self,
            tKsK,
            tKcK,
            block,
            smem_pipe_write,
            seqlen,
            loader.k_kv_4d,
            loader.kv_head_idx,
            loader.batch_idx,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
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
        """V-load hook: direct bf16/fp16 fill of the V SMEM tile (no codec)."""
        bypass_fill(
            self,
            tVsV,
            tVcV,
            block,
            smem_pipe_write,
            seqlen,
            loader.v_kv_4d,
            loader.kv_head_idx,
            loader.batch_idx,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
        )


class _BypassAsyncLoadMixin(_BypassLoadMixin):
    "K/V load overrides using asynchronous Bypass copies."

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
        """K-load hook: issue cp.async byte copies of the K SMEM tile."""
        bypass_fill_async(
            self,
            tKsK,
            tKcK,
            block,
            smem_pipe_write,
            seqlen,
            loader.k_kv_4d,
            loader.kv_head_idx,
            loader.batch_idx,
            offset_k=loader.offset_k,
            page_table_2d=loader.page_table_2d,
            batch_idx_real=loader.batch_idx_real,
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
        "Load the V tile using asynchronous copies or synchronous fill."
        if const_expr(self.sync_v_fill):
            bypass_fill(
                self,
                tVsV,
                tVcV,
                block,
                smem_pipe_write,
                seqlen,
                loader.v_kv_4d,
                loader.kv_head_idx,
                loader.batch_idx,
                offset_k=loader.offset_k,
                page_table_2d=loader.page_table_2d,
                batch_idx_real=loader.batch_idx_real,
            )
        else:
            bypass_fill_async(
                self,
                tVsV,
                tVcV,
                block,
                smem_pipe_write,
                seqlen,
                loader.v_kv_4d,
                loader.kv_head_idx,
                loader.batch_idx,
                offset_k=loader.offset_k,
                page_table_2d=loader.page_table_2d,
                batch_idx_real=loader.batch_idx_real,
            )
