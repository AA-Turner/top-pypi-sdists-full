# SPDX-License-Identifier: Apache-2.0
"Defines autotuning sweep domains and orchestrates decode and MTP sweeps."

from __future__ import annotations

import logging
import math
import statistics
import time
from typing import Protocol

import torch

from tkv.config import tkv_flags
from tkv.kernels.turbo_attn_decode import (
    DECODE_HPW_MMA,
    mtp_reduce_nwarps_for_shape,
    mtp_tile_tokens_candidates,
    mtp_tile_tokens_for_shape,
    mtp_tile_tokens_probe_widths,
    resolve_vec_size,
    tile_width_invariant,
)
from tkv.runtime._autotune_cache import (
    _VARIANT_SPLITK,
    _VARIANT_SWA_SPLITK,
    _stream_capturing,
)
from tkv.runtime._autotune_cells import describe_unmeasured_cells, scratch_unmeasured_cells
from tkv.runtime._autotune_collapse import (
    _collapse_batch_axis,
    apply_tile_tokens_collapse,
    shared_ladder_cost,
)
from tkv.runtime._autotune_ladder import (
    _AUTOTUNE_HPW,
    _AUTOTUNE_HPW_TILE_TOKENS,
    _AUTOTUNE_MIN_BLOCKS_PER_SM,
    _AUTOTUNE_SPLITS,
    _AUTOTUNE_SWA_SPLITS,
    _AUTOTUNE_SWA_TILE_TOKENS,
    _AUTOTUNE_TILE_TOKENS,
    _decode_ladder,
    _held_pick,
    _seeded_ladder_order,
    _wrapper_compile_axes,
    decode_compile_axes,
    hpw_in_cell,
    splits_in_cell,
    swa_compile_axes,
)
from tkv.runtime._autotune_timing import (
    _AUTOTUNE_CONFIRM_BUDGET_MS,
    _AUTOTUNE_CONFIRM_MIN_WINDOW_MS,
    _AUTOTUNE_CONFIRM_RATIO,
    _AUTOTUNE_CONFIRM_REPEATS,
    _AUTOTUNE_CONFIRM_WINDOW_MS,
    _AUTOTUNE_MAX_RESOLVABLE_FIELD,
    _AUTOTUNE_PROBE_MIN_MS,
    _AUTOTUNE_PRUNE_CONFIRM_RATIO,
    _AUTOTUNE_PRUNE_RATIO,
    _AUTOTUNE_RESOLVE_Z,
    _AUTOTUNE_SHORTLIST_WINDOW_MS,
    _AUTOTUNE_TIMING_ITERS,
    _AUTOTUNE_TIMING_ITERS_MAX,
    _AUTOTUNE_TIMING_REPEATS,
    _CUDA_FATAL_MARKERS,
    _DEFAULT_TILE_TOKENS,
    _centroids_dev,
    _is_bypass,
    _is_unrecoverable_cuda_error,
    _resolve_fuse_q_rot,
    _time_decode_call,
    _time_mtp_call,
)

# Re-exported so every existing ``from tkv.runtime._autotune_sweep import ...``
# keeps resolving, and so the timers stay patchable as THIS module's globals.
__all__ = [
    "_AUTOTUNE_HPW",
    "_AUTOTUNE_HPW_TILE_TOKENS",
    "_AUTOTUNE_MIN_BLOCKS_PER_SM",
    "_AUTOTUNE_SPLITS",
    "_AUTOTUNE_SWA_SPLITS",
    "_AUTOTUNE_SWA_TILE_TOKENS",
    "_AUTOTUNE_TILE_TOKENS",
    "_decode_ladder",
    "_held_pick",
    "_seeded_ladder_order",
    "_wrapper_compile_axes",
    "decode_compile_axes",
    "splits_in_cell",
    "swa_compile_axes",
    "_AUTOTUNE_CONFIRM_BUDGET_MS",
    "_AUTOTUNE_CONFIRM_MIN_WINDOW_MS",
    "_AUTOTUNE_CONFIRM_RATIO",
    "_AUTOTUNE_CONFIRM_REPEATS",
    "_AUTOTUNE_CONFIRM_WINDOW_MS",
    "_AUTOTUNE_MAX_RESOLVABLE_FIELD",
    "_AUTOTUNE_PROBE_MIN_MS",
    "_AUTOTUNE_PRUNE_CONFIRM_RATIO",
    "_AUTOTUNE_PRUNE_RATIO",
    "_AUTOTUNE_RESOLVE_Z",
    "_AUTOTUNE_SHORTLIST_WINDOW_MS",
    "_AUTOTUNE_TIMING_ITERS",
    "_AUTOTUNE_TIMING_ITERS_MAX",
    "_AUTOTUNE_TIMING_REPEATS",
    "_CUDA_FATAL_MARKERS",
    "_DEFAULT_TILE_TOKENS",
    "_centroids_dev",
    "_is_bypass",
    "_is_unrecoverable_cuda_error",
    "_resolve_fuse_q_rot",
    "_time_decode_call",
    "_time_mtp_call",
]


logger = logging.getLogger(__name__)


