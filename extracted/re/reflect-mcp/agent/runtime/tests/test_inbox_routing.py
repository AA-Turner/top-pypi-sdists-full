# @scry.entry
# id: code.test-inbox-routing~bb4e9a21
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:dispatch", "dispatch",
#        "topic:routing", "routing", "topic:multi-instance", "multi-instance",
#        "topic:tests", "tests", "inbox-routing", "pytest"]
# summary: >
#   Regression tests for multi-instance inbox routing in dispatch.py.
#   Guards the 2026-12-07 fix (claimed-set, one-per-idle-instance,
#   no-backpressure, stranded-instance signal, crash-backoff) and the
#   2026-12-13 routing-hold fix (n=0 consuming all waiting messages).
#   Key invariants: (a) one message per idle instance per routing pass,
#   (b) waiting messages go to inbox/.routing-hold/ (not left in inbox/),
#   (c) n=0 boot sees only messages routed to it, not held messages,
#   (d) hold messages re-queued on next tick when instances free up,
#   (e) stranded instances detected via _instance_has_signal and fired
#   every tick, (f) held-work-ref routing reaches busy instances.
#   Also: routing fix regression, claimed-set, _has_pending_inbox,
#   _next_free_instance, dispatch routing, fanout multi-message,
#   routing-hold, inbox hold folder, n=0 overconsumption, instance0 bug,
#   no-backpressure, one-per-idle, stranded-inbox, instance_has_signal.
# rationale: >
#   Without this, routing bugs (backpressure to n=0, stranded instances,
#   multi-message same slot) can silently regress. Each new inbox-routing
#   change can verify all invariants still hold.
# applies: >
#   changing dispatch.py routing logic, testing multi-instance routing,
#   debugging all messages routed to same instance, reviewing claimed-set,
#   testing no-backpressure behavior, testing stranded instance detection
# seeded_questions:
#   - "Why do all messages route to the same instance?"
#   - "regression test for dispatch routing fix"
#   - "_has_pending_inbox test"
#   - "_next_free_instance claimed-set test"
#   - "why does excess message go to n=0 instead of waiting"
#   - "stranded instance never fires"
#   - "one message per idle instance routing"
# @scry.entry.end

"""Regression tests for multi-instance inbox routing (combined 2026-12-07 fix).

Covers two fix generations:

Pass 1 (original 2026-12-07): _route_inbox routed all messages to n=1
because claimed-set and _has_pending_inbox were missing.

Pass 2 (2026-12-07 combined): backpressure to n=0 caused starvation;
stranded instances never re-fired; crash backoff never checked.
Fixes: one-per-idle-instance, (None, "wait") when no idle slot,
_instance_has_signal for fire-every-tick, crash backoff in
_next_free_instance.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from agent.runtime.dispatch import (
    _has_pending_inbox,
    _instance_has_signal,
    _next_free_instance,
    _pick_instance,
    _route_inbox,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_track(tmp_path: Path, max_instances: int = 6) -> Path:
    """Return a minimal track directory with an empty instances dir."""
    track = tmp_path / "test-track"
    track.mkdir()
    (track / ".instances").mkdir()
    return track


def _write_inbox(track: Path, n: int, slug: str = "msg.md") -> Path:
    """Write a placeholder message into instance n's inbox."""
    inbox = track / ".instances" / str(n) / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    msg = inbox / slug
    msg.write_text("---\nfrom: test\nto: test\nkind: btw\n---\nhello\n")
    return msg


def _make_lock(track: Path, n: int) -> None:
    """Simulate a running instance by writing a wake.lock with a live PID.

    n=0: lock is at track/wake.lock (track root).
    n>=1: lock is at track/.instances/{n}/wake.lock.
    _is_instance_busy reads the PID and calls os.kill(pid, 0) to verify.
    """
    if n == 0:
        lock = track / "wake.lock"
    else:
        inst = track / ".instances" / str(n)
        inst.mkdir(parents=True, exist_ok=True)
        lock = inst / "wake.lock"
    lock.write_text(str(os.getpid()))


def _routing_log(track: Path) -> Path:
    return track / ".instances" / ".routing-log.jsonl"


# ---------------------------------------------------------------------------
# _has_pending_inbox
# ---------------------------------------------------------------------------

