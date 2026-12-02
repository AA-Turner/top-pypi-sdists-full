# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"A slot-keyed ring for caches with small page sizes."

from __future__ import annotations

import math
from dataclasses import dataclass

import torch

from tkv.kernels.loaders.ring import CHUNK, MAP, RingLayer, S8Ring, chunks_per_lane

try:
    import triton
    import triton.language as tl

    from tkv.kernels.loaders.ring import _invalidate, _stage_tag, _token_row, stage_jit
except ImportError:  # pragma: no cover - CPU-only installs
    triton = None

_SEARCH = 16
#: Steps a chunk stays live after a stage last found a window position in it.
GRACE = 8

if triton is not None:

    @triton.jit
    def _kept(
        i,
        ok,
        slot_ptr,
        cu_ptr,
        lens_ptr,
        b,
        page_size,
        w,
        SEARCH: tl.constexpr,
        BLOCK: tl.constexpr,
    ):
        _, pos, end, _q = _token_row(i, ok, cu_ptr, lens_ptr, b, SEARCH, BLOCK)
        slot = tl.load(slot_ptr + i, mask=ok, other=-1).to(tl.int64)
        live = ok & (slot >= page_size)
        return slot, live, live & (pos >= end - w)

    @stage_jit
    def _slots_refresh(
        cu_ptr,
        lens_ptr,
        bt_ptr,
        bt_stride,
        tag_ptr,
        expire_ptr,
        clock_ptr,
        page_size,
        rows,
        w,
        grace,
        W_PAD: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        """Mark live every chunk holding a position of this sequence's window."""
        seq = tl.program_id(0)
        end = tl.load(lens_ptr + seq).to(tl.int64)
        q = (tl.load(cu_ptr + seq + 1) - tl.load(cu_ptr + seq)).to(tl.int64)
        j = tl.arange(0, W_PAD)
        pos = end - w + j
        ok = (j < w) & (pos >= 0) & (q > 0)
        page = tl.load(bt_ptr + seq.to(tl.int64) * bt_stride + pos // page_size, mask=ok, other=0)
        slot = page.to(tl.int64) * page_size + pos % page_size
        live = ok & (slot >= page_size)
        loc = tl.load(tag_ptr + rows + (slot // C) % M, mask=live, other=-1)
        r = loc * C + slot % C
        t = tl.load(tag_ptr + r, mask=live & (loc >= 0), other=0)
        hit = live & (loc >= 0) & (t == (slot + 1).to(tl.int32))
        now = tl.load(clock_ptr)
        tl.atomic_max(expire_ptr + loc, tl.zeros_like(loc).to(tl.int64) + now + grace, mask=hit)

    @stage_jit
    def _slots_request(
        slot_ptr,
        cu_ptr,
        lens_ptr,
        tag_ptr,
        owner_ptr,
        req_ptr,
        expire_ptr,
        clock_ptr,
        n,
        b,
        page_size,
        rows,
        w,
        grace,
        BLOCK: tl.constexpr,
        SEARCH: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        "Clear rows for writes and request chunks for unserved slot chunks."
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        slot, live, keep = _kept(i, ok, slot_ptr, cu_ptr, lens_ptr, b, page_size, w, SEARCH, BLOCK)
        c = slot // C
        h = c % M
        loc = tl.load(tag_ptr + rows + h, mask=live, other=-1)
        held = live & (loc >= 0)
        r = loc * C + slot % C
        t_old = tl.load(tag_ptr + r, mask=held, other=0)
        tl.store(tag_ptr + r, tl.zeros_like(t_old), mask=held & (t_old == (slot + 1).to(tl.int32)))
        own = tl.load(owner_ptr + loc, mask=held, other=-1)
        need = keep & ((loc < 0) | (own != c))
        tl.atomic_max(req_ptr + h, i.to(tl.int64), mask=need)
        now = tl.load(clock_ptr)
        served = keep & (loc >= 0) & (own == c)
        tl.atomic_max(expire_ptr + loc, tl.zeros_like(loc).to(tl.int64) + now + grace, mask=served)

    @stage_jit
    def _slots_assign(
        slot_ptr,
        cu_ptr,
        lens_ptr,
        tag_ptr,
        owner_ptr,
        req_ptr,
        order_ptr,
        rank_ptr,
        expire_ptr,
        clock_ptr,
        n,
        b,
        page_size,
        rows,
        w,
        chunks,
        grace,
        BLOCK: tl.constexpr,
        SEARCH: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        "Assign ring chunks to winning slot-chunk bidders."
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        slot, _, keep = _kept(i, ok, slot_ptr, cu_ptr, lens_ptr, b, page_size, w, SEARCH, BLOCK)
        c = slot // C
        h = c % M
        win = keep & (tl.load(req_ptr + h, mask=keep, other=-1) == i.to(tl.int64))
        k = tl.atomic_add(
            rank_ptr + tl.zeros([BLOCK], dtype=tl.int32), tl.full([BLOCK], 1, tl.int64), mask=win
        )
        x = tl.load(order_ptr + k % chunks, mask=win, other=0)
        now = tl.load(clock_ptr)
        old = tl.load(owner_ptr + x, mask=win, other=-1)
        tl.atomic_cas(
            tag_ptr + rows + tl.where(win & (old >= 0), old % M, 0),
            tl.where(win & (old >= 0), x, -2).to(tl.int32),
            tl.full([BLOCK], -1, tl.int32),
        )
        cz = tl.arange(0, C)
        tl.store(
            tag_ptr + x[:, None] * C + cz[None, :],
            tl.zeros([BLOCK, C], dtype=tl.int32),
            mask=win[:, None],
        )
        tl.store(owner_ptr + x, c, mask=win)
        tl.store(expire_ptr + x, tl.zeros_like(x).to(tl.int64) + now + grace, mask=win)
        tl.store(tag_ptr + rows + h, x.to(tl.int32), mask=win)
        tl.store(req_ptr + h, tl.full([BLOCK], -1, tl.int64), mask=win)

    @stage_jit
    def _slots_claim(
        slot_ptr,
        cu_ptr,
        lens_ptr,
        tag_ptr,
        owner_ptr,
        claim_ptr,
        row_ptr,
        n,
        b,
        page_size,
        rows,
        w,
        BLOCK: tl.constexpr,
        SEARCH: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        """Each kept token whose slot chunk is served claims its row."""
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        slot, _, keep = _kept(i, ok, slot_ptr, cu_ptr, lens_ptr, b, page_size, w, SEARCH, BLOCK)
        c = slot // C
        loc = tl.load(tag_ptr + rows + c % M, mask=keep, other=-1)
        own = tl.load(owner_ptr + loc, mask=keep & (loc >= 0), other=-1)
        served = keep & (loc >= 0) & (own == c)
        row = tl.where(served, loc * C + slot % C, -1)
        tl.atomic_max(claim_ptr + row, i.to(tl.int64), mask=served)
        tl.store(row_ptr + i, row, mask=ok)


def slot_ring_chunks(w: int, seqs: int, drafts: int = 0, slack: int = 2) -> int:
    "Estimate ring chunks needed for concurrent sequence windows."
    per = int(w) + max(int(drafts), 0)
    need = math.ceil(int(slack) * max(1, int(seqs)) * per / CHUNK)
    return max(need, 2 * chunks_per_lane(int(w), int(drafts)))


@dataclass
class SlotRing:
    "Engine-wide state for a slot-keyed ring."

    w: int
    chunks: int
    tag: torch.Tensor  # (rows + MAP,) int32: tags, then the chunk map
    claim: torch.Tensor  # (rows,) int64
    owner: torch.Tensor  # (chunks,) int64: the slot chunk each ring chunk serves
    req: torch.Tensor  # (MAP,) int64: per-step bids, -1 between steps
    cursor: torch.Tensor  # (1,) int64: where round-robin reuse of idle chunks resumes
    rank: torch.Tensor  # (1,) int64: new chunks handed out this step
    key: torch.Tensor  # (chunks,) int64: the step's ranking key, scratch
    order: torch.Tensor  # (chunks,) int64: chunks in the order they are handed out
    ids: torch.Tensor  # (chunks,) int64: 0 .. chunks - 1
    expire: torch.Tensor  # (chunks,) int64: the step until which each chunk is live
    clock: torch.Tensor  # (1,) int64: stages so far
    drafts: int = 0

    @property
    def rows(self) -> int:
        return self.chunks * CHUNK

    @property
    def entries(self) -> int:
        return self.rows

    @classmethod
    def with_chunks(cls, *, w: int, chunks: int, device, drafts: int = 0) -> SlotRing:
        if w < 1:
            raise ValueError(f"ring: w ({w}) must be >= 1")
        if chunks < 1:
            raise ValueError(f"ring: chunks ({chunks}) must be >= 1")
        rows = int(chunks) * CHUNK
        tag = torch.zeros(rows + MAP, dtype=torch.int32, device=device)
        tag[rows:].fill_(-1)
        return cls(
            w=int(w),
            chunks=int(chunks),
            tag=tag,
            claim=torch.full((rows,), -1, dtype=torch.int64, device=device),
            owner=torch.full((int(chunks),), -1, dtype=torch.int64, device=device),
            req=torch.full((MAP,), -1, dtype=torch.int64, device=device),
            cursor=torch.zeros(1, dtype=torch.int64, device=device),
            rank=torch.zeros(1, dtype=torch.int64, device=device),
            key=torch.zeros(int(chunks), dtype=torch.int64, device=device),
            order=torch.zeros(int(chunks), dtype=torch.int64, device=device),
            ids=torch.arange(int(chunks), dtype=torch.int64, device=device),
            expire=torch.full((int(chunks),), -1, dtype=torch.int64, device=device),
            clock=torch.zeros(1, dtype=torch.int64, device=device),
            drafts=int(drafts),
        )

    @staticmethod
    def shared_bytes(chunks: int) -> int:
        """Bytes of :meth:`tensors` for ``chunks`` ring chunks."""
        rows = int(chunks) * CHUNK
        return (rows + MAP) * 4 + rows * 8 + 5 * int(chunks) * 8 + MAP * 8 + 3 * 8

    def layer(self, num_kv_heads: int, head_dim: int, device) -> RingLayer:
        return RingLayer(
            ring=self,
            q=torch.zeros(2, self.rows, num_kv_heads, head_dim, dtype=torch.int8, device=device),
            s=torch.zeros(2, self.rows, num_kv_heads, dtype=torch.float32, device=device),
        )

    bytes_per_row = staticmethod(S8Ring.bytes_per_row)

    def tensors(self) -> list[torch.Tensor]:
        return [
            self.tag,
            self.claim,
            self.owner,
            self.req,
            self.cursor,
            self.rank,
            self.key,
            self.order,
            self.ids,
            self.expire,
            self.clock,
        ]

    def reset(self) -> None:
        self.tag[: self.rows].zero_()
        self.tag[self.rows :].fill_(-1)
        self.owner.fill_(-1)
        self.cursor.zero_()
        self.rank.zero_()
        self.expire.fill_(-1)
        self.clock.zero_()

    held_rows = S8Ring.held_rows

    def stage_batch(
        self,
        slot_mapping: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        seq_lens: torch.Tensor,
        *,
        page_size: int,
        out: torch.Tensor,
        block_table: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Stage tokens in a slot-keyed ring, optionally using a block table to preserve window chunks."
        n = int(slot_mapping.shape[0])
        b = int(seq_lens.shape[0])
        dst = out[:n]
        if n == 0:
            return dst
        if b == 0:
            return dst.fill_(-1)
        if b >= 1 << _SEARCH:
            raise ValueError(f"ring: stage_batch searches below {1 << _SEARCH} sequences, got {b}")
        block = 256
        grid = (triton.cdiv(n, block),)
        common = dict(BLOCK=block, SEARCH=_SEARCH, C=CHUNK, M=MAP)
        ps = int(page_size)
        if block_table is not None:
            _slots_refresh[(b,)](
                cu_seqlens_q,
                seq_lens,
                block_table,
                int(block_table.stride(0)),
                self.tag,
                self.expire,
                self.clock,
                ps,
                self.rows,
                self.w,
                GRACE,
                W_PAD=1 << max(0, self.w - 1).bit_length(),
                C=CHUNK,
                M=MAP,
            )
        _slots_request[grid](
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            self.tag,
            self.owner,
            self.req,
            self.expire,
            self.clock,
            n,
            b,
            ps,
            self.rows,
            self.w,
            GRACE,
            **common,
        )
        # Rank the chunks: idle ones (live until before this step) first, in
        # circular order from the cursor, then the live ones by expiry.
        torch.maximum(self.expire, self.clock - 1, out=self.key)
        self.key.mul_(self.chunks).add_(torch.remainder(self.ids - self.cursor, self.chunks))
        self.order.copy_(torch.argsort(self.key))
        _slots_assign[grid](
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            self.tag,
            self.owner,
            self.req,
            self.order,
            self.rank,
            self.expire,
            self.clock,
            n,
            b,
            ps,
            self.rows,
            self.w,
            self.chunks,
            GRACE,
            **common,
        )
        _slots_claim[grid](
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            self.tag,
            self.owner,
            self.claim,
            dst,
            n,
            b,
            ps,
            self.rows,
            self.w,
            **common,
        )
        _stage_tag[grid](slot_mapping, self.tag, self.claim, dst, n, BLOCK=block)
        self.cursor.add_(self.rank).remainder_(self.chunks)
        self.rank.zero_()
        self.clock.add_(1)
        return dst

    def invalidate(self, slot_mapping: torch.Tensor) -> None:
        n = slot_mapping.numel()
        if n == 0:
            return
        block = 256
        _invalidate[(triton.cdiv(n, block),)](
            slot_mapping.reshape(-1), self.tag, n, self.rows, BLOCK=block, C=CHUNK, M=MAP
        )
