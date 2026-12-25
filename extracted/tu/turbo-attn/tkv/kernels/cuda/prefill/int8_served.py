# SPDX-License-Identifier: Apache-2.0
"Launches served int8 prefill, splitting mixed steps into runs."

from __future__ import annotations

import logging
import weakref

import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
from tkv.kernels.verify_shape import declared_verify_shape
from tkv.rel_bias import RelBias

#: Rebased ``cu_seqlens_q`` views per step: every layer of a step cuts the same
#: runs from the same ``cu_seqlens_q`` tensor, so the rebase runs once per step.
#: Keyed by the tensor object itself (a weak reference, checked on every hit)
#: and its version: a data pointer is not an identity, since a freed buffer's
#: pointer comes back for the next step's freshly built offsets at version 0,
#: and a hit there read the previous step's offsets.
logger = logging.getLogger(__name__)

_REBASED: dict[int, tuple] = {}
_REBASED_MAX = 64

#: Fewest query rows a sequence of a mixed step needs to be cut out of it into
#: a run of its own (the batch threshold, ``predec_batch_min_rows``, where that
#: is higher), and fewest keys it must read, its own chunk's included. The cut
#: costs a second launch chain and the overlap of the decode rows with the
#: chunk, which do not shrink with the chunk; what it buys is the chunk's own
#: launch, off the shortest-sequence rule that keeps a batch beside a decode
#: row in-loop, so a long chunk takes the pre-decoded build (a single sequence
#: does at every width) and its own split. Measured with
#: ``int8_prefill_batched_race.py`` on the RTX 4000 Ada and the 4090
#: (``docs/records/predecode-batched.md``): 512- and 1024-row chunks lost
#: beside decode rows at 2k-8k context, where the cut's host issue time and its
#: GPU-side fixed cost are a large share of the step; a 2048-row first chunk
#: (nothing cached) lost up to 12% on the 4090 at the attention's host-bound
#: bound; every chunk of 2048 rows over CUT_MIN_KEYS keys, and every first
#: chunk of 4096 rows and more, won at every width, LUT ones included (up to
#: 4-5x at 16k rows, where the one launch walks the chunk at a decode row's
#: tile).
CUT_MIN_ROWS = 2048
CUT_MIN_KEYS = 4096

#: The cut's row floor, per head_dim, for a step on the fresh-diagonal seam
#: (``TKVCore._attend_fresh_diagonal``, the served default), with no key
#: floor. There the one launch is worse than a decode row's tile: a build that
#: does not pre-decode attends every chunk's own keys on the bf16 atom, while
#: a cut chunk's pre-decoded build quantises them to s8 (``fresh_s8``). So a
#: first chunk wins too. Measured with ``int8_prefill_batched_race.py``
#: (``--fresh-diagonal on``) on the 4090: at D 128 every chunk of 2048 rows and
#: more won at every width (0.29-0.77 wall), and a 512-1024-row chunk lost
#: beside a single decode row where the attention's issue bounds the step; at
#: D 256 every chunk of 512 rows and more won (0.28-0.90). A head_dim not
#: measured takes the widest.
CUT_MIN_ROWS_FRESH = {128: 2048, 256: 512}


def mixed_runs(
    q_lens, min_rows: int, *, requant: bool, num_splits: int = 1, tree: bool = False, kv_lens=None,
    fresh_head_dim: int | None = None,
) -> list[tuple[int, int, bool]] | None:  # fmt: skip
    "Returns contiguous runs of sequences for separate prefill launches, or None when one launch suffices."
    del requant
    if num_splits != 1 or tree or not q_lens or len(q_lens) < 2:
        return None
    if not kv_lens or len(kv_lens) < len(q_lens):
        return None
    if fresh_head_dim is not None:
        rows = CUT_MIN_ROWS_FRESH.get(int(fresh_head_dim), max(CUT_MIN_ROWS_FRESH.values()))
        floor, keys = max(int(min_rows), rows), 0
    else:
        floor, keys = max(int(min_rows), CUT_MIN_ROWS), CUT_MIN_KEYS
    flags = [int(n) >= floor and int(k) >= keys for n, k in zip(q_lens, kv_lens, strict=False)]
    if all(flags) or not any(flags):
        return None
    runs, s0 = [], 0
    for i in range(1, len(flags) + 1):
        if i == len(flags) or flags[i] != flags[s0]:
            runs.append((s0, i, flags[s0]))
            s0 = i
    return runs


