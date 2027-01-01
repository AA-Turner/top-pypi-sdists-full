# @scry.entry
# id: code.test-cadence-floor-track-scoping~7a4dfb18
# kind: code
# status: active
# weight: 0.95
# tags:
#   - "topic:cadence-floor"
#   - "cadence-floor"
#   - "topic:wake-scheduling"
#   - "wake-scheduling"
#   - "topic:regression-test"
#   - "regression-test"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   Regression test for v0.5.4 cadence-floor track-scoping fix.
#   Pins the contract that _count_unread_inbox and
#   _count_open_threads_in_latest_report operate ONLY against the
#   current track's artifacts — not global / main-track / arbitrary
#   latest-report — and that _apply_cadence_floor moves a timed sleep
#   to now for unread mail only: scry draft rows no longer count and
#   the floor does not open scry (architect 633bcd1f, 2026-12-18;
#   _count_draft_markers removed). Closes crimes-worker followup
#   2026-05-21T11-44-49Z (sleep-tool fix v0.4.99 was correct but
#   cadence-floor re-clamped to immediate via cross-track signal).
#   Also: cadence floor track scoping, _count_unread_inbox per-track,
#   draft rows ignored, timed sleep kept, next-wake-by clamped, _count_open_threads per-track,
#   v0.5.4 regression, doom-loop fix, REFLECT_TRACK isolation.
# rationale: >
#   Without this regression, the next refactor of the counter
#   functions can silently re-globalize and re-introduce the
#   minute-cadence noop-wake doom loop. The fix is a path-glob filter
#   that's easy to lose; the test pins it.
# applies: >
#   modifying cadence-floor counter functions, refactoring wake.py
#   _count_* helpers, debugging cross-track wake schedule misfires,
#   reviewing PRs touching wake scheduling
# seeded_questions:
#   - "Why was the cadence floor re-clamping to immediate after v0.4.99?"
#   - "How does _count_unread_inbox isolate per-track?"
#   - "Do scry draft markers move a timed sleep to now?"
#   - "Cadence floor regression test"
#   - "v0.5.4 cadence floor fix"
# @scry.entry.end

"""Regression tests for v0.5.4 cadence-floor track-scoping fix.

The fix pinned three counter functions to the current track. The draft
counter (_count_draft_markers) was removed on 2026-12-18 (architect
request 633bcd1f): scry draft rows no longer move a timed sleep, and the
tests below pin that. The two counters still in use:
  - _count_unread_inbox   → TRACK_DIR/inbox/ only
  - _count_open_threads_in_latest_report → reports matching REFLECT_TRACK

Pre-fix, these read globally:
  - inbox: tracks/main/inbox/ + agent/inbox/
  - drafts: every scry doc with status='draft'
  - threads: lex-greatest report regardless of track

That broke the doom-loop guarantee for non-main tracks. This test
suite pins the per-track scoping so any re-globalization fails CI.
"""

from __future__ import annotations

import importlib
import os
import sqlite3
import sys
from pathlib import Path

import pytest


@pytest.fixture
def isolated_runtime(tmp_path, monkeypatch):
    """Build an isolated PROJECT_ROOT layout with two tracks and a fake scry DB."""
    project = tmp_path / "project"
    (project / "agent" / "runtime" / "tracks" / "main" / "inbox").mkdir(parents=True)
    (project / "agent" / "runtime" / "tracks" / "main" / "reports").mkdir(parents=True)
    (project / "agent" / "runtime" / "tracks" / "alpha" / "inbox").mkdir(parents=True)
    (project / "agent" / "runtime" / "tracks" / "alpha" / "reports").mkdir(parents=True)
    (project / "agent" / "runtime" / "tracks" / "beta" / "inbox").mkdir(parents=True)
    (project / "agent" / "runtime" / "tracks" / "beta" / "reports").mkdir(parents=True)
    (project / "agent" / "inbox").mkdir(parents=True)
    (project / "agent" / "reports").mkdir(parents=True)
    scry_dir = project / ".scry" / "data"
    scry_dir.mkdir(parents=True)
    db_path = scry_dir / "project.db"

    # Build minimal scry__doc table compatible with the counter's query.
    con = sqlite3.connect(str(db_path))
    con.execute(
        "CREATE TABLE scry__doc ("
        "  id TEXT PRIMARY KEY,"
        "  status TEXT,"
        "  current_path TEXT"
        ")"
    )
    con.commit()
    con.close()

    monkeypatch.setenv("REFLECT_TRACK", "alpha")
    # Force wake module reload so PROJECT_ROOT / REFLECT_TRACK pick up env.
    monkeypatch.chdir(project)
    sys.modules.pop("agent.runtime.wake", None)
    import agent.runtime.wake as wake
    importlib.reload(wake)
    # Override PROJECT_ROOT / TRACK_DIR to point at the temp tree explicitly.
    wake.PROJECT_ROOT = project
    wake.TRACK_DIR = project / "agent" / "runtime" / "tracks" / "alpha"
    # INSTANCE_DIR is computed from TRACK_DIR at module load time; patch it
    # here too so _count_unread_inbox() reads from the temp tree.
    # With REFLECT_INSTANCE==0 (default), INSTANCE_DIR == TRACK_DIR.
    wake.INSTANCE_DIR = wake.TRACK_DIR
    wake.REFLECT_TRACK = "alpha"
    wake.NEXT_WAKE_BY = wake.TRACK_DIR / "next-wake-by.timestamp"
    return wake, project, db_path


