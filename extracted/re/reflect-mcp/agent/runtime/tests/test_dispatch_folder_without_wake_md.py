# @scry.entry
# id: code.test-dispatch-folder-without-wake-md~68e62f46
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:track-discovery"
#   - "track-discovery"
#   - "topic:wake-md"
#   - "wake-md"
#   - "topic:linked-projects"
#   - "linked-projects"
#   - "scope:substrate"
#   - "substrate"
#   - "pytest"
# summary: >
#   Tests that dispatch._fire_tracks treats a folder as a track only
#   when the folder holds a wake.md file. A folder with unread mail and
#   no wake.md gets no mail routing, no planning check, no check
#   process, no tick log, no skip count and no heartbeat line; the same
#   folder with a wake.md gets its check process; a paused folder with
#   newer mail and no wake.md gets no paused-track alert; a linked
#   project's leftover folder that has the name of an orchestrator
#   track does not give that track a second check in the same tick; a
#   folder named wake.md inside the folder does not count as the file.
#   Also: leftover track folder, folder is not a track, test-track,
#   dispatch-skip-count.txt, double liveness wake, spellscape-worker
#   checked twice per tick, each_linked_project_root, finding F6.
# rationale: >
#   Before this rule the dispatcher checked 13 folders every tick that
#   were not tracks (12 leftover folders in linked projects and
#   reflection's test-track). A symlinked project's leftover folder
#   made the orchestrator's track of the same name be checked twice a
#   tick, so its liveness wake came every 720 ticks instead of 1,440.
# applies: >
#   changing track discovery in dispatch._fire_tracks, asking why a
#   folder under agent/runtime/tracks is not woken, debugging a track
#   checked twice in one tick, adding a tracks directory to a linked
#   project
# seeded_questions:
#   - "Why does the dispatcher not wake a folder under tracks/?"
#   - "Does a track folder need a wake.md to be dispatched?"
#   - "dispatcher skips folder without wake.md test"
#   - "track checked twice per tick linked project leftover folder"
# @scry.entry.end
"""A folder is a track only when it holds a wake.md.

`_fire_tracks` is called once per tracks directory: the orchestrator's,
then each linked project's.  It used to treat every folder as a track.
These tests pin the rule that a folder with no `wake.md` file directly
inside it is passed over for the whole pass.

The skip count (`dispatch-skip-count.txt`) and the heartbeat skip line
are written by the check process (`agent.lib.tick`), which
`_fire_tracks` starts.  The tests replace `subprocess.Popen`, so they
assert that no check process was started and, as a second line, that
neither file exists.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

import agent.runtime.dispatch as dispatch

NOW = int(time.time())
FLAG_AT = NOW - 1000     # when the folder was paused
AFTER_FLAG = NOW - 500


def _tracks_base(root: Path) -> Path:
    base = root / "agent" / "runtime" / "tracks"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _folder(root: Path, name: str, *, wake_md: bool, mail: int = 1) -> Path:
    """A folder under the root's tracks directory with ``mail`` unread
    inbox messages, with or without a wake.md."""
    td = _tracks_base(root) / name
    (td / "inbox").mkdir(parents=True, exist_ok=True)
    if wake_md:
        (td / "wake.md").write_text("# track\n", encoding="utf-8")
    for i in range(mail):
        (td / "inbox" / f"msg-{i}.md").write_text("x\n", encoding="utf-8")
    return td


def _started_names(calls: list[list]) -> list[str]:
    """The track name of every check process that was started."""
    names = []
    for cmd in calls:
        names.append(cmd[cmd.index("fire-if-signal") + 1])
    return names


@pytest.fixture
def seen(monkeypatch, tmp_path):
    """Record what one pass does: the check processes it starts, the
    folders it routes mail for and the folders it checks for planning.
    Tick logs go to a temporary folder, never /tmp."""
    class _Seen:
        started: list[list] = []
        routed: list[str] = []
        planned: list[str] = []
        logs: Path = tmp_path / "tick-logs"

    s = _Seen()
    s.started, s.routed, s.planned = [], [], []
    s.logs.mkdir()

    class _CapturePopen:
        def __init__(self, cmd, **_kw):
            s.started.append(list(cmd))

    def _route(track_dir, _max_instances):
        s.routed.append(track_dir.name)
        # As the real pass does for instance 0: unrouted mail in inbox/
        # is not instance 0's signal, inbox/.routing-n0/ is.
        for msg in (track_dir / "inbox").glob("*.md"):
            (msg.parent / ".routing-n0").mkdir(exist_ok=True)
            msg.rename(msg.parent / ".routing-n0" / msg.name)

    def _jobs(track_dir, name, _root, **_kw):
        s.planned.append(name)
        return []

    monkeypatch.setattr(dispatch.subprocess, "Popen", _CapturePopen)
    monkeypatch.setattr(dispatch, "_TICK_LOG_DIR", str(s.logs))
    monkeypatch.setattr(dispatch, "_load_track_config",
                        lambda _td: {"max_instances": 2})
    monkeypatch.setattr(dispatch, "_route_inbox", _route)
    monkeypatch.setattr(dispatch, "_planning_jobs", _jobs)
    return s


@pytest.fixture
def root(monkeypatch, tmp_path):
    r = tmp_path / "root"
    r.mkdir()
    # No test may write into the live project.
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", r)
    monkeypatch.setattr(dispatch, "_project_root_for_track", lambda _d: r)
    return r


def _heartbeat_lines(root: Path, name: str) -> list[str]:
    log = root / ".scry" / "runtime" / "heartbeat.log"
    if not log.exists():
        return []
    return [ln for ln in log.read_text(encoding="utf-8").splitlines()
            if f"\t{name}\t" in ln]


# a ---------------------------------------------------------------------

def test_folder_with_mail_and_no_wake_md_is_passed_over(root, seen):
    td = _folder(root, "leftover", wake_md=False)
    before = sorted(p.name for p in td.rglob("*"))

    procs = dispatch._fire_tracks(_tracks_base(root))

    assert procs == []
    assert seen.started == [], "no check process is started"
    assert seen.routed == [], "no mail is routed"
    assert seen.planned == [], "no planning check is made"
    assert not (td / "dispatch-skip-count.txt").exists()
    assert _heartbeat_lines(root, "leftover") == []
    assert list(seen.logs.iterdir()) == [], "no tick log is opened"
    assert sorted(p.name for p in td.rglob("*")) == before, \
        "nothing is written, moved or deleted in the folder"


# b ---------------------------------------------------------------------

def test_the_same_folder_with_a_wake_md_gets_its_check(root, seen):
    td = _folder(root, "leftover", wake_md=False)
    dispatch._fire_tracks(_tracks_base(root))
    assert seen.started == []

    (td / "wake.md").write_text("# track\n", encoding="utf-8")
    dispatch._fire_tracks(_tracks_base(root))

    assert "leftover" in _started_names(seen.started)
    assert seen.routed == ["leftover"]
    assert seen.planned == ["leftover"]


def test_a_directory_named_wake_md_is_not_the_file(root, seen):
    td = _folder(root, "odd", wake_md=False)
    (td / "wake.md").mkdir()

    dispatch._fire_tracks(_tracks_base(root))

    assert seen.started == []


def test_a_wake_md_one_level_down_does_not_count(root, seen):
    td = _folder(root, "nested", wake_md=False)
    (td / "docs").mkdir()
    (td / "docs" / "wake.md").write_text("# not here\n", encoding="utf-8")

    dispatch._fire_tracks(_tracks_base(root))

    assert seen.started == []


# c ---------------------------------------------------------------------

def test_paused_folder_with_newer_mail_and_no_wake_md_gets_no_alert(
        root, seen):
    orig = _tracks_base(root) / "originator"
    (orig / "inbox").mkdir(parents=True)
    (orig / "human.flag").write_text("", encoding="utf-8")
    td = _folder(root, "paused-leftover", wake_md=False, mail=0)
    flag = td / "manual.flag"
    flag.write_text("", encoding="utf-8")
    os.utime(flag, (FLAG_AT, FLAG_AT))
    msg = td / "inbox" / "msg-0.md"
    msg.write_text("x\n", encoding="utf-8")
    os.utime(msg, (AFTER_FLAG, AFTER_FLAG))

    dispatch._fire_tracks(_tracks_base(root))

    assert list((orig / "inbox").iterdir()) == [], "no alert is written"
    assert not (td / "manual-flag-escalated.sentinel").exists()
    assert seen.started == []


# d ---------------------------------------------------------------------

def test_linked_project_leftover_folder_gives_no_second_check(
        root, seen, tmp_path):
    """One tick: the orchestrator's tracks directory, then the linked
    project's.  The project's folder has the name of an orchestrator
    track and no wake.md."""
    _folder(root, "shared-name", wake_md=True)
    _folder(root, "only-here", wake_md=True)
    project = tmp_path / "linked-project"
    _folder(project, "shared-name", wake_md=False)

    dispatch._fire_tracks(_tracks_base(root))
    dispatch._fire_tracks(_tracks_base(project))

    names = _started_names(seen.started)
    # RN1: only the holder that holds the mail gets a check process
    # (instance 0 here; instance 1 is quiet). The leftover folder adds
    # no check of its own.
    assert names.count("shared-name") == 1, \
        "the orchestrator's track once, from the holder with the mail"
    assert sorted(set(names)) == ["only-here", "shared-name"]
    assert seen.routed == ["only-here", "shared-name"]
    assert seen.planned == ["only-here", "shared-name"]


def test_linked_project_track_with_a_wake_md_is_still_checked(
        root, seen, tmp_path, monkeypatch):
    project = tmp_path / "linked-project"
    _folder(project, "its-own-track", wake_md=True)
    # RN1: the precheck reads the holder's signals under the track's
    # own project root, so point the resolver at the linked project.
    monkeypatch.setattr(
        dispatch, "_project_root_for_track", lambda _d: project)

    dispatch._fire_tracks(_tracks_base(project))

    assert "its-own-track" in _started_names(seen.started)
