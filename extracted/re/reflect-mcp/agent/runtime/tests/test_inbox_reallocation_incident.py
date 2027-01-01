# @scry.entry
# id: code.test-inbox-reallocation-incident~40aa1f13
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
#   Replays the reflect-worker instance 5 incident of 2026-12-17 against
#   inbox reallocation unit 1: instance 5 in a wake since 16:31:09Z, the
#   nine messages routed to it, the routing-log and sent-log lines
#   copied from the track's logs, and its five followups at their
#   modification times. At 17:53:10Z the decision log holds the four
#   answers as one would-move group, the request and the amendment as
#   stay; at 18:45:10Z also the Insights message (would-move) and the
#   Luna message (stay). Also tests that nothing moves, that mode off
#   writes nothing, and that an exception in the step leaves routing as
#   it was. Also: architect request 5bb21d02 acceptance 1, 5, 6, 11,
#   .reallocation-log.jsonl, parked-blocked, in-hands-modified,
#   in-hands-active, REFLECT_REALLOC_MODE.
# rationale: >
#   The incident is the case design.inbox-reallocation~4203e49d was
#   written for; its table in section 5 is the expected output.
# applies: >
#   changing the stuck rule, the resolution of a message to its
#   followup, the in-hands test or the decision log's fields
# seeded_questions:
#   - "Which test replays the instance 5 incident of 2026-12-17?"
#   - "Which test proves the reallocation step moves nothing?"
#   - "inbox reallocation incident replay test"
# @scry.entry.end
"""The 2026-12-17 incident, replayed (architect request 5bb21d02)."""
from __future__ import annotations

import os

import pytest

from agent.runtime.lib import inbox_reallocation as realloc
from agent.runtime.lib import inbox_reallocation_work as work
from agent.runtime.tests.realloc_track import Track, by_msg, ts

D = "2026-12-17T"
WAKE_START = D + "16:31:09Z"

# Messages instance 5 had received before the wake (routing log).
OPINION = D + "12-56-26Z-opinion-should-voice-asks-send-small-progress-updates-while"
ZOOM = D + "11-23-59Z-opinion-then-mock-if-worth-it-scroll-to-zoom-and-side-scroll"
GATE = D + "14-19-51Z-pre-wake-gate-give-it-the-asked-track-s-own-report-titles"
LUNA_RULE = D + "15-40-00Z-gpt-6-luna-held-add-rule"
HAND = D + "14-47-43Z-a-wake-started-by-hand-on-a-paused-track-reads-the-track-s"
EARLIER = [
    (D + "12:46:19Z", ZOOM, "auto", "e2566d50-bf30-4e9d-94ea-36bb60e7cc22"),
    (D + "14:07:04Z", OPINION, "auto", "60e05f37-0fe5-49ee-b3aa-4ffe18412cd7"),
    (D + "14:48:05Z", HAND, "held-work-ref", "5b6e33f3-649e-4636-a809-5508b6ddffc5"),
    (D + "14:52:05Z", GATE, "auto", "aa87bfba-7546-4426-8f93-f7b40abe369f"),
    (D + "14:53:04Z", LUNA_RULE, "auto", "ad70b769-211a-466c-ba2f-e75977e00859"),
]

