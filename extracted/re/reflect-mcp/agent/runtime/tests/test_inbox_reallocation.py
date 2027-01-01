# @scry.entry
# id: code.test-inbox-reallocation~e6455cbd
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:tests"
#   - "tests"
#   - "topic:reallocation"
#   - "reallocation"
#   - "topic:dispatch"
#   - "dispatch"
#   - "stuck-mail"
# summary: >
#   Tests of inbox reallocation unit 1, one per rule: each cause (pin,
#   kind, unresolved in three forms, in-hands-active, in-hands-modified,
#   in-hands-sent, parked-blocked, parked-completed), a group in which
#   one member stays, a rule-3 message that names a completed followup
#   or an unread message, no line for a young message, a young wake, an
#   instance not in a wake or a dead lock, one line per decision,
#   instance 0 as the busy instance, a file with no routing-log line.
#   Every pass is checked to have changed no file but the decision log.
#   Also: architect request 5bb21d02 acceptance 2, 3, 4, 10, 12, 13, 14,
#   work and work_state on pin and kind lines, chain longer than five
#   steps, .crash-backoff.timestamp not written.
# rationale: >
#   Unit 2 will move mail by these decisions; a wrong cause there puts
#   two instances on one piece of work.
# applies: >
#   changing own_class, resolve, sent_since or decide_group in
#   inbox_reallocation_work.py, changing when a decision line is written
# seeded_questions:
#   - "Which test covers the cause in-hands-sent?"
#   - "Which test proves a dead wake.lock is left alone by the reallocation step?"
#   - "inbox reallocation cause tests"
# @scry.entry.end
"""Inbox reallocation unit 1: one test per rule (architect request 5bb21d02)."""
from __future__ import annotations

import os

import pytest

from agent.runtime.lib import inbox_reallocation as realloc
from agent.runtime.tests.realloc_track import Track, by_msg, dead_pid, ts

D = "2026-12-17T"
NOW = D + "12:00:00Z"
WAKE = D + "11:00:00Z"  # the wake has run 3600 s at NOW
N = 3  # the busy instance
X = D + "10-00-00Z-the-request"  # a request instance 3 received
X_ID = "11111111-1111-4111-8111-111111111111"
R_ID = "22222222-2222-4222-8222-222222222222"  # instance 3's report on X
F = D + "10-00-30Z-" + X  # the followup made from X
A = D + "11-19-00Z-the-answer"  # a reply to the report, unread on 3


@pytest.fixture(autouse=True)
def _default_settings(monkeypatch):
    monkeypatch.setenv(realloc.MODE_KEY, "log")
    monkeypatch.setenv(realloc.UNREAD_KEY, "1800")
    monkeypatch.setenv(realloc.WAKE_KEY, "2700")


def scene(tmp_path, state: str | None = "blocked", modified: str = D + "10:31:00Z") -> Track:
    """Instance 3 in a wake since 11:00. Before it, 3 received request X
    and sent a report on it. `state` places the followup made from X."""
    track = Track(tmp_path)
    track.busy(N, WAKE)
    track.routed(D + "10:00:05Z", X, N, "auto", X_ID)
    track.sent(D + "10:30:00Z", N, R_ID, X_ID)
    if state:
        track.followup(N, state, F, modified, source=X)
    return track


def answer(track: Track, stem: str = A, routed: str = D + "11:20:00Z", **kw) -> None:
    kw.setdefault("in_reply_to", R_ID)
    track.message(N, stem, routed, routed=routed, **kw)


def one(track: Track, monkeypatch, clock: str = NOW) -> dict:
    lines = track.run(clock, monkeypatch)
    assert len(lines) == 1, lines
    return lines[0]


# -- the causes (acceptance 2) ---------------------------------------------

def test_parked_blocked_would_move(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    answer(track)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"]) == ("would-move", "parked-blocked")
    assert (line["work"], line["work_state"]) == (f"{F}.md", "blocked")
    assert (line["unread_s"], line["wake_running_s"]) == (2400, 3600)


def test_parked_completed_would_move(tmp_path, monkeypatch):
    track = scene(tmp_path, "completed")
    answer(track)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"]) == ("would-move", "parked-completed")
    assert line["work_state"] == "completed"


def test_in_hands_active_stays(tmp_path, monkeypatch):
    track = scene(tmp_path, "active")
    answer(track)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"], line["work_state"]) == (
        "stay", "in-hands-active", "active")


