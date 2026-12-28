# SPDX-License-Identifier: Apache-2.0
"Facade for decode autotuning and pick dispatch."

from __future__ import annotations

import logging

import torch  # noqa: F401  (kept for monkeypatch target `at.torch.cuda`)

from tkv.config import tkv_flags
from tkv.kernels import decode_tune
from tkv.kernels.decode_cells import STATIC_MMA_TILE_TOKENS
from tkv.kernels.turbo_attn_decode import DECODE_HPW_MMA, decode_hpw_override, decode_mma_allowed

# ── re-export hub (cache ← sweep ← warm ← autotune) ──────────────────────────
# The autotune surface is split across the implementation modules listed in
# the module docstring; this facade re-imports their public (internal) names
# at TOP LEVEL — zero per-call cost — so external
# ``from tkv.runtime.autotune import ...`` imports are unchanged. Symbols a
# test monkeypatches (``_AUTOTUNE_DISK_DIR`` / ``_build_id`` in cache,
# ``_time_decode_call`` / ``_time_mtp_call`` in sweep, ``_stream_capturing``
# / ``_load_cached_mtp_table`` in mtp_pick) are patched on their OWNING
# module — their in-module readers reference them as module globals, so a
# patch on this facade's copy of the name would not land. The single-token
# pick functions that live in THIS module read the constants they need (e.g.
# ``_DEFAULT_TILE_TOKENS``, ``_AUTOTUNE_SEQ_LEN_BUCKETS``) via the re-imports
# below.
from tkv.runtime._autotune_cache import (
    _AUTOTUNE_DISK_DIR,
    _AUTOTUNE_TABLE_VERSION,
    _AUTOTUNE_TABLE_VERSION_V7,
    _AUTOTUNE_TABLES,
    _LEGACY_MIN_BLOCKS_PER_SM,
    _MTP_AUTOTUNE_TABLES,
    _VARIANT_SPLITK,
    _VARIANT_SWA_SPLITK,
    _atomic_write_text,
    _autotune_cache_path,
    _autotune_fingerprint,
    _build_id,
    _default_cache_dir,
    _fingerprint_sha8,
    _fp_identified,
    _load_cached_table,
    _save_cached_table,
    _stream_capturing,
    _sweep_domain_id,
    emit_provenance,
    fingerprint_token,
    provenance_line,
    table_picks,
    tuning_source_label,
    warm_start_incumbents,
)
from tkv.runtime._autotune_dispatch import (
    _MTP_SPLITS_MAX,
    _TARGET_WAVES_DEFAULT,
    _mtp_target_waves,
    _seq_len_bucket,
    mtp_verify_closed_form_splits,
    mtp_verify_most_splits,
    representative_capture_seq_len,
    window_split_cap,
)
from tkv.runtime._autotune_mtp_cache import (
    _MTP_AUTOTUNE_TABLE_VERSION,
    _load_cached_mtp_table,
    _mtp_autotune_fingerprint,
    _mtp_cache_path,
    _save_cached_mtp_table,
)
from tkv.runtime._autotune_mtp_pick import (
    _MTP_PICK_EMITTED,
    _MTP_UNSWEPT_WARNED,
    MTP_PICK_MARKER,
    _artifact_pick,
    _emit_mtp_pick,
    _mtp_splitk_num_splits,
    _mtp_table_pick,
    _page_size_of,
    _resolve_mtp_pick,
    _warn_mtp_unswept,
    mtp_tuned_params,
)
from tkv.runtime._autotune_sweep import (
    _AUTOTUNE_BATCHES,
    _AUTOTUNE_HPW,
    _AUTOTUNE_HPW_TILE_TOKENS,
    _AUTOTUNE_MIN_BLOCKS_PER_SM,
    _AUTOTUNE_PROBE_MIN_MS,
    _AUTOTUNE_PRUNE_RATIO,
    _AUTOTUNE_SEQ_LEN,
    _AUTOTUNE_SEQ_LEN_BUCKETS,
    _AUTOTUNE_SPLITS,
    _AUTOTUNE_SWA_SPLITS,
    _AUTOTUNE_SWA_TILE_TOKENS,
    _AUTOTUNE_TILE_TOKENS,
    _AUTOTUNE_TIMING_ITERS,
    _AUTOTUNE_TIMING_REPEATS,
    _CUDA_FATAL_MARKERS,
    _DEFAULT_TILE_TOKENS,
    _MTP_AUTOTUNE_BATCHES,
    _MTP_AUTOTUNE_SEQ_LEN_BUCKETS,
    _MTP_AUTOTUNE_SPLITS,
    _MTP_WARM_SEQ_LEN_BUCKETS,
    _batch_grid,
    _is_unrecoverable_cuda_error,
    _mtp_batch_grid,
    _run_autotune,
    _run_mtp_autotune,
    _seeded_ladder_order,
    _time_decode_call,
    _time_mtp_call,
    decode_compile_axes,
)
from tkv.runtime._autotune_warm import (
    _WARM_SEQ_LEN_BUCKETS,
    WarmComboResult,
    WarmCompileError,
    WarmLayerSpec,
    WarmResult,
    _alloc_scratch_kv_cache,
    _scratch_n_pages,
    _sweep_cells,
    bake_decode_cells,
    warm_autotune,
    warm_autotune_layers,
)
from tkv.runtime._tile_width import (
    TILE_WIDTH_SERVED,
    resolve_tile_tokens,
    serve_tile_width_path,
)

