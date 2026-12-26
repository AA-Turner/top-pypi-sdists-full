# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Windowed s8 cache for recent sequence positions."

from __future__ import annotations

import inspect
from dataclasses import dataclass

import torch

try:
    import triton
    import triton.language as tl
except ImportError:  # pragma: no cover - CPU-only installs
    triton = None

#: Positions per chunk: a chunk is contiguous in slot space and in position
#: space when the page size is a multiple of it. The kernels compile it in.
CHUNK = 16
#: Map entries (a power of two). A chunk's entry is ``(slot // CHUNK) % MAP``;
#: two live chunks sharing one read each other's rows as misses, never wrongly.
MAP = 1 << 16

#: Bisection steps :meth:`S8Ring.stage_batch` takes over ``cu_seqlens_q``: one
#: build for any batch below ``2 ** _SEARCH`` sequences.
_SEARCH = 16

#: A page claim holds ``lane + CLAIM_BIAS``: 0 is no claim, and lane -1 (the
#: request was given none) is a claim like any other.
CLAIM_BIAS = 2


def chunks_per_lane(w: int, drafts: int = 0) -> int:
    "Return the number of chunks required per lane."
    span = int(w) + max(int(drafts) - 1, 0)
    return -(-(span - 1) // CHUNK) + 1


if triton is not None:

    def stage_jit(fn):
        "JIT-compile a kernel without specializing runtime arguments."
        runtime = [
            name
            for name, p in inspect.signature(fn).parameters.items()
            if "constexpr" not in str(p.annotation)
        ]
        return triton.jit(do_not_specialize=runtime, do_not_specialize_on_alignment=runtime)(fn)

    @triton.jit
    def _clear_and_claim(
        slot,
        pos,
        end,
        lane,
        live,
        ii,
        tag_ptr,
        claim_ptr,
        rows,
        w,
        k_chunks,
        lanes,
        BLOCK: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        "Clear stale slot data and claim its ring row."
        h = (slot // C) % M
        loc_old = tl.load(tag_ptr + rows + h, mask=live, other=-1)
        r_old = loc_old * C + slot % C
        held = live & (loc_old >= 0)
        t_old = tl.load(tag_ptr + r_old, mask=held, other=0)
        tag = (slot + 1).to(tl.int32)
        tl.store(tag_ptr + r_old, tl.zeros_like(t_old), mask=held & (t_old == tag))
        keep = live & (lane >= 0) & (lane < lanes) & (pos >= end - w)
        loc = lane * k_chunks + (pos // C) % k_chunks
        moved = keep & (loc_old != loc)
        tl.store(tag_ptr + rows + h, loc.to(tl.int32), mask=moved)
        cz = tl.arange(0, C)
        tl.store(
            tag_ptr + loc[:, None] * C + cz[None, :],
            tl.zeros([BLOCK, C], dtype=tl.int32),
            mask=moved[:, None],
        )
        row = tl.where(keep, loc * C + slot % C, -1)
        tl.atomic_max(claim_ptr + row, ii, mask=keep)
        return row

    @stage_jit
    def _stage_claim(
        slot_ptr,
        pos_ptr,
        end_ptr,
        lane_ptr,
        tag_ptr,
        claim_ptr,
        row_ptr,
        n,
        rows,
        w,
        k_chunks,
        lanes,
        HAS_LANE: tl.constexpr,
        BLOCK: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        slot = tl.load(slot_ptr + i, mask=ok, other=-1).to(tl.int64)
        pos = tl.load(pos_ptr + i, mask=ok, other=0).to(tl.int64)
        end = tl.load(end_ptr + i, mask=ok, other=0).to(tl.int64)
        if HAS_LANE:
            lane = tl.load(lane_ptr + i, mask=ok, other=-1).to(tl.int64)
        else:
            lane = tl.zeros([BLOCK], dtype=tl.int64)
        row = _clear_and_claim(
            slot,
            pos,
            end,
            lane,
            ok & (slot >= 0),
            i.to(tl.int64),
            tag_ptr,
            claim_ptr,
            rows,
            w,
            k_chunks,
            lanes,
            BLOCK,
            C,
            M,
        )
        tl.store(row_ptr + i, row, mask=ok)

    @stage_jit
    def _stage_tag(slot_ptr, tag_ptr, claim_ptr, row_ptr, n, BLOCK: tl.constexpr):
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        row = tl.load(row_ptr + i, mask=ok, other=-1)
        kept = ok & (row >= 0)
        win = tl.load(claim_ptr + row, mask=kept, other=-1) == i.to(tl.int64)
        slot = tl.load(slot_ptr + i, mask=kept, other=-1).to(tl.int64)
        tl.store(tag_ptr + row, (slot + 1).to(tl.int32), mask=kept & win)
        tl.store(row_ptr + i, tl.where(kept & win, row, -1), mask=ok)
        # The winner hands its claim back, so the next step starts from -1
        # without a fill. A loser that reads after this reads -1, which is not
        # its index either.
        tl.store(claim_ptr + row, tl.full([BLOCK], -1, tl.int64), mask=kept & win)

    @triton.jit
    def _token_row(i, ok, cu_ptr, lens_ptr, b, SEARCH: tl.constexpr, BLOCK: tl.constexpr):
        """Each flat token's sequence (a search of ``cu_seqlens_q``), its
        position, its sequence's end after the step and query length."""
        ii = i.to(tl.int64)
        lo = tl.zeros([BLOCK], dtype=tl.int32)
        hi = tl.zeros([BLOCK], dtype=tl.int32) + b
        for _ in tl.static_range(SEARCH):
            go = lo < hi
            mid = (lo + hi) // 2
            e = tl.load(cu_ptr + 1 + mid, mask=ok & go, other=0).to(tl.int64)
            right = go & (e <= ii)
            lo = tl.where(right, mid + 1, lo)
            hi = tl.where(go & (e > ii), mid, hi)
        r = tl.minimum(lo, b - 1)
        end_q = tl.load(cu_ptr + 1 + r, mask=ok, other=0).to(tl.int64)
        beg_q = tl.load(cu_ptr + r, mask=ok, other=0).to(tl.int64)
        end = tl.load(lens_ptr + r, mask=ok, other=0).to(tl.int64)
        return r, end - end_q + ii, end, end_q - beg_q

    @stage_jit
    def _lanes_inherit(
        cu_ptr,
        lens_ptr,
        bt_ptr,
        bt_stride,
        rec_ptr,
        tag_ptr,
        inh_ptr,
        key_ptr,
        b,
        page_size,
        rows,
        lanes,
        k_chunks,
        RB: tl.constexpr,
        L_PAD: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        "Determine the lane each batch row inherits from prior records."
        rb = tl.program_id(0) * RB + tl.arange(0, RB)
        okb = rb < b
        end_b = tl.load(lens_ptr + rb, mask=okb, other=0).to(tl.int64)
        q_b = (
            tl.load(cu_ptr + 1 + rb, mask=okb, other=0) - tl.load(cu_ptr + rb, mask=okb, other=0)
        ).to(tl.int64)
        start_b = end_b - q_b
        rl = tl.arange(0, L_PAD)
        okl = rl < lanes
        lp = tl.load(rec_ptr + rl, mask=okl, other=-1).to(tl.int64)
        ls = tl.load(rec_ptr + lanes + rl, mask=okl, other=-1).to(tl.int64)
        # Inherit: the lane whose recorded slot is this sequence's own slot at
        # the recorded position, the latest such record on a tie.
        cand = okb[:, None] & okl[None, :] & (lp[None, :] >= 0) & (lp[None, :] < start_b[:, None])
        pg = tl.load(
            bt_ptr + rb[:, None].to(tl.int64) * bt_stride + lp[None, :] // page_size,
            mask=cand,
            other=0,
        ).to(tl.int64)
        match = cand & (pg * page_size + lp[None, :] % page_size == ls[None, :])
        # A record is live only while the chunk map still sends its slot to the
        # record's lane. A finished sequence's record outlives it, and once its
        # pages are reused at the same block index by a sequence on another lane
        # it names that sequence's own position and slot: a tie the
        # latest-position rule cannot break, or a later position that would win
        # it. That sequence's stage moved the slot's map entry to its own lane
        # when it took the slot, so the map tells the two apart. (An
        # invalidated slot keeps its map entry: the owner keeps its lane.)
        loc = tl.load(tag_ptr + rows + (ls[None, :] // C) % M, mask=match, other=-1).to(tl.int64)
        match = match & (loc >= 0) & (loc // k_chunks == rl[None, :])
        score = tl.where(match, lp[None, :], -1)
        best = tl.max(score, axis=1)
        pick = tl.where(match & (score == best[:, None]), rl[None, :], L_PAD)
        inh = tl.where(best >= 0, tl.min(pick, axis=1), -1)
        key = start_b * (1 << 20) + ((1 << 20) - 1 - rb)
        tl.atomic_max(key_ptr + inh, key, mask=okb & (inh >= 0))
        tl.store(inh_ptr + rb, inh.to(tl.int32), mask=okb)

    @stage_jit
    def _lanes_assign(
        cu_ptr,
        lens_ptr,
        inh_ptr,
        key_ptr,
        used_ptr,
        flist_ptr,
        lane_ptr,
        b,
        lanes,
        B_PAD: tl.constexpr,
        L_PAD: tl.constexpr,
    ):
        "Assign inherited or available lanes to active batch rows."
        rb = tl.arange(0, B_PAD)
        okb = rb < b
        end_b = tl.load(lens_ptr + rb, mask=okb, other=0).to(tl.int64)
        q_b = (
            tl.load(cu_ptr + 1 + rb, mask=okb, other=0) - tl.load(cu_ptr + rb, mask=okb, other=0)
        ).to(tl.int64)
        start_b = end_b - q_b
        active = okb & (q_b > 0)
        rl = tl.arange(0, L_PAD)
        okl = rl < lanes
        inh = tl.load(inh_ptr + rb, mask=okb, other=-1).to(tl.int64)
        key = start_b * (1 << 20) + ((1 << 20) - 1 - rb)
        won = tl.load(key_ptr + inh, mask=okb & (inh >= 0), other=-1) == key
        lane_b = tl.where(won & (inh >= 0), inh, -1)
        tl.store(used_ptr + lane_b, tl.full([B_PAD], 1, tl.int32), mask=lane_b >= 0)
        tl.debug_barrier()
        used = tl.load(used_ptr + rl, mask=okl, other=1)
        free = okl & (used == 0)
        frank = tl.cumsum(free.to(tl.int32), axis=0) - 1
        n_free = tl.sum(free.to(tl.int32), axis=0)
        tl.store(flist_ptr + frank, rl.to(tl.int32), mask=free)
        tl.debug_barrier()
        need = active & (lane_b < 0)
        rank = tl.cumsum(need.to(tl.int32), axis=0) - 1
        got = need & (rank < n_free)
        newl = tl.load(flist_ptr + rank, mask=got, other=-1).to(tl.int64)
        lane_b = tl.where(need, newl, lane_b)
        tl.store(lane_ptr + rb, tl.where(active, lane_b, -1).to(tl.int32), mask=okb)
        # Hand the scratch back cleared for the next step.
        tl.debug_barrier()
        tl.store(used_ptr + rl, tl.zeros([L_PAD], dtype=tl.int32), mask=okl)
        tl.store(key_ptr + rl, tl.full([L_PAD], -1, tl.int64), mask=okl)

    @stage_jit
    def _lanes_owned(
        cu_ptr,
        lens_ptr,
        bt_ptr,
        bt_stride,
        page_lane_ptr,
        page_claim_ptr,
        lane_ptr,
        b,
        page_size,
        BLOCK: tl.constexpr,
        BIAS: tl.constexpr,
    ):
        """Each batch row's lane, from the pages the engine's requests own.

        A claim on the page a row's first token lands on starts a request on
        the lane the engine gave it, once. Any other row continues a request
        this ring has staged, so the page of the token before it carries the
        lane that request wrote it with. No row is ever handed a lane here."""
        rb = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        okb = rb < b
        end = tl.load(lens_ptr + rb, mask=okb, other=0).to(tl.int64)
        q = (
            tl.load(cu_ptr + 1 + rb, mask=okb, other=0) - tl.load(cu_ptr + rb, mask=okb, other=0)
        ).to(tl.int64)
        start = end - q
        active = okb & (q > 0)
        line = rb.to(tl.int64) * bt_stride
        first = tl.load(bt_ptr + line + start // page_size, mask=active, other=0).to(tl.int64)
        claim = tl.load(page_claim_ptr + first, mask=active, other=0)
        cont = active & (start > 0)
        before = tl.load(
            bt_ptr + line + tl.maximum(start - 1, 0) // page_size, mask=cont, other=0
        ).to(tl.int64)
        kept = tl.load(page_lane_ptr + before, mask=cont, other=-1)
        claimed = active & (claim != 0)
        lane = tl.where(claimed, claim - BIAS, kept)
        tl.store(page_claim_ptr + first, tl.zeros_like(claim), mask=claimed)
        tl.store(lane_ptr + rb, tl.where(active, lane, -1).to(tl.int32), mask=okb)

    @stage_jit
    def _stage_batch_claim(
        slot_ptr,
        cu_ptr,
        lens_ptr,
        lane_ptr,
        tag_ptr,
        claim_ptr,
        row_ptr,
        n,
        b,
        page_size,
        rows,
        w,
        k_chunks,
        lanes,
        page_lane_ptr,
        HAS_BT: tl.constexpr,
        OWNED: tl.constexpr,
        BLOCK: tl.constexpr,
        SEARCH: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        "Stage ring rows using batch tensors and lane assignments."
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        r, pos, end, _ = _token_row(i, ok, cu_ptr, lens_ptr, b, SEARCH, BLOCK)
        if HAS_BT:
            lane = tl.load(lane_ptr + r, mask=ok, other=-1).to(tl.int64)
        else:
            lane = tl.where(r < lanes, r, -1).to(tl.int64)
        slot = tl.load(slot_ptr + i, mask=ok, other=-1).to(tl.int64)
        if OWNED:
            tl.store(
                page_lane_ptr + slot // page_size,
                lane.to(tl.int32),
                mask=ok & (slot >= page_size),
            )
        row = _clear_and_claim(
            slot,
            pos,
            end,
            lane,
            ok & (slot >= page_size),
            i.to(tl.int64),
            tag_ptr,
            claim_ptr,
            rows,
            w,
            k_chunks,
            lanes,
            BLOCK,
            C,
            M,
        )
        tl.store(row_ptr + i, row, mask=ok)

    @stage_jit
    def _stage_batch_tag(
        slot_ptr,
        cu_ptr,
        lens_ptr,
        rec_ptr,
        tag_ptr,
        claim_ptr,
        row_ptr,
        n,
        b,
        w,
        lane_rows,
        lanes,
        BLOCK: tl.constexpr,
        SEARCH: tl.constexpr,
    ):
        "Tag staged rows and record each sequence\u2019s lane metadata."
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        _, pos, end, q = _token_row(i, ok, cu_ptr, lens_ptr, b, SEARCH, BLOCK)
        row = tl.load(row_ptr + i, mask=ok, other=-1)
        kept = ok & (row >= 0)
        slot = tl.load(slot_ptr + i, mask=kept, other=-1).to(tl.int64)
        first = kept & (pos == tl.maximum(end - q, end - w))
        lane = row // lane_rows
        tl.store(rec_ptr + lane, pos.to(tl.int32), mask=first)
        tl.store(rec_ptr + lanes + lane, slot.to(tl.int32), mask=first)
        win = tl.load(claim_ptr + row, mask=kept, other=-1) == i.to(tl.int64)
        tl.store(tag_ptr + row, (slot + 1).to(tl.int32), mask=kept & win)
        tl.store(row_ptr + i, tl.where(kept & win, row, -1), mask=ok)
        tl.store(claim_ptr + row, tl.full([BLOCK], -1, tl.int64), mask=kept & win)

    @stage_jit
    def _invalidate(
        slot_ptr, tag_ptr, n, rows, BLOCK: tl.constexpr, C: tl.constexpr, M: tl.constexpr
    ):
        i = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = i < n
        slot = tl.load(slot_ptr + i, mask=ok, other=-1).to(tl.int64)
        live = ok & (slot >= 0)
        loc = tl.load(tag_ptr + rows + (slot // C) % M, mask=live, other=-1)
        held = live & (loc >= 0)
        r = loc * C + slot % C
        t_old = tl.load(tag_ptr + r, mask=held, other=0)
        tl.store(tag_ptr + r, tl.zeros_like(t_old), mask=held & (t_old == (slot + 1).to(tl.int32)))

    @stage_jit
    def _count_hits(
        cu_ptr,
        lens_ptr,
        bt_ptr,
        bt_stride,
        tag_ptr,
        out_ptr,
        page_size,
        rows,
        w,
        max_query,
        W_PAD: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        seq = tl.program_id(0)
        end = tl.load(lens_ptr + seq).to(tl.int64)
        q = (tl.load(cu_ptr + seq + 1) - tl.load(cu_ptr + seq)).to(tl.int64)
        j = tl.arange(0, W_PAD)
        pos = end - w + j
        ok = (j < w) & (pos >= 0) & (q > 0) & (q <= max_query)
        page = tl.load(bt_ptr + seq.to(tl.int64) * bt_stride + pos // page_size, mask=ok, other=0)
        slot = page.to(tl.int64) * page_size + pos % page_size
        live = ok & (slot >= page_size)
        loc = tl.load(tag_ptr + rows + (slot // C) % M, mask=live, other=-1)
        r = loc * C + slot % C
        t = tl.load(tag_ptr + r, mask=live & (loc >= 0), other=0)
        hit = live & (loc >= 0) & (t == (slot + 1).to(tl.int32))
        tl.atomic_add(out_ptr, tl.sum(hit.to(tl.int64), axis=0))
        tl.atomic_add(out_ptr + 1, tl.sum(live.to(tl.int64), axis=0))


def _pow2(n: int) -> int:
    return 1 << max(0, int(n) - 1).bit_length()


@dataclass
class S8Ring:
    """The engine-wide part: geometry, tags and map, lane records and the
    per-step claim scratch."""

    w: int
    lanes: int
    tag: torch.Tensor  # (rows + MAP,) int32: tags, then the chunk map
    claim: torch.Tensor  # (rows,) int64, per-step scratch
    lane_rec: torch.Tensor  # (2, lanes) int32: each lane's recorded position, slot
    #: (1 << _SEARCH,) int32: each batch row's lane this step, written by the
    #: lanes launch and read by the claim (one per batch row a stage serves).
    lane_of: torch.Tensor | None = None
    drafts: int = 0
    #: Per KV page, set by :meth:`own_pages`: the lane its last writer held, and
    #: the lane a starting request was given (:data:`CLAIM_BIAS`; consumed by
    #: the stage that writes the page first).
    page_lane: torch.Tensor | None = None
    page_claim: torch.Tensor | None = None

    def __post_init__(self):
        dev = self.tag.device
        if self.lane_of is None:
            self.lane_of = torch.full((1 << _SEARCH,), -1, dtype=torch.int32, device=dev)
        # Lane assignment scratch: each row's inherited lane, each lane's best
        # bid, and per lane a used flag then the free list.
        self.lane_inh = torch.full((1 << _SEARCH,), -1, dtype=torch.int32, device=dev)
        self.lane_key = torch.full((self.lanes,), -1, dtype=torch.int64, device=dev)
        self.lane_used = torch.zeros((2 * self.lanes,), dtype=torch.int32, device=dev)

    @property
    def k_chunks(self) -> int:
        return chunks_per_lane(self.w, self.drafts)

    @property
    def lane_rows(self) -> int:
        return self.k_chunks * CHUNK

    @property
    def rows(self) -> int:
        return self.lanes * self.lane_rows

    @property
    def entries(self) -> int:
        "Return the ring row count."
        return self.rows

    @classmethod
    def allocate(
        cls, *, w: int, max_seqs: int, device, drafts: int = 0, slack: int | None = None
    ) -> S8Ring:
        "Allocate a ring with one lane per concurrent sequence."
        del slack
        return cls.with_lanes(w=w, lanes=max(1, int(max_seqs)), device=device, drafts=drafts)

    @classmethod
    def with_lanes(cls, *, w: int, lanes: int, device, drafts: int = 0) -> S8Ring:
        if w < 1:
            raise ValueError(f"ring: w ({w}) must be >= 1")
        if lanes < 1:
            raise ValueError(f"ring: lanes ({lanes}) must be >= 1")
        if drafts < 0:
            raise ValueError(f"ring: drafts ({drafts}) must be >= 0")
        rows = int(lanes) * chunks_per_lane(w, drafts) * CHUNK
        tag = torch.zeros(rows + MAP, dtype=torch.int32, device=device)
        tag[rows:].fill_(-1)
        return cls(
            w=int(w),
            lanes=int(lanes),
            tag=tag,
            # -1 is "no claim"; every stage hands its claims back to -1.
            claim=torch.full((rows,), -1, dtype=torch.int64, device=device),
            lane_rec=torch.full((2, int(lanes)), -1, dtype=torch.int32, device=device),
            drafts=int(drafts),
        )

    @classmethod
    def with_rows(cls, *, w: int, entries: int, device) -> S8Ring:
        "Construct a ring with lanes derived from the row count."
        return cls.with_lanes(w=w, lanes=max(1, int(entries) // (2 * int(w))), device=device)

    def layer(self, num_kv_heads: int, head_dim: int, device) -> RingLayer:
        return RingLayer(
            ring=self,
            q=torch.zeros(2, self.rows, num_kv_heads, head_dim, dtype=torch.int8, device=device),
            s=torch.zeros(2, self.rows, num_kv_heads, dtype=torch.float32, device=device),
        )

    @staticmethod
    def lane_of_bytes(lanes: int = 0) -> int:
        "Return the byte size of lane-assignment scratch storage."
        return 2 * (1 << _SEARCH) * 4 + int(lanes) * (8 + 8)

    @staticmethod
    def bytes_per_row(num_kv_heads: int, head_dim: int) -> int:
        """One ring row of one layer: K and V, s8 codes plus an fp32 scale per head."""
        return 2 * num_kv_heads * (head_dim + 4)

    def bytes_per_layer(self, num_kv_heads: int, head_dim: int) -> int:
        """Exactly what :meth:`layer` allocates."""
        return self.rows * self.bytes_per_row(num_kv_heads, head_dim)

    def tensors(self) -> list[torch.Tensor]:
        "Return the engine-wide ring tensors."
        return [
            self.tag,
            self.claim,
            self.lane_rec,
            self.lane_of,
            self.lane_inh,
            self.lane_key,
            self.lane_used,
            *(t for t in (self.page_lane, self.page_claim) if t is not None),
        ]

    def own_pages(self, num_pages: int) -> None:
        """Take each request's lane from the engine instead of guessing it.

        A stage sees one call's rows. It cannot tell a finished request's lane
        from that of a live request the call leaves out (the other half of a
        split step, a prompt step beside waiting decodes), nor a request from
        another that shares its prefix. An engine that owns the lanes says which
        request holds which, through :meth:`claim_pages`, and a lane changes
        hands only there. Call before any graph captures a stage.
        """
        if self.page_lane is not None and self.page_lane.numel() == int(num_pages):
            # A graph may hold these addresses already.
            self.page_lane.fill_(-1)
            self.page_claim.zero_()
            return
        dev = self.tag.device
        self.page_lane = torch.full((int(num_pages),), -1, dtype=torch.int32, device=dev)
        self.page_claim = torch.zeros((int(num_pages),), dtype=torch.int32, device=dev)

    def claim_pages(self, pages: torch.Tensor, lanes: torch.Tensor) -> None:
        """Start a request on each lane at the page its next token lands on.

        ``lanes`` -1 starts it without one: it reads the codes and takes no
        other request's rows. Order it before the stage of that token."""
        if self.page_claim is None:
            raise RuntimeError("ring: claim_pages needs own_pages first")
        self.page_claim[pages.long()] = lanes.to(torch.int32) + CLAIM_BIAS

    def drop_claims(self, pages: torch.Tensor) -> None:
        """Withdraw claims whose request ended before a stage consumed them."""
        if self.page_claim is not None:
            self.page_claim[pages.long()] = 0

    def assign_lanes(
        self,
        cu_seqlens_q: torch.Tensor,
        seq_lens: torch.Tensor,
        block_table: torch.Tensor,
        *,
        page_size: int,
    ) -> torch.Tensor:
        """Write and return each batch row's lane under :meth:`own_pages`."""
        b = int(seq_lens.shape[0])
        block = 64
        _lanes_owned[(triton.cdiv(b, block),)](
            cu_seqlens_q,
            seq_lens,
            block_table,
            int(block_table.stride(0)),
            self.page_lane,
            self.page_claim,
            self.lane_of,
            b,
            int(page_size),
            BLOCK=block,
            BIAS=CLAIM_BIAS,
        )
        return self.lane_of[:b]

    def reset(self) -> None:
        "Clear all ring rows, mappings, and lane records."
        self.tag[: self.rows].zero_()
        self.tag[self.rows :].fill_(-1)
        self.lane_rec.fill_(-1)
        self.lane_key.fill_(-1)
        self.lane_used.zero_()
        if self.page_lane is not None:
            self.page_lane.fill_(-1)
            self.page_claim.zero_()

    def held_rows(self, slots: torch.Tensor) -> torch.Tensor:
        "Return the ring row holding each slot, or -1 if absent."
        s = slots.to(device=self.tag.device, dtype=torch.int64)
        loc = self.tag[self.rows + (s.clamp(min=0) // CHUNK) % MAP].long()
        row = loc * CHUNK + s.clamp(min=0) % CHUNK
        hit = (s >= 0) & (loc >= 0) & (self.tag[row.clamp(min=0)] == s + 1)
        return torch.where(hit, row, torch.full_like(row, -1))

    def stage(
        self,
        slot_mapping: torch.Tensor,
        positions: torch.Tensor,
        seq_end: torch.Tensor,
        out: torch.Tensor | None = None,
        lanes: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Stage tokens in the ring and return their assigned rows."
        n = slot_mapping.numel()
        dst = (
            out
            if out is not None
            else torch.empty(n, dtype=torch.int64, device=slot_mapping.device)
        )
        if n == 0:
            return dst
        block = 256
        grid = (triton.cdiv(n, block),)
        _stage_claim[grid](
            slot_mapping,
            positions,
            seq_end,
            slot_mapping if lanes is None else lanes,
            self.tag,
            self.claim,
            dst,
            n,
            self.rows,
            self.w,
            self.k_chunks,
            self.lanes,
            HAS_LANE=lanes is not None,
            BLOCK=block,
            C=CHUNK,
            M=MAP,
        )
        _stage_tag[grid](slot_mapping, self.tag, self.claim, dst, n, BLOCK=block)
        return dst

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
        "Stage ring rows for an engine step using its batch tensors."
        n = int(slot_mapping.shape[0])
        b = int(seq_lens.shape[0])
        dst = out[:n]
        if n == 0:
            return dst
        if b == 0:
            return dst.fill_(-1)
        if b >= 1 << _SEARCH:
            raise ValueError(f"ring: stage_batch searches below {1 << _SEARCH} sequences, got {b}")
        if int(page_size) % CHUNK:
            raise ValueError(f"ring: page_size ({page_size}) must be a multiple of {CHUNK}")
        block = 256
        grid = (triton.cdiv(n, block),)
        has_bt = block_table is not None
        owned = self.page_lane is not None
        if owned:
            if not has_bt:
                raise ValueError("ring: a stage under own_pages needs the step's block_table")
            self.assign_lanes(cu_seqlens_q, seq_lens, block_table, page_size=page_size)
        elif has_bt:
            lp = _pow2(self.lanes)
            rb = 16
            _lanes_inherit[(triton.cdiv(b, rb),)](
                cu_seqlens_q,
                seq_lens,
                block_table,
                int(block_table.stride(0)),
                self.lane_rec,
                self.tag,
                self.lane_inh,
                self.lane_key,
                b,
                int(page_size),
                self.rows,
                self.lanes,
                self.k_chunks,
                RB=rb,
                L_PAD=lp,
                C=CHUNK,
                M=MAP,
            )
            _lanes_assign[(1,)](
                cu_seqlens_q,
                seq_lens,
                self.lane_inh,
                self.lane_key,
                self.lane_used,
                self.lane_used[self.lanes :],
                self.lane_of,
                b,
                self.lanes,
                B_PAD=_pow2(b),
                L_PAD=lp,
            )
        _stage_batch_claim[grid](
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            self.lane_of,
            self.tag,
            self.claim,
            dst,
            n,
            b,
            int(page_size),
            self.rows,
            self.w,
            self.k_chunks,
            self.lanes,
            self.page_lane if owned else self.lane_of,
            HAS_BT=has_bt,
            OWNED=owned,
            BLOCK=block,
            SEARCH=_SEARCH,
            C=CHUNK,
            M=MAP,
        )
        _stage_batch_tag[grid](
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            self.lane_rec,
            self.tag,
            self.claim,
            dst,
            n,
            b,
            self.w,
            self.lane_rows,
            self.lanes,
            BLOCK=block,
            SEARCH=_SEARCH,
        )
        return dst

    def invalidate(self, slot_mapping: torch.Tensor) -> None:
        "Invalidate ring rows corresponding to the supplied slots."
        n = slot_mapping.numel()
        if n == 0:
            return
        block = 256
        _invalidate[(triton.cdiv(n, block),)](
            slot_mapping.reshape(-1), self.tag, n, self.rows, BLOCK=block, C=CHUNK, M=MAP
        )

    def count_hits(
        self,
        cu_seqlens_q: torch.Tensor,
        seq_lens: torch.Tensor,
        block_table: torch.Tensor,
        *,
        page_size: int,
        out: torch.Tensor,
        max_query: int = 64,
    ) -> None:
        "Add counts of held recent positions to the output tensor."
        b = int(seq_lens.shape[0])
        if b == 0:
            return
        _count_hits[(b,)](
            cu_seqlens_q,
            seq_lens,
            block_table,
            int(block_table.stride(0)),
            self.tag,
            out,
            int(page_size),
            self.rows,
            self.w,
            int(max_query),
            W_PAD=_pow2(self.w),
            C=CHUNK,
            M=MAP,
        )


#: The name the first (BF16) form of the ring had.
BF16Ring = S8Ring


@dataclass
class RingLayer:
    "Store one layer\u2019s keys and values over the shared ring rows."

    ring: S8Ring
    q: torch.Tensor
    s: torch.Tensor

    def tensors(self) -> list[torch.Tensor]:

        return [self.q, self.s]

    def loader_fields(self) -> dict:
        r = self.ring
        return dict(
            ring_q=self.q,
            ring_s=self.s,
            ring_tag=r.tag,
            ring_w=r.w,
            ring_entries=r.rows,
        )
