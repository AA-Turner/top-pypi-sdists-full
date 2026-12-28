# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Measure and publish verify split tables."

from __future__ import annotations

import functools
import logging
import math
import os
import random
import statistics
import time
from collections.abc import Callable, Sequence

import torch

from tkv.config import tkv_flags
from tkv.kernels.cuda.prefill.verify_splits import VERIFY_SPLIT_CANDIDATES
from tkv.runtime._autotune_cache import _stream_capturing
from tkv.runtime._autotune_io import _fingerprint_sha8
from tkv.runtime._autotune_timing import _is_unrecoverable_cuda_error
from tkv.runtime.attend.verify_split_scratch import (
    ObtainableBytes,
    PriceScenario,
    ScratchMeter,
    codec_bytes_per_token,
    device_obtainable_bytes,
    is_oom,
    scenario_bytes,
)
from tkv.runtime.attend.verify_split_table import (
    LOADER_TKV,
    ROUTE_TURBO_ATTN_INT8,
    VERIFY_PICK_MARKER,
    VerifyShape,
    context_ladder,
    load_cached_verify_table,
    load_verify_incumbents,
    parse_ring_key,
    publish_verify_split_table,
    published_verify_split_table,
    save_cached_verify_table,
    save_verify_incumbents,
    scenarios,
    selection_detail,
    verify_cache_path,
    verify_split_fingerprint,
)

logger = logging.getLogger(__name__)

#: Most calls captured per graph and most replays per round. This runs inside
#: boot, so the replay budget is spent on more, shorter rounds: the rounds are
#: what the selection's every-round margin and spread are read from.
_CALLS_PER_GRAPH = 5
_ROUNDS = 5
_REPS = 5
_EAGER_WARMUPS = 2

#: GPU time one timed round of a sweep cell has to cover (:func:`_schedule`).
#: A launch of a wide batch over a long context runs for a millisecond, so a
#: fixed number of calls spends the boot on the cells that need repeating least.
_ROUND_US = 2000.0

#: A split count this far behind the best one, as a fraction of the best time in
#: the batch's heaviest scenario, is not timed in the batch's lighter scenarios.
#: The pick minimises the worst ABSOLUTE regret, and a lighter scenario has less
#: of it to give back. The smallest count is timed everywhere whatever it lost: it
#: sets the best time of the short contexts, which is what regret is counted from.
_SCREEN_MARGIN = 0.5

#: ``(batch, contexts, candidates) -> {splits: microseconds per round}`` (a
#: bare float is one round). The sweep takes its timer as an argument so a
#: test drives the ladder and the selection with a stub rather than a GPU.
TimeScenario = Callable[[int, list[int], tuple[int, ...]], dict[int, "float | list[float]"]]

_KERNEL_SOURCE_ID: str | None = None


#: Suffixes of the files under the prefill package that ARE the kernels
#: the sweep times: the CuTeDSL mainloops and their dispatch (``.py``) and
#: the hand-written CUDA kernels (``.cu`` / ``.cuh``) the launchers build.
_KERNEL_SOURCE_SUFFIXES = (".py", ".cu", ".cuh")


def kernel_source_files() -> list[tuple[str, str]]:

    from tkv.kernels import cuda_prefill_split_combine as combine
    from tkv.kernels.cuda import prefill as prefill_pkg

    root = os.path.dirname(os.path.abspath(prefill_pkg.__file__))
    files = [
        (name, os.path.join(root, name))
        for name in sorted(os.listdir(root))
        if name.endswith(_KERNEL_SOURCE_SUFFIXES)
    ]
    files.append(("combine.py", os.path.abspath(combine.__file__)))
    files.append(("combine.cu", os.path.abspath(combine._COMBINE_CU)))
    return files


def kernel_source_id() -> str:
    "Return a digest of the kernel sources timed by the sweep."
    global _KERNEL_SOURCE_ID
    if _KERNEL_SOURCE_ID is None:
        from tkv.kernels import _jit_common
        from tkv.runtime._layout_domain import _layout_domain_id

        # The slot layout travels into the kernel as runtime offsets, so no
        # source digest sees a layout change, yet it moves the bytes the
        # timed reads touch: key on what the layout answers too.
        _KERNEL_SOURCE_ID = (
            f"{_jit_common._content_digest(kernel_source_files())}-{_layout_domain_id()}"
        )
    # A pooled launch walks other slices per sequence than a fixed one.
    return _KERNEL_SOURCE_ID + ("-pool" if tkv_flags().mtp_prefill_split_pool else "")