logger = logging.getLogger(__name__)

# Re-export surface: every name imported above is part of this module's public
# (internal) API. ``__all__`` keeps ``from tkv.runtime.autotune import *``
# correct and documents the seam external importers depend on; it also marks
# the re-imports as intentionally used so linters don't flag them.
__all__ = [
    "bake_decode_cells",
    # tile width (shared with MTP verify under TKV_TILE_WIDTH_INVARIANT)
    "TILE_WIDTH_SERVED",
    "resolve_tile_tokens",
    "serve_tile_width_path",
    # cache layer
    "_AUTOTUNE_DISK_DIR",
    "_AUTOTUNE_TABLE_VERSION",
    "_AUTOTUNE_TABLE_VERSION_V7",
    "_MTP_AUTOTUNE_TABLE_VERSION",
    "_AUTOTUNE_TABLES",
    "_LEGACY_MIN_BLOCKS_PER_SM",
    "_MTP_AUTOTUNE_TABLES",
    "_VARIANT_SPLITK",
    "_VARIANT_SWA_SPLITK",
    "_atomic_write_text",
    "_autotune_cache_path",
    "_autotune_fingerprint",
    "_build_id",
    "_default_cache_dir",
    "_sweep_domain_id",
    "_fingerprint_sha8",
    "_load_cached_mtp_table",
    "_load_cached_table",
    "_mtp_autotune_fingerprint",
    "_mtp_cache_path",
    "_save_cached_mtp_table",
    "_save_cached_table",
    "warm_start_incumbents",
    "_fp_identified",
    "_stream_capturing",
    "emit_provenance",
    "fingerprint_token",
    "provenance_line",
    "table_picks",
    "tuning_source_label",
    # sweep layer
    "_AUTOTUNE_BATCHES",
    "_AUTOTUNE_HPW",
    "_AUTOTUNE_HPW_TILE_TOKENS",
    "_AUTOTUNE_MIN_BLOCKS_PER_SM",
    "_AUTOTUNE_PROBE_MIN_MS",
    "_AUTOTUNE_PRUNE_RATIO",
    "_AUTOTUNE_SEQ_LEN",
    "_AUTOTUNE_SEQ_LEN_BUCKETS",
    "_AUTOTUNE_SPLITS",
    "_AUTOTUNE_SWA_SPLITS",
    "_AUTOTUNE_SWA_TILE_TOKENS",
    "_AUTOTUNE_TILE_TOKENS",
    "_AUTOTUNE_TIMING_ITERS",
    "_AUTOTUNE_TIMING_REPEATS",
    "_DEFAULT_TILE_TOKENS",
    "_MTP_AUTOTUNE_BATCHES",
    "_MTP_AUTOTUNE_SEQ_LEN_BUCKETS",
    "_MTP_AUTOTUNE_SPLITS",
    "_MTP_WARM_SEQ_LEN_BUCKETS",
    "_CUDA_FATAL_MARKERS",
    "decode_compile_axes",
    "_batch_grid",
    "_is_unrecoverable_cuda_error",
    "_seeded_ladder_order",
    "_mtp_batch_grid",
    "_run_autotune",
    "_run_mtp_autotune",
    "_time_decode_call",
    "_time_mtp_call",
    # warm layer
    "_WARM_SEQ_LEN_BUCKETS",
    "_alloc_scratch_kv_cache",
    "_scratch_n_pages",
    "_sweep_cells",
    "WarmComboResult",
    "WarmCompileError",
    "WarmLayerSpec",
    "WarmResult",
    "warm_autotune",
    "warm_autotune_layers",
    # dispatch primitives shared by both per-step pick paths
    "_seq_len_bucket",
    "representative_capture_seq_len",
    "_TARGET_WAVES_DEFAULT",
    # MTP per-step pick path
    "_mtp_splitk_num_splits",
    "_mtp_table_pick",
    "_mtp_target_waves",
    "_resolve_mtp_pick",
    "_artifact_pick",
    "_emit_mtp_pick",
    "_warn_mtp_unswept",
    "_page_size_of",
    "mtp_tuned_params",
    "MTP_PICK_MARKER",
    "_MTP_PICK_EMITTED",
    "_MTP_UNSWEPT_WARNED",
    "_MTP_SPLITS_MAX",
    "mtp_verify_closed_form_splits",
    "mtp_verify_most_splits",
    "window_split_cap",
    # facade (single-token per-step pick path, defined below)
    "_kv_tile_tokens",
    "_reference_seq_len",
    "_static_splits_heuristic",
    "decode_pick_batch",
    "_INVARIANT_PICK_BATCH_DEFAULT",
    "_warn_empty_table_fallback",
    "_select_picks",
    "_length_aware_splits",
    "_length_aware_heuristic_enabled",
    "decode_tune",
    "_KV_TILE_TOKENS_PER_CTA_DEFAULT",
    "_REFERENCE_SEQ_LEN_DEFAULT",
    "_SPLITS_MAX",
    "_LENGTH_AWARE_LADDER",
    "_LENGTH_AWARE_TARGET_TOKENS_PER_CTA",
    "_LENGTH_AWARE_REDUCE_CEILING_NUM",
]