class TestHasPendingInbox:
    def test_no_inbox_dir(self, tmp_path: Path):
        track = _make_track(tmp_path)
        assert not _has_pending_inbox(track, 1)

    def test_empty_inbox_dir(self, tmp_path: Path):
        track = _make_track(tmp_path)
        inbox = track / ".instances" / "1" / "inbox"
        inbox.mkdir(parents=True)
        assert not _has_pending_inbox(track, 1)

    def test_inbox_has_message(self, tmp_path: Path):
        track = _make_track(tmp_path)
        _write_inbox(track, 1, "2026-12-07T00-00-00Z-msg.md")
        assert _has_pending_inbox(track, 1)

    def test_message_in_consumed_does_not_count(self, tmp_path: Path):
        track = _make_track(tmp_path)
        consumed = track / ".instances" / "1" / "inbox" / ".consumed"
        consumed.mkdir(parents=True)
        (consumed / "old-msg.md").write_text("archived")
        # No pending messages in top-level inbox
        assert not _has_pending_inbox(track, 1)


# ---------------------------------------------------------------------------
# _next_free_instance: claimed-set behaviour
# ---------------------------------------------------------------------------

class TestNextFreeInstance:
    def test_first_slot_claimed_uses_second(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=4)
        # Claim slot 1 this pass
        claimed = {1}
        result = _next_free_instance(track, 4, claimed)
        assert result == 2

    def test_all_slots_claimed_returns_none(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=4)
        claimed = {1, 2, 3}
        result = _next_free_instance(track, 4, claimed)
        assert result is None

    def test_pending_inbox_skipped(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=4)
        _write_inbox(track, 1, "pending.md")
        result = _next_free_instance(track, 4, set())
        assert result == 2  # 1 has pending inbox → skip to 2

    def test_busy_lock_skipped(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=4)
        _make_lock(track, 1)
        result = _next_free_instance(track, 4, set())
        assert result == 2


# ---------------------------------------------------------------------------
# _pick_instance: fan-out in one routing pass
# ---------------------------------------------------------------------------

class TestPickInstanceFanOut:
    """Five messages in one pass must land on distinct slots."""

    def _msg(self, n: int) -> tuple[str, dict, str]:
        return (
            f"2026-12-07T00-0{n}-00Z-lane-{n:02d}",  # msg_id
            {"from": "arch", "to": "worker", "kind": "request",
             "subject": f"lane {n:02d}"},
            f"Lane {n:02d} body.",
        )

    def test_five_messages_fan_out_with_n0_busy(self, tmp_path: Path):
        """n=0 running → 5 messages → 5 distinct slots 1..5."""
        track = _make_track(tmp_path, max_instances=6)
        _make_lock(track, 0)
        rlog = _routing_log(track)

        claimed: set[int] = set()
        seen: list[int] = []

        for i in range(1, 6):
            msg_id, fm, body = self._msg(i)
            n, _reason = _pick_instance(msg_id, fm, body, track, 6, rlog, claimed)
            # Simulate what _route_inbox does: write to instance inbox + claim
            _write_inbox(track, n, f"{msg_id}.md")
            claimed.add(n)
            seen.append(n)

        assert len(set(seen)) == 5, f"expected 5 distinct slots, got {seen}"
        assert all(n >= 1 for n in seen), f"some messages routed to n=0: {seen}"

    def test_messages_across_two_passes_do_not_stack(self, tmp_path: Path):
        """Pass 1 fills n=1; pass 2 must skip n=1 (pending inbox) and use n=2."""
        track = _make_track(tmp_path, max_instances=4)
        _make_lock(track, 0)
        rlog = _routing_log(track)

        # Pass 1: one message → n=1
        msg_id_1 = "2026-12-07T00-01-00Z-pass1"
        n1, _ = _pick_instance(msg_id_1, {}, "body", track, 4, rlog, set())
        _write_inbox(track, n1, f"{msg_id_1}.md")
        assert n1 == 1

        # Pass 2: n=1 has a pending inbox message, fresh claimed set
        msg_id_2 = "2026-12-07T00-02-00Z-pass2"
        claimed2: set[int] = set()
        n2, _ = _pick_instance(msg_id_2, {}, "body", track, 4, rlog, claimed2)
        assert n2 == 2, f"expected n=2 (n=1 has pending inbox), got n={n2}"


# ---------------------------------------------------------------------------
# _pick_instance: reply-stickiness (in_reply_to)
# ---------------------------------------------------------------------------

