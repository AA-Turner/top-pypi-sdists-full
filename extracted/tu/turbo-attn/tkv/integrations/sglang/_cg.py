# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang adapter for the canonical :class:`tkv.runtime.cg_state.TkvCGState`."

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import torch

from tkv.integrations.sglang._metadata import (
    draft_branch_block_table,
    req_to_page_block_table,
    req_to_swa_page_block_table,
)
from tkv.integrations.sglang._tree_mask import causal_tree_mask, tree_ancestor_mask
from tkv.runtime.cg_state import TkvCGState, publish_tq_buffers_on_metadata
from tkv.runtime.host_mirror import host_max


class TkvSglangCGState:
    """SGLang-facing wrapper around the canonical :class:`TkvCGState`.

    Holds the ``req_to_token`` reference SGLang needs for per-step
    block-table gather, plus the engine-agnostic CG state.
    """

    def __init__(
        self,
        max_bs: int,
        max_num_tokens: int,
        max_context_len: int,
        head_size: int,
        num_q_heads: int,
        block_size: int,
        device: torch.device,
        req_to_token: torch.Tensor,
        translate_to_swa: Callable[[torch.Tensor], torch.Tensor] | None = None,
        tree_block_m: int = 0,
    ) -> None:
        "Initialize persistent SGLang CUDA-graph state."
        self.req_to_token = req_to_token
        # A windowed layer's state gathers SWA-pool page ids, not full-pool ones
        # (a hybrid sliding-window pool's ``translate_loc_from_full_to_swa``).
        self._translate_to_swa = translate_to_swa
        self._max_bs = int(max_bs)
        self._tree_block_m = int(tree_block_m)
        # One tree per request, refreshed in place before each replay so the
        # captured verify kernel reads fresh data at a stable address.
        self._tree_mask = (
            causal_tree_mask(self._max_bs, self._tree_block_m, device)
            if self._tree_block_m > 1
            else None
        )
        # ``block_size`` IS the KV page size here (backend passes
        # ``pool.page_size``). Kept to fold SGLang's per-token
        # ``req_to_token`` gather into a page-id block table each
        # capture/replay — identity at page_size==1.
        self._page_size = int(block_size)
        self.cg = TkvCGState.allocate(
            max_bs=int(max_bs),
            max_num_tokens=int(max_num_tokens),
            max_context_len=int(max_context_len),
            head_size=int(head_size),
            num_q_heads=int(num_q_heads),
            block_size=int(block_size),
            device=device,
            # int32 required: the page-metadata CUDA kernel and eager path
            # reject the runner's int64 req_to_token (Int-vs-Long at CG
            # capture). Keep the buffer int32; TkvCGState.populate's copy_
            # casts the gather down each step, leaving data_ptr stable.
            block_table_dtype=torch.int32,
        )
        # Persistent buffers for the speculative TARGET_VERIFY graph
        # (multi-token-per-seq). Separate from the decode buffers so a
        # verify replay never clobbers a decode graph's query_start_loc.
        #   - _verify_qsl: cu_seqlens_q = [0, d, 2d, ..., bs*d]
        #   - _verify_kv_seq_lens: per-seq KV length = base_seq_len + d
        # Both refreshed in place each capture/replay; the captured
        # kernels see stable data_ptrs.
        self._verify_qsl = torch.zeros(self._max_bs + 1, dtype=torch.int32, device=device)
        self._verify_kv_seq_lens = torch.zeros(self._max_bs, dtype=torch.int32, device=device)

    def populate(
        self,
        bs: int,
        req_pool_indices: torch.Tensor,
        seq_lens: torch.Tensor,
        seq_lens_cpu: torch.Tensor | None,
        forward_mode: Any,
        seq_len_offset: int = 0,
        extra_tokens: int = 0,
        draft_tree: tuple[int, int] | None = None,
    ) -> None:
        "Populate persistent graph buffers for a batch."
        # Gather block_table from req_to_token, then fold to a page-id
        # table (identity at page_size==1). The result is short-lived;
        # ``TkvCGState.populate`` copies it into the persistent slot so the
        # captured kernel sees a stable ptr. Only the columns this step's
        # longest sequence reaches are gathered: the kernels read a row up to
        # its own length, and at page_size 1 the table is as wide as the
        # context, so a full-width gather on every replay moves the whole
        # table for a few live columns.
        cols = self._live_token_cols(bs, seq_lens_cpu, seq_len_offset + int(extra_tokens))
        rows = self.req_to_token[req_pool_indices[:bs], :cols]
        if draft_tree is not None and draft_tree[0] > 1:
            # ``topk`` rows per request: each reads the prefix and its own branch.
            topk, num_steps = draft_tree
            gathered = draft_branch_block_table(
                self.req_to_token,
                req_pool_indices[:bs],
                seq_lens[:bs],
                topk,
                num_steps,
                cols,
                self._page_size,
            )
            seq_lens = seq_lens[:bs].repeat_interleave(topk)
            bs = bs * topk
        elif self._translate_to_swa is None:
            gathered = req_to_page_block_table(rows, self._page_size)
        else:
            gathered = req_to_swa_page_block_table(rows, self._translate_to_swa, self._page_size)
        # Copy seq_lens into the int32 persistent buffer: the runner's
        # seq_lens is int64 but the page-metadata kernel needs int32.
        # populate() casts via copy_, keeping data_ptr stable for the
        # captured graph.
        self.cg.populate(bs=bs, block_table_src=gathered, seq_lens_src=seq_lens)
        if seq_len_offset:
            # In-place on the persistent int32 buffer (host-side prep, runs
            # BEFORE capture/replay on the default stream) — data_ptr stable.
            self.cg.seq_lens[:bs].add_(int(seq_len_offset))

    def reset_tree_mask(self) -> None:
        "Reset the persistent tree mask to its causal-chain layout."
        if self._tree_mask is not None:
            self._tree_mask.copy_(
                causal_tree_mask(self._max_bs, self._tree_block_m, self._tree_mask.device)
            )

    def fill_tree_mask(
        self,
        bs: int,
        seq_lens: torch.Tensor,
        custom_mask: torch.Tensor,
        *,
        full_layout: bool,
    ) -> None:
        """Refresh the persistent ancestor mask in place from the step's ``custom_mask``."""
        if self._tree_mask is None:
            raise RuntimeError("fill_tree_mask on a CG state allocated without a tree block")
        tree_ancestor_mask(
            custom_mask,
            seq_lens,
            bs,
            self._tree_block_m,
            full_layout=full_layout,
            out=self._tree_mask,
        )

    def _live_token_cols(self, bs: int, seq_lens_cpu: torch.Tensor | None, extra: int) -> int:
        """Token columns of ``req_to_token`` the step's longest sequence
        reaches, rounded up to whole pages; the full width when the lengths
        are not known on the host (capture)."""
        width = int(self.req_to_token.shape[1])
        if seq_lens_cpu is None or bs <= 0:
            return width
        longest = host_max(seq_lens_cpu[:bs], "seq_lens_cpu") + max(int(extra), 0)
        page = self._page_size
        return min(width, -(-longest // page) * page)

    def build_metadata(
        self,
        bs: int,
        num_tokens: int,
        seq_lens: torch.Tensor,
        seq_lens_cpu: torch.Tensor | None,
        forward_mode: Any,
        out_cache_loc: torch.Tensor | None = None,
        draft_token_num: int = 1,
        seq_len_offset: int = 0,
    ) -> SimpleNamespace:
        "Build per-batch metadata referencing persistent buffers."
        if draft_token_num is not None and int(draft_token_num) > 1:
            return self._build_verify_metadata(
                bs=bs,
                draft_token_num=int(draft_token_num),
                seq_lens=seq_lens,
                seq_lens_cpu=seq_lens_cpu,
                out_cache_loc=out_cache_loc,
            )

        is_decode = forward_mode.is_decode_or_idle() if forward_mode else True

        # max_seq_len: kernel-side never reads it on the turbo_attn_decode decode
        # path, but other consumers might. Use seq_lens_cpu when present
        # (no GPU sync); fall back to a conservative bound otherwise.
        # ``seq_len_offset`` (draft-step KV delta) must be reflected here
        # too — the persistent seq_lens buffer already carries it (see
        # ``populate``) and this host-side max must agree.
        if seq_lens_cpu is not None:
            max_seq_len = host_max(seq_lens_cpu[:bs], "seq_lens_cpu") if bs > 0 else 0
            max_seq_len += int(seq_len_offset)
        else:
            max_seq_len = self.cg.max_context_len

        # max_query_len: for uniform decode it is 1; for prefill capture
        # we'd compute from extend_seq_lens, but SGLang's CG only
        # captures decode/idle so 1 is safe.
        max_query_len = 1 if is_decode else max_seq_len

        # n_ctx is the persistent block_table's column count needed for
        # this bs — slice to that for the consumer.
        n_ctx = self.cg.block_table.shape[1]

        meta = SimpleNamespace(
            slot_mapping=(
                out_cache_loc if out_cache_loc is not None else self.cg.slot_mapping[:num_tokens]
            ),
            query_start_loc=self.cg.query_start_loc[: bs + 1],
            # Persistent int32 seq_lens (populated via copy_ in populate()).
            # NOT the runner's raw int64 tensor — the TQ page-metadata
            # kernel requires int32 and the captured graph needs a stable
            # data_ptr.
            seq_lens=self.cg.seq_lens[:bs],
            max_query_len=max_query_len,
            max_seq_len=max_seq_len,
            block_table=self.cg.block_table[:bs, :n_ctx],
            causal=True,
            num_actual_tokens=num_tokens,
        )
        meta._tq_ancestor_mask = None
        # Decode capture: every seq is single-token, so q_len_i (=1) !=
        # seq_len_i (>=1, usually >>1) — bypass NEVER fires. Skip the
        # CPU compute and stash False directly.
        meta._tq_bypass_safe = False

        # Wire TQ persistent scratch into the namespace under the same
        # ``_tq_*`` names the decode_attend wrapper reads.
        publish_tq_buffers_on_metadata(meta, self.cg.tq_pool)
        return meta

    def _build_verify_metadata(
        self,
        bs: int,
        draft_token_num: int,
        seq_lens: torch.Tensor,
        seq_lens_cpu: torch.Tensor | None,
        out_cache_loc: torch.Tensor | None,
    ) -> SimpleNamespace:
        "Build metadata for a speculative target-verify graph."
        from tkv.runtime.page_metadata import decorate_metadata_for_tkv

        d = int(draft_token_num)
        num_tokens = bs * d

        # cu_seqlens_q = [0, d, 2d, ..., bs*d] (in place, persistent).
        qsl = self._verify_qsl[: bs + 1]
        torch.arange(0, (bs + 1) * d, d, out=qsl)

        # KV length per seq = base + d (in place, persistent, int32).
        kv = self._verify_kv_seq_lens[:bs]
        kv.copy_(seq_lens[:bs])
        kv.add_(d)

        n_ctx = self.cg.block_table.shape[1]
        block_table = self.cg.block_table[:bs, :n_ctx]

        if seq_lens_cpu is not None and bs > 0:
            max_seq_len = host_max(seq_lens_cpu[:bs], "seq_lens_cpu") + d
        else:
            max_seq_len = self.cg.max_context_len

        meta = SimpleNamespace(
            slot_mapping=(
                out_cache_loc if out_cache_loc is not None else self.cg.slot_mapping[:num_tokens]
            ),
            query_start_loc=qsl,
            seq_lens=kv,
            max_query_len=d,
            max_seq_len=max_seq_len,
            block_table=block_table,
            causal=True,
            num_actual_tokens=num_tokens,
        )
        # Verify is never a full-prefill, so the bypass gate stays off.
        meta._tq_bypass_safe = False
        # The graph recorded here replays for every request the pool can hold.
        meta._tq_replay_max_keys = self.cg.max_context_len
        # The persistent trees (None for a chain verify).
        meta._tq_ancestor_mask = self._tree_mask[:bs] if self._tree_mask is not None else None

        # Attach the decode ``_tq_*`` scratch AND the Turbo prefill
        # cu_seqlens_k / int32 block-table (written in place into the
        # pool's persistent buffers — CG-safe). The verify batch dispatches
        # through the Turbo prefill kernel, which reads
        # ``_tq_cu_seqlens_k_i32`` / ``_tq_block_table_i32`` as hard
        # attributes.
        decorate_metadata_for_tkv(
            meta,
            pool=self.cg.tq_pool,
            seq_lens=kv,
            block_table=block_table,
            num_seqs=bs,
            num_actual_tokens=num_tokens,
            max_blk=n_ctx,
            engine_is_cuda_standalone=True,
        )
        return meta