#: When a run of a mixed step's decode rows is routed to the decode kernel
#: (:func:`decode_runs`). The decode kernel reads a row's keys faster than the
#: int8 launch does, and at fp32 dequant, so the device time falls in every
#: measured step; what routing adds is the decode call's host issue time
#: (resolved once per step, ``tkv.runtime.attend._decode_memo``, it is the
#: launch and little else). Where the attention's issue bounds the step, that
#: is paid in full, so a run is routed where the step's device work hides it:
#:
#: * the run reads at least :data:`DECODE_ROUTE_MIN_WORK` (keys x KV heads x
#:   head dim), or
#: * it reads at least :data:`DECODE_ROUTE_MIN_WORK_BESIDE_CHUNKS` and the
#:   step's prompt chunks attend at least :data:`DECODE_ROUTE_CHUNK_WORK`
#:   (causal query-key pairs x KV heads x head dim).
#:
#: Measured with ``int8_mixed_decode_rows_race.py`` on the RTX 4090
#: (``docs/records/predecode-batched.md``): every step routed under these won
#: on both the host-bound and the device-bound bound; the steps they leave out
#: (a few short decode rows beside a short chunk) lost on the host-bound one.
#: Work, not keys: a wider head or more KV heads saves more per key.
DECODE_ROUTE_MIN_WORK = 1 << 27
DECODE_ROUTE_MIN_WORK_BESIDE_CHUNKS = 1 << 25
DECODE_ROUTE_CHUNK_WORK = 1 << 30


def decode_runs(
    q_lens, *, num_splits: int = 1, tree: bool = False, kv_lens=None, key_width: int = 0
):  # fmt: skip
    "Returns contiguous runs of decode and non-decode rows, or None when routing is unsuitable."
    if num_splits != 1 or tree or not q_lens or len(q_lens) < 2 or kv_lens is None:
        return None
    flags = [int(n) == 1 for n in q_lens]
    if all(flags) or not any(flags):
        return None
    runs, s0 = [], 0
    for i in range(1, len(flags) + 1):
        if i == len(flags) or flags[i] != flags[s0]:
            runs.append((s0, i, flags[s0]))
            s0 = i
    width = int(key_width)
    # Causal pairs of every chunk row: a chunk of n rows over k keys.
    chunk_pairs = sum(
        int(n) * int(k) - int(n) * (int(n) - 1) // 2
        for n, k, decode in zip(q_lens, kv_lens, flags, strict=False)
        if not decode
    )
    beside_chunks = chunk_pairs * width >= DECODE_ROUTE_CHUNK_WORK
    for s0, s1, decode in runs:
        if not decode:
            continue
        work = sum(int(k) for k in kv_lens[s0:s1]) * width
        if work >= DECODE_ROUTE_MIN_WORK:
            continue
        if beside_chunks and work >= DECODE_ROUTE_MIN_WORK_BESIDE_CHUNKS:
            continue
        return None
    return runs


def _min_prefix(q_lens, kv_lens, s0: int, s1: int) -> int:
    """The shortest cached prefix (KV length less query rows) of sequences
    ``[s0, s1)``, from the step's host lengths; 0 when either is unknown."""
    if not q_lens or not kv_lens or len(kv_lens) < s1 or s1 <= s0:
        return 0
    return max(0, min(int(kv_lens[i]) - int(q_lens[i]) for i in range(s0, s1)))


def _evict_rebased(key: int, ref) -> None:
    entry = _REBASED.get(key)
    if entry is not None and entry[0] is ref:
        del _REBASED[key]