# Instance 5's sent-log lines: (at, id, in_reply_to).
SENT = [
    (D + "13:25:51Z", "a05f7902-9242-4660-94a2-0fc6a89e218e", "e2566d50-bf30-4e9d-94ea-36bb60e7cc22"),
    (D + "14:32:16Z", "4e3f11a1-379c-4074-826f-5e217dfc601d", "60e05f37-0fe5-49ee-b3aa-4ffe18412cd7"),
    (D + "16:32:45Z", "a27ad5bb-117c-4900-ad74-b61ad1bf8b97", "5b6e33f3-649e-4636-a809-5508b6ddffc5"),
    (D + "16:32:51Z", "7bb8765c-b13a-49f9-9923-9e3bfac2a778", "d8e8d60a-f41a-4b28-b73a-39f29824f918"),
    (D + "16:32:59Z", "8422e511-f36e-4f89-9e2c-f19b851030d1", "aa87bfba-7546-4426-8f93-f7b40abe369f"),
    (D + "16:33:07Z", "86cc9b59-ba87-4b28-83e3-f8278d2cc3d3", "ad70b769-211a-466c-ba2f-e75977e00859"),
    (D + "17:02:00Z", "da01b08c-c613-4b3c-948c-9a3ea59ad2c4", "d8e8d60a-f41a-4b28-b73a-39f29824f918"),
    (D + "17:02:15Z", "19534e86-d84a-4727-8f05-50ab646fde73", "ddbb578f-ee57-4fb1-a0aa-6f5e77c1a315"),
    (D + "18:08:58Z", "8362d21f-16ae-4009-8470-eab2cdcfb18d", "ad70b769-211a-466c-ba2f-e75977e00859"),
    (D + "18:20:07Z", "55032120-c45b-4709-ac46-420b4cbfb486", "5b6e33f3-649e-4636-a809-5508b6ddffc5"),
    (D + "18:23:06Z", "b9ffd35b-432b-4c6b-b0cc-b70c8054e29b", "79c26a2c-7d69-42cd-84b9-d8c6f4fd47dc"),
]

# The nine messages routed to instance 5 during the wake:
# (file stem, routed at, reason, id, in_reply_to).
REQUEST = D + "16-39-42Z-a-wake-started-from-inside-another-wake-no-longer-inherits"
AMENDMENT = D + "16-42-13Z-amendment-to-request-aa87bfba-the-gate-s-heartbeat-lines"
ANSWERS = [
    D + "17-21-22Z-progress-updates-for-voice-asks-q1-answered-s-partial",
    D + "17-22-09Z-progress-updates-for-voice-asks-q2-answered-f-build-unit-1",
    D + "17-22-44Z-progress-updates-for-voice-asks-q3-answered-k-build-unit-2",
    D + "17-23-24Z-progress-updates-for-voice-asks-q4-answered-15-s-ack-then-30",
]
INSIGHTS = D + "17-32-46Z-insights-zoom-and-pan-build-option-1-page-first-on-desktop"
LUNA = D + "18-14-08Z-gpt-6-luna-research-its-prompting-guidance-then-test-one"
ACCEPTED = D + "18-36-05Z-accepted-0-10-195-a-wake-started-by-hand-on-a-paused-track"
REPORT_ID = "4e3f11a1-379c-4074-826f-5e217dfc601d"
NINE = [
    (REQUEST, D + "16:40:05Z", "held-work-ref", "1fe2e343-f527-4f75-bd62-c66d0f005d17", None),
    (AMENDMENT, D + "16:43:05Z", "reply-to-sent", "79c26a2c-7d69-42cd-84b9-d8c6f4fd47dc",
     "8422e511-f36e-4f89-9e2c-f19b851030d1"),
    (ANSWERS[0], D + "17:22:06Z", "reply-to-sent", "4f1505a7-37df-48e8-93e7-46e6aa2e5822", REPORT_ID),
    (ANSWERS[1], D + "17:23:06Z", "reply-to-sent", "45d4bd94-4e9b-4349-907c-52b907cfc15b", REPORT_ID),
    (ANSWERS[2], D + "17:23:06Z", "reply-to-sent", "bf594dc8-f254-4101-80db-704f9b4eb82a", REPORT_ID),
    (ANSWERS[3], D + "17:24:05Z", "reply-to-sent", "f36f42e8-15ee-4cb1-b027-9d452da0d705", REPORT_ID),
    (INSIGHTS, D + "17:33:06Z", "reply-to-sent", "519e96d8-a799-488a-be38-53cbc334de6d",
     "a05f7902-9242-4660-94a2-0fc6a89e218e"),
    (LUNA, D + "18:15:06Z", "reply-to-sent", "9b98430b-223c-4393-834d-39abc82eb9e7",
     "8362d21f-16ae-4009-8470-eab2cdcfb18d"),
    (ACCEPTED, D + "18:36:06Z", "reply-to-sent", "ea2d58a2-80fa-4812-8558-050b0a70cce7",
     "55032120-c45b-4709-ac46-420b4cbfb486"),
]

