# @scry.entry
# id: code.wake-ref~8f52b2db
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:runtime", "runtime", "topic:wake-id", "wake-id",
#        "topic:install-id", "install-id", "topic:code-split", "code-split"]
# summary: >
#   Names a wake across installs. A qualified wake id is
#   `<install-id>/<wake-id>` (rfx-7f3a9c2e/2026-12-24T01-29-19Z_architect_n000).
#   A bare id means this instance. This module reads and writes the pair,
#   says whether a wake is this instance's (the current install or one in
#   install.yaml's lineage) and qualifies a bare id with the install in
#   force when the wake started. No written id is changed. Unit CS16 of
#   the code and instance split. Also: wake_ref.py, qualified wake id,
#   fork, lineage, stamp.json, another install's wake, rfx.
# rationale: >
#   A wake id is unique within one install only, so a record that leaves
#   its instance cannot be told apart by the bare id.
# applies: >
#   writing a wake id that leaves its instance (export, shared history,
#   typed wake: reference), deciding whether a qualified wake id is this
#   install's, accepting a wake id in a dashboard URL
# seeded_questions:
#   - "How is a wake named across installs?"
#   - "Is this wake one of this install's?"
#   - "qualified wake id install-id/wake-id"
# depends_on: ["design.reflect-code-instance-split~f307097c"]
# @scry.entry.end
"""Wake ids across installs (split design 18.2).

``wake_id.py`` builds and parses the bare id, which tools inside an instance
keep using.  The qualified form ``<install-id>/<wake-id>`` is for what leaves
the instance.  A track may not be named like an install id, so the two
slashes (this and the ``Wake-Id: <track>/<wake id>`` trailer) never mix.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from agent.lib import install_id, wake_id

log = logging.getLogger(__name__)

# Also used inside larger patterns (histref.TOKEN_RE).
INSTALL_PATTERN = r"rfx-[0-9a-f]{8}"
_INSTALL_RE = re.compile(INSTALL_PATTERN)


@dataclass(frozen=True)
class WakeRef:
    install: str | None   # None for a bare id: this instance's
    wake: str             # the bare wake id

    def __str__(self) -> str:
        return f"{self.install}/{self.wake}" if self.install else self.wake


def is_install_id(text: object) -> bool:
    return isinstance(text, str) and _INSTALL_RE.fullmatch(text) is not None


def parse(text: str) -> WakeRef | None:
    """A bare or a qualified wake id.  None when *text* is neither."""
    head, slash, tail = str(text).partition("/")
    if not slash:
        return WakeRef(None, head) if wake_id.is_wake_id(head) else None
    if is_install_id(head) and wake_id.is_wake_id(tail):
        return WakeRef(head, tail)
    return None


def write(install: str, wake: str) -> str:
    """``<install-id>/<wake-id>``; raises ValueError for a part that is not one."""
    if not is_install_id(install):
        raise ValueError(f"not an install id: {install!r}")
    if not wake_id.is_wake_id(wake):
        raise ValueError(f"not a wake id: {wake!r}")
    return f"{install}/{wake}"


def _record(root: Path) -> dict:
    """install.yaml, or {} when there is none or it cannot be read."""
    try:
        return install_id.read_install(root) or {}
    except install_id.InstallError as exc:
        log.warning("wake_ref: %s", exc)
        return {}


def _lineage(record: dict) -> list[dict]:
    rows = record.get("lineage")
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def own_installs(root: Path) -> frozenset[str]:
    """The id of this instance and every id it had before a fork."""
    record = _record(root)
    ids = [record.get("install_id"), *(r.get("id") for r in _lineage(record))]
    return frozenset(i for i in ids if is_install_id(i))


def is_mine(ref: WakeRef, root: Path) -> bool:
    """Whether the wake is looked for in this instance.  A bare id is."""
    return ref.install is None or ref.install in own_installs(root)


def _when(value: object) -> datetime | None:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(value, datetime):
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _stamped(root: Path, wake: str) -> str | None:
    """The install id in the wake's stamp.json (split design 18.3)."""
    parsed = wake_id.parse(wake)
    if parsed is None or not parsed.track:
        return None
    path = Path(root) / "agent/runtime/wakes" / parsed.track / wake / "stamp.json"
    try:
        found = json.loads(path.read_text(encoding="utf-8")).get("install_id")
    except (OSError, ValueError, AttributeError):
        return None
    return found if is_install_id(found) else None


def install_of(root: Path, wake: str) -> str | None:
    """The install that ran a wake of this instance: its stamp, else the
    lineage row in force when it started (the first row counts from the
    beginning).  None with no install.yaml."""
    stamped = _stamped(root, wake)
    if stamped:
        return stamped
    started = wake_id.started_at(wake)
    rows = [r for r in _lineage(_record(root)) if is_install_id(r.get("id"))]
    if started is None or not rows:
        return None
    found = rows[0]["id"]
    for row in rows[1:]:
        since = _when(row.get("from"))
        if since is not None and since <= started:
            found = row["id"]
    return found


def qualify(root: Path, text: str) -> str | None:
    """The written form of a wake for use outside this instance.  A qualified
    id is returned as it is; a bare one gets the install that ran it.  None
    when *text* is no wake id or the instance has no install id."""
    ref = parse(text)
    if ref is None:
        return None
    if ref.install:
        return str(ref)
    install = install_of(root, ref.wake)
    return f"{install}/{ref.wake}" if install else None