_KV_TILE_TOKENS_PER_CTA_DEFAULT = 128
_REFERENCE_SEQ_LEN_DEFAULT = 2048
_SPLITS_MAX = 256
# Matches the other single-token ceilings already at 256
# (_AUTOTUNE_SPLITS[-1], _LENGTH_AWARE_LADDER[-1], and turbo_attn_decode's
# _TQ_AUTO_CEIL) so the CG-safe static fallback can reach the same splits
# the production ladders reach. occ_splits below is inversely proportional
# to grid_blocks (= batch * H_kv), so this ceiling only binds at small
# grid_blocks; everywhere occ_splits already resolves at or below it, this
# raise is a no-op.


def _kv_tile_tokens() -> int:
    "Return the configured KV tile size in tokens per split-K CTA."
    try:
        v = tkv_flags().kv_tile_tokens
        return v if v > 0 else _KV_TILE_TOKENS_PER_CTA_DEFAULT
    except ValueError:
        return _KV_TILE_TOKENS_PER_CTA_DEFAULT


def _reference_seq_len() -> int:
    "Return the reference sequence length for the static split heuristic."
    try:
        v = tkv_flags().reference_seq_len
        return v if v > 0 else _REFERENCE_SEQ_LEN_DEFAULT
    except ValueError:
        return _REFERENCE_SEQ_LEN_DEFAULT


