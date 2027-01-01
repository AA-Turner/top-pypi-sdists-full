# @scry.entry
# id: code.test-dispatch-crash-wait~caba8072
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:crash-wait"
#   - "crash-wait"
#   - "topic:crash-backoff"
#   - "crash-backoff"
#   - "topic:regression-test"
#   - "regression-test"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Tests for the dispatcher's crash wait: every dead wake.lock the
#   dispatcher removes starts a 300-second wait for its holder, for
#   instance 0 and for an instance n>=1, whichever reader finds the lock
#   (the holder's check process, the routing pass's _is_instance_busy,
#   or a track listing). The check that removes the dead lock starts no
#   wake; a check 60 seconds later starts none and leaves the mark's
#   time; a check after 300 seconds starts the wake and the mark is
#   gone. Rule 4 gives new mail to a free instance and not to instance 0
#   inside its wait. An empty wake.lock leaves no mark. A wake started
#   by hand starts inside a wait. One death is one track.recovered event
#   and one tick-log line across three ticks. The crash wait and the
#   rate-limit hold are both obeyed. One pass of _fire_tracks starts
#   the check process of an instance inside its wait (request
#   f3ccdcef). Also: .crash-backoff.timestamp, _fire_tracks,
#   _crash_wait_skip, reap_dead_lock, dead pid, stale lock, found_by,
#   status-read, acquire_track_lock returns None for a dead lock,
#   one-line mark of older versions, architect request c655d4b7.
# rationale: >
#   Before reflect-mcp 0.10.210 the wait applied only when a routing
#   pass read the dead lock before the holder's check process did, and
#   never to instance 0. These tests fail on that code.
# applies: >
#   changing _crash_wait_skip or fire_if_signal_cli, changing
#   _is_instance_busy or routing rule 4, changing acquire_track_lock,
#   changing what a track listing does with a dead lock, changing the
#   mark's format
# seeded_questions:
#   - "Which test proves instance 0 waits after its wake died?"
#   - "Which test proves one death gives one track.recovered event?"
#   - "crash wait test dead lock check process"
#   - "test rule 4 instance 0 crash wait"
#   - "Which test runs _fire_tracks on an instance inside its crash wait?"
# @scry.entry.end
"""The dispatcher's crash wait (architect request c655d4b7, 2026-12-17).

Each test names the line of the request's "Accepted when" list it
proves.  "A tick" for one holder is one run of ``fire_if_signal_cli``;
where the routing pass is the reader, ``_is_instance_busy`` runs first,
as it does in ``_fire_tracks``.

Time is moved by rewriting the mark: a mark made 60 seconds older is
what the next check sees 60 seconds later.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import pytest

from agent.lib import tick
from agent.runtime import dispatch
from agent.runtime.lib import crash_wait as cw
from agent.runtime.lib import rate_limit_hold as rlh


# ── helpers ────────────────────────────────────────────────────────────


def _dead_pid() -> int:
    """The pid of a process that has ended and been reaped."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    assert not cw.pid_alive(proc.pid)
    return proc.pid


class _Started:
    """Records each wake the start check would exec."""

    def __init__(self) -> None:
        self.count = 0

    def __call__(self) -> None:
        self.count += 1


@pytest.fixture()
def tick_root(tmp_path, monkeypatch):
    """A tmp project root for fire_if_signal_cli, with the exec and the
    taking of the lock replaced.  Returns (track_dir, started)."""
    root = tmp_path
    track_dir = root / "agent" / "runtime" / "tracks" / "t"
    track_dir.mkdir(parents=True)
    started = _Started()
    monkeypatch.setattr(tick, "_effective_project_root", lambda: root)
    monkeypatch.setattr(tick, "_exec_reflect_wake", started)
    monkeypatch.setattr(tick, "acquire_track_lock", lambda *_a, **_k: io.StringIO())
    monkeypatch.setattr(tick, "_record_round_robin", lambda *_a, **_k: None)
    monkeypatch.setattr(tick, "_fire_scheduled_tasks", lambda *_a, **_k: 0)
    monkeypatch.setenv("REFLECT_PROJECT_ROOT", str(root))
    return track_dir, started


def _holder(track_dir: Path, instance: int) -> Path:
    holder = cw.holder_dir(track_dir, instance)
    holder.mkdir(parents=True, exist_ok=True)
    return holder


def _give_followup(holder: Path) -> None:
    (holder / "followup").mkdir(parents=True, exist_ok=True)
    (holder / "followup" / "work.md").write_text("open\n")


def _leave_dead_lock(holder: Path) -> int:
    pid = _dead_pid()
    (holder / "wake.lock").write_text(f"{pid}\n")
    return pid


def _age_mark(holder: Path, seconds: int) -> cw.Wait:
    """Make the mark ``seconds`` older, as if that much time had passed."""
    w = cw.read(holder)
    assert w is not None, "no mark to age"
    older = replace(w, started_at=w.started_at - seconds)
    assert cw._write(holder, older)
    return older


def _recovered(track_dir: Path) -> list[dict]:
    """The track.recovered events in the tmp root's events files."""
    events_dir = track_dir.parent.parent / "events"
    out: list[dict] = []
    if not events_dir.is_dir():
        return out
    for f in sorted(events_dir.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            ev = json.loads(line)
            if ev.get("type") == "track.recovered":
                out.append(ev)
    return out


def _crash_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if "crash wait" in ln]


# ── accepted 1: the check process that finds the dead lock ─────────────


