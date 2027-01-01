# @scry.entry
# id: code.tour-work-feed~e1b6aace
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:tour-mode", "tour-mode", "topic:work-feed", "work-feed",
#        "topic:dashboard", "dashboard", "topic:redaction", "redaction",
#        "topic:transcript", "transcript"]
# summary: >
#   The work feed of tour mode (plan unit U5): a running wake's file
#   edits, writes, commands with output and other tool calls, read from
#   its transcript.jsonl on request for a signed-in reader (the /tour page no longer reads it),
#   plus the changes shell commands made, read from the wake's claimed
#   worktrees every 5 s (U6, agent/lib/tour_worktree.py).
#   Nothing is written to disk and nothing leaves the box. Every string
#   goes through secret_redact before it is cut; cut fields are named in
#   `cut`. A wake with a call that tour_private calls private returns
#   nothing until it ends, and so does a wake whose transcript cannot be
#   judged (fail closed). Parsed events are held in memory per wake and
#   served after a cursor "<generation>:<index>"; a new generation
#   (restart, new session attempt, changed secrets) resends from the
#   start with reset=true. Also: work feed, code view data, live diffs,
#   commands and tool calls, U5, work_feed, FeedStore, private wake
#   dropped, cursor, not the air feed.
# rationale: >
#   The code view shows real code and commands, so the two rules that
#   keep a screen safe (private paths, saved secrets) have to sit where
#   the events are made, not in the page.
# applies: >
#   changing what the work feed returns, debugging an empty or
#   dropped work feed, adding an event
#   type to the work feed
# seeded_questions:
#   - "What does the work feed return of a wake's diffs and commands?"
#   - "Why does the work feed return nothing for a wake?"
#   - "work feed cursor reset generation"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""A running wake's edits, commands and tool calls, read on request.