#: Batch the single-token decode pick is KEYED on under
#: ``TKV_DECODE_BATCH_INVARIANT``.
#:
#: A tuning constant, not a correctness one: ANY fixed value makes the pick
#: batch-invariant, and the value only decides what that costs. It is the
#: SECOND line of the fix — a freshly-swept table has already had its batch
#: axis collapsed by ``_autotune_collapse._collapse_batch_axis``, which reads
#: the measured ladder and picks a candidate whose WORST cell is bounded,
#: something no single row can promise. This constant is what a table the
#: collapse did not reach falls back to: a stale disk cache, a top-up boot,
#: a bucket whose candidates were not all timed at every batch.
#:
#: A mid ladder rung is the right SHAPE for that fallback: the pick divides
#: by ``batch * H_kv``, so a rung at either end of the served batch range is
#: systematically over- or under-split for the other end, while a middle rung
#: is at most a few rungs from any of them. The collapse prints the regret it
#: measures for the table it rewrites, and
#: ``tests/test_decode_batch_invariant_pick.py`` pins that every batch
#: resolves through this one key.
_INVARIANT_PICK_BATCH_DEFAULT = 8


def decode_pick_batch(batch: int) -> int:
    "Return the batch size used to key single-token decode picks."
    if not tkv_flags().decode_batch_invariant:
        return max(1, int(batch))
    ref = int(tkv_flags().decode_pick_batch)
    return ref if ref > 0 else _INVARIANT_PICK_BATCH_DEFAULT