def test_in_hands_modified_stays_when_changed_at_the_wake_start_or_later(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked", modified=WAKE)
    answer(track)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"]) == ("stay", "in-hands-modified")


def test_in_hands_sent_stays(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    track.sent(D + "11:10:00Z", N, "33333333-3333-4333-8333-333333333333", X_ID)
    answer(track)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"]) == ("stay", "in-hands-sent")


def test_in_hands_sent_follows_the_chain_through_a_received_amendment(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    am_id = "44444444-4444-4444-8444-444444444444"
    track.routed(D + "10:40:00Z", D + "10-39-00Z-amendment", N, "reply-sticky", am_id, X_ID)
    track.sent(D + "11:10:00Z", N, "55555555-5555-4555-8555-555555555555", am_id, kind="readback")
    answer(track)
    assert one(track, monkeypatch)["cause"] == "in-hands-sent"


def test_a_message_sent_before_the_wake_or_by_another_instance_is_not_in_hands(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    track.sent(D + "10:59:59Z", N, "66666666-6666-4666-8666-666666666666", X_ID)
    track.sent(D + "11:10:00Z", 4, "77777777-7777-4777-8777-777777777777", X_ID)
    answer(track)
    assert one(track, monkeypatch)["cause"] == "parked-blocked"


def test_pin_stays(tmp_path, monkeypatch):
    track = scene(tmp_path, None)
    answer(track, in_reply_to=None, pin=N, reason="pin")
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"], line["work"]) == ("stay", "pin", None)


@pytest.mark.parametrize("kind", ["broadcast"])
def test_kind_stays_and_its_work_is_named(tmp_path, monkeypatch, kind):
    track = scene(tmp_path, "blocked")
    answer(track, kind=kind)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"]) == ("stay", "kind")
    assert (line["work"], line["work_state"]) == (f"{F}.md", "blocked")


def test_unresolved_when_the_chain_leaves_both_logs(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    answer(track, in_reply_to="99999999-9999-4999-8999-999999999999")
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"], line["work"], line["work_state"]) == (
        "stay", "unresolved", None, None)


def test_unresolved_when_the_sent_message_answers_nothing(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    q_id = "88888888-8888-4888-8888-888888888888"
    track.sent(D + "10:45:00Z", N, q_id)  # a question asked without in_reply_to
    answer(track, in_reply_to=q_id)
    assert one(track, monkeypatch)["cause"] == "unresolved"


@pytest.mark.parametrize("sent_steps,cause", [(4, "parked-blocked"), (5, "unresolved")])
def test_a_chain_is_followed_for_five_lookups_at_most(tmp_path, monkeypatch, sent_steps, cause):
    track = scene(tmp_path, "blocked")
    ids = [f"aaaaaaaa-aaaa-4aaa-8aaa-00000000000{i}" for i in range(sent_steps)]
    for i, sent_id in enumerate(ids):  # each answers the next; the last answers X
        track.sent(D + f"10:4{i}:00Z", N, sent_id, ids[i + 1] if i + 1 < sent_steps else X_ID)
    answer(track, in_reply_to=ids[0])
    assert one(track, monkeypatch)["cause"] == cause


def test_a_pinned_member_holds_its_group_and_names_the_work(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    b, c = D + "11-21-00Z-second-answer", D + "11-50-00Z-third-answer"
    answer(track)
    answer(track, b, D + "11:22:00Z", pin=N, reason="pin")
    answer(track, c, D + "11:51:00Z")  # younger than T, decided with its group
    lines = by_msg(track.run(NOW, monkeypatch))
    assert set(lines) == {A, b, c}
    for stem in (A, b, c):
        line = lines[stem]
        assert (line["decision"], line["cause"]) == ("stay", "pin")
        assert (line["work"], line["work_state"]) == (f"{F}.md", "blocked")
        assert line["group"] == [A, b, c] and line["instance_if_ordered"] is None


# -- rule 3 and unread messages ---------------------------------------------

def test_a_rule_3_message_resolves_to_a_completed_followup_it_names(tmp_path, monkeypatch):
    track = scene(tmp_path, "completed")
    answer(track, in_reply_to=None, reason="held-work-ref", body=f"About `{F}.md`.\n")
    line = one(track, monkeypatch)
    assert (line["cause"], line["work"]) == ("parked-completed", f"{F}.md")
    assert line["first_reason"] == "held-work-ref"


def test_a_rule_3_message_that_names_an_unread_message_resolves_as_that_message(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    b = D + "11-30-00Z-names-the-answer"
    answer(track)
    answer(track, b, D + "11:31:00Z", in_reply_to=None, reason="held-work-ref",
           body=f"See also {A}.\n")
    lines = by_msg(track.run(NOW, monkeypatch))
    assert lines[b]["work"] == f"{F}.md" and lines[b]["group"] == [A, b]
    assert lines[b]["cause"] == lines[A]["cause"] == "parked-blocked"


def test_a_reply_to_an_unread_message_resolves_as_that_message(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    a_id, b = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", D + "11-25-00Z-amends-the-answer"
    answer(track, id=a_id)
    answer(track, b, D + "11:26:00Z", in_reply_to=a_id, reason="reply-sticky")
    lines = by_msg(track.run(NOW, monkeypatch))
    assert lines[b]["work"] == f"{F}.md" and lines[b]["group"] == [A, b]


def test_a_completed_followup_is_found_by_its_file_name_only(tmp_path, monkeypatch):
    # .completed/ holds hundreds of files and none is opened: a completed
    # followup filed by hand, whose name does not end in the message's
    # stem, is not found, and the mail about it stays.
    track = scene(tmp_path, None)
    track.followup(N, "completed", D + "10-00-30Z-filed-by-hand", D + "10:31:00Z", source=X)
    answer(track)
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"], line["work"]) == ("stay", "unresolved", None)


# -- when no line is written (acceptance 3) ---------------------------------

def test_no_line_for_a_message_younger_than_t(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    answer(track, routed=D + "11:30:01Z")  # 1799 s
    assert track.run(NOW, monkeypatch) == []
    assert len(track.run(D + "12:00:01Z", monkeypatch)) == 1


def test_no_line_for_a_wake_younger_than_w(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    track.busy(N, D + "11:15:01Z")  # 2699 s
    answer(track)
    assert track.run(NOW, monkeypatch) == []
    assert len(track.run(D + "12:00:01Z", monkeypatch)) == 1


def test_no_line_for_an_instance_that_is_not_in_a_wake(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    (track.base(N) / "wake.lock").unlink()
    answer(track)
    assert track.run(NOW, monkeypatch) == [] and not track.log_file.exists()


def test_a_dead_lock_gives_no_line_and_is_left_as_it_is(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    lock = track.base(N) / "wake.lock"
    lock.write_text(f"{dead_pid()}\n")
    answer(track)
    assert track.run(NOW, monkeypatch) == []  # run() fails if any file changed
    assert lock.is_file() and not (track.base(N) / ".crash-backoff.timestamp").exists()
    assert not track.log_file.exists()


# -- one line per decision (acceptance 4) -----------------------------------

def test_a_second_pass_writes_nothing_and_a_changed_cause_writes_one_line(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    answer(track)
    assert one(track, monkeypatch)["cause"] == "parked-blocked"
    assert track.run(D + "12:01:00Z", monkeypatch) == []
    fup = track.base(N) / "followup" / "blocked-on-trigger" / f"{F}.md"
    os.utime(fup, (ts(D + "12:01:30Z"), ts(D + "12:01:30Z")))  # the wake edits it
    line = one(track, monkeypatch, D + "12:02:00Z")
    assert (line["decision"], line["cause"]) == ("stay", "in-hands-modified")
    assert track.run(D + "12:03:00Z", monkeypatch) == []
    assert len(track.lines()) == 2


# -- instance 0, mail placed by hand (acceptance 10, 12) --------------------

def test_instance_0_as_the_busy_instance(tmp_path, monkeypatch):
    track = Track(tmp_path)
    wake_id = track.busy(0, WAKE)
    track.routed(D + "10:00:05Z", X, 0, "auto", X_ID)
    track.sent(D + "10:30:00Z", 0, R_ID, X_ID)
    track.followup(0, "blocked", F, D + "10:31:00Z", source=X)
    track.message(0, A, D + "11:20:00Z", routed=D + "11:20:00Z", in_reply_to=R_ID)
    assert (track.dir / "inbox" / ".routing-n0" / f"{A}.md").is_file()
    assert (track.dir / "followup" / "blocked-on-trigger" / f"{F}.md").is_file()
    line = one(track, monkeypatch)
    assert (line["decision"], line["cause"], line["from_instance"]) == (
        "would-move", "parked-blocked", 0)
    assert line["wake_id"] == wake_id and line["work"] == f"{F}.md"


def test_a_file_with_no_routing_log_line_takes_its_age_from_the_file(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    track.message(N, A, D + "11:26:40Z", in_reply_to=R_ID)  # placed by hand, 2000 s ago
    line = one(track, monkeypatch)
    assert (line["first_reason"], line["first_routed_at"], line["unread_s"]) == (None, None, 2000)
    assert (line["decision"], line["cause"], line["work"]) == (
        "would-move", "parked-blocked", f"{F}.md")


def test_a_line_that_routed_the_file_to_another_instance_does_not_count(tmp_path, monkeypatch):
    track = scene(tmp_path, "blocked")
    track.message(N, A, D + "11:40:00Z", in_reply_to=R_ID)  # written 1200 s ago
    track.routed(D + "11:00:00Z", A, 5, "reply-to-sent", None, R_ID)  # 5's line, not 3's
    assert track.run(NOW, monkeypatch) == []
    line = one(track, monkeypatch, D + "12:10:00Z")
    assert (line["first_reason"], line["unread_s"]) == (None, 1800)