@pytest.mark.parametrize("instance", [0, 1])
def test_check_with_dead_lock_starts_no_wake_removes_lock_leaves_mark(
    tick_root, instance
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)

    tick.fire_if_signal_cli("t", instance)

    assert started.count == 0
    assert not (holder / "wake.lock").exists()
    mark = cw.read(holder)
    assert mark is not None and (holder / cw.FILE_NAME).is_file()
    assert mark.pid == pid and mark.found_by == "check"
    assert abs(mark.started_at - time.time()) < 5
    assert mark.until - mark.started_at == 300


def test_without_a_dead_lock_the_followup_starts_the_holder(tick_root):
    track_dir, started = tick_root
    for instance in (0, 1):
        _give_followup(_holder(track_dir, instance))
        tick.fire_if_signal_cli("t", instance)
    assert started.count == 2
    assert not list(track_dir.rglob(cw.FILE_NAME))


@pytest.mark.parametrize("instance", [0, 1])
def test_dead_lock_of_a_holder_with_no_signal_starts_the_wait_too(
    tick_root, instance
):
    """The check looks at the lock at every run, so the wait counts
    from the first tick after the death."""
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _leave_dead_lock(holder)

    tick.fire_if_signal_cli("t", instance)

    assert started.count == 0
    assert not (holder / "wake.lock").exists()
    assert cw.current(holder) is not None
    assert len(_recovered(track_dir)) == 1


def test_crash_wait_skip_is_recorded_as_a_skip_for_instance_0(tick_root):
    track_dir, started = tick_root
    _give_followup(track_dir)
    _leave_dead_lock(track_dir)

    tick.fire_if_signal_cli("t", 0)

    assert started.count == 0
    assert (track_dir / "dispatch-skip-count.txt").read_text().strip() == "1"


def test_crash_wait_of_one_holder_does_not_hold_another(tick_root):
    track_dir, started = tick_root
    _give_followup(track_dir)
    one = _holder(track_dir, 1)
    _give_followup(one)
    _leave_dead_lock(one)

    tick.fire_if_signal_cli("t", 1)
    assert started.count == 0
    tick.fire_if_signal_cli("t", 0)
    assert started.count == 1


# ── accepted 2: a second check 60 seconds later ────────────────────────


