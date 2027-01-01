# @scry.entry
# id: code.test-gate-own-track-context~2ce6bc1d
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:pre-wake-gate", "pre-wake-gate",
#        "topic:dispatch", "dispatch", "topic:tests", "tests", "gate",
#        "heartbeat-log", "report-titles", "liveness-wake", "pytest"]
# summary: >
#   Tests that the pre-wake gate's context (build_briefing_payload in
#   agent/lib/gate.py) describes the track it is asked about. Report
#   titles are the five newest .md files of
#   agent/runtime/tracks/<track>/reports/, not of agent/reports/.
#   Heartbeat lines are the track's last ten wake lines: never a
#   dispatcher skip line, and matched to the track by the second
#   tab-separated field or by a report path under
#   agent/runtime/tracks/<track>/reports/ in the fourth. They are read
#   from the path resolve_heartbeat_log returns, from the end of the
#   file in blocks up to a byte limit. A track with no reports folder
#   and no wake lines gets two empty lists. Also: gate report_titles
#   wrong folder, gate heartbeat_tail skip lines left out, wake line
#   slug report path match, liveness wake gate context, finding F5
#   dispatch design, spec.pre-wake-llm-gate FR2, architect aa87bfba,
#   amendment 79c26a2c.
# rationale: >
#   Before the change every track's gate saw the same five titles from a
#   folder wake reports left on 2026-12-12 and the skip lines of
#   whichever tracks were checked last, so the gate could not see work
#   recorded only in the asked track's own reports.
# applies: >
#   changing build_briefing_payload, changing what the pre-wake gate
#   reads, moving wake reports, changing the heartbeat log's path or
#   line format
# seeded_questions:
#   - "Which report titles does the pre-wake gate see?"
#   - "Does the gate read the asked track's own heartbeat lines?"
#   - "gate heartbeat_tail track filter test"
#   - "gate report_titles tracks reports folder"
# @scry.entry.end
"""The pre-wake gate's context is the asked track's own."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from agent.lib import gate as G
from agent.lib.scry_path import resolve_heartbeat_log

LEGACY_LOG = Path("agent") / "drivers" / "@local" / "scry" / "runtime" / "heartbeat.log"
NEW_LOG = Path(".scry") / "runtime" / "heartbeat.log"


def _track(root: Path, name: str) -> Path:
    d = root / "agent" / "runtime" / "tracks" / name
    (d / "inbox").mkdir(parents=True)
    (d / "followup").mkdir(parents=True)
    return d


def _report(folder: Path, name: str, heading: str, age: int) -> Path:
    """Write a report whose modification time is `age` seconds ago."""
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / name
    p.write_text(f"# {heading}\n\nbody\n")
    t = 1_797_500_000 - age
    os.utime(p, (t, t))
    return p


def _line(minute: int, track: str, status: str = "1") -> str:
    """A line whose second field is the track's name."""
    return f"2026-12-17T10-{minute:02d}-00Z\t{track}\t{status}\t-"


def _skip(minute: int, track: str) -> str:
    """The line the dispatcher writes each time it skips a track."""
    return _line(minute, track, "skip")


def _wake(minute: int, track: str, absolute: bool = False) -> str:
    """The line a wake writes: a slug, then the path of its report."""
    lead = "/mnt/ext/reflection/" if absolute else ""
    report = (
        f"{lead}agent/runtime/tracks/{track}/reports/"
        f"2026-12-17T10-{minute:02d}-00Z-wake-n1-work.md"
    )
    return f"2026-12-17T10-{minute:02d}-30Z\t{track}-n1-work-{minute}\t1\t{report}"


def _write_log(root: Path, rel: Path, lines: list[str]) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n")
    return p


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    _track(tmp_path, "alpha")
    _track(tmp_path, "beta")
    return tmp_path


# -- a. report titles ------------------------------------------------------