This is not the air feed: it ignores the public marks and may only be
served to the instance's owner on a signed-in page.
"""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import threading
import time
from collections import OrderedDict
from pathlib import Path

from agent.dashboard.core import wake_log
from agent.lib import secret_redact
from agent.lib.tour_command import next_cwd
from agent.lib.tour_marks import Marks
from agent.lib.tour_private import PrivateRules
from agent.lib.tour_worktree import WorktreeError, WorktreeTracker

_log = logging.getLogger(__name__)

#: The most characters of each string an event carries.
LIMITS = {"name": 120, "path": 500, "old": 300_000, "new": 300_000,
          "content": 300_000, "line": 4000, "output": 8000, "args": 500}
#: Events held per wake; older ones are forgotten.
MAX_EVENTS = 1000
#: Events in one answer.
PAGE = 200
#: Wakes held in memory.
MAX_FEEDS = 24
#: The claimed worktrees are read at most this often.
TREE_EVERY_S = 5.0
#: What the harness appends when it puts the shell back.
_SHELL_RESET = re.compile(r"^Shell cwd was reset to (.+)$", re.M)


class _Feed:
    def __init__(self, ino: int, known, cwd: str) -> None:
        self.gen = secrets.token_hex(4)
        self.ino = ino
        self.known = known          # the redaction pattern the events were made with
        self.cwd: str | None = cwd   # the shell's folder; None: unknown
        self.offset = 0
        self.base = 0               # index of events[0]
        self.events: list[dict] = []
        # tool_use id -> ("command" | "call", the folder after it)
        self.calls: dict[str, tuple[str, str | None]] = {}
        self.private = False
        # What shell commands changed, read from the wake's worktrees.
        self.tracker = WorktreeTracker()
        self.tree_at = 0.0
        self.tree_seq = 0


def _event(kind: str, call_id: str, **fields) -> dict:
    """One event: every string redacted, then cut to its limit."""
    out: dict = {"kind": kind, "id": call_id, "cut": []}
    for key, value in fields.items():
        if not isinstance(value, str):
            out[key] = value
            continue
        text = secret_redact.redact(value)[0]
        limit = LIMITS.get(key)
        if limit is not None and len(text) > limit:
            text = text[:limit]
            out["cut"].append(key)
        out[key] = text
    return out


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def _call_events(name: str, call_id: str, inp: dict) -> list[dict]:
    path = _text(inp.get("file_path"))
    if name == "Edit":
        return [_event("edit", call_id, path=path, old=_text(inp.get("old_string")),
                       new=_text(inp.get("new_string")))]
    if name == "MultiEdit" and isinstance(inp.get("edits"), list):
        return [_event("edit", call_id, path=path, old=_text(e.get("old_string")),
                       new=_text(e.get("new_string")))
                for e in inp["edits"] if isinstance(e, dict)]
    if name == "Write":
        return [_event("write", call_id, path=path, content=_text(inp.get("content")))]
    if name == "Bash":
        return [_event("command", call_id, line=_text(inp.get("command")))]
    args = json.dumps(inp, ensure_ascii=False, separators=(", ", ": ")) if inp else ""
    return [_event("tool", call_id, name=name, args=args)]


class FeedStore:
    """The parsed feeds of the wakes someone is watching."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self._feeds: OrderedDict[Path, _Feed] = OrderedDict()
        self._lock = threading.Lock()

    def read(self, transcript: Path, cursor: str = "", trees: bool = True) -> dict:
        """{items, cursor, reset, dropped, more} after ``cursor``."""
        with self._lock:
            try:
                feed = self._update(Path(transcript), trees)
            except Exception:  # noqa: BLE001 - fail closed: show nothing
                _log.exception("work feed: cannot read %s", transcript)
                self._feeds.pop(Path(transcript), None)
                return _answer([], "", dropped=True)
            if feed is None:
                return _answer([], "", reset=bool(cursor))
            if feed.private:
                return _answer([], "", dropped=True)
            gen, _, index = cursor.partition(":")
            total = feed.base + len(feed.events)
            at = int(index) if gen == feed.gen and index.isdigit() else None
            reset = bool(cursor) and at is None
            at = min(max(at if at is not None else feed.base, feed.base), total)
            items = feed.events[at - feed.base:at - feed.base + PAGE]
            end = at + len(items)
            return _answer(items, f"{feed.gen}:{end}", reset=reset, more=end < total)

    def dropped(self, transcript: Path) -> bool:
        """True when this wake's work feed shows nothing."""
        # No worktree read here: the wake list asks this of every running
        # wake, and each read costs a second of git.
        return self.read(transcript, trees=False)["dropped"]

    def _update(self, path: Path, trees: bool) -> _Feed | None:
        try:
            st = path.stat()
        except OSError:
            return None
        known = secret_redact.known()[1]
        feed = self._feeds.get(path)
        rules = PrivateRules.load(self.root)
        if (feed is None or feed.ino != st.st_ino or st.st_size < feed.offset
                or feed.known is not known):
            feed = _Feed(st.st_ino, known, str(self.root))
            # A retried session starts a new transcript.jsonl; what the
            # earlier attempts touched still counts.
            for earlier in sorted(path.parent.glob("transcript.attempt-*.jsonl")):
                probe = _Feed(0, known, feed.cwd)
                self._scan(earlier, probe, rules)
                feed.private = feed.private or probe.private
            self._feeds[path] = feed
        self._feeds.move_to_end(path)
        while len(self._feeds) > MAX_FEEDS:
            self._feeds.popitem(last=False)
        self._scan(path, feed, rules)
        if trees and not feed.private and time.monotonic() - feed.tree_at >= TREE_EVERY_S:
            feed.tree_at = time.monotonic()
            self._scan_trees(path.parent.name, feed, rules)
        return feed

    def _scan_trees(self, wake_id: str, feed: _Feed, rules: PrivateRules) -> None:
        """Changes no Edit or Write call showed: shell commands'."""
        try:
            marks = Marks.load(self.root)
            repos = [str(self.root), *(r.root for r in marks.public_repos)] if marks else [str(self.root)]
            changes = feed.tracker.scan(repos, wake_id)
        except (WorktreeError, OSError, ValueError):
            _log.warning("work feed: cannot read the worktrees of %s", wake_id, exc_info=True)
            return
        if any(rules.path_is_private(rel, cwd=repo) for repo, rel in feed.tracker.touched):
            feed.private = True
            feed.events.clear()
            return
        for change in changes:
            if rules.path_is_private(change["path"]):
                feed.private = True
                feed.events.clear()
                return
            feed.tree_seq += 1
            fields = {k: v for k, v in change.items() if k not in ("type", "full")}
            feed.events.append(_event(change["type"], f"wt{feed.tree_seq}", **fields))

    def _scan(self, path: Path, feed: _Feed, rules: PrivateRules) -> None:
        more = True
        while more and not feed.private:
            lines, offset, more = wake_log.read_chunk(path, feed.offset)
            for raw in lines:
                self._line(raw, feed, rules)
                if feed.private:
                    break
            if offset == feed.offset:
                break
            feed.offset = offset
        extra = len(feed.events) - MAX_EVENTS
        if extra > 0:
            del feed.events[:extra]
            feed.base += extra

    def _line(self, raw: bytes, feed: _Feed, rules: PrivateRules) -> None:
        raw = raw.strip()
        if not raw:
            return
        try:
            ev = json.loads(raw)
            typ, data = ev.get("type"), ev.get("data")
        except (ValueError, AttributeError):
            feed.private = True      # a line nobody can judge
            return
        if not isinstance(data, dict):
            return
        if typ == "SystemMessage" and isinstance(data.get("data"), dict):
            feed.cwd = _text(data["data"].get("cwd")) or feed.cwd
            return
        # A subagent's calls do not move the wake's shell.
        sub = bool(data.get("parent_tool_use_id"))
        content = data.get("content")
        if not isinstance(content, list):
            return
        for block in content:
            if not isinstance(block, dict):
                continue
            if typ == "AssistantMessage" and "name" in block and "input" in block:
                name = str(block["name"])
                inp = block["input"] if isinstance(block["input"], dict) else {}
                if rules.call_is_private(name, inp, cwd=feed.cwd):
                    feed.private = True
                    feed.events.clear()
                    return
                call_id = _text(block.get("id"))
                path = _text(inp.get("file_path"))
                if path and name in ("Edit", "Write", "MultiEdit"):
                    path = os.path.join(feed.cwd or str(self.root), path)
                    if name == "MultiEdit":
                        for e in inp.get("edits") or []:
                            if isinstance(e, dict):
                                feed.tracker.call(call_id, "Edit", path, e)
                    else:
                        feed.tracker.call(call_id, name, path, inp)
                if name == "Bash":
                    after = feed.cwd if sub else next_cwd(_text(inp.get("command")), feed.cwd)
                    feed.calls[call_id] = ("command", after)
                else:
                    feed.calls[call_id] = ("call", None)
                feed.events.extend(_call_events(name, call_id, inp))
            elif typ == "UserMessage" and "tool_use_id" in block:
                call_id = _text(block.get("tool_use_id"))
                kind, after = feed.calls.pop(call_id, (None, None))
                failed = bool(block.get("is_error"))
                feed.tracker.result(call_id, failed)
                if kind == "command":
                    text = wake_log.result_text(block.get("content"))
                    if not sub:
                        if not failed:
                            feed.cwd = after
                        back = _SHELL_RESET.findall(text)
                        if back:
                            feed.cwd = back[-1].strip()
                    feed.events.append(_event("output", call_id, error=failed, output=text))
                elif kind == "call" and failed:
                    # An edit that did not happen must not stay on screen.
                    feed.events.append(_event("failed", call_id))


def _answer(items: list[dict], cursor: str, *, reset: bool = False,
            dropped: bool = False, more: bool = False) -> dict:
    return {"items": items, "cursor": cursor, "reset": reset,
            "dropped": dropped, "more": more}


_stores: dict[str, FeedStore] = {}


def store(root: Path) -> FeedStore:
    """The one store of a project root."""
    return _stores.setdefault(str(root), FeedStore(root))
