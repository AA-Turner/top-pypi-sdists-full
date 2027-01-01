# @scry.entry
# id: code.tour-wake~83ebd19a
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   Turns one wake's transcript tool calls and results into tour air
#   events: activity words with the listed tool or program name
#   (agent/lib/tour_names.py), counts, turns, tests, edits, writes,
#   commands, commit subjects checked against the repo's files, a public
#   track's focus and plan (screened by tour_text; withdrawn with a hush
#   event after a private repo), drop on a private path, content stop
#   after a private repo. Changes made by
#   shell commands come from the wake's claimed worktrees (U6,
#   agent/lib/tour_worktree.py), public files only. An aired edit also
#   carries its whole file for the signed-in page, which the air log does
#   not keep (agent/lib/tour_full.py). Never reads model
#   text or thinking. Also: WakeFeed, new_state, cut, key shapes held
#   back, heredoc diffs.
# rationale: >
#   What one tool call may publish depends on what the wake touched
#   before it, so the state is kept per wake.
# applies: >
#   adding an air event type, changing what a tool call publishes,
#   debugging counts on /tour
# seeded_questions:
#   - "Which tool calls become air feed events?"
#   - "Do shell command edits reach the air log?"
#   - "tour wake feed commit subjects counts"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Turns one wake's transcript lines into air events.