def _rebased(cu_q: torch.Tensor, s0: int, s1: int, r0: int) -> torch.Tensor:
    view = cu_q[s0 : s1 + 1]
    if not r0:
        return view
    if torch.is_inference(cu_q):
        # These offsets have no mutation counter to validate a cached view.
        return view - r0
    key = id(cu_q)
    entry = _REBASED.get(key)
    if entry is None or entry[0]() is not cu_q or entry[1] != cu_q._version:
        if len(_REBASED) >= _REBASED_MAX:
            _REBASED.clear()
        fresh = entry is None or entry[0]() is not cu_q
        entry = _REBASED[key] = (weakref.ref(cu_q), cu_q._version, {})
        if fresh:
            # The rebased views are evicted with the offsets they were cut
            # from: no bytes outlive their owner. The finaliser runs as the
            # tensor dies, before its id can name another object.
            weakref.finalize(cu_q, _evict_rebased, key, entry[0])
    runs = entry[2]
    hit = runs.get((s0, s1, r0))
    if hit is None:
        hit = runs[(s0, s1, r0)] = view - r0
    return hit


def _walk_keys(k_bound: int, total_q: int, window_size_left) -> int:
    """Keys the longest sequence of a launch can walk: the caller's bound, or a sliding layer's window.

    A sliding layer's rows read at most the window ending at each row, whatever the context: the
    caller's bound is the block table's width, which under a captured graph is the deployment's
    whole context. The build is picked for the walk (the split pricing in
    ``turbo_attn_int8._prefill_split_launch_uncached`` clamps the same way), so a windowed verify
    launch takes the verify build at any context its window fits
    (``TKV_PREFILL_INT8_WINDOW_BUILD``; ``0`` picks from the bound alone).
    """
    if window_size_left is None or int(window_size_left) < 0:
        return int(k_bound)
    if not ti8.launch_flags().prefill_int8_window_build:
        return int(k_bound)
    return min(int(k_bound), int(window_size_left) + int(total_q))


#: Launch geometries whose build was picked for a sliding window, each logged once; the count of
#: launches per geometry is what a caller checks to see the pick fired (:func:`window_build_counts`).
_WINDOW_BUILDS: dict[tuple, int] = {}


def _note_window_build(head_dim, num_splits, rows, k_bound, walk_k, window, moved) -> None:
    key = (int(head_dim), int(num_splits), int(rows), int(k_bound), int(window), bool(moved))
    seen = _WINDOW_BUILDS.get(key, 0)
    _WINDOW_BUILDS[key] = seen + 1
    if not seen:
        logger.info(
            "[tkv window-build] head_dim=%d splits=%d rows=%d window=%d: build picked for %d keys "
            "instead of the bound's %d -> %s",
            head_dim, num_splits, rows, window, walk_k, k_bound,
            "the verify build (32-key tiles, no V-norm pre-pass)" if moved else "the same build",
        )  # fmt: skip


def window_build_counts() -> dict[tuple, int]:
    """Launches per geometry ``(head_dim, splits, rows, bound, window, build moved)`` whose build
    was picked for a sliding window's walk."""
    return dict(_WINDOW_BUILDS)


