# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Portable pure-Triton decode and prefill attend wrappers for :class:`TKVCore`.

Selected when ``TKV_ENGINE=triton`` or automatically on non-CUDA accelerators
(AMD ROCm / Intel XPU). Operates directly on TKV's rotated, compressed ``uint8``
paged KV slabs with zero CUDA/``nvcc`` dependency and full CUDA/HIP-graph
capturability.
"""

from __future__ import annotations

from typing import Any

import torch

from tkv.core import padded_dim
from tkv.runtime.codec_tables import restage_codec_tables
from tkv.runtime.metadata import TkvMetadataView

DEFAULT_TRITON_NUM_SPLITS: int = 16


def _choose_splits(max_seq_len: int, page_size: int, max_splits: int) -> int:
    if max_splits <= 1:
        return 1
    if max_seq_len <= 0:
        return max_splits
    max_pages = max(1, (int(max_seq_len) + int(page_size) - 1) // int(page_size))
    if max_pages <= 2:
        return 1
    return min(max_splits, max_pages)


class _TritonAttendBase:
    """Shared codec-table staging and parameter extraction for Triton attend."""

    def __init__(self, impl: Any) -> None:
        self._impl = impl
        self._core: Any = None
        self._k_cent: torch.Tensor | None = None
        self._v_cent: torch.Tensor | None = None
        self._codec_stamp: Any = None

    def _vq_flags(self) -> tuple[bool, bool]:
        ops = self._core._ops
        return bool(getattr(ops, "vq_mode_k", False)), bool(getattr(ops, "vq_mode_v", False))

    def _ensure_codec_tables(self, device: torch.device) -> tuple[torch.Tensor, torch.Tensor]:
        vq_k, vq_v = self._vq_flags()
        got = restage_codec_tables(
            self._core._ops,
            device,
            vq_mode_k=vq_k,
            vq_mode_v=vq_v,
            stamp=self._codec_stamp,
        )
        if got is not None:
            self._codec_stamp, self._k_cent, self._v_cent = got
        assert self._k_cent is not None and self._v_cent is not None
        return self._k_cent, self._v_cent

    def _eff_window(self, view: TkvMetadataView) -> int:
        sw = self._core._sliding_window
        if sw is None:
            sw = getattr(view, "sliding_window", None)
        return int(sw) if sw is not None and int(sw) > 0 else 0

    def _attn_sink(self) -> torch.Tensor | None:
        return getattr(self._core, "_attn_sink", None)

    def _ring(self) -> Any | None:
        return getattr(self._core, "_ring", None)


class TritonDecodeAttend(_TritonAttendBase):
    """Pure-Triton Split-K Flash-Decoding (+ uniform MTP verify) over TKV slabs."""

    name = "triton_decode"

    def __init__(self, impl: Any, *, num_splits: int = DEFAULT_TRITON_NUM_SPLITS) -> None:
        super().__init__(impl)
        self._max_splits = max(1, int(num_splits))
        self._mid_out: torch.Tensor | None = None
        self._mid_lse: torch.Tensor | None = None

    def _ensure_scratch(
        self, batch_size: int, num_heads: int, d_store: int, device: torch.device
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if (
            self._mid_out is None
            or int(self._mid_out.shape[0]) < batch_size
            or int(self._mid_out.shape[1]) != num_heads
            or int(self._mid_out.shape[3]) != d_store
            or self._mid_out.device != device
        ):
            self._mid_out = torch.empty(
                (batch_size, num_heads, self._max_splits, d_store),
                dtype=torch.float32,
                device=device,
            )
            self._mid_lse = torch.empty(
                (batch_size, num_heads, self._max_splits),
                dtype=torch.float32,
                device=device,
            )
        assert self._mid_lse is not None
        return self._mid_out, self._mid_lse

    def verify_routes_to_prefill(self, block_m: int, *, tree: bool = False) -> bool:
        """TritonPrefillAttend handles both linear and tree-masked verify blocks."""
        return bool(tree) or int(block_m) > 1

    def __call__(
        self,
        q_rot: torch.Tensor,
        kv_cache: torch.Tensor,
        view: TkvMetadataView,
        output: torch.Tensor,
    ) -> bool:
        core = self._core
        num_tokens = int(view.num_actual_tokens) or int(q_rot.shape[0])
        batch_size = int(view.seq_lens.shape[0])
        if num_tokens <= 0 or batch_size <= 0:
            return True

        k_cent, v_cent = self._ensure_codec_tables(q_rot.device)
        vq_k, vq_v = self._vq_flags()
        scale = float(core._scale if core._scale is not None else (core._head_size**-0.5))
        win = self._eff_window(view)
        causal = bool(getattr(view, "causal", True))
        sink = self._attn_sink()

        q_live = q_rot[:num_tokens]
        out_live = output[:num_tokens]
        ring = self._ring()

        from tkv.kernels.triton_paged_attn import triton_tkv_decode, triton_tkv_prefill

        # Single-token causal decode: 1-stage (num_splits==1) or 2-stage GQA Split-K Flash-Decoding.
        if num_tokens == batch_size and causal:
            d_store = padded_dim(core._head_size)
            capturing = q_live.is_cuda and torch.cuda.is_current_stream_capturing()
            has_scratch = self._mid_out is not None and int(self._mid_out.shape[0]) >= batch_size
            if capturing:
                num_splits = self._max_splits if has_scratch else 1
            else:
                num_splits = _choose_splits(
                    int(view.max_seq_len), int(kv_cache.shape[1]), self._max_splits
                )
            if ring is not None:
                from tkv.runtime.attend._triton_ring_merge import (
                    lse_merge_into,
                    plan_ring_past_split,
                    ring_attend_decode,
                )

                past_lens, held_rows, ring_valid, cand_pos = plan_ring_past_split(
                    ring, view.block_table, view.seq_lens, int(kv_cache.shape[1])
                )
                lse_past = torch.empty(
                    (batch_size, int(q_live.shape[1])), dtype=torch.float32, device=q_live.device
                )
                if win > 0:
                    triton_tkv_prefill(
                        q_live,
                        kv_cache,
                        None,
                        view.seq_lens,
                        view.block_table,
                        k_cent,
                        v_cent,
                        out_live,
                        num_kv_heads=core._num_kv_heads,
                        head_dim=core._head_size,
                        k_bw=core._k_bw,
                        v_bw=core._v_bw,
                        layout_offsets=core._layout_offsets,
                        scale=scale,
                        max_query_len=1,
                        causal=True,
                        sliding_window=win,
                        attn_sink=sink,
                        uniform_q_len=1,
                        vq_mode_k=vq_k,
                        vq_mode_v=vq_v,
                        lse_out=lse_past,
                        kv_end_lens=past_lens,
                    )
                else:
                    mid_out, mid_lse = (
                        (None, None)
                        if num_splits == 1
                        else self._ensure_scratch(
                            batch_size, int(q_live.shape[1]), d_store, q_live.device
                        )
                    )
                    triton_tkv_decode(
                        q_live,
                        kv_cache,
                        view.block_table,
                        past_lens,
                        k_cent,
                        v_cent,
                        out_live,
                        mid_out,
                        mid_lse,
                        num_kv_heads=core._num_kv_heads,
                        head_dim=core._head_size,
                        k_bw=core._k_bw,
                        v_bw=core._v_bw,
                        layout_offsets=core._layout_offsets,
                        scale=scale,
                        sliding_window=0,
                        attn_sink=sink,
                        num_splits=num_splits,
                        vq_mode_k=vq_k,
                        vq_mode_v=vq_v,
                        lse_out=lse_past,
                    )
                out_ring, lse_ring = ring_attend_decode(
                    q_live,
                    ring,
                    held_rows,
                    ring_valid,
                    cand_pos,
                    view.seq_lens,
                    scale=scale,
                    sliding_window=win,
                )
                lse_merge_into(out_live, lse_past, out_ring, lse_ring, out_live)
                return True

            mid_out, mid_lse = (
                (None, None)
                if num_splits == 1
                else self._ensure_scratch(batch_size, int(q_live.shape[1]), d_store, q_live.device)
            )
            triton_tkv_decode(
                q_live,
                kv_cache,
                view.block_table,
                view.seq_lens,
                k_cent,
                v_cent,
                out_live,
                mid_out,
                mid_lse,
                num_kv_heads=core._num_kv_heads,
                head_dim=core._head_size,
                k_bw=core._k_bw,
                v_bw=core._v_bw,
                layout_offsets=core._layout_offsets,
                scale=scale,
                sliding_window=win,
                attn_sink=sink,
                num_splits=num_splits,
                vq_mode_k=vq_k,
                vq_mode_v=vq_v,
            )
            return True

        # Multi-token uniform MTP verify (capture-safe via UNIFORM_Q_LEN).
        if num_tokens > batch_size and (num_tokens % batch_size == 0):
            step = num_tokens // batch_size
            if ring is not None:
                from tkv.runtime.attend._triton_ring_merge import (
                    lse_merge_into,
                    plan_ring_past_split,
                    ring_attend_prefill,
                )

                past_lens, held_rows, ring_valid, cand_pos = plan_ring_past_split(
                    ring, view.block_table, view.seq_lens, int(kv_cache.shape[1])
                )
                lse_past = torch.empty(
                    (num_tokens, int(q_live.shape[1])), dtype=torch.float32, device=q_live.device
                )
                triton_tkv_prefill(
                    q_live,
                    kv_cache,
                    None,
                    view.seq_lens,
                    view.block_table,
                    k_cent,
                    v_cent,
                    out_live,
                    num_kv_heads=core._num_kv_heads,
                    head_dim=core._head_size,
                    k_bw=core._k_bw,
                    v_bw=core._v_bw,
                    layout_offsets=core._layout_offsets,
                    scale=scale,
                    max_query_len=step,
                    causal=causal,
                    sliding_window=win,
                    attn_sink=sink,
                    uniform_q_len=step,
                    vq_mode_k=vq_k,
                    vq_mode_v=vq_v,
                    lse_out=lse_past,
                    kv_end_lens=past_lens,
                )
                out_ring, lse_ring = ring_attend_prefill(
                    q_live,
                    ring,
                    held_rows,
                    ring_valid,
                    cand_pos,
                    view.seq_lens,
                    None,
                    scale=scale,
                    causal=causal,
                    sliding_window=win,
                    uniform_q_len=step,
                )
                lse_merge_into(out_live, lse_past, out_ring, lse_ring, out_live)
                return True

            triton_tkv_prefill(
                q_live,
                kv_cache,
                None,
                view.seq_lens,
                view.block_table,
                k_cent,
                v_cent,
                out_live,
                num_kv_heads=core._num_kv_heads,
                head_dim=core._head_size,
                k_bw=core._k_bw,
                v_bw=core._v_bw,
                layout_offsets=core._layout_offsets,
                scale=scale,
                max_query_len=step,
                causal=causal,
                sliding_window=win,
                attn_sink=sink,
                uniform_q_len=step,
                vq_mode_k=vq_k,
                vq_mode_v=vq_v,
            )
            return True

        return False


class TritonPrefillAttend(_TritonAttendBase):
    """Pure-Triton tiled online FlashAttention prefill over TKV slabs."""

    name = "triton_prefill"
    routes_decode_rows = True
    hits: int = 0
    misses: int = 0

    def __call__(
        self,
        q_rot: torch.Tensor,
        kv_cache: torch.Tensor,
        view: TkvMetadataView,
        output: torch.Tensor,
        num_actual_tokens: int | None = None,
        *,
        bypass_first_chunk: bool = False,
        raw_query: torch.Tensor | None = None,
        raw_key: torch.Tensor | None = None,
        raw_value: torch.Tensor | None = None,
        ancestor_mask: torch.Tensor | None = None,
        block_sparse: Any | None = None,
        **_unused: Any,
    ) -> bool:
        core = self._core
        num_tokens = (
            int(num_actual_tokens)
            if num_actual_tokens is not None
            else (int(view.num_actual_tokens) or int(q_rot.shape[0]))
        )
        batch_size = int(view.seq_lens.shape[0])
        if num_tokens <= 0 or batch_size <= 0:
            return True

        scale = float(core._scale if core._scale is not None else (core._head_size**-0.5))
        win = self._eff_window(view)
        causal = bool(getattr(view, "causal", True))
        sink = self._attn_sink()
        if sink is None:
            sink = getattr(self._impl, "_attn_sink", None)
        max_q = int(view.max_query_len) if int(view.max_query_len) > 0 else num_tokens

        if bypass_first_chunk:
            if ancestor_mask is not None:
                raise ValueError(
                    "ancestor_mask (tree verify) cannot be combined with bypass_first_chunk=True"
                )
            if raw_query is None or raw_key is None or raw_value is None:
                raise ValueError(
                    "bypass_first_chunk=True requires raw_query, raw_key, and raw_value"
                )
            from tkv.kernels.triton_bypass_attn import triton_varlen_raw_prefill

            TritonPrefillAttend.hits += 1
            h_q, h_kv, d = core._num_heads, core._num_kv_heads, core._head_size
            q_live = raw_query[:num_tokens].contiguous().view(num_tokens, h_q, d)
            k_live = raw_key[:num_tokens].contiguous().view(num_tokens, h_kv, d)
            v_live = raw_value[:num_tokens].contiguous().view(num_tokens, h_kv, d)
            out_live = output[:num_tokens].view(num_tokens, h_q, d)
            triton_varlen_raw_prefill(
                q_live,
                k_live,
                v_live,
                view.query_start_loc,
                out_live,
                max_seqlen=max_q,
                scale=scale,
                causal=causal,
                sliding_window=win,
                attn_sink=sink,
            )
            return True

        k_cent, v_cent = self._ensure_codec_tables(q_rot.device)
        vq_k, vq_v = self._vq_flags()

        if block_sparse is not None:
            from tkv.kernels.triton_paged_attn import triton_tkv_block_sparse_prefill

            triton_tkv_block_sparse_prefill(
                q_rot[:num_tokens],
                kv_cache,
                view.query_start_loc,
                view.seq_lens,
                view.block_table,
                block_sparse.ids[:num_tokens],
                int(block_sparse.block_size),
                k_cent,
                v_cent,
                output[:num_tokens],
                num_kv_heads=core._num_kv_heads,
                head_dim=core._head_size,
                k_bw=core._k_bw,
                v_bw=core._v_bw,
                layout_offsets=core._layout_offsets,
                scale=scale,
                causal=causal,
                attn_sink=sink,
                vq_mode_k=vq_k,
                vq_mode_v=vq_v,
            )
            return True

        from tkv.kernels.triton_paged_attn import triton_tkv_prefill

        ring = self._ring()
        if ring is not None:
            from tkv.runtime.attend._triton_ring_merge import (
                lse_merge_into,
                plan_ring_past_split,
                ring_attend_prefill,
            )

            past_lens, held_rows, ring_valid, cand_pos = plan_ring_past_split(
                ring, view.block_table, view.seq_lens, int(kv_cache.shape[1])
            )
            lse_past = torch.empty(
                (num_tokens, int(q_rot.shape[1])), dtype=torch.float32, device=q_rot.device
            )
            triton_tkv_prefill(
                q_rot[:num_tokens],
                kv_cache,
                view.query_start_loc,
                view.seq_lens,
                view.block_table,
                k_cent,
                v_cent,
                output[:num_tokens],
                num_kv_heads=core._num_kv_heads,
                head_dim=core._head_size,
                k_bw=core._k_bw,
                v_bw=core._v_bw,
                layout_offsets=core._layout_offsets,
                scale=scale,
                max_query_len=max_q,
                causal=causal,
                sliding_window=win,
                attn_sink=sink,
                vq_mode_k=vq_k,
                vq_mode_v=vq_v,
                ancestor_mask=ancestor_mask,
                lse_out=lse_past,
                kv_end_lens=past_lens,
            )
            out_ring, lse_ring = ring_attend_prefill(
                q_rot[:num_tokens],
                ring,
                held_rows,
                ring_valid,
                cand_pos,
                view.seq_lens,
                view.query_start_loc,
                scale=scale,
                causal=causal,
                sliding_window=win,
                ancestor_mask=ancestor_mask,
            )
            lse_merge_into(output[:num_tokens], lse_past, out_ring, lse_ring, output[:num_tokens])
            return True

        triton_tkv_prefill(
            q_rot[:num_tokens],
            kv_cache,
            view.query_start_loc,
            view.seq_lens,
            view.block_table,
            k_cent,
            v_cent,
            output[:num_tokens],
            num_kv_heads=core._num_kv_heads,
            head_dim=core._head_size,
            k_bw=core._k_bw,
            v_bw=core._v_bw,
            layout_offsets=core._layout_offsets,
            scale=scale,
            max_query_len=max_q,
            causal=causal,
            sliding_window=win,
            attn_sink=sink,
            vq_mode_k=vq_k,
            vq_mode_v=vq_v,
            ancestor_mask=ancestor_mask,
        )
        return True
