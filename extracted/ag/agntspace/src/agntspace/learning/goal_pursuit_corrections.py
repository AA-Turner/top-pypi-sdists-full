"""Owner resets that steer the next autonomous goal-pursuit strategy."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime


async def record_goal_pursuit_reset_correction(
    db, *, goal_slug: str, reset: dict,
) -> None:  # noqa: ANN001
    """Remember a non-empty reset as negative evidence about the prior strategy."""
    dispatches = int(reset.get("old_dispatches") or 0)
    failures = int(reset.get("old_attempt_failures") or 0)
    budget = float(reset.get("old_budget_consumed") or 0.0)
    slug = goal_slug.strip()
    if not slug or (dispatches <= 0 and failures <= 0 and budget <= 0):
        return
    await db.execute(
        """CREATE TABLE IF NOT EXISTS goal_pursuit_reset_corrections (
            goal_slug TEXT PRIMARY KEY,
            reset_count INTEGER NOT NULL DEFAULT 1,
            previous_dispatches INTEGER NOT NULL,
            previous_failures INTEGER NOT NULL,
            previous_budget_consumed REAL NOT NULL,
            corrected_at TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        )"""
    )
    await db.execute(
        """INSERT INTO goal_pursuit_reset_corrections
           (goal_slug, reset_count, previous_dispatches, previous_failures,
            previous_budget_consumed, corrected_at, active)
           VALUES (?, 1, ?, ?, ?, ?, 1)
           ON CONFLICT(goal_slug) DO UPDATE SET
             reset_count = goal_pursuit_reset_corrections.reset_count + 1,
             previous_dispatches = excluded.previous_dispatches,
             previous_failures = excluded.previous_failures,
             previous_budget_consumed = excluded.previous_budget_consumed,
             corrected_at = excluded.corrected_at,
             active = 1""",
        (slug, dispatches, failures, budget, datetime.now(UTC).isoformat()),
    )
    await db.commit()


async def find_goal_pursuit_reset_correction(
    db, *, goal_slug: str,
) -> dict | None:  # noqa: ANN001
    """Return the outstanding owner correction, if the table and row exist."""
    try:
        cursor = await db.execute(
            """SELECT reset_count, previous_dispatches, previous_failures,
                      previous_budget_consumed, corrected_at
               FROM goal_pursuit_reset_corrections
               WHERE goal_slug = ? AND active = 1""",
            (goal_slug.strip(),),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return None
        raise
    row = await cursor.fetchone()
    if row is None:
        return None
    return {
        "reset_count": row[0],
        "previous_dispatches": row[1],
        "previous_failures": row[2],
        "previous_budget_consumed": row[3],
        "corrected_at": row[4],
    }


async def acknowledge_goal_pursuit_reset_correction(
    db, *, goal_slug: str,
) -> None:  # noqa: ANN001
    """Resolve the correction only after a subsequently kept attempt."""
    try:
        await db.execute(
            """UPDATE goal_pursuit_reset_corrections
               SET active = 0 WHERE goal_slug = ? AND active = 1""",
            (goal_slug.strip(),),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return
        raise
    await db.commit()


def render_goal_pursuit_reset_guidance(correction: dict | None) -> str:
    """Render binding prompt guidance without leaking implementation details."""
    if not correction:
        return ""
    return (
        " OWNER CORRECTION: The owner reset this goal after "
        f"{int(correction.get('previous_dispatches') or 0)} dispatches, "
        f"{int(correction.get('previous_failures') or 0)} failed attempts, and "
        f"${float(correction.get('previous_budget_consumed') or 0.0):.2f} spent "
        f"(reset #{int(correction.get('reset_count') or 1)}). Review the existing "
        "Pursuit Log and choose a materially different hypothesis and action; "
        "do not repeat an unchanged failed strategy."
    )