@pytest.mark.parametrize("instance", [0, 1])
def test_second_check_60_seconds_later_starts_no_wake_and_keeps_the_time(
    tick_root, instance
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    _leave_dead_lock(holder)
    tick.fire_if_signal_cli("t", instance)
    aged = _age_mark(holder, 60)
    text_before = (holder / cw.FILE_NAME).read_text()

    tick.fire_if_signal_cli("t", instance)

    assert started.count == 0
    assert cw.read(holder).started_at == aged.started_at
    assert (holder / cw.FILE_NAME).read_text() == text_before


# ── accepted 3: a check after 300 seconds ──────────────────────────────


@pytest.mark.parametrize("instance", [0, 1])
def test_check_after_300_seconds_starts_the_wake_and_the_mark_is_gone(
    tick_root, instance, monkeypatch
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    _leave_dead_lock(holder)
    # The clock stands still for this test.  The mark holds whole
    # seconds, so a mark made 299 seconds older ends at the start of the
    # next second: with the real clock the check two lines down was
    # outside the wait whenever a second began between the two checks
    # (2 of 60 runs on main at load 28, 2026-12-17).
    now = int(time.time()) + 0.5
    monkeypatch.setattr(time, "time", lambda: now)
    tick.fire_if_signal_cli("t", instance)
    _age_mark(holder, 299)
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 0, "299 seconds is still inside the wait"

    _age_mark(holder, 1)
    tick.fire_if_signal_cli("t", instance)

    assert started.count == 1
    assert not (holder / cw.FILE_NAME).exists()


# ── accepted 4: _is_instance_busy finds the dead lock first ────────────


@pytest.mark.parametrize("instance", [0, 1])
def test_dead_lock_found_by_is_instance_busy_holds_the_holders_own_check(
    tick_root, instance
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)

    assert dispatch._is_instance_busy(track_dir, instance) is False
    assert not (holder / "wake.lock").exists()
    mark = cw.read(holder)
    assert mark is not None and mark.pid == pid and mark.found_by == "routing"
    assert dispatch._is_instance_in_crash_backoff(track_dir, instance) is True

    tick.fire_if_signal_cli("t", instance)  # the same tick's check

    assert started.count == 0
    # After the wait the holder is started.
    _age_mark(holder, 300)
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1


def test_a_live_lock_is_busy_and_starts_no_wait(tick_root):
    track_dir, _started = tick_root
    for instance in (0, 1):
        holder = _holder(track_dir, instance)
        (holder / "wake.lock").write_text(f"{os.getpid()}\n")
        assert dispatch._is_instance_busy(track_dir, instance) is True
        assert (holder / "wake.lock").exists()
        assert not (holder / cw.FILE_NAME).exists()


# ── accepted 5: routing rule 4 ─────────────────────────────────────────

_MSG = """---
from: originator
to: t
at: 2026-12-17T00-00-00Z
kind: request
subject: new work
---

Body of new work.
"""


def test_rule_4_gives_new_mail_to_a_free_instance_not_to_waiting_instance_0(
    tick_root,
):
    track_dir, _started = tick_root
    log = track_dir / ".instances" / ".routing-log.jsonl"
    args = ("m1", {"subject": "new work"}, "body", track_dir, 3, log)
    assert dispatch._pick_instance(*args) == (0, "auto")

    # Instance 0's wake dies.  The routing pass is the reader here.
    _leave_dead_lock(track_dir)
    assert dispatch._pick_instance(*args) == (1, "auto")
    assert cw.current(track_dir) is not None

    # Mail addressed to instance 0 still goes to it inside the wait.
    pinned = ("m2", {"subject": "for zero", "instance": 0}, "body", track_dir, 3, log)
    assert dispatch._pick_instance(*pinned) == (0, "pin")

    # After the wait instance 0 is free again.
    _age_mark(track_dir, 300)
    assert dispatch._pick_instance(*args) == (0, "auto")


def test_route_inbox_moves_new_mail_past_waiting_instance_0(tick_root):
    track_dir, _started = tick_root
    inbox = track_dir / "inbox"
    inbox.mkdir()
    (inbox / "2026-12-17T00-00-00Z-new-work.md").write_text(_MSG)
    _leave_dead_lock(track_dir)

    routed = dispatch._route_inbox(track_dir, 2)

    assert routed == {1}
    assert (
        track_dir / ".instances" / "1" / "inbox" / "2026-12-17T00-00-00Z-new-work.md"
    ).is_file()
    assert not (inbox / ".routing-n0").exists()


def test_route_inbox_with_no_free_instance_holds_the_mail_as_when_all_are_busy(
    tick_root,
):
    track_dir, _started = tick_root
    inbox = track_dir / "inbox"
    inbox.mkdir()
    name = "2026-12-17T00-00-00Z-new-work.md"
    (inbox / name).write_text(_MSG)
    _leave_dead_lock(track_dir)                      # instance 0: crash wait
    one = _holder(track_dir, 1)
    (one / "wake.lock").write_text(f"{os.getpid()}\n")  # instance 1: running

    routed = dispatch._route_inbox(track_dir, 2)

    assert routed == set()
    assert (inbox / ".routing-hold" / name).is_file()
    assert not (inbox / ".routing-n0").exists()
    assert not (one / "inbox" / name).exists()

    # With max_instances 1 the message waits for instance 0.
    assert dispatch._pick_instance(
        "m1", {"subject": "new work"}, "body", track_dir, 1,
        track_dir / ".instances" / ".routing-log.jsonl",
    ) == (None, "wait")


def test_an_instance_in_its_crash_wait_is_not_a_free_slot(tick_root):
    track_dir, _started = tick_root
    assert dispatch._next_free_instance(track_dir, 4) == 1
    _leave_dead_lock(_holder(track_dir, 1))
    assert dispatch._next_free_instance(track_dir, 4) == 2
    assert cw.current(cw.holder_dir(track_dir, 1)) is not None


# ── accepted 6: a lock that names no process ───────────────────────────


@pytest.mark.parametrize("instance", [0, 1])
@pytest.mark.parametrize("text", ["", "\n", "not a pid\n", "0\n", "-5\n"])
def test_lock_that_names_no_process_read_by_is_instance_busy_leaves_no_mark(
    tick_root, instance, text
):
    track_dir, _started = tick_root
    holder = _holder(track_dir, instance)
    (holder / "wake.lock").write_text(text)

    assert dispatch._is_instance_busy(track_dir, instance) is False

    assert not (holder / cw.FILE_NAME).exists()
    assert dispatch._is_instance_in_crash_backoff(track_dir, instance) is False
    assert _recovered(track_dir) == []


@pytest.mark.parametrize("instance", [0, 1])
def test_empty_lock_read_by_the_check_starts_no_wait(tick_root, instance):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    (holder / "wake.lock").write_text("")

    tick.fire_if_signal_cli("t", instance)

    assert started.count == 1
    assert not (holder / cw.FILE_NAME).exists()
    assert _recovered(track_dir) == []


# ── accepted 7: a wake started by hand is not held ─────────────────────


def test_wake_started_by_hand_starts_inside_a_crash_wait(tmp_path, monkeypatch):
    from agent.cli.ops import wake as ops_wake

    tracks = tmp_path / "tracks"
    track_dir = tracks / "t"
    track_dir.mkdir(parents=True)
    _give_followup(track_dir)
    _leave_dead_lock(track_dir)
    assert dispatch._is_instance_busy(track_dir, 0) is False  # starts the wait
    assert cw.current(track_dir) is not None

    spawned = []

    class FakePopen:
        pid = 4242

        def __init__(self, cmd, **_kw):
            spawned.append(cmd)

    monkeypatch.setattr(ops_wake, "TRACKS_DIR", tracks)
    monkeypatch.setattr(ops_wake.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(ops_wake, "Path", lambda _p: tmp_path / "start.log")

    out = ops_wake.start_wake("t")

    assert out["ok"] is True, out
    assert len(spawned) == 1 and spawned[0][-2:] == ["-m", "agent.runtime.wake"]
    # The hand start did not remove the mark: the dispatcher still waits.
    assert cw.current(track_dir) is not None


# ── accepted 8: one death, one event, one tick-log line ────────────────


def _expected_line(holder_name: str, pid: int, mark: cw.Wait) -> str:
    ends = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(mark.until))
    return (
        f"[{holder_name}] crash wait: wake process {pid} died, its wake.lock "
        f"was removed, not started before {ends}"
    )


@pytest.mark.parametrize("instance, holder_name", [(0, "t"), (2, "t/n2")])
def test_one_death_one_event_one_line_across_three_ticks_found_by_the_check(
    tick_root, capsys, instance, holder_name
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)
    capsys.readouterr()

    for _ in range(3):
        tick.fire_if_signal_cli("t", instance)

    mark = cw.read(holder)
    assert _crash_lines(capsys.readouterr().out) == [
        _expected_line(holder_name, pid, mark)
    ]
    events = _recovered(track_dir)
    assert len(events) == 1
    assert events[0]["track"] == "t"
    assert events[0]["payload"] == {
        "orphaned_pid": pid,
        "reason": "dead_pid_in_wake_lock",
        "instance": instance,
        "found_by": "check",
        "crash_wait_until": time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime(mark.until)
        ),
    }
    assert started.count == 0


@pytest.mark.parametrize("instance, holder_name", [(0, "t"), (2, "t/n2")])
def test_one_death_one_event_one_line_across_three_ticks_found_by_is_instance_busy(
    tick_root, capsys, instance, holder_name
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)
    capsys.readouterr()

    for _ in range(3):
        # One tick: the routing pass reads the lock, then the holder's check runs.
        dispatch._is_instance_busy(track_dir, instance)
        tick.fire_if_signal_cli("t", instance)

    mark = cw.read(holder)
    out = capsys.readouterr().out  # stdout of the check is the tick log
    assert _crash_lines(out) == [_expected_line(holder_name, pid, mark)]
    events = _recovered(track_dir)
    assert len(events) == 1
    assert events[0]["payload"]["orphaned_pid"] == pid
    assert events[0]["payload"]["found_by"] == "routing"
    assert events[0]["payload"]["instance"] == instance
    assert started.count == 0


def test_a_second_death_inside_the_wait_is_a_new_wait_event_and_line(
    tick_root, capsys
):
    """A wake started by hand inside the wait that is killed too."""
    track_dir, started = tick_root
    _give_followup(track_dir)
    first = _leave_dead_lock(track_dir)
    tick.fire_if_signal_cli("t", 0)
    aged = _age_mark(track_dir, 100)

    second = _leave_dead_lock(track_dir)
    tick.fire_if_signal_cli("t", 0)

    mark = cw.read(track_dir)
    assert mark.pid == second and mark.started_at > aged.started_at
    assert [e["payload"]["orphaned_pid"] for e in _recovered(track_dir)] == [
        first, second,
    ]
    assert len(_crash_lines(capsys.readouterr().out)) == 2
    assert started.count == 0


# ── accepted 9: the crash wait and the rate-limit hold, both obeyed ────


def _rate_limit_hold(track_dir: Path, instance: int, ended_ago: int) -> None:
    """A first rate-limit hold (300 s) whose wake ended ``ended_ago`` s ago."""
    state_dir = rlh.state_dir_for(track_dir, instance)
    rlh.clear(state_dir)
    rlh.record_ending(state_dir, "refused", "w", now=time.time() - ended_ago)


@pytest.mark.parametrize("instance", [0, 1])
def test_rate_limit_hold_ended_and_crash_wait_not_ended_is_not_started(
    tick_root, instance
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    _rate_limit_hold(track_dir, instance, ended_ago=301)
    assert rlh.active(rlh.state_dir_for(track_dir, instance)) is None
    _leave_dead_lock(holder)

    tick.fire_if_signal_cli("t", instance)
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 0

    _age_mark(holder, 300)  # both have ended
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1


@pytest.mark.parametrize("instance", [0, 1])
def test_crash_wait_ended_and_rate_limit_hold_not_ended_is_not_started(
    tick_root, instance
):
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    _leave_dead_lock(holder)
    tick.fire_if_signal_cli("t", instance)
    _age_mark(holder, 300)  # the crash wait has ended
    _rate_limit_hold(track_dir, instance, ended_ago=0)

    tick.fire_if_signal_cli("t", instance)
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 0
    # The two are separate files: the crash mark is gone, the hold is not.
    assert not (holder / cw.FILE_NAME).exists()
    assert rlh.active(rlh.state_dir_for(track_dir, instance)) is not None

    _rate_limit_hold(track_dir, instance, ended_ago=301)  # both have ended
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1


# ── the third reader: a track listing ──────────────────────────────────


@pytest.mark.parametrize("instance, holder_name", [(0, "t"), (1, "t/n1")])
def test_track_listing_that_removes_a_dead_lock_starts_the_wait(
    tick_root, capsys, monkeypatch, instance, holder_name
):
    from agent.cli.ops import track as ops_track

    track_dir, started = tick_root
    monkeypatch.setattr(ops_track, "resolve_project_root", lambda: _root_of(track_dir))
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)

    assert ops_track._resolve_runtime_state(holder, "t") == "idle"

    assert not (holder / "wake.lock").exists()
    mark = cw.read(holder)
    assert mark is not None and mark.pid == pid and mark.found_by == "status-read"
    events = _recovered(track_dir)
    assert len(events) == 1
    assert events[0]["track"] == "t"
    assert events[0]["payload"]["reason"] == "dead_pid_in_wake_lock"
    assert events[0]["payload"]["found_by"] == "status-read"
    assert events[0]["payload"]["instance"] == instance
    capsys.readouterr()

    # The holder's check prints the wait's one line and starts no wake.
    for _ in range(3):
        tick.fire_if_signal_cli("t", instance)
    assert _crash_lines(capsys.readouterr().out) == [
        _expected_line(holder_name, pid, mark)
    ]
    assert started.count == 0
    assert len(_recovered(track_dir)) == 1


def test_track_listing_that_removes_an_empty_lock_starts_no_wait(
    tick_root, monkeypatch
):
    from agent.cli.ops import track as ops_track

    track_dir, _started = tick_root
    monkeypatch.setattr(ops_track, "resolve_project_root", lambda: _root_of(track_dir))
    (track_dir / "wake.lock").write_text("")

    assert ops_track._resolve_runtime_state(track_dir, "t") == "idle"

    assert not (track_dir / "wake.lock").exists()
    assert not (track_dir / cw.FILE_NAME).exists()
    assert [
        e for e in _recovered(track_dir)
        if e["payload"].get("reason") == "dead_pid_in_wake_lock"
    ] == []


def _root_of(track_dir: Path) -> Path:
    """The tmp project root a tick_root track folder lies in."""
    return track_dir.parents[3]


@pytest.mark.parametrize("state", ["flag", "last-tick-mode"])
@pytest.mark.parametrize("instance", [0, 1])
def test_track_listing_under_panic_removes_a_dead_lock_and_starts_no_wait(
    tick_root, monkeypatch, instance, state
):
    """A wake killed by `reflect panic` was killed on the originator's
    order.  The dispatcher is halted then, so the track listing is the
    only reader that runs; it starts no crash wait: while the panic flag
    is set, and after `reflect panic clear` until the dispatcher's first
    run has finished (the last tick's mode still says "panic")."""
    from agent.cli.ops import track as ops_track
    from agent.lib import killswitch

    track_dir, started = tick_root
    root = _root_of(track_dir)
    monkeypatch.setattr(ops_track, "resolve_project_root", lambda: root)
    locks = root / killswitch.LOCKS_REL
    locks.mkdir(parents=True)
    if state == "flag":
        (locks / killswitch.PANIC_FLAG_NAME).write_text("")
    else:
        (locks / killswitch.LAST_TICK_MODE_NAME).write_text("panic")
    assert killswitch.panic_in_effect(root) is True
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    _leave_dead_lock(holder)

    assert ops_track._resolve_runtime_state(holder, "t") == "idle"

    assert not (holder / "wake.lock").exists()
    assert not (holder / cw.FILE_NAME).exists()
    events = _recovered(track_dir)
    assert [e["payload"]["reason"] for e in events] == ["lazy_reap_on_read"]

    # Panic is over: the holder's next check starts it, with no wait.
    for name in (killswitch.PANIC_FLAG_NAME, killswitch.LAST_TICK_MODE_NAME):
        (locks / name).unlink(missing_ok=True)
    (locks / killswitch.LAST_TICK_MODE_NAME).write_text("normal")
    assert killswitch.panic_in_effect(root) is False
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1


def test_panic_in_effect_reads_the_file_the_dispatcher_writes():
    """The dispatcher's last-tick-mode file and the reader's are one name."""
    from agent.lib import killswitch

    assert killswitch.LOCKS_REL / killswitch.LAST_TICK_MODE_NAME == Path(
        "agent/runtime/locks/.last-tick-mode"
    )
    assert dispatch.LAST_TICK_MODE_NAME is killswitch.LAST_TICK_MODE_NAME


# ── acquire_track_lock: a wake that died between the two reads ─────────


@pytest.mark.parametrize("instance", [0, 1])
def test_acquire_track_lock_on_a_dead_lock_starts_the_wait_and_returns_none(
    tmp_path, monkeypatch, capsys, instance
):
    root = tmp_path
    track_dir = root / "agent" / "runtime" / "tracks" / "t"
    holder = _holder(track_dir, instance)
    pid = _leave_dead_lock(holder)
    monkeypatch.setattr(tick, "_effective_project_root", lambda: root)

    assert tick.acquire_track_lock("t", instance) is None

    assert not (holder / "wake.lock").exists()
    mark = cw.read(holder)
    assert mark is not None and mark.pid == pid and mark.found_by == "check"
    assert len(_crash_lines(capsys.readouterr().out)) == 1
    assert len(_recovered(track_dir)) == 1

    # With no lock and the wait over, the lock is given.
    _age_mark(holder, 300)
    cw.current(holder)
    fd = tick.acquire_track_lock("t", instance)
    assert fd is not None
    fd.close()


def test_acquire_track_lock_on_an_empty_lock_gives_the_lock_and_no_wait(
    tmp_path, monkeypatch
):
    root = tmp_path
    track_dir = root / "agent" / "runtime" / "tracks" / "t"
    track_dir.mkdir(parents=True)
    (track_dir / "wake.lock").write_text("")
    monkeypatch.setattr(tick, "_effective_project_root", lambda: root)

    fd = tick.acquire_track_lock("t")

    assert fd is not None
    fd.close()
    assert not (track_dir / cw.FILE_NAME).exists()


# ── the mark ───────────────────────────────────────────────────────────


@pytest.mark.parametrize("instance", [0, 1])
def test_one_line_mark_of_an_older_version_is_obeyed_and_prints_no_line(
    tick_root, capsys, instance
):
    """Before 0.10.210 the mark held the epoch second and nothing else."""
    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    (holder / cw.FILE_NAME).write_text(str(int(time.time()) - 10))
    capsys.readouterr()

    tick.fire_if_signal_cli("t", instance)

    assert started.count == 0
    assert _crash_lines(capsys.readouterr().out) == []

    (holder / cw.FILE_NAME).write_text(str(int(time.time()) - 301))
    tick.fire_if_signal_cli("t", instance)
    assert started.count == 1


def test_unreadable_mark_holds_nobody(tick_root):
    track_dir, started = tick_root
    _give_followup(track_dir)
    (track_dir / cw.FILE_NAME).write_text("not a time\n")

    tick.fire_if_signal_cli("t", 0)

    assert started.count == 1


def test_a_reader_that_lost_the_race_for_the_lock_starts_no_second_wait(tick_root):
    """One death gives one wait: the removal of the lock is the claim."""
    track_dir, _started = tick_root
    lock = track_dir / "wake.lock"
    pid = _leave_dead_lock(track_dir)

    first = cw.reap_dead_lock(lock, "t", found_by="routing", now=1000)
    second = cw.reap_dead_lock(lock, "t", found_by="check", now=1200)

    assert first is not None and first.pid == pid and second is None
    assert cw.read(track_dir).started_at == 1000
    assert len(_recovered(track_dir)) == 1


def test_no_event_for_a_track_folder_outside_a_runtime(tmp_path):
    """A caller handed some other folder writes no event anywhere."""
    track_dir = tmp_path / "t"
    track_dir.mkdir()
    _leave_dead_lock(track_dir)

    assert dispatch._is_instance_busy(track_dir, 0) is False

    assert cw.current(track_dir) is not None
    assert cw.runtime_root_for(track_dir) is None
    assert not (tmp_path / "events").exists()
    assert not (tmp_path.parent / "events").exists()


# ── one pass of the dispatcher starts the waiting instance's check ─────
# (architect request f3ccdcef, 2026-12-17)


@pytest.fixture()
def one_pass(tmp_path, monkeypatch):
    """A tmp tracks folder for ``dispatch._fire_tracks`` with the start
    of each process replaced by a recorder.  Returns (tracks_base,
    calls, dead_pid); ``calls`` holds the command of each process the
    pass would have started.  The track's max_instances is 3."""
    root = tmp_path / "root"
    base = root / "agent" / "runtime" / "tracks"
    base.mkdir(parents=True)
    logs = tmp_path / "tick-logs"
    logs.mkdir()
    pid = _dead_pid()  # a real process, so before Popen is replaced
    calls: list[list[str]] = []

    class _RecordPopen:
        def __init__(self, cmd, **_kw):
            calls.append([str(part) for part in cmd])

    monkeypatch.setattr(dispatch.subprocess, "Popen", _RecordPopen)
    monkeypatch.setattr(dispatch, "_TICK_LOG_DIR", str(logs))
    monkeypatch.setattr(dispatch, "_load_track_config", lambda _td: {"max_instances": 3})
    monkeypatch.setattr(dispatch, "_planning_jobs", lambda *_a, **_k: [])
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", root)
    monkeypatch.setattr(dispatch, "_project_root_for_track", lambda _d: root)
    monkeypatch.setenv("REFLECT_PROJECT_ROOT", str(root))
    return base, calls, pid


def _checks_started(calls: list[list[str]]) -> list[tuple[str, int]]:
    """(track, instance) of each check process in ``calls``."""
    out: list[tuple[str, int]] = []
    for cmd in calls:
        if "fire-if-signal" not in cmd:
            continue
        name = cmd[cmd.index("fire-if-signal") + 1]
        n = int(cmd[cmd.index("--instance") + 1]) if "--instance" in cmd else 0
        out.append((name, n))
    return out


@pytest.mark.parametrize("instance", [1, 3])
def test_fire_tracks_starts_the_check_of_an_instance_inside_its_crash_wait(
    one_pass, instance
):
    """One pass starts the check process of an instance numbered 1 or
    higher that is inside its crash wait.  That check starts no wake
    (see the tests of accepted 2 above); it is what prints the wait's
    one tick-log line when the routing pass or a track listing was the
    reader that found the dead lock.  Instance 1 is below the track's
    max_instances of 3; instance 3 is a folder on disk at max_instances.
    """
    base, calls, pid = one_pass
    track_dir = base / "t"
    track_dir.mkdir()
    (track_dir / "wake.md").write_text("# track\n")
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    (holder / "wake.lock").write_text(f"{pid}\n")

    # The routing pass is the reader that finds the dead lock.
    assert dispatch._is_instance_busy(track_dir, instance) is False
    assert dispatch._is_instance_in_crash_backoff(track_dir, instance) is True

    dispatch._fire_tracks(base)

    started = _checks_started(calls)
    assert ("t", instance) in started, started
    # RN1: instance 0 holds no signal here, so it gets no check
    # process; only the waiting instance's check starts.
    assert ("t", 0) not in started, started
    assert started.count(("t", instance)) == 1, started
    # The pass leaves the wait as it found it.
    assert dispatch._is_instance_in_crash_backoff(track_dir, instance) is True


# ── three readers, one death: the order of the two steps and the owner ──


def _reader_check(track_dir: Path, holder: Path, instance: int) -> None:
    tick.fire_if_signal_cli("t", instance)


def _reader_routing(track_dir: Path, holder: Path, instance: int) -> None:
    dispatch._is_instance_busy(track_dir, instance)


def _reader_status(track_dir: Path, holder: Path, instance: int) -> None:
    from agent.cli.ops import track as ops_track

    ops_track._resolve_runtime_state(holder, "t")


_READERS = {
    "check": _reader_check,
    "routing": _reader_routing,
    "status-read": _reader_status,
}


@pytest.mark.parametrize("instance", [0, 1])
@pytest.mark.parametrize("reader", sorted(_READERS))
def test_the_mark_is_written_before_the_dead_lock_is_removed(
    tick_root, monkeypatch, reader, instance
):
    """At the moment a reader removes the dead lock, the mark is already
    there.  So a holder whose wake was killed always has its dead lock
    or its mark, and a check that looks between the two steps starts no
    wake."""
    from agent.cli.ops import track as ops_track

    track_dir, started = tick_root
    monkeypatch.setattr(ops_track, "resolve_project_root", lambda: _root_of(track_dir))
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)
    seen: list = []
    real_unlink = Path.unlink

    def spy(self, *a, **k):
        if self.name == "wake.lock":
            seen.append(cw.read(self.parent))
        return real_unlink(self, *a, **k)

    monkeypatch.setattr(Path, "unlink", spy)

    _READERS[reader](track_dir, holder, instance)

    assert len(seen) == 1, "the dead lock was removed once"
    assert seen[0] is not None, "no mark yet when the lock was removed"
    assert seen[0].pid == pid and seen[0].found_by == reader
    assert not (holder / "wake.lock").exists()
    assert started.count == 0


