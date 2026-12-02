# SPDX-License-Identifier: Apache-2.0
"Keep dispatcher flag snapshots synchronized with test environment changes."

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _dispatcher_snapshot_follows_the_env(monkeypatch):
    """Re-snapshot after each ``setenv`` / ``delenv`` and after the restore."""
    try:
        from tkv.kernels.cuda.prefill import turbo_prefill_dispatch as dispatch

        refresh = dispatch.refresh_env_cache
    except ImportError:
        # The CPU lane has no CuTeDSL and therefore no dispatcher; the int8
        # launch snapshot is still there.
        try:
            from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
        except ImportError:
            yield
            return
        refresh = ti8.refresh_env_cache
    for name in ("setenv", "delenv", "undo"):
        real = getattr(monkeypatch, name)

        def wrapped(*args, _real=real, **kwargs):
            _real(*args, **kwargs)
            try:
                refresh()
            except ValueError:
                # An unparseable value is the test's own subject, refused by
                # the boot read the test makes. Until then no launch may read
                # the value the env held before it.
                from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8

                ti8._LAUNCH_FLAGS = None

        setattr(monkeypatch, name, wrapped)
    yield