class TimeDecodeCall(Protocol):
    "Times a single-token decode candidate and returns its median duration in milliseconds."

    def __call__(
        self,
        wrapper,
        kv_cache,
        batch: int,
        splits: int,
        seq_len: int,
        n_iter: int,
        kind: str = ...,
        tile_tokens: int = ...,
        min_blocks_per_sm: int | None = ...,
        hpw: int | None = ...,
        repeats: int = ...,
        prune_ms: float | None = ...,
        window_ms: float = ...,
        spread_out: list[float] | None = ...,
    ) -> float: ...


class TimeMtpCall(Protocol):
    "Times an MTP verification candidate and returns its median duration in milliseconds."

    def __call__(
        self,
        wrapper,
        kv_cache,
        batch: int,
        splits: int,
        seq_len: int,
        mtp_block_m: int,
        n_iter: int,
        tile_tokens: int | None = ...,
    ) -> float: ...


# ── sweep-domain constants ───────────────────────────────────────────────────

_AUTOTUNE_BATCHES = (1, 2, 4, 8, 16, 32, 64, 128, 256)
_AUTOTUNE_SEQ_LEN_BUCKETS = (1024, 4096, 8192, 16384, 65536, 262144)
# Above this bucket a sweep times a lone sequence only, unless
# ``TKV_WARM_AUTOTUNE_FULL``. A cell's cost is linear in its length, so the
# long batched cells are the bulk of a full sweep, while a batched long
# request resolves to the largest bucket that timed its batch
# (``autotune._bucket_holding_batch``). A lone sequence has no such
# fallback that measures it: its grid is one sequence wide at every length,
# so its best split count grows with the length and only its own bucket
# says where.
_AUTOTUNE_BATCHED_BUCKET_MAX = 16384
_AUTOTUNE_SEQ_LEN = 2048
# MTP sweep domain. Batches top out at the MTP-verify concurrency ceiling.
_MTP_AUTOTUNE_BATCHES = (1, 2, 4, 8, 16, 32, 64)
# The top rung must stay ABOVE any reachable optimum: a ladder that ends at
# the optimum reports its own last rung as the winner.
_MTP_AUTOTUNE_SPLITS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
# Context-dependent like the single-token pick: per-CTA K-scan length is
# seq_len/num_splits. Same ladder; bucket is a key axis.
_MTP_AUTOTUNE_SEQ_LEN_BUCKETS = _AUTOTUNE_SEQ_LEN_BUCKETS
# Buckets the BOOT sweep measures. The WHOLE ladder, including the two long
# ones: a table that stops at 16384 cannot express a long-context pick at
# all, so every deployment above that length is clamped DOWN to the 16384
# row and reported as measured. The two long buckets are also the expensive
# ones — a cell's cost is linear in its length — so this is the axis to cap
# when a boot needs to be short; see :func:`mtp_seq_len_buckets`.
_MTP_WARM_SEQ_LEN_BUCKETS = _AUTOTUNE_SEQ_LEN_BUCKETS


def mtp_seq_len_buckets(max_context_len: int = 0) -> tuple[int, ...]:
    "Returns MTP sweep buckets up to the deployment context limit; zero keeps all buckets."
    return cap_seq_len_buckets(_MTP_WARM_SEQ_LEN_BUCKETS, max_context_len)


def batch_in_bucket(batch: int, bucket: int) -> bool:
    """Whether a sweep times ``batch`` at ``bucket`` (see
    :data:`_AUTOTUNE_BATCHED_BUCKET_MAX`)."""
    return (
        int(bucket) <= _AUTOTUNE_BATCHED_BUCKET_MAX
        or int(batch) <= 1
        or bool(tkv_flags().warm_autotune_full)
    )


def cap_seq_len_buckets(ladder, max_context_len: int = 0) -> tuple[int, ...]:
    "Returns ladder buckets up to the deployment context limit; zero keeps the full ladder."
    ladder = tuple(ladder)
    ctx = int(max_context_len or 0)
    if ctx <= 0:
        return ladder
    keep = [b for b in ladder if b < ctx]
    above = [b for b in ladder if b >= ctx]
    if above:
        keep.append(above[0])
    return tuple(keep) or (ladder[0],)


def _batch_grid(max_batch: int | None) -> tuple[int, ...]:
    "Returns the single-token batch grid, capped at max_batch and including the next rung when available."
    if max_batch is None or max_batch <= 0:
        return _AUTOTUNE_BATCHES
    capped = tuple(b for b in _AUTOTUNE_BATCHES if b <= max_batch)
    above = [b for b in _AUTOTUNE_BATCHES if b > max_batch]
    if above:
        capped = capped + (above[0],)
    return capped or (_AUTOTUNE_BATCHES[0],)


