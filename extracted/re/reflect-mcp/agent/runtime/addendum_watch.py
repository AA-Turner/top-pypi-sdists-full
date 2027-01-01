# @scry.entry
# id: code.addendum-watch~88db69f4
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:addendum", "addendum", "topic:inbox", "inbox",
#        "topic:runtime", "runtime", "scope:runtime"]
# summary: >
#   How a running wake learns of an addendum to work it holds. The channel
#   poll calls it every 5 seconds: an unread message in this instance's own
#   inbox that replies (in_reply_to) to a message this wake read, or to one
#   this instance holds an open followup for, is added to the conversation
#   with client.query() and never client.interrupt(). Also: announce,
#   ANNOUNCED, interrupt.log, amendment mid-wake, reply to a running wake,
#   inbox poll, consume by id.
# rationale: >
#   A correction that waits for the next wake arrives after the wake has
#   built and committed what it corrects.
# applies: >
#   changing how a running wake learns of new mail, debugging an addendum
#   that was not announced, changing the channel poll
# seeded_questions:
#   - "How does a running wake learn of an addendum?"
#   - "Why was my reply not announced to the running wake?"
#   - "[ANNOUNCED] interrupt.log"
# @scry.entry.end
"""design.addendum-one-send~6f605947, section 3.3 and unit U3."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Callable

from agent.lib.inbox_followup import consumed_dirs, unread_sources
from agent.lib.inbox_protocol import parse_frontmatter_block, read_kind
from agent.lib.message_index import read_id
from agent.runtime.inbox_ready import unfinished_reason

_NOT_ANNOUNCED_KINDS = ("readback", "broadcast")
# A rename's ctime comes from the kernel's coarse clock, which can read a few
# milliseconds behind time.time().
_CLOCK_SLACK_S = 2.0
_ID_LINE = re.compile(r"^id:[ \t]*['\"]?([^\s'\"]+)", re.M)
_MSG_ID_LINE = re.compile(r"^msg_id:[ \t]*['\"]?([^\s'\"]+)", re.M)


class AddendumWatch:
    """One per wake: what has been announced is remembered across the
    wake's sessions."""

    def __init__(self, *, instance_dir: Path, track_dir: Path, instance: int,
                 track: str, since: float, log: Callable[[str], None]):
        self.instance_dir = instance_dir
        self.track_dir = track_dir
        self.instance = instance
        self.track = track
        self.since = since  # when the wake started, before its inbox sweep
        self.log = log
        self.announced: set[str] = set()

    async def announce(self, client) -> None:
        """Tell the model of each new addendum. The file is left where it
        is: `reflect inbox consume --id` is what marks it read."""
        for msg_id, note in self.pending():
            try:
                await client.query(note)
            except Exception as exc:  # noqa: BLE001 — the next poll tries again
                print(f"⚠️  addendum notice not handed over: {exc}", file=sys.stderr)
                continue
            self.announced.add(msg_id)
            self.log(f"[ANNOUNCED] {msg_id}")

    def pending(self) -> list[tuple[str, str]]:
        """(message id, note) for each unread message to announce now."""
        out: list[tuple[str, str]] = []
        held: set[str] | None = None
        for folder, done in unread_sources(self.instance_dir, self.track_dir, self.instance):
            for path in sorted(folder.glob("*.md")):
                if (done / path.name).exists() or unfinished_reason(path) is not None:
                    continue
                # The line reader the dispatcher routes by: an email reply's
                # unquoted `subject: Re: "..."` is not valid YAML.
                try:
                    text = path.read_text(errors="replace")
                except OSError:
                    continue
                fm = parse_frontmatter_block(text)[0] or {}
                # An email reply has no id: `consume --id` takes its stem.
                msg_id = str(fm.get("id") or "").strip() or path.stem
                reply_to = str(fm.get("in_reply_to") or "").strip()
                if not reply_to or msg_id in self.announced:
                    continue
                if read_kind(fm.get("kind")) in _NOT_ANNOUNCED_KINDS:
                    continue
                if held is None:
                    held = self._held()
                if reply_to.removesuffix(".md") not in held and not self._read_this_wake(reply_to):
                    continue
                subject = " ".join(str(fm.get("subject") or path.stem).split())
                out.append((msg_id, (
                    f'An addendum arrived for work you hold: "{subject}", from '
                    f'{str(fm.get("from") or "an unnamed sender")}. Run '
                    f"`reflect inbox consume {self.track} --id {msg_id}` now. It "
                    "prints the message, marks it read and files its followup. Act "
                    "on it before you commit or report the work it changes."
                )))
        return out

    def _held(self) -> set[str]:
        """Ids and file stems of the messages this instance has an open
        followup for (a blocked one is still open)."""
        held: set[str] = set()
        base = self.instance_dir / "followup"
        for folder in (base, base / "blocked-on-trigger"):
            for path in folder.glob("*.md"):
                try:
                    text = path.read_text(errors="replace")
                except OSError:
                    continue
                # The first `id:` line is the copied message's own.
                for pattern in (_ID_LINE, _MSG_ID_LINE):
                    m = pattern.search(text)
                    if m:
                        held.add(m[1])
        return held

    def _read_this_wake(self, reply_to: str) -> bool:
        """True when the message named moved to one of this instance's
        consumed folders since the wake started. ``reply_to`` is an id, or a
        file stem (email replies)."""
        stem = reply_to.removesuffix(".md")
        for folder in consumed_dirs(self.instance_dir, self.instance):
            for path in folder.glob("*.md"):
                try:
                    if path.stat().st_ctime < self.since - _CLOCK_SLACK_S:
                        continue
                    if path.stem == stem or read_id(str(path)) == reply_to:
                        return True
                except OSError:
                    continue
        return False
