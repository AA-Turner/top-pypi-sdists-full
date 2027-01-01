# @scry.entry
# id: code.blocked-notice-waiting-on~7fae6329
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:inbox"
#   - "inbox"
#   - "topic:blocked-notice"
#   - "blocked-notice"
#   - "topic:waiting-on"
#   - "waiting-on"
#   - "scope:lib"
#   - "lib"
# summary: >
#   Who a "Blocked:" notice in the originator inbox waits on. A notice
#   sent after 2026-12-24 carries `waiting_on` in its header: a list
#   whose entries are `originator`, `external` or a track's name (the
#   commitments' vocabulary). check_send() is the rule `reflect track
#   send` applies: a track's message to a human track whose subject
#   starts with "Blocked:" is refused without the field. classify()
#   answers for any message, in this order: the field; a subject that
#   names the originator; a summary sentence that tells the originator
#   to do something; the tie to the followups the sending wake blocked
#   (side file built by build_ties() from the event log); a "nothing
#   is needed from you" phrase; a subject whose waits-on target is a
#   track, a unit or a clock time; and, when none decides, on the
#   originator. Also: blocked on you, waiting_on, blocked
#   notice, blocked_needs_waiting_on, Verdict, classify old blocked
#   messages, blocked-notice-ties.json, nothing is needed from you,
#   inbox filter blocked=you.
# rationale: >
#   The Inbox's "Blocked only" filter showed about 310 messages, most of
#   which needed nothing from the originator (request b9af9442,
#   2026-12-24). One module holds the field's reader, the send rule and
#   the classifier of older messages so the inbox filter, the push
#   notifier and the sender agree.
# applies: >
#   changing which Blocked messages count as on the originator, adding a
#   writer of a Blocked notice, reading waiting_on from an inbox
#   message, rebuilding the ties of old Blocked messages
# seeded_questions:
#   - "How does the inbox decide a Blocked message is on the originator?"
#   - "What may waiting_on hold on an inbox message?"
#   - "Why was my Blocked: send refused?"
#   - "blocked notice waiting_on classify wording"
#   - "blocked-notice-ties.json build"
# @scry.entry.end
"""Who a Blocked notice waits on: the field, the send rule, the classifier."""
from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

ORIGINATOR = "originator"
EXTERNAL = "external"
#: The side file that holds the ties of old messages, under the project root.
TIES_PATH = "agent/runtime/tracks/originator/state/blocked-notice-ties.json"

#: The Inbox's Blocked rule: the subject starts with the word "Blocked".
BLOCKED_RE = re.compile(r"^\s*blocked\b", re.I)
#: The notice form tracks are told to send: "Blocked: <work>, waiting on <X>".
NOTICE_RE = re.compile(r"^\s*blocked\s*:", re.I)

_ENTRY_RE = re.compile(r"[a-z0-9][a-z0-9_.\-]*")

# "Nothing is needed from you", "No action needed", "needs nothing from you".
# "Nothing else is needed" says something is, so it does not count.
_NOT_NEEDED = re.compile(
    r"\b(?:nothing(?! else| more| further)|no (?:action|decision|answer|reply|input|step)s?)"
    r"(?: is| are| was)?(?: needed| required| asked| wanted| expected)"
    r"(?: (?:from|of|by) (?:you|the originator))?"
    r"|\bneeds? nothing from (?:you|the originator)"
    r"|\bnothing for you to do\b"
    r"|\byou (?:do not|don't) need to do anything\b"
    r"|\bnot (?:waiting|blocked) on you\b", re.I)
# The subject names the originator, or a numbered question only they answer.
_YOU = re.compile(
    r"\b(?:you|your|yours|originator|originator's|control session)\b"
    r"|\bquestions? \d+|\bq\d+\b|\banswers? (?:to )?\d+", re.I)
_TARGET = re.compile(
    r"\b(?:wait(?:s|ing)?|blocked|held|parked|stuck) (?:on|for|by|behind|until) (.+)$", re.I)
# A summary sentence that tells the originator to do something.
_ASKS = re.compile(r"(?:^|[.!?:]\s+)(?:Reply|Pick|Answer|Choose|Confirm|Approve|Tell me|Say)\b")
# A plan unit (U1, P4, R6, TL1), "unit 2", an instance (n3, instance 3).
_UNIT = re.compile(r"\b(?:[a-pr-z]{1,2}\d{1,2}[a-z]?|units? \d+|instances? \d+)\b", re.I)
# A clock time or a scheduled job: nobody's move.
_CLOCK = re.compile(
    r"\b\d{1,2}:\d\dz\b|\b\d{1,2} ?[ap]m\b|\bschedule[ds]?\b|\bcron\b|\bnightly\b"
    r"|\bquota reset\b|\bthe clock\b", re.I)