@pytest.mark.parametrize("instance, holder_name", [(0, "t"), (1, "t/n1")])
def test_a_check_that_meets_another_reader_at_the_same_dead_lock_gives_one_event(
    tick_root, capsys, monkeypatch, instance, holder_name
):
    """The check reads the dead pid; before it gets the holder's guard a
    track listing takes the death.  Under the guard the check finds no
    lock, does nothing, obeys the listing's mark and prints its line."""
    import contextlib

    track_dir, started = tick_root
    holder = _holder(track_dir, instance)
    _give_followup(holder)
    pid = _leave_dead_lock(holder)
    real_guard = cw._guard
    other: list = []

    @contextlib.contextmanager
    def guard_after_the_other_reader(folder):
        if not other:
            other.append(None)  # the nested call below takes the real guard
            other[0] = cw.reap_dead_lock(
                folder / "wake.lock", "t", found_by=cw.FOUND_BY_STATUS_READ,
                runtime_root=track_dir.parent.parent,
            )
        with real_guard(folder):
            yield

    monkeypatch.setattr(cw, "_guard", guard_after_the_other_reader)
    capsys.readouterr()

    for _ in range(3):
        tick.fire_if_signal_cli("t", instance)

    assert other[0] is not None and other[0].pid == pid
    assert started.count == 0
    events = _recovered(track_dir)
    assert [e["payload"]["found_by"] for e in events] == ["status-read"]
    mark = cw.read(holder)
    assert mark.started_at == other[0].started_at and mark.found_by == "status-read"
    assert _crash_lines(capsys.readouterr().out) == [
        _expected_line(holder_name, pid, mark)
    ]


