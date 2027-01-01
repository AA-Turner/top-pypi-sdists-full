# <!-- @scry.entry
# id: code.inbox-reallocation-work~a71c76d6
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:routing"
#   - "routing"
#   - "topic:reallocation"
#   - "reallocation"
#   - "topic:followup"
#   - "followup"
#   - "stuck-mail"
# summary: >
#   Inbox reallocation, the part that reads: which followup a stuck
#   message is about (resolve), and whether that work is in the running
#   wake's hands or parked (own_class, decide_group). Reads the routing
#   log and the sent log of a track once (Logs), and the three followup
#   folders of one instance (Followups). Used by
#   agent/runtime/lib/inbox_reallocation.py. Pure file reads; writes
#   nothing. Also: reply chain, in_reply_to, five steps, held-work-ref,
#   followup_source_stem, pin, kind, unresolved, in-hands-active,
#   in-hands-modified, in-hands-sent, parked-blocked, parked-completed,
#   would-move, stay, group of messages about one followup.
# rationale: >
#   design.inbox-reallocation~4203e49d section 5 decides by the state
#   of the work a message is about, not by its routing reason. This is
#   the one place that rule is written in code; unit 2 (the move) uses
#   the same decision.
# applies: >
#   changing which stuck mail may move, reading a cause in
#   .reallocation-log.jsonl, resolving a message to its followup,
#   changing the in-hands test, building the move of unit 2
# seeded_questions:
#   - "How is a stuck message resolved to the followup it is about?"
#   - "What does the cause in-hands-sent mean?"
#   - "Why did a message get the cause unresolved?"
#   - "reply chain routing log sent log five steps"
#   - "parked-blocked parked-completed would-move"
# implements:
#   - "design.inbox-reallocation~4203e49d"
# @scry.entry.end -->
"""Inbox reallocation: the work a stuck message is about, and its class.

Rules: design.inbox-reallocation~4203e49d section 5. Everything here
reads files and returns values. Nothing is written, moved or removed.
"""
from __future__ import annotations

import calendar
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from agent.lib.inbox_protocol import gets_followup
from agent.runtime import sent_log as _sent_log
from agent.runtime.holders import (
    first_frontmatter,
    followup_source_stem,
    normalize_ts,
    source_stem_from_head,
)

MAX_STEPS = 5  # lookups along one reply chain
STAY = "stay"
WOULD_MOVE = "would-move"
_HEAD_BYTES = 4096