# Instance 5's followups.
F_OPINION = D + "14-07-16Z-" + OPINION
F_ZOOM = D + "12-46-32Z-" + ZOOM
F_LOCK = D + "14-06-00Z-wake-refuses-to-start-over-a-live-wake-lock"  # self-filed
F_GATE = D + "14-52-08Z-" + GATE
F_LUNA = D + "14-53-18Z-" + LUNA_RULE


def _written(stem: str) -> str:
    """The time in a message's file name, with colons."""
    return f"{stem[:13]}:{stem[14:16]}:{stem[17:20]}"


def _deliver(track: Track, upto: str, after: str = "") -> None:
    """Put into instance 5's inbox, and into the two logs, what arrived
    after `after` and up to `upto`."""
    for at, sent_id, reply in SENT:
        if after < at <= upto:
            track.sent(at, 5, sent_id, reply)
    for stem, routed, reason, msg_id, reply in NINE:
        if after < routed <= upto:
            body = f"Continues the followup `{F_LOCK}.md`.\n" if stem == REQUEST else "Text.\n"
            track.message(5, stem, _written(stem), routed=routed, reason=reason,
                          id=msg_id, in_reply_to=reply, body=body)


def incident(tmp_path) -> Track:
    """Instance 5's folders and the track's logs as they were at 17:53:10Z."""
    track = Track(tmp_path, "reflect-worker")
    for at, stem, reason, msg_id in EARLIER:
        track.routed(at, stem, 5, reason, msg_id)
    track.busy(5, WAKE_START)
    track.followup(5, "blocked", F_OPINION, D + "14:34:06Z", source=OPINION)
    track.followup(5, "blocked", F_ZOOM, D + "13:26:09Z", source=ZOOM)
    track.followup(5, "blocked", F_LOCK, D + "17:02:29Z")
    track.followup(5, "active", F_GATE, D + "14:52:08Z", source=GATE)
    track.followup(5, "blocked", F_LUNA, D + "14:53:18Z", source=LUNA_RULE)
    _deliver(track, D + "17:53:10Z")
    return track


def advance_to_18_45(track: Track) -> None:
    """What changed on disk between 17:53:10Z and 18:45:10Z: two more
    messages, three sent lines, the Luna followup edited at 18:23:36Z,
    and the amendment read by the wake itself at 18:23Z."""
    _deliver(track, D + "18:45:10Z", after=D + "17:53:10Z")
    luna = track.base(5) / "followup" / "blocked-on-trigger" / f"{F_LUNA}.md"
    os.utime(luna, (ts(D + "18:23:36Z"), ts(D + "18:23:36Z")))
    consumed = track.inbox(5) / ".consumed"
    consumed.mkdir()
    (track.inbox(5) / f"{AMENDMENT}.md").rename(consumed / f"{AMENDMENT}.md")


@pytest.fixture(autouse=True)
def _default_settings(monkeypatch):
    """The defaults, set in the environment so that no reflect.env of the
    checkout the tests run in decides."""
    monkeypatch.setenv(realloc.MODE_KEY, "log")
    monkeypatch.setenv(realloc.UNREAD_KEY, "1800")
    monkeypatch.setenv(realloc.WAKE_KEY, "2700")