@dataclass(frozen=True)
class Verdict:
    """Whether a Blocked message needs the originator, and why."""
    on_you: bool
    #: What it waits on, when known: originator, external or track names.
    waiting_on: tuple[str, ...]
    #: field | subject | summary | commitment | wording | unsure
    basis: str


def names_originator(got: Iterable[str]) -> bool:
    """Whether a waits-on list names the originator. Older followups hold
    free text ("originator: drop the key"), so the first word decides."""
    return any(re.match(r"originator(?![a-z0-9-])", e) for e in got)


def is_blocked(subject: str) -> bool:
    return bool(BLOCKED_RE.match(subject or ""))


def is_notice(subject: str) -> bool:
    return bool(NOTICE_RE.match(subject or ""))


def entries(value: object) -> list[str]:
    """The stored ``waiting_on`` of a message as a list of lower-case names.

    A list gives its entries; a string gives one entry, or the entries of
    a one-line flow list ("[a, b]") that a key: value reader handed over
    as text. Empty and repeated entries are dropped.
    """
    if value is None:
        return []
    if isinstance(value, str):
        s = value.strip()
        value = [p for p in s[1:-1].split(",")] if s.startswith("[") and s.endswith("]") else [s]
    if not isinstance(value, (list, tuple)):
        value = [value]
    out: list[str] = []
    for item in value:
        s = str(item if item is not None else "").strip().strip("\"'").lower()
        if s and s not in out:
            out.append(s)
    return out


def check_send(*, sender: str, to_human: bool, subject: str, waiting_on: object,
               known_tracks: Iterable[str]) -> tuple[list[str], Optional[dict]]:
    """(entries to write, violation or None) for a message about to be sent.

    A track's message to a human track whose subject starts with
    "Blocked:" must say who it waits on. Any message that gives the
    field has its entries checked.
    """
    got = entries(waiting_on)
    known = set(known_tracks)
    bad = [e for e in got if e not in (ORIGINATOR, EXTERNAL)
           and (e not in known or not _ENTRY_RE.fullmatch(e))]
    how = ("Pass waiting_on (CLI: --waiting-on, once per entry): `originator` when "
           "the originator must do or decide something, the name of each track it "
           "waits on, or `external` for a third party, a deployed resource or a "
           "clock time.")
    if bad:
        return got, {"code": "waiting_on_unknown_entry", "field": "waiting_on",
                     "message": f"waiting_on holds {bad}, which is neither `originator`, "
                                f"`external` nor a track's name. {how}"}
    if not got and to_human and sender != ORIGINATOR and is_notice(subject):
        return got, {"code": "blocked_needs_waiting_on", "field": "waiting_on",
                     "message": "A message to the originator whose subject starts with "
                                "\"Blocked:\" must say who it waits on, so the Inbox can "
                                f"show the originator only what needs them. {how}"}
    return got, None


def _target_verdict(subject: str, tracks: Iterable[str]) -> Optional[Verdict]:
    m = _TARGET.search(subject)
    if not m:
        return None
    target = m.group(1).lower()
    named = [t for t in tracks if t != ORIGINATOR
             and re.search(r"(?<![a-z0-9-])" + re.escape(t.lower()) + r"(?![a-z0-9-])", target)]
    if named:
        return Verdict(False, tuple(sorted(named)), "wording")
    if _UNIT.search(target):
        return Verdict(False, (), "wording")
    if _CLOCK.search(target):
        return Verdict(False, (EXTERNAL,), "wording")
    return None