# ---------------------------------------------------------------------------
# _count_unread_inbox
# ---------------------------------------------------------------------------

def test_count_unread_inbox_returns_zero_when_track_inbox_empty(isolated_runtime):
    wake, project, _ = isolated_runtime
    # Drop files in OTHER tracks' inboxes — must not count.
    (project / "agent" / "runtime" / "tracks" / "main" / "inbox" / "x.md").write_text("x")
    (project / "agent" / "runtime" / "tracks" / "beta" / "inbox" / "y.md").write_text("y")
    (project / "agent" / "inbox" / "z.md").write_text("z")
    assert wake._count_unread_inbox() == 0


def test_count_unread_inbox_counts_only_current_track(isolated_runtime):
    wake, project, _ = isolated_runtime
    (project / "agent" / "runtime" / "tracks" / "alpha" / "inbox" / "a.md").write_text("a")
    (project / "agent" / "runtime" / "tracks" / "alpha" / "inbox" / "b.md").write_text("b")
    # Pollution from main inbox — must be ignored.
    (project / "agent" / "runtime" / "tracks" / "main" / "inbox" / "x.md").write_text("x")
    (project / "agent" / "inbox" / "z.md").write_text("z")
    assert wake._count_unread_inbox() == 2


def test_count_unread_inbox_ignores_non_md_and_subdirs(isolated_runtime):
    wake, project, _ = isolated_runtime
    track_inbox = project / "agent" / "runtime" / "tracks" / "alpha" / "inbox"
    (track_inbox / "a.md").write_text("a")
    (track_inbox / "b.txt").write_text("not-md")
    (track_inbox / ".consumed").mkdir()
    (track_inbox / ".consumed" / "old.md").write_text("old")
    assert wake._count_unread_inbox() == 1


# ---------------------------------------------------------------------------
# _apply_cadence_floor: scry draft rows do not move a timed sleep
# (architect request 633bcd1f, 2026-12-18)
# ---------------------------------------------------------------------------

def _seed_doc(db_path: Path, doc_id: str, status: str, current_path: str) -> None:
    con = sqlite3.connect(str(db_path))
    con.execute(
        "INSERT INTO scry__doc(id, status, current_path) VALUES(?, ?, ?)",
        (doc_id, status, current_path),
    )
    con.commit()
    con.close()


def test_cadence_floor_keeps_timed_sleep_with_own_draft_rows(isolated_runtime):
    """A draft row under the track's own folder does not move a timed sleep.

    Before the fix, three stale ~PENDING rows under tracks/architect/
    moved architect's +2400 s and +1800 s sleeps to now (tick log line
    "next-wake-by clamped: +1800s -> immediate ... (drafts=3, unread=0)").
    """
    import time as _time
    wake, _, db_path = isolated_runtime
    _seed_doc(db_path, "code.alpha-thing~PENDING", "draft",
              "agent/runtime/tracks/alpha/evidence/thing.py")
    _seed_doc(db_path, "design.alpha-notes~aaaa1111", "draft",
              "agent/runtime/tracks/alpha/notes.md")
    chosen = int(_time.time()) + 1800
    wake.NEXT_WAKE_BY.write_text(f"{chosen}\n")
    wake._apply_cadence_floor()
    assert int(wake.NEXT_WAKE_BY.read_text().strip()) == chosen