def _static_splits_heuristic(
    grid_blocks: int,
    num_sms: int,
    max_seq_len: int | None = None,
    k_bw: int | None = None,
    v_bw: int | None = None,
    *,
    h_kv: int = 0,
    mma: bool = True,
) -> tuple[str, int, int, int | None, int | None]:
    "Compute a deterministic static split-K fallback pick."
    if grid_blocks <= 0:
        # Autotune disabled + degenerate grid: fall back to a minimal
        # split count on the split-K kernel.
        return _VARIANT_SPLITK, 2, _DEFAULT_TILE_TOKENS, None, None
    if k_bw is None or v_bw is None:
        raise ValueError(
            "_static_splits_heuristic requires k_bw and v_bw; got "
            f"k_bw={k_bw!r} v_bw={v_bw!r}. Defaulting to K=4 would mask "
            "K∈{5,6,7,8} layers as K=4 to the heuristic and under-split them."
        )
    # ``grid_blocks`` is the sole batch carrier here, and ``occ_splits``
    # below divides by it -- so under TKV_DECODE_BATCH_INVARIANT it has to
    # be re-keyed onto the reference batch or this fallback re-introduces
    # the divergence the table path just removed. Needs ``h_kv`` to undo
    # the multiplication; callers that cannot name it stay un-re-keyed
    # rather than getting a wrong guess.
    # Route through standalone libtkv.so pure-C++ planner when built (zero Python planner duplication).
    from tkv.libtkv import load_capi

    capi = load_capi()
    if capi is not None and h_kv > 0 and max_seq_len is not None:
        f = tkv_flags()
        batch_eff = max(1, grid_blocks // int(h_kv))
        hpw_ov = decode_hpw_override()
        var_id, splits, tt, mb, hpw = capi.plan_decode_static(
            int(batch_eff),
            int(max_seq_len),
            int(h_kv),
            int(h_kv),
            128,
            int(k_bw),
            int(v_bw),
            int(num_sms),
            1 if (mma and decode_mma_allowed()) else 0,
            int(hpw_ov) if hpw_ov is not None else -1,
            1 if f.decode_batch_invariant else 0,
            int(f.decode_pick_batch or 0),
            1 if f.accept_invariant else 0,
            1 if f.tile_width_invariant else 0,
            int(_kv_tile_tokens()),
        )
        return (
            _VARIANT_SPLITK if var_id == 0 else _VARIANT_SWA_SPLITK,
            int(splits),
            int(tt),
            None if mb < 0 else int(mb),
            None if hpw < 0 else int(hpw),
        )

    if h_kv > 0:
        grid_blocks = decode_pick_batch(max(1, grid_blocks // int(h_kv))) * int(h_kv)
    # The tensor-core body is the decode path, the sliding-window entry's
    # too (its fp32 tile runs the exact arm), unless TKV_DECODE_MMA=0, a
    # SIMT heads-per-warp pin or a decode/verify invariance mode (whose tile
    # the verify pick fixes) says otherwise.
    f = tkv_flags()
    if (
        mma
        and decode_mma_allowed()
        and decode_hpw_override() in (0, DECODE_HPW_MMA)
        and not (f.accept_invariant or f.tile_width_invariant)
    ):
        return _static_mma_pick(grid_blocks, num_sms, max_seq_len=max_seq_len, k_bw=k_bw, v_bw=v_bw)
    tile = _kv_tile_tokens()
    ref_seq = _reference_seq_len()
    occ_splits = (_TARGET_WAVES_DEFAULT * num_sms + grid_blocks - 1) // grid_blocks
    tile_splits = (ref_seq + tile - 1) // tile
    # K-aware bump: at K>=5 the per-CTA register/SMEM pressure rises
    # (256-entry centroid LUT at K=8 vs 16 at K=4, 32-entry LUT at
    # K=5; packed-byte SMEM tile widens linearly with K). Scale
    # tile_splits by the K ratio over the K=4 reference so the static
    # fallback picks more, smaller splits — matches the direction the
    # live autotune sweep would take if it were allowed to run.
    #
    # The gate is ``>= 5`` (not ``>= 6``): K=5's packed-byte tile and
    # LUT footprint sit between K=4 and K=6, so under a deploy that
    # mixes K∈{4..8}, K=5 layers must be bumped too rather than landing
    # on the same splits as K=4 and being under-split.
    eff_bw = max(int(k_bw), int(v_bw))
    if eff_bw >= 5:
        # ratio: 5/4=1.25, 6/4=1.5, 7/4=1.75, 8/4=2.0
        tile_splits = (tile_splits * eff_bw + 3) // 4
    splits = min(_SPLITS_MAX, max(2, occ_splits, tile_splits))
    return _VARIANT_SPLITK, splits, _DEFAULT_TILE_TOKENS, None, None


# The tensor-core body's no-table pick. It sizes its splits from the live
# length in-kernel and reads ``num_splits`` as a ceiling, so the pick is one
# grid-filling wave at its residency: two 4-warp (tile 16) CTAs per SM. On a
# 4090 (MiniCPM D=128 K4V4 vq2, 42-layer graph replay) that cell is within
# 2.5% of the best (splits x tile x min-blocks) cell at 1x131072, 8x16384,
# 64x2048, 1x16384 and 1x32768, where the SIMT fallback (four waves at tile
# 4, a one-warp mma CTA) costs 30-45%.
_STATIC_MMA_CTAS_PER_SM = 2
_STATIC_MMA_TILE_TOKENS = STATIC_MMA_TILE_TOKENS
_STATIC_MMA_HIGH_K_TILE_TOKENS = 8


def _static_mma_tile_tokens(k_bw: int | None, v_bw: int | None) -> int:
    "Choose a no-table MMA tile size compatible with codec shared-memory requirements."
    if k_bw is not None and (
        int(k_bw) >= 8 or (int(k_bw) == 4 and v_bw is not None and int(v_bw) >= 8)
    ):
        return _STATIC_MMA_HIGH_K_TILE_TOKENS
    return _STATIC_MMA_TILE_TOKENS


def _static_mma_pick(
    grid_blocks: int,
    num_sms: int,
    max_seq_len: int | None = None,
    *,
    k_bw: int | None = None,
    v_bw: int | None = None,
) -> tuple[str, int, int, None, int]:
    "Compute a static MMA split-K pick: one wave at 2 CTAs/SM, capped by sequence tiles."
    tile_tokens = _static_mma_tile_tokens(k_bw, v_bw)
    slots = _STATIC_MMA_CTAS_PER_SM * max(1, int(num_sms))
    gb = max(1, int(grid_blocks))
    # Fit inside one full wave at 2 CTAs/SM instead of rounding up to a power
    # of two: on non-power-of-two SM counts (e.g. 170-SM RTX 5090, 340 slots) a
    # pow2 ceiling pushes every small batch into a partial second wave (512
    # CTAs) and inflates the phase-2 reduce.
    splits = max(1, slots // gb)
    if max_seq_len is not None and int(max_seq_len) > 0:
        # Each 4-warp MMA CTA walks 4 * tile_tokens keys per step; splitting
        # past the number of full steps leaves idle splits and bloats reduce.
        step = 4 * int(tile_tokens)
        max_useful = max(1, (int(max_seq_len) + step - 1) // step)
        splits = min(splits, max_useful)
    return _VARIANT_SPLITK, min(splits, _SPLITS_MAX), tile_tokens, None, DECODE_HPW_MMA


# (k_bw, v_bw) cells we've already warned about — keeps the log to a
# single line per cell across the lifetime of the process. Cleared on
# import (cleared by Python's module-load semantics, not by us).
_FALLBACK_WARNED_CELLS: set[tuple[int | None, int | None]] = set()


def _warn_empty_table_fallback(k_bw: int | None, v_bw: int | None) -> None:
    "Warn once per bit-width pair when dispatch falls back because its autotune table is empty."
    key = (k_bw, v_bw)
    if key in _FALLBACK_WARNED_CELLS:
        return
    _FALLBACK_WARNED_CELLS.add(key)
    logger.warning(
        "TKV autotune: empty table for cell (k_bw=%s, v_bw=%s); falling "
        "back to _static_splits_heuristic. This layer's per-(k_bw, v_bw) "
        "fingerprint never got an autotune verdict — check the autotune "
        "sweep log for failures on this cell. Mixed-K deploys with a gap "
        "on the odd-K cells silently leave those layers under-tuned.",
        k_bw,
        v_bw,
    )


def _bucket_holding_batch(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]],
    available_buckets: list[int],
    bucket: int,
    batch: int,
) -> int:
    "Return the largest eligible bucket whose swept batches include the requested batch."
    covering = [
        b
        for b in available_buckets
        if b <= bucket and any(k >= batch for (k, blen) in table if blen == b)
    ]
    return covering[-1] if covering else bucket


def _select_picks(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]],
    batch: int,
    grid_blocks: int,
    num_sms: int,
    max_seq_len: int = 2048,
    H_kv: int = 1,
    k_bw: int | None = None,
    v_bw: int | None = None,
    mma: bool = True,
) -> tuple[str, int, int, int | None, int | None]:
    "Select a decode pick from the autotune table, falling back to the static heuristic when empty."
    # THE re-key, before ``batch`` is read for anything. Both the nearest-
    # batch table lookup below and the static fallback divide by it, and
    # both feed arithmetic order.
    batch = decode_pick_batch(batch)
    if not table:
        _warn_empty_table_fallback(k_bw, v_bw)
        return _static_splits_heuristic(
            grid_blocks,
            num_sms,
            max_seq_len,
            k_bw=k_bw,
            v_bw=v_bw,
            h_kv=int(H_kv),
            mma=mma,
        )
    target_bucket = _seq_len_bucket(max_seq_len)
    available_buckets = sorted({blen for (_, blen) in table.keys()})
    # Smallest bucket that is ≥ target; if none, largest available.
    bucket = next(
        (b for b in available_buckets if b >= target_bucket),
        available_buckets[-1],
    )
    bucket = _bucket_holding_batch(table, available_buckets, bucket, batch)
    keys_at_bucket = sorted(batch_key for (batch_key, blen) in table.keys() if blen == bucket)
    nearest = min(keys_at_bucket, key=lambda k: (abs(k - batch), k))
    kind, splits, tt, mb, hpw = table[(nearest, bucket)]
    if serve_tile_width_path():
        # THE tile width, resolved on the bucket alone through the call MTP
        # verify also makes. ``tile_tokens`` fixes the grouping of a
        # non-associative fp32 reduction, so a decode and the verify row
        # that proposed the same token must use one width or speculative
        # decoding's losslessness guarantee is asserted against a different
        # computation. Reading the same table row is not enough — verify
        # keys on its own ``num_seqs``, so the width has to be
        # batch-independent on both sides. Off, this row's OWN measured
        # width is served: the sweep timed it at this cell and nothing
        # else on the decode side is faster.
        new_tt = resolve_tile_tokens(table, max_seq_len)
        if new_tt != tt:
            # The heads-per-warp ladder is narrower than the tile ladder, so
            # the row's hpw was timed at its own width, not this one.
            hpw = 1
        tt = new_tt
    return _length_aware_splits((kind, splits, tt, mb, hpw), batch, max_seq_len, H_kv, num_sms)


# Length-aware decode-splits ladder. The autotune table is keyed by
# seq_len bucket, but ``num_splits`` can still need a per-call bump
# when the actual seq_len exceeds the bucket pick's per-CTA work
# envelope. ``tile_tokens`` is bucket-driven only (this refine never
# touches it).
_LENGTH_AWARE_LADDER = (2, 4, 8, 16, 32, 64, 128, 256)
_LENGTH_AWARE_TARGET_TOKENS_PER_CTA = 256
_LENGTH_AWARE_REDUCE_CEILING_NUM = 512  # H_kv=2 → 256, H_kv=8 → 64


def _length_aware_heuristic_enabled() -> bool:
    "Return whether length-aware split refinement is enabled."
    return tkv_flags().decode_length_heuristic


def _length_aware_splits(
    table_pick: tuple[str, int, int, int, int],
    batch: int,
    seq_len: int,
    H_kv: int,
    num_sms: int,
) -> tuple[str, int, int, int, int]:
    "Refine a table pick's split count using runtime sequence length; preserve its other parameters."
    variant, table_splits, table_tile_tokens, table_lbmb, table_hpw = table_pick
    if not _length_aware_heuristic_enabled():
        return table_pick
    # Only the full-attn split-K kernel benefits from this refinement.
    # Length-driven refinement applies only to the full-attn split-K
    # variant. The SWA-splitk kernel has its own ladder
    # (``_AUTOTUNE_SWA_SPLITS``) and a per-CTA loop bounded by the
    # sliding window, so it is left untouched.
    if variant != _VARIANT_SPLITK:
        return table_pick
    if seq_len <= 0 or H_kv <= 0:
        return table_pick
    # The tensor-core body sizes its splits from the live length in-kernel
    # and reads ``num_splits`` only as a ceiling, so the tokens-per-CTA floor
    # below has nothing to add; raising the ceiling only launches a second
    # wave of CTAs (4090, 42-layer replay: 1x131072 attend 67.9 -> 59.6 us,
    # 8x16384 64.4 -> 59.2, 64x2048 64.0 -> 59.1 with the measured pick kept).
    if table_hpw == DECODE_HPW_MMA:
        return table_pick
    # A pick above the ladder was measured at a cell the refine's own bounds
    # do not reach (the sweep's wide splits); raising only, it has nothing
    # to add, and clamping it to the ladder would undo the measurement.
    if table_splits > _LENGTH_AWARE_LADDER[-1]:
        return table_pick

    work_floor = (
        seq_len + _LENGTH_AWARE_TARGET_TOKENS_PER_CTA - 1
    ) // _LENGTH_AWARE_TARGET_TOKENS_PER_CTA
    reduce_ceiling = max(64, _LENGTH_AWARE_REDUCE_CEILING_NUM // max(1, H_kv))

    # Grid-saturation cap: the optimum splits keeps grid
    # = batch × H_kv × splits at ~4× num_sms. Beyond that, more splits
    # inflates the reduce phase without parallelism gain. Without this
    # cap the heuristic over-splits at higher batch and regresses
    # long-context multi-stream workloads.
    # Idempotent when _select_picks already re-keyed, and the guard for a
    # direct caller that did not: the cap is 4x wider at batch 1 than at
    # batch 4, so it moves ``splits`` on its own at every seq_len >= 4096
    # even when the table row is identical.
    bH = max(1, decode_pick_batch(batch)) * H_kv
    saturation_cap = max(1, (4 * max(1, num_sms) + bH - 1) // bH)

    desired = min(work_floor, reduce_ceiling, saturation_cap)
    desired = max(desired, table_splits)  # never decrease the table pick
    desired = min(desired, _LENGTH_AWARE_LADDER[-1])

    if desired < _LENGTH_AWARE_LADDER[0]:
        return (variant, table_splits, table_tile_tokens, table_lbmb, table_hpw)
    final_splits = max(r for r in _LENGTH_AWARE_LADDER if r <= desired)
    return (variant, final_splits, table_tile_tokens, table_lbmb, table_hpw)