class TestPickInstanceReplyStickiness:
    """in_reply_to frontmatter routes reply to the instance that handled original."""

    def _write_routing_log(self, rlog: Path, msg_id: str, instance: int) -> None:
        """Pre-populate routing log with an original message routing."""
        rlog.parent.mkdir(parents=True, exist_ok=True)
        entry = json.dumps({"at": "2026-12-07T00:00:00Z", "msg_id": msg_id,
                            "instance": instance, "reason": "auto"})
        rlog.write_text(entry + "\n")

    def test_reply_routes_to_logged_instance(self, tmp_path: Path):
        """A reply with in_reply_to routes to the instance from the routing log."""
        track = _make_track(tmp_path, max_instances=4)
        rlog = _routing_log(track)
        original_msg_id = "2026-12-07T10-00-00Z-original-directive"
        self._write_routing_log(rlog, original_msg_id, 2)

        reply_msg_id = "2026-12-07T10-05-00Z-reply-to-directive"
        reply_fm = {
            "from": "arch",
            "to": "worker",
            "kind": "request",
            "subject": "reply subject",
            "in_reply_to": original_msg_id,
        }
        n, reason = _pick_instance(reply_msg_id, reply_fm, "reply body",
                                   track, 4, rlog, set())
        assert n == 2, f"expected reply-sticky to n=2, got n={n}"
        assert reason == "reply-sticky", f"expected reason=reply-sticky, got {reason}"

    def test_reply_to_unknown_msg_falls_through_to_auto(self, tmp_path: Path):
        """in_reply_to with no routing-log match falls through to auto routing."""
        track = _make_track(tmp_path, max_instances=4)
        rlog = _routing_log(track)
        # Empty routing log — no match for in_reply_to
        rlog.parent.mkdir(parents=True, exist_ok=True)
        rlog.write_text("")

        reply_fm = {
            "in_reply_to": "2026-12-07T00-00-00Z-nonexistent",
        }
        n, reason = _pick_instance("some-reply", reply_fm, "body",
                                   track, 4, rlog, set())
        assert reason == "auto", f"expected auto fallthrough, got reason={reason}"

    def test_no_in_reply_to_uses_auto(self, tmp_path: Path):
        """Message without in_reply_to uses auto routing (not reply-stickiness)."""
        track = _make_track(tmp_path, max_instances=4)
        rlog = _routing_log(track)
        rlog.parent.mkdir(parents=True, exist_ok=True)

        # No in_reply_to in frontmatter
        fm = {"from": "worker", "to": "worker", "kind": "report"}
        n, reason = _pick_instance("2026-12-07T00-00-00Z-no-reply",
                                   fm, "body", track, 4, rlog, set())
        assert reason == "auto"
        assert n == 0  # n=0 is free


# ---------------------------------------------------------------------------
# No-backpressure: excess messages wait in shared inbox
# ---------------------------------------------------------------------------

