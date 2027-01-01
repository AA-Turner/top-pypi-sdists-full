# @scry.entry
# id: code.test-dispatch-msgid-routing~109e309f
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dispatch", "dispatch", "topic:routing", "routing",
#        "topic:message-id", "message-id", "test", "q974"]
# summary: >
#   Tests of routing rule 3's message-id backstop (question 974, answer
#   ki): when in_reply_to or the body names a held message by its id
#   (UUID), the dispatcher resolves the id to the file and routes to the
#   instance holding it, also when the original is consumed and only its
#   followup (msg_id frontmatter) names it. Also: route by message id,
#   held-work-ref backstop, id not stem, pick_addressed_instance.
# rationale: >
#   Directives and addenda name the original by id, which the stem-only
#   rule 3 did not see, so a reply reached a free instance instead of
#   the holder.
# applies: >
#   changing routing rule 3 or the message-id resolution in dispatch.py
# seeded_questions:
#   - "Which test checks routing by message id?"
#   - "rule 3 message id backstop test"
# @scry.entry.end
"""Routing rule 3 resolves a named message id to the holding instance."""
from __future__ import annotations

import uuid

import pytest

from agent.runtime import dispatch

STEM = "2026-12-28T00-00-00Z-original-directive"


@pytest.fixture
def track(tmp_path):
    td = tmp_path / "agent" / "runtime" / "tracks" / "shop"
    (td / "inbox").mkdir(parents=True)
    (td / "config.yaml").write_text("max_instances: 4\n")
    return td


def _held_message(track, n, msg_id, stem=STEM):
    """Write a message an instance holds: n=0 in .routing-n0, n>=1 inbox."""
    base = track if n == 0 else track / ".instances" / str(n)
    folder = base / "inbox" / ".routing-n0" if n == 0 else base / "inbox"
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"{stem}.md"
    p.write_text(f"---\nid: {msg_id}\nfrom: originator\nto: shop\n---\n\nBuild it\n")
    return p


def _pick(track, frontmatter, body=""):
    return dispatch.pick_addressed_instance(
        frontmatter, body, track, 4,
        track / ".instances" / ".routing-log.jsonl")


def test_reply_by_id_routes_to_the_holder(track):
    mid = str(uuid.uuid4())
    _held_message(track, 1, mid)
    assert _pick(track, {"in_reply_to": mid}) == (1, "held-work-ref")


def test_body_named_id_routes_to_the_holder(track):
    mid = str(uuid.uuid4())
    _held_message(track, 2, mid)
    assert _pick(track, {"subject": "Update"}, f"About {mid}: also this") == (
        2, "held-work-ref")


def test_instance_zero_held_message_by_id(track):
    mid = str(uuid.uuid4())
    _held_message(track, 0, mid)
    assert _pick(track, {"in_reply_to": mid}) == (0, "held-work-ref")


def test_consumed_original_found_through_its_followup(track):
    mid = str(uuid.uuid4())
    p = _held_message(track, 1, mid)
    done = p.parent / ".consumed"
    done.mkdir()
    p.rename(done / p.name)
    fup_dir = track / ".instances" / "1" / "followup"
    fup_dir.mkdir(parents=True, exist_ok=True)
    (fup_dir / "2026-12-28T00-05-00Z-work.md").write_text(
        f"---\nmsg_id: {STEM}\nstatus: open\n---\n\n# Followup\n")
    assert _pick(track, {"in_reply_to": mid}) == (1, "held-work-ref")


def test_unknown_id_routes_nowhere(track):
    _held_message(track, 1, str(uuid.uuid4()))
    assert _pick(track, {"in_reply_to": str(uuid.uuid4())}) == (None, "")


def test_stem_reference_still_works(track):
    _held_message(track, 1, str(uuid.uuid4()))
    assert _pick(track, {"subject": f"Re: {STEM}"}) == (1, "held-work-ref")


def test_find_in_track_finds_a_file_the_index_has_not_seen(track):
    # Regression: the folder fallback called _read_id, a name that does
    # not exist (read_id is the function), so an unindexed message was
    # never found and the backstop above could not resolve its id.
    from agent.lib import message_index
    mid = str(uuid.uuid4())
    p = _held_message(track, 1, mid)
    assert message_index.find_in_track(track.parent, "shop", mid) == p


def test_explicit_pin_wins_over_id(track):
    mid = str(uuid.uuid4())
    _held_message(track, 1, mid)
    assert _pick(track, {"in_reply_to": mid, "instance": 2}) == (2, "pin")