Only tool calls and their results are read: never the model's text or
thinking. ``WakeFeed.state`` is JSON and is kept between passes.
"""
from __future__ import annotations

import difflib
import hashlib
import os
import re
import subprocess

from agent.lib import tour_full
from agent.lib.tour_command import read_command, touches_private_repo
from agent.lib.tour_marks import Marks
from agent.lib.tour_text import KEY_SHAPES, screen
from agent.lib.tour_worktree import WorktreeError, WorktreeTracker

MAX_CHARS = 4000
MAX_LINES = 120
_FILE_TOOLS = {"Read", "Edit", "Write", "NotebookEdit"}
# The only calls whose text airs, and the one argument read from each.
_SAY_TOOLS = {f"mcp__{server}__set_{word}": word
              for server in ("reflect", "reflect-wake") for word in ("focus", "plan")}


def cut(text: str) -> tuple[str, bool]:
    lines = text.split("\n")
    short = "\n".join(lines[:MAX_LINES])[:MAX_CHARS]
    return short, short != text


def _put(event: dict, key: str, value: str) -> None:
    if KEY_SHAPES.search(value):
        event[key] = "[held back: looks like a key]"
        return
    event[key], was_cut = cut(value)
    if was_cut:
        event["cut"] = True


def _result_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            str(c.get("text", "")) for c in content
            if isinstance(c, dict) and c.get("type") == "text"
        )
    return ""


def _line_counts(old: str, new: str) -> tuple[int, int]:
    added = removed = 0
    a, b = old.splitlines(), new.splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag != "equal":
            removed += i2 - i1
            added += j2 - j1
    return added, removed


def _keep_full(event: dict, full: dict) -> None:
    """The whole change, beside the cut one, for the signed-in page."""
    if not any(KEY_SHAPES.search(text) for text in full.values()):
        event["full"] = full


def new_state(track: str, n: int, started: float, cwd: str) -> dict:
    return {
        "track": track, "n": n, "started": started, "cwd": cwd, "offset": 0,
        "dropped": False, "private_repo": False, "public_work": False,
        "announced": False, "logged": False, "word": None, "name": None, "message_id": None, "turns": 0,
        "files": [], "added": 0, "removed": 0, "passed": 0, "failed": 0,
        "pending": {}, "commits": [], "stats": None, "worktrees": {},
    }


class WakeFeed:
    def __init__(self, marks: Marks, wake_id: str, state: dict, quiet: bool = False):
        self.marks = marks
        self.wake = wake_id
        self.s = state
        self.quiet = quiet  # a late first look: counts only, no old content
        self.events: list[dict] = []
        self.tracker = WorktreeTracker(state.setdefault("worktrees", {}))

    @property
    def track_public(self) -> bool:
        return self.s["track"] in self.marks.public_tracks

    @property
    def aired(self) -> bool:
        return self.track_public or self.s["public_work"]

    def emit(self, kind: str, **fields) -> None:
        self.events.append({"type": kind, "wake": self.wake, "track": self.s["track"],
                            "instance": self.s["n"], **fields})

    def announce(self) -> None:
        if self.aired and not self.s["announced"] and not self.s["dropped"]:
            self.s["announced"] = True
            self.emit("start")

    def _went_private(self) -> None:
        """The wake ran in or named a private repo: its content stops, and
        the focus and plan it has shown are withdrawn."""
        if self.s["private_repo"]:
            return
        self.s["private_repo"] = True
        self.events = [e for e in self.events if e["type"] not in ("focus", "plan")]
        if self.s.get("spoke"):
            self.emit("hush")

    def drop(self) -> None:
        if self.s["dropped"]:
            return
        self.s.update(dropped=True, pending={}, worktrees={})
        self.events = []
        if self.s["logged"]:  # something of it is in the log already
            self.emit("drop")

    # ── transcript lines ─────────────────────────────────────────────

    def line(self, message: dict) -> None:
        """One parsed transcript line. Raises on a shape it cannot read."""
        if self.s["dropped"]:
            return
        kind, data = message["type"], message.get("data") or {}
        if kind == "SystemMessage":
            if data.get("subtype") == "init":
                cwd = (data.get("data") or {}).get("cwd")
                if isinstance(cwd, str):
                    self.s["cwd"] = cwd
            return
        if kind not in ("AssistantMessage", "UserMessage"):
            return
        content = data["content"]
        if isinstance(content, str):
            return
        sub = bool(data.get("parent_tool_use_id"))
        if kind == "AssistantMessage" and not sub:
            if data.get("message_id") != self.s["message_id"]:
                self.s["message_id"] = data.get("message_id")
                self.s["turns"] += 1
        for block in content:
            if self.s["dropped"]:
                return
            if kind == "AssistantMessage" and "name" in block and "input" in block:
                self._call(block, sub)
            elif kind == "UserMessage" and "tool_use_id" in block:
                self._result(block)

    def _call(self, block: dict, sub: bool) -> None:
        name, args = str(block["name"]), block["input"]
        cwd = self.s["cwd"]
        if self.marks.private.call_is_private(name, args, cwd):
            self.drop()
            return
        path = args.get("file_path") or args.get("notebook_path") or args.get("path")
        if isinstance(path, str) and self.marks.in_private_repo(path, cwd):
            self._went_private()
        if name == "Bash" and touches_private_repo(self.marks, args["command"], cwd):
            self._went_private()
        pending = {"name": name, "event": None, "word": "working", "sub": sub}
        label = self._label(name, args)
        if self.marks.is_data_tool(name):
            pending["word"] = self._data_word(name)
        elif name == "Bash":
            self._bash(args, pending)
        elif name in _FILE_TOOLS:
            self._file(name, args, pending)
        elif name in ("Grep", "Glob"):
            self._search(name, args, pending)
        else:
            pending["word"] = {"WebSearch": "searching", "WebFetch": "reading",
                               "Monitor": "waiting"}.get(name, "working")
            if label:
                pending["event"] = {"type": "call", "tool": label}
        if name in _SAY_TOOLS and not sub and self.track_public:
            self._say(_SAY_TOOLS[name], args, pending)
        self.announce()
        named = label if pending["word"] == "working" else None
        said = (pending["word"], named)
        if self.aired and not self.quiet and said != (self.s["word"], self.s.get("name")):
            self.s["word"], self.s["name"] = said
            self.emit("activity", word=pending["word"], **({"name": named} if named else {}))
        call = pending.pop("call", None)
        if call is not None:      # so that the worktree's diff leaves it out
            self.tracker.call(str(block["id"]), call[1], call[0], call[2])
        self.s["pending"][str(block["id"])] = pending

    def _label(self, name: str, args: dict) -> str | None:
        """The listed name of this call. Public tracks only, and none once
        the wake has been in a private repo."""
        if not self.track_public or self.s["private_repo"]:
            return None
        if name == "Bash":
            return self.marks.working_names.command(args["command"])
        return self.marks.working_names.tool(name, args)

    @staticmethod
    def _data_word(name: str) -> str:
        if name.startswith("mcp__scry__"):
            return "searching"
        if name.endswith("__report"):
            return "writing a report"
        if name.endswith(("__sleep", "__pause")):
            return "waiting"
        return "working"

    def _allow(self, pending: dict, event: dict, from_public_repo: bool) -> None:
        if self.s["private_repo"]:
            return
        if from_public_repo:
            self.s["public_work"] = True
        pending["event"] = event

    def _say(self, kind: str, args: dict, pending: dict) -> None:
        """A public track's focus or plan. A held one airs as an empty one."""
        value = args.get(kind)
        if not isinstance(value, str):
            return
        text, was_cut = screen(kind, value, self.marks)
        pending["said"] = {"type": kind, "text": text} | ({"cut": True} if was_cut else {})

    def _bash(self, args: dict, pending: dict) -> None:
        command, cwd = args["command"], self.s["cwd"]
        read = read_command(self.marks, command, cwd, self.track_public)
        pending.update(word=read.word, cwd_after=read.cwd, command=command[:4000])
        if read.airs:
            event = {"type": "command"}
            _put(event, "command", command)
            self._allow(pending, event, not self.track_public)

    def _file(self, name: str, args: dict, pending: dict) -> None:
        path = args.get("file_path") or args.get("notebook_path")
        if not isinstance(path, str):
            raise ValueError("file call with no path")
        if name == "Read":
            pending["word"] = "reading"
        else:
            pending["word"] = "writing a report" if "/reports/" in path else "editing"
            old = str(args.get("old_string", ""))
            new = str(args.get("new_string", args.get("content", args.get("new_source", ""))))
            added, removed = _line_counts(old, new)
            key = hashlib.sha1(path.encode()).hexdigest()[:12]
            pending["change"] = [key, added, removed]
        found = self.marks.path_airs(path, self.s["cwd"], self.track_public)
        if found is None:
            return
        event = {"repo": found[0], "path": found[1]}
        if name == "Edit":
            event["type"] = "edit"
            _put(event, "old", str(args["old_string"]))
            _put(event, "new", str(args["new_string"]))
        elif name == "Write":
            event["type"] = "write"
            _put(event, "content", str(args["content"]))
        else:
            event.update(type="call", tool=name)
        marked = self.marks.path_airs(path, self.s["cwd"], False) is not None
        if event["type"] in ("edit", "write"):
            pending["call"] = (os.path.join(self.s["cwd"] or str(self.marks.project_root), path), name, args)
            pending["full"] = [pending["call"][0], name, {
                k: args[k] for k in ("old_string", "new_string", "content", "replace_all") if k in args}]
        self._allow(pending, event, marked)

    def _search(self, name: str, args: dict, pending: dict) -> None:
        pending["word"] = "searching"
        cwd = self.s["cwd"]
        folder = args.get("path") or cwd
        pattern = str(args.get("pattern", ""))
        if folder is None or (name == "Glob" and (pattern.startswith("/") or ".." in pattern)):
            return
        found = self.marks.path_airs(folder, cwd, self.track_public,
                                     folder=os.path.isdir(folder))
        if found is None:
            return
        event = {"type": "call", "tool": name, "repo": found[0], "path": found[1]}
        _put(event, "args", pattern)
        self._allow(pending, event, self.marks.path_airs(
            folder, cwd, False, folder=os.path.isdir(folder)) is not None)

    def _result(self, block: dict) -> None:
        pending = self.s["pending"].pop(str(block["tool_use_id"]), None)
        if pending is None:
            return
        failed = bool(block.get("is_error"))
        self.tracker.result(str(block["tool_use_id"]), failed)
        text = _result_text(block.get("content"))
        if "change" in pending and not failed:
            key, added, removed = pending["change"]
            if key not in self.s["files"]:
                self.s["files"].append(key)
            self.s["added"] += added
            self.s["removed"] += removed
        if pending["word"] == "testing":
            for field in ("passed", "failed"):
                found = re.findall(rf"(\d+) {field}\b", text)
                self.s[field] = int(found[-1]) if found else 0
        if pending["name"] == "Bash":
            after = pending.get("cwd_after")
            if not failed and not pending["sub"]:
                self.s["cwd"] = after
            # The harness puts the shell back when a command ends outside
            # its working folders, and says so.
            back = re.findall(r"^Shell cwd was reset to (.+)$", text, re.M)
            if back and not pending["sub"]:
                self.s["cwd"] = back[-1].strip()
            if pending["word"] == "committing":
                self._commits(pending["command"], text, after)
        said = pending.get("said")
        if said and not (failed or self.quiet or self.s["private_repo"]):
            self.announce()
            self.s["spoke"] = True
            self.emit(said.pop("type"), **said)
        event = pending["event"]
        if event is None or self.quiet or self.s["private_repo"]:
            return
        if pending["name"] in ("Bash", "Read", "Grep", "Glob") and text:
            screened = pending["name"] != "Read"
            if screened and (self.marks.mentions_data(text)
                             or self.marks.private.text_mentions_private(text)):
                event["output"] = "[held back: names private or instance data]"
            else:
                _put(event, "output", text)
        if failed:
            if pending["name"] in ("Edit", "Write"):
                return  # nothing changed
            event["error"] = True
        if "full" in pending:
            _keep_full(event, tour_full.from_call(self._repos(), self.wake, *pending["full"]))
        self.announce()
        self.emit(event.pop("type"), **event)

    # ── changes no Edit or Write call shows: shell commands' ────────

    def _repos(self) -> list[str]:
        return [str(self.marks.project_root), *(r.root for r in self.marks.public_repos)]

    def worktrees(self) -> None:
        """Add what the wake's claimed worktrees gained. Only files that
        may air are read. A worktree that cannot be read publishes
        nothing of this pass; a changed private path drops the wake."""
        marks = self.marks

        def keep(path: str) -> bool:
            return marks.path_airs(path, None, self.track_public) is not None

        try:
            changes = self.tracker.scan(self._repos(), self.wake, quiet=self.quiet, keep=keep)
        except (WorktreeError, OSError) as exc:
            print(f"tour: held {self.wake}: {exc}", flush=True)
            self.events = [e for e in self.events if e["type"] == "drop"]
            return
        if any(marks.private.path_is_private(rel, cwd=repo) or marks.private.path_is_private(
                os.path.join(repo, rel)) for repo, rel in self.tracker.touched):
            self.drop()
            return
        for change in changes:
            path = change["path"]
            old, new = change.get("old", ""), change.get("new", change.get("content", ""))
            added, removed = _line_counts(old, new)
            key = hashlib.sha1(path.encode()).hexdigest()[:12]
            if key not in self.s["files"]:
                self.s["files"].append(key)
            self.s["added"] += added
            self.s["removed"] += removed
            found = marks.path_airs(path, None, self.track_public)
            if found is None or self.s["private_repo"]:
                continue
            if marks.path_airs(path, None, False) is not None:
                self.s["public_work"] = True
            event = {"repo": found[0], "path": found[1]}
            for field in ("old", "new", "content"):
                if field in change:
                    _put(event, field, change[field])
            if "full" in change:
                _keep_full(event, change["full"])
            self.announce()
            self.emit(change["type"], **event)

    # ── commit subjects (from the repo, never from the command) ──────

    def _git(self, root: str, *args: str) -> str:
        done = subprocess.run(["git", "-C", root, *args], capture_output=True,
                              text=True, timeout=10)
        return done.stdout if done.returncode == 0 else ""

    def _commits(self, command: str, output: str, cwd: str | None) -> None:
        if self.quiet or self.s["private_repo"]:
            return
        named = re.search(r"\bgit\s+-C\s+(\S+)", command)
        folder = named.group(1).strip("'\"") if named else cwd
        if not folder or not os.path.isdir(folder):
            return
        found = self.marks.locate(folder)
        if found is None:
            return
        root = found[0]
        hashes = re.findall(r"^\[[^\]\n]*?\b([0-9a-f]{7,40})\]", output, re.M)
        if not hashes:  # a quiet commit: find it by its message
            titles = {m.group(2).split("\n")[0] for m in re.finditer(
                r"""\s-m\s+(["'])(.*?)\1""", command, re.S)}
            if titles:
                log = self._git(root, "log", "-30", "--all", "--since=10 minutes ago",
                                "--format=%h%x00%s")
                hashes = [h for h, _, s in (x.partition("\0") for x in log.splitlines())
                          if s in titles]
        for commit in hashes[:10]:
            full = self._git(root, "rev-parse", "--verify", f"{commit}^{{commit}}").strip()
            if not full or full in self.s["commits"]:
                continue
            files = [f for f in self._git(
                root, "diff-tree", "--root", "--no-commit-id", "--name-only",
                "-r", "-z", full).split("\0") if f]
            if not files or not all(self.marks.path_airs(
                    os.path.join(root, f), root, self.track_public) for f in files):
                continue
            self.s["commits"].append(full)
            if not self.track_public:
                self.s["public_work"] = True
            event = {"repo": os.path.basename(root)}
            _put(event, "subject", self._git(root, "log", "-1", "--format=%s", full).strip())
            self.announce()
            self.emit("commit", **event)

    def stats(self, now: float) -> dict:
        return {k: self.s[k] for k in ("turns", "added", "removed", "passed", "failed")} | {
            "files": len(self.s["files"]), "elapsed_s": max(0, int(now - self.s["started"]))}