def _one_launch(
    q, kv_cache, block_table, cu_q, cu_k, *, k_bound, num_splits, min_q, requant, in_loop,
    head_dim, k_bit_width, v_bit_width, learnable_sink=None, lse_out=None, ancestor_mask=None,
    window_size_left=None, min_prefix=0, **kw,
):  # fmt: skip
    """One launch over a batch: its build, its split count, and the kernel."""
    num_seqs = int(block_table.shape[0])
    num_kv_heads = kw["num_kv_heads"]
    # On the fresh-diagonal seam a build that does not pre-decode attends the
    # chunks' own keys on the bf16 atom, and only the pre-decoded one quantises
    # them to s8 (``fresh_s8``): a batch wants that build at a LUT width as it
    # does at a requantized one, on the same row rules, and it is then what
    # each sequence alone runs (a single sequence pre-decodes at every width).
    seam = kw.get("fresh_key") is not None and bool(ti8.launch_flags().prefill_int8_fresh_s8)
    batch_kw = dict(
        min_query_len=int(min_q or 0), requant=bool(requant) or seam,
        widths=(int(k_bit_width), int(v_bit_width)), min_prefix=int(min_prefix),
    )  # fmt: skip
    # A ragged verify launch (``tkv.kernels.verify_shape``) picks its build and
    # split for the speculating rows' own batch; the kernel still walks the
    # live batch's bound.
    pick_seqs, pick_q, pick_k = num_seqs, int(q.shape[0]), k_bound
    # Inside a declared scope every attention launch is a verify launch; a
    # ragged one on this route carries its one-token rows at their real
    # length, so the declared block is matched against the batch's widest row.
    declared = declared_verify_shape()
    if declared is not None and int(min_q or 0) not in (0, 1, declared.block_m):
        declared = None
    if declared is not None:
        pick_seqs, pick_q = declared.num_seqs, declared.num_seqs * declared.block_m
        pick_k = declared.max_seqlen_k or k_bound
        batch_kw["min_query_len"] = declared.block_m
        if declared.min_prefix >= 0:
            batch_kw["min_prefix"] = declared.min_prefix
    walk_k = _walk_keys(pick_k, pick_q, window_size_left)
    tile = ti8.served_tile(num_splits, walk_k, pick_seqs, head_dim=head_dim, **batch_kw)
    if walk_k < pick_k:
        unwindowed = ti8.served_tile(num_splits, pick_k, pick_seqs, head_dim=head_dim, **batch_kw)
        _note_window_build(
            head_dim, num_splits, pick_q, pick_k, walk_k, window_size_left, tile != unwindowed
        )
    if in_loop:
        tile = ti8.in_loop_tile(tile)
    splits = num_splits
    if num_splits == 1:
        from tkv.kernels.cuda.prefill.split_scratch import fit_prefill_splits, prefill_split_bound

        shape = dict(
            num_tokens=int(q.shape[0]), num_heads=int(q.shape[1]), head_dim=int(head_dim),
            device=q.device,
        )  # fmt: skip
        splits, tile = ti8.prefill_split_launch(
            total_q=pick_q, num_seqs=pick_seqs, num_q_heads=int(q.shape[1]),
            num_kv_heads=num_kv_heads, max_seqlen_k=pick_k, window_size_left=window_size_left,
            eligible=learnable_sink is None and lse_out is None and ancestor_mask is None,
            device=q.device, head_dim=head_dim, k_bit_width=k_bit_width,
            v_bit_width=v_bit_width, max_splits=prefill_split_bound(**shape), in_loop=in_loop,
            **batch_kw,
        )  # fmt: skip
        if splits > 1:
            # Only a pinned count can exceed the bound; it takes the widest
            # that fits (logged once).
            splits = fit_prefill_splits(splits, **shape)
    return ti8.turbo_attn_int8_paged_varlen(
        q, kv_cache, block_table, cu_q, cu_k, k_bit_width=k_bit_width, v_bit_width=v_bit_width,
        learnable_sink=learnable_sink, lse_out=lse_out, ancestor_mask=ancestor_mask,
        window_size_left=window_size_left, num_splits=splits, tile=tile,
        max_seqlen_k_bound=k_bound, partials="arena", **kw,
    )  # fmt: skip