def test_cadence_floor_does_not_open_scry_db(isolated_runtime, monkeypatch):
    """The end of a wake no longer opens scry's database for a count."""
    import time as _time
    wake, _, _ = isolated_runtime
    calls = []
    monkeypatch.setattr(wake, "resolve_project_db",
                        lambda root: calls.append(root) or (_ for _ in ()).throw(
                            AssertionError("cadence floor opened scry")))
    wake.NEXT_WAKE_BY.write_text(f"{int(_time.time()) + 600}\n")
    wake._apply_cadence_floor()
    assert calls == []


def test_cadence_floor_moves_timed_sleep_to_now_on_unread_mail(isolated_runtime):
    import time as _time
    wake, project, _ = isolated_runtime
    (project / "agent" / "runtime" / "tracks" / "alpha" / "inbox" / "a.md").write_text("a")
    before = int(_time.time())
    wake.NEXT_WAKE_BY.write_text(f"{before + 1800}\n")
    wake._apply_cadence_floor()
    assert int(wake.NEXT_WAKE_BY.read_text().strip()) <= int(_time.time())


def test_cadence_floor_respects_pause(isolated_runtime):
    """No next-wake-by file (sleep 0) stays absent, even with unread mail."""
    wake, project, _ = isolated_runtime
    (project / "agent" / "runtime" / "tracks" / "alpha" / "inbox" / "a.md").write_text("a")
    if wake.NEXT_WAKE_BY.exists():
        wake.NEXT_WAKE_BY.unlink()
    wake._apply_cadence_floor()
    assert not wake.NEXT_WAKE_BY.exists()


# ---------------------------------------------------------------------------
# _count_open_threads_in_latest_report
# ---------------------------------------------------------------------------

REPORT_WITH_OPEN_THREADS = """# Wake report

## What's still open

- thread one
- thread two
- thread three

## Other section

- not counted
"""

REPORT_EMPTY_OPEN_SECTION = """# Wake report

## What's still open

(none)
"""


def test_count_open_threads_ignores_other_tracks(isolated_runtime):
    wake, project, _ = isolated_runtime
    # beta has a later report with open threads — must not count for alpha.
    (project / "agent" / "runtime" / "tracks" / "beta" / "reports" /
     "2026-05-21T12-00-00Z-wake-beta-x.md").write_text(REPORT_WITH_OPEN_THREADS)
    assert wake._count_open_threads_in_latest_report() == 0


def test_count_open_threads_counts_own_track_latest(isolated_runtime):
    wake, project, _ = isolated_runtime
    alpha_reports = project / "agent" / "runtime" / "tracks" / "alpha" / "reports"
    # Older alpha report (must not be picked once a newer one exists)
    (alpha_reports /
     "2026-05-21T10-00-00Z-wake-alpha-old.md").write_text(REPORT_EMPTY_OPEN_SECTION)
    # Newer alpha report — what gets read.
    (alpha_reports /
     "2026-05-21T12-00-00Z-wake-alpha-new.md").write_text(REPORT_WITH_OPEN_THREADS)
    # Later still — for a different track, must NOT be counted (beta's reports dir).
    (project / "agent" / "runtime" / "tracks" / "beta" / "reports" /
     "2026-05-21T13-00-00Z-wake-beta-newer.md").write_text(REPORT_WITH_OPEN_THREADS)
    assert wake._count_open_threads_in_latest_report() == 3


def test_count_open_threads_returns_zero_when_no_track_reports(isolated_runtime):
    wake, project, _ = isolated_runtime
    # Only beta and main have reports; alpha has none — must return 0.
    (project / "agent" / "runtime" / "tracks" / "beta" / "reports" /
     "2026-05-21T12-00-00Z-wake-beta-x.md").write_text(REPORT_WITH_OPEN_THREADS)
    (project / "agent" / "runtime" / "tracks" / "main" / "reports" /
     "2026-05-21T13-00-00Z-wake-main-y.md").write_text(REPORT_WITH_OPEN_THREADS)
    assert wake._count_open_threads_in_latest_report() == 0
