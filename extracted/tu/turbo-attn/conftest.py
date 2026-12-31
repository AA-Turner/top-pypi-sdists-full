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


def pytest_terminal_summary(terminalreporter):
    """Each file's seconds in a GPU lane's process, which runs several: gpu_unit_durations.py reads them from the log."""
    if not os.environ.get("TURBO_CI_INFLIGHT_FILE"):
        return
    seconds = {}
    for reports in terminalreporter.stats.values():
        for r in reports:
            if hasattr(r, "duration") and hasattr(r, "nodeid"):
                path = r.nodeid.split("::")[0]
                seconds[path] = seconds.get(path, 0.0) + r.duration
    for path, s in seconds.items():
        terminalreporter.write_line(f"file took {s:.0f}s: {path}")


def _hygiene():
    import importlib.util
    import sys

    if "_tkv_hygiene_set" in sys.modules:
        return sys.modules["_tkv_hygiene_set"]

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", "ci", "hygiene.py")
    spec = importlib.util.spec_from_file_location("_tkv_hygiene_set", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def pytest_collection_modifyitems(config, items):
    # ci/test-tiers/hygiene.txt: hygiene tests warn (XFAIL), never fail a gate (scripts/ci/hygiene.py).
    _hygiene().mark(items)
