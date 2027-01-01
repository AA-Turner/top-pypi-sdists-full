# @scry.entry
# id: code.dispatch-load-pause-peers~df947c22
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dispatch", "dispatch", "topic:load-gate", "load-gate",
#        "topic:load-pause", "load-pause", "topic:locks", "locks",
#        "scope:runtime", "runtime"]
# summary: >
#   Who else waits on a wake, for the load pause. skip_reason() names the
#   first reason a wake is not paused: a lock held by any of its
#   processes, a git write or land in progress, a rebase or merge paused
#   in its worktree, plan units or blocked followups waiting on its work,
#   another track waiting for a reply, or an unanswered channel post to
#   it. tell() posts the pause and resume notes to the track's channels.
#   Also: do not pause lock holder, index.lock, flock in fdinfo, chrome
#   slot, land lock, depended on, heads-up note, nothing to pause.
# rationale: >
#   The originator asked on 2026-12-24 (message 0db75665) that the pause
#   never stops a wake that holds a lock or that others depend on, and
#   that a paused wake says so in its channels.
# applies: >
#   adding a lock or a kind of dependency the load pause must respect,
#   finding why a wake was skipped, changing the pause channel note
# seeded_questions:
#   - "Why did the load pause skip this wake?"
#   - "Which locks stop a wake from being paused?"
#   - "What does a paused wake post to its channels?"
# @scry.entry.end
"""Reasons not to pause a wake, and the notes a pause leaves."""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent.runtime.lib import load_pause_procs as procs

SENDER = "dispatcher"
#: A channel post to the wake counts as waiting for this long.
ASKED_S = 900
_GIT_WRITES = {"add", "am", "checkout", "cherry-pick", "commit", "gc",
               "merge", "pull", "push", "rebase", "reset", "revert",
               "stash", "switch", "worktree"}
_PAUSED_GIT = ("index.lock", "rebase-merge", "rebase-apply", "MERGE_HEAD",
               "CHERRY_PICK_HEAD")


def _tmp() -> str:
    return tempfile.gettempdir().rstrip("/") + "/"


def _others_may_wait(path: str, kind: str) -> bool:
    if os.path.basename(path) == "wake.lock":
        return False  # every running wake holds its own
    if "/.cache/uv/" in path and kind == "READ":
        return False  # `uv run` holds the cache shared for its whole run
    if "/worktrees/" in path and "/.git/" not in path:
        return False  # a build's or test server's file in its own worktree
    tmp = _tmp()
    # A lock in a test's own temp folder matters to nobody.
    return not path.startswith(tmp) or path.startswith(tmp + "reflect-")


def held_lock(pid: int) -> str | None:
    """A lock ``pid`` holds that another process may wait for."""
    try:
        fds = os.listdir(f"/proc/{pid}/fdinfo")
    except OSError:
        return None
    for fd in fds:
        try:
            info = Path(f"/proc/{pid}/fdinfo/{fd}").read_text()
            found = re.search(r"^lock:\s+\d+:\s+\S+\s+\S+\s+(\S+)", info, re.M)
            if not found:
                continue
            path = os.readlink(f"/proc/{pid}/fd/{fd}")
        except OSError:
            continue
        if _others_may_wait(path, found.group(1)):
            return path
    return None


def _under_test_runner(pid: int, snapshot: dict, top: int) -> bool:
    """A test's own git or land runs in a throwaway repository."""
    seen = set()
    while pid in snapshot and pid != top and pid not in seen:
        seen.add(pid)
        pid = snapshot[pid].ppid
        p = snapshot.get(pid)
        if p and any(os.path.basename(a) in ("pytest", "py.test")
                     for a in p.argv[:4]):
            return True
    return False


def _git_work(argv: list[str]) -> str | None:
    """"git commit", "reflect-land" and the like, or None."""
    if not argv:
        return None
    names = [os.path.basename(a) for a in argv[:3]]
    for tool in ("reflect-land", "reflect-publish", "reflect-worktree"):
        if tool in names:
            if {"pretest", "status", "stats", "list", "--help"} & set(argv):
                return None
            return tool
    if names[0] != "git":
        return None
    args = iter(argv[1:])
    for a in args:
        if a in ("-C", "-c"):
            next(args, None)
        elif not a.startswith("-"):
            return f"git {a}" if a in _GIT_WRITES else None
    return None


def _busy_git(wake, snapshot: dict) -> str | None:
    for pid in wake.members:
        work = _git_work(snapshot[pid].argv)
        if not work or _under_test_runner(pid, snapshot, wake.pid):
            continue
        try:
            if os.readlink(f"/proc/{pid}/cwd").startswith(_tmp()):
                continue
        except OSError:
            pass
        return f"{work} is running"
    return None


def _paused_git(wake) -> str | None:
    """A git step left open in a worktree this wake has claimed."""
    admin = wake.root / ".git" / "worktrees"
    for d in sorted(admin.iterdir()) if admin.is_dir() else ():
        try:
            tree = Path((d / "gitdir").read_text().strip()).parent
            claim = (tree / ".reflect-claim").read_text()
        except OSError:
            continue
        if f"wake_id={wake.wake_id}\n" not in claim:
            continue
        for name in _PAUSED_GIT:
            if (d / name).exists():
                return f"{name} in its worktree {tree.name}"
    return None


def _folder(wake) -> Path:
    track = wake.root / "agent" / "runtime" / "tracks" / wake.track
    return track / ".instances" / str(wake.instance) if wake.instance \
        else track


