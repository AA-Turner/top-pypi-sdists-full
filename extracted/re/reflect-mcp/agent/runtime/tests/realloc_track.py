# @scry.entry
# id: code.test-inbox-reallocation-track-builder~6b92442e
# kind: code
# status: active
# weight: 0.5
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:tests"
#   - "tests"
#   - "topic:reallocation"
#   - "reallocation"
#   - "test-helper"
# summary: >
#   Test helper for the inbox reallocation tests: builds a temporary
#   track folder with instances, wake.lock files, unread mail, routing
#   log and sent log lines and followups at given modification times,
#   runs one routing pass (_route_inbox) with the step's clock set to a
#   given time, and checks after every pass that no file other than the
#   decision log changed. Not a test file. Also: Track builder,
#   realloc_track, fake clock, dead pid, snapshot of bytes, nothing
#   moves.
# rationale: >
#   Three test files rebuild the same folders; one builder keeps the
#   layout (instance 0 in the track folder, others in .instances/<n>/)
#   in one place.
# applies: >
#   writing a test for inbox reallocation, building a temporary track
#   with a busy instance, checking that a routing pass moved nothing
# seeded_questions:
#   - "How do the reallocation tests build a busy instance?"
#   - "realloc_track Track builder"
# @scry.entry.end
"""Builder of a temporary track for the inbox reallocation tests."""
from __future__ import annotations

import calendar
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from agent.runtime import dispatch
from agent.runtime.lib import inbox_reallocation as realloc


def ts(iso: str) -> float:
    """Epoch seconds of `2026-12-17T17:53:10Z`."""
    return float(calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")))


def dead_pid() -> int:
    """A process id that no longer names a process."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


class Track:
    def __init__(self, tmp_path: Path, name: str = "demo-worker") -> None:
        self.dir = tmp_path / "tracks" / name
        (self.dir / "inbox").mkdir(parents=True)
        (self.dir / ".instances").mkdir()
        self.log_file = realloc.log_path(self.dir)
        self.routing_log = self.dir / ".instances" / ".routing-log.jsonl"
        self.sent_log = self.dir / ".instances" / ".sent-log.jsonl"

    # -- folders ---------------------------------------------------------
    def base(self, n: int) -> Path:
        d = self.dir if n == 0 else self.dir / ".instances" / str(n)
        d.mkdir(parents=True, exist_ok=True)
        return d

    def inbox(self, n: int) -> Path:
        d = self.dir / "inbox" / ".routing-n0" if n == 0 else self.base(n) / "inbox"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # -- instances -------------------------------------------------------
    def busy(self, n: int, since: str, pid: int | None = None) -> str:
        """Instance n is in a wake that started at `since`. Returns its wake id."""
        base = self.base(n)
        wake_id = f"{since.replace(':', '-')}_{self.dir.name}_n{n:03d}"
        (base / "wake.lock").write_text(f"{pid or os.getpid()}\n")
        (base / "last-wake-start.timestamp").write_text(f"{int(ts(since))}\n")
        (base / "status.yaml").write_text(f"state: running\nwake_id: {wake_id}\n")
        return wake_id

    def idle(self, n: int) -> None:
        self.inbox(n)

    # -- logs ------------------------------------------------------------
    @staticmethod
    def _append(path: Path, entry: dict) -> None:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")

    def routed(self, at: str, stem: str, n: int, reason: str,
               id: str | None = None, in_reply_to: str | None = None) -> None:
        entry: dict = {"at": at, "msg_id": stem, "instance": n, "reason": reason}
        if id:
            entry["id"] = id
        if in_reply_to:
            entry["in_reply_to"] = in_reply_to
        self._append(self.routing_log, entry)

    def sent(self, at: str, n: int, id: str, in_reply_to: str | None = None,
             stem: str | None = None, to: str = "originator", kind: str = "report") -> None:
        entry: dict = {"at": at, "id": id, "msg_id": stem or f"sent-{id}",
                       "instance": n, "to": to, "kind": kind}
        if in_reply_to:
            entry["in_reply_to"] = in_reply_to
        self._append(self.sent_log, entry)

    # -- mail and followups ---------------------------------------------
    def message(self, n: int | None, stem: str, written: str, *,
                routed: str | None = None, reason: str = "reply-to-sent",
                id: str | None = None, in_reply_to: str | None = None,
                kind: str = "request", pin: int | None = None, body: str = "Text.\n",
                ) -> Path:
        """An unread message. n=None puts it in the track's inbox/ (new
        mail); a number puts it in that instance's inbox. `routed` adds
        its routing-log line."""
        folder = self.dir / "inbox" if n is None else self.inbox(n)
        lines = ["---", "schema_version: 1"]
        if id:
            lines.append(f"id: {id}")
        lines += ["from: architect", f"to: {self.dir.name}", f"kind: {kind}",
                  f'subject: "{stem}"']
        if in_reply_to:
            lines.append(f"in_reply_to: {in_reply_to}")
        if pin is not None:
            lines.append(f"instance: {pin}")
        path = folder / f"{stem}.md"
        path.write_text("\n".join(lines) + "\n---\n\n" + body, encoding="utf-8")
        os.utime(path, (ts(written), ts(written)))
        if routed is not None and n is not None:
            self.routed(routed, stem, n, reason, id, in_reply_to)
        return path

    def followup(self, n: int, state: str, name: str, modified: str,
                 source: str | None = None) -> Path:
        """A followup of instance n. state: active | blocked | completed.
        `source` is the stem of the message it was made from (msg_id)."""
        sub = {"active": "", "blocked": "blocked-on-trigger", "completed": ".completed"}[state]
        folder = self.base(n) / "followup" / sub if sub else self.base(n) / "followup"
        folder.mkdir(parents=True, exist_ok=True)
        head = f"---\nmsg_id: {source}\nstatus: open\n---\n\n" if source else ""
        path = folder / (name if name.endswith(".md") else name + ".md")
        path.write_text(head + f"# Followup: {name}\n", encoding="utf-8")
        os.utime(path, (ts(modified), ts(modified)))
        return path

    # -- one pass --------------------------------------------------------
    def snapshot(self) -> dict[str, bytes]:
        """Path and bytes of every file of the track except the decision
        log and the routing lock."""
        out: dict[str, bytes] = {}
        for p in sorted(self.dir.rglob("*")):
            if p.is_file() and p != self.log_file and p.name != ".routing.lock":
                out[str(p.relative_to(self.dir))] = p.read_bytes()
        return out

    def run(self, clock: str, monkeypatch, max_instances: int = 10,
            new_mail: bool = False) -> list[dict]:
        """One routing pass with the step's clock at `clock`. Returns the
        lines the pass added to the decision log. Unless `new_mail`,
        fails when the pass changed, moved, added or removed any file
        other than the decision log."""
        before_lines = self.lines()
        before = self.snapshot()
        monkeypatch.setattr(realloc, "_now", lambda: ts(clock))
        dispatch._route_inbox(self.dir, max_instances)
        if not new_mail:
            after = self.snapshot()
            assert after.keys() == before.keys(), (
                f"files moved: {sorted(set(after) ^ set(before))}")
            changed = [k for k in before if before[k] != after[k]]
            assert not changed, f"files changed: {changed}"
        return self.lines()[len(before_lines):]

    def lines(self) -> list[dict]:
        if not self.log_file.is_file():
            return []
        return [json.loads(line) for line in self.log_file.read_text().splitlines()]


def by_msg(lines: list[dict]) -> dict[str, dict]:
    return {line["msg_id"]: line for line in lines}
