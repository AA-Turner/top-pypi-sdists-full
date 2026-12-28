# SPDX-License-Identifier: Apache-2.0
"Shared helpers for autotune dispatch and split selection."

from __future__ import annotations

import math

from tkv.config import tkv_flags
from tkv.runtime._autotune_sweep import _AUTOTUNE_SEQ_LEN_BUCKETS

# CTA waves a closed-form split pick aims to fill when it has no measured
# table to read. Shared: the single-token static heuristic
# (``_static_splits_heuristic``) and the MTP last resort
# (``_mtp_target_waves``) both start from this number, so one path cannot
# drift to a different notion of "saturated" than the other.
_TARGET_WAVES_DEFAULT = 4

# Split ceiling for the MTP (BLOCK_M >= 2) verify kernel. Deliberately NOT
# the single-token ``_SPLITS_MAX``: the verify kernel co-resides 2 CTAs/SM
# (mtp_min_blocks_per_sm + mtp_target_blocks), so 128 splits is already
# num_seqs * H_kv * 128 = 256 CTAs -- two per SM on a 128-SM device -- and
# the phase-2 partials it has to reduce scale with ``block_m * splits``,
# which the single-token path does not pay. Lives here so every caller that
# launches that kernel clamps on ONE constant; two callers holding two
# ceilings launch the same kernel at two different widths.
_MTP_SPLITS_MAX = 128


def _mtp_target_waves() -> int:
    "Return the target CTA waves for MTP split selection."
    tb = int(getattr(tkv_flags(), "mtp_target_blocks", 0) or 0)
    return tb if tb > 0 else _TARGET_WAVES_DEFAULT


def mtp_verify_closed_form_splits(
    num_seqs: int, num_kv_heads: int, num_sms: int, waves: int | None = None
) -> int:
    "Return the closed-form split count for an MTP verify launch."
    if waves is None:
        waves = _mtp_target_waves()
    grid = max(1, int(num_seqs) * int(num_kv_heads))
    splits = max(1, -(-int(waves) * int(num_sms) // grid))
    return min(_MTP_SPLITS_MAX, splits)


def mtp_verify_most_splits(num_seqs: int, num_kv_heads: int, num_sms: int) -> int:
    """The most splits a verify launch of the decode kernel takes, whatever source picks them.

    The scratch of a bound launch is stated for this count, before or after a table is measured, so no
    table, artifact or later sweep may pick more. It is the operator's pin, or the closed form, which
    gives every SM several CTAs already, rounded up to a count that the sweep times: a power of two.
    """
    pin = int(tkv_flags().mtp_decode_splits or 0)
    if pin:
        return max(1, pin)
    closed = mtp_verify_closed_form_splits(num_seqs, num_kv_heads, num_sms)
    return 1 << (closed - 1).bit_length()


def window_split_cap(splits: int, sliding_window: int) -> int:
    """``splits`` held to a sliding window's walk (``TKV_MTP_WINDOW_SPLIT_KEYS``).

    The closed form fills the SM waves whatever the scan. A windowed layer's verify block scans
    about the window at any context, so a wave-filling count cuts that fixed scan into splits of a
    few sub-tiles, each paying a CTA's prologue, codec-table load and merge for almost no walk. A
    function of the layer's window alone (not of the block's rows, which the closed form does not
    see either), so a captured graph and its replays agree.
    """
    keys = int(tkv_flags().mtp_window_split_keys)
    if keys <= 0 or int(sliding_window) <= 0:
        return int(splits)
    return max(1, min(int(splits), int(sliding_window) // keys))


def _seq_len_bucket(seq_len: int) -> int:
    "Map a sequence length to its autotune bucket, clipping to the available range."
    if seq_len <= 0:
        return _AUTOTUNE_SEQ_LEN_BUCKETS[0]
    for b in _AUTOTUNE_SEQ_LEN_BUCKETS:
        if seq_len <= b:
            return b
    return _AUTOTUNE_SEQ_LEN_BUCKETS[-1]


def representative_capture_seq_len(max_context_len: int) -> int:
    "Return the nearest autotune bucket for CUDA-graph capture, or zero for an unknown context length."
    ctx = int(max_context_len or 0)
    if ctx <= 0:
        return 0
    buckets = sorted(int(b) for b in _AUTOTUNE_SEQ_LEN_BUCKETS)
    if not buckets:
        return ctx
    if ctx <= buckets[0]:
        return buckets[0]
    if ctx >= buckets[-1]:
        return buckets[-1]
    # Nearest in log space. Nearest-rounding may land BELOW ctx (1216→1024) —
    # that is the intended de-over-split.
    #
    # It is NOT free of numerics. Split-K is not exact in fp32:
    # ``num_splits`` sets the token boundaries
    # (``tokens_per_split = ceil(scan_len / num_splits)``) and the length of
    # the sequential rescale chain phase-2 merges the partials with, so a
    # different count sums a different grouping and can emit different bf16
    # bits from identical inputs. The de-over-split is still right — it is a
    # perf choice with a numerical consequence, not a free one, and it is
    # safe HERE only because a capture bucket resolves the same count for
    # every batch (see ``autotune.decode_pick_batch``).
    lc = math.log(ctx)
    return int(min(buckets, key=lambda b: abs(math.log(b) - lc)))
