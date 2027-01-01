# @scry.entry
# id: code.test-inbox-unfinished-files~7003cf4c
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:inbox", "inbox",
#        "topic:dispatch", "dispatch", "topic:routing", "routing",
#        "topic:tests", "tests", "unfinished-inbox-file", "pytest"]
# summary: >
#   Tests for the unfinished-inbox-file rule (agent/runtime/inbox_ready.py)
#   at every reader of an inbox. An empty .md file is not routed by
#   _route_inbox, not consumed by the BOOT sweep, not planned, and counts
#   as neither wake signal nor backlog. A file created empty and filled
#   later is routed once, on the pass after it is filled. A file with an
#   opened, unclosed frontmatter block is held for QUIET_SECS and then
#   delivered as it is. A non-empty file with no frontmatter is delivered
#   at once. An empty file 10 minutes old is logged once in the tick log and
#   listed by reflect doctor. Also: test_empty_file_not_routed,
#   test_frontmatter_file_routed, test_incomplete_file_completion,
#   0-byte inbox file, create-then-fill, two-step write, backlog override,
#   _dp_inbox_unread, _sweep_inbox_to_followup, note_stale_unfinished.
# rationale: >
#   Guards the 2026-12-17 defect: the dispatcher routed a 0-byte inbox
#   file one second after its sender created it, and the wake got a
#   directive with no body.
# applies: >
#   changing inbox routing, changing the BOOT inbox sweep, changing
#   backlog or wake-signal counting, adding a reader of an inbox directory
# seeded_questions:
#   - "Is an empty inbox file routed?"
#   - "test for create-then-fill inbox message"
#   - "unfinished inbox file backlog test"
# @scry.entry.end
"""The unfinished-inbox-file rule, at every reader of an inbox."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from agent.lib import tick
from agent.runtime import dispatch, inbox_ready, wake
from agent.runtime.dispatch import _collect_inbox_items, _route_inbox

MSG = "---\nfrom: test\nto: test-track\nkind: request\nsubject: s\n---\nbody\n"

# Patch through the function's own globals: other test modules reload
# agent.runtime.wake (see test_backlog_override_instance_scope.py).
_G = wake._sweep_inbox_to_followup.__globals__


def _track(tmp_path: Path) -> Path:
    track = tmp_path / "agent" / "runtime" / "tracks" / "test-track"
    (track / "inbox").mkdir(parents=True)
    (track / ".instances").mkdir()
    return track


def _age(path: Path, seconds: float) -> None:
    """Set `path`'s modification time `seconds` into the past."""
    t = time.time() - seconds
    os.utime(path, (t, t))


def _busy(track: Path, n: int) -> None:
    """Make instance n look like it is running (live PID in its lock)."""
    lock = track / "wake.lock" if n == 0 else track / ".instances" / str(n) / "wake.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(str(os.getpid()))


def _routed(track: Path, name: str) -> list[Path]:
    """Every place a routed copy of `name` could be."""
    places = [track / "inbox" / ".routing-n0" / name]
    places += [p / "inbox" / name for p in (track / ".instances").iterdir() if p.is_dir()]
    return [p for p in places if p.exists()]


def _wake_as(monkeypatch, track: Path, instance: int) -> Path:
    own = track if instance == 0 else track / ".instances" / str(instance)
    (own / "inbox").mkdir(parents=True, exist_ok=True)
    monkeypatch.setitem(_G, "REFLECT_INSTANCE", instance)
    monkeypatch.setitem(_G, "REFLECT_TRACK", "test-track")
    monkeypatch.setitem(_G, "TRACK_DIR", track)
    monkeypatch.setitem(_G, "INSTANCE_DIR", own)
    return own


# ---------------------------------------------------------------------------
# The rule itself
# ---------------------------------------------------------------------------

