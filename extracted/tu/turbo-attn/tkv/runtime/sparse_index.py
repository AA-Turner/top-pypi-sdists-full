# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine-agnostic paged sparse index scoring and selection."

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import torch

from tkv.core import fwht
from tkv.runtime.sparse_selection import sparse_topk_ids

#: Rows of (token, head) one CTA of the fused kernel stages
#: (``TQ_INDEX_MAX_ROWS``), which bounds how many tokens share a key tile.
MAX_STAGED_ROWS = 64
#: Rows of one tensor-core tile of the fused kernel's score MMA.
_MMA_ROWS = 16
#: Widest index head the fused kernel stages (``TQ_INDEX_MAX_DIM``).
MAX_INDEX_DIM = 128
#: Chunks the fused kernel may split one group's columns into; a materialised
#: split takes a counter per chunk (``TqIndexScoreArgs.max_chunks``), a
#: streamed one at most ``kIndexMaxChunks``.
MAX_INDEX_CHUNKS = 32
#: Words of one token's persistent-selection histograms (kIndexPersistHistWords)
#: and the most CTAs one group's persistent selection takes (kIndexMaxPersist).
PERSIST_HIST_WORDS = (1 << 11) + (1 << 11) + (1 << 10)
MAX_PERSIST_CTAS = 1024
#: Words one token's persistent selection takes past the scores: its
#: histograms, two counts per CTA and its barrier.
PERSIST_TOKEN_WORDS = PERSIST_HIST_WORDS + 2 * MAX_PERSIST_CTAS + 1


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
    # Different layers select different pages with the same row lengths.
    # Use an identity token so the decode cache retains no step tensors.
    _decode_step: object = field(default_factory=object, init=False, repr=False, compare=False)

    def bind_decode_csr(self, meta, indices: torch.Tensor) -> None:
        """Publish one full selection to TKV on a fresh, layer-local decode meta.

        The caller enqueues score_select into indices before attention on
        this stream. Row slices with absolute offsets must use the normal
        metadata builder. A new plan owns a fresh decode work-list key.
        """
        if (
            meta.seq_lens is not self.seq_lens
            or indices.dtype != torch.int32
            or indices.device != self.indptr.device
            or indices.ndim != 1
            or not indices.is_contiguous()
            or indices.numel() < self.num_tokens * (self.k + 1)
        ):
            raise ValueError("expected the full sparse plan and its int32 page indices")
        meta._tq_indptr = self.indptr
        meta._tq_indices = indices
        meta._tq_lpl = self.last_page_len
        meta._tq_sparse_step = (self._decode_step, self.num_tokens, self.page_size)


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
    """Returns tokens per sequence sharing a key tile during scoring.

    A step groups a sequence's tokens up to ``MAX_STAGED_ROWS // heads``
    (e.g. up to 16 tokens at ``heads = 4``), so speculative verify steps
    (``M = 2..16``) read each key tile once across the whole verify block
    instead of splitting into multiple groups while the non-cooperative
    selection kernel still selects every token in parallel.
    """
    heads = max(1, int(heads))
    widest = max(1, MAX_STAGED_ROWS // heads)
    if torch.device(device).type != "cuda" or widest == 1:
        return 1
    index = torch.device(device).index
    sms = _sm_count(torch.cuda.current_device() if index is None else index)
    num_tokens = int(num_tokens)
    if num_tokens > sms:
        return widest
    return max(1, min(widest, num_tokens))


def max_groups(num_tokens: int, num_rows: int, group: int) -> int:
    """Return the upper bound on groups in the plan."""
    num_tokens = int(num_tokens)
    if group <= 1:
        return num_tokens
    group = int(group)
    return min(num_tokens, (num_tokens + int(num_rows) * (group - 1)) // group)


def plan_sparse_index(
    cu_seqlens_q: torch.Tensor,
    seq_lens: torch.Tensor,
    buffers: SparseIndexBuffers,
    *,
    num_tokens: int,
    group: int = 1,
    held: torch.Tensor | None = None,
    live: torch.Tensor | None = None,
) -> SparseIndexPlan:
    """Plans per-token sparse index geometry for one step.

    ``live`` ``(num_tokens,)``: the columns each token scores, in place of the
    complete pages its position sees (a column-mapped step counts its mapped
    columns). The CSR geometry still follows the pages.
    """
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
    else:
        _plan_reference(cu_seqlens_q, seq_lens, plan, held)
    if live is not None:
        plan.live.copy_(live[:num_tokens])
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
    unit: int = 1,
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
    ``chunks`` overrides the device's count. ``unit``: columns per selected unit
    (``k`` counts units; a materialised row holds one score per unit).
    """
    t, k, unit = int(num_tokens), int(k), max(1, int(unit))
    if t <= 0:
        return 0
    groups = -(-t // max(1, int(group)))
    span = MIN_INDEX_CHUNK_PER_K * k * unit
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
        whole = t * -(-int(width) // unit)
        if whole <= stream or groups * most < resident:
            # A long row's cooperative persistent selection keeps its histograms
            # and per-CTA counts past the scores (TqIndexScoreArgs.persist >= 2).
            # When groups * 2 > resident only single-CTA persist can run, which
            # never touches the global histogram scratch.
            if unit == 1 and int(width) > 2 * k and (resident == 0 or groups * 2 <= resident):
                whole += t * PERSIST_TOKEN_WORDS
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
    key_group: int = 32,
    unit: int = 1,
    col_map: torch.Tensor | None = None,
    map_block: int = 1,
    round_bf16: bool = False,
    key_rope_freqs: tuple[torch.Tensor, int] | None = None,
) -> None:
    """Scores and selects sparse index pages for each token.

    ``workspace`` is any contiguous 4-byte tensor (see :func:`score_workspace_numel`):
    rows that fit it whole are scored into it, wider ones are streamed through it,
    so it never has to grow with the context.

    ``keys`` are bf16 ``(pages, dim)``, or uint8 packed FP4 slots ``(pages, bytes)``:
    ``dim / 2`` E2M1 code bytes (even channel in the low nibble) then
    ``dim / key_group`` UE8M0 scale bytes, as DeepSeek V4 and V4.1 store index
    keys (already rotated), or int8 slots (:func:`store_index_keys`, already
    rotated): the queries then take the same Hadamard. ``unit`` selects the best ``k`` runs of ``unit``
    columns instead of columns: a unit scores as its best live column, the one
    holding the token's last live column always ranks first, and ``ids_out``
    names units (V4.1's candidate blocks). ``col_map`` ``(tokens, M)`` int32 hands
    each token its own columns: its column ``w`` is block-table column
    ``col_map[t, w // map_block] * map_block + w % map_block``, the plan's
    ``live`` counts mapped columns, and ``ids_out`` holds block-table columns
    (a token restricted to candidate blocks; one token per group).
    ``round_bf16`` rounds each head's dot, its weighted ReLU and the head sum to
    bf16, the boundaries DeepSeek V4's indexer was trained with.

    ``key_rope_freqs`` is ``(inv_freq, stride)``: the key RoPE computed in the
    kernel instead of read from ``key_rope`` tables, column ``w`` at position
    ``w * stride``, matching tables built as ``cos(torch.outer(t, inv_freq))`` in
    the query tables' dtype (:func:`key_rope_tables`) to within a rounding of
    the rarely different last bit. It needs ``query_rope`` and excludes ``key_rope``.
    """
    if key_rope_freqs is not None:
        if key_rope is not None:
            raise ValueError("score_select: key_rope_freqs replaces key_rope; pass one")
        if query_rope is None:
            raise ValueError("score_select: key_rope_freqs takes its dtype from query_rope")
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
        key_freq = None
        stride = 1
        if key_rope_freqs is not None:
            key_freq, stride = key_rope_freqs[0].float().contiguous(), int(key_rope_freqs[1])
            rot = 2 * int(key_freq.shape[0])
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
                col_map,
                key_freq,
            ],
            scale=scale,
            rot=rot,
            k=plan.k,
            group=plan.group,
            key_group=key_group,
            unit=unit,
            map_block=map_block,
            round_bf16=round_bf16,
            key_pos_stride=stride,
        )
        return
    if key_rope_freqs is not None:
        key_rope = key_rope_tables(
            key_rope_freqs[0], key_rope_freqs[1], block_table.shape[1], query_rope[0].dtype
        )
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
        key_group=key_group,
        unit=unit,
        col_map=col_map,
        map_block=map_block,
        round_bf16=round_bf16,
    )


def key_rope_tables(
    inv_freq: torch.Tensor, stride: int, width: int, dtype: torch.dtype
) -> tuple[torch.Tensor, torch.Tensor]:
    """The ``(width, rot)`` key tables ``key_rope_freqs`` stands for: column ``w``
    at position ``w * stride``, NeoX halves, as a model's RoPE cache builds them."""
    t = torch.arange(int(width), dtype=torch.float32, device=inv_freq.device) * int(stride)
    freqs = torch.outer(t, inv_freq.float())
    emb = torch.cat((freqs, freqs), dim=-1)
    return emb.cos().to(dtype), emb.sin().to(dtype)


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
    key_group: int = 32,
    col_map=None,
    map_block: int = 1,
    round_bf16: bool = False,
) -> torch.Tensor:
    "Computes one token's scores over its live index columns."
    row = int(plan.row_of[token])
    width = int(block_table.shape[1]) if col_map is None else int(col_map.shape[1]) * int(map_block)
    live = min(int(plan.live[token]), width)
    cols = _mapped_columns(token, live, col_map, map_block, q.device)
    pages = block_table[row].long().index_select(0, cols).clamp(0, keys.shape[0] - 1)
    k = keys.index_select(0, pages)
    if k.dtype == torch.uint8:
        k = _fp4_keys(k, q.shape[-1], key_group)
    elif k.dtype == torch.int8:
        k = _s8_keys(k)
    elif k.dtype == torch.float8_e4m3fn:
        k = _fp8_keys(k, q.shape[-1], key_group)
    else:
        k = k.float()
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
    if keys.dtype == torch.int8:
        qt = fwht(qt).to(torch.bfloat16).float()
    dots = qt @ k.T
    if round_bf16:
        dots = dots.to(torch.bfloat16).float()
    dots = torch.relu(dots)
    if head_weights is not None:
        dots = dots * head_weights[token].float().unsqueeze(1)
    if round_bf16:
        dots = dots.to(torch.bfloat16).float()
    out = dots.sum(0) * scale
    return out.to(torch.bfloat16).float() if round_bf16 else out


def _mapped_columns(token, live, col_map, map_block, device) -> torch.Tensor:
    w = torch.arange(live, device=device)
    if col_map is None:
        return w
    blocks = col_map[token].long().index_select(0, w // map_block)
    return blocks * map_block + w % map_block


def _fp4_keys(slots: torch.Tensor, dim: int, group: int) -> torch.Tensor:
    """FP32 keys from packed FP4 slots: E2M1 codes, then UE8M0 group scales."""
    from tkv.latent.quant import E2M1_MAGNITUDES

    raw = slots[:, : dim // 2].long()
    codes = torch.stack((raw & 15, raw >> 4), dim=-1).flatten(-2)
    mags = torch.tensor(E2M1_MAGNITUDES, dtype=torch.float32, device=slots.device)[codes & 7]
    v = torch.where(codes & 8 != 0, -mags, mags)
    exp = slots[:, dim // 2 : dim // 2 + dim // group].to(torch.int32) << 23
    scale = exp.view(torch.float32)
    return (v.unflatten(-1, (-1, group)) * scale.unsqueeze(-1)).flatten(-2)


#: Bytes of one int8 index-key slot: 128 codes, then a float32 scale per
#: :data:`INDEX_KEY_GROUP` channels.
INDEX_KEY_DIM = 128
INDEX_KEY_GROUP = 32
INDEX_KEY_SLOT_BYTES = INDEX_KEY_DIM + 4 * (INDEX_KEY_DIM // INDEX_KEY_GROUP)


def index_key_store(num_pages: int, device: torch.device) -> torch.Tensor:
    """An int8 index-key store of ``num_pages`` slots (:func:`store_index_keys`)."""
    return torch.zeros((int(num_pages), INDEX_KEY_SLOT_BYTES), dtype=torch.int8, device=device)


def store_index_keys(
    rows: torch.Tensor,
    pages: torch.Tensor,
    out: torch.Tensor,
    *,
    positions: torch.Tensor | None = None,
    inv_freq: torch.Tensor | None = None,
    rope: tuple[torch.Tensor, torch.Tensor] | None = None,
    rope_bf16: bool = False,
) -> None:
    """Writes pooled index keys ``rows`` (bf16 ``(n, 128)``) into int8 slots
    ``out[pages]`` for :func:`score_select`.

    Each key is rotated (NeoX halves) as the score kernel rotates a bf16 key and
    rounded to bf16, at ``positions[r] * inv_freq`` (cosine and sine rounded to
    bf16 when ``rope_bf16``, as a bf16 table holds them) or by per-row tables
    ``rope = (cos, sin)`` ``(n, rot)``; then through the normalised 128-point
    Hadamard, which spreads an outlier channel over the head before the
    rounding, and rounded to nearest per :data:`INDEX_KEY_GROUP` channels on a
    symmetric absmax scale. A page outside ``out`` is skipped.
    """
    if rope is not None and inv_freq is not None:
        raise ValueError("store_index_keys: pass inv_freq or rope tables, not both")
    rot = 2 * int(inv_freq.shape[0]) if inv_freq is not None else 0
    if rope is not None:
        rot = int(rope[0].shape[-1])
    if rows.is_cuda:
        from tkv.kernels.cuda_sparse_topk import tq_sparse_index_key_store

        cos, sin = rope if rope is not None else (None, None)
        tq_sparse_index_key_store(
            [
                rows,
                pages,
                out,
                positions,
                inv_freq.float().contiguous() if inv_freq is not None else None,
                cos,
                sin,
            ],
            rot=rot,
            rope_bf16=rope_bf16,
        )
        return
    x = rows.float()
    if inv_freq is not None:
        ang = positions.float().unsqueeze(1) * inv_freq.float().unsqueeze(0)
        emb = torch.cat((ang, ang), -1)
        cos, sin = emb.cos(), emb.sin()
        if rope_bf16:
            cos, sin = cos.bfloat16().float(), sin.bfloat16().float()
        rope = (cos, sin)
    if rope is not None:
        x = _rotate(x, rope[0].float(), rope[1].float(), rot).bfloat16().float()
    out_rows = _s8_slots(fwht(x))
    keep = (pages >= 0) & (pages < out.shape[0])
    out[pages[keep].long()] = out_rows[keep]


def write_pool_store_index_keys(
    raw_keys: torch.Tensor,
    slots: torch.Tensor,
    index_view: torch.Tensor,
    norm_weight: torch.Tensor,
    out: torch.Tensor,
    *,
    eps: float = 1e-6,
    positions: torch.Tensor | None = None,
    inv_freq: torch.Tensor | None = None,
    rope: tuple[torch.Tensor, torch.Tensor] | None = None,
    rope_bf16: bool = False,
) -> None:
    """Fused write + page-pool + RMSNorm + RoPE + Hadamard + int8 store.

    Writes ``raw_keys`` (bf16 ``(n, 128)``) into ``index_view`` at ``slots``
    (distinct pages across ``n`` rows, as in ``M = 1`` decode), averages each
    written page over ``index_view.shape[1]``, applies RMSNorm with folded fp32
    weight ``norm_weight``, and stores the rotated int8 key into ``out[page]``.
    """
    import struct

    if rope is not None and inv_freq is not None:
        raise ValueError("write_pool_store_index_keys: pass inv_freq or rope tables, not both")
    rot = 2 * int(inv_freq.shape[0]) if inv_freq is not None else 0
    if rope is not None:
        rot = int(rope[0].shape[-1])
    if raw_keys.is_cuda:
        from tkv.kernels.cuda_sparse_topk import tq_sparse_index_key_store

        cos, sin = rope if rope is not None else (None, None)
        eps_bits = struct.unpack("<I", struct.pack("<f", float(eps)))[0]
        tq_sparse_index_key_store(
            [
                raw_keys,
                None,
                out,
                positions,
                inv_freq.float().contiguous() if inv_freq is not None else None,
                cos,
                sin,
                index_view,
                slots,
                norm_weight,
            ],
            rot=rot,
            rope_bf16=rope_bf16,
            eps_bits=eps_bits,
        )
        return
    ratio = int(index_view.shape[1])
    index_view.view(-1, index_view.shape[-1]).index_copy_(0, slots.long(), raw_keys)
    pages = slots.long().div(ratio, rounding_mode="floor")
    pooled = index_view.index_select(0, pages).mean(1, dtype=torch.float32).to(index_view.dtype)
    pf = pooled.float()
    rstd = torch.rsqrt((pf * pf).mean(-1, keepdim=True) + float(eps))
    normed = (pf * rstd * norm_weight.float()).to(index_view.dtype)
    store_index_keys(
        normed,
        pages.to(torch.int32),
        out,
        positions=positions,
        inv_freq=inv_freq,
        rope=rope,
        rope_bf16=rope_bf16,
    )


def _s8_slots(x: torch.Tensor) -> torch.Tensor:
    g = x.unflatten(-1, (-1, INDEX_KEY_GROUP))
    amax = g.abs().amax(-1, keepdim=True)
    inv = torch.where(amax > 0, 127.0 / amax, torch.zeros_like(amax))
    codes = torch.round(g * inv).clamp(-127, 127).to(torch.int8).flatten(-2)
    scales = (amax / 127.0).squeeze(-1).contiguous().view(torch.int8)
    return torch.cat((codes, scales), -1)


def _fp8_keys(slots: torch.Tensor, dim: int, group: int) -> torch.Tensor:
    """FP32 keys from float8_e4m3fn slots (D code bytes + D/group fp32 scales)."""
    codes = slots[:, :dim].float()
    n_scales = dim // group
    scales = slots[:, dim : dim + 4 * n_scales].contiguous().view(torch.uint8).view(torch.float32)
    return (codes.unflatten(-1, (-1, group)) * scales.unsqueeze(-1)).flatten(-2)


def _s8_keys(slots: torch.Tensor) -> torch.Tensor:
    """FP32 keys from int8 slots (:func:`store_index_keys`), in the Hadamard basis."""
    codes = slots[:, :INDEX_KEY_DIM].float()
    scales = slots[:, INDEX_KEY_DIM:INDEX_KEY_SLOT_BYTES].contiguous().view(torch.float32)
    return (codes.unflatten(-1, (-1, INDEX_KEY_GROUP)) * scales.unsqueeze(-1)).flatten(-2)


def _unit_scores(s: torch.Tensor, unit: int) -> torch.Tensor:
    """Each unit's best column; the unit holding the last live column ranks first."""
    if unit == 1:
        return s
    pad = torch.nn.functional.pad(s, (0, -s.numel() % unit), value=-torch.inf)
    best = pad.unflatten(0, (-1, unit)).amax(-1)
    best[-1] = torch.inf
    return best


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
    key_group=32,
    unit=1,
    col_map=None,
    map_block=1,
    round_bf16=False,
) -> None:
    k = plan.k
    width = int(block_table.shape[1])
    cols = width if col_map is None else int(col_map.shape[1]) * int(map_block)
    for t in range(plan.num_tokens):
        row = int(plan.row_of[t])
        live = int(plan.live[t])
        # The kernel's table live width: columns past the table do not exist,
        # and a page the plan still reserves for one reads the last column.
        table_live = min(live, cols)
        if ids_in is not None:
            h = ids_in[t]
            chosen = h[(h >= 0) & (h < live)]
        elif -(-table_live // unit) <= k:
            chosen = torch.arange(min(-(-live // unit), k), device=q.device)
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
                key_group=key_group,
                col_map=col_map,
                map_block=map_block,
                round_bf16=round_bf16,
            )
            s = _unit_scores(s, unit)
            ids = sparse_topk_ids(s.unsqueeze(0), k=k, order="index")[0]
            chosen = ids[ids >= 0]
        if col_map is not None:
            chosen = _mapped_columns(t, cols, col_map, map_block, q.device).index_select(
                0, chosen.long()
            )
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


def build_union_pages(
    selected_ids: torch.Tensor,
    block_table: torch.Tensor,
    seq_len: torch.Tensor,
    *,
    page_size: int,
    union_pages: torch.Tensor | None = None,
    page_token_mask: torch.Tensor | None = None,
    indptr: torch.Tensor | None = None,
    last_page_len: torch.Tensor | None = None,
    num_union: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    """Build the sorted union page list and per-page 16-bit token mask for a verify block.

    Merges ``selected_ids`` ``(M, K)`` (ascending int64 block-table columns per verify
    token, ``-1`` padded, ``1 <= M <= 16``) and appends the frontier pages containing
    the ``M`` verify tokens in ascending order so packed causal verify with
    ``page_token_mask`` matches per-token sparse decode identically.
    """
    m, k = int(selected_ids.shape[0]), int(selected_ids.shape[1])
    dev = selected_ids.device
    max_fp = (m + int(page_size) - 1) // int(page_size) + 1
    max_union = max(1, m * k + max_fp)
    if union_pages is None:
        union_pages = torch.empty(max_union, dtype=torch.int32, device=dev)
    if page_token_mask is None:
        page_token_mask = torch.empty(union_pages.shape[0], dtype=torch.int16, device=dev)
    if indptr is None:
        indptr = torch.empty(2, dtype=torch.int32, device=dev)
    if last_page_len is None:
        last_page_len = torch.empty(1, dtype=torch.int32, device=dev)
    if num_union is None:
        num_union = torch.empty(1, dtype=torch.int32, device=dev)
    if selected_ids.is_cuda:
        from tkv.kernels.cuda_sparse_topk import tq_build_union_pages

        tq_build_union_pages(
            selected_ids,
            block_table,
            seq_len,
            union_pages,
            page_token_mask,
            indptr,
            last_page_len,
            num_union,
            page_size=int(page_size),
        )
        return union_pages, page_token_mask, indptr, last_page_len, num_union
    _build_union_pages_reference(
        selected_ids,
        block_table,
        seq_len,
        union_pages,
        page_token_mask,
        indptr,
        last_page_len,
        num_union,
        int(page_size),
    )
    return union_pages, page_token_mask, indptr, last_page_len, num_union


def _build_union_pages_reference(
    selected_ids: torch.Tensor,
    block_table: torch.Tensor,
    seq_len: torch.Tensor,
    union_pages: torch.Tensor,
    page_token_mask: torch.Tensor,
    indptr: torch.Tensor,
    last_page_len: torch.Tensor,
    num_union: torch.Tensor,
    page_size: int,
) -> None:
    m, k = int(selected_ids.shape[0]), int(selected_ids.shape[1])
    width = int(block_table.shape[1])
    seq = max(1, int(seq_len[0]))
    first_pos = max(0, seq - m)
    last_pos = seq - 1
    first_fp = first_pos // page_size
    last_fp = last_pos // page_size
    n_fp = last_fp - first_fp + 1

    pre_masks: dict[int, int] = {}
    fp_masks = [0] * n_fp
    for r in range(m):
        vis = max(1, seq - m + 1 + r)
        live_r, tail_r = divmod(vis, page_size)
        if tail_r > 0 and first_fp <= live_r <= last_fp:
            fp_masks[live_r - first_fp] |= 1 << r
        for j in range(k):
            col = int(selected_ids[r, j])
            if col < 0:
                continue
            if col < first_fp:
                pre_masks[col] = pre_masks.get(col, 0) | (1 << r)
            elif first_fp <= col <= last_fp:
                fp_masks[col - first_fp] |= 1 << r

    max_u = int(union_pages.shape[0])
    pre_cols = sorted(pre_masks.keys())[: max(0, max_u - n_fp)]
    u = 0
    for col in pre_cols:
        union_pages[u] = int(block_table[0, min(col, width - 1)])
        page_token_mask[u] = pre_masks[col] if pre_masks[col] < 32768 else pre_masks[col] - 65536
        u += 1
    for f in range(n_fp):
        if u >= max_u:
            break
        col = first_fp + f
        union_pages[u] = int(block_table[0, min(col, width - 1)])
        mv = fp_masks[f]
        page_token_mask[u] = mv if mv < 32768 else mv - 65536
        u += 1
    indptr[0] = 0
    indptr[1] = u
    num_union[0] = u
    last_page_len[0] = (seq - 1) % page_size + 1


__all__ = [
    "MAX_INDEX_DIM",
    "MAX_STAGED_ROWS",
    "SparseIndexBuffers",
    "SparseIndexCsr",
    "SparseIndexPlan",
    "build_union_pages",
    "index_group_size",
    "max_groups",
    "plan_sparse_index",
    "reference_scores",
    "score_select",
    "score_workspace_numel",
    "INDEX_KEY_SLOT_BYTES",
    "index_key_store",
    "store_index_keys",
    "write_pool_store_index_keys",
]
