# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine-agnostic paged sparse index scoring and selection."

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import torch

from tkv.runtime.sparse_selection import sparse_topk_ids

#: Rows of (token, head) one CTA of the fused kernel stages
#: (``TQ_INDEX_MAX_ROWS``), which bounds how many tokens share a key tile.
MAX_STAGED_ROWS = 64
#: Widest index head the fused kernel stages (``TQ_INDEX_MAX_DIM``).
MAX_INDEX_DIM = 128
#: Chunks the fused kernel may split one group's columns into; a materialised
#: split takes a counter per chunk (``TqIndexScoreArgs.max_chunks``), a
#: streamed one at most ``kIndexMaxChunks``.
MAX_INDEX_CHUNKS = 32


@dataclass(frozen=True)
class SparseIndexPlan:
    "Per-token sparse index plan and buffer views."

    row_of: torch.Tensor
    live: torch.Tensor
    tail: torch.Tensor
    indptr: torch.Tensor
    seq_lens: torch.Tensor
    cu_seqlens_k: torch.Tensor
    last_page_len: torch.Tensor
    group_start: torch.Tensor
    counters: torch.Tensor
    num_tokens: int
    page_size: int
    k: int
    group: int
    held: bool


class SparseIndexBuffers:
    "Caller-owned buffers for planning sparse index steps."

    def __init__(self, max_tokens: int, *, k: int, page_size: int, device: torch.device) -> None:
        self.max_tokens = int(max_tokens)
        self.k = int(k)
        self.page_size = int(page_size)
        self.device = torch.device(device)
        n = max(1, self.max_tokens)

        def vec(size: int) -> torch.Tensor:
            return torch.zeros(size, dtype=torch.int32, device=self.device)

        self.row_of = vec(n)
        self.live = vec(n)
        self.tail = vec(n)
        self.indptr = vec(n + 1)
        self.seq_lens = vec(n)
        self.cu_seqlens_k = vec(n + 1)
        self.last_page_len = vec(n)
        self.group_start = vec(n)
        self.counters = vec(n * (1 + MAX_INDEX_CHUNKS))

    def nbytes(self) -> int:
        """Device bytes these buffers hold."""
        return sum(
            t.numel() * t.element_size()
            for t in (
                self.row_of,
                self.live,
                self.tail,
                self.indptr,
                self.seq_lens,
                self.cu_seqlens_k,
                self.last_page_len,
                self.group_start,
                self.counters,
            )
        )


@lru_cache(maxsize=16)
def _sm_count(index: int) -> int:
    return int(torch.cuda.get_device_properties(index).multi_processor_count)