def epoch(ts) -> float | None:
    """Seconds since 1970 for an ISO time (colons or the file-name form)."""
    iso = normalize_ts(ts)
    if iso is None:
        return None
    try:
        return float(calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")))
    except ValueError:
        return None


def read_jsonl(path: Path) -> list[dict]:
    """Every line of a JSON-lines file that parses to an object, in order."""
    out: list[dict] = []
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for line in text.splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            out.append(entry)
    return out


def _index(entries: list[dict]) -> dict[str, dict]:
    """Newest line by message file stem and by message id."""
    out: dict[str, dict] = {}
    for entry in entries:
        for key in (entry.get("msg_id"), entry.get("id")):
            if key:
                out[str(key)] = entry
    return out


class Logs:
    """The routing log and the sent log of one track, read once."""

    def __init__(self, track_dir: Path) -> None:
        inst = Path(track_dir) / ".instances"
        self.routing = read_jsonl(inst / ".routing-log.jsonl")
        self.sent = read_jsonl(_sent_log.sent_log_path(Path(track_dir)))
        self._routed = _index(self.routing)
        self._sent = _index(self.sent)

    def routed(self, ref) -> dict | None:
        """Newest routing-log line of the message `ref` names, or None."""
        return self._routed.get(_sent_log.strip_md(str(ref))) if ref else None

    def sent_line(self, ref) -> dict | None:
        """Newest sent-log line of the message `ref` names, or None."""
        return self._sent.get(_sent_log.strip_md(str(ref))) if ref else None


@dataclass
class Followup:
    path: Path
    state: str  # active | blocked | completed
    source: str | None  # stem of the message it was made from
    mtime: float


class Followups:
    """The followups of one instance, by folder.

    `followup/` and `blocked-on-trigger/` hold few files: each is opened
    for its `msg_id:` (followup_source_stem). `.completed/` holds
    hundreds and is listed only when a lookup did not end in the other
    two; there the source is taken from the file name alone
    (`{boot time}-{message stem}`, the name BOOT gives a followup) and
    no file is opened. A completed followup filed by hand under another
    name is therefore not found, and mail about it stays.
    """

    def __init__(self, base: Path) -> None:
        self._root = Path(base) / "followup"
        self._held: list[Followup] | None = None
        self._done: list[Followup] | None = None

    def _names(self, sub: str) -> tuple[Path, list[str]]:
        d = self._root / sub if sub else self._root
        try:
            names = sorted(n for n in os.listdir(d) if n.endswith(".md") and not n.startswith("."))
        except OSError:
            names = []
        return d, names

    def _read_held(self, sub: str, state: str) -> list[Followup]:
        d, names = self._names(sub)
        out: list[Followup] = []
        for name in names:
            p = d / name
            try:
                if not p.is_file():
                    continue
                mtime = p.stat().st_mtime
            except OSError:
                continue
            out.append(Followup(p, state, followup_source_stem(p), mtime))
        return out

    def held(self) -> list[Followup]:
        if self._held is None:
            self._held = self._read_held("", "active") + self._read_held(
                "blocked-on-trigger", "blocked"
            )
        return self._held

    def completed(self) -> list[Followup]:
        """Completed followups, by file name; `mtime` is not read yet."""
        if self._done is None:
            d, names = self._names(".completed")
            self._done = [
                Followup(d / n, "completed", source_stem_from_head(n[:-3], ""), -1.0)
                for n in names
            ]
        return self._done

    def completed_where(self, test) -> list[Followup]:
        """The completed followups `test` accepts, with their mtime read."""
        out: list[Followup] = []
        for fup in self.completed():
            if not test(fup):
                continue
            try:
                fup.mtime = fup.path.stat().st_mtime
            except OSError:
                continue  # gone since the folder was listed
            out.append(fup)
        return out

    def made_from(self, stem: str) -> Followup | None:
        """The followup made from the message with this file stem:
        active first, then blocked, then completed."""
        if not stem:
            return None
        for fup in self.held():
            if fup.source == stem:
                return fup
        done = self.completed_where(lambda f: f.source == stem)
        return done[0] if done else None


@dataclass
class Message:
    """One unread message in a busy instance's inbox."""

    path: Path
    line: dict | None  # its newest routing-log line for this instance
    since: float  # routed at; the file's modification time without a line
    mtime: float
    fm: dict[str, str] = field(default_factory=dict)
    work: Followup | None = None

    @property
    def stem(self) -> str:
        return self.path.stem

    def get(self, key: str) -> str | None:
        val = self.fm.get(key)
        if val is None:
            return None
        val = val.strip().strip("'\"").strip()
        return val if val and val != "null" else None


def read_head(path: Path) -> dict[str, str]:
    """Top-level frontmatter keys of a message, from its first 4 KB."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return first_frontmatter(fh.read(_HEAD_BYTES).lstrip("\ufeff"))
    except OSError:
        return {}


def _names(text: str, fup: Followup) -> bool:
    """Rule 3's test: the text holds the followup's stem or its source's."""
    return any(k and k in text for k in (fup.path.stem, fup.source))


def _named(msg, logs, fups, unread, seen) -> Followup | None:
    """The followup a rule-3 message names (design section 5, step 3).

    Among the files the instance holds (active and blocked followups,
    other unread messages) the most recently modified match decides, as
    in `_find_held_work_ref`. An unread message resolves to whatever it
    resolves to. With no such match, a completed followup that is named
    is the work: it was held when the message was routed.
    """
    try:
        text = msg.path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    best: tuple[float, object] | None = None
    for fup in fups.held():
        if _names(text, fup) and (best is None or fup.mtime > best[0]):
            best = (fup.mtime, fup)
    for stem, other in unread.items():
        if stem != msg.stem and stem in text:
            if best is None or other.mtime > best[0]:
                best = (other.mtime, other)
    if best is not None:
        hit = best[1]
        if isinstance(hit, Followup):
            return hit
        return resolve(hit, logs, fups, unread, seen)
    done = fups.completed_where(lambda f: _names(text, f))
    return max(done, key=lambda f: f.mtime, default=None)


def resolve(msg, logs, fups, unread, seen=None) -> Followup | None:
    """The followup on the busy instance that `msg` is about, or None.

    Steps 1 and 2: follow `in_reply_to`. A value found in the routing
    log names a received message X, and the work is the followup made
    from X; when X is itself still unread on this instance, the work is
    what X resolves to. A value found in the sent log is a message this
    track sent, and the chain goes on with that message's `in_reply_to`.
    Five lookups at most. Step 3: a message routed by rule 3
    (`held-work-ref`) resolves to the followup its text names.
    """
    seen = set() if seen is None else seen
    if msg.stem in seen or len(seen) >= MAX_STEPS:
        return None
    seen.add(msg.stem)
    ref = msg.get("in_reply_to")
    for _ in range(MAX_STEPS):
        if not ref:
            break
        hit = logs.routed(ref)
        if hit is not None:
            src = str(hit.get("msg_id") or "")
            fup = fups.made_from(src)
            if fup is not None:
                return fup
            if src in unread and src != msg.stem:
                return resolve(unread[src], logs, fups, unread, seen)
            break
        sent = logs.sent_line(ref)
        if sent is None:
            break
        ref = sent.get("in_reply_to")
    if msg.line is not None and msg.line.get("reason") == "held-work-ref":
        return _named(msg, logs, fups, unread, seen)
    return None


def sent_since(logs: Logs, n: int, wake_start: float, source: str | None) -> bool:
    """True when instance n sent, at or after `wake_start`, a message
    whose reply chain reaches the message with file stem `source`."""
    if not source:
        return False
    targets = {source}
    src_line = logs.routed(source)
    if src_line is not None and src_line.get("id"):
        targets.add(str(src_line["id"]))
    for entry in logs.sent:
        if entry.get("instance") != n:
            continue
        at = epoch(entry.get("at"))
        if at is None or at < wake_start:
            continue
        ref = entry.get("in_reply_to")
        for _ in range(MAX_STEPS):
            if not ref:
                break
            ref = _sent_log.strip_md(str(ref))
            if ref in targets:
                return True
            nxt = logs.routed(ref) or logs.sent_line(ref)
            if nxt is None:
                break
            ref = nxt.get("in_reply_to")
    return False


def is_pinned(msg: Message) -> bool:
    try:
        int(msg.get("instance") or "")
    except ValueError:
        return False
    return True


def own_class(msg, n: int, wake_start: float, logs: Logs) -> tuple[str, str]:
    """(decision, cause) of one message alone: the first cause that holds."""
    fup = msg.work
    if is_pinned(msg):
        return STAY, "pin"
    if not gets_followup(msg.get("kind")):
        return STAY, "kind"
    if fup is None:
        return STAY, "unresolved"
    if fup.state == "active":
        return STAY, "in-hands-active"
    if fup.mtime >= wake_start:
        return STAY, "in-hands-modified"
    if sent_since(logs, n, wake_start, fup.source):
        return STAY, "in-hands-sent"
    if fup.state == "blocked":
        return WOULD_MOVE, "parked-blocked"
    return WOULD_MOVE, "parked-completed"


def decide_group(own: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """A group moves whole or not at all. With one member that stays, a
    member that would move alone stays too, with that member's cause
    (the first staying member in file-name order)."""
    stays = next((c for c in own if c[0] == STAY), None)
    if stays is None:
        return own
    return [c if c[0] == STAY else stays for c in own]
