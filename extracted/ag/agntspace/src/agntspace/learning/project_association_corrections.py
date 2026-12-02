"""Owner-corrected project associations enforced on future agent updates."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from datetime import UTC, datetime

ASSOCIATION_FIELDS = ("related_goals", "assigned_agents", "linked_kbs")


class ProjectAssociationValidationError(ValueError):
    """An association field contains a value that is not a canonical identifier."""

    def __init__(self, field: str, reason: str) -> None:
        self.field = field
        self.reason = reason
        super().__init__(f"Invalid {field}: {reason}")


def normalize_project_association_updates(
    updates: dict, *, allowed_values: Mapping[str, set[str]] | None = None,
) -> dict:
    """Trim, deduplicate and validate project association identifiers.

    Association identifiers are opaque slugs/keys, so their case is preserved.
    Whitespace, path separators and control characters are never valid inside
    one identifier.  When a live registry is supplied, identifiers must also
    resolve there.
    """
    normalized = dict(updates)
    for field in ASSOCIATION_FIELDS:
        if field not in normalized:
            continue
        raw_values = normalized[field]
        if not isinstance(raw_values, list):
            raise ProjectAssociationValidationError(field, "expected a list")
        values: list[str] = []
        for raw in raw_values:
            if not isinstance(raw, str):
                raise ProjectAssociationValidationError(field, "identifiers must be strings")
            value = raw.strip()
            if (
                not value
                or len(value) > 128
                or any(char.isspace() or ord(char) < 32 for char in value)
                or "/" in value
                or "\\" in value
            ):
                raise ProjectAssociationValidationError(field, "malformed identifier")
            allowed = allowed_values.get(field) if allowed_values is not None else None
            if allowed is not None and value not in allowed:
                raise ProjectAssociationValidationError(field, "identifier does not exist")
            if value not in values:
                values.append(value)
        normalized[field] = values
    return normalized


async def record_project_association_corrections(
    db, *, project_slug: str, changes: list[dict],
) -> None:  # noqa: ANN001
    """Persist exact include/exclude answers from one manual project edit."""
    project = project_slug.strip()
    valid = [
        (str(item.get("field") or ""), str(item.get("value") or "").strip(),
         str(item.get("preference") or "").casefold())
        for item in changes
        if str(item.get("field") or "") in ASSOCIATION_FIELDS
        and str(item.get("value") or "").strip()
        and str(item.get("preference") or "").casefold() in {"included", "excluded"}
    ]
    if not project or not valid:
        return
    await db.execute(
        """CREATE TABLE IF NOT EXISTS project_association_corrections (
            project_slug TEXT NOT NULL,
            field TEXT NOT NULL,
            value TEXT NOT NULL,
            preference TEXT NOT NULL,
            corrected_at TEXT NOT NULL,
            correction_count INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (project_slug, field, value)
        )"""
    )
    now = datetime.now(UTC).isoformat()
    for field, value, preference in valid:
        await db.execute(
            """INSERT INTO project_association_corrections
               (project_slug, field, value, preference, corrected_at, correction_count)
               VALUES (?, ?, ?, ?, ?, 1)
               ON CONFLICT(project_slug, field, value) DO UPDATE SET
                 preference = excluded.preference,
                 corrected_at = excluded.corrected_at,
                 correction_count = project_association_corrections.correction_count + 1""",
            (project, field, value, preference, now),
        )
    await db.commit()


async def list_project_association_corrections(
    db, *, project_slug: str,
) -> list[dict]:  # noqa: ANN001
    try:
        cursor = await db.execute(
            """SELECT field, value, preference, corrected_at, correction_count
               FROM project_association_corrections
               WHERE project_slug = ? ORDER BY corrected_at, field, value""",
            (project_slug.strip(),),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return []
        raise
    rows = await cursor.fetchall()
    return [
        {
            "field": row[0], "value": row[1], "preference": row[2],
            "corrected_at": row[3], "correction_count": row[4],
        }
        for row in rows
    ]


async def rename_project_association_corrections(
    db, *, old_slug: str, new_slug: str,
) -> None:  # noqa: ANN001
    """Move preferences on rename; the live source project wins collisions."""
    await _move_project_association_corrections(
        db, source_slug=old_slug, into_slug=new_slug, source_wins=True,
    )


async def merge_project_association_corrections(
    db, *, source_slug: str, into_slug: str,
) -> None:  # noqa: ANN001
    """Merge preferences; the surviving destination project wins collisions."""
    await _move_project_association_corrections(
        db, source_slug=source_slug, into_slug=into_slug, source_wins=False,
    )


async def _move_project_association_corrections(
    db, *, source_slug: str, into_slug: str, source_wins: bool,
) -> None:  # noqa: ANN001
    source = source_slug.strip()
    into = into_slug.strip()
    if not source or not into or source == into:
        return
    try:
        cursor = await db.execute(
            """SELECT field, value, preference, corrected_at, correction_count
               FROM project_association_corrections WHERE project_slug = ?""",
            (source,),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return
        raise
    rows = await cursor.fetchall()
    for field, value, preference, corrected_at, correction_count in rows:
        if source_wins:
            conflict = """preference = excluded.preference,
                           corrected_at = excluded.corrected_at,
                           correction_count = project_association_corrections.correction_count
                                              + excluded.correction_count"""
        else:
            conflict = """correction_count = project_association_corrections.correction_count
                                              + excluded.correction_count"""
        await db.execute(
            f"""INSERT INTO project_association_corrections
                (project_slug, field, value, preference, corrected_at, correction_count)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_slug, field, value) DO UPDATE SET {conflict}""",
            (into, field, value, preference, corrected_at, correction_count),
        )
    await db.execute(
        "DELETE FROM project_association_corrections WHERE project_slug = ?", (source,),
    )
    await db.commit()


async def delete_project_association_corrections(
    db, *, project_slug: str,
) -> None:  # noqa: ANN001
    """Remove preferences for a deleted project so slug reuse starts clean."""
    try:
        await db.execute(
            "DELETE FROM project_association_corrections WHERE project_slug = ?",
            (project_slug.strip(),),
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return
        raise
    await db.commit()


def apply_project_association_corrections(
    updates: dict, corrections: list[dict], *,
    allowed_values: Mapping[str, set[str]] | None = None,
) -> tuple[dict, list[dict]]:
    """Apply exact owner answers only to association fields the agent updates."""
    corrected = normalize_project_association_updates(updates, allowed_values=allowed_values)
    applied: list[dict] = []
    for field in ASSOCIATION_FIELDS:
        if field not in corrected or not isinstance(corrected[field], list):
            continue
        values = list(corrected[field])
        for item in corrections:
            if item.get("field") != field:
                continue
            value = str(item.get("value") or "").strip()
            preference = item.get("preference")
            allowed = allowed_values.get(field) if allowed_values is not None else None
            if allowed is not None and value not in allowed:
                continue
            if preference == "included" and value not in values:
                values.append(value)
                applied.append({"field": field, "value": value, "preference": preference})
            elif preference == "excluded" and value in values:
                values.remove(value)
                applied.append({"field": field, "value": value, "preference": preference})
        corrected[field] = values
    return corrected, applied