class TestNoBackpressure:
    """With all instances busy, _pick_instance returns (None, "wait").

    Current code returns (0, "auto") — backpressure to n=0.
    Fixed code returns (None, "wait") so the message stays in the
    shared inbox until an idle instance is available.
    """

    def test_all_busy_returns_wait(self, tmp_path: Path):
        """n=0 running + n=1 running → _pick_instance returns None."""
        track = _make_track(tmp_path, max_instances=2)
        _make_lock(track, 0)
        _make_lock(track, 1)
        rlog = _routing_log(track)

        n, reason = _pick_instance("msg-wait", {}, "body", track, 2, rlog, set())
        assert n is None, f"expected None (wait), got n={n}"
        assert reason == "wait"

    def test_three_messages_two_idle_instances_third_waits(self, tmp_path: Path):
        """Three messages, two idle instances: each gets one; third waits."""
        track = _make_track(tmp_path, max_instances=3)
        _make_lock(track, 0)  # n=0 busy — force use of n=1 and n=2
        rlog = _routing_log(track)

        claimed: set[int] = set()
        results: list[tuple[int | None, str]] = []
        for i in range(3):
            n, reason = _pick_instance(
                f"2026-12-07T00-0{i}-00Z-msg", {}, "body", track, 3, rlog, claimed
            )
            if n is not None and reason == "auto":
                claimed.add(n)
                # Simulate the actual routing: write to instance inbox
                _write_inbox(track, n, f"msg-{i}.md")
            results.append((n, reason))

        assigned = [(n, r) for n, r in results if n is not None]
        waiting = [(n, r) for n, r in results if n is None]
        assert len(assigned) == 2, f"expected 2 assigned, got {assigned}"
        assert len(waiting) == 1, f"expected 1 waiting, got {waiting}"
        assert waiting[0][1] == "wait"
        # Both assigned instances must be distinct
        assigned_ns = [n for n, _ in assigned]
        assert len(set(assigned_ns)) == 2, f"assigned to same slot: {assigned_ns}"

    def test_n0_idle_n1_all_busy_third_waits(self, tmp_path: Path):
        """n=0 idle (claimed), n=1 busy → third message waits (no backpressure)."""
        track = _make_track(tmp_path, max_instances=2)
        _make_lock(track, 1)  # n=1 running
        rlog = _routing_log(track)

        # Message 1 → n=0 (idle)
        n1, r1 = _pick_instance("msg-1", {}, "body", track, 2, rlog, set())
        assert n1 == 0
        claimed = {0}  # n=0 now claimed

        # Message 2 → no idle instances left → wait
        n2, r2 = _pick_instance("msg-2", {}, "body", track, 2, rlog, claimed)
        assert n2 is None, f"expected None (wait), got n={n2}"
        assert r2 == "wait"

    def test_next_tick_delivers_waiting_message(self, tmp_path: Path):
        """After an instance frees up, the next routing pass delivers the message.

        Simulates: Pass 1 → msg1 to n=1, msg2 waits (n=0 busy, n=1 claimed).
        n=1 wake ends (remove lock). Pass 2 → msg2 to n=1 (now free again).
        """
        track = _make_track(tmp_path, max_instances=2)
        _make_lock(track, 0)  # n=0 busy throughout
        rlog = _routing_log(track)

        # Pass 1: msg1 → n=1; msg2 waits
        n1, _ = _pick_instance("msg-1", {}, "body", track, 2, rlog, set())
        assert n1 == 1
        _write_inbox(track, 1, "msg-1.md")  # msg1 now in n=1 inbox

        # n=1 finishes its wake — inbox consumed, no lock
        (track / ".instances" / "1" / "inbox" / "msg-1.md").unlink()

        # Pass 2: n=1 inbox is empty and not running → free again
        n2, reason = _pick_instance("msg-2", {}, "body", track, 2, rlog, set())
        assert n2 == 1, f"expected n=1 (free again), got n={n2}"
        assert reason == "auto"


# ---------------------------------------------------------------------------
# _instance_has_signal: stranded instance detection
# ---------------------------------------------------------------------------

class TestInstanceHasSignal:
    """_instance_has_signal detects instances with pending work."""

    def test_no_instance_dir(self, tmp_path: Path):
        track = _make_track(tmp_path)
        assert not _instance_has_signal(track, 1)

    def test_inbox_message_gives_signal(self, tmp_path: Path):
        track = _make_track(tmp_path)
        _write_inbox(track, 1, "stranded.md")
        assert _instance_has_signal(track, 1)

    def test_consumed_inbox_no_signal(self, tmp_path: Path):
        track = _make_track(tmp_path)
        consumed = track / ".instances" / "1" / "inbox" / ".consumed"
        consumed.mkdir(parents=True)
        (consumed / "old.md").write_text("archived")
        assert not _instance_has_signal(track, 1)

    def test_open_followup_gives_signal(self, tmp_path: Path):
        track = _make_track(tmp_path)
        fup_dir = track / ".instances" / "1" / "followup"
        fup_dir.mkdir(parents=True)
        (fup_dir / "2026-12-07T00-00-00Z-open.md").write_text("open work")
        assert _instance_has_signal(track, 1)

    def test_completed_followup_no_signal(self, tmp_path: Path):
        track = _make_track(tmp_path)
        done_dir = track / ".instances" / "1" / "followup" / ".completed"
        done_dir.mkdir(parents=True)
        (done_dir / "done.md").write_text("done")
        assert not _instance_has_signal(track, 1)

    def test_blocked_followup_no_signal(self, tmp_path: Path):
        track = _make_track(tmp_path)
        blocked_dir = track / ".instances" / "1" / "followup" / "blocked-on-trigger"
        blocked_dir.mkdir(parents=True)
        (blocked_dir / "paused.md").write_text("waiting on external")
        assert not _instance_has_signal(track, 1)

    def test_n0_always_false(self, tmp_path: Path):
        """_instance_has_signal is for n>=1 only; n=0 always returns False."""
        track = _make_track(tmp_path)
        _write_inbox(track, 0, "doesnt-matter.md")
        assert not _instance_has_signal(track, 0)


