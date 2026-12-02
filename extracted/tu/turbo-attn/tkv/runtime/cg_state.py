# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Persistent CUDA graph state and scratch buffers for TKV decode."

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch

from tkv.core import padded_dim
from tkv.runtime.page_metadata import TQBufferPool


@dataclass(slots=True)
class TkvCGState:
    "Persistent CUDA graph buffers and scratch pool for TKV decode."

    # Worst-case caps — set by allocate(), read-only thereafter.
    max_bs: int
    max_num_tokens: int
    max_context_len: int
    block_size: int
    device: torch.device

    # Engine-facing persistent buffers. Sized to the worst-case at
    # allocate() and never reallocated.
    query_start_loc: torch.Tensor
    query_start_loc_cpu: torch.Tensor
    seq_lens: torch.Tensor
    block_table: torch.Tensor
    slot_mapping: torch.Tensor
    seq_lens_cpu_scratch: torch.Tensor

    # TQ scratch slab (indptr/indices/lpl/rotation buffers/etc.).
    tq_pool: TQBufferPool

    @classmethod
    def allocate(
        cls,
        *,
        max_bs: int,
        max_num_tokens: int,
        max_context_len: int,
        head_size: int,
        num_q_heads: int,
        block_size: int,
        device: torch.device,
        block_table_dtype: torch.dtype = torch.int32,
        q_rot_dtype: torch.dtype = torch.bfloat16,
    ) -> TkvCGState:
        "Allocate persistent buffers and scratch storage for CUDA graph execution."
        max_bs = max(int(max_bs), 1)
        max_num_tokens = max(int(max_num_tokens), 1)
        max_context_len = max(int(max_context_len), 1)
        d_pad = padded_dim(int(head_size))
        max_blk = (max_context_len + int(block_size) - 1) // int(block_size)

        # query_start_loc for uniform decode (1 token per seq) is exactly
        # ``[0, 1, ..., bs]``. Pre-fill the persistent buffer once so any
        # ``[:bs+1]`` slice is correct without per-step re-init. Replay /
        # populate paths never overwrite it for decode batches.
        query_start_loc = torch.arange(max_bs + 1, dtype=torch.int32, device=device)
        query_start_loc_cpu = torch.arange(max_bs + 1, dtype=torch.int32)

        # seq_lens lives here as a persistent scratch the kernel reads
        # via its captured pointer. SGLang's runner already owns its own
        # persistent seq_lens tensor; the engine may opt to slice that
        # directly instead of copying through this buffer (then this slot
        # is unused). Sized for the worst case so either path works.
        seq_lens = torch.zeros(max_bs, dtype=torch.int32, device=device)
        seq_lens_cpu_scratch = torch.zeros(max_bs, dtype=torch.int32)

        # block_table is the headline reason this state exists. SGLang
        # gathers it fresh every step (advanced indexing produces a
        # fresh-storage tensor); we copy_ from the gather into our
        # persistent slot so the captured kernel sees a stable pointer.
        # Sized to ``max_blk`` columns — the PAGE count, not the token
        # count: the block table holds one physical-page id per page, and
        # ``compute_page_metadata`` reads it with ``max_blk`` row stride.
        # At ``block_size == 1`` (SGLang's token-level default) ``max_blk
        # == max_context_len`` so this is unchanged; at page_size>1 it
        # shrinks the buffer + the per-step gather ``page_size×``.
        block_table = torch.zeros(max_bs, max_blk, dtype=block_table_dtype, device=device)

        # slot_mapping: decode-only paths never read it (the
        # decode_attend wrapper goes seq_lens + block_table + tq_pool only),
        # but Core.attend_step may peek for sanity. Pre-zero so any read
        # is at least well-defined.
        slot_mapping = torch.zeros(max_num_tokens, dtype=torch.int64, device=device)

        tq_pool = TQBufferPool(
            block_size=int(block_size),
            num_q_heads=int(num_q_heads),
            head_size=int(head_size),
            d_pad=d_pad,
            device=device,
            q_rot_dtype=q_rot_dtype,
            max_num_seqs=max_bs,
            max_blk=max_blk,
            max_num_tokens=max_num_tokens,
            max_prefill_num_seqs=max_bs,
            max_prefill_max_pages=max_blk,
        )

        return cls(
            max_bs=max_bs,
            max_num_tokens=max_num_tokens,
            max_context_len=max_context_len,
            block_size=int(block_size),
            device=torch.device(device),
            query_start_loc=query_start_loc,
            query_start_loc_cpu=query_start_loc_cpu,
            seq_lens=seq_lens,
            block_table=block_table,
            slot_mapping=slot_mapping,
            seq_lens_cpu_scratch=seq_lens_cpu_scratch,
            tq_pool=tq_pool,
        )

    def populate(
        self,
        *,
        bs: int,
        block_table_src: torch.Tensor,
        seq_lens_src: torch.Tensor | None = None,
        slot_mapping_src: torch.Tensor | None = None,
    ) -> None:
        "Refresh persistent buffers in place from the current batch."
        if bs > self.max_bs:
            raise ValueError(
                f"TkvCGState.populate: bs={bs} exceeds allocate()-time "
                f"cap max_bs={self.max_bs}. The captured graph holds "
                f"the pre-cap buffer pointers — reallocating now would "
                f"surface as cudaErrorIllegalAddress on the next replay."
            )
        n_ctx = block_table_src.shape[1]
        max_cols = self.block_table.shape[1]
        if n_ctx > max_cols:
            raise ValueError(
                f"TkvCGState.populate: block_table_src has {n_ctx} "
                f"columns but the persistent block_table holds {max_cols} "
                f"(page count = ceil(max_context_len/block_size)). "
                f"Increase the allocate()-time max_context_len cap."
            )

        # block_table copy: dtype-aware. SGLang typically casts to int32
        # at the metadata adapter; if a source comes in with a different
        # dtype, copy_ handles the cast.
        self.block_table[:bs, :n_ctx].copy_(block_table_src[:bs, :n_ctx])

        if seq_lens_src is not None:
            # Cast through copy_ if dtype differs.
            if seq_lens_src.dtype != self.seq_lens.dtype:
                self.seq_lens[:bs].copy_(seq_lens_src[:bs].to(self.seq_lens.dtype))
            else:
                self.seq_lens[:bs].copy_(seq_lens_src[:bs])

        if slot_mapping_src is not None:
            n_tok = slot_mapping_src.shape[0]
            if n_tok > self.max_num_tokens:
                raise ValueError(
                    f"TkvCGState.populate: slot_mapping_src has {n_tok} "
                    f"tokens but max_num_tokens={self.max_num_tokens}."
                )
            self.slot_mapping[:n_tok].copy_(slot_mapping_src)


def publish_tq_buffers_on_metadata(meta: Any, pool: TQBufferPool) -> None:
    "Attach the pool\u2019s persistent tensors to metadata as `_tq_*` attributes."
    meta._tq_indptr = pool.indptr
    meta._tq_indices = pool.indices
    meta._tq_lpl = pool.lpl
    meta._tq_safe_slots = pool.safe_slots
    meta._tq_bs_scalar = pool.bs_scalar
    meta._tq_nb = pool.nb
    meta._tq_col_range = pool.col_range
    meta._tq_lpl_rem = pool.lpl_rem
