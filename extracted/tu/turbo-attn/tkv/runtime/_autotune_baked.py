# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The image's baked autotune split tables, read after the writable tune dir."""

from __future__ import annotations

from pathlib import Path

from tkv.config import tkv_flags


def _baked_tune_dir() -> Path | None:
    "Return the baked tune directory, if configured."
    root = tkv_flags().baked_kernel_dir
    if not root:
        return None
    return Path(root) / "splits-tune"


def _exists(path: Path) -> bool:
    "Return whether the path exists; treat OSError as a miss."
    try:
        return path.exists()
    except OSError:
        return False


def _readable_table_path(path: Path) -> Path | None:
    """``path`` if it exists, else its counterpart in the baked tune dir."""
    if _exists(path):
        return path
    baked = _baked_tune_dir()
    if baked is not None:
        candidate = baked / path.name
        if _exists(candidate):
            return candidate
    return None


def _is_writable_table(path: Path) -> bool:
    "Return whether the path is in the writable tune directory."
    from tkv.runtime import _autotune_cache

    return path.parent == _autotune_cache._AUTOTUNE_DISK_DIR
