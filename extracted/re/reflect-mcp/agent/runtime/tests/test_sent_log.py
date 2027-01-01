# @scry.entry
# id: code.test-sent-log-reply-to-sent~3f5ab467
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:dispatch", "dispatch",
#        "topic:routing", "routing", "topic:instances", "instances",
#        "topic:sent-log", "sent-log", "topic:tests", "tests",
#        "reply-to-sent", "pytest"]
# summary: >
#   Tests for the sent log and dispatcher routing rule 2 as amended
#   2026-12-17 (design.synthetic-track-instances~e05399ab, "Rule 2 in
#   full"). send_to_track appends one line to the sending track's
#   .instances/.sent-log.jsonl only inside a wake and only for the
#   wake's own track; _pick_instance routes a reply to the instance
#   that sent the message it answers (reason reply-to-sent), busy or
#   not, n=0 included; the routing log wins when both logs hold the id;
#   a trailing .md is removed; an incoming readback skips the sent log.
#   Also: test_sent_log, record_send, find_sender_instance, strip_md,
#   reply routed to idle instance regression, whole-file lookup,
#   unwritable sent log, concurrent appends.
# rationale: >
#   Guards the acceptance lines of the architect's build directive
#   1f49e14a (2026-12-17): without these, a reply to a readback, request
#   or report can go back to being routed to any idle instance.
# applies: >
#   changing agent/runtime/sent_log.py, changing rule 2 of _pick_instance,
#   changing send_to_track, debugging reply-to-sent routing
# seeded_questions:
#   - "Which test covers reply-to-sent routing?"
#   - "sent log tests"
#   - "Does a send outside a wake write to the sent log?"
# @scry.entry.end

