# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Importance-driven 16-chunk s8 tier (``comb_c16_s``, Lever 2).

Uses the exact same ``(q, s, tag)`` storage layout and byte budget as
:class:`~tkv.kernels.loaders.ring.S8Ring` (``CHUNK = 16``, ``MAP = 65536``),
replacing FIFO eviction with:
- A newest window of ``B/4`` chunks (dual-written by compress, zero re-encoding).
- An importance pool of ``3B/4`` chunks seeded incrementally chunk-by-chunk during
  prefill via SnapKV (zero host s8 tier) and maintained during decode by running-mean
  attention mass (graph-safe on-device Triton kernels, zero Python fold).
- ``ring_w = -1`` sentinel telling decode/verify kernels to check ``ring_chunk_base``
  at arbitrary positions (1 scalar load per 16-token sub-tile).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import torch
import torch.nn.functional as F

from tkv.kernels.loaders._importance_prefill import (
    KeptPoolSnapshot,
    PrefixS8Cache,
)
from tkv.kernels.loaders._importance_prefill import (
    export_kept_chunks as _export_kept_chunks,
)
from tkv.kernels.loaders._importance_prefill import (
    import_kept_chunks as _import_kept_chunks,
)
from tkv.kernels.loaders._importance_prefill import (
    seed_prefill_batch as _seed_prefill_batch,
)
from tkv.kernels.loaders.ring import CHUNK, MAP, RingLayer, S8Ring, chunks_per_lane

try:
    import triton
    import triton.language as tl

    from tkv.kernels.loaders.ring import stage_jit
except ImportError:  # pragma: no cover - CPU-only installs
    triton = None

#: Sentinel ``ring_w`` value passed to decode/verify kernels for arbitrary-position
#: 16-chunk ``s8`` lookup via :func:`TkvDecodeLoader::ring_chunk_base`.
ARBITRARY_RING_W = -1

#: 1-bit-per-MAP-entry kept-bitmap appended to ``tag`` (``MAP // 32 = 2048`` int32s
#: = ``1024`` uint64s = 8 KB L1-resident; 1 uint64 covers 64 chunks = 1,024 tokens).
BITMAP_WORDS = MAP // 32

#: On-device mass-emit header length in int32 words appended after the kept-bitmap
#: in ``tag``: ``[k_chunks, max_qo_heads, lanes, max_seqs]``.
MASS_HEADER_WORDS = 4

#: Default per-chunk query-head stride for the on-device ``chunk_lse`` emit buffer.
DEFAULT_MAX_QO_HEADS = 64


