# @scry.entry
# id: code.test-probe-once-no-full-scan~6e89a569
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:scry-recovery"
#   - "scry-recovery"
#   - "topic:startup-latency"
#   - "startup-latency"
#   - "topic:integrity-check"
#   - "integrity-check"
#   - "scope:runtime"
#   - "runtime"
#   - "pytest"
# summary: >
#   Regression guard: _probe_once must NOT run PRAGMA integrity_check
#   (full DB scan). The check was removed in 2026-12-13 because it took
#   ~6 minutes under concurrent I/O load on a 348 MB DB, blocking every
#   wake startup. CT-PROBE-ONCE-1 verifies PRAGMA integrity_check is
#   absent from the _probe_once source. CT-PROBE-ONCE-2 verifies
#   _probe_once returns "ok" for a fresh minimal SQLite DB via a simple
#   structural check. Also: probe latency, startup delay, integrity_check
#   removed, PRAGMA scan, zen-warrior-delay regression.
# rationale: >
#   Without this guard, re-adding PRAGMA integrity_check to _probe_once
#   would silently re-introduce the 6-minute wake-startup delay under
#   concurrent I/O load on large scry DBs.
# applies: >
#   changing _probe_once, reviewing scry startup health check, debugging
#   slow wake startup
# seeded_questions:
#   - "Why is wake startup slow? scry probe integrity_check"
#   - "CT-PROBE-ONCE-1 CT-PROBE-ONCE-2"
#   - "_probe_once full scan regression test"
#   - "zen-warrior-delay 6 minute startup"
# @scry.entry.end
"""Regression guard: _probe_once must not run full PRAGMA integrity_check.

CT-PROBE-ONCE-1 — source guard: the literal "PRAGMA integrity_check"
  string is absent from _probe_once's source code.

CT-PROBE-ONCE-2 — functional: _probe_once returns "ok" for a minimal
  valid SQLite DB that contains the sqlite_master table (always present).
"""
from __future__ import annotations

import inspect
import sqlite3
import textwrap
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# CT-PROBE-ONCE-1  —  source guard
# ---------------------------------------------------------------------------


def test_probe_once_no_full_integrity_check() -> None:
    """CT-PROBE-ONCE-1: _probe_once source must not contain
    'PRAGMA integrity_check' (the full-DB scan that caused ~6 min
    wake-startup delays under concurrent I/O load)."""
    from agent.lib.scry_recovery import _probe_once

    source = inspect.getsource(_probe_once)
    # Strip comments — the constant prose in the docstring/comments is
    # fine; only an un-commented PRAGMA call is the regression signal.
    # Simple heuristic: reject any non-comment line containing the phrase.
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if "PRAGMA integrity_check" in stripped:
            pytest.fail(
                "_probe_once contains 'PRAGMA integrity_check' on a "
                f"non-comment line: {stripped!r}\n\n"
                "This runs a full DB scan on every wake startup, causing "
                "minutes-long startup delays on large DBs under I/O load."
                " See zen-warrior-delay incident 2026-12-13."
            )


# ---------------------------------------------------------------------------
# CT-PROBE-ONCE-2  —  functional: healthy minimal DB → "ok"
# ---------------------------------------------------------------------------


def test_probe_once_ok_for_minimal_db(tmp_path: Path) -> None:
    """CT-PROBE-ONCE-2: _probe_once must return 'ok' for a minimal valid
    SQLite DB (sqlite_master only; no scry tables — fresh DB)."""
    from agent.lib.scry_recovery import _probe_once

    db = tmp_path / "project.db"
    # Create a minimal valid SQLite DB; sqlite_master is always present.
    conn = sqlite3.connect(str(db))
    conn.execute("CREATE TABLE dummy (id INTEGER PRIMARY KEY)")
    conn.commit()
    conn.close()

    result = _probe_once(db)
    assert result == "ok", (
        f"_probe_once returned {result!r} for a minimal valid DB; "
        "expected 'ok'."
    )
