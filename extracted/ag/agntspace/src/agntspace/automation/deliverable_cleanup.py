"""Bounded cleanup of snapshots whose delivery is durably complete."""
from __future__ import annotations

import asyncio
import json
import logging
import math
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from agntspace.agent.deliverable_gate import load_config
from agntspace.automation.deliverable_files import _store
from agntspace.infra.database import resilient_connect

log = logging.getLogger(__name__)


def _snapshot(root: Path, attachment: dict) -> Path:
    """Only our UUID/file layout; never follow a symlink or directory junction."""
    raw = Path(str(attachment.get("path") or ""))
    path = raw if raw.is_absolute() else root / raw
    base = _store(root)
    relative = path.relative_to(base)
    if (len(relative.parts) != 2 or len(relative.parts[0]) != 32
            or any(c not in "0123456789abcdef" for c in relative.parts[0])
            or path.name != attachment.get("filename")
            or path.suffix.lower() not in {".docx", ".pptx"}):
        raise ValueError("Invalid snapshot cleanup reference")
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise ValueError("Snapshot cleanup refuses linked paths")
    resolved = path.resolve()
    if not resolved.is_relative_to(base.resolve()):
        raise ValueError("Snapshot cleanup escaped cache")
    return resolved


def _remove_snapshot(root: Path, attachment: dict) -> None:
    path = _snapshot(root, attachment)  # revalidate immediately before deletion
    path.unlink(missing_ok=True)
    try:
        path.parent.rmdir()  # empty UUID directory only; never recursive
    except FileNotFoundError:
        pass
    except OSError:
        # Another file in this directory is not ours to remove.
        pass


class DeliverableFileCleanup:
    """Heartbeat-owned housekeeping. Failed cleanup never reruns a delivery."""

    def __init__(self, root: Path, db_path: Path, skill_loader: object | None) -> None:
        self._root = root.resolve()
        self._db_path = db_path
        self._skill_loader = skill_loader
        self._last_run: float | None = None
        self._cursor = 0
        self._lock = asyncio.Lock()

    async def tick(self) -> dict:
        async with self._lock:
            try:
                cfg = load_config(self._skill_loader).snapshot_cleanup
                if cfg.get("enabled") is not True:
                    return {"deleted": 0, "reason": "disabled"}
                days = float(cfg["retention_days"])
                hours = float(cfg["cadence_hours"])
                limit = int(cfg["max_jobs_per_run"])
                if not all(math.isfinite(n) and n >= 0 for n in (days, hours)) or limit <= 0:
                    raise ValueError("Invalid snapshot retention policy")
                now = time.monotonic()
                if self._last_run is not None and now - self._last_run < hours * 3600:
                    return {"deleted": 0, "reason": "cadence"}
                result = await self._sweep(datetime.now(UTC) - timedelta(days=days), limit)
                self._last_run = now
                if result["deleted"]:
                    log.info("Deliverable snapshot cleanup: %d completed file(s)", result["deleted"])
                return result
            except Exception:
                log.warning("Deliverable snapshot cleanup deferred", exc_info=True)
                return {"deleted": 0, "reason": "deferred"}

    async def _sweep(self, cutoff: datetime, limit: int) -> dict:
        # Dedicated connection: never hold/commit another service's transaction.
        # mode=rw refuses to create a database when the node path is wrong.
        db = await resilient_connect(self._db_path.resolve().as_uri() + "?mode=rw", uri=True)
        deleted = 0
        try:
            async with db.execute(
                """SELECT id FROM work_queue
                   WHERE id > ? AND job_type = 'deliverable_report' AND status = 'completed'
                     AND julianday(completed_at) <= julianday(?)
                     AND json_type(CASE WHEN json_valid(payload) THEN payload ELSE '{}' END, '$.attachment') = 'object'
                     AND json_extract(CASE WHEN json_valid(result) THEN result ELSE '{}' END, '$.attachment_cleaned_at') IS NULL
                   ORDER BY id LIMIT ?""", (self._cursor, cutoff.isoformat(), limit),
            ) as cursor:
                rows = await cursor.fetchall()
            if not rows:
                self._cursor = 0
            for (job_id,) in rows:
                self._cursor = job_id  # a broken row cannot starve later batches
                try:
                    await db.execute("BEGIN IMMEDIATE")
                    async with db.execute(
                        "SELECT payload, result FROM work_queue WHERE id=? AND status='completed' AND julianday(completed_at)<=julianday(?)",
                        (job_id, cutoff.isoformat()),
                    ) as cursor:
                        row = await cursor.fetchone()
                    if row is None:
                        await db.rollback()
                        continue
                    payload, result = json.loads(row[0]), json.loads(row[1] or "{}")
                    if not isinstance(result, dict) or result.get("attachment_cleaned_at"):
                        await db.rollback()
                        continue
                    attachment = payload["attachment"]
                    path = await asyncio.to_thread(_snapshot, self._root, attachment)
                    # UUID identifies the immutable snapshot even in an absolute
                    # path or alternate slash spelling. Only deliverable_report
                    # jobs consume these snapshots; use the job-type index so
                    # historical ingestion jobs do not multiply cleanup cost.
                    # Protect all unfinished or recently completed references.
                    async with db.execute(
                        """SELECT 1 FROM work_queue WHERE job_type='deliverable_report'
                           AND id != ? AND instr(lower(payload), ?) > 0
                           AND (status != 'completed' OR completed_at IS NULL
                                OR julianday(completed_at) IS NULL OR julianday(completed_at) > julianday(?)) LIMIT 1""",
                        (job_id, path.parent.name, cutoff.isoformat()),
                    ) as cursor:
                        protected = await cursor.fetchone()
                    if protected:
                        await db.rollback()
                        continue
                    await asyncio.to_thread(_remove_snapshot, self._root, attachment)
                    result["attachment_cleaned_at"] = datetime.now(UTC).isoformat()
                    await db.execute("UPDATE work_queue SET result=? WHERE id=?", (json.dumps(result), job_id))
                    await db.commit()
                    deleted += 1
                except Exception:
                    await db.rollback()
                    log.warning("Deliverable snapshot cleanup deferred for job %s", job_id, exc_info=True)
            return {"deleted": deleted, "examined": len(rows)}
        finally:
            await db.close()
