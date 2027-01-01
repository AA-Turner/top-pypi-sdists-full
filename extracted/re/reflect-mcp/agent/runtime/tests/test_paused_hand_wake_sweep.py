# @scry.entry
# id: code.test-paused-hand-wake-sweep~23b7258c
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:inbox", "inbox",
#        "topic:wake-lifecycle", "wake-lifecycle", "topic:tests", "tests",
#        "topic:paused-track", "paused-track", "manual-flag",
#        "routing-n0", "inbox-sweep", "pytest"]
# summary: >
#   Tests for instance 0's BOOT inbox sweep (_sweep_inbox_to_followup in
#   agent/runtime/wake.py) on a paused track. A paused track carries
#   manual.flag (or the legacy disabled.flag) and gets no routing pass,
#   so nothing fills inbox/.routing-n0/. A wake a person starts by hand
#   reads the mail directly in inbox/ as well as the mail in
#   inbox/.routing-n0/. On a track that is not paused instance 0 still
#   reads only inbox/.routing-n0/; instances 1 and above read only their
#   own inbox. Events are recorded by a stub: no test writes under
#   agent/runtime/events/. Also: hand-started wake reads no mail,
#   reflect wake start paused track, manual.flag mail unread,
#   between-pass arrival, file gone during sweep, architect 5b6e33f3 F7.
# rationale: >
#   Before the fix a wake started by hand on a paused track that had
#   inbox/.routing-n0/ read no mail at all, while the docs say a paused
#   track can be woken by hand to do its work.
# applies: >
#   changing _sweep_inbox_to_followup, changing which folder instance 0
#   reads at BOOT, changing where the dispatcher skips a paused track,
#   debugging mail a hand-started wake did not read
# seeded_questions:
#   - "Does a wake started by hand on a paused track read its mail?"
#   - "Why did reflect wake start read no inbox mail on a paused track?"
#   - "paused track routing-n0 inbox sweep test"
#   - "manual.flag hand wake unread mail"
# @scry.entry.end
"""Instance 0's BOOT sweep on a paused track reads the mail in inbox/."""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.events as events_mod
from agent.runtime import wake

# Patch through the function's own globals: other test modules reload
# agent.runtime.wake (see test_backlog_override_instance_scope.py).
_G = wake._sweep_inbox_to_followup.__globals__


def _msg(kind: str = "request", body: str = "hello body") -> str:
    return (
        "---\nschema_version: 1\n"
        "id: 11111111-1111-4111-8111-111111111111\n"
        "from: originator\nto: test-track\n"
        "at: 2026-12-17T14-50-00Z\n"
        f"kind: {kind}\nsubject: \"hello\"\n---\n\n{body}\n"
    )


def _track(tmp_path: Path, *, paused: bool, routed: bool,
           flag: str = "manual.flag") -> Path:
    track = tmp_path / "agent" / "runtime" / "tracks" / "test-track"
    (track / "inbox").mkdir(parents=True)
    if paused:
        (track / flag).touch()
    if routed:
        (track / "inbox" / ".routing-n0").mkdir()
    return track


def _wake_as(monkeypatch, track: Path, instance: int) -> Path:
    own = track if instance == 0 else track / ".instances" / str(instance)
    (own / "inbox").mkdir(parents=True, exist_ok=True)
    monkeypatch.setitem(_G, "REFLECT_INSTANCE", instance)
    monkeypatch.setitem(_G, "REFLECT_TRACK", "test-track")
    monkeypatch.setitem(_G, "TRACK_DIR", track)
    monkeypatch.setitem(_G, "INSTANCE_DIR", own)
    return own


