# SPDX-License-Identifier: Apache-2.0
"Select and report runtime parameters for MTP verification."

from __future__ import annotations

import logging

from tkv.config import tkv_flags
from tkv.kernels import decode_tune
from tkv.runtime._autotune_cache import (
    _AUTOTUNE_DISK_DIR,
    _MTP_AUTOTUNE_TABLES,
    _stream_capturing,
    fingerprint_token,
)
from tkv.runtime._autotune_dispatch import (
    _mtp_target_waves,
    _seq_len_bucket,
    mtp_verify_closed_form_splits,
    mtp_verify_most_splits,
    window_split_cap,
)
from tkv.runtime._autotune_first_use import first_use_refused, shape_name
from tkv.runtime._autotune_mtp_cache import (
    _load_cached_mtp_table,
    _mtp_autotune_fingerprint,
)
from tkv.runtime._tile_width import resolve_tile_tokens, serve_tile_width_path

logger = logging.getLogger(__name__)


#: ``(fingerprint, num_seqs, mtp_block_m)`` cells already stamped by
#: :func:`_emit_mtp_pick`.
_MTP_PICK_EMITTED: set[tuple] = set()

#: Prefix a boot log is grepped for to answer "which path chose the split".
MTP_PICK_MARKER = "[TKV mtp-splits]"


def _mtp_table_pick(
    table: dict[tuple[int, int], tuple[int, int]], num_seqs: int, max_seq_len: int
) -> tuple[tuple[int, int], int, int, int]:
    "Select the nearest entry from a bucketed MTP table."
    target_bucket = _seq_len_bucket(max_seq_len)
    buckets = sorted({bk for (_, bk) in table})
    bucket = next((b for b in buckets if b >= target_bucket), buckets[-1])
    keys = sorted(ns for (ns, bk) in table if bk == bucket)
    batch_key = min(keys, key=lambda k: (abs(k - num_seqs), k))
    return table[(batch_key, bucket)], bucket, batch_key, target_bucket


def _emit_mtp_pick(
    wrapper,
    fp,
    num_seqs: int,
    mtp_block_m: int,
    source: str,
    splits: int,
    detail: str,
    page_size: int = 0,
) -> None:
    "Log the selected MTP split and its source once per cell."
    capturing = _stream_capturing()
    key = (fp, int(num_seqs), int(mtp_block_m), capturing)
    if key in _MTP_PICK_EMITTED:
        return
    _MTP_PICK_EMITTED.add(key)
    fp_s = fingerprint_token(fp) if fp is not None else "none"
    H = int(getattr(wrapper._core, "_num_kv_heads", 0) or 0)
    sms = int(getattr(wrapper, "_num_sms", 0) or 0)
    ctas = int(num_seqs) * H * int(splits)
    per_sm = f"{ctas / sms:.2f}" if sms else "nan"
    # Phase-2 reduce is one CTA per (seq, row, head) and does not scale with
    # splits. Stated so the underfill is visible without a trace.
    Hq = int(getattr(wrapper._core, "_num_heads", 0) or 0)
    reduce_grid = int(num_seqs) * int(mtp_block_m) * Hq
    reduce_per_sm = f"{reduce_grid / sms:.2f}" if sms else "nan"
    print(
        f"{MTP_PICK_MARKER} fp={fp_s} block_m={mtp_block_m} num_seqs={num_seqs} "
        f"source={source} splits={splits} capturing={capturing} "
        f"H_kv={H} grid_ctas={ctas} num_sms={sms} ctas_per_sm={per_sm} "
        f"page_size={int(page_size)} reduce_grid={reduce_grid} "
        f"reduce_ctas_per_sm={reduce_per_sm} {detail}",
        flush=True,
    )


#: ``(fingerprint, block_m)`` cells already warned about by
#: :func:`_warn_mtp_unswept`.
_MTP_UNSWEPT_WARNED: set[tuple] = set()


def _warn_mtp_unswept(fp, mtp_block_m: int) -> None:
    "Warn once when an MTP shape uses closed-form parameters without measured data."
    key = (fp, int(mtp_block_m))
    if key in _MTP_UNSWEPT_WARNED:
        return
    _MTP_UNSWEPT_WARNED.add(key)
    logger.warning(
        "TKV mtp-autotune: no measured table for fp %s (block_m=%s) — this "
        "shape is served from the closed form for the life of the process. "
        "The boot sweep is the only site that can measure it (the pick is "
        "baked into the captured decode graph), so check that "
        "TKV_MTP_AUTOTUNE_BOOT_SWEEP is on and %s is writable.",
        fingerprint_token(fp) if fp is not None else "none",
        mtp_block_m,
        _AUTOTUNE_DISK_DIR,
    )


