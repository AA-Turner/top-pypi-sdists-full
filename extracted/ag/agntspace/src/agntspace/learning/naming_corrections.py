"""Durable owner corrections for agent-proposed goal and project titles.

The rename routes are the only writers: an old title is negative evidence and
the replacement is the owner's preferred wording. Agent create tools are the
only readers. They refuse to recreate a title the owner already corrected and
return the preferred title instead.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import UTC, datetime

_KINDS = {"goal", "project", "task"}  # arch:deterministic - persisted correction kind enum
_SPACE_RE = re.compile(r"\s+")


def normalize_title(title: str) -> str:
    """Case/spacing-insensitive identity for one proposed title."""
    return _SPACE_RE.sub(" ", title.strip()).casefold()


async def _ensure_schema(db) -> None:  # noqa: ANN001
    await db.execute(
        """CREATE TABLE IF NOT EXISTS naming_corrections (
            kind TEXT NOT NULL,
            old_title_key TEXT NOT NULL,
            old_title TEXT NOT NULL,
            preferred_title TEXT NOT NULL,
            corrected_at TEXT NOT NULL,
            correction_count INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (kind, old_title_key)
        )"""
    )
    await db.commit()


async def record_title_correction(db, *, kind: str, old_title: str, preferred_title: str) -> None:  # noqa: ANN001
    """Remember a manual rename as negative + preferred naming evidence."""
    if kind not in _KINDS:
        raise ValueError(f"Unsupported naming correction kind: {kind}")
    old = old_title.strip()
    preferred = preferred_title.strip()
    old_key = normalize_title(old)
    if not old_key or not preferred or old_key == normalize_title(preferred):
        return
    await _ensure_schema(db)
    await db.execute(
        """INSERT INTO naming_corrections
           (kind, old_title_key, old_title, preferred_title, corrected_at, correction_count)
           VALUES (?, ?, ?, ?, ?, 1)
           ON CONFLICT(kind, old_title_key) DO UPDATE SET
             old_title = excluded.old_title,
             preferred_title = excluded.preferred_title,
             corrected_at = excluded.corrected_at,
             correction_count = naming_corrections.correction_count + 1""",
        (kind, old_key, old, preferred, datetime.now(UTC).isoformat()),
    )
    await db.commit()


async def find_title_correction(db, *, kind: str, proposed_title: str) -> dict | None:  # noqa: ANN001
    """Return the owner's latest correction for an exact normalized proposal."""
    if kind not in _KINDS:
        raise ValueError(f"Unsupported naming correction kind: {kind}")
    key = normalize_title(proposed_title)
    if not key:
        return None
    try:
        cursor = await db.execute(
            """SELECT old_title, preferred_title, corrected_at, correction_count
               FROM naming_corrections WHERE kind = ? AND old_title_key = ?""",
            (kind, key),
        )
    except sqlite3.OperationalError as exc:  # table is created on the first manual rename
        if "no such table" in str(exc).lower():
            return None
        raise
    row = await cursor.fetchone()
    if row is None:
        return None
    return {
        "kind": kind,
        "old_title": row[0],
        "preferred_title": row[1],
        "corrected_at": row[2],
        "correction_count": row[3],
    }