def served_int8_launch(
    q, kv_cache, block_table, cu_q, cu_k, *, k_bound, num_splits, q_lens=None, kv_lens=None,
    min_q=None, decode_rows=None,
    vq_mode_k=False, vq_mode_v=False, k_bit_width, v_bit_width, head_dim, out=None,
    lse_out=None, fresh_cached_len=None, fresh_off=None, block_sparse=None, **kw,
):  # fmt: skip
    """The int8 prefill for one served call: one launch, or a mixed step's
    runs (:func:`mixed_runs`) into the one ``out``. ``q_lens`` is the step's
    host-known query length per sequence (None: unknown, one launch),
    ``min_q`` their minimum."""
    if block_sparse is not None:
        # One launch over the whole step: the walk's cost is the selections', so neither the
        # mixed-step runs nor the decode routing (both priced on dense walks) apply.
        splits = int(num_splits)
        if (
            splits == 1
            and lse_out is None
            and kw.get("learnable_sink") is None
            and q.device.type == "cuda"
        ):
            from tkv.kernels.cuda.prefill.block_sparse import choose_sparse_splits, sparse_tile
            from tkv.kernels.cuda.prefill.split_scratch import (
                fit_prefill_splits,
                prefill_split_bound,
            )

            st = sparse_tile(kw.get("tile"), int(k_bound or 0))
            shape = dict(
                num_tokens=int(q.shape[0]),
                num_heads=int(q.shape[1]),
                head_dim=int(head_dim),
                device=q.device,
            )
            max_s = prefill_split_bound(**shape)
            sms = torch.cuda.get_device_properties(q.device).multi_processor_count
            splits = choose_sparse_splits(
                total_q=int(q.shape[0]),
                num_q_heads=int(q.shape[1]),
                num_kv_heads=int(kw["num_kv_heads"]),
                walk_keys=int(block_sparse.ids.shape[1]) * int(block_sparse.block_size),
                sms=sms,
                tile_m=int(st.get("tile_m", 128)),
                tile_n=int(st.get("tile_n", 64)),
                ctas_per_sm=2 if int(st.get("tile_m", 128)) <= 64 else 1,
                max_splits=min(4, max_s) if max_s > 0 else 4,
                k_bound=int(k_bound or 0),
            )
            if splits > 1:
                splits = fit_prefill_splits(splits, **shape)
        return ti8.turbo_attn_int8_paged_varlen(
            q, kv_cache, block_table, cu_q, cu_k, k_bit_width=k_bit_width,
            v_bit_width=v_bit_width, vq_mode_k=vq_mode_k, vq_mode_v=vq_mode_v,
            num_splits=splits, max_seqlen_k_bound=k_bound, out=out, lse_out=lse_out,
            partials="arena", block_sparse=block_sparse, **kw,
        )  # fmt: skip
    requant = ti8.requant_side(k_bit_width, vq_mode_k) or ti8.requant_side(v_bit_width, vq_mode_v)
    common = dict(
        k_bound=k_bound, num_splits=num_splits, requant=requant, head_dim=head_dim,
        k_bit_width=k_bit_width, v_bit_width=v_bit_width, vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v, **kw,
    )  # fmt: skip
    tree = kw.get("ancestor_mask") is not None
    if decode_rows is not None:
        plan = _route_plan(
            q_lens, kv_lens, block_table, cu_k, num_splits=num_splits, tree=tree,
            key_width=int(kw.get("num_kv_heads") or 0) * int(head_dim),
        )  # fmt: skip
        if plan is not None:
            return _decode_routed(
                q, kv_cache, block_table, cu_q, cu_k, plan, decode_rows, out=out, lse_out=lse_out,
                fresh_cached_len=fresh_cached_len, fresh_off=fresh_off, **common,
            )  # fmt: skip
    runs = mixed_runs(
        q_lens, ti8.predec_batch_min_rows(head_dim), requant=requant, num_splits=num_splits,
        tree=tree, kv_lens=kv_lens,
        fresh_head_dim=None if fresh_cached_len is None else int(head_dim),
    )  # fmt: skip
    if runs is None:
        return _one_launch(
            q, kv_cache, block_table, cu_q, cu_k, min_q=min_q, in_loop=False, out=out,
            lse_out=lse_out, fresh_cached_len=fresh_cached_len, fresh_off=fresh_off,
            min_prefix=_min_prefix(q_lens, kv_lens, 0, len(q_lens or ())), **common,
        )  # fmt: skip
    if out is None:
        out = torch.empty_like(q)
    ti8.report_split(
        f"mixed step cut into runs (first: {len(runs)} runs over {len(q_lens)} sequences)"
    )
    starts = [0]
    for n in q_lens:
        starts.append(starts[-1] + int(n))
    for s0, s1, predec in runs:
        r0, r1 = starts[s0], starts[s1]
        if r1 == r0:
            continue
        _one_launch(
            q[r0:r1], kv_cache, block_table[s0:s1], _rebased(cu_q, s0, s1, r0), cu_k[s0 : s1 + 1],
            min_q=min(int(n) for n in q_lens[s0:s1]), in_loop=not predec, out=out[r0:r1],
            lse_out=None if lse_out is None else lse_out[r0:r1],
            fresh_cached_len=None if fresh_cached_len is None else fresh_cached_len[s0:s1],
            fresh_off=None if fresh_off is None else fresh_off[s0:s1],
            min_prefix=_min_prefix(q_lens, kv_lens, s0, s1), **{**common, **_rows(common, r0, r1)},
        )  # fmt: skip
    return out