def index_group_size(heads: int, num_tokens: int, device: torch.device) -> int:
    "Returns tokens per sequence sharing a key tile during scoring."
    heads = max(1, int(heads))
    widest = max(1, MAX_STAGED_ROWS // heads)
    if torch.device(device).type != "cuda" or widest == 1:
        return 1
    index = torch.device(device).index
    sms = _sm_count(torch.cuda.current_device() if index is None else index)
    return 1 if int(num_tokens) <= sms else widest


def max_groups(num_tokens: int, num_rows: int, group: int) -> int:
    "Upper bound on the number of planned groups."
    num_tokens = int(num_tokens)
    if group <= 1:
        return num_tokens
    return min(num_tokens, -(-num_tokens // int(group)) + int(num_rows))


def plan_sparse_index(
    cu_seqlens_q: torch.Tensor,
    seq_lens: torch.Tensor,
    buffers: SparseIndexBuffers,
    *,
    num_tokens: int,
    group: int = 1,
    held: torch.Tensor | None = None,
) -> SparseIndexPlan:
    "Plans per-token sparse index geometry for one step."
    num_tokens = int(num_tokens)
    if num_tokens > buffers.max_tokens:
        raise ValueError(
            f"plan_sparse_index: {num_tokens} tokens exceed the buffers' {buffers.max_tokens}"
        )
    rows = int(seq_lens.shape[0])
    groups = max_groups(num_tokens, rows, group)
    plan = SparseIndexPlan(
        row_of=buffers.row_of[:num_tokens],
        live=buffers.live[:num_tokens],
        tail=buffers.tail[:num_tokens],
        indptr=buffers.indptr[: num_tokens + 1],
        seq_lens=buffers.seq_lens[:num_tokens],
        cu_seqlens_k=buffers.cu_seqlens_k[: num_tokens + 1],
        last_page_len=buffers.last_page_len[:num_tokens],
        group_start=buffers.group_start[: max(1, groups)],
        counters=buffers.counters[: max(1, groups) * (1 + MAX_INDEX_CHUNKS)],
        num_tokens=num_tokens,
        page_size=buffers.page_size,
        k=buffers.k,
        group=int(group),
        held=held is not None,
    )
    if num_tokens == 0:
        return plan
    outs = [
        plan.row_of,
        plan.live,
        plan.tail,
        plan.indptr,
        plan.seq_lens,
        plan.cu_seqlens_k,
        plan.last_page_len,
        plan.group_start,
    ]
    if seq_lens.is_cuda:
        from tkv.kernels.cuda_sparse_topk import tq_sparse_index_plan

        tq_sparse_index_plan(
            cu_seqlens_q,
            seq_lens,
            outs,
            num_tokens=num_tokens,
            page_size=buffers.page_size,
            k=buffers.k,
            group=int(group),
            held=held,
        )
        return plan
    _plan_reference(cu_seqlens_q, seq_lens, plan, held)
    return plan


def _plan_reference(
    cu_seqlens_q: torch.Tensor,
    seq_lens: torch.Tensor,
    plan: SparseIndexPlan,
    held: torch.Tensor | None,
) -> None:
    rows = int(seq_lens.shape[0])
    tokens = torch.arange(plan.num_tokens, device=seq_lens.device)
    cu = cu_seqlens_q.long()
    row = (torch.searchsorted(cu[1:rows].contiguous(), tokens, right=True)).clamp(max=rows - 1)
    seq = seq_lens.long().index_select(0, row)
    start = cu.index_select(0, row)
    qlen = cu.index_select(0, row + 1) - start
    local = tokens - start
    visible = (seq - qlen + local + 1).clamp(min=1)
    visible = torch.minimum(visible, seq.clamp(min=1))
    live = visible.div(plan.page_size, rounding_mode="floor")
    tail = visible - live * plan.page_size
    if held is None:
        kept = live.clamp(max=plan.k)
    else:
        h = held[: plan.num_tokens]
        kept = ((h >= 0) & (h < live.unsqueeze(1))).sum(1)
    pages = kept + (tail > 0).long()
    seqv = kept * plan.page_size + tail
    starts = (local % plan.group) == 0
    plan.row_of.copy_(row)
    plan.live.copy_(live)
    plan.tail.copy_(tail)
    plan.seq_lens.copy_(seqv)
    plan.last_page_len.copy_(torch.where(tail > 0, tail, torch.full_like(tail, plan.page_size)))
    plan.indptr[0] = 0
    plan.indptr[1:].copy_(pages.cumsum(0))
    plan.cu_seqlens_k[0] = 0
    plan.cu_seqlens_k[1:].copy_(seqv.cumsum(0))
    first = tokens[starts][: plan.group_start.numel()]
    plan.group_start.fill_(-1)
    plan.group_start[: first.numel()] = first.to(torch.int32)


@dataclass(frozen=True)
class SparseIndexCsr:
    "Output locations for the selected sparse pages."

    indices: torch.Tensor
    block_table: torch.Tensor | None = None


#: A streamed chunk spans at least this many budgets of columns (``kIndexMinChunkPerK``).
MIN_INDEX_CHUNK_PER_K = 8
#: Resident score-select CTAs per SM: its launch bound (``TQ_INDEX_MIN_CTAS``), which
#: its shared memory (staged queries plus a key tile) holds it to on every arch.
INDEX_CTAS_PER_SM = 2


@lru_cache(maxsize=8)
def _sms(device: torch.device) -> int:
    return int(torch.cuda.get_device_properties(device).multi_processor_count)


def _slot_words(k: int) -> int:
    # keys and columns for the widest slot the host gives (4 k), then the count
    return 2 * 4 * int(k) + 1


def score_workspace_numel(
    num_tokens: int,
    k: int,
    *,
    width: int | None = None,
    group: int = 1,
    device: torch.device | str | None = None,
    chunks: int | None = None,
) -> int:
    """Words of the :func:`score_select` workspace a step of ``num_tokens`` tokens
    over ``width`` block-table columns uses on ``device``, and no more.

    A step streams its columns through per-(token, chunk) candidate slots, in as
    many chunks per group as fill the device once (the count the launch picks), so
    the size depends on the step, the budget and the card, never on the context.
    A step the stream cannot serve better (its scores take no more words than
    its slots, or its few groups cannot fill the device even at the most chunks a
    group may split into: decode and verify) materialises ``tokens * width``
    words instead. Without ``width`` the size is the streaming one for any width.
    ``chunks`` overrides the device's count.
    """
    t, k = int(num_tokens), int(k)
    if t <= 0:
        return 0
    groups = -(-t // max(1, int(group)))
    span = MIN_INDEX_CHUNK_PER_K * k
    most = (
        MAX_INDEX_CHUNKS if width is None else max(1, min(MAX_INDEX_CHUNKS, -(-int(width) // span)))
    )
    if chunks is None:
        dev = (
            torch.device("cuda", torch.cuda.current_device())
            if device is None
            else torch.device(device)
        )
        resident = INDEX_CTAS_PER_SM * _sms(dev) if dev.type == "cuda" else groups
        n = max(1, min(-(-resident // groups), most))
    else:
        resident, n = 0, max(1, min(int(chunks), MAX_INDEX_CHUNKS))
    stream = t * n * _slot_words(k)
    if width is not None:
        whole = t * int(width)
        if whole <= stream or groups * most < resident:
            return whole
    return stream


def score_select(
    q: torch.Tensor,
    keys: torch.Tensor,
    block_table: torch.Tensor,
    plan: SparseIndexPlan,
    *,
    scale: float,
    workspace: torch.Tensor,
    key_rope: tuple[torch.Tensor, torch.Tensor] | None = None,
    query_rope: tuple[torch.Tensor, torch.Tensor] | None = None,
    query_positions: torch.Tensor | None = None,
    head_weights: torch.Tensor | None = None,
    ids_in: torch.Tensor | None = None,
    ids_out: torch.Tensor | None = None,
    csr: SparseIndexCsr | None = None,
) -> None:
    """Scores and selects sparse index pages for each token.

    ``workspace`` is any contiguous 4-byte tensor (see :func:`score_workspace_numel`):
    rows that fit it whole are scored into it, wider ones are streamed through it,
    so it never has to grow with the context.
    """
    if (ids_in is not None) != plan.held:
        raise ValueError("score_select: ids_in needs a plan made with held, and only it")
    if q.dim() != 3 or q.shape[0] < plan.num_tokens:
        raise ValueError(f"score_select: q must be (tokens, heads, dim), got {tuple(q.shape)}")
    if plan.num_tokens == 0:
        return
    rot = 0
    if key_rope is not None:
        rot = int(key_rope[0].shape[-1])
    if query_rope is not None:
        if key_rope is not None and int(query_rope[0].shape[-1]) != rot:
            raise ValueError("score_select: the query and key RoPE tables differ in width")
        rot = int(query_rope[0].shape[-1])
    q = q[: plan.num_tokens]
    if q.is_cuda:
        from tkv.kernels.cuda_sparse_topk import tq_sparse_index_score

        key_cos, key_sin = key_rope if key_rope is not None else (None, None)
        if key_cos is not None and key_cos.dim() == 2:
            key_cos, key_sin = key_cos.unsqueeze(0), key_sin.unsqueeze(0)
        q_cos, q_sin = query_rope if query_rope is not None else (None, None)
        tq_sparse_index_score(
            [
                q,
                keys,
                block_table,
                head_weights,
                key_cos,
                key_sin,
                q_cos,
                q_sin,
                query_positions,
                plan.row_of,
                plan.live,
                plan.tail,
                plan.group_start,
                plan.counters,
                workspace,
                ids_in,
                ids_out,
                plan.indptr if csr is not None else None,
                csr.indices if csr is not None else None,
                csr.block_table if csr is not None else None,
            ],
            scale=scale,
            rot=rot,
            k=plan.k,
            group=plan.group,
        )
        return
    _score_select_reference(
        q,
        keys,
        block_table,
        plan,
        scale=scale,
        key_rope=key_rope,
        query_rope=query_rope,
        query_positions=query_positions,
        head_weights=head_weights,
        ids_in=ids_in,
        ids_out=ids_out,
        csr=csr,
        rot=rot,
    )


def _rotate(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor, rot: int) -> torch.Tensor:
    """NeoX partial RoPE in float32 over the leading ``rot`` channels."""
    if rot == 0:
        return x
    head, rest = x[..., :rot], x[..., rot:]
    first, second = head.chunk(2, dim=-1)
    rotated = (
        head * cos[..., :rot].float() + torch.cat((-second, first), -1) * sin[..., :rot].float()
    )
    return torch.cat((rotated, rest), dim=-1)


def reference_scores(
    q: torch.Tensor,
    keys: torch.Tensor,
    block_table: torch.Tensor,
    plan: SparseIndexPlan,
    token: int,
    *,
    scale: float,
    key_rope=None,
    query_rope=None,
    query_positions=None,
    head_weights=None,
    rot: int = 0,
) -> torch.Tensor:
    "Computes one token's scores over its live index columns."
    row = int(plan.row_of[token])
    live = min(int(plan.live[token]), int(block_table.shape[1]))
    pages = block_table[row, :live].long().clamp(0, keys.shape[0] - 1)
    k = keys.index_select(0, pages).float()
    if key_rope is not None:
        cos, sin = key_rope
        if cos.dim() == 2:
            cos, sin = cos.unsqueeze(0), sin.unsqueeze(0)
        r = 0 if cos.shape[0] == 1 else row
        k = _rotate(k, cos[r, :live], sin[r, :live], rot)
    qt = q[token].float()
    if query_rope is not None:
        cos, sin = query_rope
        pos = int(query_positions[token]) if query_positions is not None else token
        qt = _rotate(qt, cos[pos], sin[pos], rot)
    k = k.to(torch.bfloat16).float()
    qt = qt.to(torch.bfloat16).float()
    dots = torch.relu(qt @ k.T)
    if head_weights is not None:
        dots = dots * head_weights[token].float().unsqueeze(1)
    return dots.sum(0) * scale


def _score_select_reference(
    q,
    keys,
    block_table,
    plan,
    *,
    scale,
    key_rope,
    query_rope,
    query_positions,
    head_weights,
    ids_in,
    ids_out,
    csr,
    rot,
) -> None:
    k = plan.k
    width = int(block_table.shape[1])
    for t in range(plan.num_tokens):
        row = int(plan.row_of[t])
        live = int(plan.live[t])
        # The kernel's table live width: columns past the table do not exist,
        # and a page the plan still reserves for one reads the last column.
        table_live = min(live, width)
        if ids_in is not None:
            h = ids_in[t]
            chosen = h[(h >= 0) & (h < live)]
        elif table_live <= k:
            chosen = torch.arange(min(live, k), device=q.device)
        else:
            s = reference_scores(
                q,
                keys,
                block_table,
                plan,
                t,
                scale=scale,
                key_rope=key_rope,
                query_rope=query_rope,
                query_positions=query_positions,
                head_weights=head_weights,
                rot=rot,
            )
            ids = sparse_topk_ids(s.unsqueeze(0), k=k, order="index")[0]
            chosen = ids[ids >= 0]
        kept = int(chosen.numel())
        if ids_out is not None:
            ids_out[t].fill_(-1)
            ids_out[t, :kept] = chosen
        if csr is None:
            continue
        page_row = block_table[row]
        start = int(plan.indptr[t])
        pages = page_row.index_select(0, chosen.long().clamp(max=width - 1))
        csr.indices[start : start + kept] = pages
        tail = int(plan.tail[t]) > 0
        tail_page = page_row[min(live, width - 1)]
        if tail:
            csr.indices[start + kept] = tail_page
        if csr.block_table is not None:
            csr.block_table[t].fill_(int(page_row[0]))
            csr.block_table[t, :kept] = pages
            if tail:
                csr.block_table[t, kept] = tail_page


__all__ = [
    "MAX_INDEX_DIM",
    "MAX_STAGED_ROWS",
    "SparseIndexBuffers",
    "SparseIndexCsr",
    "SparseIndexPlan",
    "index_group_size",
    "max_groups",
    "plan_sparse_index",
    "reference_scores",
    "score_select",
    "score_workspace_numel",
]
