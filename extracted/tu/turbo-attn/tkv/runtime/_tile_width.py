# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolves a shared tile width for decode and verify."

from __future__ import annotations

from collections import Counter

from tkv.kernels.turbo_attn_decode import (
    DEFAULT_TILE_TOKENS,
    SHARED_TILE_TOKENS,
    tile_width_invariant,
)
from tkv.runtime._autotune_dispatch import _seq_len_bucket

__all__ = [
    "TILE_WIDTH_SERVED",
    "resolve_tile_tokens",
    "serve_tile_width_path",
    "tile_width_invariant",
]

#: How many picks each tile-width rule has served since import, keyed
#: ``"shared"`` / ``"own"``. THE receipt: the two rules can resolve to the
#: same number at a given shape, so a bench arm that reads the served width
#: — or diffs the output text — cannot tell which one ran. Both pick paths
#: (:func:`tkv.runtime.autotune._select_picks` for decode and
#: ``_autotune_mtp_pick._shared_tile_tokens`` for verify) read the flag
#: independently, so both are counted and a half-gated build shows up as a
#: nonzero count on both keys.
TILE_WIDTH_SERVED: dict[str, int] = {"shared": 0, "own": 0}


def serve_tile_width_path() -> bool:
    "Record a tile-width resolution and return whether it uses the shared rule."
    shared = tile_width_invariant()
    TILE_WIDTH_SERVED["shared" if shared else "own"] += 1
    return shared


def _bucket_for(table_buckets: list[int], max_seq_len: int) -> int | None:
    "Return the dispatch bucket for a runtime sequence length."
    if not table_buckets:
        return None
    target = _seq_len_bucket(max(1, int(max_seq_len)))
    return next((b for b in table_buckets if b >= target), table_buckets[-1])


def resolve_tile_tokens(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]] | None,
    max_seq_len: int,
) -> int:
    "Return the shared tile width for a sequence length, or the default when unavailable."
    tt = _table_tile_tokens(table, max_seq_len)
    if tt is None or int(tt) not in SHARED_TILE_TOKENS:
        return int(DEFAULT_TILE_TOKENS)
    return int(tt)


def _table_tile_tokens(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]] | None,
    max_seq_len: int,
) -> int | None:
    """The width this table carries for the resolved bucket, or ``None``."""
    if not table:
        return None
    buckets = sorted({bk for (_b, bk) in table})
    bucket = _bucket_for(buckets, max_seq_len)
    if bucket is None:
        return None
    widths = [pick[2] for (b, bk), pick in table.items() if bk == bucket and len(pick) > 2]
    if not widths:
        return None
    counts = Counter(int(w) for w in widths)
    # Most-carried width; narrowest on a tie. Deterministic in the table's
    # CONTENTS, so two processes reading one table resolve the same width.
    return min(counts, key=lambda w: (-counts[w], w))
