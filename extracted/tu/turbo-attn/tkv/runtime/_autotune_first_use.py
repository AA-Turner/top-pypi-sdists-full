# SPDX-License-Identifier: Apache-2.0
"The rule for a launch that finds no split table, once the engine serves."

from __future__ import annotations

import logging
import threading
from typing import Any

import torch

from tkv.config import tkv_flags

logger = logging.getLogger(__name__)

_LOCK = threading.Lock()
_MISSING: dict[str, int] = {}


def missing_tables() -> dict[str, int]:
    """How often each shape was looked up without a table while ``first_use_tuning`` was off."""
    with _LOCK:
        return dict(_MISSING)


def shape_name(wrapper: Any, kv_cache: torch.Tensor | None = None, block_m: int = 1) -> str:
    "The layer shape of a split table, as a log names it."
    core = wrapper._core
    page = "" if kv_cache is None else f" page={int(kv_cache.shape[1])}"
    return (
        f"k{getattr(core, '_k_bw', '?')}/v{getattr(core, '_v_bw', '?')} "
        f"H_kv={getattr(core, '_num_kv_heads', '?')} head={getattr(core, '_head_size', '?')}{page} "
        f"window={int(getattr(core, '_sliding_window', 0) or 0)} rows={int(block_m)}"
    )


def first_use_refused(name: str) -> bool:
    """Whether the launch that lacks ``name``'s table must take the built-in split.

    Timing a table holds the card for seconds and reading one waits for a disk. A request pays for
    either, so an engine that serves turns ``first_use_tuning`` off after its warm. The table is
    then missing for good, which is counted at each lookup and said once.
    """
    if tkv_flags().first_use_tuning:
        return False
    with _LOCK:
        _MISSING[name] = _MISSING.get(name, 0) + 1
        first = _MISSING[name] == 1
    if first:
        logger.warning(
            "[TKV autotune] no split table for %s, and TKV_FIRST_USE_TUNING is off: it is "
            "launched with a split nobody measured here. The warm did not cover this shape, or its "
            "sweep failed.",
            name,
        )
    return True


__all__ = ["first_use_refused", "missing_tables", "shape_name"]
