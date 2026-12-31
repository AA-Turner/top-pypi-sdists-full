# SPDX-License-Identifier: Apache-2.0
"Eager autotuning and scratch allocation for runtime warmup."

from __future__ import annotations

import logging
import time
from types import SimpleNamespace
from typing import Any, NamedTuple

import torch

from tkv.config import tkv_flags
from tkv.runtime._autotune_cache import (
    _AUTOTUNE_TABLES,
    _MTP_AUTOTUNE_TABLES,
    _autotune_fingerprint,
    _fingerprint_sha8,
    _fp_identified,
    _load_cached_table,
    _save_cached_table,
    _stream_capturing,
    emit_provenance,
    tuning_source_label,
    warm_start_incumbents,
)
from tkv.runtime._autotune_first_use import shape_name
from tkv.runtime._autotune_mtp_cache import (
    _load_cached_mtp_table,
    _mtp_autotune_fingerprint,
    _mtp_cache_path,
    _save_cached_mtp_table,
)

# The per-combo tuning-Core build + kernel pre-compile (and the fail-loud
# diagnostics that classify a failure as transient or structural) live in
# their own module. The names below are re-exported
# because callers outside this module reach for them —
# ``from tkv.runtime._autotune_warm import _build_tuning_core`` in the
# pick-stability bench, ``WarmCompileError`` /
# ``_is_transient_compile_failure`` in the fail-loud tests, and the facade's
# ``from tkv.runtime.autotune import ...`` — and because
# ``warm_autotune_layers`` below must read the builders as THIS module's
# globals for those tests' ``_build_tuning_core`` stub to land. The message
# builders they call are internal to ``_autotune_precompile`` and stay there.
from tkv.runtime._autotune_precompile import (
    WarmCompileError as WarmCompileError,
)
from tkv.runtime._autotune_precompile import (
    _build_tuning_core as _build_tuning_core,
)
from tkv.runtime._autotune_precompile import (
    _compile_combo_or_raise as _compile_combo_or_raise,
)
from tkv.runtime._autotune_precompile import (
    _is_transient_compile_failure as _is_transient_compile_failure,
)
from tkv.runtime._autotune_precompile import (
    _warm_rotation_state as _warm_rotation_state,
)
from tkv.runtime._autotune_ring import ring_window_of
from tkv.runtime._autotune_sku import (
    lookup_sku_mtp_table,
    lookup_sku_splits_table,
    save_sku_mtp_table,
    save_sku_splits_table,
    sku_key_for,
)
from tkv.runtime._autotune_sweep import (
    _AUTOTUNE_SEQ_LEN_BUCKETS,
    _batch_grid,
    _mtp_batch_grid,
    _run_autotune,
    _run_mtp_autotune,
    batch_in_bucket,
    cap_seq_len_buckets,
    mtp_seq_len_buckets,
)

logger = logging.getLogger(__name__)


def _legal_cfgs(wrapper, seq_len_buckets) -> set:
    "Return configurations the autotune sweep can probe for this shape."
    from tkv.runtime._autotune_sweep import _decode_ladder

    return set(_decode_ladder(int(getattr(wrapper._core, "_sliding_window", 0) or 0), wrapper))


def _stamp_held_since(resolution: dict, generation: int) -> None:
    "Update the last-contested generation for each cell."
    for v in resolution.values():
        if v.get("resolved") or "held_since_generation" not in v:
            v["held_since_generation"] = int(generation)


def _trusted_prior(
    needed: set[tuple[int, int]], incumbents: dict, meta: dict, prior_gen: int
) -> tuple[dict, dict, int] | None:
    """Return a trusted prior table when it covers every needed cell."""
    if not incumbents or (needed - set(incumbents)):
        return None
    generation = prior_gen + 1
    resolution = {
        cell: {
            "resolved": False,
            "trusted_prior": True,
            "inherited": True,
            "n_contenders": None,
            "margin_pct": None,
            "sigma_pct": None,
            # Carried, not reset: staleness ages from the generation this
            # cell was last ACTUALLY measured, same as an ordinary held
            # cell threaded through _run_autotune.
            "held_since_generation": meta.get(cell, {}).get("held_since_generation", prior_gen),
        }
        for cell in incumbents
    }
    return dict(incumbents), resolution, generation


#: Transient a boot-time sweep may hold for its synthetic KV. ONE number
#: for every sweep that runs in the pre-capture phase (the decode split
#: sweep here, the prefill verify sweep in
#: :mod:`tkv.runtime.attend.verify_split_sweep`): they run one after the
#: other and each frees before the next, so the phase's peak is this
#: budget rather than a sum the pool was never sized against.
_SCRATCH_BUDGET_BYTES = 1 << 30


