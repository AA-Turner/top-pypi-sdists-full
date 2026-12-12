# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Configuration flags for the recent ring."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_float,
    _parse_int,
    _spec,
)


def _parse_ring_policy(raw: str | None, default: str) -> str:
    if raw is None or not raw.strip():
        return default
    val = raw.strip().lower()
    if val not in ("fifo", "comb"):
        raise ValueError(f"TKV_RECENT_RING_POLICY must be 'fifo' or 'comb', got {raw!r}")
    return val


RING_FLAG_SPECS: dict[str, FlagSpec] = {
    "recent_ring": _spec(
        "TKV_RECENT_RING",
        True,
        "bool",
        "Serve each sequence's newest TKV_RECENT_RING_W positions from an s8 "
        "ring beside the codes (vLLM and SGLang integrations). Off: every "
        "position reads the codes.",
        _parse_bool,
    ),
    "recent_ring_w": _spec(
        "TKV_RECENT_RING_W",
        None,
        "int",
        "Positions per sequence the recent ring keeps (its window). Unset "
        "(default): 128, or 64 when a 128-position ring for every engine "
        "sequence would take more than 2% of the engine's KV memory "
        "(tkv.runtime.recent_ring.RingPlan.for_engine). A value pins it.",
        _parse_int,
    ),
    "recent_ring_seqs": _spec(
        "TKV_RECENT_RING_SEQS",
        0,
        "int",
        "Concurrent sequences the recent ring holds a lane for. 0 (default): the "
        "engine's own concurrency cap (vLLM --max-num-seqs, SGLang "
        "max_running_requests, arbi-serve --max-batch), so every sequence the "
        "engine can run has one. A value pins it; a sequence beyond the lanes "
        "reads the codes.",
        _parse_int,
    ),
    "recent_ring_budget": _spec(
        "TKV_RECENT_RING_BUDGET",
        0.0,
        "float",
        "Opt-in cap: the largest share of the engine's KV memory the recent "
        "ring's lanes may take when TKV_RECENT_RING_SEQS is unset (never below "
        "8 lanes, or the engine's cap if lower). 0 (default): no cap, a lane "
        "per sequence the engine can run. A capped ring serves the sequences "
        "past its lanes from the codes: on MiniCPM5-2B at 32 sequences that "
        "cost 1 - TVD 0.11 at K2V2 and 0.018 at K4V4.",
        _parse_float,
    ),
    "recent_ring_policy": _spec(
        "TKV_RECENT_RING_POLICY",
        "fifo",
        "str",
        "Retention policy for the s8 ring: 'fifo' (newest W positions, default) or "
        "'comb' (importance-driven 16-chunk s8 tier: newest W/4 window plus 3W/4 "
        "SnapKV-seeded, running-mean attention-mass retained pool at equal bytes).",
        _parse_ring_policy,
    ),
}