def _shared_tile_tokens(wrapper, kv_cache, max_seq_len: int) -> int | None:
    "Return the single-token decode tile width when sharing is enabled."
    if not serve_tile_width_path():
        return None
    try:
        from tkv.runtime._autotune_cache import (
            _AUTOTUNE_TABLES,
            _autotune_fingerprint,
            _load_cached_table,
        )

        fp = _autotune_fingerprint(wrapper, kv_cache)
        table = _AUTOTUNE_TABLES.get(fp)
        if not table and tkv_flags().first_use_tuning:
            table = _load_cached_table(fp)
            if table:
                _AUTOTUNE_TABLES[fp] = table
        # A missing table is NOT a missing answer: the shared resolver
        # returns the same default the single-token static heuristic uses,
        # so an untuned shape is invariant rather than left to two closed
        # forms that disagree (verify's is shape-aware and decode's is not).
        return resolve_tile_tokens(table, max_seq_len)
    except Exception as e:  # pragma: no cover - a lookup must never fail a step
        print(
            f"[TKV mtp-splits] shared tile-width lookup unavailable: {type(e).__name__}: {e}",
            flush=True,
        )
        return None


def _page_size_of(kv_cache) -> int:
    try:
        return int(kv_cache.shape[1])
    except Exception:
        return 0


def _artifact_pick(wrapper, kv_cache, num_seqs: int, mtp_block_m: int, max_seq_len: int):
    "Look up MTP parameters in the offline artifact."
    try:
        axes = decode_tune.shape_axes_from_wrapper(wrapper, kv_cache, mtp_block_m)
        art = decode_tune.load_artifact()
        bucket = _seq_len_bucket(max(1, int(max_seq_len)))
        return art, art.lookup(axes, decode_tune.flag_axes(), num_seqs, bucket)
    except Exception as e:  # pragma: no cover - a lookup must never fail a step
        logger.debug("[TKV decode-tune] lookup unavailable: %s: %s", type(e).__name__, e)
        return None, None


def mtp_tuned_params(
    wrapper, kv_cache, num_seqs: int, mtp_block_m: int, max_seq_len: int = 0
) -> tuple[int, int | None, int | None]:
    "Return the split count, tile width, and reduction warps for an MTP cell."
    return _resolve_mtp_pick(wrapper, kv_cache, num_seqs, mtp_block_m, max_seq_len)


def _mtp_splitk_num_splits(
    wrapper, kv_cache, num_seqs: int, mtp_block_m: int, max_seq_len: int = 0
) -> int:
    "Return the split count for an MTP cell."
    return _resolve_mtp_pick(wrapper, kv_cache, num_seqs, mtp_block_m, max_seq_len)[0]