def test_report_titles_are_the_asked_tracks_own(root: Path) -> None:
    alpha = root / "agent" / "runtime" / "tracks" / "alpha" / "reports"
    beta = root / "agent" / "runtime" / "tracks" / "beta" / "reports"
    for i in range(7):
        _report(alpha, f"2026-12-17T0{i}-00-00Z-wake-alpha-{i}.md",
                f"alpha report {i}", age=1000 - i * 10)
    for i in range(3):
        _report(beta, f"2026-12-17T0{i}-00-00Z-wake-beta-{i}.md",
                f"beta report {i}", age=500 - i * 10)
    # Newer than every track report: the folder the gate read before.
    _report(root / "agent" / "reports", "2026-12-08-old-shared.md",
            "shared folder report", age=1)

    titles = G.build_briefing_payload("alpha", "fr5", root)["report_titles"]

    assert titles == [
        f"2026-12-17T0{i}-00-00Z-wake-alpha-{i}.md — alpha report {i}"
        for i in (6, 5, 4, 3, 2)
    ]
    assert not any("beta" in t or "shared" in t for t in titles)


def test_report_titles_skip_subfolders_and_other_files(root: Path) -> None:
    alpha = root / "agent" / "runtime" / "tracks" / "alpha" / "reports"
    _report(alpha, "a.md", "kept", age=50)
    _report(alpha / "evidence", "nested.md", "nested", age=1)
    (alpha / "shot.png").write_bytes(b"x")

    titles = G.build_briefing_payload("alpha", "fr5", root)["report_titles"]

    assert titles == ["a.md — kept"]


# -- b. heartbeat lines ----------------------------------------------------

def test_heartbeat_lines_are_the_asked_tracks_wake_lines(root: Path) -> None:
    """Skip lines are left out; a wake line is matched by its report path."""
    lines: list[str] = []
    for m in range(14):
        lines.append(_skip(m, "alpha"))
        lines.append(_skip(m, "beta"))
        lines.append(_wake(m, "alpha"))
        lines.append(_wake(m, "beta"))
    absolute = _wake(14, "alpha", absolute=True)
    by_name = _line(15, "alpha", "1")
    lines += [absolute, _skip(16, "alpha"), by_name]
    # The newest lines are skip lines, as they are on a liveness fire.
    for m in range(17, 30):
        lines.append(_skip(m, "alpha"))
        lines.append(_skip(m, "beta"))
    _write_log(root, LEGACY_LOG, lines)
    # A legacy root: the dispatcher writes here when .scry/ has no DB
    # and the legacy folder does.
    db = root / LEGACY_LOG.parent.parent / "data" / "project.db"
    db.parent.mkdir(parents=True)
    db.touch()

    tail = G.build_briefing_payload("alpha", "fr5", root)["heartbeat_tail"]

    assert tail == [_wake(m, "alpha") for m in range(6, 14)] + [absolute, by_name]
    assert all(t.split("\t")[2] != "skip" for t in tail)


def test_track_whose_name_begins_another_gets_none_of_its_lines(
    root: Path,
) -> None:
    theirs = [
        _wake(1, "crimes-verifier"),
        _line(2, "crimes-verifier"),
        _wake(3, "crimes-verifier", absolute=True),
    ]
    _write_log(root, NEW_LOG, theirs + [_skip(4, "crimes")])

    assert G._heartbeat_tail(root, "crimes") == []
    assert G._heartbeat_tail(root, "crimes-verifier") == theirs


def test_heartbeat_short_lines(root: Path) -> None:
    """Fewer than four fields: matched by the second field only.
    Fewer than three: not used."""
    two = "2026-12-17T10-01-00Z\talpha"
    three = "2026-12-17T10-02-00Z\talpha\t1"
    three_slug = "2026-12-17T10-03-00Z\talpha-n1-work\t1"
    _write_log(root, NEW_LOG, [two, three, three_slug, "", "no tabs at all"])

    assert G._heartbeat_tail(root, "alpha") == [three]


def test_heartbeat_fewer_lines_than_asked(root: Path) -> None:
    _write_log(root, NEW_LOG, [_line(1, "beta"), _line(2, "alpha"), _line(3, "beta")])

    assert G._heartbeat_tail(root, "alpha") == [_line(2, "alpha")]


