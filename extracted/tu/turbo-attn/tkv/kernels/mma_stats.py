# SPDX-License-Identifier: Apache-2.0
"Track process-wide counts of tensor-core decode and verify calls and fallbacks."

from __future__ import annotations

import threading

__all__ = ["COUNTERS", "record", "reset", "snapshot"]

#: Counter names: ``<body>_mma`` (engaged), ``<body>_mma_layout_fallback`` and
#: ``verify_mma_tile_fallback``.
COUNTERS = (
    "decode_mma",
    "decode_mma_layout_fallback",
    "verify_mma",
    "verify_mma_layout_fallback",
    "verify_mma_tile_fallback",
)

_LOCK = threading.Lock()
_COUNTS: dict[str, int] = dict.fromkeys(COUNTERS, 0)


def record(name: str) -> None:
    """Count one call of ``name`` (one of :data:`COUNTERS`)."""
    with _LOCK:
        _COUNTS[name] += 1


def snapshot() -> dict[str, int]:
    """The counts so far."""
    with _LOCK:
        return dict(_COUNTS)


def reset() -> None:
    """Zero every counter (tests)."""
    with _LOCK:
        for k in _COUNTS:
            _COUNTS[k] = 0
