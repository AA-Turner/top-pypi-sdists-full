# @scry.entry id=internal.scry-db-helper~b8c7ad6b — see marker block below.
"""PRAGMA-applying SQLite connection helper for scry's project.db.

Implements [spec.scry-db-safety-net~867b961d](/agent/specs/spec.scry-db-safety-net~867b961d.md)
FR1 + DR1: a single helper that opens a connection, applies the
mandated PRAGMA set, validates each value, and returns the connection.
All reflect-mcp call sites that open scry's `project.db` route through
``connect()`` so the safety-net invariants hold whether the caller is
a writer, reader, or ad-hoc probe.

A3 scope (Phase-1): this module is the PRAGMA-set helper only. The
integrity_check cadence, corrupt-suspected branch, and auto-rebuild
procedure (FR3-FR9) live in the future ``scry serve`` daemon (A1) and
are out of scope here.

@scry.bind impl-A3-helper~b8c7ad6b spec.scry-db-safety-net~867b961d#FR1
@scry.bind impl-A3-DR1~b8c7ad6b spec.scry-db-safety-net~867b961d#DR1
"""
# <!-- @scry.entry
# id: internal.scry-db-helper~b8c7ad6b
# kind: internal
# status: active
# weight: 0.85
# tags:
#   - "topic:scry"
#   - "scry"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
#   - "topic:db-safety-net"
#   - "db-safety-net"
#   - "topic:pragmas"
#   - "pragmas"
#   - "topic:wal"
#   - "wal"
#   - "A3"
#   - "FR1"
#   - "DR1"
# summary: >
#   PRAGMA-applying SQLite connection helper for scry's project.db,
#   implementing spec.scry-db-safety-net FR1 + DR1. Applies and
#   validates journal_mode=wal, synchronous=NORMAL, wal_autocheckpoint,
#   busy_timeout=30000, foreign_keys=ON on every reflect-mcp open.
#   Also: scry PRAGMA helper, sqlite connect wrapper, ScryPragmaRejected,
#   SCRY_WAL_AUTOCHECKPOINT, A3 phase-1, defense in depth.
# rationale: >
#   Centralizes PRAGMA hygiene so every reflect-mcp project.db open
#   carries the same WAL+synchronous=NORMAL+busy_timeout posture,
#   preventing the per-call-site drift that produced the Group-C
#   corruption cascade. Without this, future call sites silently
#   ship without the safety net.
# applies: opening a scry project.db connection, adding a new reflect-mcp call site that needs scry data, tuning wal_autocheckpoint, debugging a PRAGMA_REJECTED error
# seeded_questions:
#   - "How does reflect-mcp open project.db?"
#   - "scry connect PRAGMA helper reflect-mcp"
#   - "What PRAGMAs does scry_db.connect set?"
#   - "ScryPragmaRejected error code"
#   - "SCRY_WAL_AUTOCHECKPOINT environment variable"
# depends_on:
#   - spec.scry-db-safety-net~867b961d
# @scry.entry.end -->
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import Final

# Default autocheckpoint pages. Tunable via SCRY_WAL_AUTOCHECKPOINT.
_DEFAULT_WAL_AUTOCHECKPOINT: Final[int] = 1000
_MAX_WAL_AUTOCHECKPOINT: Final[int] = 100_000

# Expected PRAGMA values after the open. (Name, expected, type-coerce).
# journal_mode returns a string; the rest return ints.


class ScryPragmaRejected(sqlite3.DatabaseError):
    """Raised when a required PRAGMA failed to take its expected value.

    Attributes:
        pragma: PRAGMA name that failed (e.g. ``journal_mode``).
        observed: Value the DB reported back.
        expected: Value the spec requires.
    """

    def __init__(self, pragma: str, observed: object, expected: object) -> None:
        super().__init__(
            f"PRAGMA_REJECTED pragma={pragma} observed={observed!r} "
            f"expected={expected!r}"
        )
        self.code = "PRAGMA_REJECTED"
        self.pragma = pragma
        self.observed = observed
        self.expected = expected


