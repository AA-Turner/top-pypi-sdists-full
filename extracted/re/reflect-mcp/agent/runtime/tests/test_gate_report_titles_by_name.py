# @scry.entry
# id: code.test-gate-report-titles-by-name-date~b9738fe2
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:pre-wake-gate", "pre-wake-gate",
#        "topic:gate", "gate", "topic:tests", "tests", "report-titles",
#        "file-name-date", "modification-time", "mtime", "pytest"]
# summary: >
#   Tests that the pre-wake gate's payload key report_titles
#   (_report_titles in agent/lib/gate.py) holds a track's five latest
#   reports by the date at the start of the file name, not by
#   modification time. A file whose name begins with YYYY-MM-DD is
#   dated and is ordered by name as a plain string, latest first; a
#   file with no date in its name comes after every dated file, by
#   modification time, newest first. Covers six dated reports with
#   modification times in the reverse of the name order, an undated
#   file with the newest modification time, three dated and three
#   undated files, and the three name forms (date only, timestamp
#   without seconds, full timestamp). Also: gate report titles order,
#   reports copied in one second, st_mtime after a checkout, undated
#   report last, spec.pre-wake-llm-gate FR2.
# rationale: >
#   Until this release the gate took the five files with the newest
#   modification time. Reports copied into the per-track folders on
#   2026-12-12 and 13 all carry the time of the copy, so for 54 of 144
#   tracks the gate was shown five reports that were not the latest
#   (architect request a3b93607, 2026-12-17).
# applies: >
#   changing _report_titles, changing what the pre-wake gate is shown,
#   moving or copying a track's reports folder, reading why the gate's
#   report titles ignore modification time
# seeded_questions:
#   - "How does the pre-wake gate pick a track's five report titles?"
#   - "Why does the gate order reports by file name and not by mtime?"
#   - "gate report_titles order test"
#   - "undated report file in the gate payload"
# @scry.entry.end
"""The gate's report titles are the five latest by the date in the name."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from agent.lib import gate as G


def _reports(root: Path, track: str) -> Path:
    d = root / "agent" / "runtime" / "tracks" / track
    (d / "inbox").mkdir(parents=True, exist_ok=True)
    (d / "followup").mkdir(parents=True, exist_ok=True)
    (d / "reports").mkdir(parents=True, exist_ok=True)
    return d / "reports"


def _report(folder: Path, name: str, heading: str, age: int) -> Path:
    """Write a report whose modification time is `age` seconds ago."""
    p = folder / name
    p.write_text(f"# {heading}\n\nbody\n")
    t = 1_797_500_000 - age
    os.utime(p, (t, t))
    return p


def _titles(root: Path, track: str = "alpha") -> list[str]:
    return G.build_briefing_payload(track, "fr5", root)["report_titles"]


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    _reports(tmp_path, "alpha")
    return tmp_path


# -- a. the name carries the order, the modification time does not ----------

def test_dated_reports_go_by_name_when_mtimes_run_the_other_way(
    root: Path,
) -> None:
    folder = _reports(root, "alpha")
    # Day 1 has the newest modification time, day 6 the oldest.
    for day in range(1, 7):
        _report(folder, f"2026-11-0{day}T10-00-00Z-wake-alpha.md",
                f"day {day}", age=day * 100)

    assert _titles(root) == [
        f"2026-11-0{day}T10-00-00Z-wake-alpha.md — day {day}"
        for day in (6, 5, 4, 3, 2)
    ]


# -- b. undated files come after every dated file ----------------------------

def test_undated_file_with_newest_mtime_is_not_among_the_five(
    root: Path,
) -> None:
    folder = _reports(root, "alpha")
    for day in range(1, 7):
        _report(folder, f"2026-11-0{day}T10-00-00Z-wake-alpha.md",
                f"day {day}", age=1000 + day)
    _report(folder, "lesson.no-completion-receipt~395ead72.md",
            "undated", age=1)

    titles = _titles(root)

    assert len(titles) == 5
    assert not any("lesson." in t or "undated" in t for t in titles)
    assert titles[0].startswith("2026-11-06T10-00-00Z-")
    assert titles[-1].startswith("2026-11-02T10-00-00Z-")


def test_three_dated_then_the_two_newest_undated(root: Path) -> None:
    folder = _reports(root, "alpha")
    # The dated files are the oldest by modification time.
    for day in range(1, 4):
        _report(folder, f"2026-11-0{day}T10-00-00Z-wake-alpha.md",
                f"day {day}", age=5000 - day)
    _report(folder, "notes-b.md", "undated middle", age=20)
    _report(folder, "notes-a.md", "undated oldest", age=30)
    _report(folder, "notes-c.md", "undated newest", age=10)

    assert _titles(root) == [
        "2026-11-03T10-00-00Z-wake-alpha.md — day 3",
        "2026-11-02T10-00-00Z-wake-alpha.md — day 2",
        "2026-11-01T10-00-00Z-wake-alpha.md — day 1",
        "notes-c.md — undated newest",
        "notes-b.md — undated middle",
    ]


# -- c. the three forms a dated name takes -----------------------------------

def test_date_only_and_no_seconds_names_sort_with_full_names(
    root: Path,
) -> None:
    folder = _reports(root, "alpha")
    # Modification times run against the name order here too.
    _report(folder, "2026-05-06-wake-x.md", "date only", age=1)
    _report(folder, "2026-05-06T10-00Z-y.md", "no seconds", age=2)
    _report(folder, "2026-05-07T09-30-15Z-wake-z.md", "full, later day",
            age=3)

    assert _titles(root) == [
        "2026-05-07T09-30-15Z-wake-z.md — full, later day",
        "2026-05-06T10-00Z-y.md — no seconds",
        "2026-05-06-wake-x.md — date only",
    ]


def test_a_name_that_only_holds_a_date_later_on_is_undated(
    root: Path,
) -> None:
    """The date has to be at the start of the name."""
    folder = _reports(root, "alpha")
    _report(folder, "2026-11-01T10-00-00Z-wake-alpha.md", "dated", age=900)
    _report(folder, "wake-2026-12-01-alpha.md", "date not at the start",
            age=1)

    assert _titles(root) == [
        "2026-11-01T10-00-00Z-wake-alpha.md — dated",
        "wake-2026-12-01-alpha.md — date not at the start",
    ]
