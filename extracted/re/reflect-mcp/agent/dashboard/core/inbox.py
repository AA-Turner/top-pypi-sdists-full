# @scry.entry
# id: code.dashboard-core-inbox~da5f2038
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:inbox", "inbox",
#        "topic:read-state", "read-state", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The dashboard's originator-inbox read model, moved out of app.py for
#   React migration unit P2 (spec.reflect-dashboard-inbox~326a5265 FR1 to
#   FR4). inbox_dir(root) is tracks/originator/inbox; messages(d) lists
#   its .md files newest name first; ordered(names, read) keeps that
#   order, read or not (request 18b1c3e7); find_message(d, name) looks in the folder, then
#   .consumed, then .read, for a plain .md name; read_set and mark_read
#   keep the per-user read names in agent/runtime/state/inbox-reads.json
#   ({"email": ["name.md", ...]}, one lock, atomic replace; message files
#   are never moved); unread_count; summarise(p) reads a row's fields from
#   the frontmatter; preview_text cuts the body for the preview sizes
#   (sm 150, md 400, lg 900 characters). Also: inbox read model, read
#   receipts, inbox-reads.json, mark read, mark all read, unread count,
#   message lookup .consumed .read, inbox preview sizes, originator inbox.
# rationale: >
#   The legacy inbox pages and the /api/v1/inbox routes must agree on
#   which messages exist and which a user has read; one module keeps the
#   read set's file format and lock in one place.
# applies: >
#   changing inbox read state, adding a field to an inbox row, debugging
#   an unread count, finding where a message file is looked up, reusing
#   the read set from another page
# seeded_questions:
#   - "Where is the dashboard inbox read state stored?"
#   - "How does the dashboard find a message that was consumed?"
#   - "inbox-reads.json format"
#   - "inbox unread count read model"
# @scry.entry.end
# @scry.bind p2 spec.reflect-dashboard-inbox~326a5265#FR1,FR2,FR3,FR4
"""Originator inbox read model (spec.reflect-dashboard-inbox FR1 to FR4)."""
from __future__ import annotations

import json
import threading
from pathlib import Path

from agent.dashboard.core import reports as _docs
from agent.lib.inbox_protocol import read_kind

NAME_RE = _docs.NAME_RE
PREVIEW_SIZES = ("off", "sm", "md", "lg")
PREVIEW_CHARS = {"sm": 150, "md": 400, "lg": 900}
PAGE_SIZE = 30
LOOKUP_SUBDIRS = (".consumed", ".read")

_read_lock = threading.Lock()


def inbox_dir(root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks" / "originator" / "inbox"


def messages(d: Path) -> list[Path]:
    """The folder's .md files, newest file name first."""
    try:
        return sorted((p for p in d.iterdir() if p.is_file() and p.suffix == ".md"
                       and not p.name.startswith(".")), reverse=True)
    except OSError:
        return []


def ordered(paths: list[Path], read: set[str]) -> list[Path]:
    """Newest first, read or not (FR1): the order of messages(). Read
    state never moves a message, so a row opened, swiped or marked read
    keeps its place and only loses its unread dot (originator request
    18b1c3e7, 2026-12-19: "it shouldn't remove it from the inbox queue
    ... It should just remove the little blue dot")."""
    del read  # Read state shows as the dot, not as the order.
    return list(paths)


def safe_name(name: str) -> bool:
    return bool(NAME_RE.match(name)) and name.endswith(".md") and not name.startswith(".")


def find_message(d: Path, name: str) -> Path | None:
    """The message file: the inbox folder, then .consumed, then .read."""
    if not safe_name(name):
        return None
    for base in (d, *(d / sub for sub in LOOKUP_SUBDIRS)):
        p = base / name
        if p.is_file():
            return p
    return None


# ── read state ───────────────────────────────────────────────────────────

def read_set(path: Path, email: str) -> set[str]:
    """Names of the inbox messages this user has read."""
    try:
        return set(json.loads(path.read_text()).get(email) or [])
    except (OSError, ValueError, AttributeError):
        return set()


def mark_read(path: Path, email: str, names: list[str]) -> None:
    """Add names to the user's read set (read, change, replace)."""
    with _read_lock:
        try:
            data = json.loads(path.read_text())
            if not isinstance(data, dict):
                data = {}
        except (OSError, ValueError):
            data = {}
        existing = set(data.get(email) or [])
        existing.update(names)
        data[email] = sorted(existing)
        _write(path, data)


def forget_user(path: Path, email: str) -> bool:
    """Remove this user's read set. True if one was stored."""
    with _read_lock:
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            return False
        if not isinstance(data, dict) or email not in data:
            return False
        del data[email]
        _write(path, data)
    return True


def _write(path: Path, data: dict) -> None:
    """Replace the read file with data: write a temp file, then rename.

    Every write of the read file goes through here, so the test suite's
    guard (tests/conftest.py) can refuse a write to the live file.
    Call with _read_lock held.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def unread_count(d: Path, read: set[str], archived: frozenset[str] | set[str] = frozenset()) -> int:
    """Unread messages in the inbox folder; archived ones do not count."""
    return sum(1 for p in messages(d) if p.name not in read and p.name not in archived)


# ── archive state ────────────────────────────────────────────────────────
# Archiving only hides a message for one user: the names live in their own
# file ({"email": ["name.md", ...]}, the shape of the read set), and the
# message file is never moved, written or renamed, so every track's own
# reading of its inbox is unchanged (originator request 34a6877d).

def archived_set(path: Path, email: str) -> set[str]:
    """Names of the inbox messages this user has archived."""
    return read_set(path, email)


def archive(path: Path, email: str, names: list[str]) -> None:
    """Add names to the user's archived set."""
    mark_read(path, email, names)


def unarchive(path: Path, email: str, names: list[str]) -> None:
    """Take names out of the user's archived set."""
    with _read_lock:
        try:
            data = json.loads(path.read_text())
            if not isinstance(data, dict):
                return
        except (OSError, ValueError):
            return
        left = set(data.get(email) or []) - set(names)
        data[email] = sorted(left)
        _write(path, data)


# ── rows ─────────────────────────────────────────────────────────────────

def _text(v) -> str | None:
    return None if v in (None, "") else str(v)


def summarise(p: Path) -> dict:
    """A list row's fields, from the start of the file."""
    try:
        fm, body = _docs.split_frontmatter(p.read_text(errors="replace")[:8192])
    except OSError:
        fm, body = {}, ""
    return {"name": p.name,
            "subject": str(fm.get("subject") or p.stem),
            "sender": _text(fm.get("from")),
            "kind": read_kind(fm.get("kind")) or None,
            "summary": _text(fm.get("summary")),
            "id": _docs.message_id(fm),
            "when": _docs.parse_when(fm.get("at")),
            # Who a Blocked notice waits on (agent/lib/blocked_notice.py).
            "waiting_on": fm.get("waiting_on"),
            "body": body}


def preview_text(body: str, size: str) -> str:
    """The start of a message body for a preview size, or "" for off."""
    n = PREVIEW_CHARS.get(size, 0)
    return _docs.SCRY_RE.sub("", body).strip()[:n] if n else ""


def normal_preview(value: str | None) -> str:
    return value if value in PREVIEW_SIZES else "off"
