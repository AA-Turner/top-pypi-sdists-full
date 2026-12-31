# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Plan, allocate, and manage recent rings for serving engines."

from __future__ import annotations

import logging
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

import torch

from tkv.core import is_exact_head, lane_dim

logger = logging.getLogger(__name__)

#: Head dims at or above this have no SMEM decode path; tkv refuses a ring there.
RING_MAX_HEAD_DIM = 512


def ring_refusal(*, head_size: int, d_pad: int | None = None) -> str | None:
    "Return why this geometry cannot read the ring, or None if supported."
    if int(head_size) >= RING_MAX_HEAD_DIM:
        return f"head_dim {head_size} >= {RING_MAX_HEAD_DIM} has no SMEM decode path"
    if d_pad is not None and int(d_pad) != int(head_size):
        return f"head_dim {head_size} is padded to {d_pad}; the decode reads no ring there"
    if is_exact_head(int(head_size)):
        return (
            f"head_dim {head_size} is stored at its own width inside "
            f"{lane_dim(int(head_size))} lanes; the decode reads no ring there"
        )
    return None


#: The ring's rows are s8: a layer whose K and V codes are both this wide or
#: wider reads nothing finer from them. Measured on MiniCPM5-2B at 32
#: sequences (1 - TVD, ring on minus off): K2V2 +0.129, K3V3 +0.045, K4V4
#: +0.022, K5V5 +0.011, K6V6 +0.0044, K8V8 +0.0001 [-0.0000, +0.0002].
RING_CODE_BITS = 8


def ring_serves_widths(k_bits: int, v_bits: int) -> bool:
    "Return whether either code width can benefit from the ring."
    return min(int(k_bits), int(v_bits)) < RING_CODE_BITS


#: The default window, and the one it falls back to when a ring of the default
#: window for every engine sequence would take more than RING_WIDE_SHARE of the
#: KV budget. Measured on MiniCPM5-2B at 32 sequences, 1 - TVD against w 128:
#: w 64 -0.0018 at K4V4 (-0.0098 at K2V2), w 32 -0.0034 (-0.018).
RING_W_WIDE = 128
RING_W_NARROW = 64
RING_WIDE_SHARE = 0.02


#: The fewest lanes a KV budget caps the ring to: an engine always serves at
#: least this many concurrent sequences from the ring (fewer only when the
#: engine itself runs fewer).
RING_MIN_LANES = 8


def ring_lanes(engine_max_seqs: int) -> int:
    """Lanes for an engine that runs ``engine_max_seqs`` sequences at once,
    capped by ``TKV_RECENT_RING_SEQS`` when that is set."""
    from tkv.config import tkv_flags

    n = max(1, int(engine_max_seqs))
    cap = int(tkv_flags().recent_ring_seqs)
    return min(n, cap) if cap > 0 else n


