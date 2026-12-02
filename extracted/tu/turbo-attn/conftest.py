# SPDX-License-Identifier: Apache-2.0
"""Configure a writable Triton cache for pytest."""

from __future__ import annotations

import os
import tempfile


def _nearest_existing(path: str) -> str:
    while not os.path.exists(path):
        parent = os.path.dirname(path)
        if parent == path:
            break
        path = parent
    return path


def _can_create(path: str) -> bool:
    """Check whether the nearest existing directory is writable and searchable."""
    existing = _nearest_existing(path)
    return os.path.isdir(existing) and os.access(existing, os.W_OK | os.X_OK)


def _triton_cache_dir() -> str:
    explicit = os.environ.get("TRITON_CACHE_DIR", "").strip()
    if explicit:
        return explicit
    home = os.environ.get("TRITON_HOME", "").strip() or os.path.expanduser("~")
    return os.path.join(home, ".triton", "cache")


def _ensure_writable_triton_cache() -> None:
    if _can_create(_triton_cache_dir()):
        return
    fallback = os.path.join(tempfile.gettempdir(), f"triton-cache-{os.getuid()}")
    os.makedirs(fallback, exist_ok=True)
    os.environ["TRITON_CACHE_DIR"] = fallback


_ensure_writable_triton_cache()


def pytest_report_header(config):
    return f"triton cache: {_triton_cache_dir()}"