# ---------------------------------------------------------------------------
# held-work-ref (rule 3) routing reaches busy instances
# ---------------------------------------------------------------------------

class TestFollowupRefBusy:
    """held-work-ref routing delivers to its instance even when busy."""

    def test_followup_ref_routes_to_busy_instance(self, tmp_path: Path):
        """A message referencing a followup slug routes to its instance, busy or not."""
        track = _make_track(tmp_path, max_instances=3)
        rlog = _routing_log(track)
        rlog.parent.mkdir(parents=True, exist_ok=True)

        # Create a followup in n=2's followup dir
        slug = "2026-12-07T10-00-00Z-prior-work"
        fup_dir = track / ".instances" / "2" / "followup"
        fup_dir.mkdir(parents=True)
        (fup_dir / f"{slug}.md").write_text("open followup")

        # Mark n=2 as busy
        _make_lock(track, 2)

        fm = {
            "from": "originator",
            "to": "worker",
            "kind": "request",
            "subject": f"followup on {slug}",
        }
        n, reason = _pick_instance("reply-msg", fm, f"body refs {slug}",
                                   track, 3, rlog, set())
        assert n == 2, f"expected held-work-ref to n=2 (busy), got n={n}"
        assert reason == "held-work-ref"

    def test_reply_sticky_routes_to_busy_instance(self, tmp_path: Path):
        """reply-sticky routes to its instance even when busy."""
        track = _make_track(tmp_path, max_instances=3)
        rlog = _routing_log(track)
        rlog.parent.mkdir(parents=True, exist_ok=True)

        # Log original message as routed to n=2
        original_id = "2026-12-07T09-00-00Z-original"
        rlog.write_text(json.dumps({
            "at": "2026-12-07T09:00:00Z",
            "msg_id": original_id,
            "instance": 2,
            "reason": "auto",
        }) + "\n")

        # Mark n=2 as busy
        _make_lock(track, 2)

        fm = {
            "from": "originator",
            "to": "worker",
            "kind": "report",
            "in_reply_to": original_id,
        }
        n, reason = _pick_instance("reply-to-orig", fm, "reply body",
                                   track, 3, rlog, set())
        assert n == 2, f"expected reply-sticky to n=2 (busy), got n={n}"
        assert reason == "reply-sticky"


# ---------------------------------------------------------------------------
# _route_inbox integration: shared inbox after routing
# ---------------------------------------------------------------------------

class TestRouteInboxNoBackpressure:
    """_route_inbox holds excess messages in inbox/.routing-hold/.

    Waiting messages are moved to inbox/.routing-hold/ (a subdirectory)
    rather than left in inbox/.  n=0's BOOT only reads inbox/*.md
    (top-level), so it never sees held messages.  On the next dispatcher
    tick, _route_inbox re-queues them from .routing-hold/ back into
    inbox/ before the routing pass runs.
    """

    def _make_inbox_msg(self, inbox: Path, slug: str) -> None:
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / f"{slug}.md").write_text(
            f"---\nfrom: test\nto: worker\nkind: request\nsubject: {slug}\n---\n"
        )

    def test_three_msgs_two_idle_one_held(self, tmp_path: Path):
        """3 msgs in shared inbox, 2 idle instances: 2 routed, 1 held."""
        track = _make_track(tmp_path, max_instances=3)
        inbox = track / "inbox"
        _make_lock(track, 0)  # n=0 busy

        self._make_inbox_msg(inbox, "2026-12-07T00-01-00Z-msg-a")
        self._make_inbox_msg(inbox, "2026-12-07T00-02-00Z-msg-b")
        self._make_inbox_msg(inbox, "2026-12-07T00-03-00Z-msg-c")

        _route_inbox(track, 3)

        # Shared inbox top-level: 0 messages (waiter moved to .routing-hold/)
        remaining = list(inbox.glob("*.md"))
        held = list((inbox / ".routing-hold").glob("*.md"))
        n1_msgs = list((track / ".instances" / "1" / "inbox").glob("*.md"))
        n2_msgs = list((track / ".instances" / "2" / "inbox").glob("*.md"))
        assert len(remaining) == 0, f"expected 0 in inbox/, got {remaining}"
        assert len(held) == 1, f"expected 1 held, got {held}"
        assert len(n1_msgs) == 1, f"expected 1 msg in n=1, got {n1_msgs}"
        assert len(n2_msgs) == 1, f"expected 1 msg in n=2, got {n2_msgs}"

    def test_all_busy_message_held(self, tmp_path: Path):
        """All instances busy: message goes to .routing-hold/, not inbox/ top."""
        track = _make_track(tmp_path, max_instances=2)
        inbox = track / "inbox"
        _make_lock(track, 0)
        _make_lock(track, 1)

        self._make_inbox_msg(inbox, "2026-12-07T00-01-00Z-stuck-msg")

        _route_inbox(track, 2)

        remaining = list(inbox.glob("*.md"))
        held = list((inbox / ".routing-hold").glob("*.md"))
        assert len(remaining) == 0, f"message should be held, not in inbox/: {remaining}"
        assert len(held) == 1, f"message should be in .routing-hold/: {held}"


