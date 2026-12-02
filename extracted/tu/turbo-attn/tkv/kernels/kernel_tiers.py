# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Track and report kernel resolution counts, bytes, and times."

from __future__ import annotations

import atexit
import logging
import threading

logger = logging.getLogger(__name__)

#: The tiers, in resolution order; :func:`summary` prints them in this order.
TIERS = ("baked", "local", "share", "store", "compiled", "refused")

_LOCK = threading.Lock()
_SEEN: set[tuple[str, str]] = set()
_COUNT: dict[str, int] = dict.fromkeys(TIERS, 0)
_BYTES: dict[str, int] = dict.fromkeys(TIERS, 0)
_SECONDS: dict[str, float] = dict.fromkeys(TIERS, 0.0)
_LOGGED_AT: list[int] = [0]


def record(tier: str, name: str, nbytes: int = 0, seconds: float = 0.0) -> None:
    """Count module ``name`` as resolved by ``tier``; once per (tier, name)."""
    if tier not in _COUNT:
        raise ValueError(f"unknown kernel tier {tier!r} (one of {', '.join(TIERS)})")
    with _LOCK:
        if (tier, name) in _SEEN:
            return
        _SEEN.add((tier, name))
        _COUNT[tier] += 1
        _BYTES[tier] += int(nbytes)
        _SECONDS[tier] += float(seconds)


def tally() -> dict[str, dict[str, float]]:
    "Return per-tier kernel resolution counts, bytes, and times."
    with _LOCK:
        return {
            t: {"count": _COUNT[t], "bytes": _BYTES[t], "seconds": round(_SECONDS[t], 3)}
            for t in TIERS
        }


def reset() -> None:
    "Reset the kernel resolution tally."
    with _LOCK:
        _SEEN.clear()
        for t in TIERS:
            _COUNT[t] = 0
            _BYTES[t] = 0
            _SECONDS[t] = 0.0
        _LOGGED_AT[0] = 0


def summary(data: dict | None = None) -> str:
    "Format kernel resolution data as a tier summary."
    data = data or tally()
    parts = []
    for t in TIERS:
        row = data[t]
        n = int(row["count"])
        extra = []
        if row["bytes"]:
            extra.append(f"{row['bytes'] / 1e6:.1f} MB")
        if row["seconds"] and n:
            extra.append(f"{row['seconds']:.1f} s")
        parts.append(f"{t} {n}" + (f" ({' in '.join(extra)})" if extra else ""))
    return ", ".join(parts)


def log_summary(label: str = "tkv kernels") -> str:
    """Log :func:`summary` at INFO under ``label`` and return it."""
    data = tally()
    line = summary(data)
    with _LOCK:
        _LOGGED_AT[0] = sum(_COUNT.values())
    logger.info("%s: %s", label, line)
    return line


@atexit.register
def _at_exit() -> None:
    with _LOCK:
        pending = sum(_COUNT.values()) != _LOGGED_AT[0]
    if pending:
        try:
            log_summary("tkv kernels (process total)")
        except Exception:  # noqa: BLE001 -- logging may be torn down at exit
            pass