def _field(text: str, name: str) -> str:
    found = re.search(rf"^{name}:\s*(.+?)\s*$", text[:4000], re.M)
    return found.group(1).strip("\"'") if found else ""


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _from_another(text: str, wake) -> str | None:
    sender = _field(text, "from")
    return sender if sender and sender not in (
        "originator", SENDER, wake.track) else None


def _plan_waiters(wake, plan_id: str, unit: str) -> list[str]:
    from agent.lib import plan as P  # noqa: PLC0415

    names: list[str] = []
    try:
        names += P.waiters(P.make_resolver(wake.root)(plan_id), unit)
        for other, units in P.dependents(plan_id, unit, wake.root):
            names += [f"{other.id}#{u}" for u in units]
    except Exception:  # noqa: BLE001 - a plan we cannot read may have any
        names.append("(its plan cannot be read)")
    return names


def _blocked_naming(wake, roots: list[Path], tokens: set[str]) -> str | None:
    """A blocked followup that waits on this track and names this work."""
    if not tokens:
        return None
    for root in roots:
        tracks = root / "agent" / "runtime" / "tracks"
        for pattern in ("*/followup/blocked-on-trigger/*.md",
                        "*/.instances/*/followup/blocked-on-trigger/*.md"):
            for path in tracks.glob(pattern):
                text = _read(path)
                waits = _field(text, "waiting_on")
                if wake.track not in re.split(r"[\[\],\s\"']+", waits):
                    continue
                if any(t in text for t in tokens):
                    return path.name
    return None


def _depended_on(wake, roots: list[Path]) -> str | None:
    from agent.lib.plan_ledger import followup_meta  # noqa: PLC0415

    folder = _folder(wake)
    tokens: set[str] = set()
    for path in sorted((folder / "followup").glob("*.md")):
        text = _read(path)
        meta = followup_meta(path)
        if meta["plan"] and meta["unit"]:
            waiters = _plan_waiters(wake, meta["plan"], meta["unit"])
            if waiters:
                return (f"{', '.join(waiters[:3])} waits on its plan unit "
                        f"{meta['unit']}")
            tokens.add(f"{meta['plan']}#{meta['unit']}")
        sender = _from_another(text, wake)
        if sender and _field(text, "kind") == "request":
            return f"{sender} waits for a reply to {path.name}"
        if re.search(r"(?i)\bwaits? on (this|it)\b|\bblocked (by|on) this\b",
                     text):
            return f"its followup {path.name} says work waits on it"
        for name in ("msg_id", "id"):
            value = _field(text, name)
            if len(value) >= 8:
                tokens.add(value)
    named = _blocked_naming(wake, roots, tokens)
    if named:
        return f"blocked followup {named} waits on its work"
    for path in sorted((folder / "inbox").glob("*.md")):
        sender = _from_another(_read(path), wake)
        if sender:
            return f"mail from {sender} waits for it"
    return None


def channels_of(root: Path, track: str) -> list[str]:
    """``live/<track>`` and every topic channel the track is a member of."""
    import yaml  # noqa: PLC0415

    out = [f"live/{track}"]
    topics = root / "agent" / "channels" / "topics"
    for d in sorted(topics.iterdir()) if topics.is_dir() else ():
        try:
            meta = yaml.safe_load((d / "meta.yaml").read_text()) or {}
        except (OSError, yaml.YAMLError):
            continue
        if track in (meta.get("members") or []) \
                and meta.get("status") != "closed":
            out.append(f"topics/{d.name}")
    return out


def _asked(wake) -> str | None:
    """A recent post to this wake that it has not answered."""
    since = (datetime.now(timezone.utc) - timedelta(seconds=ASKED_S)
             ).strftime("%Y-%m-%dT%H-%M-%SZ")
    for channel in channels_of(wake.root, wake.track):
        path = wake.root / "agent" / "channels" / channel / "posts.jsonl"
        asked = None
        for line in _read(path).splitlines()[-40:]:
            try:
                post = json.loads(line)
                sender = post.get("from") or {}
                at, body = post["at"], post["body"]
            except (ValueError, KeyError, TypeError):
                continue
            mine = (sender.get("track") == wake.track
                    and sender.get("instance", 0) == wake.instance)
            if mine:
                asked = None
                continue
            same = sender.get("track") == wake.track
            word = rf"\bn{wake.instance}\b" if same \
                else rf"\b{re.escape(wake.track)}\b"
            if at >= since and sender.get("track") != SENDER \
                    and re.search(word, body):
                asked = f"{sender.get('track')} asked it on {channel}"
        if asked:
            return asked
    return None


def skip_reason(wake, snapshot: dict, roots: list[Path]) -> str | None:
    """Why this wake must not be paused now; None when it may be."""
    for pid in wake.members:
        lock = held_lock(pid)
        if lock:
            return f"holds the lock {lock}"
    return (_busy_git(wake, snapshot) or _paused_git(wake)
            or _depended_on(wake, roots) or _asked(wake))


def tell(root: Path, track: str, body: str) -> None:
    """Post ``body`` as a heads-up to every channel of ``track``."""
    from agent.lib import channels  # noqa: PLC0415

    for channel in channels_of(root, track):
        try:
            channels.system_post(channel, body, SENDER,
                                 root / "agent" / "channels")
        except (ValueError, OSError):
            continue