_RACE_READER = """
import sys, time
from pathlib import Path
from agent.runtime.lib import crash_wait as cw
lock, root, at, found_by = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
while time.time() < at:
    time.sleep(0.001)
w = cw.reap_dead_lock(lock, "t", found_by=found_by, runtime_root=root)
print("owner" if w is not None else "none")
"""


def test_six_processes_at_one_dead_lock_give_one_owner_one_mark_one_event(tick_root):
    """Six reader processes call reap_dead_lock on one dead lock at the
    same moment.  One owns the death."""
    track_dir, _started = tick_root
    pid = _leave_dead_lock(track_dir)
    runtime_root = track_dir.parent.parent
    at = time.time() + 1.5
    kinds = ["check", "routing", "status-read"] * 2
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", _RACE_READER, str(track_dir / "wake.lock"),
             str(runtime_root), str(at), kind],
            stdout=subprocess.PIPE, text=True,
            cwd=str(Path(__file__).resolve().parents[3]),
        )
        for kind in kinds
    ]
    outs = [p.communicate(timeout=60)[0].strip() for p in procs]

    assert sorted(outs) == ["none"] * 5 + ["owner"]
    assert not (track_dir / "wake.lock").exists()
    mark = cw.read(track_dir)
    assert mark is not None and mark.pid == pid and mark.logged is False
    events = _recovered(track_dir)
    assert len(events) == 1
    assert events[0]["payload"]["found_by"] == mark.found_by
    assert events[0]["payload"]["orphaned_pid"] == pid


