# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Launches of the bf16 prefill over stored keys that ran, correctly, in another way than the card's fastest."""

from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)

#: The card gave no usable prices, so each work group decoded its own keys and no walk was cut.
NO_PRICES = "bf16_prefill_without_prices"
#: The scratch a boot reserved does not hold the keys of the step at once.
KEYS_BEYOND_SCRATCH = "bf16_prefill_keys_beyond_scratch"
#: The scratch a boot reserved does not hold the partials of the form that would have been chosen.
PARTIALS_BEYOND_SCRATCH = "bf16_prefill_partials_beyond_scratch"

_LOCK = threading.Lock()
_COUNTS = dict.fromkeys((NO_PRICES, KEYS_BEYOND_SCRATCH, PARTIALS_BEYOND_SCRATCH), 0)
_LOGGED: set[str] = set()


def note(name: str, detail: str) -> None:
    """Count a launch, and name the first of its kind in the log."""
    with _LOCK:
        _COUNTS[name] += 1
        first = name not in _LOGGED
        _LOGGED.add(name)
    if first:
        logger.warning("%s: %s. Later ones are only counted (stored_events.counts).", name, detail)


def counts() -> dict[str, int]:
    """Launches so far in this process, by name."""
    with _LOCK:
        out = dict(_COUNTS)
    from tkv.kernels import _devmod

    if _devmod.launch_host.cache_info().currsize:  # those of bound layers (_tkv_layer.h)
        keys, partials = _devmod.launch_host().layer.stored_beyond_scratch()
        out[KEYS_BEYOND_SCRATCH] += keys
        out[PARTIALS_BEYOND_SCRATCH] += partials
    return out


def _reset_for_tests() -> None:
    with _LOCK:
        _COUNTS.update(dict.fromkeys(_COUNTS, 0))
        _LOGGED.clear()