def _resolve_wal_autocheckpoint() -> int:
    raw = os.environ.get("SCRY_WAL_AUTOCHECKPOINT")
    if raw is None:
        return _DEFAULT_WAL_AUTOCHECKPOINT
    try:
        value = int(raw)
    except (TypeError, ValueError):
        print(
            f"⚠️  scry_db: SCRY_WAL_AUTOCHECKPOINT={raw!r} is not an "
            f"integer; falling back to {_DEFAULT_WAL_AUTOCHECKPOINT}",
            file=sys.stderr,
        )
        return _DEFAULT_WAL_AUTOCHECKPOINT
    if value < 1 or value > _MAX_WAL_AUTOCHECKPOINT:
        print(
            f"⚠️  scry_db: SCRY_WAL_AUTOCHECKPOINT={value} out of range "
            f"[1,{_MAX_WAL_AUTOCHECKPOINT}]; falling back to "
            f"{_DEFAULT_WAL_AUTOCHECKPOINT}",
            file=sys.stderr,
        )
        return _DEFAULT_WAL_AUTOCHECKPOINT
    return value


def _apply_and_validate(conn: sqlite3.Connection) -> None:
    """Apply and validate the FR1 PRAGMA set on an open connection.

    Raises:
        ScryPragmaRejected: if any PRAGMA does not take its expected value.
    """
    # busy_timeout first so subsequent PRAGMA-as-write attempts have a
    # 30s window if another process is holding a write lock.
    conn.execute("PRAGMA busy_timeout = 30000")
    row = conn.execute("PRAGMA busy_timeout").fetchone()
    observed = row[0] if row else None
    if observed != 30000:
        raise ScryPragmaRejected("busy_timeout", observed, 30000)

    # journal_mode=wal — returns the post-state string.
    row = conn.execute("PRAGMA journal_mode = wal").fetchone()
    observed_mode = (row[0] if row else "").lower()
    if observed_mode != "wal":
        raise ScryPragmaRejected("journal_mode", observed_mode, "wal")

    conn.execute("PRAGMA synchronous = NORMAL")
    row = conn.execute("PRAGMA synchronous").fetchone()
    observed = row[0] if row else None
    if observed != 1:
        raise ScryPragmaRejected("synchronous", observed, 1)

    autocheckpoint = _resolve_wal_autocheckpoint()
    conn.execute(f"PRAGMA wal_autocheckpoint = {autocheckpoint}")
    row = conn.execute("PRAGMA wal_autocheckpoint").fetchone()
    observed = row[0] if row else None
    if observed != autocheckpoint:
        raise ScryPragmaRejected("wal_autocheckpoint", observed, autocheckpoint)

    conn.execute("PRAGMA foreign_keys = ON")
    row = conn.execute("PRAGMA foreign_keys").fetchone()
    observed = row[0] if row else None
    if observed != 1:
        raise ScryPragmaRejected("foreign_keys", observed, 1)


def connect(
    db_path: Path | str,
    *,
    timeout: float = 30.0,
) -> sqlite3.Connection:
    """Open *db_path* and apply the scry-db-safety-net PRAGMA set.

    Implements FR1 + DR1 of spec.scry-db-safety-net.

    Args:
        db_path: Path to scry's project.db (or test sandbox copy).
        timeout: SQLite busy-wait at the connect layer. Defaults to
            30s to match scry-mcp's connection posture.

    Returns:
        A sqlite3.Connection with WAL+NORMAL+30s-busy+FK ON applied.

    Raises:
        ScryPragmaRejected: if any FR1 PRAGMA failed to take.
        sqlite3.DatabaseError: if the open itself failed.
    """
    conn = sqlite3.connect(str(db_path), timeout=timeout)
    try:
        _apply_and_validate(conn)
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        raise
    return conn


__all__ = ["connect", "ScryPragmaRejected"]
