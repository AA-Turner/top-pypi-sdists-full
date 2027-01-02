"""The journal of session state changes (LIFE-8).

``lifetime_store`` is the only writer of ``life_sessions``. Each change it makes adds one row to
``life_events`` in the same transaction, so the journal cannot miss a change or show one that
was rolled back. The rows are never updated or deleted.

``decided_by`` names who asked for the change: ``hook``, ``daemon``, ``host``, ``restart-all``.
The daemon writes the new rows to its journal as one line each (``new_lines``); ``cabildo life
log`` prints them.
"""

from __future__ import annotations

import contextlib
import contextvars
import re
import sqlite3
import time
from collections.abc import Iterator

_who: contextvars.ContextVar[str] = contextvars.ContextVar("life_who", default="")
_signal: contextvars.ContextVar[str] = contextvars.ContextVar("life_signal", default="")

_UNITS = {"m": 60.0, "h": 3600.0, "d": 86400.0}


@contextlib.contextmanager
def decided_by(who: str, signal: str = "") -> Iterator[None]:
    """Inside the block, a state change is recorded as decided by ``who`` on ``signal``."""
    tokens = (_who.set(who or _who.get()), _signal.set(signal or _signal.get()))
    try:
        yield
    finally:
        _who.reset(tokens[0])
        _signal.reset(tokens[1])


def current_signal() -> str:
    """The signal of the enclosing ``decided_by`` block, ``""`` outside one."""
    return _signal.get()


def record(
    conn: sqlite3.Connection,
    *,
    conversation: str,
    life_id: int,
    was: str,
    now: str,
    action: str,
    at: float,
) -> None:
    """Add one event. It does not commit: the caller's transaction does."""
    conn.execute(
        "INSERT INTO life_events (at, conversation, life_id, from_state, to_state, action, "
        "signal, decided_by) VALUES (?,?,?,?,?,?,?,?)",
        (at, conversation, life_id, was, now, action, _signal.get(), _who.get()),
    )


def events(
    conn: sqlite3.Connection, conversation: str = "", since: float = 0.0, after_id: int = 0
) -> list[sqlite3.Row]:
    """The events of ``conversation`` (a prefix; all when empty), from ``since`` on, oldest first."""
    return conn.execute(
        "SELECT * FROM life_events WHERE at>=? AND id>? AND conversation LIKE ? ORDER BY id",
        (since, after_id, f"{conversation}%"),
    ).fetchall()


def line(row: sqlite3.Row) -> str:
    """One event as a line: time, conversation, change, action, signal and who decided."""
    when = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(row["at"]))
    parts = [f"{when} {row['conversation'][:8]} {row['from_state']} -> {row['to_state']}"]
    parts.append(f"[{row['action']}]")
    if row["signal"]:
        parts.append(f"on {row['signal']}")
    if row["decided_by"]:
        parts.append(f"by {row['decided_by']}")
    return " ".join(parts)


def last_id(conn: sqlite3.Connection) -> int:
    """The id of the newest event, 0 when there is none."""
    return conn.execute("SELECT COALESCE(MAX(id), 0) FROM life_events").fetchone()[0]


def new_lines(conn: sqlite3.Connection, after_id: int) -> tuple[list[str], int]:
    """The lines of the events after ``after_id``, and the id to ask from next time."""
    rows = events(conn, after_id=after_id)
    return [line(r) for r in rows], (rows[-1]["id"] if rows else after_id)


def parse_since(text: str, now: float | None = None) -> float:
    """``2h``, ``30m``, ``3d`` (that long ago) or a date ``2027-01-02`` / ``2027-01-02T10:30``.

    Raises:
        ValueError: the text is none of these.
    """
    when = time.time() if now is None else now
    found = re.fullmatch(r"(\d+(?:\.\d+)?)([mhd])", text.strip())
    if found:
        return when - float(found.group(1)) * _UNITS[found.group(2)]
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        with contextlib.suppress(ValueError):
            return time.mktime(time.strptime(text.strip(), fmt))
    raise ValueError(f"--since takes 2h, 30m, 3d or a date like 2027-01-02, not {text!r}")