def _resolve_cell(
    wrapper,
    kv_cache,
    batch: int,
    bucket: int,
    per_cell: list[tuple[str, int, int, int, int, float]],
    best_cfg: tuple[str, int, int, int, int],
    best_t: float,
    hold_default: tuple[str, int, int, int, int] | None,
    time_call: TimeDecodeCall = _time_decode_call,
) -> tuple[tuple[str, int, int, int, int], dict]:
    "Selects a cell winner or holds a deterministic pick when measurements are inconclusive."
    contenders = [c for c in per_cell if c[5] <= best_t * _AUTOTUNE_CONFIRM_RATIO]
    verdict = {
        "resolved": True,
        "margin_pct": None,
        "sigma_pct": None,
        "n_contenders": len(contenders),
    }
    if len(contenders) < 2:
        return best_cfg, verdict
    # Cap by per-cell TIME, never shortlist rank — that ordering is the
    # untrustworthy quantity this round exists to rescue.
    window = max(
        _AUTOTUNE_CONFIRM_MIN_WINDOW_MS,
        min(
            _AUTOTUNE_CONFIRM_WINDOW_MS,
            _AUTOTUNE_CONFIRM_BUDGET_MS / (len(contenders) * _AUTOTUNE_CONFIRM_REPEATS),
        ),
    )
    stats: list[tuple[tuple[str, int, int, int, int], float, float]] = []
    for kind, splits, tt, mb, h, _ in contenders:
        reps: list[float] = []
        try:
            time_call(
                wrapper,
                kv_cache,
                batch,
                splits,
                bucket,
                _AUTOTUNE_TIMING_ITERS,
                kind=kind,
                tile_tokens=tt,
                min_blocks_per_sm=mb,
                hpw=h,
                repeats=_AUTOTUNE_CONFIRM_REPEATS,
                prune_ms=None,
                window_ms=window,
                spread_out=reps,
            )
        except Exception:
            # Keep the shortlist standing rather than take the cell down.
            continue
        if len(reps) >= 2:
            stats.append(
                ((kind, splits, tt, mb, h), statistics.median(reps), statistics.stdev(reps))
            )
    if len(stats) < 2:
        return best_cfg, verdict
    stats.sort(key=lambda s: s[1])
    t0, t1 = stats[0][1], stats[1][1]
    sem0 = stats[0][2] / math.sqrt(_AUTOTUNE_CONFIRM_REPEATS)
    sem1 = stats[1][2] / math.sqrt(_AUTOTUNE_CONFIRM_REPEATS)
    pooled_sem = math.sqrt(sem0 * sem0 + sem1 * sem1)
    z = (t1 - t0) / pooled_sem if pooled_sem > 0 else float("inf")
    verdict["margin_pct"] = 100.0 * (t1 - t0) / t0 if t0 > 0 else None
    verdict["sigma_pct"] = 100.0 * max(stats[0][2], stats[1][2]) / t0 if t0 > 0 else None
    verdict["z"] = z
    verdict["n_contenders"] = len(stats)
    if len(stats) <= _AUTOTUNE_MAX_RESOLVABLE_FIELD and z >= _AUTOTUNE_RESOLVE_Z:
        return stats[0][0], verdict
    # Not separated from noise, or too packed to trust an order statistic
    # either way. Group everything within the same significance bar of the
    # leader (at least the runner-up, always) for a reproducible hold.
    tied_band = max(_AUTOTUNE_RESOLVE_Z * pooled_sem, t1 - t0)
    tied = [c for c, t, _ in stats if (t - t0) <= tied_band]
    verdict["resolved"] = False
    verdict["n_contenders"] = len(tied)
    return _held_pick(tied, hold_default), verdict


def _failure_lines(failures: list, limit: int = 8) -> list[str]:
    "Formats per-point sweep failures for error and warning reports."
    out = [
        f"  bucket={bk} batch={b} {k} splits={sp} tt={tt} mb={mb} hpw={h}: {et}: {em[:160]}"
        for b, bk, k, sp, tt, mb, h, et, em in failures[:limit]
    ]
    if len(failures) > limit:
        out.append(f"  ... and {len(failures) - limit} more")
    return out


def _static_hold_default(ladder, wrapper, batch: int, bucket: int, page_size: int):
    "Returns a measurement-independent fallback pick, or None if unavailable in the ladder."
    from tkv.kernels.turbo_attn_decode import _tq_pick_num_splits

    try:
        splits = _tq_pick_num_splits(
            int(batch), int(wrapper._core._num_kv_heads), int(bucket), int(wrapper._num_sms)
        )
    except Exception:
        return None
    kinds = {c[0] for c in ladder}
    kind = _VARIANT_SWA_SPLITK if _VARIANT_SWA_SPLITK in kinds else _VARIANT_SPLITK
    # Snap to the nearest rung: the heuristic is not restricted to the ladder.
    rungs = sorted({c[1] for c in ladder if c[0] == kind and splits_in_cell(c[1], batch, bucket)})
    if not rungs:
        return None
    tgt = math.log2(max(1, splits))
    snapped = min(rungs, key=lambda n: (abs(math.log2(max(1, n)) - tgt), n))
    # The SIMT default where the ladder still has it; on a ladder that keeps
    # only the tensor-core body's cells at this shape (_SIMT_KEEPERS), the
    # tensor-core no-table pick's tile (autotune._static_mma_pick).
    from tkv.runtime.autotune import _STATIC_MMA_TILE_TOKENS

    for tt, hpw in ((_DEFAULT_TILE_TOKENS, 1), (_STATIC_MMA_TILE_TOKENS, DECODE_HPW_MMA)):
        hit = next(
            (c for c in ladder if c[0] == kind and c[1] == snapped and c[2] == tt and c[4] == hpw),
            None,
        )
        if hit is not None:
            return hit
    return None


_COLD_BOOT_BANNER_PRINTED = False


