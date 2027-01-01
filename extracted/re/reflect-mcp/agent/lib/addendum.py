# @scry.entry
# id: code.send-addendum~50395dc9
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:addendum", "addendum", "topic:track-send", "track-send", "topic:inbox", "inbox", "scope:runtime", "runtime"]
# summary: >
#   The checks and the answer behind `reflect track send --addendum <id>`: refuse an id that names no
#   message delivered to the recipient, or an --in-reply-to naming another one, and say which instance
#   holds the original (running, not running, not routed yet) without changing anything on disk. Also:
#   addendum, amendment, correction mid-wake, holder instance, original message, q1104.
# rationale: >
#   A correction to a running wake needs one send that stays with the original and tells the sender who
#   has it.
# applies: >
#   changing what an addendum send refuses, changing the holder sentence in a send's answer
# seeded_questions:
#   - "What does reflect track send --addendum refuse?"
#   - "How does a send say which instance holds the original?"
# implements: ["design.addendum-one-send~6f605947#U1"]
# @scry.entry.end
"""What an addendum send checks, and who holds the message it adds to."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from agent.lib import message_index


def check(tracks_dir: Path, track: str, addendum: str,
          in_reply_to: Optional[str]) -> tuple[Optional[Path], Optional[dict]]:
    """(file of the original, None), or (None, the violation that refuses the send)."""
    def refuse(code: str, message: str):
        return None, {"code": code, "field": "addendum", "message": message}

    if in_reply_to and in_reply_to.strip() != addendum:
        return refuse("addendum_reply_mismatch",
                      f"--addendum {addendum} and --in-reply-to {in_reply_to} name different messages.")
    original = None
    if message_index.ID_RE.match(addendum):
        original = message_index.find_in_track(tracks_dir, track, addendum)
    if original is None:
        return refuse("addendum_unknown_message",
                      f"'{addendum}' is not the id of a message delivered to track '{track}'. "
                      "Pass the id: in that message's frontmatter.")
    return original, None


def holder(tracks_dir: Path, track: str, addendum: str, original: Path, kind: str) -> dict:
    """Who has the original: ``{"state", "instance", "text"}``. Reads only.

    ``state`` is ``running``, ``not_running``, ``not_routed`` (the original
    still waits, and the two go together) or ``unrecorded`` (nothing says
    which instance took it). A forecast: the wake may end before it reads.
    """
    from agent.runtime import dispatch  # noqa: PLC0415
    from agent.cli.ops.track import _lock_shows_running  # noqa: PLC0415

    def out(state: str, n: Optional[int], text: str) -> dict:
        return {"state": state, "instance": n, "text": text}

    track_dir = Path(tracks_dir) / track
    inbox = track_dir / "inbox"
    try:
        max_instances = int(dispatch._load_track_config(track_dir).get("max_instances", 1))
    except (TypeError, ValueError):
        max_instances = 1
    routed = dispatch._routing_applies(track_dir, max_instances)
    # Where the original is now: the routing pass may have moved it since the check.
    current = message_index.find_in_track(tracks_dir, track, addendum) or original
    if current.parent in (inbox, inbox / ".routing-hold"):
        if routed:
            return out("not_routed", None, "The original is not routed yet; the two go to one instance together.")
        return out("not_routed", None, "The original is not read yet; the next wake reads both.")
    scan_max = max([max_instances] + [n + 1 for n in dispatch._instance_dirs_on_disk(track_dir)])
    n, _reason = dispatch.pick_addressed_instance(
        {"in_reply_to": addendum, "kind": kind}, "", track_dir, scan_max,
        track_dir / ".instances" / ".routing-log.jsonl")
    if n is None:
        if routed:
            return out("unrecorded", None, "No instance is recorded for the original; an idle instance takes this.")
        n = 0
    base = track_dir if n == 0 else track_dir / ".instances" / str(n)
    if _lock_shows_running(base):
        return out("running", n, f"Instance {n} holds the original and is running.")
    return out("not_running", n, f"Instance {n} holds the original and is not running; its next wake reads this.")
