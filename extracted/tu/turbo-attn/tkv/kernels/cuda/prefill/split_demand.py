# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compute the maximum split-KV partial arena demand for a deployment."

from __future__ import annotations

from dataclasses import dataclass, field

import torch


@dataclass(frozen=True)
class SplitDemand:
    "A family's maximum partial-row demand and its witness."

    rows: int
    num_heads: int
    head_dim: int
    why: str
    witness: dict = field(default_factory=dict)

    @property
    def o_elems(self) -> int:
        return self.rows * self.num_heads * self.head_dim

    @property
    def lse_elems(self) -> int:
        return self.rows * self.num_heads


def prefill_split_demand(
    *,
    max_num_batched_tokens: int,
    max_model_len: int,
    max_num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    device,
) -> SplitDemand:
    "Compute the maximum partial demand of the int8 prefill auto-split."
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
    from tkv.kernels.cuda.prefill.prefill_split_model import widest_split_rows

    hq, hkv, d = int(num_q_heads), int(num_kv_heads), int(head_dim)
    chunk, seqs = max(1, int(max_num_batched_tokens)), max(1, int(max_num_seqs))
    flags = ti8.launch_flags()
    pin = flags.prefill_int8_split
    if pin != "auto":
        n = int(pin)
        if n <= 1:
            return SplitDemand(0, hq, d, f"TKV_PREFILL_INT8_SPLIT={pin}: never splits")
        return SplitDemand(
            n * chunk,
            hq,
            d,
            f"TKV_PREFILL_INT8_SPLIT={n} pins every launch, the widest a full step",
            {"num_splits": n, "total_q": chunk},
        )
    if flags.accept_invariant:
        return SplitDemand(0, hq, d, "TKV_ACCEPT_INVARIANT: the auto-split stands down")
    g = max(1, hq // max(1, hkv))
    tn = int(ti8.DEFAULT_TILE["tile_n"])
    tiles_max = -(-int(max_model_len) // tn)
    geometry = dict(
        num_q_heads=hq,
        num_kv_heads=hkv,
        head_dim=d,
        k_bit_width=int(k_bit_width),
        v_bit_width=int(v_bit_width),
    )
    classes = {}
    # A single sequence runs the pre-decode build unsplit; every wider batch
    # runs the default build. ``served_tile`` decides which, exactly as the
    # launch's own ``unsplit_tile`` does, and the key bound it is handed is
    # irrelevant to both of these branches. A single sequence's SPLIT launch
    # may run either build (``pick_prefill_plan``), so it is sized under both
    # (``single``, ``single-split``): the plan runs one build's own count, so
    # the wider of their demands bounds what it asks. Only a launch within the
    # raced crossover can run in-loop, so only those are sized in-loop.
    single = ti8.served_tile(1, int(max_model_len), 1, flags)
    # The most m-blocks per KV head any single-sequence split runs in-loop at:
    # the card's raced crossover, raced here (once) so it is measured where the
    # costs are rather than on a request.
    in_loop_mb = 0
    if ti8.in_loop_tile(single, flags) is not single:
        in_loop_mb = max(
            (
                mb
                for _, mb in ti8.split_build_crossover(
                    geometry, device, single, ti8.in_loop_tile(single, flags), flags
                )
            ),
            default=0,
        )
    seqs_of: dict[tuple[str, int, int], int] = {}
    for label, batches, tile in (
        ("single", (1,), single),
        ("single-split", (1,), ti8.in_loop_tile(single, flags)),
        ("batch", range(2, seqs + 1), ti8.served_tile(1, int(max_model_len), 2, flags)),
    ):
        if not batches or (label == "single-split" and tile is single):
            continue
        # Priced as the chooser prices them (``prefill_priced_ctas``), which
        # does not depend on the batch size: a (grid, rows) launch keeps the
        # widest batch, the one with the shortest key walk floor.
        fewest: dict[tuple[int, int], tuple[int, int]] = {}
        for b in batches:
            for tq in range(b, chunk + 1):
                base = ti8.prefill_priced_ctas(tq, b, g) * hkv
                if label == "single-split" and base // hkv > in_loop_mb:
                    break
                # The longest sequence holds at least ceil(total_q / b) queries,
                # and causally its keys include them.
                longest = -(-tq // b)
                need = -(-longest // tn)
                if need <= tiles_max and need <= fewest.get((base, tq), (tiles_max + 1, 0))[0]:
                    fewest[(base, tq)] = (need, b)
        cells: dict[int, list[tuple[int, int]]] = {}
        for (base, tq), (need, b) in fewest.items():
            cells.setdefault(base, []).append((tq, need))
            seqs_of[(label, base, tq)] = b
        for launches in cells.values():
            launches.sort()
        classes[label] = (ti8.prefill_split_costs(geometry, device, tile), cells)
    rows, witness = widest_split_rows(
        classes,
        tiles_max,
        ti8._sm_count(torch.device(device)),
        float(flags.prefill_int8_split_fidelity),
    )
    # A batch whose model count walks past its floor (``batch_walk_split_floor``)
    # takes the floor or the count above it, whichever the model prices
    # faster; the floor is widest at the longest walk, so the widest ask is one
    # count above it over a whole step, in any batch of two or more.
    if seqs >= 2 and chunk >= 2:
        floor = ti8.batch_walk_split_floor(min(tiles_max * tn, int(max_model_len)), 2, flags)
        if floor > 1 and (floor + 1) * chunk > rows:
            rows = (floor + 1) * chunk
            base = ti8.prefill_priced_ctas(chunk, 2, g) * hkv
            witness = ("batch", base, tiles_max, chunk, floor + 1)
            seqs_of[("batch", base, chunk)] = 2
    if rows <= 0:
        return SplitDemand(0, hq, d, "the chooser never splits a launch of this deployment")
    label, base, tiles, total_q, n = witness
    num_seqs = seqs_of[(label, base, total_q)]
    return SplitDemand(
        rows,
        hq,
        d,
        "widest auto-split over every (num_seqs, total_q, key walk) the scheduler presents",
        {
            "class": label,
            "num_seqs": num_seqs,
            "total_q": total_q,
            "max_seqlen_k": min(tiles * tn, int(max_model_len)),
            "key_tiles": tiles,
            "grid_ctas": base,
            "num_splits": n,
        },
    )


#: Partial slabs a verify launch takes beyond its split count: a layer with a
#: learnable sink folds it at the combine as one more split
#: (``turbo_attn_int8_paged_varlen``). Budgeted for every shape, since the
#: reservation is made before any layer says whether it carries one.
SINK_SLABS = 1


def verify_split_demand(
    *,
    max_num_seqs: int,
    block_m: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    device,
    sliding_window: int = 0,
) -> SplitDemand:
    "Compute the maximum partial demand of the MTP verify split."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags
    from tkv.kernels.cuda.prefill.verify_splits import (
        MTP_PREFILL_SPLITS_MAX,
        PREFILL_VERIFY_TILE_M,
        VERIFY_SPLIT_CANDIDATES,
        mtp_verify_closed_form_splits,
    )

    hq, hkv, d = int(num_q_heads), int(num_kv_heads), int(head_dim)
    seqs, bm = max(1, int(max_num_seqs)), int(block_m)
    if bm < 2:
        return SplitDemand(0, hq, d, "no MTP: a verify launch is never presented")
    flag = int(launch_flags().mtp_prefill_split)
    if flag == 0:
        return SplitDemand(0, hq, d, "TKV_MTP_PREFILL_SPLIT=0: the verify never splits")
    if flag > 0:
        n = min(flag, MTP_PREFILL_SPLITS_MAX)
        if n <= 1:
            return SplitDemand(0, hq, d, f"TKV_MTP_PREFILL_SPLIT={flag}: never splits")
        return SplitDemand(
            (n + SINK_SLABS) * seqs * bm,
            hq,
            d,
            f"TKV_MTP_PREFILL_SPLIT={flag} pins every verify",
            {"num_splits": n, "num_seqs": seqs, "block_m": bm},
        )
    windowed = int(sliding_window) > 0
    ladder = 1 if windowed else max(VERIFY_SPLIT_CANDIDATES)
    rows, witness = 0, {}
    for b in range(1, seqs + 1):
        closed, _, _ = mtp_verify_closed_form_splits(
            num_seqs=b,
            block_m=bm,
            gqa_ratio=max(1, hq // max(1, hkv)),
            num_kv_heads=hkv,
            tile_m=PREFILL_VERIFY_TILE_M,
            device=device,
            head_dim=d,
            sliding_window=int(sliding_window),
        )
        n = min(max(ladder, closed), MTP_PREFILL_SPLITS_MAX)
        if n > 1 and (n + SINK_SLABS) * b * bm > rows:
            rows = (n + SINK_SLABS) * b * bm
            witness = {"num_splits": n, "num_seqs": b, "block_m": bm}
    why = (
        "window-clamped closed form (a windowed shape is never swept)"
        if windowed
        else "the sweep's ladder and closed form: any may be published before a request"
    )
    return SplitDemand(rows, hq, d, why, witness)


def cute_prefill_split_demand(
    *,
    max_num_batched_tokens: int,
    max_model_len: int,
    max_num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    device,
) -> SplitDemand:
    "Compute the maximum partial demand of the CuTeDSL prefill auto-split."
    from tkv.kernels.cuda.prefill import cute_prefill_split as cps
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

    hq, d = int(num_q_heads), int(head_dim)
    flags = launch_flags()
    pin = flags.prefill_cute_split
    if pin != "auto":
        n = int(pin)
        if n <= 1:
            return SplitDemand(0, hq, d, f"TKV_PREFILL_CUTE_SPLIT={pin}: never splits")
        chunk = max(1, int(max_num_batched_tokens))
        return SplitDemand(
            n * chunk,
            hq,
            d,
            f"TKV_PREFILL_CUTE_SPLIT={n} pins every launch, the widest a full step",
            {"num_splits": n, "total_q": chunk},
        )
    if flags.accept_invariant:
        return SplitDemand(0, hq, d, "TKV_ACCEPT_INVARIANT: the auto-split stands down")
    if int(max_model_len) // cps.MIN_KEYS_PER_SPLIT < 2:
        return SplitDemand(0, hq, d, "no KV walk is long enough to split")
    rows, witness = cps.widest_cute_split_rows(
        max_num_batched_tokens=max_num_batched_tokens,
        max_model_len=max_model_len,
        max_num_seqs=max_num_seqs,
        num_q_heads=hq,
        num_kv_heads=num_kv_heads,
        sm_count=cps._sm_count(torch.device(device)),
    )
    if rows <= 0:
        return SplitDemand(0, hq, d, "the closed form never splits a launch of this deployment")
    return SplitDemand(
        rows, hq, d, "widest CuTeDSL auto-split over the scheduler's launches", witness
    )


def deployment_split_demand(
    *,
    max_num_batched_tokens: int,
    max_model_len: int,
    max_num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    int8_prefill: bool,
    mtp_block_m: int,
    device,
    sliding_window: int = 0,
) -> tuple[int, int, dict[str, SplitDemand]]:
    "Return the larger prefill or verify demand for one layer geometry."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import HEAD_DIMS, launch_flags

    # A prefill launch the int8 route does not take -- the route off, or a
    # head dim outside its 128 / 256 -- runs the CuTeDSL kernel and that
    # kernel's own auto-split.
    if int8_prefill and launch_flags().prefill_int8 and int(head_dim) in HEAD_DIMS:
        prefill = prefill_split_demand(
            max_num_batched_tokens=max_num_batched_tokens,
            max_model_len=max_model_len,
            max_num_seqs=max_num_seqs,
            num_q_heads=num_q_heads,
            num_kv_heads=num_kv_heads,
            head_dim=head_dim,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            device=device,
        )
    else:
        prefill = cute_prefill_split_demand(
            max_num_batched_tokens=max_num_batched_tokens,
            max_model_len=max_model_len,
            max_num_seqs=max_num_seqs,
            num_q_heads=num_q_heads,
            num_kv_heads=num_kv_heads,
            head_dim=head_dim,
            device=device,
        )
    verify = verify_split_demand(
        max_num_seqs=max_num_seqs,
        block_m=mtp_block_m,
        num_q_heads=num_q_heads,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        device=device,
        sliding_window=sliding_window,
    )
    return (
        max(prefill.o_elems, verify.o_elems),
        max(prefill.lse_elems, verify.lse_elems),
        {"prefill": prefill, "verify": verify},
    )