@pytest.mark.parametrize("had_mark", [False, True])
def test_a_dead_lock_that_cannot_be_removed_leaves_the_mark_as_it_was(
    tick_root, monkeypatch, had_mark
):
    """No removal, no death on record: no new wait and no event."""
    track_dir, _started = tick_root
    _leave_dead_lock(track_dir)
    if had_mark:
        assert cw._write(track_dir, cw.Wait(started_at=1000, pid=77, found_by="check", logged=True))
    real_unlink = Path.unlink

    def refuse(self, *a, **k):
        if self.name == "wake.lock":
            raise PermissionError("not removable")
        return real_unlink(self, *a, **k)

    monkeypatch.setattr(Path, "unlink", refuse)

    assert cw.reap_dead_lock(track_dir / "wake.lock", "t", found_by="routing", now=5000) is None

    assert (track_dir / "wake.lock").exists()
    if had_mark:
        assert cw.read(track_dir) == cw.Wait(started_at=1000, pid=77, found_by="check", logged=True)
    else:
        assert not (track_dir / cw.FILE_NAME).exists()
    assert _recovered(track_dir) == []


def test_a_reader_that_cannot_get_the_guard_goes_on_without_it(tick_root, monkeypatch):
    """Another process holds the folder's flock and does not give it
    back.  The reader waits a bounded time, then does its two steps in
    the same order: the dispatcher's tick never hangs on the guard."""
    import fcntl

    track_dir, _started = tick_root
    pid = _leave_dead_lock(track_dir)
    monkeypatch.setattr(cw, "_GUARD_TRIES", 2)
    held = os.open(str(track_dir), os.O_RDONLY)
    fcntl.flock(held, fcntl.LOCK_EX)
    try:
        t0 = time.time()
        w = cw.reap_dead_lock(track_dir / "wake.lock", "t", found_by="routing")
        assert time.time() - t0 < 5
    finally:
        os.close(held)

    assert w is not None and w.pid == pid
    assert not (track_dir / "wake.lock").exists()
    assert cw.read(track_dir).pid == pid
    assert len(_recovered(track_dir)) == 1