def test_incident_decisions_at_17_53_and_18_45(tmp_path, monkeypatch):
    track = incident(tmp_path)
    first = by_msg(track.run(D + "17:53:10Z", monkeypatch))

    assert set(first) == set(ANSWERS) | {REQUEST, AMENDMENT}  # no line for Insights
    for stem in ANSWERS:
        line = first[stem]
        assert (line["decision"], line["cause"]) == ("would-move", "parked-blocked")
        assert line["group"] == ANSWERS
        assert (line["work"], line["work_state"]) == (f"{F_OPINION}.md", "blocked")
        assert (line["from_instance"], line["first_reason"]) == (5, "reply-to-sent")
        assert line["in_reply_to"] == REPORT_ID
        assert line["wake_id"] == "2026-12-17T16-31-09Z_reflect-worker_n005"
        assert line["wake_running_s"] == 4921 and line["at"] == D + "17:53:10Z"
    assert first[ANSWERS[0]]["unread_s"] == 1864  # routed 17:22:06Z
    assert first[ANSWERS[0]]["first_routed_at"] == D + "17:22:06Z"
    assert first[ANSWERS[3]]["unread_s"] == 1745  # younger than T, decided with its group
    assert (first[REQUEST]["decision"], first[REQUEST]["cause"]) == ("stay", "in-hands-modified")
    assert first[REQUEST]["work"] == f"{F_LOCK}.md" and first[REQUEST]["group"] == [REQUEST]
    assert first[REQUEST]["first_reason"] == "held-work-ref"
    assert first[REQUEST]["instance_if_ordered"] is None
    assert (first[AMENDMENT]["decision"], first[AMENDMENT]["cause"]) == ("stay", "in-hands-active")
    assert first[AMENDMENT]["work"] == f"{F_GATE}.md"

    advance_to_18_45(track)
    second = by_msg(track.run(D + "18:45:10Z", monkeypatch))

    assert set(second) == {INSIGHTS, LUNA}  # no line for the acceptance of 18:36Z
    assert (second[INSIGHTS]["decision"], second[INSIGHTS]["cause"]) == ("would-move", "parked-blocked")
    assert second[INSIGHTS]["work"] == f"{F_ZOOM}.md"
    assert (second[LUNA]["decision"], second[LUNA]["cause"]) == ("stay", "in-hands-modified")
    assert second[LUNA]["work"] == f"{F_LUNA}.md" and second[LUNA]["unread_s"] == 1804
    assert len(track.lines()) == 8


def test_nothing_moves_and_the_routing_log_gets_no_line(tmp_path, monkeypatch):
    track = incident(tmp_path)
    before = track.snapshot()
    assert len(track.run(D + "17:53:10Z", monkeypatch)) == 6
    assert track.run(D + "17:54:10Z", monkeypatch) == []
    after = track.snapshot()
    assert after == before  # same paths, same bytes: mail, followups, both logs
    assert sorted(p.name for p in track.inbox(5).glob("*.md")) == sorted(
        f"{stem}.md" for stem, routed, *_ in NINE if routed <= D + "17:53:10Z")
    assert ".routing-log.jsonl" in " ".join(before) and track.log_file.is_file()


def test_mode_off_writes_no_line_and_makes_no_log(tmp_path, monkeypatch):
    track = incident(tmp_path)
    monkeypatch.setenv(realloc.MODE_KEY, "off")
    assert track.run(D + "17:53:10Z", monkeypatch) == []
    assert not track.log_file.exists()
    monkeypatch.setenv(realloc.MODE_KEY, "log")
    assert len(track.run(D + "17:53:10Z", monkeypatch)) == 6


def test_an_exception_in_the_step_does_not_stop_routing(tmp_path, monkeypatch, capsys):
    track = incident(tmp_path)
    track.idle(1)
    new = "2026-12-17T17-52-00Z-a-new-directive"
    track.message(None, new, D + "17:52:00Z", id="0c5d2c1e-5f0b-4a6e-9d3c-1b2a3c4d5e6f")

    def boom(*_a, **_k):
        raise RuntimeError("injected")

    monkeypatch.setattr(work, "resolve", boom)
    assert track.run(D + "17:53:10Z", monkeypatch, max_instances=3, new_mail=True) == []
    # Rule 4 gave the new message to instance 0, as it does without the step.
    assert (track.dir / "inbox" / ".routing-n0" / f"{new}.md").is_file()
    last = work.read_jsonl(track.routing_log)[-1]
    assert (last["msg_id"], last["instance"], last["reason"]) == (new, 0, "auto")
    err = capsys.readouterr().err
    assert "reallocation step failed for reflect-worker: RuntimeError: injected" in err
    assert not track.log_file.exists()