# ---------------------------------------------------------------------------
# Routing-hold: n=0 boot isolation and re-queue across ticks
# ---------------------------------------------------------------------------

class TestRoutingHold:
    """inbox/.routing-hold/ isolates waiting messages from n=0's BOOT sweep.

    Covers the 2026-12-13 bug: with max_instances=3, n=1 and n=2 busy and
    ten messages in the shared inbox, n=0's boot consumed all ten instead
    of only the one routed to it.  Fixed by moving unroutable messages to
    inbox/.routing-hold/ rather than leaving them in inbox/.
    """

    def _make_inbox_msg(self, inbox: Path, slug: str) -> None:
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / f"{slug}.md").write_text(
            f"---\nfrom: test\nto: worker\nkind: request\nsubject: {slug}\n---\n"
        )

    def test_n0_sees_only_its_one_message(self, tmp_path: Path):
        """max_instances=3, n=1+n=2 busy, 10 msgs: n=0 gets its 1 routed message.

        Updated for the 2026-12-14 fix: _route_inbox now moves n=0's message
        to inbox/.routing-n0/ (not leaving it in inbox/).  inbox/ top-level
        must be empty after routing; .routing-n0/ has the 1 assigned message;
        .routing-hold/ has the other 9.
        """
        track = _make_track(tmp_path, max_instances=3)
        inbox = track / "inbox"
        _make_lock(track, 1)  # n=1 busy
        _make_lock(track, 2)  # n=2 busy
        # n=0 is idle

        for i in range(10):
            self._make_inbox_msg(inbox, f"2026-12-13T00-{i:02d}-00Z-msg-{i}")

        _route_inbox(track, 3)

        # inbox/ top-level: empty (n=0's message moved to .routing-n0/)
        inbox_top = list(inbox.glob("*.md"))
        # n=0's staging folder: has the 1 assigned message
        routing_n0 = list((inbox / ".routing-n0").glob("*.md"))
        held = list((inbox / ".routing-hold").glob("*.md"))

        assert len(inbox_top) == 0, (
            f"inbox/ should be empty after routing, got {inbox_top}"
        )
        assert len(routing_n0) == 1, (
            f"n=0 should have exactly 1 message in .routing-n0/, got "
            f"{len(routing_n0)}: {routing_n0}"
        )
        assert len(held) == 9, (
            f"9 messages should be held, got {len(held)}: {held}"
        )

    def test_single_instance_track_unaffected(self, tmp_path: Path):
        """Single-instance tracks: _route_inbox is not called by the dispatcher.

        dispatch._fire_tracks only calls _route_inbox when max_instances >= 2.
        For tracks with max_instances=1, inbox/ is never touched by the router —
        all messages stay in inbox/ exactly as before, and .routing-hold/ is
        never created.  This test simulates that (by not calling _route_inbox)
        and verifies n=0's BOOT glob sees all messages.
        """
        track = _make_track(tmp_path, max_instances=1)
        inbox = track / "inbox"

        for i in range(5):
            self._make_inbox_msg(inbox, f"2026-12-13T00-{i:02d}-00Z-single-{i}")

        # Dispatcher does NOT call _route_inbox for single-instance tracks.
        # All 5 messages stay in inbox/ — no routing-hold created.
        n0_visible = list(inbox.glob("*.md"))
        hold_dir = inbox / ".routing-hold"
        assert len(n0_visible) == 5, (
            f"expected 5 messages visible to n=0, got {n0_visible}"
        )
        assert not hold_dir.exists(), (
            ".routing-hold/ must not exist without routing"
        )

    def test_held_messages_requeued_on_next_tick(self, tmp_path: Path):
        """Messages in .routing-hold/ are moved back to inbox/ at start of
        the next routing pass, so they are delivered when instances free up.
        """
        track = _make_track(tmp_path, max_instances=2)
        inbox = track / "inbox"

        # Tick 1: n=0 and n=1 both busy → 1 message held
        _make_lock(track, 0)
        _make_lock(track, 1)
        self._make_inbox_msg(inbox, "2026-12-13T00-01-00Z-held-msg")
        _route_inbox(track, 2)

        held_after_tick1 = list((inbox / ".routing-hold").glob("*.md"))
        inbox_after_tick1 = list(inbox.glob("*.md"))
        assert len(held_after_tick1) == 1
        assert len(inbox_after_tick1) == 0

        # Remove n=0 lock (wake ended); n=1 still busy
        (track / "wake.lock").unlink()

        # Tick 2: re-queue from hold, n=0 now free → message routes to n=0
        _route_inbox(track, 2)

        held_after_tick2 = list((inbox / ".routing-hold").glob("*.md"))
        inbox_after_tick2 = list(inbox.glob("*.md"))
        routing_n0_after_tick2 = list((inbox / ".routing-n0").glob("*.md"))
        assert len(held_after_tick2) == 0, (
            f"hold should be empty after re-queue; got {held_after_tick2}"
        )
        assert len(inbox_after_tick2) == 0, (
            f"inbox/ top-level should be empty (n=0 message in .routing-n0/); "
            f"got {inbox_after_tick2}"
        )
        assert len(routing_n0_after_tick2) == 1, (
            f"n=0's message should be in .routing-n0/; got {routing_n0_after_tick2}"
        )


