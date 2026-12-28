# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Prefill SnapKV seeding and host-pinned radix prefix cache for ``ImportanceRing``."""

from __future__ import annotations

import math
from collections import OrderedDict
from collections.abc import Hashable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import torch
import torch.nn.functional as F

from tkv.kernels.loaders.ring import CHUNK, MAP

if TYPE_CHECKING:
    from tkv.kernels.loaders.importance_ring import ImportanceRing, ImportanceRingLayer

try:
    import triton
    import triton.language as tl

    from tkv.kernels.loaders.ring import stage_jit
except ImportError:  # pragma: no cover - CPU-only installs
    triton = None


if triton is not None:

    @stage_jit
    def _restore_comb_lane_kernel(
        lane_i,
        n_restore,
        old_slot0_ptr,
        new_slot0_ptr,
        tag_ptr,
        rows,
        k_chunks,
        K_PAD: tl.constexpr,
        C: tl.constexpr,
        M: tl.constexpr,
    ):
        """Clear old map/bitmap/tags for ``lane_i`` and populate restored ``n_restore`` chunks.

        Single on-device launch with zero host sync (CUDA-graph-safe and async-H2D-safe).
        """
        ci = tl.arange(0, K_PAD)
        ok = ci < k_chunks
        base = lane_i.to(tl.int64) * k_chunks

        # 1. Clear old map entries, bitmap bits, and 16-row tags for this lane
        old_s0 = tl.load(old_slot0_ptr + base + ci, mask=ok, other=-1)
        old_occ = ok & (old_s0 >= 0)
        old_loc = base + ci
        old_h = (old_s0 // C) % M
        cur_map = tl.load(tag_ptr + rows + old_h, mask=old_occ, other=-1)
        owns = old_occ & (cur_map == old_loc.to(tl.int32))
        tl.store(tag_ptr + rows + old_h, tl.full([K_PAD], -1, dtype=tl.int32), mask=owns)
        old_bw = (old_h >> 5).to(tl.int64)
        old_bit = (tl.zeros([K_PAD], dtype=tl.int32) + 1) << (old_h & 31).to(tl.int32)
        tl.atomic_and(tag_ptr + rows + M + old_bw, ~old_bit, mask=owns)
        cz = tl.arange(0, C)
        tl.store(
            tag_ptr + (old_loc[:, None] * C + cz[None, :]),
            tl.zeros([K_PAD, C], dtype=tl.int32),
            mask=ok[:, None],
        )
        tl.debug_barrier()

        # 2. Populate restored chunks [0..n_restore)
        rest = (ci < n_restore) & ok
        new_s0 = tl.load(new_slot0_ptr + ci, mask=rest, other=-1)
        valid = rest & (new_s0 >= 0)
        new_loc = base + ci
        new_h = (new_s0 // C) % M
        tl.store(tag_ptr + rows + new_h, new_loc.to(tl.int32), mask=valid)
        new_bw = (new_h >> 5).to(tl.int64)
        new_bit = (tl.zeros([K_PAD], dtype=tl.int32) + 1) << (new_h & 31).to(tl.int32)
        tl.atomic_or(tag_ptr + rows + M + new_bw, new_bit, mask=valid)
        tl.store(
            tag_ptr + (new_loc[:, None] * C + cz[None, :]),
            (new_s0[:, None] + 1 + cz[None, :]).to(tl.int32),
            mask=valid[:, None],
        )


def _pow2(n: int) -> int:
    p = 1
    while p < max(1, int(n)):
        p *= 2
    return p


@dataclass
class KeptPoolSnapshot:
    """Radix-prefix-persistable snapshot of one lane's kept ``s8`` pool chunks.

    When created with ``pin_memory=True``, all tensors reside in page-locked host
    memory so turn-2+ prefix hits restore with a single async H2D copy.
    """

    slot0: torch.Tensor  # [n_kept] int64
    pos0: torch.Tensor  # [n_kept] int64
    mass_sum: torch.Tensor  # [n_kept] float32
    mass_cnt: torch.Tensor  # [n_kept] float32
    # Per-layer (q_chunks: [2, n_kept * CHUNK, H_kv, D] int8, s_chunks: [2, n_kept * CHUNK, H_kv] fp32)
    layer_rows: dict[Any, tuple[torch.Tensor, torch.Tensor]]


def _snapkv_c16_scores(
    q_obs: torch.Tensor,
    k_seq: torch.Tensor,
    *,
    scale: float | None = None,
    pool_kernel: int = 7,
) -> torch.Tensor:
    """Compute SnapKV 16-token chunk scores ``[n_c16]`` on-device (rotation-invariant)."""
    chunk_len = int(k_seq.shape[0])
    n_c16 = chunk_len // CHUNK
    usable = n_c16 * CHUNK
    h_q = int(q_obs.shape[1])
    h_kv = int(k_seq.shape[1])
    d = int(k_seq.shape[2])
    gqa = h_q // h_kv
    attn_scale = float(scale) if scale is not None else 1.0 / math.sqrt(d)

    k_exp = k_seq[:usable].float().repeat_interleave(gqa, dim=1)  # [usable, H_q, D]
    qf = q_obs.float()  # [N, H_q, D]
    n_obs = int(qf.shape[0])
    logits = torch.einsum("nhd,thd->hnt", qf, k_exp) * attn_scale
    q_pos = torch.arange(usable - n_obs, usable, device=k_seq.device).unsqueeze(1)
    k_pos = torch.arange(usable, device=k_seq.device).unsqueeze(0)
    logits = logits.masked_fill((k_pos > q_pos).unsqueeze(0), float("-inf"))
    probs = F.softmax(logits, dim=-1)  # [H_q, N, usable]
    tok_scores = probs.mean(dim=(0, 1))  # [usable]
    if pool_kernel > 1 and usable >= pool_kernel:
        pad = pool_kernel // 2
        tok_scores = F.max_pool1d(
            tok_scores.view(1, 1, -1), kernel_size=pool_kernel, stride=1, padding=pad
        ).view(-1)[:usable]
    return tok_scores.view(n_c16, CHUNK).sum(dim=-1)  # [n_c16]


def seed_prefill_batch(
    ring: ImportanceRing,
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
    """Incremental chunk-by-chunk SnapKV prefill seeding returning ``ring_dst`` for ``compress_store``.

    For each sequence in the prefill batch:
    - If ``pos_start == 0`` (fresh prompt), resets the lane; if ``pos_start > 0``
      (chunk 2+ of chunked prefill, or suffix after a prefix-hit restore), graduates
      prior window chunks to pool candidates so earlier chunks compete fairly with new ones.
    - Scores all complete 16-token chunks in the current prefill chunk via SnapKV
      (using the last ``min(n_obs, q_len)`` queries), merges top ``pool_chunks``
      candidates against existing pool chunks, and places the newest ``win_chunks``
      chunks (plus any partial tail) into the recent window.
    - Populates ``dst`` (``[N]`` int64) with ring row indices for chosen tokens and
      ``-1`` for archival-only tokens, so ``compress_store(..., ring_dst=dst)`` writes
      the exact rotated ``s8`` rows across every layer with zero extra quantization.
    """
    n = int(slot_mapping.shape[0])
    b = int(seq_lens.shape[0])
    dev = slot_mapping.device
    dst = out if out is not None else torch.full((n,), -1, dtype=torch.int64, device=dev)
    dst[:n].fill_(-1)
    if n == 0 or b == 0:
        return dst

    owned = ring.base.page_lane is not None and block_table is not None
    if owned:
        lanes = ring.base.assign_lanes(cu_seqlens_q, seq_lens, block_table, page_size=page_size).to(
            torch.int64
        )
    else:
        lanes = torch.arange(b, dtype=torch.int64, device=dev)
        lanes = torch.where(lanes < ring.lanes, lanes, torch.full_like(lanes, -1))

    cu_list = cu_seqlens_q.tolist()
    sl_list = seq_lens.tolist()
    lane_list = lanes.tolist()
    slots_all = slot_mapping.to(torch.int64)
    ps = int(page_size)

    for bi in range(b):
        li = int(lane_list[bi])
        if li < 0 or li >= ring.lanes:
            continue
        start = int(cu_list[bi])
        end = int(cu_list[bi + 1])
        q_len = end - start
        if q_len <= 0:
            continue
        seq_len = int(sl_list[bi])
        pos_start = seq_len - q_len
        seq_slots = slots_all[start:end]

        if owned:
            valid_s = seq_slots[seq_slots >= ps]
            if valid_s.numel() > 0:
                ring.base.page_lane.index_put_(
                    (valid_s // ps,),
                    torch.full((valid_s.numel(),), li, dtype=torch.int32, device=dev),
                )

        n_c16 = q_len // CHUNK
        if n_c16 == 0:
            # Short continuation (< 16 tokens) or decode row in mixed batch: stage token by token
            lane_t = torch.tensor([li], dtype=torch.int64, device=dev)
            for off in range(q_len):
                sl = seq_slots[off : off + 1]
                if int(sl.item()) < ps:
                    continue
                pos_t = torch.tensor([pos_start + off + 1], dtype=torch.int32, device=dev)
                dst[start + off : start + off + 1] = ring.stage_decode_step(lane_t, sl, pos_t)
            continue

        if pos_start == 0:
            ring.reset_lane(li)
        else:
            # Chunk 2+ of chunked prefill or turn-2+ suffix after prefix restore:
            # graduate previous window chunks into pool candidates so they compete by score.
            prev_win = (ring.chunk_slot0[li] >= 0) & (ring.chunk_is_win[li] != 0)
            if prev_win.any():
                ring.chunk_is_win[li, prev_win] = 0

        obs = min(int(n_obs), q_len)
        q_obs = q[end - obs : end]
        k_seq = k[start:end]
        c16_scores = _snapkv_c16_scores(q_obs, k_seq, scale=scale, pool_kernel=pool_kernel)
        # Scale local softmax mass by chunk share of total sequence length so short
        # continuation/suffix chunks do not overwhelm earlier prefix chunks.
        usable = n_c16 * CHUNK
        if pos_start > 0 and usable > 0:
            c16_scores = c16_scores * (float(usable) / float(pos_start + usable))

        n_win_new = min(ring.win_chunks, n_c16)
        n_pool_cand = n_c16 - n_win_new

        def _claim_chunk(
            c_idx: int,
            sc_val: float,
            is_win_flag: int,
            *,
            _li: int = li,
            _seq_slots: torch.Tensor = seq_slots,
            _pos_start: int = pos_start,
            _start: int = start,
        ) -> None:
            slot0 = int(_seq_slots[c_idx * CHUNK].item())
            if slot0 < ps:
                return
            pos0 = _pos_start + c_idx * CHUNK
            target_ci = ring._select_pool_slot(_li, float("inf") if is_win_flag else sc_val)
            if target_ci < 0:
                return
            loc = _li * ring.k_chunks + target_ci
            old_s0 = int(ring.chunk_slot0[_li, target_ci].item())
            if old_s0 >= 0:
                old_h = (old_s0 // CHUNK) % MAP
                if int(ring.tag[ring.rows + old_h].item()) == loc:
                    ring.tag[ring.rows + old_h] = -1
                    ring._clear_bitmap_bit(old_h)
            new_h = (slot0 // CHUNK) % MAP
            r0 = loc * CHUNK
            ring.tag[ring.rows + new_h] = loc
            ring._set_bitmap_bit(new_h)
            ring.tag[r0 : r0 + CHUNK] = torch.arange(
                slot0 + 1, slot0 + CHUNK + 1, dtype=torch.int32, device=dev
            )
            ring.chunk_slot0[_li, target_ci] = slot0
            ring.chunk_pos0[_li, target_ci] = pos0
            ring.chunk_mass_sum[_li, target_ci] = sc_val
            ring.chunk_mass_cnt[_li, target_ci] = 1.0
            ring.chunk_is_win[_li, target_ci] = is_win_flag
            dst[_start + c_idx * CHUNK : _start + (c_idx + 1) * CHUNK] = torch.arange(
                r0, r0 + CHUNK, dtype=torch.int64, device=dev
            )

        if ring.pool_chunks > 0 and n_pool_cand > 0:
            k_pick = min(ring.pool_chunks, n_pool_cand)
            top_scores, top_c = torch.topk(c16_scores[:n_pool_cand], k=k_pick)
            for sc_t, c_idx_t in zip(top_scores.tolist(), top_c.tolist(), strict=True):
                _claim_chunk(int(c_idx_t), float(sc_t), 0)

        for j in range(n_win_new):
            c_idx = n_pool_cand + j
            _claim_chunk(c_idx, float(c16_scores[c_idx].item()), 1)

        # Stage any partial tail (< CHUNK tokens at the very end of the chunk)
        rem = q_len - n_c16 * CHUNK
        if rem > 0:
            lane_t = torch.tensor([li], dtype=torch.int64, device=dev)
            for off in range(n_c16 * CHUNK, q_len):
                sl = seq_slots[off : off + 1]
                if int(sl.item()) < ps:
                    continue
                pos_t = torch.tensor([pos_start + off + 1], dtype=torch.int32, device=dev)
                dst[start + off : start + off + 1] = ring.stage_decode_step(lane_t, sl, pos_t)

    return dst


def export_kept_chunks(
    ring: ImportanceRing,
    lane: int,
    layer_rings: dict[Any, ImportanceRingLayer],
    *,
    pin_memory: bool = False,
    non_blocking: bool = False,
) -> KeptPoolSnapshot:
    """Export a lane's kept ``s8`` pool chunks for radix prefix persistence.

    When ``pin_memory=True`` on CUDA, copies into page-locked host memory (async when
    ``non_blocking=True``) so turn-2+ prefix hits restore with a single async H2D copy.
    """
    li = int(lane)
    kept = (ring.chunk_slot0[li] >= 0).nonzero(as_tuple=False).view(-1)
    row_idx = (
        (li * ring.k_chunks + kept).unsqueeze(1) * CHUNK
        + torch.arange(CHUNK, device=kept.device).unsqueeze(0)
    ).reshape(-1)

    def _copy(t: torch.Tensor) -> torch.Tensor:
        if pin_memory and t.is_cuda:
            out = torch.empty(t.shape, dtype=t.dtype, device="cpu", pin_memory=True)
            out.copy_(t, non_blocking=non_blocking)
            return out
        return t.clone()

    layer_rows: dict[Any, tuple[torch.Tensor, torch.Tensor]] = {}
    for key, lr in layer_rings.items():
        layer_rows[key] = (_copy(lr.q[:, row_idx]), _copy(lr.s[:, row_idx]))
    return KeptPoolSnapshot(
        slot0=_copy(ring.chunk_slot0[li, kept]),
        pos0=_copy(ring.chunk_pos0[li, kept]),
        mass_sum=_copy(ring.chunk_mass_sum[li, kept]),
        mass_cnt=_copy(ring.chunk_mass_cnt[li, kept]),
        layer_rows=layer_rows,
    )


def import_kept_chunks(
    ring: ImportanceRing,
    lane: int,
    snapshot: KeptPoolSnapshot,
    layer_rings: dict[Any, ImportanceRingLayer],
    *,
    non_blocking: bool = True,
) -> int:
    """Restore a lane's kept ``s8`` pool from a radix prefix snapshot (turn-2+ hit).

    Uses a single async H2D copy per tensor (when ``snapshot`` is host-pinned) and a
    single on-device Triton kernel to update tags, map, and kept-bitmap with zero host sync.
    """
    li = int(lane)
    n = min(int(snapshot.slot0.numel()), ring.k_chunks)
    dev = ring.chunk_slot0.device
    if n == 0:
        ring.reset_lane(li)
        return 0

    if triton is not None and dev.type == "cuda":
        # Async H2D copy of slot0 into a temporary device view (or directly into ring metadata
        # AFTER reading old_slot0 in _restore_comb_lane_kernel!)
        new_s0 = torch.empty(n, dtype=torch.int64, device=dev)
        new_s0.copy_(snapshot.slot0[:n], non_blocking=non_blocking)
        _restore_comb_lane_kernel[(1,)](
            li,
            n,
            ring.chunk_slot0,
            new_s0,
            ring.tag,
            ring.rows,
            ring.k_chunks,
            K_PAD=_pow2(ring.k_chunks),
            C=CHUNK,
            M=MAP,
        )
        ring.chunk_slot0[li].fill_(-1)
        ring.chunk_pos0[li].fill_(-1)
        ring.chunk_mass_sum[li].zero_()
        ring.chunk_mass_cnt[li].zero_()
        ring.chunk_is_win[li].zero_()
        ring.chunk_lse[li * ring.k_chunks : (li + 1) * ring.k_chunks].fill_(-1e30)

        ring.chunk_slot0[li, :n].copy_(new_s0)
        ring.chunk_pos0[li, :n].copy_(snapshot.pos0[:n], non_blocking=non_blocking)
        ring.chunk_mass_sum[li, :n].copy_(snapshot.mass_sum[:n], non_blocking=non_blocking)
        ring.chunk_mass_cnt[li, :n].copy_(snapshot.mass_cnt[:n], non_blocking=non_blocking)
    else:
        ring.reset_lane(li)
        for ci in range(n):
            slot0 = int(snapshot.slot0[ci].item())
            loc = li * ring.k_chunks + ci
            r0 = loc * CHUNK
            h = (slot0 // CHUNK) % MAP
            ring.tag[ring.rows + h] = loc
            ring._set_bitmap_bit(h)
            ring.tag[r0 : r0 + CHUNK] = torch.arange(
                slot0 + 1, slot0 + CHUNK + 1, dtype=torch.int32, device=dev
            )
            ring.chunk_slot0[li, ci] = slot0
            ring.chunk_pos0[li, ci] = snapshot.pos0[ci]
            ring.chunk_mass_sum[li, ci] = snapshot.mass_sum[ci]
            ring.chunk_mass_cnt[li, ci] = snapshot.mass_cnt[ci]
            ring.chunk_is_win[li, ci] = 0

    dst_r0 = li * ring.k_chunks * CHUNK
    dst_r1 = dst_r0 + n * CHUNK
    for key, lr in layer_rings.items():
        if key in snapshot.layer_rows:
            q_src, s_src = snapshot.layer_rows[key]
            lr.q[:, dst_r0:dst_r1].copy_(q_src[:, : n * CHUNK], non_blocking=non_blocking)
            lr.s[:, dst_r0:dst_r1].copy_(s_src[:, : n * CHUNK], non_blocking=non_blocking)
    return n


class PrefixS8Cache:
    """Bounded LRU host-pinned ``s8`` pool cache for turn-2+ radix prefix hits."""

    def __init__(self, max_entries: int = 64, *, pin_memory: bool = True) -> None:
        self.max_entries = max(1, int(max_entries))
        self.pin_memory = bool(pin_memory)
        self._entries: OrderedDict[Hashable, KeptPoolSnapshot] = OrderedDict()

    def __len__(self) -> int:
        return len(self._entries)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._entries

    def save(
        self,
        key: Hashable,
        ring: ImportanceRing,
        lane: int,
        layer_rings: dict[Any, ImportanceRingLayer],
        *,
        non_blocking: bool = True,
    ) -> KeptPoolSnapshot:
        """Snapshot ``lane``'s kept ``s8`` chunks under ``key`` (host-pinned on CUDA)."""
        snap = export_kept_chunks(
            ring,
            lane,
            layer_rings,
            pin_memory=self.pin_memory,
            non_blocking=non_blocking,
        )
        self._entries[key] = snap
        self._entries.move_to_end(key)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)
        return snap

    def restore(
        self,
        key: Hashable,
        ring: ImportanceRing,
        lane: int,
        layer_rings: dict[Any, ImportanceRingLayer],
        *,
        non_blocking: bool = True,
    ) -> int:
        """Restore ``key``'s snapshot into ``lane`` via a single async H2D copy. Returns 0 on miss."""
        snap = self._entries.get(key)
        if snap is None:
            return 0
        self._entries.move_to_end(key)
        return import_kept_chunks(ring, lane, snap, layer_rings, non_blocking=non_blocking)

    def invalidate(self, key: Hashable) -> bool:
        return self._entries.pop(key, None) is not None

    def clear(self) -> None:
        self._entries.clear()


__all__ = [
    "KeptPoolSnapshot",
    "PrefixS8Cache",
    "export_kept_chunks",
    "import_kept_chunks",
    "seed_prefill_batch",
]