def s8_quantize_rows(x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Quantize ``[N, H_kv, D]`` float/bf16 K or V rows to per-(row, head) symmetric int8."""
    xf = x.float()
    amax = xf.abs().amax(dim=-1).clamp(min=1e-8)  # [N, H_kv]
    scale = amax / 127.0
    q = torch.clamp(torch.round(xf / scale.unsqueeze(-1)), -127.0, 127.0).to(torch.int8)
    return q.contiguous(), scale.to(torch.float32).contiguous()


if triton is not None:

    @stage_jit
    def _fold_chunk_mass_kernel(
        lanes_ptr,
        chunk_lse_ptr,
        final_lse_ptr,
        slot0_ptr,
        mass_sum_ptr,
        mass_cnt_ptr,
        b_seqs,
        h_q,
        k_chunks,
        K_PAD: tl.constexpr,
        H_PAD: tl.constexpr,
    ):
        """On-device fold: ``mass[b, c] = mean_h(exp(chunk_lse[b, h, c] - final_lse[b, h]))``."""
        seq = tl.program_id(0)
        if seq >= b_seqs:
            return
        lane = tl.load(lanes_ptr + seq).to(tl.int64)
        if lane < 0:
            return
        c = tl.arange(0, K_PAD)
        ok_c = c < k_chunks
        s0 = tl.load(slot0_ptr + lane * k_chunks + c, mask=ok_c, other=-1)
        occ = ok_c & (s0 >= 0)

        h = tl.arange(0, H_PAD)
        ok_h = h < h_q
        flse = tl.load(final_lse_ptr + seq * h_q + h, mask=ok_h, other=0.0)  # [H_PAD]

        # [H_PAD, K_PAD]
        clse_off = (seq * h_q + h[:, None]) * k_chunks + c[None, :]
        clse = tl.load(chunk_lse_ptr + clse_off, mask=ok_h[:, None] & occ[None, :], other=-1e30)
        diff = clse - flse[:, None]
        # Guard against NaN/inf when chunk had no causal tokens
        prob = tl.where(ok_h[:, None] & occ[None, :] & (clse > -1e20), tl.exp(diff), 0.0)
        mean_mass = tl.sum(prob, axis=0) / tl.maximum(h_q.to(tl.float32), 1.0)

        ms = tl.load(mass_sum_ptr + lane * k_chunks + c, mask=occ, other=0.0)
        mc = tl.load(mass_cnt_ptr + lane * k_chunks + c, mask=occ, other=0.0)
        tl.store(mass_sum_ptr + lane * k_chunks + c, ms + mean_mass, mask=occ)
        tl.store(mass_cnt_ptr + lane * k_chunks + c, mc + 1.0, mask=occ)

    @stage_jit
    def _stage_decode_comb_kernel(
        lanes_ptr,
        slot_ptr,
        seq_lens_ptr,
        tag_ptr,
        slot0_ptr,
        pos0_ptr,
        mass_sum_ptr,
        mass_cnt_ptr,
        is_win_ptr,
        seq_lanes_ptr,
        dst_ptr,
        b_seqs,
        max_seqs,
        rows,
        k_chunks,
        win_chunks,
        K_PAD: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        """Graph-safe single-step decode stage for ``comb_c16_s`` (1 program per sequence)."""
        seq = tl.program_id(0)
        if seq >= b_seqs:
            return
        lane = tl.load(lanes_ptr + seq).to(tl.int64)
        if seq < max_seqs:
            tl.store(seq_lanes_ptr + seq, lane.to(tl.int32))
        slot = tl.load(slot_ptr + seq).to(tl.int64)
        if lane < 0 or slot < 0:
            tl.store(dst_ptr + seq, -1)
            return

        pos = tl.load(seq_lens_ptr + seq).to(tl.int64) - 1
        c_slot0 = (slot // C) * C
        c_off = slot % C
        c_pos0 = (pos // C) * C

        ci = tl.arange(0, K_PAD)
        ok_c = ci < k_chunks
        base = lane * k_chunks
        s0_vec = tl.load(slot0_ptr + base + ci, mask=ok_c, other=-1)
        p0_vec = tl.load(pos0_ptr + base + ci, mask=ok_c, other=-1)
        is_w = tl.load(is_win_ptr + base + ci, mask=ok_c, other=0)

        # 1. Fast path: chunk already held by this lane (normal intra-chunk decode step!)
        match = ok_c & (s0_vec == c_slot0)
        has_match = tl.sum(match.to(tl.int32), axis=0) > 0
        if has_match:
            hit_ci = tl.sum(tl.where(match, ci, 0), axis=0).to(tl.int64)
            loc = lane * k_chunks + hit_ci
            row = loc * C + c_off
            tl.store(tag_ptr + row, (slot + 1).to(tl.int32))
            tl.store(dst_ptr + seq, row)
            return

        # 2. New 16-token chunk entering the newest B/4 window!
        # First check if there is a free chunk slot in this lane.
        free_mask = ok_c & (s0_vec < 0)
        has_free = tl.sum(free_mask.to(tl.int32), axis=0) > 0

        # Count current window chunks; if >= win_chunks, graduate the oldest window chunk
        # to compete with the pool (or evict it if pool is full and beats it).
        win_mask = ok_c & (s0_vec >= 0) & (is_w != 0)
        n_win = tl.sum(win_mask.to(tl.int32), axis=0)

        victim_ci = tl.zeros([], dtype=tl.int64) - 1
        if has_free:
            # Take lowest-indexed free chunk slot
            free_idx = tl.where(free_mask, ci, K_PAD)
            victim_ci = tl.min(free_idx, axis=0).to(tl.int64)
            # If window is full, graduate oldest window chunk into the pool (is_win = 0)
            if n_win >= win_chunks:
                old_p = tl.where(win_mask, p0_vec, 1 << 60)
                min_p = tl.min(old_p, axis=0)
                old_ci = tl.min(tl.where(win_mask & (p0_vec == min_p), ci, K_PAD), axis=0).to(
                    tl.int64
                )
                tl.store(is_win_ptr + base + old_ci, 0)
        else:
            # All k_chunks are occupied: graduate oldest window chunk to pool candidate,
            # then evict the lowest running-mean chunk among (pool U {oldest_win}).
            if n_win >= win_chunks:
                old_p = tl.where(win_mask, p0_vec, 1 << 60)
                min_p = tl.min(old_p, axis=0)
                old_ci = tl.min(tl.where(win_mask & (p0_vec == min_p), ci, K_PAD), axis=0)
                is_w = tl.where(ci == old_ci, 0, is_w)
                tl.store(is_win_ptr + base + old_ci.to(tl.int64), 0)

            pool_mask = ok_c & (s0_vec >= 0) & (is_w == 0)
            ms = tl.load(mass_sum_ptr + base + ci, mask=ok_c, other=0.0)
            mc = tl.load(mass_cnt_ptr + base + ci, mask=ok_c, other=0.0)
            mean_m = ms / tl.maximum(mc, 1.0)
            cand_score = tl.where(pool_mask, mean_m, 1e30)
            min_score = tl.min(cand_score, axis=0)
            victim_ci = tl.min(
                tl.where(pool_mask & (cand_score <= min_score), ci, K_PAD), axis=0
            ).to(tl.int64)

            # Clear evicted chunk's map entry (if still pointing here), bitmap bit, and 16 tags
            old_s0 = tl.load(slot0_ptr + base + victim_ci)
            old_loc = lane * k_chunks + victim_ci
            old_h = (old_s0 // C) % M
            cur_map = tl.load(tag_ptr + rows + old_h)
            if cur_map == old_loc.to(tl.int32):
                tl.store(tag_ptr + rows + old_h, -1)
                old_bw = (old_h >> 5).to(tl.int64)
                tl.atomic_and(
                    tag_ptr + rows + M + old_bw,
                    ~((tl.zeros([], dtype=tl.int32) + 1) << (old_h & 31).to(tl.int32)),
                )
            cz = tl.arange(0, C)
            tl.store(tag_ptr + old_loc * C + cz, tl.zeros([C], dtype=tl.int32))

        # Claim victim_ci for the new incoming window chunk and set its kept-bitmap bit
        new_loc = lane * k_chunks + victim_ci
        new_h = (c_slot0 // C) % M
        tl.store(tag_ptr + rows + new_h, new_loc.to(tl.int32))
        new_bw = (new_h >> 5).to(tl.int64)
        tl.atomic_or(
            tag_ptr + rows + M + new_bw,
            (tl.zeros([], dtype=tl.int32) + 1) << (new_h & 31).to(tl.int32),
        )
        cz = tl.arange(0, C)
        tl.store(tag_ptr + new_loc * C + cz, tl.zeros([C], dtype=tl.int32))
        row = new_loc * C + c_off
        tl.store(tag_ptr + row, (slot + 1).to(tl.int32))

        tl.store(slot0_ptr + base + victim_ci, c_slot0)
        tl.store(pos0_ptr + base + victim_ci, c_pos0)
        tl.store(mass_sum_ptr + base + victim_ci, 0.0)
        tl.store(mass_cnt_ptr + base + victim_ci, 0.0)
        tl.store(is_win_ptr + base + victim_ci, 1)
        tl.store(dst_ptr + seq, row)

    @stage_jit
    def _invalidate_comb_chunks_kernel(
        slot_ptr,
        slot0_ptr,
        pos0_ptr,
        mass_sum_ptr,
        mass_cnt_ptr,
        is_win_ptr,
        n_slots,
        total_chunks,
        BLOCK: tl.constexpr,
        C: tl.constexpr,
    ):
        """Clear any chunk_slot0 entry whose 16-slot chunk overlaps an invalidated slot."""
        cid = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
        ok = cid < total_chunks
        s0 = tl.load(slot0_ptr + cid, mask=ok, other=-1)
        occ = ok & (s0 >= 0)
        hit = tl.zeros([BLOCK], dtype=tl.int1)
        for j in range(n_slots):
            sl = tl.load(slot_ptr + j).to(tl.int64)
            c0 = (sl // C) * C
            hit = hit | (occ & (sl >= 0) & (s0 == c0))
        tl.store(slot0_ptr + cid, tl.full([BLOCK], -1, dtype=tl.int64), mask=hit)
        tl.store(pos0_ptr + cid, tl.full([BLOCK], -1, dtype=tl.int64), mask=hit)
        tl.store(mass_sum_ptr + cid, tl.zeros([BLOCK], dtype=tl.float32), mask=hit)
        tl.store(mass_cnt_ptr + cid, tl.zeros([BLOCK], dtype=tl.float32), mask=hit)
        tl.store(is_win_ptr + cid, tl.zeros([BLOCK], dtype=tl.int8), mask=hit)


def _pow2(n: int) -> int:
    p = 1
    while p < max(1, int(n)):
        p *= 2
    return p


@dataclass
class ImportanceRingLayer:
    """Per-layer s8 storage backed by an :class:`ImportanceRing`."""

    ring: ImportanceRing
    layer: RingLayer

    @property
    def q(self) -> torch.Tensor:
        return self.layer.q

    @property
    def s(self) -> torch.Tensor:
        return self.layer.s

    def tensors(self) -> list[torch.Tensor]:
        return self.layer.tensors()

    def loader_fields(self) -> dict[str, Any]:
        return {
            "ring_q": self.layer.q,
            "ring_s": self.layer.s,
            "ring_tag": self.ring.tag,
            "ring_w": ARBITRARY_RING_W,
            "ring_entries": self.ring.rows,
        }


@dataclass
class ImportanceRing:
    """Importance-driven 16-chunk ``s8`` tier (``comb_c16_s``).

    Matches :class:`S8Ring`'s exact row budget (``lanes * chunks_per_lane(w) * 16``),
    partitioned into ``win_chunks = max(1, k_chunks // 4)`` newest window chunks and
    ``pool_chunks = k_chunks - win_chunks`` importance-retained pool chunks.
    """

    base: S8Ring
    win_chunks: int
    pool_chunks: int
    chunk_slot0: torch.Tensor  # [lanes, k_chunks] int64
    chunk_pos0: torch.Tensor  # [lanes, k_chunks] int64
    chunk_mass_sum: torch.Tensor  # [lanes, k_chunks] float32 (view into tag tail)
    chunk_mass_cnt: torch.Tensor  # [lanes, k_chunks] float32 (view into tag tail)
    chunk_is_win: torch.Tensor  # [lanes, k_chunks] int8
    seq_lanes: torch.Tensor  # [lanes] int32 (view into tag tail)
    chunk_lse: torch.Tensor  # [lanes * k_chunks, max_qo_heads] float32 (view into tag tail)
    max_qo_heads: int = DEFAULT_MAX_QO_HEADS

    @property
    def w(self) -> int:
        return self.base.w

    @property
    def drafts(self) -> int:
        return int(getattr(self.base, "drafts", 0))

    @property
    def lanes(self) -> int:
        return self.base.lanes

    @property
    def k_chunks(self) -> int:
        return self.base.k_chunks

    @property
    def lane_rows(self) -> int:
        return self.base.lane_rows

    @property
    def rows(self) -> int:
        return self.base.rows

    @property
    def entries(self) -> int:
        return self.base.entries

    def held_rows(self, slots: torch.Tensor) -> torch.Tensor:
        return self.base.held_rows(slots)

    @property
    def tag(self) -> torch.Tensor:
        return self.base.tag

    @classmethod
    def with_lanes(
        cls,
        *,
        w: int,
        lanes: int,
        device: Any,
        drafts: int = 0,
        max_qo_heads: int = DEFAULT_MAX_QO_HEADS,
    ) -> ImportanceRing:
        base = S8Ring.with_lanes(w=w, lanes=lanes, device=device, drafts=drafts)
        k_chunks = base.k_chunks
        total_chunks = lanes * k_chunks
        mqh = max(1, int(max_qo_heads))
        base_tag = base.rows + MAP + BITMAP_WORDS
        off_sum = base_tag + MASS_HEADER_WORDS
        off_cnt = off_sum + total_chunks
        off_lanes = off_cnt + total_chunks
        off_lse = off_lanes + lanes
        off_end = off_lse + total_chunks * mqh

        # Extend tag with the 8 KB L1-resident kept-bitmap + on-device mass-emit tail:
        # [rows tags | MAP map | BITMAP_WORDS bitmap | 4-word header | mass_sum | mass_cnt | seq_lanes | chunk_lse]
        ext_tag = torch.empty(off_end, dtype=torch.int32, device=device)
        ext_tag[: base.rows].zero_()
        ext_tag[base.rows : base.rows + MAP].fill_(-1)
        ext_tag[base.rows + MAP : base_tag].zero_()
        ext_tag[base_tag : base_tag + MASS_HEADER_WORDS] = torch.tensor(
            [k_chunks, mqh, lanes, lanes], dtype=torch.int32, device=device
        )
        chunk_mass_sum = ext_tag[off_sum:off_cnt].view(torch.float32).view(lanes, k_chunks)
        chunk_mass_cnt = ext_tag[off_cnt:off_lanes].view(torch.float32).view(lanes, k_chunks)
        seq_lanes = ext_tag[off_lanes:off_lse]
        chunk_lse = ext_tag[off_lse:off_end].view(torch.float32).view(total_chunks, mqh)
        chunk_mass_sum.zero_()
        chunk_mass_cnt.zero_()
        seq_lanes.fill_(-1)
        chunk_lse.fill_(-1e30)

        base.tag = ext_tag
        win_chunks = max(1, k_chunks // 4)
        pool_chunks = max(0, k_chunks - win_chunks)
        return cls(
            base=base,
            win_chunks=win_chunks,
            pool_chunks=pool_chunks,
            chunk_slot0=torch.full((lanes, k_chunks), -1, dtype=torch.int64, device=device),
            chunk_pos0=torch.full((lanes, k_chunks), -1, dtype=torch.int64, device=device),
            chunk_mass_sum=chunk_mass_sum,
            chunk_mass_cnt=chunk_mass_cnt,
            chunk_is_win=torch.zeros((lanes, k_chunks), dtype=torch.int8, device=device),
            seq_lanes=seq_lanes,
            chunk_lse=chunk_lse,
            max_qo_heads=mqh,
        )

    @classmethod
    def allocate(cls, *, w: int, max_seqs: int, device: Any, drafts: int = 0) -> ImportanceRing:
        return cls.with_lanes(w=w, lanes=max_seqs, device=device, drafts=drafts)

    def layer(self, num_kv_heads: int, head_dim: int, device: Any) -> ImportanceRingLayer:
        return ImportanceRingLayer(ring=self, layer=self.base.layer(num_kv_heads, head_dim, device))

    def tensors(self) -> list[torch.Tensor]:
        # chunk_mass_sum, chunk_mass_cnt, seq_lanes, chunk_lse are zero-copy views
        # into self.base.tag, so base.tensors() already accounts for their bytes.
        return [
            *self.base.tensors(),
            self.chunk_slot0,
            self.chunk_pos0,
            self.chunk_is_win,
        ]

    @staticmethod
    def state_bytes(
        w: int,
        lanes: int,
        drafts: int = 0,
        max_qo_heads: int = DEFAULT_MAX_QO_HEADS,
    ) -> int:
        k_chunks = chunks_per_lane(w, drafts)
        total_chunks = lanes * k_chunks
        # Separate tensors: int64 slot0 + int64 pos0 + int8 is_win = 17 B/chunk
        # Tag tail: BITMAP_WORDS + 4 header + 2*total_chunks (mass_sum/cnt) + lanes (seq_lanes)
        #           + total_chunks * max_qo_heads (chunk_lse), all 4 B/word.
        tail_words = (
            BITMAP_WORDS
            + MASS_HEADER_WORDS
            + 2 * total_chunks
            + lanes
            + total_chunks * max(1, int(max_qo_heads))
        )
        return total_chunks * (8 + 8 + 1) + tail_words * 4

    def _set_bitmap_bit(self, h: int) -> None:
        w_idx = self.rows + MAP + (h >> 5)
        bit = 1 << (h & 31)
        cur = int(self.tag[w_idx].item())
        self.tag[w_idx] = torch.tensor(cur | bit, dtype=torch.int64).to(torch.int32)

    def _clear_bitmap_bit(self, h: int) -> None:
        w_idx = self.rows + MAP + (h >> 5)
        mask = ~(1 << (h & 31))
        cur = int(self.tag[w_idx].item())
        self.tag[w_idx] = torch.tensor(cur & mask, dtype=torch.int64).to(torch.int32)

    def reset(self) -> None:
        "Clear all ring tags, map entries, kept bitmap, and importance metadata across every lane."
        self.tag[: self.rows].zero_()
        self.tag[self.rows : self.rows + MAP].fill_(-1)
        self.tag[self.rows + MAP : self.rows + MAP + BITMAP_WORDS].zero_()
        self.chunk_slot0.fill_(-1)
        self.chunk_pos0.fill_(-1)
        self.chunk_mass_sum.zero_()
        self.chunk_mass_cnt.zero_()
        self.chunk_is_win.zero_()
        self.seq_lanes.fill_(-1)
        self.chunk_lse.fill_(-1e30)
        if self.base.page_lane is not None:
            self.base.page_lane.fill_(-1)
            self.base.page_claim.zero_()

    def invalidate(self, slot_mapping: torch.Tensor) -> None:
        """Invalidate ring rows and clear any matching ``chunk_slot0`` metadata entries.

        Safe for KV offloading / restore, radix slot reuse, and tree-accept slot moves:
        no stale physical slot can remain tracked in ``chunk_slot0`` after an overwrite.
        """
        flat = slot_mapping.reshape(-1)
        n = int(flat.numel())
        if n == 0:
            return
        if flat.is_cuda:
            self.base.invalidate(slot_mapping)
        else:
            for sl in flat.tolist():
                if sl < 0:
                    continue
                h = (sl // CHUNK) % MAP
                loc = int(self.tag[self.rows + h].item())
                if loc >= 0:
                    r = loc * CHUNK + (sl % CHUNK)
                    if int(self.tag[r].item()) == sl + 1:
                        self.tag[r] = 0
        total_chunks = self.lanes * self.k_chunks
        if triton is not None and flat.is_cuda and n <= 1024:
            block = 128
            _invalidate_comb_chunks_kernel[(triton.cdiv(total_chunks, block),)](
                flat.contiguous(),
                self.chunk_slot0,
                self.chunk_pos0,
                self.chunk_mass_sum,
                self.chunk_mass_cnt,
                self.chunk_is_win,
                n,
                total_chunks,
                BLOCK=block,
                C=CHUNK,
            )
            return
        # Large batch or CPU fallback: vectorized set membership over valid chunk starts
        valid = flat[flat >= 0]
        if valid.numel() == 0:
            return
        inv_c0 = torch.unique((valid // CHUNK) * CHUNK)
        hit = torch.isin(self.chunk_slot0, inv_c0)
        if hit.any():
            self.chunk_slot0[hit] = -1
            self.chunk_pos0[hit] = -1
            self.chunk_mass_sum[hit] = 0.0
            self.chunk_mass_cnt[hit] = 0.0
            self.chunk_is_win[hit] = 0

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
        "Delegate window hit accounting to the underlying S8Ring."
        self.base.count_hits(
            cu_seqlens_q,
            seq_lens,
            block_table,
            page_size=page_size,
            out=out,
            max_query=max_query,
        )

    def own_pages(self, num_pages: int) -> None:
        "Take each request's lane from the engine (:meth:`S8Ring.own_pages`)."
        self.base.own_pages(num_pages)

    def claim_pages(self, pages: torch.Tensor, lanes: torch.Tensor) -> None:
        "Start a request on each lane, clear of the chunks its last holder kept."
        for lane in lanes.tolist():
            if lane >= 0:
                self.reset_lane(lane)
        self.base.claim_pages(pages, lanes)

    def drop_claims(self, pages: torch.Tensor) -> None:
        self.base.drop_claims(pages)

    def rollback_lane(self, lane: int, accepted_len: int) -> int:
        """Clear any speculative/unaccepted chunks with ``pos0 >= accepted_len`` on ``lane``.

        Returns the number of chunks cleared.
        """
        li = int(lane)
        cleared = 0
        for ci in range(self.k_chunks):
            s0 = int(self.chunk_slot0[li, ci].item())
            p0 = int(self.chunk_pos0[li, ci].item())
            if s0 >= 0 and p0 >= int(accepted_len):
                loc = li * self.k_chunks + ci
                h = (s0 // CHUNK) % MAP
                if int(self.tag[self.rows + h].item()) == loc:
                    self.tag[self.rows + h] = -1
                    self._clear_bitmap_bit(h)
                self.tag[loc * CHUNK : (loc + 1) * CHUNK].zero_()
                self.chunk_slot0[li, ci] = -1
                self.chunk_pos0[li, ci] = -1
                self.chunk_mass_sum[li, ci] = 0.0
                self.chunk_mass_cnt[li, ci] = 0.0
                self.chunk_is_win[li, ci] = 0
                cleared += 1
        return cleared

    def stage_batch(
        self,
        slot_mapping: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        seq_lens: torch.Tensor,
        *,
        page_size: int,
        out: torch.Tensor | None = None,
        block_table: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Stage a step's tokens into the importance ring (graph-safe).

        - Single-token decode steps (``n == b``): routes through graph-safe
          :meth:`stage_decode_step` preserving the ``3B/4`` importance pool.
        - Speculative verify steps (``n > b`` with ``max_q <= drafts + 1``):
          stages each token sequentially into the window/draft slots without
          prematurely evicting kept pool chunks mid-verify.
        - Prefill chunks: falls back to base window staging (prefill importance
          seeding runs via :meth:`seed_prefill_chunk`).
        """
        n = int(slot_mapping.shape[0])
        b = int(seq_lens.shape[0])
        if b > 0 and n == b:
            owned = self.base.page_lane is not None and block_table is not None
            if owned:
                lanes = self.base.assign_lanes(
                    cu_seqlens_q, seq_lens, block_table, page_size=page_size
                ).to(torch.int64)
            else:
                lanes = torch.arange(b, dtype=torch.int64, device=slot_mapping.device)
                lanes = torch.where(lanes < self.lanes, lanes, torch.full_like(lanes, -1))
            # Mask null page 0 (padding tokens) to -1 so they claim no row
            slots = torch.where(
                slot_mapping.to(torch.int64) < int(page_size),
                torch.full((n,), -1, dtype=torch.int64, device=slot_mapping.device),
                slot_mapping.to(torch.int64),
            )
            if owned:
                # Padding rows sit on the null page, whose lane stays -1.
                self.base.page_lane.index_put_(
                    (slots.clamp(min=0) // int(page_size),), lanes.to(torch.int32)
                )
            return self.stage_decode_step(lanes, slots, seq_lens, out=out)
        return self.base.stage_batch(
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            page_size=page_size,
            out=out,
            block_table=block_table,
        )

    def reset_lane(self, lane: int) -> None:
        """Clear all held chunks and tags for ``lane``."""
        li = int(lane)
        for ci in range(self.k_chunks):
            s0 = int(self.chunk_slot0[li, ci].item())
            if s0 >= 0:
                loc = li * self.k_chunks + ci
                h = (s0 // CHUNK) % MAP
                if int(self.tag[self.rows + h].item()) == loc:
                    self.tag[self.rows + h] = -1
                    self._clear_bitmap_bit(h)
                self.tag[loc * CHUNK : (loc + 1) * CHUNK].zero_()
        self.chunk_slot0[li].fill_(-1)
        self.chunk_pos0[li].fill_(-1)
        self.chunk_mass_sum[li].zero_()
        self.chunk_mass_cnt[li].zero_()
        self.chunk_is_win[li].zero_()
        self.chunk_lse[li * self.k_chunks : (li + 1) * self.k_chunks].fill_(-1e30)

    def update_mass_from_lse(
        self,
        lanes: torch.Tensor,
        chunk_lse: torch.Tensor,
        final_lse: torch.Tensor,
    ) -> None:
        """Fold per-chunk LSEs into running attention mass (on-device, CUDA-graph-safe).

        ``chunk_lse``: ``[B, H_q, k_chunks]`` fp32 (``-inf``/``<-1e20`` for absent chunks).
        ``final_lse``: ``[B, H_q]`` fp32.
        """
        b_seqs, h_q, k_c = chunk_lse.shape
        if b_seqs == 0:
            return
        if triton is not None and chunk_lse.is_cuda:
            _fold_chunk_mass_kernel[(b_seqs,)](
                lanes.contiguous(),
                chunk_lse.contiguous(),
                final_lse.contiguous(),
                self.chunk_slot0,
                self.chunk_mass_sum,
                self.chunk_mass_cnt,
                b_seqs,
                h_q,
                k_c,
                K_PAD=_pow2(k_c),
                H_PAD=_pow2(h_q),
            )
            return
        # Pure-PyTorch CPU/reference fallback (exact same math)
        for seq in range(b_seqs):
            li = int(lanes[seq].item())
            if li < 0:
                continue
            occ = self.chunk_slot0[li] >= 0
            if not occ.any():
                continue
            clse = chunk_lse[seq]  # [H_q, k_c]
            flse = final_lse[seq].unsqueeze(-1)  # [H_q, 1]
            valid = (clse > -1e20) & occ.unsqueeze(0)
            prob = torch.where(valid, torch.exp(clse - flse), torch.zeros_like(clse))
            mean_mass = prob.mean(dim=0)
            self.chunk_mass_sum[li] = torch.where(
                occ, self.chunk_mass_sum[li] + mean_mass, self.chunk_mass_sum[li]
            )
            self.chunk_mass_cnt[li] = torch.where(
                occ, self.chunk_mass_cnt[li] + 1.0, self.chunk_mass_cnt[li]
            )

    def stage_decode_step(
        self,
        lanes: torch.Tensor,
        slot_mapping: torch.Tensor,
        seq_lens: torch.Tensor,
        *,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Stage one decode token per sequence into the importance ring (graph-safe).

        Returns ``dst`` (``[B]`` int64 ring row indices for ``compress_store`` dual-write).
        """
        b_seqs = int(slot_mapping.shape[0])
        dst = (
            out
            if out is not None
            else torch.full((b_seqs,), -1, dtype=torch.int64, device=slot_mapping.device)
        )
        if b_seqs == 0:
            return dst
        if triton is not None and slot_mapping.is_cuda:
            _stage_decode_comb_kernel[(b_seqs,)](
                lanes.contiguous(),
                slot_mapping.contiguous(),
                seq_lens.contiguous(),
                self.tag,
                self.chunk_slot0,
                self.chunk_pos0,
                self.chunk_mass_sum,
                self.chunk_mass_cnt,
                self.chunk_is_win,
                self.seq_lanes,
                dst,
                b_seqs,
                int(self.seq_lanes.shape[0]),
                self.rows,
                self.k_chunks,
                self.win_chunks,
                K_PAD=_pow2(self.k_chunks),
                C=CHUNK,
                M=MAP,
            )
            return dst
        # Pure-PyTorch CPU/reference fallback
        for seq in range(b_seqs):
            li = int(lanes[seq].item())
            if seq < int(self.seq_lanes.shape[0]):
                self.seq_lanes[seq] = li
            slot = int(slot_mapping[seq].item())
            if li < 0 or slot < 0:
                dst[seq] = -1
                continue
            pos = int(seq_lens[seq].item()) - 1
            c_slot0 = (slot // CHUNK) * CHUNK
            c_off = slot % CHUNK
            c_pos0 = (pos // CHUNK) * CHUNK
            s0 = self.chunk_slot0[li]
            matches = (s0 == c_slot0).nonzero(as_tuple=False)
            if matches.numel() > 0:
                ci = int(matches[0].item())
                row = (li * self.k_chunks + ci) * CHUNK + c_off
                self.tag[row] = slot + 1
                dst[seq] = row
                continue
            free = (s0 < 0).nonzero(as_tuple=False)
            win_idx = ((s0 >= 0) & (self.chunk_is_win[li] != 0)).nonzero(as_tuple=False).view(-1)
            if free.numel() > 0:
                victim_ci = int(free[0].item())
                if win_idx.numel() >= self.win_chunks:
                    oldest_ci = int(win_idx[torch.argmin(self.chunk_pos0[li, win_idx])].item())
                    self.chunk_is_win[li, oldest_ci] = 0
            else:
                if win_idx.numel() >= self.win_chunks:
                    oldest_ci = int(win_idx[torch.argmin(self.chunk_pos0[li, win_idx])].item())
                    self.chunk_is_win[li, oldest_ci] = 0
                pool_idx = (
                    ((s0 >= 0) & (self.chunk_is_win[li] == 0)).nonzero(as_tuple=False).view(-1)
                )
                means = self.chunk_mass_sum[li, pool_idx] / self.chunk_mass_cnt[li, pool_idx].clamp(
                    min=1.0
                )
                victim_ci = int(pool_idx[torch.argmin(means)].item())
                old_s0 = int(self.chunk_slot0[li, victim_ci].item())
                old_loc = li * self.k_chunks + victim_ci
                old_h = (old_s0 // CHUNK) % MAP
                if int(self.tag[self.rows + old_h].item()) == old_loc:
                    self.tag[self.rows + old_h] = -1
                    self._clear_bitmap_bit(old_h)
                self.tag[old_loc * CHUNK : (old_loc + 1) * CHUNK].zero_()
            new_loc = li * self.k_chunks + victim_ci
            new_h = (c_slot0 // CHUNK) % MAP
            self.tag[self.rows + new_h] = new_loc
            self._set_bitmap_bit(new_h)
            self.tag[new_loc * CHUNK : (new_loc + 1) * CHUNK].zero_()
            row = new_loc * CHUNK + c_off
            self.tag[row] = slot + 1
            self.chunk_slot0[li, victim_ci] = c_slot0
            self.chunk_pos0[li, victim_ci] = c_pos0
            self.chunk_mass_sum[li, victim_ci] = 0.0
            self.chunk_mass_cnt[li, victim_ci] = 0.0
            self.chunk_is_win[li, victim_ci] = 1
            dst[seq] = row
        return dst

    def seed_prefill_chunk(
        self,
        lane: int,
        *,
        q_obs: torch.Tensor,
        k_chunk: torch.Tensor,
        v_chunk: torch.Tensor,
        slot_mapping_chunk: torch.Tensor,
        pos_start: int,
        layer_ring: ImportanceRingLayer,
        scale: float | None = None,
        pool_kernel: int = 7,
    ) -> int:
        """Incremental chunk-by-chunk SnapKV seeding (zero host ``s8`` tier!).

        Scores all 16-token chunks inside the current prefill chunk using the last
        ``N`` queries ``q_obs`` (``[N, H_q, D]``) against ``k_chunk`` (``[L, H_kv, D]``),
        merges them with already-kept pool chunks from earlier prefill chunks of
        ``lane``, writes surviving chunks' ``s8`` rows directly into ``layer_ring``,
        and places the chunk's newest ``win_chunks`` chunks into the recent window.

        Returns the number of chunks written/updated in ``lane``.
        """
        li = int(lane)
        chunk_len = int(k_chunk.shape[0])
        n_c16 = chunk_len // CHUNK
        if n_c16 == 0:
            return 0
        h_q = int(q_obs.shape[1])
        h_kv = int(k_chunk.shape[1])
        d = int(k_chunk.shape[2])
        gqa = h_q // h_kv
        attn_scale = float(scale) if scale is not None else 1.0 / math.sqrt(d)

        # SnapKV scoring over the complete 16-token chunks in this prefill chunk
        usable = n_c16 * CHUNK
        k_exp = k_chunk[:usable].float().repeat_interleave(gqa, dim=1)  # [usable, H_q, D]
        qf = q_obs.float()  # [N, H_q, D]
        n_obs = int(qf.shape[0])
        logits = torch.einsum("nhd,thd->hnt", qf, k_exp) * attn_scale
        # Causal mask for the last n_obs queries aligned to the end of usable
        q_pos = torch.arange(usable - n_obs, usable, device=k_chunk.device).unsqueeze(1)
        k_pos = torch.arange(usable, device=k_chunk.device).unsqueeze(0)
        logits = logits.masked_fill((k_pos > q_pos).unsqueeze(0), float("-inf"))
        probs = F.softmax(logits, dim=-1)  # [H_q, N, usable]
        tok_scores = probs.mean(dim=(0, 1))  # [usable] mean attention mass per token
        if pool_kernel > 1 and usable >= pool_kernel:
            pad = pool_kernel // 2
            tok_scores = F.max_pool1d(
                tok_scores.view(1, 1, -1), kernel_size=pool_kernel, stride=1, padding=pad
            ).view(-1)[:usable]
        c16_scores = tok_scores.view(n_c16, CHUNK).sum(dim=-1)  # [n_c16]

        # Newest win_chunks at the tail of this prefill chunk go to the recent window;
        # earlier chunks in this prefill chunk compete for the pool_chunks pool.
        n_win_new = min(self.win_chunks, n_c16)
        n_pool_cand = n_c16 - n_win_new

        # Graduate any previous window chunks of this lane into pool candidates
        prev_win = (self.chunk_slot0[li] >= 0) & (self.chunk_is_win[li] != 0)
        if prev_win.any():
            self.chunk_is_win[li, prev_win] = 0

        # Choose top pool_chunks among new pool candidates, replacing lower-scoring pool slots
        written = 0
        if self.pool_chunks > 0 and n_pool_cand > 0:
            k_pick = min(self.pool_chunks, n_pool_cand)
            top_scores, top_c = torch.topk(c16_scores[:n_pool_cand], k=k_pick)
            for sc_t, c_idx_t in zip(top_scores.tolist(), top_c.tolist(), strict=True):
                slot0 = int(slot_mapping_chunk[c_idx_t * CHUNK].item())
                pos0 = pos_start + c_idx_t * CHUNK
                target_ci = self._select_pool_slot(li, sc_t)
                if target_ci < 0:
                    continue
                self._write_chunk(
                    li,
                    target_ci,
                    slot0=slot0,
                    pos0=pos0,
                    mass_sum=sc_t,
                    mass_cnt=1.0,
                    is_win=0,
                    k_rows=k_chunk[c_idx_t * CHUNK : (c_idx_t + 1) * CHUNK],
                    v_rows=v_chunk[c_idx_t * CHUNK : (c_idx_t + 1) * CHUNK],
                    layer_ring=layer_ring,
                )
                written += 1

        # Write newest n_win_new chunks into the recent window
        for j in range(n_win_new):
            c_idx = n_pool_cand + j
            slot0 = int(slot_mapping_chunk[c_idx * CHUNK].item())
            pos0 = pos_start + c_idx * CHUNK
            sc_t = float(c16_scores[c_idx].item())
            target_ci = self._select_pool_slot(li, float("inf"))
            if target_ci < 0:
                continue
            self._write_chunk(
                li,
                target_ci,
                slot0=slot0,
                pos0=pos0,
                mass_sum=sc_t,
                mass_cnt=1.0,
                is_win=1,
                k_rows=k_chunk[c_idx * CHUNK : (c_idx + 1) * CHUNK],
                v_rows=v_chunk[c_idx * CHUNK : (c_idx + 1) * CHUNK],
                layer_ring=layer_ring,
            )
            written += 1
        return written

    def _select_pool_slot(self, lane: int, incoming_score: float) -> int:
        s0 = self.chunk_slot0[lane]
        free = (s0 < 0).nonzero(as_tuple=False)
        if free.numel() > 0:
            return int(free[0].item())
        pool_idx = ((s0 >= 0) & (self.chunk_is_win[lane] == 0)).nonzero(as_tuple=False).view(-1)
        if pool_idx.numel() == 0:
            return -1
        means = self.chunk_mass_sum[lane, pool_idx] / self.chunk_mass_cnt[lane, pool_idx].clamp(
            min=1.0
        )
        worst_pos = int(torch.argmin(means).item())
        if incoming_score <= float(means[worst_pos].item()):
            return -1
        return int(pool_idx[worst_pos].item())

    def _write_chunk(
        self,
        lane: int,
        ci: int,
        *,
        slot0: int,
        pos0: int,
        mass_sum: float,
        mass_cnt: float,
        is_win: int,
        k_rows: torch.Tensor,
        v_rows: torch.Tensor,
        layer_ring: ImportanceRingLayer,
    ) -> None:
        loc = lane * self.k_chunks + ci
        old_s0 = int(self.chunk_slot0[lane, ci].item())
        if old_s0 >= 0:
            old_h = (old_s0 // CHUNK) % MAP
            if int(self.tag[self.rows + old_h].item()) == loc:
                self.tag[self.rows + old_h] = -1
                self._clear_bitmap_bit(old_h)
        kq, ks = s8_quantize_rows(k_rows)
        vq, vs = s8_quantize_rows(v_rows)
        r0 = loc * CHUNK
        layer_ring.q[0, r0 : r0 + CHUNK].copy_(kq)
        layer_ring.q[1, r0 : r0 + CHUNK].copy_(vq)
        layer_ring.s[0, r0 : r0 + CHUNK].copy_(ks)
        layer_ring.s[1, r0 : r0 + CHUNK].copy_(vs)
        new_h = (slot0 // CHUNK) % MAP
        self.tag[self.rows + new_h] = loc
        self._set_bitmap_bit(new_h)
        self.tag[r0 : r0 + CHUNK] = torch.arange(
            slot0 + 1, slot0 + CHUNK + 1, dtype=torch.int32, device=self.tag.device
        )
        self.chunk_slot0[lane, ci] = slot0
        self.chunk_pos0[lane, ci] = pos0
        self.chunk_mass_sum[lane, ci] = mass_sum
        self.chunk_mass_cnt[lane, ci] = mass_cnt
        self.chunk_is_win[lane, ci] = is_win

    def seed_prefill_batch(
        self,
        q: torch.Tensor,
        k: torch.Tensor,
        slot_mapping: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        seq_lens: torch.Tensor,
        *,
        page_size: int,
        block_table: torch.Tensor | None = None,
        out: torch.Tensor | None = None,
        scale: float | None = None,
        n_obs: int = 32,
        pool_kernel: int = 7,
    ) -> torch.Tensor:
        """Incremental chunk-by-chunk SnapKV seeding returning ``ring_dst`` for ``compress_store``."""
        return _seed_prefill_batch(
            self,
            q,
            k,
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            page_size=page_size,
            block_table=block_table,
            out=out,
            scale=scale,
            n_obs=n_obs,
            pool_kernel=pool_kernel,
        )

    def export_kept_chunks(
        self,
        lane: int,
        layer_rings: dict[Any, ImportanceRingLayer],
        *,
        pin_memory: bool = False,
        non_blocking: bool = False,
    ) -> KeptPoolSnapshot:
        """Export a lane's kept ``s8`` pool chunks for radix prefix persistence."""
        return _export_kept_chunks(
            self, lane, layer_rings, pin_memory=pin_memory, non_blocking=non_blocking
        )

    def import_kept_chunks(
        self,
        lane: int,
        snapshot: KeptPoolSnapshot,
        layer_rings: dict[Any, ImportanceRingLayer],
        *,
        non_blocking: bool = True,
    ) -> int:
        """Restore a lane's kept ``s8`` pool from a radix prefix snapshot (turn-2+ hit)."""
        return _import_kept_chunks(self, lane, snapshot, layer_rings, non_blocking=non_blocking)


__all__ = [
    "ARBITRARY_RING_W",
    "BITMAP_WORDS",
    "DEFAULT_MAX_QO_HEADS",
    "MASS_HEADER_WORDS",
    "ImportanceRing",
    "ImportanceRingLayer",
    "KeptPoolSnapshot",
    "PrefixS8Cache",
    "s8_quantize_rows",
]