def classify(*, subject: str, summary: str | None = None, body: str = "",
             waiting_on: object = None, tie: Optional[Iterable[str]] = None,
             tracks: Iterable[str] = ()) -> Verdict:
    """Who a Blocked message waits on. When nothing decides, the originator.

    In order: the message's own ``waiting_on``; a subject that names the
    originator; a subject that says nothing is needed; a summary sentence
    that tells the originator to do something; the tie to the followups
    the sending wake blocked; a summary that says nothing is needed; a
    subject whose waits-on target is a track, a unit or a clock time; a
    body that says nothing is needed.
    """
    got = entries(waiting_on)
    if got:
        return Verdict(names_originator(got), tuple(got), "field")
    subject, summary = subject or "", summary or ""
    if _YOU.search(_NOT_NEEDED.sub(" ", subject)):
        return Verdict(True, (ORIGINATOR,), "subject")
    by_target = _target_verdict(subject, tuple(tracks))
    named = by_target.waiting_on if by_target else ()
    if _NOT_NEEDED.search(subject):
        return Verdict(False, named, "wording")
    if _ASKS.search(_NOT_NEEDED.sub(" ", summary)):
        return Verdict(True, (ORIGINATOR,), "summary")
    tied = entries(list(tie)) if tie else []
    if tied:
        return Verdict(names_originator(tied), tuple(tied), "commitment")
    if _NOT_NEEDED.search(summary):
        return Verdict(False, named, "wording")
    if by_target:
        return by_target
    if _NOT_NEEDED.search(body or ""):
        return Verdict(False, (), "wording")
    return Verdict(True, (), "unsure")


# ── ties of old messages to the followups their wake blocked ─────────────────

def _event_lines(path: Path) -> Iterable[str]:
    opener = gzip.open if path.suffix == ".gz" else open
    try:
        with opener(path, "rt", errors="replace") as fh:  # type: ignore[operator]
            for line in fh:
                if '"followup.blocked"' in line or (
                        '"inbox.delivered"' in line and '"to_track": "originator"' in line):
                    yield line
    except OSError:
        return


def _settle(lists: list[list[str]]) -> list[str]:
    """One waits-on value from several blocked followups, or [] when they differ."""
    real = [w for w in lists if w and w != ["none"]]
    if not real:
        return []
    on_you = [names_originator(w) for w in real]
    if all(on_you):
        return [ORIGINATOR]
    if any(on_you):
        return []
    out: list[str] = []
    for w in real:
        out.extend(e for e in w if e not in out)
    return out


def build_ties(root: Path, *, near_s: float = 120.0) -> dict[str, dict[str, Any]]:
    """Message file name -> {waiting_on, wake_id, followups} from the event log.

    A notice is tied to the followups that the wake which sent it
    blocked. When those disagree on whether the originator is waited on,
    only the ones blocked within ``near_s`` seconds of the send count;
    if they still disagree the message gets no tie.
    """
    sent: dict[str, tuple[str, float]] = {}
    blocked: dict[str, list[tuple[float, list[str], str]]] = {}
    for path in sorted((root / "agent" / "runtime" / "events").glob("*.jsonl*")):
        for line in _event_lines(path):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            wake, pay = ev.get("wake_id"), ev.get("payload") or {}
            if not wake or not isinstance(pay, dict):
                continue
            at = _epoch(ev.get("at"))
            if ev.get("type") == "inbox.delivered":
                if is_blocked(str(pay.get("subject") or "")) and pay.get("path"):
                    sent[Path(str(pay["path"])).name] = (wake, at)
            elif ev.get("type") == "followup.blocked":
                blocked.setdefault(wake, []).append(
                    (at, entries(pay.get("waiting_on")), str(pay.get("name") or "")))
    ties: dict[str, dict[str, Any]] = {}
    for name, (wake, at) in sent.items():
        rows = blocked.get(wake) or []
        value = _settle([w for _, w, _ in rows])
        used = rows
        if not value:
            used = [r for r in rows if abs(r[0] - at) <= near_s]
            value = _settle([w for _, w, _ in used])
        if value:
            ties[name] = {"waiting_on": value, "wake_id": wake,
                          "followups": sorted({n for _, w, n in used if w and n})}
    return ties


def _epoch(at: object) -> float:
    import datetime as dt
    try:
        return dt.datetime.fromisoformat(str(at).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def write_ties(root: Path, ties: Mapping[str, Any], built_at: str) -> Path:
    path = root / TIES_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"version": 1, "built_at": built_at, "ties": dict(ties)},
                              indent=1, sort_keys=True) + "\n")
    tmp.replace(path)
    return path


def read_ties(root: Path) -> dict[str, list[str]]:
    """Message file name -> waits-on entries from the side file ({} when absent)."""
    try:
        data = json.loads((root / TIES_PATH).read_text())
    except (OSError, ValueError):
        return {}
    ties = data.get("ties") if isinstance(data, dict) else None
    if not isinstance(ties, dict):
        return {}
    return {str(k): entries(v.get("waiting_on")) for k, v in ties.items() if isinstance(v, dict)}