def test_the_guard_of_a_folder_that_does_not_exist_runs_the_block(tmp_path):
    ran = []
    with cw._guard(tmp_path / "missing"):
        ran.append(1)
    assert ran == [1]


@pytest.mark.parametrize("instance, holder_name", [(0, "t"), (1, "t/n1")])
def test_acquire_track_lock_with_no_lock_and_a_mark_returns_none(
    tmp_path, monkeypatch, capsys, instance, holder_name
):
    """The wake was alive when the check looked, then died, and another
    reader removed its dead lock before the check asked for the lock.
    No lock is left; the mark alone keeps the check from starting."""
    root = tmp_path
    track_dir = root / "agent" / "runtime" / "tracks" / "t"
    holder = _holder(track_dir, instance)
    pid = _leave_dead_lock(holder)
    monkeypatch.setattr(tick, "_effective_project_root", lambda: root)
    w = cw.reap_dead_lock(holder / "wake.lock", "t", found_by="status-read")
    assert w is not None and not (holder / "wake.lock").exists()
    capsys.readouterr()

    assert tick.acquire_track_lock("t", instance) is None
    assert tick.acquire_track_lock("t", instance) is None

    assert not (holder / "wake.lock").exists()
    assert _crash_lines(capsys.readouterr().out) == [_expected_line(holder_name, pid, w)]
    assert len(_recovered(track_dir)) == 1