def test_heartbeat_lines_found_across_blocks(root: Path, monkeypatch) -> None:
    """Lines cut by a block edge are read whole, in log order."""
    monkeypatch.setattr(G, "_HEARTBEAT_BLOCK_BYTES", 64)
    lines: list[str] = []
    for m in range(30):
        lines.append(_line(m, "alpha"))
        lines.append(_line(m, "beta"))
    _write_log(root, NEW_LOG, lines)

    assert G._heartbeat_tail(root, "alpha") == [
        _line(m, "alpha") for m in range(20, 30)
    ]
    assert G._heartbeat_tail(root, "beta", n=3) == [
        _line(m, "beta") for m in range(27, 30)
    ]


def test_heartbeat_read_stops_at_the_byte_limit(root: Path, monkeypatch) -> None:
    old = [_line(m, "alpha") for m in range(5)]
    newer = [_line(m, "beta") for m in range(5, 45)]
    _write_log(root, NEW_LOG, old + newer)
    monkeypatch.setattr(G, "_HEARTBEAT_BLOCK_BYTES", 128)
    monkeypatch.setattr(G, "HEARTBEAT_SCAN_LIMIT_BYTES", 512)

    assert G._heartbeat_tail(root, "alpha") == []
    assert len(G._heartbeat_tail(root, "beta")) == 10


# -- c. nothing to show ----------------------------------------------------

def test_track_with_no_reports_folder_and_no_lines(root: Path) -> None:
    _write_log(root, NEW_LOG, [_line(1, "beta")])

    p = G.build_briefing_payload("alpha", "fr5", root)

    assert p["report_titles"] == []
    assert p["heartbeat_tail"] == []


def test_track_with_only_skip_lines_gets_no_heartbeat_lines(root: Path) -> None:
    _write_log(
        root, NEW_LOG,
        [_skip(m, "alpha") for m in range(20)] + [_wake(20, "beta")],
    )

    assert G.build_briefing_payload("alpha", "fr5", root)["heartbeat_tail"] == []


def test_no_heartbeat_log_at_all(root: Path) -> None:
    p = G.build_briefing_payload("alpha", "fr5", root)

    assert p["report_titles"] == []
    assert p["heartbeat_tail"] == []


# -- d. the log path -------------------------------------------------------

def test_heartbeat_path_is_the_one_the_dispatcher_resolves(root: Path) -> None:
    """A root that has only .scry/runtime/heartbeat.log."""
    log = _write_log(root, NEW_LOG, [_line(1, "alpha"), _line(2, "beta")])
    assert not (root / LEGACY_LOG).exists()
    assert resolve_heartbeat_log(root) == log

    tail = G.build_briefing_payload("alpha", "fr5", root)["heartbeat_tail"]

    assert tail == [_line(1, "alpha")]


# -- the payload's shape is as before --------------------------------------

def test_payload_keys_unchanged(root: Path) -> None:
    alpha = root / "agent" / "runtime" / "tracks" / "alpha"
    _report(alpha / "reports", "a.md", "kept", age=5)
    _write_log(root, NEW_LOG, [_line(m, "alpha") for m in range(10)])

    p = G.build_briefing_payload("alpha", "fr5", root)

    assert list(p.keys()) == [
        "track", "dispatch_reason", "status_yaml", "inbox",
        "followup_active", "followup_blocked", "heartbeat_tail",
        "report_titles",
    ]
    assert len(json.dumps(p, ensure_ascii=False)) <= G.PROMPT_CONTEXT_CAP_CHARS


def test_cap_drops_report_titles_before_heartbeat_lines(
    root: Path, monkeypatch
) -> None:
    """The truncation order is as before: the oldest title goes first."""
    alpha = root / "agent" / "runtime" / "tracks" / "alpha"
    for i in range(3):
        _report(alpha / "reports", f"r{i}.md", f"report {i}", age=100 - i)
    _write_log(root, NEW_LOG, [_line(m, "alpha") for m in range(10)])
    full = G.build_briefing_payload("alpha", "fr5", root)
    size = len(json.dumps(full, ensure_ascii=False))
    monkeypatch.setattr(G, "PROMPT_CONTEXT_CAP_CHARS", size - 1)

    p = G.build_briefing_payload("alpha", "fr5", root)

    assert p["report_titles"] == full["report_titles"][:-1]
    assert p["heartbeat_tail"] == full["heartbeat_tail"]
    assert len(p["heartbeat_tail"]) == 10