#: The last step's routing plan (:func:`_route_plan`): every layer of a step
#: routes the same runs over the same host lengths and step tensors.
_ROUTE_PLAN: list = [None]


def _route_plan(q_lens, kv_lens, block_table, cu_k, *, num_splits, tree, key_width):
    "Builds or reuses the step's decode-routing plan, or returns None."
    key = (
        num_splits, tree, key_width, DECODE_ROUTE_MIN_WORK,
        DECODE_ROUTE_MIN_WORK_BESIDE_CHUNKS, DECODE_ROUTE_CHUNK_WORK,
    )  # fmt: skip
    hit = _ROUTE_PLAN[0]
    if (
        hit is not None and hit[0] is q_lens and hit[1] is kv_lens
        and hit[2]() is block_table and hit[3]() is cu_k and hit[4] == key
    ):  # fmt: skip
        return hit[5]
    runs = decode_runs(q_lens, num_splits=num_splits, tree=tree, kv_lens=kv_lens,
                       key_width=key_width)  # fmt: skip
    plan = None
    if runs is not None:
        starts = [0]
        for n in q_lens:
            starts.append(starts[-1] + int(n))
        launches = []
        for s0, s1, decode in runs:
            r0, r1 = starts[s0], starts[s1]
            if r1 == r0:
                continue
            launches.append((
                s0, s1, r0, r1, decode, min(int(n) for n in q_lens[s0:s1]),
                _min_prefix(q_lens, kv_lens, s0, s1),
            ))  # fmt: skip
        plan = (len(runs), len(q_lens), launches)
    # The step tensors are held weakly and the plan holds host integers only,
    # so nothing of the step outlives it on the device.
    _ROUTE_PLAN[0] = (q_lens, kv_lens, weakref.ref(block_table), weakref.ref(cu_k), key, plan)
    return plan


def _rows(common: dict, r0: int, r1: int) -> dict:
    """The per-token inputs of a run of rows [r0, r1): the relative bias's factors and a per-token
    sink are indexed by the packed token, so a run takes its own slice (the table and a per-head
    sink are shared)."""
    out: dict = {}
    rb = common.get("rel_bias")
    if rb is not None:
        out["rel_bias"] = RelBias(rb.factors[r0:r1], rb.table, rb.extent)
    sink = common.get("learnable_sink")
    if sink is not None and sink.dim() == 2:
        out["learnable_sink"] = sink[r0:r1]
    return out


def _decode_routed(
    q, kv_cache, block_table, cu_q, cu_k, plan, decode_rows, *, out, lse_out, fresh_cached_len,
    fresh_off, **common,
):  # fmt: skip
    "Routes decode runs to the decode kernel and launches remaining runs as prefill batches."
    n_runs, n_seqs, launches = plan
    if out is None:
        out = torch.empty_like(q)
    ti8.report_split(
        f"mixed step's decode rows routed to the decode kernel (first: {n_runs} runs "
        f"over {n_seqs} sequences)"
    )
    for s0, s1, r0, r1, decode, min_q, min_prefix in launches:
        if decode and decode_rows(s0, s1, r0, r1):
            continue
        _one_launch(
            q[r0:r1], kv_cache, block_table[s0:s1], _rebased(cu_q, s0, s1, r0), cu_k[s0 : s1 + 1],
            min_q=min_q, in_loop=decode,
            out=out[r0:r1], lse_out=None if lse_out is None else lse_out[r0:r1],
            fresh_cached_len=None if fresh_cached_len is None else fresh_cached_len[s0:s1],
            fresh_off=None if fresh_off is None else fresh_off[s0:s1], min_prefix=min_prefix,
            **{**common, **_rows(common, r0, r1)},
        )  # fmt: skip
    return out