def test_note_once_leaves_the_mark_of_a_later_death_alone(tick_root):
    """A check read wait 1; before it noted its line a second death
    wrote wait 2.  Wait 2 is not overwritten and gets its own line."""
    track_dir, _started = tick_root
    first = cw.Wait(started_at=1000, pid=11, found_by="check", logged=False)
    second = cw.Wait(started_at=1100, pid=22, found_by="routing", logged=False)
    assert cw._write(track_dir, second)

    assert cw.note_once(track_dir, "t", first) is None
    assert cw.read(track_dir) == second

    assert cw.note_once(track_dir, "t", second) == cw.log_line("t", second)
    assert cw.read(track_dir) == replace(second, logged=True)
    assert cw.note_once(track_dir, "t", second) is None


def test_note_once_does_not_put_back_a_mark_that_is_gone(tick_root):
    track_dir, _started = tick_root
    w = cw.Wait(started_at=1000, pid=11, found_by="check", logged=False)

    assert cw.note_once(track_dir, "t", w) == cw.log_line("t", w)

    assert not (track_dir / cw.FILE_NAME).exists()


def test_current_keeps_a_wait_that_was_started_while_it_cleared_an_ended_one(
    tick_root, monkeypatch
):
    """current() reads an ended mark; before it gets the guard a reader
    starts a new wait.  The new wait is returned, not cleared."""
    import contextlib

    track_dir, _started = tick_root
    assert cw._write(track_dir, cw.Wait(started_at=1000, pid=11, found_by="check", logged=True))
    newer = cw.Wait(started_at=2000, pid=22, found_by="routing", logged=False)
    real_guard = cw._guard

    @contextlib.contextmanager
    def guard_after_a_new_wait(folder):
        cw._write(folder, newer)
        with real_guard(folder):
            yield

    monkeypatch.setattr(cw, "_guard", guard_after_a_new_wait)

    assert cw.current(track_dir, now=2100) == newer
    assert cw.read(track_dir) == newer


# ── the third read of the lock, directly before its removal ────────────
# (architect request 96d6a66f and its amendment 5df69897, 2026-12-17)


def _once_during_the_mark_write(monkeypatch, change_the_lock) -> None:
    """Run ``change_the_lock`` once, inside this reader's first write of
    the mark, as a process that does not take the guard would."""
    real_write = cw._write
    done: list[bool] = []

    def write(holder, w):
        if not done:
            done.append(True)
            change_the_lock()
        return real_write(holder, w)

    monkeypatch.setattr(cw, "_write", write)


_EARLIER = cw.Wait(started_at=900, pid=11, found_by="check", logged=True)


@pytest.mark.parametrize("instance", [0, 1])
@pytest.mark.parametrize("mark_before", [None, _EARLIER], ids=["no-mark", "earlier-wait"])
@pytest.mark.parametrize("written", ["live-pid", "empty", "not-a-pid"])
def test_lock_rewritten_during_the_mark_write_is_left_and_the_mark_put_back(
    tick_root, monkeypatch, instance, mark_before, written
):
    """Accepted 3 and 9: a wake started by hand writes its lock over the
    dead one while the reader writes the mark (it empties the file, then
    writes its pid).  The reader leaves that lock, puts the mark back as
    it was before the call, returns None and writes no event."""
    track_dir, _started = tick_root
    holder = _holder(track_dir, instance)
    lock = holder / "wake.lock"
    _leave_dead_lock(holder)
    if mark_before is not None:
        assert cw._write(holder, mark_before)
    text = {"live-pid": f"{os.getpid()}\n", "empty": "", "not-a-pid": "starting\n"}[written]
    _once_during_the_mark_write(monkeypatch, lambda: lock.write_text(text))

    got = cw.reap_dead_lock(lock, "t", found_by=cw.FOUND_BY_ROUTING, now=1000)

    assert got is None
    assert lock.exists() and lock.read_text() == text
    assert cw.read(holder) == mark_before
    assert (holder / cw.FILE_NAME).exists() is (mark_before is not None)
    assert _recovered(track_dir) == []


@pytest.mark.parametrize("instance", [0, 1])
def test_dead_lock_removed_during_the_mark_write_keeps_the_mark_this_call_wrote(
    tick_root, monkeypatch, instance
):
    """Accepted 8: a process that runs code older than the guard removes
    the dead lock while this reader writes the mark.  That process has
    the death and its event.  This reader leaves the mark it wrote, so
    the holder is never without both its lock and its mark; it returns
    None and writes no event."""
    track_dir, _started = tick_root
    holder = _holder(track_dir, instance)
    lock = holder / "wake.lock"
    pid = _leave_dead_lock(holder)
    assert cw.read(holder) is None
    _once_during_the_mark_write(monkeypatch, lock.unlink)

    got = cw.reap_dead_lock(lock, "t", found_by=cw.FOUND_BY_ROUTING, now=1000)

    assert got is None
    assert not lock.exists()
    assert cw.read(holder) == cw.Wait(
        started_at=1000, pid=pid, found_by=cw.FOUND_BY_ROUTING, logged=False
    )
    assert _recovered(track_dir) == []