"""The sent log and routing rule 2's second lookup.

Acceptance lines 1 to 9 of the build directive map to the tests named
in each class docstring.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import pytest

from agent.cli.ops.track import send_to_track
from agent.runtime import events as _events
from agent.runtime import sent_log
from agent.runtime.dispatch import _pick_instance, _route_inbox

SENDER = "reflect-worker"
SENT_UUID = "5210eb15-440c-4c24-989c-30312be96264"
SENT_STEM = "2026-12-17T08-20-03Z-readback-react-migration-nv2"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def tracks(tmp_path: Path, monkeypatch) -> Path:
    """A tracks dir with a sender and a recipient, and no wake environment."""
    for var in ("REFLECT_WAKE_ID", "REFLECT_TRACK", "REFLECT_INSTANCE"):
        monkeypatch.delenv(var, raising=False)
    # send_to_track emits an event under the project root; keep it in tmp.
    monkeypatch.setenv("REFLECT_PROJECT", str(tmp_path / "project"))
    saved_root = _events._DEFAULT_RUNTIME_ROOT
    td = tmp_path / "tracks"
    (td / SENDER).mkdir(parents=True)
    (td / "architect").mkdir()
    (td / "originator").mkdir()
    yield td
    _events._DEFAULT_RUNTIME_ROOT = saved_root


def _in_wake(monkeypatch, instance: int, track: str = SENDER) -> None:
    monkeypatch.setenv("REFLECT_WAKE_ID", f"2026-12-17T08-00-00Z_{track}_n{instance:03d}")
    monkeypatch.setenv("REFLECT_TRACK", track)
    monkeypatch.setenv("REFLECT_INSTANCE", str(instance))


def _sent_lines(td: Path, track: str = SENDER) -> list[dict]:
    path = sent_log.sent_log_path(td / track)
    if not path.is_file():
        return []
    return [json.loads(ln) for ln in path.read_text().splitlines()]


def _make_track(tmp_path: Path) -> Path:
    track = tmp_path / "test-track"
    (track / ".instances").mkdir(parents=True)
    return track


def _make_lock(track: Path, n: int) -> None:
    """Mark instance n busy: a wake.lock holding a live PID."""
    if n == 0:
        lock = track / "wake.lock"
    else:
        inst = track / ".instances" / str(n)
        inst.mkdir(parents=True, exist_ok=True)
        lock = inst / "wake.lock"
    lock.write_text(str(os.getpid()))


def _routing_log(track: Path) -> Path:
    return track / ".instances" / ".routing-log.jsonl"


def _write_sent(track: Path, instance: int, **over) -> None:
    entry = {
        "at": "2026-12-17T08:20:03Z",
        "id": SENT_UUID,
        "msg_id": SENT_STEM,
        "instance": instance,
        "to": "architect",
        "kind": "readback",
    }
    entry.update(over)
    path = sent_log.sent_log_path(track)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, separators=(",", ":")) + "\n")


def _pick(track: Path, fm: dict, body: str = "reply body", max_instances: int = 8):
    return _pick_instance(
        "2026-12-17T08-23-00Z-the-reply", fm, body, track, max_instances,
        _routing_log(track), set(),
    )


# ---------------------------------------------------------------------------
# Writing: send_to_track
# ---------------------------------------------------------------------------

class TestSendAppends:
    """Acceptance 1, 2, 8 and 9."""

    def test_send_inside_wake_appends_one_line(self, tracks, monkeypatch):
        """Acceptance 1: instance 5 leaves one line with the six fields."""
        _in_wake(monkeypatch, 5)
        r = send_to_track(
            "architect", "body\n", tracks_dir=tracks, sender=SENDER,
            kind="readback", subject="Readback: some directive",
        )
        assert r["ok"], r
        lines = _sent_lines(tracks)
        assert len(lines) == 1
        line = lines[0]
        sent_file = Path(r["inbox_path"])
        assert set(line) == {"at", "id", "msg_id", "instance", "to", "kind"}
        assert line["instance"] == 5
        assert line["to"] == "architect"
        assert line["kind"] == "readback"
        assert line["msg_id"] == sent_file.stem
        assert f"id: {line['id']}\n" in sent_file.read_text()
        assert line["at"].endswith("Z") and ":" in line["at"]

    def test_send_inside_wake_records_in_reply_to(self, tracks, monkeypatch):
        """Acceptance 1: in_reply_to is present only when the message had one."""
        _in_wake(monkeypatch, 5)
        directive = "9057908e-c226-419d-8ff8-a59dabba1ce0"
        r = send_to_track(
            "architect", "body\n", tracks_dir=tracks, sender=SENDER,
            kind="readback", subject="Readback: with a reply id",
            in_reply_to=directive,
        )
        assert r["ok"], r
        lines = _sent_lines(tracks)
        assert len(lines) == 1
        assert lines[0]["in_reply_to"] == directive

    def test_send_as_instance_0_records_instance_0(self, tracks, monkeypatch):
        _in_wake(monkeypatch, 0)
        monkeypatch.delenv("REFLECT_INSTANCE")  # n=0 wakes may not set it
        r = send_to_track(
            "architect", "body\n", tracks_dir=tracks, sender=SENDER,
            kind="broadcast", subject="From instance zero",
        )
        assert r["ok"], r
        assert [ln["instance"] for ln in _sent_lines(tracks)] == [0]

    def test_send_as_originator_appends_nothing(self, tracks, monkeypatch):
        """Acceptance 2: sender originator, even inside a wake."""
        _in_wake(monkeypatch, 5)
        r = send_to_track(
            SENDER, "body\n", tracks_dir=tracks, sender="originator",
            kind="request", subject="From the originator",
        )
        assert r["ok"], r
        assert _sent_lines(tracks) == []
        assert _sent_lines(tracks, "originator") == []

    def test_send_outside_wake_appends_nothing(self, tracks):
        """Acceptance 2: no REFLECT_WAKE_ID (a control session, the CLI by hand)."""
        r = send_to_track(
            "architect", "body\n", tracks_dir=tracks, sender=SENDER,
            kind="report", subject="Sent by hand", summary="Sent by hand.",
        )
        assert r["ok"], r
        assert _sent_lines(tracks) == []

    def test_send_by_other_sender_inside_wake_appends_nothing(
        self, tracks, monkeypatch
    ):
        """The runtime's interrupt requeue (sender 'interrupt') is not a
        send by an instance of the track."""
        _in_wake(monkeypatch, 5)
        r = send_to_track(
            SENDER, "body\n", tracks_dir=tracks, sender="interrupt",
            kind="request", subject="Interrupt that arrived late",
        )
        assert r["ok"], r
        assert _sent_lines(tracks) == []

    def test_unwritable_sent_log_does_not_fail_send(self, tracks, monkeypatch):
        """Acceptance 8: the append fails, the send still succeeds."""
        _in_wake(monkeypatch, 5)
        # A directory where the log file should be: os.open raises.
        sent_log.sent_log_path(tracks / SENDER).mkdir(parents=True)
        r = send_to_track(
            "architect", "body\n", tracks_dir=tracks, sender=SENDER,
            kind="broadcast", subject="Log cannot be written",
        )
        assert r["ok"], r
        assert Path(r["inbox_path"]).is_file()

    def test_send_adds_no_routing_log_line(self, tracks, monkeypatch):
        """Acceptance 9: the routing log keeps one writer, the dispatcher."""
        _in_wake(monkeypatch, 5)
        r = send_to_track(
            "architect", "body\n", tracks_dir=tracks, sender=SENDER,
            kind="broadcast", subject="No routing line",
        )
        assert r["ok"], r
        assert len(_sent_lines(tracks)) == 1
        for track in (SENDER, "architect"):
            assert not (tracks / track / ".instances" / ".routing-log.jsonl").exists()

    def test_concurrent_appends_leave_whole_lines(self, tracks, monkeypatch):
        """Two instances sending at once each leave a whole line."""
        _in_wake(monkeypatch, 5)

        def send(i: int) -> None:
            for j in range(25):
                sent_log.record_send(
                    tracks, sender=SENDER, to="architect", kind="btw",
                    msg_uuid=f"uuid-{i}-{j}", msg_stem=f"stem-{i}-{j}",
                )

        threads = [threading.Thread(target=send, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        lines = _sent_lines(tracks)  # json.loads fails on a torn line
        assert len(lines) == 200
        assert len({ln["id"] for ln in lines}) == 200


# ---------------------------------------------------------------------------
# Reading: rule 2 of _pick_instance
# ---------------------------------------------------------------------------

class TestReplyToSent:
    """Acceptance 3 to 7."""

    def test_reply_to_sent_id_routes_to_busy_instance_5(self, tmp_path):
        """Acceptance 3: instance 5 busy, the others idle."""
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        _make_lock(track, 5)
        n, reason = _pick(track, {"kind": "report", "in_reply_to": SENT_UUID})
        assert (n, reason) == (5, "reply-to-sent")

    def test_reply_to_sent_routes_to_instance_0(self, tmp_path):
        """Acceptance 4: n=0 is a valid target, busy or not."""
        track = _make_track(tmp_path)
        _write_sent(track, 0)
        _make_lock(track, 0)
        n, reason = _pick(track, {"kind": "request", "in_reply_to": SENT_UUID})
        assert (n, reason) == (0, "reply-to-sent")

    @pytest.mark.parametrize("ref", [SENT_STEM, SENT_STEM + ".md"])
    def test_reply_to_sent_matches_msg_id_and_md_suffix(self, tmp_path, ref):
        """Acceptance 5: the file stem, and the file name an email reply carries."""
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        _make_lock(track, 5)
        n, reason = _pick(track, {"kind": "report", "in_reply_to": ref})
        assert (n, reason) == (5, "reply-to-sent")

    def test_routing_log_lookup_strips_md(self, tmp_path):
        """Acceptance 5: the .md case also holds for a routing-log line."""
        track = _make_track(tmp_path)
        stem = "2026-12-17T06-48-50Z-docked-player-continue"
        _routing_log(track).write_text(json.dumps({
            "at": "2026-12-17T06:49:00Z", "msg_id": stem,
            "instance": 3, "reason": "auto",
        }) + "\n")
        _make_lock(track, 3)
        n, reason = _pick(track, {"kind": "report", "in_reply_to": stem + ".md"})
        assert (n, reason) == (3, "reply-sticky")

    def test_id_in_both_logs_routing_log_decides(self, tmp_path):
        """Acceptance 6: an instance sent a message to its own track."""
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        _routing_log(track).write_text(json.dumps({
            "at": "2026-12-17T08:21:00Z", "msg_id": SENT_STEM, "id": SENT_UUID,
            "instance": 2, "reason": "auto",
        }) + "\n")
        n, reason = _pick(track, {"kind": "report", "in_reply_to": SENT_UUID})
        assert (n, reason) == (2, "reply-sticky")

    def test_incoming_readback_skips_sent_log(self, tmp_path):
        """Acceptance 7: a readback falls to rule 4 when nothing is held."""
        track = _make_track(tmp_path)
        _write_sent(track, 5, kind="request")
        _make_lock(track, 5)
        n, reason = _pick(track, {"kind": "readback", "in_reply_to": SENT_UUID})
        assert reason == "auto"
        assert n == 0

    def test_incoming_readback_still_gets_rule_3(self, tmp_path):
        """Acceptance 7: rule 3 comes before rule 4 for a readback."""
        track = _make_track(tmp_path)
        _write_sent(track, 5, kind="request")
        held = "2026-12-17T08-00-00Z-held-directive"
        fup_dir = track / ".instances" / "2" / "followup"
        fup_dir.mkdir(parents=True)
        (fup_dir / f"{held}.md").write_text("open followup")
        n, reason = _pick(
            track, {"kind": "readback", "in_reply_to": SENT_UUID},
            body=f"about {held}",
        )
        assert (n, reason) == (2, "held-work-ref")

    def test_incoming_readback_still_gets_routing_log(self, tmp_path):
        track = _make_track(tmp_path)
        _routing_log(track).write_text(json.dumps({
            "at": "2026-12-17T08:21:00Z", "msg_id": "m", "id": SENT_UUID,
            "instance": 4, "reason": "auto",
        }) + "\n")
        n, reason = _pick(track, {"kind": "readback", "in_reply_to": SENT_UUID})
        assert (n, reason) == (4, "reply-sticky")

    def test_unknown_id_falls_through_to_auto(self, tmp_path):
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        n, reason = _pick(track, {"kind": "report", "in_reply_to": "not-there"})
        assert (n, reason) == (0, "auto")

    def test_lookup_reads_whole_file_and_skips_bad_lines(self, tmp_path):
        """The match is 3000 lines from the end, past a line that does not parse."""
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        path = sent_log.sent_log_path(track)
        with open(path, "a", encoding="utf-8") as f:
            f.write("{not json\n")
            f.write("[1, 2]\n")
            for i in range(3000):
                f.write(json.dumps({
                    "at": "2026-12-17T09:00:00Z", "id": f"other-{i}",
                    "msg_id": f"other-stem-{i}", "instance": 1,
                    "to": "architect", "kind": "btw",
                }) + "\n")
        assert sent_log.find_sender_instance(path, SENT_UUID) == 5

    def test_last_matching_line_decides(self, tmp_path):
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        _write_sent(track, 7)
        path = sent_log.sent_log_path(track)
        assert sent_log.find_sender_instance(path, SENT_UUID) == 7


# ---------------------------------------------------------------------------
# _route_inbox: the message is moved and the routing log names the reason
# ---------------------------------------------------------------------------

class TestRouteInboxReplyToSent:
    def _drop_reply(self, track: Path, in_reply_to: str) -> Path:
        inbox = track / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        msg = inbox / "2026-12-17T08-23-00Z-answer-to-the-readback.md"
        msg.write_text(
            "---\nschema_version: 1\n"
            "id: 11111111-2222-4333-8444-555555555555\n"
            "from: architect\nto: test-track\nat: 2026-12-17T08-23-00Z\n"
            "kind: request\nsubject: Answer to the readback\n"
            f"in_reply_to: {in_reply_to}\n---\n\nOne more test to add.\n"
        )
        return msg

    def test_reply_lands_in_busy_senders_inbox(self, tmp_path):
        track = _make_track(tmp_path)
        _write_sent(track, 5)
        _make_lock(track, 5)
        msg = self._drop_reply(track, SENT_UUID)
        routed = _route_inbox(track, 8)
        assert routed == {5}
        assert (track / ".instances" / "5" / "inbox" / msg.name).is_file()
        last = json.loads(_routing_log(track).read_text().splitlines()[-1])
        assert last["instance"] == 5
        assert last["reason"] == "reply-to-sent"
        assert last["in_reply_to"] == SENT_UUID

    def test_reply_lands_with_busy_instance_0(self, tmp_path):
        track = _make_track(tmp_path)
        _write_sent(track, 0)
        _make_lock(track, 0)
        msg = self._drop_reply(track, SENT_STEM + ".md")
        _route_inbox(track, 8)
        assert (track / "inbox" / ".routing-n0" / msg.name).is_file()
        last = json.loads(_routing_log(track).read_text().splitlines()[-1])
        assert (last["instance"], last["reason"]) == (0, "reply-to-sent")