@pytest.fixture(autouse=True)
def events(monkeypatch) -> list[dict]:
    """Record inbox.consumed events instead of writing them.

    The sweep imports emit_inbox_consumed from agent.runtime.events at
    call time, and that writer's default folder is the checkout's own
    agent/runtime/events/. No test here may write there.
    """
    seen: list[dict] = []

    def _record(track, consumed_path, wake_id, source, **_kw):
        seen.append({"track": track, "path": Path(consumed_path),
                     "wake_id": wake_id, "source": source})
        return "evt_test"

    monkeypatch.setattr(events_mod, "emit_inbox_consumed", _record)
    return seen


def _followups(own: Path) -> list[Path]:
    return sorted((own / "followup").glob("*.md"))


class TestPausedTrackInstanceZero:
    def test_paused_with_routing_folder_reads_mail_in_inbox(
        self, tmp_path: Path, monkeypatch, events
    ):
        track = _track(tmp_path, paused=True, routed=True)
        _wake_as(monkeypatch, track, 0)
        f = track / "inbox" / "2026-12-17T14-50-00Z-hello.md"
        f.write_text(_msg())

        got = wake._sweep_inbox_to_followup("w1")

        assert got == [f.stem]
        assert not f.exists()
        assert (track / "inbox" / ".consumed" / f.name).is_file()
        followups = _followups(track)
        assert len(followups) == 1
        assert "hello body" in followups[0].read_text()
        assert [e["path"] for e in events] == [
            track / "inbox" / ".consumed" / f.name
        ]
        assert events[0]["wake_id"] == "w1"

    def test_paused_reads_inbox_and_routing_folder(
        self, tmp_path: Path, monkeypatch, events
    ):
        track = _track(tmp_path, paused=True, routed=True)
        _wake_as(monkeypatch, track, 0)
        n0 = track / "inbox" / ".routing-n0"
        routed = n0 / "2026-12-17T14-40-00Z-routed.md"
        direct = track / "inbox" / "2026-12-17T14-50-00Z-direct.md"
        routed.write_text(_msg(body="routed body"))
        direct.write_text(_msg(body="direct body"))

        got = wake._sweep_inbox_to_followup("w1")

        assert got == [routed.stem, direct.stem]
        assert (n0 / ".consumed" / routed.name).is_file()
        assert (track / "inbox" / ".consumed" / direct.name).is_file()
        texts = "".join(p.read_text() for p in _followups(track))
        assert "routed body" in texts and "direct body" in texts
        assert len(_followups(track)) == 2
        assert len(events) == 2

    def test_paused_without_routing_folder_reads_as_before(
        self, tmp_path: Path, monkeypatch, events
    ):
        track = _track(tmp_path, paused=True, routed=False)
        _wake_as(monkeypatch, track, 0)
        f = track / "inbox" / "2026-12-17T14-50-00Z-hello.md"
        f.write_text(_msg())

        assert wake._sweep_inbox_to_followup("w1") == [f.stem]
        assert (track / "inbox" / ".consumed" / f.name).is_file()
        assert len(_followups(track)) == 1

    def test_legacy_disabled_flag_counts_as_paused(
        self, tmp_path: Path, monkeypatch
    ):
        track = _track(tmp_path, paused=True, routed=True,
                       flag="disabled.flag")
        _wake_as(monkeypatch, track, 0)
        f = track / "inbox" / "2026-12-17T14-50-00Z-hello.md"
        f.write_text(_msg())

        assert wake._sweep_inbox_to_followup("w1") == [f.stem]

    def test_broadcast_is_consumed_without_a_followup(
        self, tmp_path: Path, monkeypatch, events
    ):
        track = _track(tmp_path, paused=True, routed=True)
        _wake_as(monkeypatch, track, 0)
        f = track / "inbox" / "2026-12-17T14-50-00Z-note.md"
        f.write_text(_msg(kind="broadcast"))

        assert wake._sweep_inbox_to_followup("w1") == [f.stem]
        assert _followups(track) == []
        assert (track / "inbox" / ".consumed" / f.name).is_file()
        assert len(events) == 1

    def test_unfinished_file_is_left_in_inbox(
        self, tmp_path: Path, monkeypatch, events
    ):
        track = _track(tmp_path, paused=True, routed=True)
        _wake_as(monkeypatch, track, 0)
        f = track / "inbox" / "2026-12-17T14-50-00Z-empty.md"
        f.touch()

        assert wake._sweep_inbox_to_followup("w1") == []
        assert f.exists()
        assert _followups(track) == []
        assert events == []

    def test_second_sweep_reads_nothing_again(
        self, tmp_path: Path, monkeypatch
    ):
        track = _track(tmp_path, paused=True, routed=True)
        _wake_as(monkeypatch, track, 0)
        f = track / "inbox" / "2026-12-17T14-50-00Z-hello.md"
        f.write_text(_msg())

        assert wake._sweep_inbox_to_followup("w1") == [f.stem]
        assert wake._sweep_inbox_to_followup("w2") == []
        assert len(_followups(track)) == 1

    def test_file_moved_away_after_listing_is_skipped(
        self, tmp_path: Path, monkeypatch, events, capsys
    ):
        """The pause is lifted while the wake boots and the routing pass
        moves a file the sweep has listed: the sweep skips it."""
        track = _track(tmp_path, paused=True, routed=True)
        _wake_as(monkeypatch, track, 0)
        a = track / "inbox" / "2026-12-17T14-50-00Z-a.md"
        b = track / "inbox" / "2026-12-17T14-51-00Z-b.md"
        a.write_text(_msg(body="a body"))
        b.write_text(_msg(body="b body"))
        elsewhere = track / ".instances" / "1" / "inbox"
        elsewhere.mkdir(parents=True)

        def _record_and_route(**kw):
            events.append({"path": Path(kw["consumed_path"])})
            if b.exists():
                b.rename(elsewhere / b.name)
            return "evt_test"

        monkeypatch.setattr(events_mod, "emit_inbox_consumed", _record_and_route)

        got = wake._sweep_inbox_to_followup("w1")

        assert got == [a.stem]
        assert len(events) == 1
        assert (elsewhere / b.name).is_file()
        assert len(_followups(track)) == 1
        assert "a body" in _followups(track)[0].read_text()
        assert "failed" not in capsys.readouterr().err