def _print_cold_boot_banner_once() -> None:
    "Prints the cold-boot autotuning banner once per process."
    global _COLD_BOOT_BANNER_PRINTED
    if _COLD_BOOT_BANNER_PRINTED:
        return
    _COLD_BOOT_BANNER_PRINTED = True
    print(
        "[TKV] Cold-boot kernel autotune starting: this is a real, "
        "expected one-time cost, not a hang — timing candidate decode-"
        "kernel configs for the shapes this deployment needs. Per-cell "
        "progress prints below as each one resolves; subsequent boots on "
        "this machine with an unchanged config reuse the cached table and "
        "skip this. See README.md's 'First boot on a new machine' section "
        "for real measured timings and how to skip this cost entirely "
        "with a pre-baked image (TKV_BAKE=1).",
        flush=True,
    )


def _met_oom(exc: BaseException) -> bool:
    "Whether ``exc`` is the allocator refusing; its idle blocks are returned first."
    from tkv.runtime.attend.verify_split_scratch import is_oom

    if not is_oom(exc):
        return False
    torch.cuda.empty_cache()
    return True


def _run_autotune(
    wrapper,
    kv_cache,
    seq_len_buckets: tuple[int, ...] = _AUTOTUNE_SEQ_LEN_BUCKETS,
    existing_table: dict[tuple[int, int], tuple[str, int, int, int, int]] | None = None,
    resolution_out: dict[tuple[int, int], dict] | None = None,
    inherited: dict[tuple[int, int], tuple[str, int, int, int, int]] | None = None,
    time_call: TimeDecodeCall = _time_decode_call,
    ladder: list[tuple[str, int, int, int, int]] | None = None,
    oom_cells: list[tuple[int, int]] | None = None,
) -> dict[tuple[int, int], tuple[str, int, int, int, int]]:
    """Sweeps decode kernel configurations and returns picks keyed by batch and sequence-length bucket.

    An empty result indicates deferral. A cell where a candidate ran out of memory is left out of
    the table and appended to ``oom_cells`` when given: a pick among the candidates that happened to
    fit is not a measurement of the cell.
    """
    table: dict[tuple[int, int], tuple[str, int, int, int, int]] = {}
    #: ``{bucket: {batch: {(kind, splits, tt, mb, hpw): ms}}}`` — every timing
    #: the sweep took, kept for :func:`_collapse_batch_axis`.
    bucket_ladders: dict[int, dict[int, dict[tuple[str, int, int, int, int], float]]] = {}
    existing: dict[tuple[int, int], tuple[str, int, int, int, int]] = dict(existing_table or {})
    n_reused = 0
    # (batch, bucket, kind, splits, tile_tokens, min_blocks, hpw, etype, emsg)
    _autotune_failures: list[tuple[int, int, str, int, int, int, int, str, str]] = []
    t0 = time.perf_counter()
    H = wrapper._core._num_kv_heads
    BS = kv_cache.shape[1]
    total_pages = kv_cache.shape[0]
    # Defer only if b=4 at the smallest bucket does not fit.
    smallest_bucket = seq_len_buckets[0]
    min_pages_for_sweep = 4 * ((smallest_bucket + BS - 1) // BS)
    if total_pages < min_pages_for_sweep:
        print(
            f"[TKV autotune] defer: scratch too small "
            f"(total_pages={total_pages} < {min_pages_for_sweep} "
            f"= 4×pages_per_seq@{smallest_bucket})",
            flush=True,
        )
        # Keep the cached cells; defer only the top-up.
        return dict(existing)
    sw = int(getattr(wrapper._core, "_sliding_window", 0) or 0)
    # Entries are (kind, splits, tile_tokens, min_blocks_per_sm, hpw).
    if ladder is None:
        ladder = _decode_ladder(sw, wrapper)
    # Full attention only: the sliding-window ladder keeps its SIMT cell at
    # every bucket (``swa_compile_axes``).
    mma_offered = sw == 0 and any(c[4] == DECODE_HPW_MMA for c in ladder)
    max_batch_cap = int(tkv_flags().autotune_max_batch or 0)
    batch_grid = _batch_grid(max_batch_cap if max_batch_cap > 0 else None)
    cap_s = f" (capped at max_batch={max_batch_cap})" if max_batch_cap > 0 else ""
    _print_cold_boot_banner_once()
    print(
        f"[TKV autotune] start: kv_cache shape={tuple(kv_cache.shape)} "
        f"data_ptr={kv_cache.data_ptr():x} in_capture={_stream_capturing()} "
        f"(total_pages={total_pages}) H_kv={H} num_sms={wrapper._num_sms} sw={sw} "
        f"buckets={seq_len_buckets} batches={batch_grid}{cap_s} "
        f"reusable_cells={len(existing)} inherited={len(inherited or {})} "
        f"variants={sorted({c[0] for c in ladder})} "
        f"tile_tokens={sorted({c[2] for c in ladder})} "
        f"min_blocks={sorted({c[3] for c in ladder})} "
        f"hpw={sorted({c[4] for c in ladder})} candidates={len(ladder)}",
        flush=True,
    )
    unmeasured = scratch_unmeasured_cells(
        BS, total_pages, tuple(seq_len_buckets), batch_grid, wanted=batch_in_bucket
    )
    if unmeasured:
        n_wanted = sum(1 for k in seq_len_buckets for b in batch_grid if batch_in_bucket(b, k))
        msg = describe_unmeasured_cells(unmeasured, n_wanted)
        print(f"[TKV autotune] WARNING: {msg}", flush=True)
        logger.warning("TKV autotune: %s", msg)
    for bucket in seq_len_buckets:
        pages_per_seq = (bucket + BS - 1) // BS
        if pages_per_seq > total_pages:
            print(
                f"[TKV autotune] bucket={bucket}: skip entirely — "
                f"pages_per_seq={pages_per_seq} > {total_pages} available",
                flush=True,
            )
            continue
        prev_b: int | None = None
        for b in batch_grid:
            if b * pages_per_seq > total_pages:
                continue  # expected for high buckets x large batches
            if not batch_in_bucket(b, bucket):
                continue
            if (b, bucket) in existing:
                # Already measured (disk cache): reuse; seeds neighbours.
                n_reused += 1
                prev_b = b
                continue
            # Seed candidate ORDER from the nearest tuned neighbour so prune
            # + probe rank the rest out cheaply.
            merged_view = {**existing, **table}
            seed = merged_view.get((prev_b, bucket)) if prev_b is not None else None
            if seed is None:
                prior_buckets = [bk for (bb, bk) in merged_view if bb == b and bk < bucket]
                if prior_buckets:
                    seed = merged_view.get((b, max(prior_buckets)))
            prev_b = b
            best_t, best_cfg = float("inf"), None
            per_cell: list[tuple[str, int, int, int, int, float]] = []
            for kind, splits, tt, mb, h in _seeded_ladder_order(ladder, seed):
                if kind == _VARIANT_SPLITK and wrapper._splitk_fn is None:
                    continue
                if kind == _VARIANT_SWA_SPLITK and getattr(wrapper, "_swa_splitk_fn", None) is None:
                    continue
                if not splits_in_cell(splits, b, bucket) or not hpw_in_cell(
                    h, bucket, mma_offered, b
                ):
                    continue
                try:
                    t = time_call(
                        wrapper,
                        kv_cache,
                        b,
                        splits,
                        bucket,
                        _AUTOTUNE_TIMING_ITERS,
                        kind=kind,
                        tile_tokens=tt,
                        min_blocks_per_sm=mb,
                        hpw=h,
                        prune_ms=(
                            best_t * _AUTOTUNE_PRUNE_RATIO if best_t != float("inf") else None
                        ),
                    )
                except Exception as e:
                    if oom_cells is not None and _met_oom(e):
                        oom_cells.append((b, bucket))
                        best_cfg = None
                        break
                    print(
                        f"[TKV autotune] bucket={bucket} batch={b} {kind} "
                        f"splits={splits} tt={tt} mb={mb} hpw={h} ERR: "
                        f"{type(e).__name__}: {e}",
                        flush=True,
                    )
                    # Context poisoned; abort LOUDLY at the real failing point.
                    if _is_unrecoverable_cuda_error(e):
                        raise RuntimeError(
                            f"TKV autotune: unrecoverable CUDA fault at "
                            f"bucket={bucket} batch={b} {kind} splits={splits} "
                            f"tt={tt} mb={mb} hpw={h}: {type(e).__name__}: {e}. The "
                            f"device context is now poisoned; aborting the "
                            f"sweep. This is the real cause of any later "
                            f"cublasGemmEx / CUDAGraph-capture failure — do NOT "
                            f"mistake it for an out-of-VRAM condition."
                        ) from e
                    # First failure: full traceback; later ones stay terse.
                    if not table:
                        import traceback

                        traceback.print_exc()
                    _autotune_failures.append(
                        (b, bucket, kind, splits, tt, mb, h, type(e).__name__, str(e))
                    )
                    continue
                per_cell.append((kind, splits, tt, mb, h, t))
                if t < best_t:
                    best_t = t
                    best_cfg = (kind, splits, tt, mb, h)
            if best_cfg is not None:
                # Hold default is measurement-independent: inherited prior.
                hold_default = (inherited or {}).get((b, bucket))
                if hold_default is None:
                    hold_default = _static_hold_default(ladder, wrapper, b, bucket, BS)
                best_cfg, verdict = _resolve_cell(
                    wrapper,
                    kv_cache,
                    b,
                    bucket,
                    per_cell,
                    best_cfg,
                    best_t,
                    hold_default,
                    time_call,
                )
                verdict["inherited"] = hold_default == (inherited or {}).get((b, bucket))
                table[(b, bucket)] = best_cfg
                # Keep the whole measured ladder for the batch-invariance
                # collapse below. It is already paid for; discarding it is
                # what forces a pin to guess a reference batch instead of
                # reading the answer off the measurement.
                bucket_ladders.setdefault(bucket, {})[b] = {
                    (k, sp, t2, m2, h2): tv for (k, sp, t2, m2, h2, tv) in per_cell
                }
                if resolution_out is not None:
                    resolution_out[(b, bucket)] = verdict
                # Heartbeat; the verdict is part of the row, so an unresolved
                # pick cannot read like a resolved one.
                mg, sg = verdict["margin_pct"], verdict["sigma_pct"]
                mg_s = "n/a" if mg is None else f"{mg:.3f}%"
                sg_s = "n/a" if sg is None else f"{sg:.3f}%"
                z_s = "n/a" if verdict.get("z") is None else f"{verdict['z']:.2f}"
                print(
                    f"[TKV autotune] bucket={bucket:>6} batch={b:>3}: "
                    f"{'PICK' if verdict['resolved'] else 'HELD'} {best_cfg[0]} "
                    f"splits={best_cfg[1]} tt={best_cfg[2]} mb={best_cfg[3]} hpw={best_cfg[4]} "
                    f"({best_t:.3f}ms) margin={mg_s} sigma={sg_s} z={z_s} "
                    f"n={verdict['n_contenders']} inherited={verdict['inherited']}",
                    flush=True,
                )
                # Full per-candidate table at DEBUG only — it is a firehose.
                if logger.isEnabledFor(logging.DEBUG):
                    timings = " ".join(
                        f"{k}/s{s}/tt{tt}/mb{mb}/h{h}={t:.2f}" for k, s, tt, mb, h, t in per_cell
                    )
                    logger.debug("[TKV autotune] bucket=%s batch=%s all: %s", bucket, b, timings)
    # ONE tile width for the whole table and for MTP verify (see
    # ``_autotune_collapse``); off, each cell keeps the width measured AT it.
    pinned_tt = None
    if tile_width_invariant():
        table, pinned_tt = apply_tile_tokens_collapse(table, bucket_ladders)
    if tkv_flags().decode_batch_invariant:
        table = _collapse_batch_axis(table, bucket_ladders, pin_tile_tokens=pinned_tt)
    elapsed = time.perf_counter() - t0
    # The two invariance flags are stated, not inferred from the cells:
    # both rules can leave a table that looks like the other's.
    print(
        f"[TKV autotune] complete: {len(table)} (batch, bucket) cells swept"
        f"{f' + {n_reused} reused from cache' if n_reused else ''} in {elapsed:.2f}s"
        f" batch_invariant={int(tkv_flags().decode_batch_invariant)}"
        f" tile_width_invariant={int(tile_width_invariant())}",
        flush=True,
    )

    # Every candidate failing is not a result: the pick would fall back to the closed form with
    # nothing measured. Whatever the cause (a call the harness shaped wrongly, a kernel that cannot
    # run), say so and stop.
    if _autotune_failures and not table and not existing and not tkv_flags().no_jit:
        raise RuntimeError(
            "TKV autotune: every candidate failed, nothing was measured. Failures (up to 8 shown):\n"
            + "\n".join(_failure_lines(_autotune_failures))
        )
    # TKV_NO_JIT=1: an EMPTY table leaves decode with no variant that was
    # built ahead of time — raise. A partial table still dispatches — warn.
    if tkv_flags().no_jit and _autotune_failures:
        if not table and not existing:
            err_lines = [
                "TKV autotune found NO viable kernel variants under TKV_NO_JIT=1.",
                "Every candidate needs a JIT build that TKV_NO_JIT=1 forbids, so decode would have no kernel variant to dispatch.",
                "Refusing to start. Failures (up to 8 shown):",
            ]
            err_lines += _failure_lines(_autotune_failures)
            err_lines.append(
                "Fix: extend tkv/kernels/precompile.py to bake the missing "
                "variants, or unset TKV_NO_JIT to JIT on demand."
            )
            raise RuntimeError("\n".join(err_lines))
        print("\n" + "=" * 72, flush=True)
        print("[TKV WARNING] autotune dropped variants under TKV_NO_JIT=1.", flush=True)
        print("Dispatch picked the best survivor. Each failure below is one", flush=True)
        print("missing precompile variant — extend tkv/kernels/precompile.py", flush=True)
        print("or unset TKV_NO_JIT. See docker/GOTCHAS.md (#5).", flush=True)
        for line in _failure_lines(_autotune_failures):
            print(line, flush=True)
        print("=" * 72 + "\n", flush=True)
    # Union of reused + fresh: a later boot only tops up missing rows.
    return {**existing, **table} if existing else table


def _mtp_batch_grid(max_num_seqs: int | None) -> tuple[int, ...]:
    "Returns the MTP batch grid, capped at max_num_seqs and including the next rung when available."
    if max_num_seqs is None or max_num_seqs <= 0:
        return _MTP_AUTOTUNE_BATCHES
    capped = tuple(b for b in _MTP_AUTOTUNE_BATCHES if b <= max_num_seqs)
    # Include the first grid point ABOVE the cap so the nearest-key lookup
    # has a covering entry when max_num_seqs falls between grid steps.
    above = [b for b in _MTP_AUTOTUNE_BATCHES if b > max_num_seqs]
    if above:
        capped = capped + (above[0],)
    return capped or (_MTP_AUTOTUNE_BATCHES[0],)


def _probe_mtp_tile_tokens(
    wrapper,
    kv_cache,
    mtp_block_m: int,
    *,
    candidates: tuple[int, ...],
    selectable: tuple[int, ...] = (),
    batch: int,
    seq_len: int,
    splits: int,
    time_call: TimeMtpCall = _time_mtp_call,
) -> tuple[int, dict[int, float]]:
    "Ranks tile-token widths at one cell and returns the best width with measured timings."
    timings: dict[int, float] = {}
    for tt in candidates:
        try:
            timings[tt] = time_call(
                wrapper,
                kv_cache,
                batch,
                splits,
                seq_len,
                mtp_block_m,
                _AUTOTUNE_TIMING_ITERS,
                tile_tokens=tt,
            )
        except Exception as e:
            if _is_unrecoverable_cuda_error(e):
                raise
            print(
                f"[TKV mtp-autotune] tt-probe tt={tt} ERR: {type(e).__name__}: {e}",
                flush=True,
            )
    if not timings:
        return candidates[0], {}
    allowed = set(selectable) if selectable else set(candidates)
    ranked = {tt: ms for tt, ms in timings.items() if tt in allowed}
    if not ranked:
        return (sorted(allowed)[0] if allowed else candidates[0]), timings
    return min(ranked, key=lambda t: ranked[t]), timings


def _run_mtp_autotune(
    wrapper,
    kv_cache,
    mtp_block_m: int,
    *,
    max_num_seqs: int | None = None,
    seq_len_buckets: tuple[int, ...] = _MTP_WARM_SEQ_LEN_BUCKETS,
    time_call: TimeMtpCall = _time_mtp_call,
    oom_cells: list[tuple[int, int]] | None = None,
    scratch_pages: int = 0,
) -> dict[tuple[int, int], tuple[int, int]]:
    """Sweeps MTP split counts and tile-token width for one block size; returns picks keyed by sequence count and bucket.

    ``oom_cells`` is :func:`_run_autotune`'s; a refused scratch appends ``(0, 0)``.
    ``scratch_pages`` sizes the scratch below its default.
    """
    table: dict[tuple[int, int], tuple[int, int]] = {}
    failures: list[tuple[int, int, int, str, str]] = []
    t0 = time.perf_counter()
    BS = kv_cache.shape[1]
    batch_grid = _mtp_batch_grid(max_num_seqs)

    # DEDICATED scratch, never the live ``kv_cache``: under capture that is
    # tiny and the page table walks past it at batch>=2.
    from tkv.runtime._autotune_dispatch import mtp_verify_most_splits
    from tkv.runtime._autotune_warm import _alloc_scratch_kv_cache

    try:
        size = (scratch_pages,) if scratch_pages else ()
        scratch = _alloc_scratch_kv_cache(wrapper, kv_cache, max(batch_grid), *size)
    except Exception as e:  # OOM at autotune is non-fatal
        if oom_cells is not None and _met_oom(e):
            oom_cells.append((0, 0))
        # No scratch (capture-time VRAM pressure): defer LOUDLY rather than
        # risk the live-cache OOB.
        print(
            f"[TKV mtp-autotune] defer: scratch alloc failed: {type(e).__name__}: {e}",
            flush=True,
        )
        return {}
    # Defined bytes, so the sweep dequants real values not uninit gmem.
    scratch.zero_()
    kv_cache = scratch
    total_pages = scratch.shape[0]

    # Floor at b=1 at the SMALLEST bucket; per-cell fit is re-checked below.
    min_pages = max(1, (min(seq_len_buckets) + BS - 1) // BS)
    if total_pages < min_pages:
        logger.debug("[TKV mtp-autotune] defer: total_pages=%s < %s", total_pages, min_pages)
        del scratch
        torch.cuda.empty_cache()
        return {}
    h_kv = int(wrapper._core._num_kv_heads)
    gqa_ratio = int(wrapper._core._num_heads) // h_kv
    vec_size = resolve_vec_size(int(wrapper._core._d_pad), "mtp-autotune")
    tt_candidates = mtp_tile_tokens_candidates(mtp_block_m, gqa_ratio, vec_size)
    tt_probe = mtp_tile_tokens_probe_widths(mtp_block_m, gqa_ratio, vec_size)
    resolver_tt = int(mtp_tile_tokens_for_shape(mtp_block_m, gqa_ratio, vec_size))
    print(
        f"[TKV mtp-autotune] start m={mtp_block_m}: "
        f"scratch shape={tuple(kv_cache.shape)} "
        f"batch_grid={batch_grid} (max_num_seqs={max_num_seqs}) "
        f"buckets={tuple(seq_len_buckets)} splits={_MTP_AUTOTUNE_SPLITS} "
        f"tile_tokens={tt_candidates} probed={tt_probe} "
        f"tile_width_invariant={int(tile_width_invariant())} "
        f"(probed once, not crossed into the grid)",
        flush=True,
    )

    # ── tile_tokens: one probe, at the longest cell the scratch hosts at
    # b=1, so the ranking is bandwidth-bound rather than launch-bound.
    tile_tokens = resolver_tt
    tt_timings: dict[int, float] = {}
    if len(tt_probe) > 1:
        probe_len = max(
            (b for b in seq_len_buckets if (b + BS - 1) // BS <= total_pages),
            default=0,
        )
        if probe_len:
            probe_splits = min(
                _MTP_AUTOTUNE_SPLITS,
                key=lambda n: abs(n - max(1, 2 * int(wrapper._num_sms) // max(1, h_kv))),
            )
            tile_tokens, tt_timings = _probe_mtp_tile_tokens(
                wrapper,
                kv_cache,
                mtp_block_m,
                candidates=tt_probe,
                selectable=tt_candidates,
                batch=1,
                seq_len=probe_len,
                splits=probe_splits,
                time_call=time_call,
            )
    note = "" if tile_tokens == resolver_tt else f" (resolver said {resolver_tt})"
    # Only meaningful under the pin: off it, every probed width is
    # selectable, so there is no unreachable optimum to price against.
    cost = shared_ladder_cost(tile_tokens, tt_timings) if tile_width_invariant() else ""
    print(
        f"[TKV mtp-autotune] m={mtp_block_m} tile_tokens={tile_tokens}{note}{cost} "
        f"| {' '.join(f'tt{t}={v:.3f}' for t, v in sorted(tt_timings.items()))}",
        flush=True,
    )
    unmeasured = scratch_unmeasured_cells(
        BS, total_pages, tuple(seq_len_buckets), batch_grid, wanted=lambda _b, _k: True
    )
    if unmeasured:
        n_cells = len(seq_len_buckets) * len(batch_grid)
        msg = describe_unmeasured_cells(
            unmeasured,
            n_cells,
            remedy="Pass the deployment's real --max-num-seqs so the grid stops at reachable batches.",
        )
        print(f"[TKV mtp-autotune] WARNING: m={mtp_block_m}: {msg}", flush=True)
        logger.warning("TKV mtp-autotune m=%s: %s", mtp_block_m, msg)
    for bucket in seq_len_buckets:
        pages_per_seq = (bucket + BS - 1) // BS
        if pages_per_seq > total_pages:
            print(
                f"[TKV mtp-autotune] bucket={bucket}: skip entirely — "
                f"pages_per_seq={pages_per_seq} > {total_pages} available",
                flush=True,
            )
            continue
        for b in batch_grid:
            if b * pages_per_seq > total_pages:
                continue
            best_t = float("inf")
            best_splits = 1
            per_split = []
            most = mtp_verify_most_splits(b, h_kv, int(wrapper._num_sms))
            for splits in _MTP_AUTOTUNE_SPLITS:
                try:
                    t = time_call(
                        wrapper,
                        kv_cache,
                        b,
                        splits,
                        bucket,
                        mtp_block_m,
                        _AUTOTUNE_TIMING_ITERS,
                        tile_tokens=tile_tokens,
                    )
                except Exception as e:
                    if oom_cells is not None and _met_oom(e):
                        oom_cells.append((b, bucket))
                        per_split.clear()
                        break
                    print(
                        f"[TKV mtp-autotune] bucket={bucket} b={b} splits={splits} "
                        f"tt={tile_tokens} ERR: {type(e).__name__}: {e}",
                        flush=True,
                    )
                    # Poisons the context: later calls fail with a misleading
                    # "reduce max-batch". Abort LOUDLY.
                    if _is_unrecoverable_cuda_error(e):
                        raise RuntimeError(
                            f"TKV mtp-autotune: unrecoverable CUDA fault at "
                            f"m={mtp_block_m} bucket={bucket} b={b} splits={splits} "
                            f"tt={tile_tokens}: "
                            f"{type(e).__name__}: {e}. The device context is now "
                            f"poisoned; aborting the sweep. This is the real cause "
                            f"of any later cublasGemmEx / CUDAGraph-capture failure "
                            f"— do NOT mistake it for an out-of-VRAM condition."
                        ) from e
                    failures.append((b, bucket, splits, type(e).__name__, str(e)))
                    continue
                per_split.append((splits, t))
                # Counts above the most a launch takes are timed so that the log shows what the limit costs.
                if splits <= most and t < best_t:
                    best_t = t
                    best_splits = splits
            if per_split:
                table[(b, bucket)] = (best_splits, tile_tokens)
                timings = " ".join(f"s{s}={t:.3f}" for s, t in per_split)
                at_edge = best_splits in (_MTP_AUTOTUNE_SPLITS[0], _MTP_AUTOTUNE_SPLITS[-1])
                edge = " LADDER-EDGE" if at_edge else ""
                rw = mtp_reduce_nwarps_for_shape(
                    b, mtp_block_m, int(wrapper._core._num_heads), int(wrapper._num_sms)
                )
                print(
                    f"[TKV mtp-autotune] m={mtp_block_m} bucket={bucket:>6} b={b:>3}: "
                    f"PICK splits={best_splits} tile_tokens={tile_tokens} "
                    f"({best_t:.3f}ms){edge} rw={rw} | {timings}",
                    flush=True,
                )
    elapsed = time.perf_counter() - t0
    print(
        f"[TKV mtp-autotune] m={mtp_block_m} complete: {len(table)} "
        f"(num_seqs, bucket) cells in {elapsed:.2f}s",
        flush=True,
    )
    # Free before capture so the scratch does not sit on the graph pool.
    del scratch
    kv_cache = None
    torch.cuda.empty_cache()
    # Zero points under TKV_NO_JIT=1 drops MTP verify to the unsplit kernel.
    if not table and failures and tkv_flags().no_jit:
        err_lines = [
            f"TKV mtp-autotune (m={mtp_block_m}) found NO viable split-K "
            f"variants under TKV_NO_JIT=1.",
            "MTP verify would silently fall through to the slow unsplit kernel.",
            "Refusing to start. Failures (up to 8 shown):",
        ]
        for b_f, bk_f, s_f, etype, emsg in failures[:8]:
            err_lines.append(f"  bucket={bk_f} batch={b_f} splits={s_f}: {etype}: {emsg[:160]}")
        if len(failures) > 8:
            err_lines.append(f"  ... and {len(failures) - 8} more")
        err_lines.append(
            "Fix: set TURBO_PRECOMPILE_SPEC to match --speculative-config's "
            "num_speculative_tokens (the entrypoint auto-detects it; if you see "
            "this, that failed), or unset TKV_NO_JIT to JIT on demand."
        )
        raise RuntimeError("\n".join(err_lines))
    return table