class TestRule:
    def test_zero_bytes_is_unfinished(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.touch()
        assert inbox_ready.unfinished_reason(f) == inbox_ready.EMPTY

    def test_whitespace_only_is_unfinished(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.write_text("\n  \n")
        assert inbox_ready.unfinished_reason(f) == inbox_ready.EMPTY

    def test_empty_stays_unfinished_however_old(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.touch()
        _age(f, 86400)
        assert inbox_ready.is_unfinished(f)

    def test_complete_frontmatter_is_finished_at_once(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.write_text(MSG)
        assert inbox_ready.unfinished_reason(f) is None

    def test_open_frontmatter_is_unfinished(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.write_text("---\nfrom: test\nto: test-track\n")
        assert inbox_ready.unfinished_reason(f) == inbox_ready.OPEN_FRONTMATTER

    def test_open_frontmatter_is_delivered_after_the_quiet_time(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.write_text("---\nfrom: test\n\nbody with a broken block\n")
        _age(f, inbox_ready.QUIET_SECS + 1)
        assert inbox_ready.unfinished_reason(f) is None

    def test_no_frontmatter_is_finished_at_once(self, tmp_path: Path):
        f = tmp_path / "m.md"
        f.write_text("please do the thing\n")
        assert inbox_ready.unfinished_reason(f) is None

    def test_missing_file_is_left_to_the_caller(self, tmp_path: Path):
        assert inbox_ready.unfinished_reason(tmp_path / "gone.md") is None

    def test_ready_md_files_skips_unfinished_and_other_types(self, tmp_path: Path):
        (tmp_path / "a.md").write_text(MSG)
        (tmp_path / "b.md").touch()
        (tmp_path / "shot.png").write_bytes(b"")
        assert [p.name for p in inbox_ready.ready_md_files(tmp_path)] == ["a.md"]
        assert inbox_ready.has_ready_md(tmp_path)


# ---------------------------------------------------------------------------
# Dispatcher: routing and planning
# ---------------------------------------------------------------------------

class TestRouting:
    def test_empty_file_not_routed(self, tmp_path: Path):
        track = _track(tmp_path)
        f = track / "inbox" / "2026-12-17T07-06-48Z-urgent.md"
        f.touch()
        routed = _route_inbox(track, 3)
        assert f.exists(), "the empty file stays in the shared inbox"
        assert not routed
        assert _routed(track, f.name) == []
        assert not (track / "inbox" / ".routing-hold" / f.name).exists()
        assert not (track / ".instances" / ".routing-log.jsonl").exists()

    def test_frontmatter_file_routed(self, tmp_path: Path):
        track = _track(tmp_path)
        _busy(track, 0)
        f = track / "inbox" / "2026-12-17T07-06-48Z-urgent.md"
        f.write_text(MSG)
        routed = _route_inbox(track, 3)
        assert routed == {1}
        assert not f.exists()
        assert (track / ".instances" / "1" / "inbox" / f.name).read_text() == MSG

    def test_incomplete_file_completion(self, tmp_path: Path):
        """Created empty, filled later: routed once, on the pass after."""
        track = _track(tmp_path)
        _busy(track, 0)
        f = track / "inbox" / "2026-12-17T07-06-48Z-urgent.md"
        f.touch()
        assert not _route_inbox(track, 3)
        assert not _route_inbox(track, 3)
        assert _routed(track, f.name) == []

        f.write_text(MSG)  # the sender's second step
        assert _route_inbox(track, 3) == {1}
        copies = _routed(track, f.name)
        assert len(copies) == 1
        assert copies[0].read_text() == MSG, "delivered whole"
        assert not f.exists()

        assert not _route_inbox(track, 3)  # nothing left to deliver again
        log = (track / ".instances" / ".routing-log.jsonl").read_text().splitlines()
        assert len(log) == 1
        assert json.loads(log[0])["msg_id"] == f.stem

    def test_empty_file_does_not_hold_back_other_mail(self, tmp_path: Path):
        track = _track(tmp_path)
        _busy(track, 0)
        (track / "inbox" / "a-empty.md").touch()
        (track / "inbox" / "b-real.md").write_text(MSG)
        assert _route_inbox(track, 3) == {1}
        assert (track / "inbox" / "a-empty.md").exists()
        assert (track / ".instances" / "1" / "inbox" / "b-real.md").exists()

    def test_plain_file_without_frontmatter_is_routed_at_once(self, tmp_path: Path):
        track = _track(tmp_path)
        _busy(track, 0)
        f = track / "inbox" / "note.md"
        f.write_text("no frontmatter, written by hand\n")
        assert _route_inbox(track, 3) == {1}
        assert not f.exists()

    def test_half_written_frontmatter_is_routed_once_closed(self, tmp_path: Path):
        track = _track(tmp_path)
        _busy(track, 0)
        f = track / "inbox" / "m.md"
        f.write_text("---\nfrom: test\n")
        assert not _route_inbox(track, 3)
        assert f.exists()
        f.write_text(MSG)
        assert _route_inbox(track, 3) == {1}
        assert _routed(track, f.name)[0].read_text() == MSG

    def test_non_md_file_is_untouched(self, tmp_path: Path):
        track = _track(tmp_path)
        shot = track / "inbox" / "screenshot.png"
        shot.write_bytes(b"")
        _route_inbox(track, 3)
        assert shot.exists()

    def test_empty_file_in_instance_inbox_does_not_block_the_slot(self, tmp_path: Path):
        track = _track(tmp_path)
        stray = track / ".instances" / "1" / "inbox" / "stray.md"
        stray.parent.mkdir(parents=True)
        stray.touch()
        assert not dispatch._has_pending_inbox(track, 1)
        assert not dispatch._instance_has_signal(track, 1)

    def test_planning_pass_skips_an_empty_file(self, tmp_path: Path):
        track = _track(tmp_path)
        (track / "inbox" / "a-empty.md").touch()
        (track / "inbox" / "b-real.md").write_text(MSG)
        items = _collect_inbox_items(track / "inbox")
        assert [Path(i.path).name for i in items] == ["b-real.md"]


# ---------------------------------------------------------------------------
# Wake signal (agent/lib/tick.py)
# ---------------------------------------------------------------------------

class TestWakeSignal:
    def test_empty_file_is_no_signal(self, tmp_path: Path):
        inbox = tmp_path / "inbox"
        inbox.mkdir()
        (inbox / "m.md").touch()
        assert not tick._dp_inbox_unread(inbox)
        assert tick._inbox_signal(inbox, 0) == ""

    def test_filled_file_is_a_signal(self, tmp_path: Path):
        inbox = tmp_path / "inbox"
        inbox.mkdir()
        (inbox / "m.md").touch()
        (inbox / "m.md").write_text(MSG)
        assert tick._dp_inbox_unread(inbox)
        assert tick._inbox_signal(inbox, 0) != ""


# ---------------------------------------------------------------------------
# Wake: BOOT sweep and backlog
# ---------------------------------------------------------------------------

class TestBootSweep:
    @pytest.mark.parametrize("instance", [0, 2])
    def test_empty_file_is_not_consumed(self, tmp_path: Path, monkeypatch, instance):
        track = _track(tmp_path)
        own = _wake_as(monkeypatch, track, instance)
        f = own / "inbox" / "2026-12-17T07-06-48Z-urgent.md"
        f.touch()
        assert wake._sweep_inbox_to_followup("w") == []
        assert f.exists()
        assert list((own / "followup").glob("*.md")) == []
        assert not (own / "inbox" / ".consumed" / f.name).exists()

    def test_filled_file_is_consumed_once_with_its_body(self, tmp_path: Path, monkeypatch):
        track = _track(tmp_path)
        own = _wake_as(monkeypatch, track, 0)
        f = own / "inbox" / "2026-12-17T07-06-48Z-urgent.md"
        f.touch()
        assert wake._sweep_inbox_to_followup("w1") == []
        f.write_text(MSG)
        assert wake._sweep_inbox_to_followup("w2") == [f.stem]
        followups = list((own / "followup").glob("*.md"))
        assert len(followups) == 1
        assert "body" in followups[0].read_text()
        assert wake._sweep_inbox_to_followup("w3") == []

    def test_empty_file_in_routing_n0_is_not_consumed(self, tmp_path: Path, monkeypatch):
        track = _track(tmp_path)
        _wake_as(monkeypatch, track, 0)
        n0 = track / "inbox" / ".routing-n0"
        n0.mkdir()
        (n0 / "a-empty.md").touch()
        (n0 / "b-real.md").write_text(MSG)
        assert wake._sweep_inbox_to_followup("w") == ["b-real"]
        assert (n0 / "a-empty.md").exists()


class TestBacklog:
    @pytest.mark.parametrize("instance", [0, 2])
    def test_unfinished_file_is_not_backlog(self, tmp_path: Path, monkeypatch, instance):
        track = _track(tmp_path)
        own = _wake_as(monkeypatch, track, instance)
        monkeypatch.setitem(_G, "NEXT_WAKE_BY", own / "next-wake-by.timestamp")
        (own / "inbox" / "m.md").touch()
        assert wake._count_backlog(own) == (0, 0)
        assert wake._count_remaining_work() == 0
        assert wake._count_unread_inbox() == 0
        assert wake._apply_backlog_override() is False
        assert not (own / "next-wake-by.timestamp").exists()

    def test_finished_file_is_backlog(self, tmp_path: Path, monkeypatch):
        track = _track(tmp_path)
        own = _wake_as(monkeypatch, track, 2)
        (own / "inbox" / "m.md").write_text(MSG)
        assert wake._count_backlog(own) == (1, 0)
        assert wake._count_unread_inbox() == 1


# ---------------------------------------------------------------------------
# A file that stays unfinished is not silent
# ---------------------------------------------------------------------------

class TestStaleNotice:
    def test_logged_once_after_ten_minutes(self, tmp_path: Path):
        track = _track(tmp_path)
        f = track / "inbox" / "m.md"
        f.touch()
        log, state = tmp_path / "tick.log", tmp_path / "tick.unfinished.json"

        assert inbox_ready.note_stale_unfinished(track, log, state) == []
        assert not log.exists(), "a young file is not reported"

        _age(f, inbox_ready.STALE_SECS + 5)
        lines = inbox_ready.note_stale_unfinished(track, log, state)
        assert len(lines) == 1
        assert "unfinished inbox file not delivered: inbox/m.md" in lines[0]
        assert lines[0].startswith("[test-track]")

        for _ in range(3):  # later ticks
            assert inbox_ready.note_stale_unfinished(track, log, state) == []
        assert log.read_text().count("unfinished inbox file") == 1

    def test_state_is_cleared_when_the_file_is_filled(self, tmp_path: Path):
        track = _track(tmp_path)
        f = track / "inbox" / "m.md"
        f.touch()
        _age(f, inbox_ready.STALE_SECS + 5)
        log, state = tmp_path / "tick.log", tmp_path / "tick.unfinished.json"
        inbox_ready.note_stale_unfinished(track, log, state)
        assert state.exists()
        f.write_text(MSG)
        assert inbox_ready.note_stale_unfinished(track, log, state) == []
        assert not state.exists()

    def test_instance_and_n0_inboxes_are_scanned(self, tmp_path: Path):
        track = _track(tmp_path)
        for d in (track / "inbox" / ".routing-n0", track / ".instances" / "3" / "inbox"):
            d.mkdir(parents=True)
            (d / "m.md").touch()
            _age(d / "m.md", inbox_ready.STALE_SECS + 5)
        found = [str(p.relative_to(track)) for p, _, _ in inbox_ready.stale_unfinished(track)]
        assert found == ["inbox/.routing-n0/m.md", ".instances/3/inbox/m.md"]

    def test_doctor_lists_it(self, tmp_path: Path):
        from agent.cli.doctor import _check_unfinished_inbox_files

        track = _track(tmp_path)
        tracks_dir = track.parent
        ok = _check_unfinished_inbox_files(tracks_dir)
        assert ok["check"] == "unfinished-inbox-files"
        assert ok["status"] == "PASS"

        f = track / "inbox" / "m.md"
        f.touch()
        assert _check_unfinished_inbox_files(tracks_dir)["status"] == "PASS"

        _age(f, inbox_ready.STALE_SECS + 5)
        warn = _check_unfinished_inbox_files(tracks_dir)
        assert warn["status"] == "WARN"
        assert "test-track/inbox/m.md" in warn["message"]


# ---------------------------------------------------------------------------
# A sender's temporary file is not a message
# ---------------------------------------------------------------------------

def test_temporary_file_of_a_send_is_not_counted_routed_or_consumed(
    tmp_path: Path, monkeypatch
):
    """`.<name>.md.tmp` holds a whole message until the sender renames it
    (code.inbox-write~10af183a)."""
    track = _track(tmp_path)
    own = _wake_as(monkeypatch, track, 0)
    tmp = own / "inbox" / ".2026-12-25T04-00-00Z-x.md.123-abcd.tmp"
    tmp.write_text(MSG)
    assert inbox_ready.ready_md_files(own / "inbox") == []
    assert not inbox_ready.has_ready_md(own / "inbox")
    assert wake._count_backlog(own) == (0, 0)
    assert wake._count_unread_inbox() == 0
    assert _collect_inbox_items(own / "inbox") == []
    assert not _route_inbox(track, 3)
    assert wake._sweep_inbox_to_followup("w") == []
    assert tmp.read_text() == MSG
    assert _routed(track, tmp.name) == []


def test_a_message_rewritten_after_it_was_read_is_read_again(tmp_path, monkeypatch):
    """2026-12-27: a body written to the path of a message already read
    stayed unread mail for ever, and no sweep took it."""
    track = _track(tmp_path)
    own = _wake_as(monkeypatch, track, 0)
    folder = own / "inbox" / ".routing-n0"
    (folder / ".consumed").mkdir(parents=True)
    (folder / ".consumed" / "msg.md").write_text(MSG)
    (folder / "msg.md").write_text(MSG + "the body, written later\n")
    (folder / ".consumed" / "same.md").write_text(MSG)
    (folder / "same.md").write_text(MSG)

    taken = wake._sweep_inbox_to_followup()

    assert taken == ["msg-rewritten"]
    assert not list(folder.glob("*.md"))
    assert (folder / ".consumed" / "msg.md").read_text() == MSG
    assert "written later" in (folder / ".consumed" / "msg-rewritten.md").read_text()
    followups = [p.name for p in (own / "followup").glob("*.md")]
    assert len(followups) == 1 and followups[0].endswith("-msg-rewritten.md")