# ── Scratch sizing ─────────────────────────────────────────────────────


def cache_bytes(
    batch: int, contexts: Sequence[int], *, page_size: int, block_m: int, bytes_per_token: int
) -> int:
    """Bytes the synthetic paged cache for one scenario occupies."""
    longest = max(contexts) + int(block_m)
    pages = (longest + page_size - 1) // page_size
    return int(batch) * pages * page_size * int(bytes_per_token)


def fit_ladder(
    rungs: tuple[int, ...],
    *,
    max_num_seqs: int,
    page_size: int,
    block_m: int,
    bytes_per_token: int,
    budget_bytes: int,
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    "Return rungs kept and dropped to fit the scratch budget."
    kept = tuple(rungs)
    dropped: list[int] = []
    while len(kept) > 1:
        widest = cache_bytes(
            max_num_seqs,
            [kept[-1]],
            page_size=page_size,
            block_m=block_m,
            bytes_per_token=bytes_per_token,
        )
        if widest <= budget_bytes:
            break
        dropped.append(kept[-1])
        kept = kept[:-1]
    return kept, tuple(reversed(dropped))


def scratch_budget_bytes(device, obtainable: ObtainableBytes | None = None) -> int:
    "Return the scratch memory budget available to the sweep."
    from tkv.runtime._autotune_warm import _SCRATCH_BUDGET_BYTES

    have = (obtainable or device_obtainable_bytes(device))()
    return int(_SCRATCH_BUDGET_BYTES if have is None else min(_SCRATCH_BUDGET_BYTES, have))


# ── The served call, per loader ────────────────────────────────────────


def _schedule(call_us: float, round_us: float | None) -> tuple[int, int]:
    """``(calls per graph, replays per round)`` for calls of ``call_us``.

    The fewest whose timed calls cover ``round_us``, never more than the full schedule.
    """
    if round_us is None:
        return _CALLS_PER_GRAPH, _REPS
    need = max(1, math.ceil(round_us / max(call_us, 1e-3)))
    calls = min(_CALLS_PER_GRAPH, need)
    return calls, min(_REPS, -(-need // calls))


class _GraphTimer:
    "Time verify calls for one shape and scenario."

    def __init__(
        self,
        shape: VerifyShape,
        *,
        device: torch.device,
        page_size: int,
        dtype: torch.dtype,
        k_centroids: torch.Tensor | None,
        v_centroids: torch.Tensor | None,
    ) -> None:
        self.shape = shape
        self.device = device
        self.page_size = int(page_size)
        self.dtype = dtype
        self.k_centroids = k_centroids
        self.v_centroids = v_centroids
        self.rng = random.Random(0x7A5)

    def __call__(self, batch: int, contexts: list[int], candidates: tuple[int, ...]):
        return self.measure(self._build(batch, contexts), candidates, round_us=_ROUND_US)

    def full(self, batch: int, contexts: list[int], candidates: tuple[int, ...]):
        """The same scenario over the full schedule, whose rounds one slow call does not decide."""
        return self.measure(self._build(batch, contexts), candidates)

    def _warm(self, run, splits: int) -> float:
        """Warm one launch up and return its last call's time in microseconds."""
        for _ in range(_EAGER_WARMUPS - 1):
            run(splits)
        a = torch.cuda.Event(enable_timing=True)
        b = torch.cuda.Event(enable_timing=True)
        a.record()
        run(splits)
        b.record()
        b.synchronize()
        return a.elapsed_time(b) * 1000.0

    def measure(self, run, candidates, *, round_us: float | None = None):
        """Time already prepared launches with interleaved graph replays.

        ``round_us`` cuts a round to the calls that cover that much GPU time
        (:func:`_schedule`); ``None`` times the full schedule.
        """
        graphs: dict[int, torch.cuda.CUDAGraph] = {}
        try:
            fastest = min(self._warm(run, s) for s in candidates)
            # One schedule for the whole scenario: a replay's own launch cost is
            # spread over its calls, so two candidates timed over different call
            # counts would not carry the same share of it.
            calls, reps = _schedule(fastest, round_us)
            torch.cuda.synchronize(self.device)
            for s in candidates:
                g = torch.cuda.CUDAGraph()
                with torch.cuda.graph(g):
                    for _ in range(calls):
                        run(s)
                graphs[s] = g
            samples: dict[int, list[float]] = {s: [] for s in candidates}
            # Round 0 is the settle round: untimed for the record, it
            # brings the clocks up from the capture's idle gaps.
            for rnd in range(_ROUNDS + 1):
                order = list(candidates)
                self.rng.shuffle(order)
                for s in order:
                    g = graphs[s]
                    g.replay()
                    a = torch.cuda.Event(enable_timing=True)
                    b = torch.cuda.Event(enable_timing=True)
                    a.record()
                    for _ in range(reps):
                        g.replay()
                    b.record()
                    b.synchronize()
                    if rnd:
                        samples[s].append(a.elapsed_time(b) * 1000.0 / (reps * calls))
            return samples
        finally:
            graphs.clear()
            torch.cuda.empty_cache()

    def _build(
        self, batch: int, contexts: list[int], *, compact_capacity: int = 0
    ) -> Callable[[int], torch.Tensor]:
        sh = self.shape
        dev = self.device
        block_m = sh.block_m
        hq = sh.num_kv_heads * sh.gqa_ratio
        lengths = [int(c) + block_m for c in contexts]
        pages_per_seq = (max(max(lengths), compact_capacity) + self.page_size - 1) // self.page_size
        npage = batch * pages_per_seq
        table = torch.randperm(npage, device=dev).int().reshape(batch, pages_per_seq)
        seq_lens = torch.tensor(lengths, device=dev, dtype=torch.int32)
        cu_q = torch.arange(batch + 1, device=dev, dtype=torch.int32) * block_m
        q = torch.randn(batch * block_m, hq, sh.head_dim, device=dev, dtype=self.dtype) * 0.5
        scale = float(sh.head_dim) ** -0.5
        if sh.loader == LOADER_TKV:
            from tkv.kernels.cuda_compress_store import slot_section
            from tkv.runtime.attend.turbo_prefill_paged_loader import (
                turbo_prefill_from_paged_cache_varlen,
            )

            k_pd = (sh.head_dim * sh.k_bw + 7) // 8
            v_pd = (sh.head_dim * sh.v_bw + 7) // 8
            layout = sh.codec_layout(self.page_size)
            cache = torch.randint(
                0,
                256,
                (npage, self.page_size, int(layout["total_bytes"])),
                device=dev,
                dtype=torch.uint8,
            )
            # Unit norms keep every dequantised row finite; the bytes are
            # random because timing must not depend on a zero-filled cache.
            for off in (layout["k_norm_off"], layout["v_norm_off"]):
                section = slot_section(cache, off, sh.num_kv_heads * 2, layout["norm_stride"], True)
                section.view(torch.bfloat16).fill_(1.0)
            kc, vc = self.k_centroids, self.v_centroids
            ring = _synthetic_ring(sh, table, lengths, self.page_size, dev)
            # Built once per step and shared by every layer's call in serving
            # (TurboPrefillAttend's ``_tq_cu_seqlens_k_i32``), so not timed here.
            cu_k = torch.zeros(batch + 1, device=dev, dtype=torch.int32)
            torch.cumsum(seq_lens, 0, dtype=torch.int32, out=cu_k[1:])

            def run(splits: int) -> torch.Tensor:
                if compact_capacity and splits < 0:
                    from tkv.kernels.cuda.prefill.compact_verify import launch

                    return launch(
                        q, cache, table, cu_k, kc=kc, vc=vc, scale=scale, ring=ring, splits=-splits
                    )
                return turbo_prefill_from_paged_cache_varlen(
                    q,
                    cache,
                    seq_lens=seq_lens,
                    block_table=table,
                    cu_seqlens_q=cu_q,
                    cu_seqlens_k_i32=cu_k,
                    num_kv_heads=sh.num_kv_heads,
                    head_dim=sh.head_dim,
                    k_packed_dim=k_pd,
                    v_packed_dim=v_pd,
                    k_centroids=kc,
                    v_centroids=vc,
                    k_bit_width=sh.k_bw,
                    v_bit_width=sh.v_bw,
                    causal=True,
                    softmax_scale=scale,
                    num_splits=int(splits),
                    vq_mode_k=sh.vq_k,
                    vq_mode_v=sh.vq_v,
                    ring=ring,
                )

            return run

        from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
        from tkv.kernels.loaders import BypassLoader

        k_paged = torch.randn(
            npage, self.page_size, sh.num_kv_heads, sh.head_dim, dtype=self.dtype, device=dev
        ).mul_(0.1)
        v_paged = torch.randn_like(k_paged)
        cu_k = torch.zeros(batch + 1, device=dev, dtype=torch.int32)
        cu_k[1:] = torch.cumsum(seq_lens, 0)
        loader = BypassLoader.from_bf16(
            k_paged, v_paged, is_paged=True, paged_block_size=self.page_size, page_table=table
        )
        q3 = q.unsqueeze(0)

        def run_bypass(splits: int) -> torch.Tensor:
            return turbo_prefill(
                q3,
                loader=loader,
                causal=True,
                softmax_scale=scale,
                cu_seqlens_q=cu_q,
                cu_seqlens_k=cu_k,
                num_splits=int(splits),
            )

        return run_bypass


def _synthetic_ring(shape: VerifyShape, table, lengths, page_size: int, device):
    "Build synthetic ring inputs for a timed scenario, if needed."
    w = parse_ring_key(shape.ring)
    if w is None:
        return None
    from tkv.kernels.loaders.ring import S8Ring

    batch = len(lengths)
    ring = S8Ring.allocate(w=w, max_seqs=batch, device=device)
    layer = ring.layer(shape.num_kv_heads, shape.head_dim, device)
    layer.q.random_(-127, 128)
    layer.s.fill_(1.0 / 127.0)
    pos, seq = [], []
    for b, n in enumerate(lengths):
        keep = list(range(max(n - w, 0), n))
        pos += keep
        seq += [b] * len(keep)
    p = torch.tensor(pos, device=device, dtype=torch.int64)
    b_idx = torch.tensor(seq, device=device, dtype=torch.int64)
    slot = table.long()[b_idx, p // page_size] * page_size + p % page_size
    ends = torch.tensor(lengths, device=device, dtype=torch.int64)[b_idx]
    ring.stage(slot, p, ends, lanes=b_idx)
    return layer


# ── Sweep + selection ──────────────────────────────────────────────────


def _time_priced(
    meter: ScratchMeter,
    timer: TimeScenario,
    what: str,
    batch: int,
    contexts: list[int],
    ladder: tuple[int, ...],
) -> dict[int, list[float]] | None:
    "Time one scenario if it fits, else skip it by name; never raise an OOM."
    if meter.refuse(what, batch, contexts, ladder) is not None:
        return None
    try:
        return _as_rounds(timer(batch, contexts, ladder))
    except Exception as e:
        if is_oom(e):
            meter.met_oom(what, e)
            return None
        if _is_unrecoverable_cuda_error(e):
            raise
        logger.debug(f"{VERIFY_PICK_MARKER} sweep {what} ERR: {type(e).__name__}: {e}")
        return None


def sweep_verify_splits(
    shape: VerifyShape,
    *,
    max_num_seqs: int,
    rungs: tuple[int, ...],
    candidates: tuple[int, ...],
    closed_form: Callable[[int], int],
    time_scenario: TimeScenario,
    device=None,
    incumbents: dict[int, int] | None = None,
    price: PriceScenario | None = None,
    obtainable: ObtainableBytes | None = None,
    spill_form: Callable[[int], int] | None = None,
    time_full: TimeScenario | None = None,
) -> tuple[dict[int, int], dict]:
    """Sweep candidate splits across scenarios and return selections with timing evidence.

    ``spill_form(batch)``, when given, also joins each batch's ladder (the closed form's
    partial-wave neighbour), so the table never loses to it either.

    Every batch size is timed. Its heaviest scenario runs the whole ladder; a count already
    :data:`_SCREEN_MARGIN` behind there is not timed in the lighter ones (:func:`_screen`).
    A tie that would serve another count than the best one is timed again by ``time_full``
    (:func:`_settle`).
    """
    incumbents = incumbents or {}
    meter = ScratchMeter(price, obtainable)
    table: dict[int, int] = {}
    evidence: dict = {"rungs": list(rungs), "cells": {}}
    t0 = time.perf_counter()

    # The timer captures a private graph per candidate, and a captured
    # graph pins the partial arena's storage. Size the arena for the
    # widest cell of the whole sweep BEFORE the first capture, so no
    # candidate ever asks it to grow under a recorded view. The caller
    # releases it afterwards (:func:`_release_transients`).
    def extra(batch: int) -> set[int]:
        return {int(closed_form(batch))} | (
            set() if spill_form is None else {int(spill_form(batch))}
        )

    widest = max(candidates)
    for batch in range(1, int(max_num_seqs) + 1):
        widest = max(widest, *extra(batch))
    _reserve_partials(shape, widest, int(max_num_seqs) * shape.block_m, device)
    for batch in range(1, int(max_num_seqs) + 1):
        default = int(closed_form(batch))
        ladder = tuple(sorted({*candidates, *extra(batch)}))
        rounds: dict[str, dict[int, list[float]]] = {}
        skipped_before = len(meter.skipped)
        live, regret, heaviest = ladder, dict.fromkeys(ladder, 0.0), None
        by_work = sorted(scenarios(batch, rungs).items(), key=lambda kv: -sum(kv[1]))
        for name, contexts in by_work:
            got = _time_priced(
                meter, time_scenario, f"b={batch} {name}", batch, list(contexts), live
            )
            if got is None:
                continue
            rounds[name] = got
            median = _medians({name: got})[name]
            heaviest = heaviest or min(median.values())
            live = _screen(live, regret, median, _SCREEN_MARGIN * heaviest)
        if not rounds:
            if len(meter.skipped) > skipped_before:
                table[batch] = int(incumbents.get(batch, default))
                evidence["cells"][str(batch)] = {
                    "default": default,
                    "pick": table[batch],
                    "selection": "memory",
                }
            continue
        pick, worst, why = selection_detail(rounds, incumbent=incumbents.get(batch))
        if time_full is not None:
            pick, worst, why = _settle(
                rounds,
                (pick, worst, why),
                incumbents.get(batch),
                lambda name, counts, batch=batch: _time_priced(
                    meter,
                    time_full,
                    f"b={batch} {name}",
                    batch,
                    list(scenarios(batch, rungs)[name]),
                    counts,
                ),
            )
        table[batch] = pick
        timings = _medians(rounds)
        relative = {c: max(t[c] / min(t.values()) - 1.0 for t in timings.values()) for c in live}
        evidence["cells"][str(batch)] = {
            "default": default,
            "pick": pick,
            "selection": why,
            "worst_regret_us": {str(k): round(v, 2) for k, v in worst.items()},
            "worst_regret_rel": {str(k): round(v, 4) for k, v in relative.items()},
            "timings_us": {
                name: {str(k): round(v, 2) for k, v in t.items()} for name, t in timings.items()
            },
            "rounds_us": {
                name: {str(k): [round(x, 2) for x in v] for k, v in t.items()}
                for name, t in rounds.items()
            },
        }
        logger.debug(
            f"{VERIFY_PICK_MARKER} sweep loader={shape.loader} block_m={shape.block_m} "
            f"b={batch}: PICK splits={pick} worst_regret_us={worst[pick]:.0f} "
            f"(closed-form {default}: "
            f"{f'{worst[default]:.0f}' if default in worst else 'screened out'}; best s{why['best']}, "
            f"tied {why['tied']}, incumbent {why['incumbent']}"
            f"{' held' if why['held'] else ''})",
        )
        # The full rung table lives in the persisted tune record beside this
        # line (splits-tune/verify-splits-<fp>.json); the boot log keeps the
        # verdict, debug keeps the evidence.
        logger.debug(
            "%s sweep b=%s rung table: %s",
            VERIFY_PICK_MARKER,
            batch,
            " ".join(
                f"{name}=" + ",".join(f"s{k}:{v:.0f}" for k, v in sorted(t.items()))
                for name, t in timings.items()
            ),
        )
    evidence["elapsed_s"] = round(time.perf_counter() - t0, 2)
    evidence["scratch"] = meter.evidence()
    meter.report(
        f"{VERIFY_PICK_MARKER} sweep loader={shape.loader} block_m={shape.block_m}"
        + (f" ring={shape.ring}" if shape.ring else "")
    )
    return table, evidence


def _settle(
    rounds: dict[str, dict[int, list[float]]],
    chosen: tuple[int, dict[int, float], dict],
    incumbent: int | None,
    time_full: Callable[[str, tuple[int, ...]], dict[int, list[float]] | None],
) -> tuple[int, dict[int, float], dict]:
    """``chosen`` with the counts tied in it timed over the full schedule, where the tie decides.

    A count is ruled out only when the best one wins every round, so one slow call in a short
    round leaves both standing and the smaller is served, however far behind it is. ``rounds`` is
    updated in place. A count joins the tie at most once, so this ends.
    """
    settled: set[int] = set()
    pick, _worst_regret, why = chosen
    while pick != why["best"] and not set(why["tied"]) <= settled:
        counts = tuple(sorted({*why["tied"], *settled}))
        for name in rounds:
            got = time_full(name, counts)
            if got is not None:
                rounds[name].update(got)
        settled |= set(counts)
        chosen = selection_detail(rounds, incumbent=incumbent)
        pick, _worst_regret, why = chosen
    why["settled"] = sorted(settled)
    return chosen


def _screen(
    live: tuple[int, ...], regret: dict[int, float], median: dict[int, float], margin_us: float
) -> tuple[int, ...]:
    """The counts of ``live`` whose worst regret so far is within ``margin_us`` of the least,
    and its smallest count always.

    ``regret`` holds each count's worst so far and is updated in place.
    """
    best = min(median.values())
    for c in live:
        regret[c] = max(regret[c], median[c] - best)
    least = min(regret[c] for c in live)
    return tuple(c for c in live if c == live[0] or regret[c] <= least + margin_us)


def _as_rounds(timed: dict) -> dict[int, list[float]]:
    return {
        int(c): [float(x) for x in v] if isinstance(v, (list, tuple)) else [float(v)]
        for c, v in timed.items()
    }


def _medians(rounds: dict[str, dict[int, list[float]]]) -> dict[str, dict[int, float]]:
    return {s: {c: statistics.median(v) for c, v in t.items()} for s, t in rounds.items()}


def tune_verify_splits(
    shape: VerifyShape,
    *,
    device,
    page_size: int,
    max_num_seqs: int,
    max_context_len: int,
    dtype: torch.dtype = torch.bfloat16,
    k_centroids: torch.Tensor | None = None,
    v_centroids: torch.Tensor | None = None,
    candidates: tuple[int, ...] = VERIFY_SPLIT_CANDIDATES,
    time_scenario: TimeScenario | None = None,
    obtainable_bytes: ObtainableBytes | None = None,
) -> dict[int, int] | None:
    "Publish the verify split table, sweeping when no cached record applies."
    flags = tkv_flags()
    mark = f"{VERIFY_PICK_MARKER} tune loader={shape.loader} block_m={shape.block_m}" + (
        f" ring={shape.ring}" if shape.ring else ""
    )
    if int(flags.mtp_prefill_split) != -1:
        logger.debug(
            f"{mark}: skip — TKV_MTP_PREFILL_SPLIT={flags.mtp_prefill_split} is explicit",
        )
        return None
    if not flags.mtp_prefill_split_table:
        logger.debug(f"{mark}: skip — TKV_MTP_PREFILL_SPLIT_TABLE=0, closed form serves")
        return None
    if not flags.mtp_autotune_splits:
        logger.debug(f"{mark}: skip — TKV_MTP_AUTOTUNE_SPLITS=0, closed form serves")
        return None
    if shape.sliding_window > 0:
        logger.debug(
            f"{mark}: skip — windowed shape (sw={shape.sliding_window}) is not on this route",
        )
        return None
    if _stream_capturing():
        logger.debug(f"{mark}: skip — called inside a CUDA-graph capture")
        return None
    existing = published_verify_split_table(shape)
    if existing:
        return existing

    device = torch.device(device)
    from tkv.kernels.cuda.prefill.verify_splits import mtp_verify_closed_form_splits, sm_count
    from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits

    if shape.loader == LOADER_TKV:
        from tkv.runtime.attend.prewarm import _probe_codebook

        if k_centroids is None:
            k_centroids = _probe_codebook(shape.k_bw, shape.vq_k)
        if v_centroids is None:
            v_centroids = _probe_codebook(shape.v_bw, shape.vq_v)
        k_centroids = k_centroids.to(device).contiguous().float()
        v_centroids = v_centroids.to(device).contiguous().float()
        bytes_per_token = codec_bytes_per_token(shape, page_size)
    else:
        bytes_per_token = (
            2 * shape.num_kv_heads * shape.head_dim * torch.tensor([], dtype=dtype).element_size()
        )

    rungs = context_ladder(max_context_len, page_size, shape.block_m)
    obtainable = obtainable_bytes or device_obtainable_bytes(device)
    if time_scenario is None:
        rungs, dropped = fit_ladder(
            rungs,
            max_num_seqs=max_num_seqs,
            page_size=page_size,
            block_m=shape.block_m,
            bytes_per_token=bytes_per_token,
            budget_bytes=scratch_budget_bytes(device, obtainable),
        )
        if dropped:
            logger.debug(
                f"{mark}: context rungs {list(dropped)} exceed the scratch budget at "
                f"batch {max_num_seqs} — swept to {rungs[-1]}, served past it untimed",
            )
    fp = verify_split_fingerprint(
        shape,
        device_name=torch.cuda.get_device_name(device),
        sm_count=sm_count(device),
        page_size=page_size,
        dtype=str(dtype),
        candidates=candidates,
        kernel_source_id=kernel_source_id(),
    )
    table = load_cached_verify_table(fp, rungs=rungs, max_num_seqs=max_num_seqs)
    regime = "cache-hit"
    if table is None:
        if not flags.mtp_autotune_boot_sweep:
            logger.debug(
                f"{mark}: no record for fp {_fingerprint_sha8(fp)} and "
                f"TKV_MTP_AUTOTUNE_BOOT_SWEEP=0 — closed form serves for the life of the process",
            )
            return None
        regime = "swept"
        logger.debug(
            f"{mark}: no record for fp {_fingerprint_sha8(fp)} covers this ladder — measuring now (pre-capture; "
            f"batches 1..{max_num_seqs}, rungs={list(rungs)}, candidates={list(candidates)}); "
            f"a later boot reuses the split table at {verify_cache_path(fp)}",
        )

        def closed_form(num_seqs: int) -> int:
            return mtp_verify_num_splits(
                num_seqs=num_seqs,
                block_m=shape.block_m,
                gqa_ratio=shape.gqa_ratio,
                num_kv_heads=shape.num_kv_heads,
                tile_m=shape.tile_m,
                device=device,
                head_dim=shape.head_dim,
            )

        def spill_form(num_seqs: int) -> int:
            return mtp_verify_closed_form_splits(
                num_seqs=num_seqs,
                block_m=shape.block_m,
                gqa_ratio=shape.gqa_ratio,
                num_kv_heads=shape.num_kv_heads,
                tile_m=shape.tile_m,
                device=device,
                head_dim=shape.head_dim,
                spill=True,
            )[0]

        timer = time_scenario or _GraphTimer(
            shape,
            device=device,
            page_size=page_size,
            dtype=dtype,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
        )
        try:
            table, evidence = sweep_verify_splits(
                shape,
                max_num_seqs=max_num_seqs,
                rungs=rungs,
                candidates=candidates,
                closed_form=closed_form,
                spill_form=spill_form,
                time_scenario=timer,
                time_full=getattr(timer, "full", None),
                device=device,
                incumbents=load_verify_incumbents(fp),
                price=functools.partial(
                    scenario_bytes,
                    shape,
                    page_size=page_size,
                    dtype=dtype,
                    calls_per_graph=_CALLS_PER_GRAPH,
                ),
                obtainable=obtainable,
            )
        except Exception as e:
            if _is_unrecoverable_cuda_error(e):
                raise
            logger.warning(
                "%s: sweep failed (%s: %s) — closed form serves; there is no later retry",
                mark,
                type(e).__name__,
                e,
            )
            return None
        finally:
            _release_transients()
        if not table:
            logger.debug(f"{mark}: sweep timed no cell — closed form serves")
            return None
        save_cached_verify_table(fp, table, evidence, rungs=rungs)
        save_verify_incumbents(
            fp,
            {
                b: p
                for b, p in table.items()
                if evidence["cells"].get(str(b), {}).get("selection") != "memory"
            },
        )
    compact_splits = 0
    if (
        time_scenario is None
        and flags.mtp_autotune_boot_sweep
        and not flags.accept_invariant
        and device.type == "cuda"
        and shape.route == ROUTE_TURBO_ATTN_INT8
        and shape.loader == LOADER_TKV
        and dtype == torch.bfloat16
        and shape.k_bw == shape.v_bw == 4
        and shape.vq_k
        and shape.vq_v
        and shape.head_dim in (128, 256)
        and shape.num_kv_heads == 2
        and shape.gqa_ratio * shape.head_dim == 2048
        and shape.block_m in (2, 3, 4, 6, 8, 16)
        and page_size in (4, 128)
        and not (page_size == 4 and shape.ring)
        and table.get(1, 1) > 1
        and not (torch.distributed.is_available() and torch.distributed.is_initialized())
        and ((cap := torch.cuda.get_device_capability(device)) == (8, 9) or cap >= (12, 0))
    ):
        from tkv.runtime.attend.compact_select import race, split_count

        probe = _GraphTimer(
            shape,
            device=device,
            page_size=page_size,
            dtype=dtype,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
        )
        try:
            with torch.cuda.device(device):
                capacity = min(max_context_len, max(VERIFY_SPLIT_CANDIDATES) * 64)
                if race(probe, table[1], capacity):
                    compact_splits = split_count(capacity, page_size)
        except Exception as exc:
            if _is_unrecoverable_cuda_error(exc):
                raise
            logger.warning("Compact verify unavailable, keeping tuned split: %s", exc)
        finally:
            # The timing graphs no longer own the arena. Release their recorded
            # views before the next geometry (including on a stock cache hit).
            _release_transients()
    publish_verify_split_table(shape, table)
    _reserve_partials_for(shape, table, device)
    if compact_splits:
        _reserve_partials(shape, compact_splits, shape.block_m, device)
    logger.debug(
        f"{mark}: {regime} fp={_fingerprint_sha8(fp)} table="
        + ",".join(f"{b}:{s}" for b, s in sorted(table.items())),
    )
    return table


def _reserve_partials(shape: VerifyShape, splits: int, tokens: int, device=None) -> None:
    "Reserve split scratch on the device used by the sweep."
    from tkv.kernels.cuda.prefill.split_scratch import reserve_split_scratch

    if device is None:
        device = (
            torch.device("cuda", shape.device_index)
            if torch.cuda.is_available()
            else torch.device("cpu")
        )
    reserve_split_scratch(
        num_splits=int(splits),
        num_tokens=int(tokens),
        num_heads=shape.num_kv_heads * shape.gqa_ratio,
        head_dim=shape.head_dim,
        device=device,
    )


def _reserve_partials_for(shape: VerifyShape, table: dict[int, int], device) -> None:
    "Reserve split scratch for the widest shape served by the table."
    from tkv.kernels.cuda.prefill.split_scratch import reserve_split_scratch

    widest = max(table.items(), key=lambda kv: kv[1] * kv[0])
    num_seqs, splits = widest
    reserve_split_scratch(
        num_splits=splits,
        num_tokens=num_seqs * shape.block_m,
        num_heads=shape.num_kv_heads * shape.gqa_ratio,
        head_dim=shape.head_dim,
        device=device,
    )


def tune_codec_verify_splits(
    *,
    num_kv_heads: int,
    num_q_heads: int,
    head_dim: int,
    block_m: int,
    k_bw: int,
    v_bw: int,
    vq_k: bool = False,
    vq_v: bool = False,
    device,
    page_size: int,
    max_num_seqs: int,
    max_context_len: int,
    dtype: torch.dtype = torch.bfloat16,
    k_centroids: torch.Tensor | None = None,
    v_centroids: torch.Tensor | None = None,
    ring=None,
    obtainable_bytes: ObtainableBytes | None = None,
) -> dict[int, int] | None:
    "Tune verify splits for the codec loader and its geometry."
    from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M

    shape = VerifyShape.for_codec(
        num_kv_heads=num_kv_heads,
        num_q_heads=num_q_heads,
        head_dim=head_dim,
        block_m=block_m,
        k_bw=k_bw,
        v_bw=v_bw,
        vq_k=vq_k,
        vq_v=vq_v,
        sliding_window=0,
        tile_m=PREFILL_VERIFY_TILE_M,
        device=device,
        ring=ring,
    )
    return tune_verify_splits(
        shape,
        device=device,
        page_size=page_size,
        max_num_seqs=max_num_seqs,
        max_context_len=max_context_len,
        dtype=dtype,
        k_centroids=k_centroids,
        v_centroids=v_centroids,
        obtainable_bytes=obtainable_bytes,
    )


def tune_bypass_verify_splits(
    *,
    num_kv_heads: int,
    num_q_heads: int,
    head_dim: int,
    block_m: int,
    device,
    page_size: int,
    max_num_seqs: int,
    max_context_len: int,
    dtype: torch.dtype = torch.bfloat16,
    obtainable_bytes: ObtainableBytes | None = None,
) -> dict[int, int] | None:
    """:func:`tune_verify_splits` for the raw bf16 loader, keyed the way
    :class:`~tkv.runtime.bypass_bf16.BypassBf16Attend` keys its pick."""
    from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M

    shape = VerifyShape.for_bypass(
        num_kv_heads=num_kv_heads,
        num_q_heads=num_q_heads,
        head_dim=head_dim,
        block_m=block_m,
        sliding_window=0,
        tile_m=PREFILL_VERIFY_TILE_M,
        device=device,
    )
    return tune_verify_splits(
        shape,
        device=device,
        page_size=page_size,
        max_num_seqs=max_num_seqs,
        max_context_len=max_context_len,
        dtype=dtype,
        obtainable_bytes=obtainable_bytes,
    )


def _release_transients() -> None:
    "Release temporary sweep scratch before capture."
    from tkv.kernels.cuda.prefill.split_scratch import release_split_scratch

    release_split_scratch()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