@dataclass(frozen=True)
class RingPlan:
    "Geometry and allocation size for a recent ring."

    w: int
    lanes: int
    drafts: int
    max_tokens: int
    shapes: Mapping[Hashable, tuple[int, int]] = field(default_factory=dict)
    #: Rows keyed by slot chunk (:class:`~tkv.kernels.loaders.ring_slots.SlotRing`)
    #: rather than by sequence lane: the layout a page size that is not a
    #: multiple of the ring chunk needs.
    slot_keyed: bool = False
    #: Retention policy: ``"fifo"`` (newest W positions) or ``"comb"``
    #: (:class:`~tkv.kernels.loaders.importance_ring.ImportanceRing`, 16-chunk
    #: importance-driven s8 tier at equal bytes).
    policy: str = "fifo"

    @classmethod
    def for_engine(
        cls,
        *,
        max_seqs: int,
        max_tokens: int,
        shapes: Mapping[Hashable, tuple[int, int]],
        drafts: int = 0,
        page_size: int | None = None,
        kv_budget_bytes: int | None = None,
        sibling_bytes: int = 0,
        slots_only: bool = False,
    ) -> RingPlan | None:
        "Build the configured ring plan for an engine, or return None if unavailable."
        from tkv.config import tkv_flags
        from tkv.kernels.loaders.ring import CHUNK

        flags = tkv_flags()
        if not flags.recent_ring or not shapes:
            return None
        sibling = max(0, int(sibling_bytes))
        pinned = flags.recent_ring_w
        w = RING_W_WIDE if pinned is None else int(pinned)
        if w < 1:
            raise ValueError(
                f"TKV_RECENT_RING_W={w}: the ring keeps at least the newest position; "
                "set TKV_RECENT_RING=0 instead."
            )
        slot_keyed = page_size is not None and int(page_size) % CHUNK != 0
        policy = str(getattr(flags, "recent_ring_policy", "comb") or "comb")
        # Without Q/K, a multi-token writer populates FIFO tags only. A
        # one-token importance writer would see those chunks as free and
        # overwrite live prompt rows. Use one layout from sizing to decode.
        if slots_only and policy == "comb":
            logger.warning(
                "recent ring: slot-only staging cannot seed the importance pool; "
                "using FIFO for both prompt and decode"
            )
            policy = "fifo"
        if slot_keyed and policy == "comb":
            logger.warning(
                "recent ring: TKV_RECENT_RING_POLICY=comb requires page_size %% %d == 0; "
                "falling back to fifo slot-keyed ring",
                CHUNK,
            )
            policy = "fifo"
        plan = cls(
            w=w,
            lanes=ring_lanes(max_seqs),
            drafts=max(0, int(drafts)),
            max_tokens=max(1, int(max_tokens)),
            shapes=dict(shapes),
            slot_keyed=slot_keyed,
            policy=policy,
        )
        plan = plan.resolve_window(
            kv_budget_bytes, pinned=pinned is not None, sibling_bytes=sibling
        )
        share = float(flags.recent_ring_budget)
        if int(flags.recent_ring_seqs) > 0 or kv_budget_bytes is None or share <= 0:
            return plan
        capped = plan.within_budget(max(share * int(kv_budget_bytes) - sibling, 1.0))
        if capped.lanes < plan.lanes:
            logger.warning(
                "recent ring: the KV budget (TKV_RECENT_RING_BUDGET=%s) holds %d of the "
                "engine's %d sequence lanes; a sequence beyond the lanes reads its newest "
                "positions from the codes at the codec's own fidelity. Raise "
                "TKV_RECENT_RING_BUDGET (0, the default, is no cap) or set "
                "TKV_RECENT_RING_SEQS to choose the lane count.",
                flags.recent_ring_budget,
                capped.lanes,
                plan.lanes,
            )
        return capped

    def resolve_window(
        self,
        kv_budget_bytes: int | None,
        *,
        pinned: bool = False,
        sibling_bytes: int = 0,
    ) -> RingPlan:
        "Apply the shared window policy to this plan."
        from dataclasses import replace

        if (
            not pinned
            and kv_budget_bytes is not None
            and self.w == RING_W_WIDE
            and self.nbytes + max(0, int(sibling_bytes)) > RING_WIDE_SHARE * int(kv_budget_bytes)
        ):
            return replace(self, w=RING_W_NARROW)
        return self

    def why(self, kv_budget_bytes: int | None) -> str:
        """How this plan's lanes and window were chosen, for the boot log."""
        from tkv.config import tkv_flags

        flags = tkv_flags()
        lanes = (
            "TKV_RECENT_RING_SEQS"
            if int(flags.recent_ring_seqs) > 0
            else "TKV_RECENT_RING_BUDGET"
            if float(flags.recent_ring_budget) > 0
            else "a lane per sequence the engine can run"
        )
        if flags.recent_ring_w is not None:
            window = "TKV_RECENT_RING_W"
        elif self.w == RING_W_NARROW:
            window = f"{RING_W_WIDE} positions would exceed {RING_WIDE_SHARE:.0%} of the KV budget"
        else:
            window = f"{RING_W_WIDE} positions fit {RING_WIDE_SHARE:.0%} of the KV budget"
        of = (
            f", {self.nbytes / kv_budget_bytes:.2%} of the {kv_budget_bytes / 2**30:.2f} GiB "
            "KV budget"
            if kv_budget_bytes
            else ""
        )
        return (
            f"{self.lanes} lanes ({lanes}), w={self.w} ({window}), "
            f"{self.nbytes / 2**20:.1f} MiB{of}"
        )

    def within_budget(self, nbytes: float) -> RingPlan:
        "Return this plan with its lane count reduced to fit the byte budget."
        from dataclasses import replace

        if nbytes <= 0 or self.nbytes <= nbytes:
            return self
        lo, hi = min(RING_MIN_LANES, self.lanes), self.lanes
        # nbytes grows with the lanes: the largest lane count that fits.
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if replace(self, lanes=mid).nbytes <= nbytes:
                lo = mid
            else:
                hi = mid - 1
        return replace(self, lanes=lo)

    @property
    def chunks(self) -> int:
        from tkv.kernels.loaders.ring import chunks_per_lane
        from tkv.kernels.loaders.ring_slots import slot_ring_chunks

        if self.slot_keyed:
            return slot_ring_chunks(self.w, self.lanes, self.drafts)
        return self.lanes * chunks_per_lane(self.w, self.drafts)

    @property
    def rows(self) -> int:
        from tkv.kernels.loaders.ring import CHUNK

        return self.chunks * CHUNK

    @property
    def nbytes(self) -> int:
        "Total bytes allocated by this plan."
        from tkv.kernels.loaders.importance_ring import ImportanceRing
        from tkv.kernels.loaders.ring import MAP, S8Ring
        from tkv.kernels.loaders.ring_slots import SlotRing

        rows = self.rows
        if self.slot_keyed:
            shared = SlotRing.shared_bytes(self.chunks)
        else:
            shared = (
                (rows + MAP) * 4 + rows * 8 + 2 * self.lanes * 4 + S8Ring.lane_of_bytes(self.lanes)
            )
            if self.policy == "comb":
                shared += ImportanceRing.state_bytes(self.w, self.lanes, self.drafts)
        layers = sum(rows * S8Ring.bytes_per_row(h, d) for h, d in self.shapes.values())
        return shared + layers + self.max_tokens * 8

    def engine_ring(self, device: Any) -> Any:
        """A fresh engine-wide ring of this plan's layout and geometry."""
        from tkv.kernels.loaders.importance_ring import ImportanceRing
        from tkv.kernels.loaders.ring import S8Ring
        from tkv.kernels.loaders.ring_slots import SlotRing

        if self.slot_keyed:
            return SlotRing.with_chunks(
                w=self.w, chunks=self.chunks, device=device, drafts=self.drafts
            )
        if self.policy == "comb":
            return ImportanceRing.with_lanes(
                w=self.w, lanes=self.lanes, device=device, drafts=self.drafts
            )
        return S8Ring.with_lanes(w=self.w, lanes=self.lanes, device=device, drafts=self.drafts)

    def allocate(self, *, device: Any, page_size: int) -> RecentRing:
        from tkv.kernels.loaders.ring import CHUNK

        if not self.slot_keyed and int(page_size) % CHUNK:
            raise ValueError(
                f"recent ring: page size {page_size} is not a multiple of {CHUNK}; a "
                "lane chunk must be contiguous in slot space (plan a slot-keyed ring)"
            )
        ring = self.engine_ring(device)
        layers = {key: ring.layer(int(h), int(d), device) for key, (h, d) in self.shapes.items()}
        dst = torch.full((self.max_tokens,), -1, dtype=torch.int64, device=device)
        return RecentRing(plan=self, ring=ring, layers=layers, dst=dst, page_size=int(page_size))


