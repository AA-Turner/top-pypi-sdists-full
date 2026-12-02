"""Owner corrections to project links proposed while shaping goals."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime


async def record_goal_project_correction(
    db, *, goal_slug: str, project_slug: str, preference: str,
) -> None:  # noqa: ANN001
    """Store the owner's latest linked/unlinked answer for an exact pair."""
    goal = goal_slug.strip()
    project = project_slug.strip()
    preferred = preference.strip().casefold()
    if not goal or not project or preferred not in {"linked", "unlinked"}:
        return
    await db.execute(
        """CREATE TABLE IF NOT EXISTS goal_project_corrections (
            goal_slug TEXT NOT NULL,
            project_slug TEXT NOT NULL,
            preference TEXT NOT NULL,
            corrected_at TEXT NOT NULL,
            correction_count INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (goal_slug, project_slug)
        )"""
    )
    await db.execute(
        """INSERT INTO goal_project_corrections
           (goal_slug, project_slug, preference, corrected_at, correction_count)
           VALUES (?, ?, ?, ?, 1)
           ON CONFLICT(goal_slug, project_slug) DO UPDATE SET
             preference = excluded.preference,
             corrected_at = excluded.corrected_at,
             correction_count = goal_project_corrections.correction_count + 1""",
        (goal, project, preferred, datetime.now(UTC).isoformat()),
    )
    await db.commit()


async def list_goal_project_corrections(
    db, *, goal_slug: str,
) -> list[dict]:  # noqa: ANN001
    """Read exact link corrections for the next shaping pass, fail-soft on upgrade."""
    try:
        cursor = await db.execute(
            """SELECT project_slug, preference, corrected_at, correction_count
               FROM goal_project_corrections
               WHERE goal_slug = ? ORDER BY corrected_at DESC""",
            (goal_slug.strip(),),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return []
        raise
    rows = await cursor.fetchall()
    return [
        {
            "project_slug": row[0],
            "preference": row[1],
            "corrected_at": row[2],
            "correction_count": row[3],
        }
        for row in rows
    ]


def render_goal_project_correction_guidance(corrections: list[dict]) -> list[dict]:
    """Keep only the bounded fields the shaping model needs."""
    return [
        {
            "project_slug": str(item.get("project_slug") or ""),
            "owner_preference": str(item.get("preference") or ""),
            "correction_count": int(item.get("correction_count") or 1),
        }
        for item in corrections[:20]
        if item.get("project_slug")
        and item.get("preference") in {"linked", "unlinked"}
    ]


def apply_goal_project_corrections(
    proposals: dict, corrections: list[dict],
) -> dict:
    """Never re-propose an exact project link the owner rejected."""
    rejected = {
        str(item.get("project_slug") or "")
        for item in corrections
        if item.get("preference") == "unlinked"
    }
    if not rejected:
        return proposals
    result = dict(proposals)
    result["relevant_projects"] = [
        item for item in proposals.get("relevant_projects", [])
        if item.get("slug") not in rejected
    ]
    return result