#: Shapes a boot sweep could not time within the memory it was given, by name, in the order met.
#: Decode and verify serve the static split there. A serving engine reads it after the warm.
LOST_TO_MEMORY: list[str] = []


def _note_lost(what: str, lost: set[tuple[int, int]], needed: int) -> None:
    "Name the cells memory cost a sweep, at ERROR: they serve an untimed split."
    if not lost:
        return
    cells = ", ".join(f"batch {b} at {n} tokens" for b, n in sorted(lost)[:4])
    more = f" and {len(lost) - 4} more" if len(lost) > 4 else ""
    said = f"{what}: {len(lost)} of {needed} cells ({cells}{more})"
    LOST_TO_MEMORY.append(said)
    logger.error("warm-autotune: out of memory, NOT tuned after smaller scratches: %s", said)


def _smaller_scratches(kv_cache, scratch_batch: int, seq_len_buckets):
    "The page counts to retry a sweep at: halves of the default, down to the least a sweep takes."
    BS = int(kv_cache.shape[1])
    pages = _scratch_n_pages(BS, int(kv_cache.shape[2]), scratch_batch, kv_cache.element_size())
    least = 4 * ((min(seq_len_buckets) + BS - 1) // BS)
    while pages > least:
        pages = max(pages // 2, least)
        yield pages


def _sweep_within_memory(
    wrapper, kv_cache, scratch_batch, needed, table, *, seq_len_buckets, **sweep_kwargs
) -> dict:
    """:func:`_run_autotune`, again on a smaller scratch for the cells an OOM cost it.

    Each retry keeps what is timed. A cell that needs more pages than the scratch that fits stays
    out of the table, and is named.
    """
    from tkv.runtime._autotune_sweep import _met_oom

    table = dict(table or {})
    smaller = _smaller_scratches(kv_cache, scratch_batch, seq_len_buckets)
    size: tuple[int, ...] = ()
    while True:
        oom: list[tuple[int, int]] = []
        scratch = None
        try:
            scratch = _alloc_scratch_kv_cache(wrapper, kv_cache, scratch_batch, *size)
            table = _run_autotune(
                wrapper,
                scratch,
                seq_len_buckets=seq_len_buckets,
                existing_table=table,
                oom_cells=oom,
                **sweep_kwargs,
            )
        except Exception as e:
            if not _met_oom(e):
                raise
            oom.append((0, 0))
        finally:
            del scratch
            torch.cuda.empty_cache()
        if not oom or not needed - set(table):
            break
        pages = next(smaller, None)
        if pages is None:
            break
        logger.warning("warm-autotune: out of memory; again with a scratch of %d pages", pages)
        size = (pages,)
    if oom or size:
        core = wrapper._core
        _note_lost(
            f"decode k{getattr(core, '_k_bw', '?')}/v{getattr(core, '_v_bw', '?')} "
            f"head={getattr(core, '_head_size', '?')}",
            needed - set(table),
            len(needed),
        )
    return table


def _alloc_scratch_kv_cache(wrapper, ref_kv_cache, max_batch: int, n_pages: int = 0):
    "Allocate a scratch KV cache for autotuning, of ``n_pages`` or the default size."
    BS = ref_kv_cache.shape[1]
    slot_elems = ref_kv_cache.shape[2]
    n_pages = n_pages or _scratch_n_pages(BS, slot_elems, max_batch, ref_kv_cache.element_size())
    return torch.empty(
        (n_pages, BS, slot_elems),
        dtype=ref_kv_cache.dtype,
        device=ref_kv_cache.device,
    )


def _scratch_n_pages(BS: int, slot_elems: int, max_batch: int, elem_bytes: int) -> int:
    "Compute the page count for the autotuning scratch cache."
    smallest_bucket = _AUTOTUNE_SEQ_LEN_BUCKETS[0]
    largest_bucket = _AUTOTUNE_SEQ_LEN_BUCKETS[-1]
    pages_per_seq_min = (smallest_bucket + BS - 1) // BS
    pages_per_seq_max = (largest_bucket + BS - 1) // BS
    # Need at least: ``max_batch * pages_per_seq_min`` (so the
    # batched-low-seq cells fit), ``1 * pages_per_seq_max`` (so the
    # long-context cells get b=1 coverage), and ``64 * pps(16384)``
    # (so 16k-ctx serving at high batch gets its own rows).
    high_bucket = max((b for b in _AUTOTUNE_SEQ_LEN_BUCKETS if b <= 16384), default=smallest_bucket)
    high_bucket_pages = min(max_batch, 64) * ((high_bucket + BS - 1) // BS)
    desired_pages = max(max_batch * pages_per_seq_min, pages_per_seq_max, high_bucket_pages)
    per_slot_bytes = BS * slot_elems * elem_bytes
    max_pages_by_budget = _SCRATCH_BUDGET_BYTES // per_slot_bytes
    n_pages = min(desired_pages, max_pages_by_budget)
    # Floor at smallest bucket × b=1 so we always host at least one cell.
    return max(n_pages, pages_per_seq_min)


def _sweep_cells(
    BS: int, n_pages: int, seq_len_buckets: tuple[int, ...], batch_grid: tuple[int, ...]
) -> set[tuple[int, int]]:
    "Return sweep cells that fit within the scratch cache."
    cells: set[tuple[int, int]] = set()
    for bucket in seq_len_buckets:
        pps = (bucket + BS - 1) // BS
        if pps > n_pages:
            continue
        for b in batch_grid:
            if b * pps <= n_pages and batch_in_bucket(b, bucket):
                cells.add((b, bucket))
    return cells


# Batched bucket ladder: the long buckets' batched cells dominate sweep time,
# and a batched long request steps DOWN to the largest bucket that timed its
# batch (see _select_picks). The warm sweep walks the whole ladder but times
# the long buckets for a lone sequence only (``batch_in_bucket``); the
# bypass arm's sweep stays on this prefix.
_WARM_SEQ_LEN_BUCKETS = _AUTOTUNE_SEQ_LEN_BUCKETS[:4]


def _parse_warm_autotune_buckets(raw: str) -> tuple[int, ...]:
    "Parse and validate the configured warm-autotune sequence-length buckets."
    values = tuple(sorted({int(tok.strip()) for tok in raw.split(",") if tok.strip()}))
    unknown = [v for v in values if v not in _AUTOTUNE_SEQ_LEN_BUCKETS]
    if not values or unknown:
        raise ValueError(
            f"TKV_WARM_AUTOTUNE_BUCKETS={raw!r} is invalid: every value must be "
            f"one of _AUTOTUNE_SEQ_LEN_BUCKETS={_AUTOTUNE_SEQ_LEN_BUCKETS}. "
            f"{'No values parsed.' if not values else f'Unknown: {unknown}.'} "
            f"_seq_len_bucket() only ever resolves a runtime seq_len to one of "
            f"those 6 fixed values, so any other bucket would sweep cells "
            f"dispatch can never select."
        )
    return values


def _resolve_warm_seq_len_buckets(max_context_len: int = 0) -> tuple[int, ...]:
    "Resolve the sequence-length buckets used for warm autotuning."
    raw = tkv_flags().warm_autotune_buckets
    if raw:
        return _parse_warm_autotune_buckets(raw)
    return cap_seq_len_buckets(_AUTOTUNE_SEQ_LEN_BUCKETS, _deployment_max_context(max_context_len))


def _deployment_max_context(max_context_len: int = 0) -> int:
    "Return the configured maximum context length, or zero if unknown."
    ctx = int(max_context_len or 0)
    return ctx if ctx > 0 else int(tkv_flags().autotune_max_context or 0)


def _mtp_tuning_wrapper(wrapper):
    "Adapt a single-token tuning wrapper for the MTP autotune sweep."
    from tkv.kernels.page_metadata import compute_page_metadata_cuda
    from tkv.kernels.turbo_attn_decode import tq_splitk_batch_mtp_decode

    return SimpleNamespace(
        _core=wrapper._core,
        _num_sms=wrapper._num_sms,
        _pgmeta_fn=compute_page_metadata_cuda,
        _mtp_splitk_fn=tq_splitk_batch_mtp_decode,
        _mtp_fn=None,
        _k_centroids_dev=getattr(wrapper, "_k_centroids_dev", None),
        _v_centroids_dev=getattr(wrapper, "_v_centroids_dev", None),
        _vq_mode_k=bool(getattr(wrapper, "_vq_mode_k", False)),
        _vq_mode_v=bool(getattr(wrapper, "_vq_mode_v", False)),
    )


def select_mtp_block_ms(mtp_block_ms, *, block_m_list=None) -> tuple[int, ...]:
    """Filter MTP verify widths to only those requested by ``block_m_list`` or env.

    Fixed-k drafters (e.g. DFlash2 k=7 -> ``block_m_list=(1, 8)``) only ever
    verify specific widths; skipping unused widths (e.g. m=2,3,4,6) avoids
    15-20s of wasted boot sweeps. ``m <= 1`` is always excluded (single-token).
    """
    if not mtp_block_ms:
        return ()
    candidates = sorted({int(m) for m in mtp_block_ms if int(m) > 1})
    if not candidates:
        return ()
    allowed: set[int] | None = None
    if block_m_list is not None:
        allowed = {int(m) for m in block_m_list if int(m) > 1}
    else:
        from tkv.config import tkv_flags

        raw = tkv_flags().mtp_autotune_widths
        if raw:
            allowed = {
                int(tok.strip()) for tok in raw.split(",") if tok.strip() and int(tok.strip()) > 1
            }
    if allowed is None:
        return tuple(candidates)
    return tuple(m for m in candidates if m in allowed)


def _mtp_sweep_within_memory(
    wrapper, kv_cache, block_m: int, max_num_seqs: int | None, buckets: tuple[int, ...]
) -> tuple[dict, bool]:
    """:func:`_run_mtp_autotune`, again on smaller scratches after an OOM: the pass that timed the
    most cells, whole (one pass has one tile width), and whether memory cost it none."""
    batches = _mtp_batch_grid(max_num_seqs)
    smaller = _smaller_scratches(kv_cache, max(batches), buckets)
    best: dict = {}
    pages, lost_any = 0, False
    while True:
        oom: list[tuple[int, int]] = []
        table = _run_mtp_autotune(
            wrapper,
            kv_cache,
            block_m,
            max_num_seqs=max_num_seqs,
            seq_len_buckets=buckets,
            oom_cells=oom,
            scratch_pages=pages,
        )
        best = max(best, table, key=len)
        if not oom:
            break
        lost_any = True
        pages = next(smaller, 0)
        if not pages:
            break
        logger.warning("mtp-autotune: out of memory; again with a scratch of %d pages", pages)
    if not lost_any:
        return best, True
    BS = int(kv_cache.shape[1])
    hosted = _scratch_n_pages(BS, int(kv_cache.shape[2]), max(batches), kv_cache.element_size())
    needed = {(b, n) for n in buckets for b in batches if b * ((n + BS - 1) // BS) <= hosted}
    lost = needed - set(best)
    _note_lost(f"verify, block width {block_m}", lost, len(needed))
    return best, not lost


def warm_mtp_autotune(
    wrapper,
    kv_cache,
    mtp_block_ms,
    *,
    max_num_seqs: int | None = None,
    max_context_len: int = 0,
    block_m_list=None,
) -> int:
    "Tune MTP verify split tables before CUDA-graph capture."
    selected_ms = select_mtp_block_ms(mtp_block_ms, block_m_list=block_m_list)
    if not selected_ms:
        return 0
    if not tkv_flags().mtp_autotune_boot_sweep:
        logger.warning(
            "[TKV mtp-autotune] boot sweep OFF (TKV_MTP_AUTOTUNE_BOOT_SWEEP=0). "
            "This is the only site that can measure the MTP split pick — the "
            "pick is baked into the captured decode graph — so every shape "
            "without a shipped-artifact hit serves the closed form for the "
            "life of the process. See the [TKV mtp-splits] source= stamp."
        )
        return 0
    buckets = mtp_seq_len_buckets(_deployment_max_context(max_context_len))
    mtp_wrapper = _mtp_tuning_wrapper(wrapper)
    force_resweep = bool(tkv_flags().autotune_force_resweep)
    swept = 0
    for block_m in selected_ms:
        fp = _mtp_autotune_fingerprint(mtp_wrapper, kv_cache, block_m)
        if fp in _MTP_AUTOTUNE_TABLES:
            continue
        table = _load_cached_mtp_table(fp)
        regime = "cache-hit"
        sku_key = sku_key_for(mtp_wrapper, kv_cache, block_m=block_m)
        if not table and not force_resweep:
            sku_hit = lookup_sku_mtp_table(sku_key)
            if sku_hit is not None:
                table, regime = sku_hit
        if not table:
            regime = "swept"
            t0 = time.perf_counter()
            logger.info(
                "[TKV mtp-autotune] block_m=%s: no table for fp %s — measuring now "
                "(pre-capture, boot blocks here; buckets=%s max_num_seqs=%s). "
                "A second boot of this deployment reads %s back and times nothing.",
                block_m,
                _fingerprint_sha8(fp),
                buckets,
                max_num_seqs,
                _mtp_cache_path(fp),
            )
            try:
                table, whole = _mtp_sweep_within_memory(
                    mtp_wrapper, kv_cache, block_m, max_num_seqs, buckets
                )
            except Exception as e:
                logger.warning(
                    "warm_autotune: MTP sweep failed for %s: %s — this shape "
                    "will serve the closed form; there is no later retry (the pick "
                    "is captured)",
                    shape_name(mtp_wrapper, kv_cache, block_m),
                    e,
                )
                continue
            if table:
                swept += 1
                # A cached table is never topped up, so one that memory cut short is not kept.
                if whole:
                    _save_cached_mtp_table(fp, table)
                    save_sku_mtp_table(sku_key, table)
            logger.info(
                "[TKV mtp-autotune] block_m=%s: measured %d cells in %.1fs",
                block_m,
                len(table),
                time.perf_counter() - t0,
            )
        if table:
            _MTP_AUTOTUNE_TABLES[fp] = table
            logger.info(
                "[TKV mtp-autotune] block_m=%s %s: %d (num_seqs, bucket) cells, "
                "splits=%s tile_tokens=%s (fp %s)",
                block_m,
                regime,
                len(table),
                sorted({int(v[0]) for v in table.values()}),
                sorted({int(v[1]) for v in table.values()}),
                _fingerprint_sha8(fp),
            )
    return swept


def _needed_cells(kv_cache, seq_len_buckets) -> tuple[set[tuple[int, int]], int]:
    "The (batch, bucket) cells a sweep would time for this cache, and the sweep's scratch batch."
    cap = int(tkv_flags().autotune_max_batch or 0)
    batch_grid = _batch_grid(cap if cap > 0 else None)
    scratch_batch = max(batch_grid)
    needed = _sweep_cells(
        int(kv_cache.shape[1]),
        _scratch_n_pages(
            int(kv_cache.shape[1]),
            int(kv_cache.shape[2]),
            scratch_batch,
            kv_cache.element_size(),
        ),
        tuple(seq_len_buckets),
        batch_grid,
    )
    return needed, scratch_batch


def table_without_sweep(wrapper, kv_cache, seq_len_buckets) -> dict | None:
    """The table :func:`warm_autotune` serves for this pair without timing a kernel, or ``None``
    when it will sweep: a disk table that holds every needed cell, or a trusted same-surface prior.
    The same decision warm_autotune makes, read before anything is compiled."""
    try:
        fp = _autotune_fingerprint(wrapper, kv_cache)
    except Exception:  # pragma: no cover - defensive, as warm_autotune
        return None
    if not _fp_identified(fp):
        return None
    needed, _ = _needed_cells(kv_cache, seq_len_buckets)
    table = _AUTOTUNE_TABLES.get(fp) or _load_cached_table(fp)
    if table and not needed - set(table):
        return table
    if tkv_flags().autotune_force_resweep:
        return None
    legal = _legal_cfgs(wrapper, seq_len_buckets)
    inherited, meta, prior_gen = warm_start_incumbents(fp, legal)
    trusted = _trusted_prior(needed, inherited, meta, prior_gen) if inherited else None
    if trusted is not None:
        return trusted[0]
    sku_hit = lookup_sku_splits_table(sku_key_for(wrapper, kv_cache), legal=legal)
    if sku_hit is not None and not (needed - set(sku_hit[0])):
        return sku_hit[0]
    return None


def warm_autotune(
    pairs,
    *,
    label: str = "",
    seq_len_buckets: tuple[int, ...] | None = None,
    mtp_block_ms=None,
    max_context_len: int = 0,
    block_m_list=None,
) -> int:
    "Eagerly autotune distinct decode fingerprints from wrapper-cache pairs."
    if not tkv_flags().autotune_splits:
        return 0
    if _stream_capturing():
        # Never sweep mid-capture; warm-tune must be called from an eager
        # init path. Silently no-op so a mis-timed call can't corrupt a
        # live capture.
        return 0
    if seq_len_buckets is None:
        # The shared resolver, so the eager and lazy sweeps walk one ladder.
        seq_len_buckets = _resolve_warm_seq_len_buckets(max_context_len)
    seen: set = set()
    swept = 0
    unidentified = 0
    trusted_total = 0
    for wrapper, kv_cache in pairs:
        if wrapper is None or kv_cache is None:
            continue
        if getattr(wrapper, "_splitk_fn", None) is None:
            # No split-K kernel bound (e.g. impl not finalized) — the
            # lazy path would fall back to the static heuristic anyway.
            continue
        try:
            fp = _autotune_fingerprint(wrapper, kv_cache)
        except Exception as e:  # pragma: no cover - defensive
            logger.debug("warm_autotune: fingerprint skipped: %s", e)
            continue
        if not _fp_identified(fp):
            # The caller compiled this combo's kernels immediately before
            # warm-tuning (``_compile_combo_or_raise``), so a variant the
            # dispatch BUILDS that the lookup cannot NAME is a defect in
            # the naming, not a degraded environment. It costs no error and
            # no wrong answer — just a permanently disabled disk cache and
            # a full re-sweep every boot — so say so at ERROR rather than
            # let it read as normal.
            unidentified += 1
            logger.error(
                "warm-autotune: the compiled decode kernel for H_kv=%s head=%s "
                "k%s/v%s could not be identified, so its autotune table cannot "
                "be cached and WILL be re-swept on every boot. The lookup is "
                "naming a module the dispatch never built.",
                getattr(wrapper._core, "_num_kv_heads", "?"),
                getattr(wrapper._core, "_head_size", "?"),
                getattr(wrapper._core, "_k_bw", "?"),
                getattr(wrapper._core, "_v_bw", "?"),
            )
        if fp in seen:
            continue
        seen.add(fp)
        # A table this process already holds is an earlier engine's: it covers that engine's
        # batches and contexts and says nothing of this one's verify widths, so what is missing
        # is found below, as for a table read from disk.
        held = _AUTOTUNE_TABLES.get(fp) or {}
        table = dict(held) or _load_cached_table(fp)
        # Coverage check (CPU-only math): does the persisted table already
        # hold every cell the sweep would run for THIS deployment's batch
        # cap? If yes → pure cache hit. If partially → incremental top-up
        # sweep of just the missing cells (e.g. a boot at --max-batch=128
        # atop a table tuned under --max-batch=32 only times the new
        # high-batch rows). Empty/missing table → full sweep.
        cap = int(tkv_flags().autotune_max_batch or 0)
        needed, scratch_batch = _needed_cells(kv_cache, seq_len_buckets)
        missing = needed - set(table.keys() if table else ())
        resolution: dict = {}
        generation = 0
        regime = "cache-hit" if table and not missing else ("topup" if table else "swept")
        if not table or missing:
            # Warm start: a table measured on THIS surface under a
            # different compiled kernel supplies the incumbent a HELD cell
            # falls back to (below) — or, when it covers every needed cell
            # and the operator has not asked to force a real re-verify, IS
            # the served table, full stop: no kernel launched.
            # TKV_AUTOTUNE_FORCE_RESWEEP=1 skips straight to the real
            # sweep, for re-verifying every kernel-identity change live.
            legal = _legal_cfgs(wrapper, seq_len_buckets)
            inherited, _meta, prior_gen = warm_start_incumbents(fp, legal)
            if inherited and not tkv_flags().autotune_force_resweep:
                trusted = _trusted_prior(needed, inherited, _meta, prior_gen)
                if trusted is not None:
                    table, resolution, generation = trusted
                    # Captured graphs may hold the picks this process already serves.
                    table = {**table, **held}
                    regime = "trusted-prior"
                    trusted_total += 1
            if regime != "trusted-prior" and not tkv_flags().autotune_force_resweep:
                sku_hit = lookup_sku_splits_table(sku_key_for(wrapper, kv_cache), legal=legal)
                if sku_hit is not None and not (needed - set(sku_hit[0])):
                    table, regime = sku_hit
                    trusted_total += 1
        if regime not in ("trusted-prior", "sku-disk") and (not table or missing):
            try:
                generation = prior_gen + 1 if inherited else 0
                table = _sweep_within_memory(
                    wrapper,
                    kv_cache,
                    scratch_batch,
                    needed,
                    table,
                    seq_len_buckets=seq_len_buckets,
                    resolution_out=resolution,
                    inherited=inherited,
                )
                if table:
                    swept += 1
                    _say_swept_despite_bake(wrapper, kv_cache, fp)
            except Exception as e:
                logger.warning(
                    "warm_autotune: sweep failed for %s (fp %s): %s — it has no split table; "
                    "the first decode tries again unless TKV_FIRST_USE_TUNING is off",
                    shape_name(wrapper, kv_cache),
                    _fingerprint_sha8(fp),
                    e,
                )
                continue
        if table and regime in ("cache-hit", "sku-disk"):
            # A disk/SKU hit is served as read, never written back.
            _AUTOTUNE_TABLES[fp] = table
        elif table:
            # Re-key before storing. The sweep BUILT the variants it timed,
            # so the compiled-kernel identity is knowable now even when it
            # was not at lookup (the lazy path reaches the table before any
            # compile). The table is filed under the kernel it measured.
            fp = _autotune_fingerprint(wrapper, kv_cache)
            _AUTOTUNE_TABLES[fp] = table
            _stamp_held_since(resolution, generation)
            _save_cached_table(fp, table, resolution=resolution, generation=generation)
            save_sku_splits_table(sku_key_for(wrapper, kv_cache), table)
        # A fingerprint names WHICH table decode ran against; it does not
        # say what that table PICKED. Both are needed for a result to be
        # reproducible from the log alone, so emit them together, once per
        # fingerprint, in a machine-parseable form.
        emit_provenance(fp, regime, table, resolution=resolution)
        # MTP verify is a separate table on the same tuning surface, and its
        # only other sweep site is capture-gated — so it must be swept here.
        warm_mtp_autotune(
            wrapper,
            kv_cache,
            mtp_block_ms,
            max_num_seqs=cap or None,
            max_context_len=max_context_len,
            block_m_list=block_m_list,
        )
    if seen:
        # State the provenance, not just the counts. A cache-hit is only
        # a measurement of THIS kernel because the fingerprint carries the
        # kernel-source id; it is logged at DEBUG so a debug boot log can be
        # read as evidence instead of as an unattributed number.
        logger.debug(
            "[TKV warm-autotune]%s %d fingerprint(s): %d swept here, %d trusted "
            "from a same-surface prior (no kernel launched), %d cache-hit "
            "(measured against sweep-src=%s)%s",
            f" {label}" if label else "",
            len(seen),
            swept,
            trusted_total,
            len(seen) - swept - trusted_total,
            tuning_source_label(),
            f" — {unidentified} UNIDENTIFIED, disk cache off" if unidentified else "",
        )
    return swept


def _say_swept_despite_bake(wrapper, kv_cache, fp) -> None:
    "Log configurations swept at startup despite baked autotune tables."
    from tkv.runtime._autotune_cache import _baked_tune_dir

    if _baked_tune_dir() is None:
        return
    core = wrapper._core
    logger.warning(
        "[TKV warm-autotune] swept at boot: no baked table for K%s/V%s, "
        "H_kv=%s, head=%s, page=%s, sliding=%s (fingerprint %s). The image "
        "bakes tables for its served default configuration only; this one is "
        "swept once per host and then read from the tune dir.",
        getattr(core, "_k_bw", "?"),
        getattr(core, "_v_bw", "?"),
        getattr(core, "_num_kv_heads", "?"),
        getattr(core, "_head_size", "?"),
        int(kv_cache.shape[1]),
        int(getattr(core, "_sliding_window", 0) or 0),
        _fingerprint_sha8(fp),
    )


class WarmComboResult(NamedTuple):
    "Outcome of precompiling one codec and bit-width combination."

    k_bw: int
    v_bw: int
    variants: int
    vq_k: bool = False
    vq_v: bool = False


class WarmResult(NamedTuple):
    "Result of warming autotuning layers."

    swept: int
    combos: tuple[WarmComboResult, ...]


class WarmLayerSpec(NamedTuple):
    "Inputs for one attention layer in warm autotuning."

    k_bw: int
    v_bw: int
    ops: Any
    layout_offsets: tuple
    kv_cache: Any
    head_size: int
    num_kv_heads: int
    num_heads: int
    # Whether the served layer's o_proj already absorbed OSCAR's output
    # rotation. It selects the decode kernel (``_oo1`` vs ``_oo0``) and so
    # the autotune fingerprint; a tuning Core that disagrees with the served
    # one sweeps and compiles a kernel serving never runs, and the served
    # fingerprint is then swept a second time, lazily, at the first decode.
    o_proj_folded: bool = False
    #: The recent ring the layer's decode reads: a window, an ``S8Ring`` or a
    #: ``RingLayer``; None for none. The tuning core then serves the ring build
    #: at that window, so the table is swept on, and keyed for, that build, and
    #: the pre-compile builds the ring build (``_rg1``) of every pick the sweep
    #: can make beside the ring-free one.
    ring: Any = None


def _warm_key(spec) -> tuple:
    "Return the precompile identity key for a served layer."
    return (
        (int(spec.k_bw), int(spec.v_bw)),
        bool(getattr(spec.ops, "vq_mode_k", False)),
        bool(getattr(spec.ops, "vq_mode_v", False)),
        bool(spec.o_proj_folded),
        ring_window_of(getattr(spec, "ring", None)),
    )


def table_decode_cells(table: dict, *, tile_path: bool | None = None) -> dict[str, set]:
    """The decode cells ``(tile_tokens, min_blocks, hpw)`` a dispatch reading ``table`` can launch, by
    range (``"full"``, ``"swa"``): the rows' own cells, and the width the tile-width path serves a
    row at (``_select_picks``) when that path is on (``tile_path``; default: this process's)."""
    from tkv.runtime.autotune import (
        _VARIANT_SWA_SPLITK,
        resolve_tile_tokens,
        serve_tile_width_path,
    )

    out: dict[str, set] = {"full": set(), "swa": set()}
    if tile_path is None:
        tile_path = serve_tile_width_path()
    for (_batch, bucket), (kind, _splits, tt, mb, hpw) in table.items():
        rng = "swa" if kind == _VARIANT_SWA_SPLITK else "full"
        out[rng].add((int(tt), mb, hpw))
        if tile_path:
            width = int(resolve_tile_tokens(table, bucket))
            if width != int(tt):
                out[rng].add((width, mb, 1))
    return out


def served_decode_cells(table: dict, spec, bits: tuple[int, int]) -> dict[str, set]:
    """:func:`table_decode_cells` plus the no-table default (``_static_splits_heuristic``), which a
    dispatch falls back to; ``None`` matches any value of that axis."""
    from tkv.runtime.autotune import _static_splits_heuristic

    out = table_decode_cells(table)
    for mma in (True, False):
        _kind, _splits, tt, mb, hpw = _static_splits_heuristic(
            1, 1, 2048, k_bw=bits[0], v_bw=bits[1], h_kv=int(spec.num_kv_heads), mma=mma
        )
        for rng in out:
            out[rng].add((int(tt), mb, hpw))
    return out


def bake_decode_cells(documents: list[dict]) -> dict[str, dict[str, list[list[int]]]]:
    """``TKV_BAKE_DECODE_CELLS`` for published split tables (their JSON documents): each table's
    cells (:func:`table_decode_cells`, the tile-width path's widths included, as a boot may serve
    either way), keyed by the codec vector width of the head the table was tuned at (its
    fingerprint's head size), as ``decode_pick_axes`` asks. A document this tkv cannot read names
    nothing."""
    from tkv.kernels.turbo_attn_decode import codec_decode_shape
    from tkv.runtime._autotune_cache import _parse_table_document

    out: dict[str, dict[str, set]] = {}
    for doc in documents:
        table = _parse_table_document(doc)
        if not table:
            continue
        width = str(codec_decode_shape(int(doc["fingerprint"][2]))[0])
        mine = out.setdefault(width, {"full": set(), "swa": set()})
        for rng, cells in table_decode_cells(table, tile_path=True).items():
            mine[rng] |= cells
    return {
        w: {rng: sorted([list(c) for c in cells]) for rng, cells in by.items()}
        for w, by in sorted(out.items())
    }


def _table_cells(wrapper, spec, bits, seq_len_buckets, max_context_len) -> dict | None:
    "The decode cells of the table this combo serves without a sweep, or ``None`` to build them all."
    if getattr(spec, "kv_cache", None) is None:
        return None
    try:
        buckets = seq_len_buckets or _resolve_warm_seq_len_buckets(max_context_len)
        table = table_without_sweep(wrapper, spec.kv_cache, buckets)
        return served_decode_cells(table, spec, bits) if table else None
    except Exception as e:  # noqa: BLE001 -- an unreadable table builds the whole ladder, as before
        logger.debug("warm_autotune_layers: served-table cells unavailable (%s); building all", e)
        return None


def warm_autotune_layers(
    specs,
    *,
    device,
    label: str = "",
    seq_len_buckets: tuple[int, ...] | None = None,
    mtp_block_ms=None,
    max_context_len: int = 0,
    block_m_list=None,
) -> WarmResult:
    "Build tuning cores and warm autotune distinct layer configurations."
    if not tkv_flags().autotune_splits or _stream_capturing():
        return WarmResult(swept=0, combos=())

    effective_mtp_ms = select_mtp_block_ms(mtp_block_ms, block_m_list=block_m_list) or None

    pairs: list = []
    keep: list = []  # hold tuning Cores alive across the sweep
    combos: list[WarmComboResult] = []
    seen: set = set()
    for spec in specs:
        bits = (int(spec.k_bw), int(spec.v_bw))
        # The codec FAMILY is part of the compiled .so name, so it belongs in
        # the dedup key: a per-layer-quantizer bundle (K=vq2 everywhere,
        # V=vq2 on one layer) has two layers at the same widths but
        # different kernels, and a bits-only key would compile the first and
        # leave the second to miss the cache under TKV_NO_JIT=1. The
        # autotune TABLE is family-independent, so this only widens the
        # pre-compile set, never the sweep.
        key = _warm_key(spec)
        if key in seen:
            continue
        seen.add(key)
        wrapper, core = _build_tuning_core(spec, bits, device)
        _warm_rotation_state(core, bits, device)
        pairs.append((wrapper, spec.kv_cache))
        keep.append(core)
        # A table this boot serves without sweeping names every cell decode will launch: only
        # those cells, and the no-table default, are built. The other race arms are built only
        # when the sweep that times them runs, and then all at once, before capture.
        cells = _table_cells(wrapper, spec, bits, seq_len_buckets, max_context_len)
        n_variants = _compile_combo_or_raise(
            core,
            spec,
            bits,
            mtp_block_ms=effective_mtp_ms,
            **({"decode_cells": cells} if cells else {}),
        )
        combos.append(
            WarmComboResult(
                k_bw=bits[0],
                v_bw=bits[1],
                variants=int(n_variants),
                vq_k=key[1],
                vq_v=key[2],
            )
        )
    n = (
        warm_autotune(
            pairs,
            label=label,
            seq_len_buckets=seq_len_buckets,
            mtp_block_ms=effective_mtp_ms,
            max_context_len=max_context_len,
            block_m_list=block_m_list,
        )
        if pairs
        else 0
    )
    del keep
    return WarmResult(swept=n, combos=tuple(combos))
