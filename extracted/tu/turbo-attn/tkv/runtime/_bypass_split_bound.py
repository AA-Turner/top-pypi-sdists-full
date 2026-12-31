# SPDX-License-Identifier: Apache-2.0
"Provides the maximum split-K partials a decode can allocate."

from __future__ import annotations

from typing import Any

import torch

#: The table half of the bound, per (fingerprint, max batch, lengths, table
#: identity). Every layer of a model shares one fingerprint, so the batch x
#: length walk runs once per boot.
_SPLIT_UNITS_BOUNDS: dict[tuple, int] = {}


def decode_split_units_bound(
    attend: Any, kv_cache: torch.Tensor, *, max_batch: int, max_seq_len: int
) -> int | None:
    "Return the maximum decode partial rows, or None when no bound is available."
    from tkv.config import tkv_flags
    from tkv.runtime._autotune_cache import (
        _AUTOTUNE_TABLES,
        _autotune_fingerprint,
        _load_cached_table,
    )
    from tkv.runtime._autotune_sweep import _AUTOTUNE_SEQ_LEN_BUCKETS
    from tkv.runtime.autotune import _select_picks, decode_pick_batch

    max_batch = int(max_batch)
    max_seq_len = int(max_seq_len)
    if max_batch <= 0 or max_seq_len <= 0:
        return 0
    if attend.sliding_window > 0 or not tkv_flags().autotune_splits:
        return None
    if any(p[0] is None for p in attend._picks_cache.values()):
        return None
    from tkv.runtime._bypass_tuning import _tuning_wrapper_for

    wrapper = _tuning_wrapper_for(attend, kv_cache)
    fp = _autotune_fingerprint(wrapper, kv_cache)
    table = _AUTOTUNE_TABLES.get(fp)
    if table is None and tkv_flags().first_use_tuning:
        table = _load_cached_table(fp)
        if table is not None:
            _AUTOTUNE_TABLES[fp] = table
    if not table:
        return None
    h_kv = attend.num_kv_heads
    lengths = sorted({min(int(b), max_seq_len) for b in _AUTOTUNE_SEQ_LEN_BUCKETS} | {max_seq_len})
    key = (fp, max_batch, tuple(lengths), id(table), len(table))
    units = _SPLIT_UNITS_BOUNDS.get(key)
    if units is None:
        units = 0
        for n in range(1, max_batch + 1):
            for length in lengths:
                splits = _select_picks(table, n, n * h_kv, wrapper._num_sms, length, H_kv=h_kv)[1]
                units = max(units, n * (int(splits) + 1))
        _SPLIT_UNITS_BOUNDS[key] = units
    # Picks this instance already memoised are what it serves for those
    # keys whatever the table says now.
    for (pick_batch, _length), picks in attend._picks_cache.items():
        served = [n for n in range(1, max_batch + 1) if decode_pick_batch(n) == pick_batch]
        if served:
            units = max(units, max(served) * (int(picks[0]) + 1))
    return int(units)