def _resolve_mtp_pick(
    wrapper, kv_cache, num_seqs: int, mtp_block_m: int, max_seq_len: int = 0
) -> tuple[int, int | None, int | None]:
    "Resolve the split count, tile width, and reduction warps for an MTP cell."
    # THE tile width, resolved before any source answers so every return
    # path below carries the SAME one — under the pin a source may override
    # the split count it measured, never the width, because the width is
    # what has to match the c=1 decode of the same token. ``None`` when the
    # pin is off and each source serves the width it measured.
    shared_tt = _shared_tile_tokens(wrapper, kv_cache, max_seq_len)
    # The flag-truth receipt, stamped into every boot-log line this pick
    # emits: the two rules can name the same width at a given shape, so
    # nothing downstream can tell them apart from the served number alone.
    tw = f"tile_width={'shared' if shared_tt is not None else 'own'}"
    _env = tkv_flags().mtp_decode_splits
    if _env:
        _emit_mtp_pick(
            wrapper,
            None,
            num_seqs,
            mtp_block_m,
            "env",
            max(1, _env),
            f"seq_len={max_seq_len} coverage=env {tw}",
            page_size=_page_size_of(kv_cache),
        )
        return max(1, _env), shared_tt, None

    autotune_on = tkv_flags().mtp_autotune_splits
    most = mtp_verify_most_splits(num_seqs, wrapper._core._num_kv_heads, wrapper._num_sms)
    fp = None
    if autotune_on:
        fp = _mtp_autotune_fingerprint(wrapper, kv_cache, mtp_block_m)
        table = _MTP_AUTOTUNE_TABLES.get(fp)
        if not table and not first_use_refused(shape_name(wrapper, kv_cache, mtp_block_m)):
            # Read in production too. The key names the device, the shape,
            # the codec, the compiled kernel AND every dispatch flag by
            # NAME (``_MTP_DISPATCH_FLAGS``); a record that does not carry
            # this build's key-set is refused and said, not silently
            # matched. Under that key a node-local table is a measurement
            # of exactly this configuration — which is more than a shipped
            # artifact keyed to one model on one box can claim.
            table = _load_cached_mtp_table(fp)
            if table:
                _MTP_AUTOTUNE_TABLES[fp] = table
        if table:
            entry, bucket, batch_key, target = _mtp_table_pick(table, num_seqs, max_seq_len)
            splits, tile_tokens = entry
            splits = min(int(splits), most)
            clamp = "none" if bucket == target else f"{target}->{bucket}"
            _emit_mtp_pick(
                wrapper,
                fp,
                num_seqs,
                mtp_block_m,
                "table",
                splits,
                f"seq_len={max_seq_len} bucket={bucket} clamped={clamp} "
                f"batch_key={batch_key} cells={len(table)} {tw} "
                f"tile_tokens={shared_tt if shared_tt else tile_tokens}"
                f"{'' if shared_tt is None else ' (shared with decode)'}"
                f"{'' if shared_tt in (None, tile_tokens) else f' mtp_table_said={tile_tokens}'}",
                page_size=_page_size_of(kv_cache),
            )
            # Under the pin the MTP table's own width is NOT served: it is
            # the verify sweep's answer to a question verify does not get to
            # answer alone, because an unequal width breaks decode/verify
            # bit-identity — so the shared resolution wins and the
            # difference is stamped above rather than silently dropped.
            # Otherwise this cell's own measured width is what it timed.
            return splits, (shared_tt if shared_tt is not None else tile_tokens), None

        art, pick = _artifact_pick(wrapper, kv_cache, num_seqs, mtp_block_m, max_seq_len)
        if pick is not None and pick.coverage is not decode_tune.Coverage.FALLBACK:
            splits = min(most, max(1, int(pick.num_splits)))
            # A pick above the MTP ceiling is not a bad pick, it is evidence
            # the ceiling is binding. Say which happened.
            ceiling = "none" if splits == int(pick.num_splits) else f"{pick.num_splits}->{splits}"
            _emit_mtp_pick(
                wrapper,
                fp,
                num_seqs,
                mtp_block_m,
                "artifact-warm-start",
                splits,
                f"seq_len={max_seq_len} coverage={pick.coverage.value} "
                f"artifact={art.name} art_fp={pick.fingerprint} {pick.detail} "
                f"tile_tokens={pick.tile_tokens} reduce_nwarps={pick.reduce_nwarps} "
                f"splits_ceiling={ceiling} {tw} "
                f"served_tile_tokens={shared_tt if shared_tt else pick.tile_tokens}",
                page_size=_page_size_of(kv_cache),
            )
            return (
                splits,
                (shared_tt if shared_tt is not None else pick.tile_tokens),
                pick.reduce_nwarps,
            )
        # Neither a measured table nor an artifact cell. Say so ONCE, here,
        # where the gap becomes permanent: the pick is baked into the
        # captured graph and no later call can improve it.
        _warn_mtp_unswept(fp, mtp_block_m)

    H = int(wrapper._core._num_kv_heads)
    waves = _mtp_target_waves()
    splits = mtp_verify_closed_form_splits(num_seqs, H, wrapper._num_sms, waves)
    filled = splits
    window = getattr(getattr(wrapper, "_core", None), "_sliding_window", 0)
    splits = window_split_cap(splits, int(window or 0))
    _emit_mtp_pick(
        wrapper,
        fp,
        num_seqs,
        mtp_block_m,
        "closed-form",
        splits,
        f"seq_len={max_seq_len} autotune_on={autotune_on} capturing={_stream_capturing()} "
        f"target_waves={waves} coverage=closed-form window_cap={filled}->{splits} {tw} "
        f"tile_tokens={shared_tt}",
        page_size=_page_size_of(kv_cache),
    )
    return splits, shared_tt, None