class TestTrackThatIsNotPaused:
    def test_instance_zero_reads_only_the_routing_folder(
        self, tmp_path: Path, monkeypatch, events
    ):
        track = _track(tmp_path, paused=False, routed=True)
        _wake_as(monkeypatch, track, 0)
        n0 = track / "inbox" / ".routing-n0"
        routed = n0 / "2026-12-17T14-40-00Z-routed.md"
        between = track / "inbox" / "2026-12-17T14-50-00Z-between.md"
        routed.write_text(_msg())
        between.write_text(_msg())

        assert wake._sweep_inbox_to_followup("w1") == [routed.stem]
        assert between.exists()
        assert not (track / "inbox" / ".consumed" / between.name).exists()
        assert len(_followups(track)) == 1
        assert len(events) == 1


class TestInstancesAboveZero:
    @pytest.mark.parametrize("paused", [True, False])
    def test_instance_reads_only_its_own_inbox(
        self, tmp_path: Path, monkeypatch, events, paused
    ):
        track = _track(tmp_path, paused=paused, routed=True)
        own = _wake_as(monkeypatch, track, 2)
        mine = own / "inbox" / "2026-12-17T14-45-00Z-mine.md"
        track_mail = track / "inbox" / "2026-12-17T14-50-00Z-track.md"
        routed = track / "inbox" / ".routing-n0" / "2026-12-17T14-40-00Z-n0.md"
        for p in (mine, track_mail, routed):
            p.write_text(_msg())

        assert wake._sweep_inbox_to_followup("w1") == [mine.stem]
        assert track_mail.exists()
        assert routed.exists()
        assert len(_followups(own)) == 1
        assert not (track / "followup").exists() or _followups(track) == []
