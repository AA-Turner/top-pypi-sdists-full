# @scry.entry
# id: code.dashboard-thread-pins~8ad2c6aa
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:threads"
#   - "threads"
#   - "topic:pins"
#   - "pins"
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The thread pins store of the dashboard (originator request 773692ac,
#   2026-12-19): each signed-in user's pinned thread ids, kept on the
#   box in agent/runtime/state/thread-pins.json as {"email": ["thread
#   id", ...]}, beside the inbox read receipts (inbox-reads.json) and
#   with the same shape of lock and atomic replace. A pin set on the
#   phone shows on desktop because both read this file. Nothing unpins
#   a thread on its own: a pinned thread that reaches Done stays pinned.
#   fingerprint() gives the ETag part the Threads list and the thread
#   page add, so a pin or unpin changes their answer. Also: thread pins,
#   pinned threads, pin a thread, unpin, thread-pins.json, Pinned
#   filter, pins storage, per-user dashboard state.
# rationale: >
#   Pins have to follow the originator from phone to desktop, so they
#   live on the box, not in browser storage; one module keeps the file
#   format and its lock in one place.
# applies: >
#   pinning or unpinning a thread, reading which threads are pinned,
#   adding a field to the pins file, clearing the check user's state
# seeded_questions:
#   - "Where are pinned threads stored?"
#   - "thread-pins.json format"
#   - "Does a pinned thread unpin when it is done?"
# @scry.entry.end
"""Each user's pinned threads, stored on the box."""
from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path

_lock = threading.Lock()


def path(root: Path) -> Path:
    return Path(root) / "agent" / "runtime" / "state" / "thread-pins.json"


def _load(p: Path) -> dict:
    try:
        data = json.loads(p.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def pins(p: Path, email: str) -> list[str]:
    """The user's pinned thread ids, in the order they were pinned."""
    got = _load(p).get(email)
    return [t for t in got if isinstance(t, str)] if isinstance(got, list) else []


def pin(p: Path, email: str, thread: str) -> list[str]:
    """Pin one thread; pinning a pinned thread changes nothing."""
    with _lock:
        data = _load(p)
        have = [t for t in data.get(email) or [] if isinstance(t, str)]
        if thread not in have:
            have.append(thread)
            data[email] = have
            _write(p, data)
        return have


def unpin(p: Path, email: str, thread: str) -> list[str]:
    """Unpin one thread; unpinning a thread that is not pinned changes nothing."""
    with _lock:
        data = _load(p)
        have = [t for t in data.get(email) or [] if isinstance(t, str)]
        if thread in have:
            have = [t for t in have if t != thread]
            if have:
                data[email] = have
            else:
                data.pop(email, None)
            _write(p, data)
        return have


def forget_user(p: Path, email: str) -> bool:
    """Remove this user's pins. True if any were stored."""
    with _lock:
        data = _load(p)
        if email not in data:
            return False
        del data[email]
        _write(p, data)
    return True


def fingerprint(p: Path, email: str) -> str:
    """An ETag part that changes when this user's pins change."""
    digest = hashlib.sha1("\n".join(pins(p, email)).encode()).hexdigest()[:12]
    return "pins:" + digest


def _write(p: Path, data: dict) -> None:
    """Replace the file: write a temp file, then rename. Call with _lock held."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(p)
