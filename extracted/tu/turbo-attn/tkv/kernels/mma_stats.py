# SPDX-License-Identifier: Apache-2.0
"Track process-wide counts of attention verify/decode routes and tensor-core fallbacks."

from __future__ import annotations

import threading

import torch

__all__ = ["CAPTURED", "COUNTERS", "record", "reset", "snapshot"]

#: Counter names: ``<body>_mma`` (engaged), ``<body>_mma_layout_fallback``,
#: ``verify_mma_tile_fallback``, and the verify route a uniform verify chunk was
#: dispatched to whatever body ran it: ``verify_split_k`` (the split-K decode
#: kernel's verify) or ``verify_prefill`` (the Turbo prefill verify route).
COUNTERS = (
    "mixed_verify_split",
    "mixed_verify_combined",
    "mixed_verify_declined",
    "decode_mma",
    "decode_mma_layout_fallback",
    "verify_mma",
    "verify_mma_layout_fallback",
    "verify_mma_tile_fallback",
    "verify_prefill",
    "verify_split_k",
)

#: Suffix of the share of a counter recorded while a CUDA graph was being
#: captured: a replay runs no Python, so the captured share is what a graph
#: replays and the rest ran eagerly.
CAPTURED = "_captured"

_LOCK = threading.Lock()
_COUNTS: dict[str, int] = dict.fromkeys(COUNTERS + tuple(c + CAPTURED for c in COUNTERS), 0)


def record(name: str) -> None:
    """Count one call of ``name`` (one of :data:`COUNTERS`)."""
    captured = torch.cuda.is_initialized() and torch.cuda.is_current_stream_capturing()
    with _LOCK:
        _COUNTS[name] += 1
        if captured:
            _COUNTS[name + CAPTURED] += 1


def snapshot() -> dict[str, int]:
    """The counts so far, each counter's captured share under ``<name>_captured``."""
    with _LOCK:
        return dict(_COUNTS)


def reset() -> None:
    """Zero every counter (tests)."""
    with _LOCK:
        for k in _COUNTS:
            _COUNTS[k] = 0