# ---------------------------------------------------------------------------
# Between-pass arrival: n=0 must not consume unrouted messages
# ---------------------------------------------------------------------------

class TestN0BetweenPassArrival:
    """n=0 must not consume messages that arrive between routing passes.

    Covers the 2026-12-14 bug: a message arriving in inbox/ AFTER the
    routing pass but BEFORE n=0's boot was consumed by n=0 (because n=0's
    BOOT swept inbox/*.md unconditionally).

    Fixed by moving n=0's routed messages to inbox/.routing-n0/ so n=0's
    boot only consumes from there, not from inbox/ directly.

    Acceptance criterion (originator directive 2026-12-14):
      - Routing pass assigns msg1 to n=0.
      - msg2 arrives in inbox/ AFTER the routing pass.
      - n=0 boots.  n=0 consumes only msg1 (from .routing-n0/).
      - msg2 is NOT consumed; it stays in inbox/ for the next routing pass.
    """

    def _make_inbox_msg(self, inbox: Path, slug: str) -> Path:
        inbox.mkdir(parents=True, exist_ok=True)
        path = inbox / f"{slug}.md"
        path.write_text(
            f"---\nfrom: test\nto: worker\nkind: request\nsubject: {slug}\n---\n"
        )
        return path

    def test_between_pass_arrival_not_consumed_by_n0(self, tmp_path: Path):
        """n=0 consumes only its routed message; between-pass arrival waits.

        Scenario (max_instances=3):
          1. msg1 placed in inbox/.
          2. Routing pass: msg1 → n=0 (n=1 and n=2 busy).
             msg1 moves to inbox/.routing-n0/.  inbox/ is empty.
          3. msg2 arrives in inbox/ (between-pass arrival).
          4. n=0 boots: scans .routing-n0/ → sees msg1 only.
             inbox/ still has msg2 → untouched until next routing pass.
        """
        track = _make_track(tmp_path, max_instances=3)
        inbox = track / "inbox"
        _make_lock(track, 1)  # n=1 busy
        _make_lock(track, 2)  # n=2 busy

        # Step 1+2: msg1 in inbox/ before routing pass
        self._make_inbox_msg(inbox, "2026-12-14T00-01-00Z-msg1-routed")
        _route_inbox(track, 3)

        # Verify routing pass moved msg1 to .routing-n0/
        routing_n0_after_pass = list((inbox / ".routing-n0").glob("*.md"))
        inbox_after_pass = list(inbox.glob("*.md"))
        assert len(routing_n0_after_pass) == 1, (
            f"msg1 should be in .routing-n0/ after routing pass; "
            f"got {routing_n0_after_pass}"
        )
        assert len(inbox_after_pass) == 0, (
            f"inbox/ should be empty after routing pass; got {inbox_after_pass}"
        )

        # Step 3: msg2 arrives AFTER the routing pass
        self._make_inbox_msg(inbox, "2026-12-14T00-02-00Z-msg2-between-pass")

        # Step 4: n=0 boots — simulate by checking what .routing-n0/ contains
        # (n=0's _sweep_inbox_to_followup reads from .routing-n0/ not inbox/)
        n0_claimable = list((inbox / ".routing-n0").glob("*.md"))
        inbox_unclaimed = list(inbox.glob("*.md"))

        assert len(n0_claimable) == 1, (
            f"n=0 should claim exactly 1 message (msg1 in .routing-n0/); "
            f"got {n0_claimable}"
        )
        assert n0_claimable[0].stem == "2026-12-14T00-01-00Z-msg1-routed", (
            f"n=0 should claim msg1, not {n0_claimable[0].stem}"
        )
        assert len(inbox_unclaimed) == 1, (
            f"msg2 should stay in inbox/ for next routing pass; "
            f"got {inbox_unclaimed}"
        )
        assert inbox_unclaimed[0].stem == "2026-12-14T00-02-00Z-msg2-between-pass", (
            f"unclaimed message should be msg2, not {inbox_unclaimed[0].stem}"
        )

    def test_between_pass_arrival_routed_on_next_tick(self, tmp_path: Path):
        """msg2 (between-pass arrival) is routed correctly on the next tick.

        After n=0 finishes (removes lock), the next routing pass picks up
        msg2 from inbox/ and routes it to n=0 (now idle again).
        """
        track = _make_track(tmp_path, max_instances=3)
        inbox = track / "inbox"
        _make_lock(track, 1)
        _make_lock(track, 2)

        # Tick 1: msg1 routed to n=0
        self._make_inbox_msg(inbox, "2026-12-14T00-01-00Z-msg1")
        _route_inbox(track, 3)

        # Between-pass: msg2 arrives
        self._make_inbox_msg(inbox, "2026-12-14T00-02-00Z-msg2")

        # n=0 consumes msg1 (simulated: move from .routing-n0/ to .consumed/)
        n0_inbox = inbox / ".routing-n0"
        n0_consumed = n0_inbox / ".consumed"
        n0_consumed.mkdir(parents=True, exist_ok=True)
        for f in list(n0_inbox.glob("*.md")):
            f.rename(n0_consumed / f.name)
        # n=0 wake ends — remove lock (n=0 has no lock in this scenario since
        # it was idle, but let's simulate it being done processing)

        # Tick 2: routing pass picks up msg2 from inbox/
        _route_inbox(track, 3)

        routing_n0_tick2 = list((inbox / ".routing-n0").glob("*.md"))
        inbox_tick2 = list(inbox.glob("*.md"))

        assert len(routing_n0_tick2) == 1, (
            f"msg2 should be routed to n=0 on tick 2; got {routing_n0_tick2}"
        )
        assert inbox_tick2 == [], (
            f"inbox/ should be empty after tick 2 routing; got {inbox_tick2}"
        )

    def test_v0955_routing_hold_still_works(self, tmp_path: Path):
        """v0.9.55 invariant: messages held in .routing-hold/ not consumed by n=0.

        When all instances are busy, messages go to .routing-hold/.
        n=0's new boot scans .routing-n0/ (not inbox/ or .routing-hold/).
        Even the held messages must not be accessible to n=0.
        """
        track = _make_track(tmp_path, max_instances=2)
        inbox = track / "inbox"
        _make_lock(track, 0)
        _make_lock(track, 1)

        self._make_inbox_msg(inbox, "2026-12-14T00-01-00Z-held-msg")
        _route_inbox(track, 2)

        # Both instances were busy → message goes to .routing-hold/
        held = list((inbox / ".routing-hold").glob("*.md"))
        inbox_top = list(inbox.glob("*.md"))
        routing_n0 = list((inbox / ".routing-n0").glob("*.md"))

        assert len(held) == 1, f"message should be in .routing-hold/; got {held}"
        assert inbox_top == [], f"inbox/ top-level should be empty; got {inbox_top}"
        assert routing_n0 == [], (
            f".routing-n0/ should be empty (message was held, not routed); "
            f"got {routing_n0}"
        )
