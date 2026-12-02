# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Adapt SGLang forward batches to engine-agnostic attention metadata."

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import torch

from tkv.runtime.host_mirror import check_mirror, cumsum_with_zero, host_ints
from tkv.runtime.page_metadata import (
    compute_bypass_safe,
    compute_min_query_len,
    compute_query_lens,
    compute_seq_lens,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HostStepLengths:
    "Lengths and token counts for one batch."

    num_tokens: int
    max_query_len: int
    q_lens: list[int] | None
    kv_lens: list[int] | None


def _host_row_list(values: Any, num_seqs: int, what: str) -> list[int] | None:
    """A per-row host list (SGLang hands lists, older builds CPU tensors);
    ``None`` when absent or not one entry per row."""
    if values is None:
        return None
    rows = host_ints(values, what) if isinstance(values, torch.Tensor) else [int(v) for v in values]
    return rows if len(rows) == num_seqs else None


def host_step_lengths(
    fb: Any, num_seqs: int, draft_kv_offset: int = 0, draft_branches: int = 1
) -> HostStepLengths:
    "Collect host-side lengths for an SGLang forward batch."
    mode = fb.forward_mode
    kv_extra = 0
    if mode.is_decode():
        q_lens: list[int] | None = [1] * (num_seqs * draft_branches)
        kv_extra = int(draft_kv_offset)
    elif mode.is_target_verify():
        d = int(fb.spec_info.draft_token_num)
        q_lens = [d] * num_seqs
        kv_extra = d
    else:
        q_lens = _host_row_list(
            getattr(fb, "extend_seq_lens_cpu", None), num_seqs, "ForwardBatch.extend_seq_lens_cpu"
        )
    kv_lens = None
    seq_lens_cpu = getattr(fb, "seq_lens_cpu", None)
    if seq_lens_cpu is not None and int(seq_lens_cpu.shape[0]) >= num_seqs:
        kv_lens = [
            n + kv_extra
            for n in host_ints(seq_lens_cpu[:num_seqs], "ForwardBatch.seq_lens_cpu")
            for _ in range(draft_branches if mode.is_decode() else 1)
        ]
    if q_lens is not None:
        num_tokens = sum(q_lens)
        max_q = max(q_lens, default=0)
    else:
        extend_tokens = getattr(fb, "extend_num_tokens", None)
        num_tokens = (
            int(extend_tokens) if extend_tokens is not None else int(fb.out_cache_loc.shape[0])
        )
        max_q = num_tokens
    return HostStepLengths(num_tokens, max_q, q_lens, kv_lens)


_WARNED_NO_HOST_LENGTHS = False


def _warn_no_host_lengths(fb: Any) -> None:
    global _WARNED_NO_HOST_LENGTHS
    if not _WARNED_NO_HOST_LENGTHS:
        _WARNED_NO_HOST_LENGTHS = True
        logger.warning(
            "TKV/SGLang: a %s batch carries no host lengths (seq_lens_cpu / "
            "extend_seq_lens_cpu); its bypass gate declines instead of "
            "reading the device",
            getattr(fb.forward_mode, "name", fb.forward_mode),
        )


def req_to_page_block_table(req_to_token_rows: torch.Tensor, page_size: int) -> torch.Tensor:
    "Convert a token-slot table to a page-id block table."
    if page_size == 1:
        return req_to_token_rows.to(torch.int32)
    # First token slot of every page -> physical page id.
    return torch.div(req_to_token_rows[:, ::page_size], page_size, rounding_mode="floor").to(
        torch.int32
    )


def req_to_swa_page_block_table(
    req_to_token_rows: torch.Tensor,
    translate_to_swa: Callable[[torch.Tensor], torch.Tensor],
    page_size: int,
) -> torch.Tensor:
    "Build a page block table using sliding-window pool IDs."
    first = req_to_token_rows[:, ::page_size]
    return torch.div(translate_to_swa(first), page_size, rounding_mode="floor").to(torch.int32)


def draft_branch_block_table(
    req_to_token: torch.Tensor,
    req_pool_indices: torch.Tensor,
    seq_lens: torch.Tensor,
    topk: int,
    num_steps: int,
    cols: int,
    page_size: int = 1,
) -> torch.Tensor:
    "Build per-row page tables for draft-tree decoding."
    num_seqs = int(req_pool_indices.shape[0])
    device = seq_lens.device
    pool_rows = req_pool_indices.repeat_interleave(topk)
    base = seq_lens[:num_seqs].repeat_interleave(topk)
    branch = torch.arange(topk, device=device).repeat(num_seqs)
    last_idx = req_to_token.shape[1] - 1
    if page_size == 1:
        col = torch.arange(cols, device=device)[None, :]
        src = (col + (col >= base[:, None]) * (branch * num_steps)[:, None]).clamp(max=last_idx)
        return req_to_token[pool_rows[:, None], src].to(torch.int32)
    pages = -(-cols // page_size)
    tail = base % page_size
    prefix_base = base - tail
    new_pages = (tail + num_steps + page_size - 1) // page_size
    page = torch.arange(pages, device=device)[None, :]
    first_branch_page = (prefix_base // page_size)[:, None]
    in_branch = page >= first_branch_page
    branch_first_token = (prefix_base + branch * new_pages * page_size)[:, None]
    src = torch.where(
        in_branch, branch_first_token + (page - first_branch_page) * page_size, page * page_size
    ).clamp(max=last_idx)
    return torch.div(req_to_token[pool_rows[:, None], src], page_size, rounding_mode="floor").to(
        torch.int32
    )


def build_attn_metadata(
    forward_batch: Any,
    req_to_token: Any | None = None,
    draft_kv_offset: int = 0,
    page_size: int = 1,
    translate_to_swa: Callable[[torch.Tensor], torch.Tensor] | None = None,
    draft_tree: tuple[int, int] | None = None,
    tree_mask: torch.Tensor | None = None,
) -> SimpleNamespace:
    "Build attention metadata for an SGLang forward batch."
    fb = forward_batch
    seq_lens = fb.seq_lens
    num_seqs = int(seq_lens.shape[0])
    device = seq_lens.device

    # Per-seq query lengths, and the per-seq KV length the kernels attend
    # over. For a normal extend/decode the KV length IS ``fb.seq_lens``.
    # For speculative TARGET_VERIFY the draft tokens have just been written
    # to the cache but ``fb.seq_lens`` still holds the BASE (pre-draft)
    # length: each sequence emits ``draft_token_num`` query tokens that
    # attend over ``base + draft_token_num`` cached tokens (causally). This
    # mirrors SGLang's own FlashAttention backend's
    # ``cache_seqlens = seq_lens + speculative_num_draft_tokens`` for the
    # topk<=1 (linear) verify path. ``extend_seq_lens`` is ``None`` in
    # verify mode, so it must NOT be used.
    topk = int(draft_tree[0]) if draft_tree is not None else 1
    if fb.forward_mode.is_decode():
        q_lens = torch.ones(num_seqs * topk, dtype=torch.int32, device=device)
        kv_seq_lens = seq_lens + draft_kv_offset if draft_kv_offset else seq_lens
        if topk > 1:
            kv_seq_lens = kv_seq_lens.repeat_interleave(topk)
    elif fb.forward_mode.is_target_verify():
        n = int(fb.spec_info.draft_token_num)
        q_lens = torch.full((num_seqs,), n, dtype=torch.int32, device=device)
        kv_seq_lens = seq_lens + n
    else:
        q_lens = fb.extend_seq_lens.to(torch.int32)
        kv_seq_lens = seq_lens

    # cu_seqlens_q via cumsum (vLLM kernels expect leading 0)
    num_rows = num_seqs * topk if fb.forward_mode.is_decode() else num_seqs
    query_start_loc = torch.zeros(num_rows + 1, dtype=torch.int32, device=device)
    torch.cumsum(q_lens, dim=0, out=query_start_loc[1:])

    # Every host-side length comes from the batch's host mirrors, never from
    # the device tensors above: see :mod:`tkv.runtime.host_mirror`.
    host = host_step_lengths(fb, num_seqs, draft_kv_offset, topk)
    num_actual_tokens = host.num_tokens
    max_query_len = host.max_query_len
    if host.kv_lens is not None:
        max_seq_len = max(host.kv_lens, default=0)
    else:
        # No host lengths: the table width bounds every sequence. It sizes
        # grids and split counts only; the kernels read the true lengths
        # from ``seq_lens`` on the device.
        req_table = req_to_token if req_to_token is not None else fb.req_to_token_pool.req_to_token
        max_seq_len = int(req_table.shape[1]) if num_seqs > 0 else 0

    # Block table: SGLang stores per-request token-slot mapping in
    # ``req_to_token_pool.req_to_token`` (shape [num_reqs, max_context]).
    # Slice by the active req_pool_indices to get the per-batch table,
    # then fold ``page_size`` tokens per physical page into a page-id
    # block table (identity at page_size==1). ``req_to_page_block_table``
    # returns int32 — the TKV CUDA kernels hardcode ``data_ptr<int32_t>()``.
    if req_to_token is None:
        # Older SGLang exposes the pool on the ForwardBatch itself.
        req_to_token = fb.req_to_token_pool.req_to_token
    rows = req_to_token[fb.req_pool_indices]
    if draft_tree is not None and topk > 1 and fb.forward_mode.is_decode():
        cols = max_seq_len if host.kv_lens is not None else int(req_to_token.shape[1])
        block_table = draft_branch_block_table(
            req_to_token, fb.req_pool_indices, seq_lens, topk, int(draft_tree[1]), cols, page_size
        )
    else:
        block_table = req_to_page_block_table(rows, page_size)
    seq_lens_i32 = kv_seq_lens.to(torch.int32)

    # The MetadataView Protocol requires a ``sliding_window`` attribute. The
    # window is a per-layer property of the codec core, and the batch's metadata
    # is shared by layers of both attention kinds, so it carries none.
    metadata = SimpleNamespace(
        slot_mapping=fb.out_cache_loc,
        query_start_loc=query_start_loc,
        seq_lens=seq_lens_i32,
        max_query_len=max_query_len,
        max_seq_len=max_seq_len,
        block_table=block_table,
        causal=True,
        sliding_window=None,
        num_actual_tokens=num_actual_tokens,
    )
    if translate_to_swa is not None:
        metadata.swa_block_table = req_to_swa_page_block_table(rows, translate_to_swa, page_size)
    # Absent on a chain, a decode and an extend; the attend call reads it by name.
    metadata._tq_ancestor_mask = tree_mask
    if host.q_lens is None or host.kv_lens is None:
        # Without per-row host lengths the bypass gate (every row
        # first-chunk) cannot be decided on the host, so it declines; the
        # Turbo path is correct for any slate.
        metadata._tq_bypass_safe = False
        _warn_no_host_lengths(fb)
        return metadata
    query_start_loc_cpu = torch.tensor(cumsum_with_zero(host.q_lens), dtype=torch.int32)
    seq_lens_cpu = torch.tensor(host.kv_lens, dtype=torch.int64)
    check_mirror(query_start_loc_cpu, query_start_loc, "query_start_loc")
    check_mirror(seq_lens_cpu, seq_lens_i32, "seq_lens")
    metadata._tq_bypass_safe = compute_bypass_safe(
        query_start_loc_cpu=query_start_loc_cpu,
        seq_lens_cpu=seq_lens_cpu,
        num_reqs=num_rows,
    )
    metadata._tq_min_query_len = compute_min_query_len(query_start_loc_cpu, num_rows)
    metadata._tq_query_lens = compute_query_lens(query_start_loc_cpu, num_rows)
    metadata._tq_seq_lens = compute_seq_lens(seq_lens_cpu, num_rows)
    return metadata