@dataclass
class RecentRing:
    """An allocated ring: the engine-wide :class:`S8Ring`, one
    :class:`~tkv.kernels.loaders.ring.RingLayer` per KV owner, and the
    persistent per-token row buffer every step stages into."""

    plan: RingPlan
    ring: Any  # S8Ring
    layers: dict[Hashable, Any]  # owner -> RingLayer
    dst: torch.Tensor
    page_size: int
    attached: int = 0
    #: Widest batch (sequences) any stage has seen. Read off the step's
    #: ``cu_seqlens_q`` length, so it is a host-side shape and costs no sync;
    #: a captured graph stages once, at capture, with the captured batch's width.
    peak_seqs: int = 0
    #: Stages whose batch was wider than the plan's lanes: each of those steps
    #: has sequences that read the codes instead of the ring.
    steps_over_lanes: int = 0
    _over_logged: bool = field(default=False, repr=False)

    def tensors(self) -> list[torch.Tensor]:
        out = [*self.ring.tensors(), self.dst]
        for layer in self.layers.values():
            out += list(layer.tensors())
        return out

    @property
    def nbytes(self) -> int:
        """Bytes held, read off the tensors themselves."""
        return sum(int(t.numel() * t.element_size()) for t in self.tensors())

    def keep(self, owners: Iterable[Hashable]) -> list[Hashable]:
        "Remove layers not owned by the specified owners and return removed owners."
        keep = set(owners)
        dropped = [k for k in self.layers if k not in keep]
        for k in dropped:
            del self.layers[k]
        return dropped

    def attach(self, core: Any, owner: Hashable) -> bool:
        "Attach the core to its owner's ring layer, if present."
        layer = self.layers.get(owner)
        if layer is None:
            return False
        if getattr(core, "_ring", None) is not layer:
            core.attach_ring(layer)
            self.attached += 1
        core._recent_ring = self
        return True

    def stage(
        self,
        slot_mapping: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        seq_lens: torch.Tensor,
        *,
        block_table: torch.Tensor | None,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Stage a step's tokens and return their row indices."
        n = int(slot_mapping.shape[0])
        self._note_demand(int(cu_seqlens_q.shape[0]) - 1)
        if out is None:
            out = self.dst if n <= self.dst.shape[0] else self._overflow(n)
        return self.ring.stage_batch(
            slot_mapping,
            cu_seqlens_q,
            seq_lens,
            page_size=self.page_size,
            out=out,
            block_table=block_table,
        )

    def _note_demand(self, seqs: int) -> None:
        "Track batches wider than the ring's lane count."
        self.peak_seqs = max(self.peak_seqs, seqs)
        if seqs <= self.plan.lanes:
            return
        self.steps_over_lanes += 1
        if not self._over_logged:
            self._over_logged = True
            logger.info(
                "TKV recent ring: a step carries %d sequences but the ring has %d lane(s); "
                "sequences beyond them read the codes at the codec's fidelity, not the "
                "ring's. The ring has a lane per sequence the engine can run unless "
                "TKV_RECENT_RING_SEQS or TKV_RECENT_RING_BUDGET lowers it.",
                seqs,
                self.plan.lanes,
            )

    def _overflow(self, n: int) -> torch.Tensor:
        # The row buffer is sized for every step a graph can capture; a wider
        # eager step (a prefill chunk past the plan) takes a transient buffer.
        if self.dst.is_cuda and torch.cuda.is_current_stream_capturing():
            raise RuntimeError(
                f"recent ring: a captured step of {n} tokens exceeds the ring's "
                f"{self.dst.shape[0]}-token row buffer"
            )
        return torch.empty(n, dtype=torch.int64, device=self.dst.device)

    def rows_for_step(
        self,
        meta: Any,
        slot_mapping: torch.Tensor,
        *,
        block_table: torch.Tensor | None = None,
        query: torch.Tensor | None = None,
        key: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Stage and return this step's rows, reusing rows stored on metadata."
        from tkv.runtime.page_metadata import _capture_stamp

        stamp = _capture_stamp()
        if getattr(meta, "_tq_ring_stamp", None) == stamp:
            rows = getattr(meta, "_tq_ring_dst", None)
            if rows is not None:
                return rows
        bt = meta.block_table if block_table is None else block_table
        n = int(slot_mapping.shape[0])
        b = int(meta.seq_lens.shape[0])
        if (
            self.plan.policy == "comb"
            and query is not None
            and key is not None
            and n > b
            and hasattr(self.ring, "seed_prefill_batch")
        ):
            self._note_demand(int(meta.query_start_loc.shape[0]) - 1)
            out = self.dst if n <= self.dst.shape[0] else self._overflow(n)
            rows = self.ring.seed_prefill_batch(
                query,
                key,
                slot_mapping,
                meta.query_start_loc,
                meta.seq_lens,
                page_size=self.page_size,
                block_table=bt,
                out=out,
            )
        else:
            rows = self.stage(
                slot_mapping,
                meta.query_start_loc,
                meta.seq_lens,
                block_table=bt,
            )
        try:
            meta._tq_ring_dst = rows
            meta._tq_ring_stamp = stamp
        except AttributeError:
            pass  # a slotted struct restages per layer: correct, just unhoisted
        return rows

    def invalidate(self, slots: torch.Tensor) -> None:
        "Invalidate rows associated with slots written outside staging."
        self.ring.invalidate(slots)

    def warm(self, *, max_seqs: int, block_cols: int) -> int:
        "Warm stage and invalidate kernels for the supported batch widths; return launch count."
        dev = self.dst.device
        scratch = self.plan.engine_ring(dev)
        cols = max(1, int(block_cols))
        launches = 0
        top = max(1, int(max_seqs))
        b = 1
        while True:
            # Every slot on the null page: the kernels run, nothing is kept.
            slots = torch.zeros(b, dtype=torch.int64, device=dev)
            cu = torch.arange(b + 1, dtype=torch.int32, device=dev)
            lens = torch.ones(b, dtype=torch.int32, device=dev)
            table = torch.zeros(b, cols, dtype=torch.int32, device=dev)
            out = torch.empty(b, dtype=torch.int64, device=dev)
            scratch.stage_batch(
                slots, cu, lens, page_size=self.page_size, out=out, block_table=table
            )
            launches += 1
            if b >= top:
                break
            b *= 2
        scratch.invalidate(torch.full((1,), -1, dtype=torch.int64, device=dev))
        return launches + 1

    def describe(self, engine: str) -> str:
        p = self.plan
        return (
            f"TKV recent ring ({engine}): w={p.w}, "
            f"{'slot-keyed' if p.slot_keyed else 'lanes'} for {p.lanes} sequence(s) and "
            f"{p.drafts} draft(s), {self.ring.rows} rows; {len(self.layers)} ring "
            f"layer(s), {self.attached} attached so far; "
            f"{self.nbytes / 2**20:.2f} MiB, {self.nbytes / max(p.lanes, 1) / 2**20:.3f} "
            "MiB per sequence."
        )


__all__ = [
    "RING_CODE_BITS",
    "RING_MAX_HEAD_DIM",
    "RecentRing",
    "RingPlan",
    "ring_lanes",
    "ring_refusal",
    "ring_serves_widths",
]
