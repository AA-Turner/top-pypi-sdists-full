"""User-corrected task routing read back by future agent task creation."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

from agntspace.learning.naming_corrections import normalize_title


async def record_task_project_correction(
    db, *, title: str, old_project: str, preferred_project: str,
) -> None:  # noqa: ANN001
    title_key = normalize_title(title)
    old = old_project.strip().casefold()
    preferred = preferred_project.strip().casefold()
    if not title_key or not old or not preferred or old == preferred:
        return
    await db.execute(
        """CREATE TABLE IF NOT EXISTS task_project_corrections (
            title_key TEXT NOT NULL, title TEXT NOT NULL,
            old_project TEXT NOT NULL, preferred_project TEXT NOT NULL,
            corrected_at TEXT NOT NULL, correction_count INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (title_key, old_project)
        )"""
    )
    await db.execute(
        """INSERT INTO task_project_corrections
           (title_key, title, old_project, preferred_project, corrected_at, correction_count)
           VALUES (?, ?, ?, ?, ?, 1)
           ON CONFLICT(title_key, old_project) DO UPDATE SET
             title = excluded.title, preferred_project = excluded.preferred_project,
             corrected_at = excluded.corrected_at,
             correction_count = task_project_corrections.correction_count + 1""",
        (title_key, title.strip(), old, preferred, datetime.now(UTC).isoformat()),
    )
    await db.commit()


async def find_task_project_correction(
    db, *, title: str, proposed_project: str,
) -> dict | None:  # noqa: ANN001
    """Read exact user correction provenance; never infer from a near match."""
    title_key = normalize_title(title)
    project = (proposed_project or "personal").strip().casefold()
    if not title_key or not project:
        return None
    try:
        cursor = await db.execute(
            """SELECT title, old_project, preferred_project, corrected_at, correction_count
               FROM task_project_corrections
               WHERE title_key = ? AND old_project = ?""",
            (title_key, project),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return None
        raise
    row = await cursor.fetchone()
    if row is None:
        return None
    return {
        "title": row[0], "old_project": row[1], "preferred_project": row[2],
        "corrected_at": row[3], "correction_count": row[4],
    }
