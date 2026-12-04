"""Durable state of the video editor (VID1-01): edit projects, their source
recordings, ingest jobs with progress, word-level transcripts and silences.

All tables live in ``agntspace.db`` and create themselves on first use,
guarded once per connection (the ``naming_corrections`` pattern). Progress is
a ROW, not process memory: ingest runs in the worker while the page is served
by the web process, so every reader reads the row (spec section 2).

The camera-box suggestion is a Rule-27 correction loop: the box the person
last set (``camera_box_source = 'user'``) is the next project's suggestion
(``'learned'``); until then the brand kit's corner (``'default'``).
``suggest_camera_box`` is the reader — it only ever learns from a box a
person placed, never from a suggestion it made itself (Rule 27d).
"""

from __future__ import annotations

import json
import secrets
from datetime import UTC, datetime
from typing import Any

from agntspace.text.slug import ascii_slug

__all__ = [
    "EditConflict",
    "JOB_STATUSES",
    "LAYOUTS",
    "PROJECT_STATUSES",
    "ROLES_BY_LAYOUT",
    "USER_CORRECTION_SOURCES",
    "VideoEditStore",
    "ensure_schema",
]

# arch:deterministic — structural enums of the schema, not content policy.
LAYOUTS = ("two_files", "one_file")
ROLES_BY_LAYOUT: dict[str, tuple[str, ...]] = {"two_files": ("screen", "camera"), "one_file": ("combined",)}
PROJECT_STATUSES = ("awaiting_sources", "ingesting", "ready", "failed")
JOB_STATUSES = ("queued", "running", "completed", "failed", "cancelled")
TERMINAL_JOB_STATUSES = ("completed", "failed", "cancelled")
# Rule 27a: a box the person placed is a correction of the suggestion.
USER_CORRECTION_SOURCES = frozenset({"user"})

_DDL = (  # arch:deterministic — the SQL schema of the video tables, not a content decision
    """CREATE TABLE IF NOT EXISTS video_projects (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        project_slug TEXT NOT NULL,
        layout TEXT NOT NULL,
        status TEXT NOT NULL,
        camera_box TEXT,
        camera_box_source TEXT,
        sync_offset_ms INTEGER,
        sync_source TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS video_sources (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        role TEXT NOT NULL,
        logical_path TEXT NOT NULL,
        original_name TEXT NOT NULL,
        size_bytes INTEGER NOT NULL,
        sha256 TEXT NOT NULL,
        probe TEXT,
        created_at TEXT NOT NULL,
        UNIQUE (video_project_id, role)
    )""",
    """CREATE TABLE IF NOT EXISTS video_jobs (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        status TEXT NOT NULL,
        phase TEXT,
        progress REAL NOT NULL DEFAULT 0,
        work_queue_id INTEGER,
        cancel_requested INTEGER NOT NULL DEFAULT 0,
        error_reason TEXT,
        error_detail TEXT,
        started_at TEXT,
        finished_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS video_transcripts (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        source_id TEXT NOT NULL,
        backend TEXT NOT NULL,
        model TEXT NOT NULL,
        language TEXT NOT NULL,
        word_count INTEGER NOT NULL,
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS video_words (
        transcript_id TEXT NOT NULL,
        idx INTEGER NOT NULL,
        start_ms INTEGER NOT NULL,
        end_ms INTEGER NOT NULL,
        text TEXT NOT NULL,
        probability REAL,
        segment_idx INTEGER NOT NULL,
        PRIMARY KEY (transcript_id, idx)
    )""",
    """CREATE TABLE IF NOT EXISTS video_silences (
        video_project_id TEXT NOT NULL,
        start_ms INTEGER NOT NULL,
        end_ms INTEGER NOT NULL,
        PRIMARY KEY (video_project_id, start_ms)
    )""",
    # VID1-02: one row per edit revision (spec 2.2).
    """CREATE TABLE IF NOT EXISTS video_edit_revisions (
        video_project_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        parent_revision INTEGER,
        author TEXT NOT NULL,
        agent_key TEXT,
        ops TEXT NOT NULL,
        summary TEXT NOT NULL,
        document TEXT NOT NULL,
        created_at TEXT NOT NULL,
        PRIMARY KEY (video_project_id, revision)
    )""",
    # VID1-02: rendered files and their verification result (spec 5.1).
    """CREATE TABLE IF NOT EXISTS video_renders (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        job_id TEXT NOT NULL,
        logical_path TEXT,
        duration_ms INTEGER,
        verification TEXT,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""",
    # VID1-02 Rule 27: the person's corrections of suggested cuts (spec 6).
    """CREATE TABLE IF NOT EXISTS video_cut_corrections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        video_project_id TEXT NOT NULL,
        action TEXT NOT NULL,
        reason TEXT,
        suggested_by TEXT,
        words TEXT NOT NULL,
        context TEXT NOT NULL,
        language TEXT NOT NULL,
        silence_ms INTEGER,
        source TEXT NOT NULL DEFAULT 'user_override',
        created_at TEXT NOT NULL
    )""",
    # VID1-03 Rule 27: the person's corrections of suggested overlays (spec 6).
    """CREATE TABLE IF NOT EXISTS video_overlay_corrections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        video_project_id TEXT NOT NULL,
        action TEXT NOT NULL,
        template TEXT NOT NULL,
        text TEXT NOT NULL,
        before_json TEXT,
        after_json TEXT,
        start_word INTEGER,
        end_word INTEGER,
        words TEXT NOT NULL,
        language TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT 'user_override',
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_overlay_corrections_lang ON video_overlay_corrections (language, created_at)",
    # VID1-16 spec 7: the privacy review's findings, one per text in one place
    # over a time range. Only a masked copy of the text is stored.
    """CREATE TABLE IF NOT EXISTS video_privacy_findings (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        transcript_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        masked TEXT NOT NULL,
        text_hash TEXT NOT NULL,
        region_json TEXT NOT NULL,
        start_ms INTEGER NOT NULL,
        end_ms INTEGER NOT NULL,
        start_word INTEGER NOT NULL,
        end_word INTEGER NOT NULL,
        state TEXT NOT NULL,
        effect_id TEXT,
        source TEXT,
        created_at TEXT NOT NULL,
        decided_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_privacy_findings_project ON video_privacy_findings (video_project_id, start_ms)",
    # VID1-16 Rule 27: the person's corrections of suggested effects and layouts.
    """CREATE TABLE IF NOT EXISTS video_effect_corrections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        video_project_id TEXT NOT NULL,
        action TEXT NOT NULL,
        effect_type TEXT NOT NULL,
        start_word INTEGER NOT NULL,
        end_word INTEGER NOT NULL,
        before_json TEXT,
        after_json TEXT,
        words TEXT NOT NULL,
        language TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT 'user_override',
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_effect_corrections_project ON video_effect_corrections (video_project_id, created_at)",
    # VID1-12: the script of a video, one row per version.
    """CREATE TABLE IF NOT EXISTS video_scripts (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        version INTEGER NOT NULL,
        title TEXT NOT NULL DEFAULT '',
        description TEXT NOT NULL DEFAULT '',
        outline_json TEXT NOT NULL,
        beats_json TEXT NOT NULL,
        sources_json TEXT NOT NULL,
        author TEXT NOT NULL,
        created_at TEXT NOT NULL,
        UNIQUE (video_project_id, version)
    )""",
    # VID1-10: the golden set and its blind comparisons.
    """CREATE TABLE IF NOT EXISTS video_golden_briefs (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL UNIQUE,
        baseline_render_id TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS video_golden_comparisons (
        id TEXT PRIMARY KEY,
        brief_id TEXT NOT NULL,
        left_render_id TEXT NOT NULL,
        right_render_id TEXT NOT NULL,
        new_side TEXT NOT NULL,
        skills_hash TEXT NOT NULL,
        choice TEXT,
        created_at TEXT NOT NULL,
        decided_at TEXT
    )""",
    # VID1-05: visuals and effects kept through a verified render.
    """CREATE TABLE IF NOT EXISTS video_approved_work (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        name TEXT NOT NULL,
        spec_json TEXT NOT NULL,
        words TEXT NOT NULL,
        language TEXT NOT NULL,
        accepted TEXT NOT NULL,
        wild_card INTEGER NOT NULL DEFAULT 0,
        still_path TEXT NOT NULL DEFAULT '',
        reference_path TEXT NOT NULL DEFAULT '',
        render_id TEXT NOT NULL,
        fingerprint TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_approved_work_lang ON video_approved_work (language, created_at)",
    # VID1-17: images a video shows, with their origin and terms.
    """CREATE TABLE IF NOT EXISTS video_assets (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        logical_path TEXT NOT NULL,
        name TEXT NOT NULL,
        origin TEXT NOT NULL,
        terms TEXT NOT NULL DEFAULT 'unknown',
        attribution TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_assets_project ON video_assets (video_project_id, created_at)",
    # VID1-04: comments pinned on the edit, what each is about, and its result.
    """CREATE TABLE IF NOT EXISTS video_review_comments (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        revision INTEGER,
        time_ms INTEGER NOT NULL,
        x REAL,
        y REAL,
        body TEXT NOT NULL,
        voice INTEGER NOT NULL DEFAULT 0,
        target_kind TEXT NOT NULL,
        target_id TEXT,
        target_source TEXT NOT NULL DEFAULT 'resolved',
        status TEXT NOT NULL DEFAULT 'open',
        result TEXT,
        result_revision INTEGER,
        request_id TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_review_comments_project ON video_review_comments (video_project_id, created_at)",
    # VID1-04: one "send to editor" request and the revision it produced.
    """CREATE TABLE IF NOT EXISTS video_review_requests (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        job_id TEXT,
        base_revision INTEGER,
        comment_ids TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'queued',
        result_revision INTEGER,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_review_requests_project ON video_review_requests (video_project_id, created_at)",
    # VID1-04 Rule 27: the person moving a comment to another target teaches
    # the resolver which kind they mean when both qualify.
    """CREATE TABLE IF NOT EXISTS video_target_corrections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        video_project_id TEXT NOT NULL,
        language TEXT NOT NULL,
        from_kind TEXT NOT NULL,
        to_kind TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT 'user_override',
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_target_corrections_lang ON video_target_corrections (language, created_at)",
    # VID1-08: the quality gate. One run per check of a revision; its findings
    # are replaced by the next run. A dismissal outlives runs: it names the
    # rule and the exact item spec it was about, so a changed item is checked
    # fresh.
    """CREATE TABLE IF NOT EXISTS video_quality_runs (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        job_id TEXT NOT NULL,
        counts_json TEXT NOT NULL,
        statement_json TEXT NOT NULL,
        vision_json TEXT,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_quality_runs_project ON video_quality_runs (video_project_id, created_at)",
    """CREATE TABLE IF NOT EXISTS video_quality_findings (
        id TEXT PRIMARY KEY,
        video_project_id TEXT NOT NULL,
        run_id TEXT NOT NULL,
        rule TEXT NOT NULL,
        severity TEXT NOT NULL,
        item_id TEXT,
        at_ms INTEGER,
        region_json TEXT,
        detail TEXT NOT NULL,
        params_json TEXT NOT NULL,
        spec_hash TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT 'code'
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_quality_findings_run ON video_quality_findings (run_id)",
    """CREATE TABLE IF NOT EXISTS video_quality_dismissals (
        video_project_id TEXT NOT NULL,
        rule TEXT NOT NULL,
        spec_hash TEXT NOT NULL,
        reason TEXT NOT NULL,
        created_at TEXT NOT NULL,
        PRIMARY KEY (video_project_id, rule, spec_hash)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_video_jobs_project ON video_jobs (video_project_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_video_renders_project ON video_renders (video_project_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_video_cut_corrections_lang ON video_cut_corrections (language, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_video_words_time ON video_words (transcript_id, start_ms)",
)

_READY_ATTR = "_agnt_video_schema_ready"


class EditConflict(Exception):
    """A write whose ``base_revision`` is not the head any more (spec 2.2)."""

    def __init__(self, head: int | None) -> None:
        super().__init__(f"the edit changed; the head is now {head}")
        self.head = head


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


async def ensure_schema(db: Any) -> None:
    """Create the tables once per connection.

    The flag lives ON the connection, never in a set of ``id(db)``: a closed
    connection's id is reused by the next one, which then skipped its own
    schema and failed with "no such table".
    """
    if getattr(db, _READY_ATTR, False) is True:  # a test double answers any attribute truthily
        return
    for stmt in _DDL:
        await db.execute(stmt)
    # VID1-02: the head and redo pointers of the edit (spec 2.2). Added in
    # place on a database VID1-01 created; "duplicate column" means done.
    for table, column in (("video_projects", "head_revision INTEGER"), ("video_projects", "redo_revision INTEGER"),
                          # VID1-06: a render's options (aspect, export package), as JSON.
                          ("video_renders", "options TEXT"),
                          # VID1-05: the skill a comment's lesson was taught to.
                          ("video_review_comments", "taught_skill TEXT"),
                          ("video_review_comments", "taught_note_id INTEGER")):
        try:
            await db.execute(f"ALTER TABLE {table} ADD COLUMN {column}")
        except Exception as exc:  # noqa: BLE001 - sqlite3.OperationalError on a second run
            if "duplicate column" not in str(exc).lower():
                raise
    await db.commit()
    try:
        setattr(db, _READY_ATTR, True)
    except AttributeError:
        pass  # an object that refuses attributes simply re-runs the idempotent DDL


def _project_row(r: Any) -> dict[str, Any]:
    box = None
    if r[5]:
        try:
            box = json.loads(r[5])
        except (ValueError, TypeError):
            box = None
    return {
        "id": r[0], "title": r[1], "project": r[2], "layout": r[3], "status": r[4],
        "camera_box": box, "camera_box_source": r[6], "sync_offset_ms": r[7], "sync_source": r[8],
        "created_at": r[9], "updated_at": r[10],
    }


_PROJECT_COLS = ("id, title, project_slug, layout, status, camera_box, camera_box_source, "
                 "sync_offset_ms, sync_source, created_at, updated_at")
_SOURCE_COLS = "id, video_project_id, role, logical_path, original_name, size_bytes, sha256, probe, created_at"
_JOB_COLS = ("id, video_project_id, kind, status, phase, progress, work_queue_id, cancel_requested, "
             "error_reason, error_detail, started_at, finished_at, created_at, updated_at")


def _source_row(r: Any) -> dict[str, Any]:
    probe = None
    if r[7]:
        try:
            probe = json.loads(r[7])
        except (ValueError, TypeError):
            probe = None
    return {"id": r[0], "video_project_id": r[1], "role": r[2], "logical_path": r[3], "original_name": r[4],
            "size_bytes": r[5], "sha256": r[6], "probe": probe, "created_at": r[8]}


def _job_row(r: Any) -> dict[str, Any]:
    return {"id": r[0], "video_project_id": r[1], "kind": r[2], "status": r[3], "phase": r[4],
            "progress": float(r[5] or 0.0), "work_queue_id": r[6], "cancel_requested": bool(r[7]),
            "error_reason": r[8], "error_detail": r[9], "started_at": r[10], "finished_at": r[11],
            "created_at": r[12], "updated_at": r[13]}


class VideoEditStore:
    """Async CRUD over the video tables. No policy; the routes and the ingest
    service decide, this stores."""

    def __init__(self, db: Any) -> None:
        self._db = db

    async def _ready(self) -> None:
        await ensure_schema(self._db)

    async def _one(self, sql: str, params: tuple = ()) -> Any:
        await self._ready()
        async with self._db.execute(sql, params) as cur:
            return await cur.fetchone()

    async def _all(self, sql: str, params: tuple = ()) -> list[Any]:
        await self._ready()
        async with self._db.execute(sql, params) as cur:
            return list(await cur.fetchall())

    async def _exec(self, sql: str, params: tuple = ()) -> int:
        await self._ready()
        async with self._db.execute(sql, params) as cur:
            count = cur.rowcount
        await self._db.commit()
        return count

    # ── projects ──────────────────────────────────────────────────────

    async def create_project(self, *, title: str, project_slug: str, layout: str) -> dict[str, Any]:
        if layout not in LAYOUTS:
            raise ValueError(f"layout must be one of {', '.join(LAYOUTS)}")
        base = ascii_slug(title, max_len=40, empty_fallback="recording")
        pid = f"{base}-{secrets.token_hex(3)}"
        now = _now()
        await self._exec(
            f"INSERT INTO video_projects ({_PROJECT_COLS}) VALUES (?, ?, ?, ?, 'awaiting_sources', NULL, NULL, NULL, NULL, ?, ?)",
            (pid, title, project_slug, layout, now, now),
        )
        return await self.get_project(pid)  # type: ignore[return-value]

    async def get_project(self, pid: str) -> dict[str, Any] | None:
        row = await self._one(f"SELECT {_PROJECT_COLS} FROM video_projects WHERE id = ?", (pid,))
        return _project_row(row) if row else None

    async def list_projects(self, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        total_row = await self._one("SELECT COUNT(*) FROM video_projects")
        total = int(total_row[0]) if total_row else 0
        rows = await self._all(
            f"SELECT {_PROJECT_COLS} FROM video_projects ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
            (int(limit), int(offset)),
        )
        items = [_project_row(r) for r in rows]
        return {"items": items, "total": total, "has_more": offset + len(items) < total}

    async def rename_project(self, pid: str, title: str) -> dict[str, Any] | None:
        await self._exec("UPDATE video_projects SET title = ?, updated_at = ? WHERE id = ?", (title, _now(), pid))
        return await self.get_project(pid)

    async def set_status(self, pid: str, status: str) -> None:
        if status not in PROJECT_STATUSES:
            raise ValueError(f"unknown project status {status!r}")
        await self._exec("UPDATE video_projects SET status = ?, updated_at = ? WHERE id = ?", (status, _now(), pid))

    async def set_camera_box(self, pid: str, box: dict[str, float], source: str) -> None:
        await self._exec(
            "UPDATE video_projects SET camera_box = ?, camera_box_source = ?, updated_at = ? WHERE id = ?",
            (json.dumps(box), source, _now(), pid),
        )

    async def set_sync(self, pid: str, offset_ms: int, source: str) -> None:
        await self._exec(
            "UPDATE video_projects SET sync_offset_ms = ?, sync_source = ?, updated_at = ? WHERE id = ?",
            (int(offset_ms), source, _now(), pid),
        )

    async def delete_project_rows(self, pid: str) -> None:
        """Every row of one project (files are the caller's job: trash, never unlink)."""
        await self._ready()
        tids = [r[0] for r in await self._all("SELECT id FROM video_transcripts WHERE video_project_id = ?", (pid,))]
        for tid in tids:
            await self._db.execute("DELETE FROM video_words WHERE transcript_id = ?", (tid,))
        for table in ("video_transcripts", "video_silences", "video_jobs", "video_sources", "video_edit_revisions", "video_renders"):
            await self._db.execute(f"DELETE FROM {table} WHERE video_project_id = ?", (pid,))  # noqa: S608 — fixed table names
        await self._db.execute("DELETE FROM video_projects WHERE id = ?", (pid,))
        await self._db.commit()

    async def suggest_camera_box(self, default: dict[str, float]) -> tuple[dict[str, float], str]:
        """Rule 27: the box the person most recently placed in ANY project is
        the next suggestion; until they have placed one, the default corner.
        Reads only rows whose source is a person's correction — a suggestion
        is never learned from (Rule 27d)."""
        marks = ",".join("?" * len(USER_CORRECTION_SOURCES))
        row = await self._one(
            f"SELECT camera_box FROM video_projects WHERE camera_box_source IN ({marks}) AND camera_box IS NOT NULL "  # noqa: S608
            "ORDER BY updated_at DESC, rowid DESC LIMIT 1",
            tuple(sorted(USER_CORRECTION_SOURCES)),
        )
        if row and row[0]:
            try:
                box = json.loads(row[0])
                if isinstance(box, dict):
                    return {k: float(box[k]) for k in ("x", "y", "w", "h")}, "learned"
            except (ValueError, TypeError, KeyError):
                pass
        return {k: float(default[k]) for k in ("x", "y", "w", "h")}, "default"

    # ── sources ───────────────────────────────────────────────────────

    async def add_source(self, *, pid: str, role: str, logical_path: str, original_name: str,
                         size_bytes: int, sha256: str) -> dict[str, Any]:
        sid = f"src-{secrets.token_hex(6)}"
        await self._exec("DELETE FROM video_sources WHERE video_project_id = ? AND role = ?", (pid, role))
        await self._exec(
            f"INSERT INTO video_sources ({_SOURCE_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?)",
            (sid, pid, role, logical_path, original_name, int(size_bytes), sha256, _now()),
        )
        return await self.get_source(pid, role)  # type: ignore[return-value]

    async def get_source(self, pid: str, role: str) -> dict[str, Any] | None:
        row = await self._one(f"SELECT {_SOURCE_COLS} FROM video_sources WHERE video_project_id = ? AND role = ?", (pid, role))
        return _source_row(row) if row else None

    async def sources(self, pid: str) -> list[dict[str, Any]]:
        rows = await self._all(f"SELECT {_SOURCE_COLS} FROM video_sources WHERE video_project_id = ? ORDER BY role", (pid,))
        return [_source_row(r) for r in rows]

    async def set_probe(self, source_id: str, probe: dict[str, Any]) -> None:
        await self._exec("UPDATE video_sources SET probe = ? WHERE id = ?", (json.dumps(probe), source_id))

    # ── jobs ──────────────────────────────────────────────────────────

    async def create_job(self, pid: str, kind: str = "ingest") -> dict[str, Any]:
        jid = f"vjob-{secrets.token_hex(6)}"
        now = _now()
        await self._exec(
            f"INSERT INTO video_jobs ({_JOB_COLS}) VALUES (?, ?, ?, 'queued', NULL, 0, NULL, 0, NULL, NULL, NULL, NULL, ?, ?)",
            (jid, pid, kind, now, now),
        )
        return await self.get_job(jid)  # type: ignore[return-value]

    async def get_job(self, jid: str) -> dict[str, Any] | None:
        row = await self._one(f"SELECT {_JOB_COLS} FROM video_jobs WHERE id = ?", (jid,))
        return _job_row(row) if row else None

    async def latest_job(self, pid: str, kind: str = "ingest") -> dict[str, Any] | None:
        row = await self._one(
            f"SELECT {_JOB_COLS} FROM video_jobs WHERE video_project_id = ? AND kind = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (pid, kind),
        )
        return _job_row(row) if row else None

    async def active_job(self, pid: str, kind: str = "ingest") -> dict[str, Any] | None:
        row = await self._one(
            f"SELECT {_JOB_COLS} FROM video_jobs WHERE video_project_id = ? AND kind = ? AND status IN ('queued', 'running') "
            "ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (pid, kind),
        )
        return _job_row(row) if row else None

    async def jobs_with_status(self, status: str) -> list[dict[str, Any]]:
        rows = await self._all(f"SELECT {_JOB_COLS} FROM video_jobs WHERE status = ?", (status,))
        return [_job_row(r) for r in rows]

    _JOB_FIELDS = frozenset({  # arch:deterministic — the job columns update_job may write (SQL allowlist)
                             "status", "phase", "progress", "work_queue_id", "error_reason", "error_detail",
                             "started_at", "finished_at", "cancel_requested"})

    async def update_job(self, jid: str, **fields: Any) -> None:
        bad = set(fields) - self._JOB_FIELDS
        if bad:
            raise ValueError(f"unknown job fields: {sorted(bad)}")
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields)
        await self._exec(f"UPDATE video_jobs SET {cols}, updated_at = ? WHERE id = ?",  # noqa: S608 — keys checked above
                         (*fields.values(), _now(), jid))

    async def request_cancel(self, jid: str) -> None:
        await self._exec("UPDATE video_jobs SET cancel_requested = 1, updated_at = ? WHERE id = ?", (_now(), jid))

    async def cancel_requested(self, jid: str) -> bool:
        row = await self._one("SELECT cancel_requested FROM video_jobs WHERE id = ?", (jid,))
        return bool(row and row[0])

    # ── transcript ────────────────────────────────────────────────────

    async def save_transcript(self, *, pid: str, source_id: str, backend: str, model: str, language: str,
                              words: list[dict[str, Any]]) -> str:
        """Replace the project's transcript with ``words`` (each ``{start_ms,
        end_ms, text, probability, segment_idx}``) in one transaction."""
        await self._ready()
        old = [r[0] for r in await self._all("SELECT id FROM video_transcripts WHERE video_project_id = ?", (pid,))]
        tid = f"vtr-{secrets.token_hex(6)}"
        for o in old:
            await self._db.execute("DELETE FROM video_words WHERE transcript_id = ?", (o,))
        await self._db.execute("DELETE FROM video_transcripts WHERE video_project_id = ?", (pid,))
        await self._db.execute(
            "INSERT INTO video_transcripts (id, video_project_id, source_id, backend, model, language, word_count, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (tid, pid, source_id, backend, model, language, len(words), _now()),
        )
        await self._db.executemany(
            "INSERT INTO video_words (transcript_id, idx, start_ms, end_ms, text, probability, segment_idx) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(tid, i, int(w["start_ms"]), int(w["end_ms"]), str(w["text"]), w.get("probability"), int(w.get("segment_idx") or 0))
             for i, w in enumerate(words)],
        )
        await self._db.commit()
        return tid

    async def transcript_summary(self, pid: str) -> dict[str, Any] | None:
        row = await self._one(
            "SELECT id, source_id, backend, model, language, word_count, created_at FROM video_transcripts WHERE video_project_id = ?",
            (pid,),
        )
        if not row:
            return None
        return {"id": row[0], "source_id": row[1], "backend": row[2], "model": row[3], "language": row[4],
                "word_count": row[5], "created_at": row[6]}

    async def words(self, pid: str, *, start_ms: int | None = None, end_ms: int | None = None,
                    limit: int = 500, offset: int = 0) -> dict[str, Any]:
        """Words overlapping ``[start_ms, end_ms)``, in order. ``total`` is the
        true count of the window, not the page (Rule 20)."""
        summary = await self.transcript_summary(pid)
        if summary is None:
            return {"items": [], "total": 0, "has_more": False, "transcript": None}
        where = ["transcript_id = ?"]
        params: list[Any] = [summary["id"]]
        if start_ms is not None:
            where.append("end_ms > ?")
            params.append(int(start_ms))
        if end_ms is not None:
            where.append("start_ms < ?")
            params.append(int(end_ms))
        clause = " AND ".join(where)
        total_row = await self._one(f"SELECT COUNT(*) FROM video_words WHERE {clause}", tuple(params))  # noqa: S608
        total = int(total_row[0]) if total_row else 0
        rows = await self._all(
            f"SELECT idx, start_ms, end_ms, text, probability, segment_idx FROM video_words WHERE {clause} "  # noqa: S608
            "ORDER BY idx LIMIT ? OFFSET ?",
            (*params, int(limit), int(offset)),
        )
        items = [{"idx": r[0], "start_ms": r[1], "end_ms": r[2], "text": r[3], "probability": r[4], "segment_idx": r[5]} for r in rows]
        return {"items": items, "total": total, "has_more": offset + len(items) < total, "transcript": summary}

    # ── silences ──────────────────────────────────────────────────────

    async def save_silences(self, pid: str, spans: list[tuple[int, int]]) -> None:
        await self._ready()
        await self._db.execute("DELETE FROM video_silences WHERE video_project_id = ?", (pid,))
        await self._db.executemany(
            "INSERT OR REPLACE INTO video_silences (video_project_id, start_ms, end_ms) VALUES (?, ?, ?)",
            [(pid, int(a), int(b)) for a, b in spans],
        )
        await self._db.commit()

    async def silences(self, pid: str, *, start_ms: int | None = None, end_ms: int | None = None) -> list[dict[str, int]]:
        where = ["video_project_id = ?"]
        params: list[Any] = [pid]
        if start_ms is not None:
            where.append("end_ms > ?")
            params.append(int(start_ms))
        if end_ms is not None:
            where.append("start_ms < ?")
            params.append(int(end_ms))
        rows = await self._all(
            f"SELECT start_ms, end_ms FROM video_silences WHERE {' AND '.join(where)} ORDER BY start_ms",  # noqa: S608
            tuple(params),
        )
        return [{"start_ms": r[0], "end_ms": r[1]} for r in rows]

    # ── edit revisions (VID1-02) ──────────────────────────────────────

    async def edit_pointers(self, pid: str) -> tuple[int | None, int | None]:
        row = await self._one("SELECT head_revision, redo_revision FROM video_projects WHERE id = ?", (pid,))
        return (row[0], row[1]) if row else (None, None)

    async def get_revision(self, pid: str, revision: int) -> dict[str, Any] | None:
        row = await self._one(
            "SELECT revision, parent_revision, author, agent_key, ops, summary, document, created_at "
            "FROM video_edit_revisions WHERE video_project_id = ? AND revision = ?",
            (pid, int(revision)),
        )
        if not row:
            return None
        return {"revision": row[0], "parent_revision": row[1], "author": row[2], "agent_key": row[3],
                "ops": json.loads(row[4]), "summary": row[5], "document": json.loads(row[6]), "created_at": row[7]}

    async def head_revision(self, pid: str) -> dict[str, Any] | None:
        head, _redo = await self.edit_pointers(pid)
        return await self.get_revision(pid, head) if head is not None else None

    async def write_revision(self, pid: str, *, base_revision: int | None, author: str, ops: list[Any],
                             summary: str, document: dict[str, Any], agent_key: str | None = None) -> int:
        """A new revision on top of ``base_revision``, made the head, with the
        redo pointer cleared. Raises :class:`EditConflict` when the base is no
        longer the head: the insert and the compare-and-set of the head share
        one transaction, so two writers can never both win."""
        await self._ready()
        head, _redo = await self.edit_pointers(pid)
        if head != base_revision:
            raise EditConflict(head)
        top = await self._one("SELECT MAX(revision) FROM video_edit_revisions WHERE video_project_id = ?", (pid,))
        revision = int(top[0] or 0) + 1 if top else 1
        try:
            await self._db.execute(
                "INSERT INTO video_edit_revisions (video_project_id, revision, parent_revision, author, agent_key, ops, "
                "summary, document, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (pid, revision, base_revision, author, agent_key, json.dumps(ops), summary[:300],
                 json.dumps(document), _now()),
            )
            async with self._db.execute(
                "UPDATE video_projects SET head_revision = ?, redo_revision = NULL, updated_at = ? "
                "WHERE id = ? AND head_revision IS ?",
                (revision, _now(), pid, base_revision),
            ) as cur:
                moved = cur.rowcount
            if moved != 1:
                await self._db.rollback()
                raise EditConflict((await self.edit_pointers(pid))[0])
            await self._db.commit()
        except EditConflict:
            raise
        except Exception as exc:
            await self._db.rollback()
            text = str(exc).lower()
            if "unique" in text or "primary key" in text:
                raise EditConflict((await self.edit_pointers(pid))[0]) from None
            raise
        return revision

    async def _move_head(self, pid: str, *, expect: int | None, head: int | None, redo: int | None) -> None:
        async with self._db.execute(
            "UPDATE video_projects SET head_revision = ?, redo_revision = ?, updated_at = ? "
            "WHERE id = ? AND head_revision IS ?",
            (head, redo, _now(), pid, expect),
        ) as cur:
            moved = cur.rowcount
        if moved != 1:
            await self._db.rollback()
            raise EditConflict((await self.edit_pointers(pid))[0])
        await self._db.commit()

    async def undo(self, pid: str, *, base_revision: int | None) -> int:
        """Head to its parent. The redo pointer remembers the furthest undone
        revision, so several redos walk back up the same line. Raises
        :class:`EditConflict` on a stale base and ``ValueError`` when there is
        nothing to undo."""
        head, redo = await self.edit_pointers(pid)
        if head != base_revision:
            raise EditConflict(head)
        current = await self.get_revision(pid, head) if head is not None else None
        if current is None or current["parent_revision"] is None:
            raise ValueError("nothing to undo")
        await self._move_head(pid, expect=head, head=current["parent_revision"],
                              redo=redo if redo is not None else head)
        return current["parent_revision"]

    async def redo(self, pid: str, *, base_revision: int | None) -> int:
        """One step back up toward the redo pointer; ``ValueError`` when there
        is nothing to redo."""
        head, tip = await self.edit_pointers(pid)
        if head != base_revision:
            raise EditConflict(head)
        if tip is None:
            raise ValueError("nothing to redo")
        step = tip
        while True:
            row = await self.get_revision(pid, step)
            if row is None or row["parent_revision"] is None:
                raise ValueError("nothing to redo")
            if row["parent_revision"] == head:
                break
            step = row["parent_revision"]
        await self._move_head(pid, expect=head, head=step, redo=None if step == tip else tip)
        return step

    async def list_revisions(self, pid: str, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        total_row = await self._one("SELECT COUNT(*) FROM video_edit_revisions WHERE video_project_id = ?", (pid,))
        total = int(total_row[0]) if total_row else 0
        rows = await self._all(
            "SELECT revision, parent_revision, author, agent_key, summary, created_at FROM video_edit_revisions "
            "WHERE video_project_id = ? ORDER BY revision DESC LIMIT ? OFFSET ?",
            (pid, int(limit), int(offset)),
        )
        items = [{"revision": r[0], "parent_revision": r[1], "author": r[2], "agent_key": r[3], "summary": r[4],
                  "created_at": r[5]} for r in rows]
        return {"items": items, "total": total, "has_more": offset + len(items) < total}

    # ── all words of the transcript (VID1-02) ─────────────────────────

    async def all_words(self, pid: str) -> list[dict[str, Any]]:
        """Every word of the project's transcript, in order. The cut's time
        computation needs the whole list; a 10-minute recording is about
        1,500 rows."""
        summary = await self.transcript_summary(pid)
        if summary is None:
            return []
        rows = await self._all(
            "SELECT idx, start_ms, end_ms, text, probability, segment_idx FROM video_words "
            "WHERE transcript_id = ? ORDER BY idx",
            (summary["id"],),
        )
        return [{"idx": r[0], "start_ms": r[1], "end_ms": r[2], "text": r[3], "probability": r[4], "segment_idx": r[5]}
                for r in rows]

    # ── cut corrections (VID1-02, Rule 27) ────────────────────────────

    async def add_correction(self, *, pid: str, action: str, reason: str | None, suggested_by: str | None,
                             words: str, context: str, language: str, silence_ms: int | None = None) -> None:
        await self._exec(
            "INSERT INTO video_cut_corrections (video_project_id, action, reason, suggested_by, words, context, "
            "language, silence_ms, source, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'user_override', ?)",
            (pid, action, reason, suggested_by, words, context, language, silence_ms, _now()),
        )

    async def corrections(self, *, language: str, limit: int = 500) -> list[dict[str, Any]]:
        """The person's corrections for one language, newest first. Only
        ``user_override`` rows exist in this table (Rule 27d)."""
        rows = await self._all(
            "SELECT video_project_id, action, reason, suggested_by, words, context, language, silence_ms, created_at "
            "FROM video_cut_corrections WHERE language = ? AND source = 'user_override' "
            "ORDER BY created_at DESC, id DESC LIMIT ?",
            (language, int(limit)),
        )
        return [{"project": r[0], "action": r[1], "reason": r[2], "suggested_by": r[3], "words": r[4],
                 "context": r[5], "language": r[6], "silence_ms": r[7], "created_at": r[8]} for r in rows]

    # ── overlay corrections (VID1-03, Rule 27) ────────────────────────

    async def add_overlay_correction(self, *, pid: str, action: str, template: str, text: str, words: str,
                                     language: str, start_word: int | None = None, end_word: int | None = None,
                                     before: dict[str, Any] | None = None,
                                     after: dict[str, Any] | None = None) -> None:
        await self._exec(
            "INSERT INTO video_overlay_corrections (video_project_id, action, template, text, before_json, "
            "after_json, start_word, end_word, words, language, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'user_override', ?)",
            (pid, action, template, text, json.dumps(before) if before is not None else None,
             json.dumps(after) if after is not None else None, start_word, end_word, words, language, _now()),
        )

    async def overlay_corrections(self, *, language: str | None = None, pid: str | None = None,
                                  limit: int = 500) -> list[dict[str, Any]]:
        """The person's overlay corrections, newest first, for one language
        or one project. Only ``user_override`` rows exist (Rule 27d)."""
        where, args = ["source = 'user_override'"], []
        if language is not None:
            where.append("language = ?")
            args.append(language)
        if pid is not None:
            where.append("video_project_id = ?")
            args.append(pid)
        rows = await self._all(
            "SELECT video_project_id, action, template, text, before_json, after_json, start_word, end_word, words, "
            f"language, created_at FROM video_overlay_corrections WHERE {' AND '.join(where)} "
            "ORDER BY created_at DESC, id DESC LIMIT ?",
            (*args, int(limit)),
        )

        def _load(raw: Any) -> Any:
            try:
                return json.loads(raw) if raw else None
            except (ValueError, TypeError):
                return None

        return [{"project": r[0], "action": r[1], "template": r[2], "text": r[3], "before": _load(r[4]),
                 "after": _load(r[5]), "start_word": r[6], "end_word": r[7], "words": r[8], "language": r[9],
                 "created_at": r[10]} for r in rows]

    # ── effect corrections (VID1-16, Rule 27) ─────────────────────────

    async def add_effect_correction(self, *, pid: str, action: str, effect_type: str, start_word: int, end_word: int,
                                    words: str, language: str, before: dict[str, Any] | None = None,
                                    after: dict[str, Any] | None = None) -> None:
        await self._exec(
            "INSERT INTO video_effect_corrections (video_project_id, action, effect_type, start_word, end_word, before_json, "
            "after_json, words, language, source, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'user_override', ?)",
            (pid, action, effect_type, int(start_word), int(end_word), json.dumps(before) if before is not None else None,
             json.dumps(after) if after is not None else None, words, language, _now()),
        )

    async def effect_corrections(self, *, pid: str | None = None, language: str | None = None,
                                 limit: int = 500) -> list[dict[str, Any]]:
        """The person's effect and layout corrections, newest first. Only
        ``user_override`` rows exist (Rule 27d)."""
        where, args = ["source = 'user_override'"], []
        if pid is not None:
            where.append("video_project_id = ?")
            args.append(pid)
        if language is not None:
            where.append("language = ?")
            args.append(language)
        rows = await self._all(
            "SELECT video_project_id, action, effect_type, start_word, end_word, before_json, after_json, words, language, "
            f"created_at FROM video_effect_corrections WHERE {' AND '.join(where)} ORDER BY created_at DESC, id DESC LIMIT ?",
            (*args, int(limit)))

        def _load(raw: Any) -> Any:
            try:
                return json.loads(raw) if raw else None
            except (ValueError, TypeError):
                return None

        return [{"project": r[0], "action": r[1], "type": r[2], "start_word": r[3], "end_word": r[4],
                 "before": _load(r[5]), "after": _load(r[6]), "words": r[7], "language": r[8], "created_at": r[9]}
                for r in rows]

    # ── privacy findings (VID1-16 spec 7) ─────────────────────────────

    _FINDING_COLS = ("id, video_project_id, transcript_id, kind, masked, text_hash, region_json, start_ms, end_ms, "
                     "start_word, end_word, state, effect_id, source, created_at, decided_at")

    @staticmethod
    def _finding_row(r: Any) -> dict[str, Any]:
        try:
            region = json.loads(r[6])
        except (ValueError, TypeError):
            region = None
        return {"id": r[0], "project": r[1], "transcript_id": r[2], "kind": r[3], "masked": r[4], "text_hash": r[5],
                "region": region, "start_ms": r[7], "end_ms": r[8], "start_word": r[9], "end_word": r[10],
                "state": r[11], "effect_id": r[12], "source": r[13], "created_at": r[14], "decided_at": r[15]}

    async def replace_findings(self, pid: str, transcript_id: str, rows: list[dict[str, Any]]) -> None:
        """The project's findings become ``rows`` (a re-run replaces the
        previous review; the caller has carried decisions over)."""
        await self._ready()
        await self._db.execute("DELETE FROM video_privacy_findings WHERE video_project_id = ?", (pid,))
        now = _now()
        await self._db.executemany(
            f"INSERT INTO video_privacy_findings ({self._FINDING_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(r["id"], pid, transcript_id, r["kind"], r["masked"], r["text_hash"], json.dumps(r["region"]),
              int(r["start_ms"]), int(r["end_ms"]), int(r["start_word"]), int(r["end_word"]), r["state"],
              r.get("effect_id"), r.get("source"), now, r.get("decided_at")) for r in rows],
        )
        await self._db.commit()

    async def findings(self, pid: str) -> list[dict[str, Any]]:
        rows = await self._all(
            f"SELECT {self._FINDING_COLS} FROM video_privacy_findings WHERE video_project_id = ? ORDER BY start_ms, id",
            (pid,))
        return [self._finding_row(r) for r in rows]

    async def get_finding(self, pid: str, fid: str) -> dict[str, Any] | None:
        row = await self._one(
            f"SELECT {self._FINDING_COLS} FROM video_privacy_findings WHERE video_project_id = ? AND id = ?", (pid, fid))
        return self._finding_row(row) if row else None

    async def decide_findings(self, pid: str, ids: list[str], *, state: str, source: str,
                              effect_id: str | None = None) -> None:
        if not ids:
            return
        marks = ", ".join("?" for _ in ids)
        await self._exec(
            f"UPDATE video_privacy_findings SET state = ?, source = ?, effect_id = COALESCE(?, effect_id), decided_at = ? "
            f"WHERE video_project_id = ? AND id IN ({marks})",
            (state, source, effect_id, _now(), pid, *ids))

    # ── quality gate (VID1-08) ────────────────────────────────────────

    _QFINDING_COLS = ("id, video_project_id, run_id, rule, severity, item_id, at_ms, region_json, detail, "
                      "params_json, spec_hash, source")

    @staticmethod
    def _qfinding_row(r: Any) -> dict[str, Any]:
        def load(raw: Any, default: Any) -> Any:
            try:
                return json.loads(raw) if raw else default
            except (ValueError, TypeError):
                return default

        return {"id": r[0], "project": r[1], "run_id": r[2], "rule": r[3], "severity": r[4], "item_id": r[5],
                "at_ms": r[6], "region": load(r[7], None), "detail": r[8], "params": load(r[9], {}),
                "spec_hash": r[10], "source": r[11]}

    async def save_quality_run(self, pid: str, *, revision: int, job_id: str, counts: dict[str, Any],
                               statement: dict[str, Any], vision: dict[str, Any] | None,
                               findings: list[dict[str, Any]]) -> dict[str, Any]:
        """One run and its findings, in one transaction."""
        await self._ready()
        rid = f"vqr-{secrets.token_hex(6)}"
        now = _now()
        await self._db.execute(
            "INSERT INTO video_quality_runs (id, video_project_id, revision, job_id, counts_json, statement_json, "
            "vision_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (rid, pid, int(revision), job_id, json.dumps(counts), json.dumps(statement),
             json.dumps(vision) if vision is not None else None, now))
        await self._db.executemany(
            f"INSERT INTO video_quality_findings ({self._QFINDING_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(f"vqf-{secrets.token_hex(5)}", pid, rid, f["rule"], f["severity"], f.get("item_id"), f.get("at_ms"),
              json.dumps(f["region"]) if f.get("region") else None, str(f.get("detail") or ""),
              json.dumps(f.get("params") or {}), str(f.get("spec_hash") or ""), str(f.get("source") or "code"))
             for f in findings])
        await self._db.commit()
        return await self.latest_quality_run(pid)  # type: ignore[return-value]

    async def latest_quality_run(self, pid: str) -> dict[str, Any] | None:
        row = await self._one(
            "SELECT id, video_project_id, revision, job_id, counts_json, statement_json, vision_json, created_at "
            "FROM video_quality_runs WHERE video_project_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1", (pid,))
        if row is None:
            return None

        def load(raw: Any) -> Any:
            try:
                return json.loads(raw) if raw else None
            except (ValueError, TypeError):
                return None

        return {"id": row[0], "project": row[1], "revision": row[2], "job_id": row[3], "counts": load(row[4]) or {},
                "statement": load(row[5]) or {}, "vision": load(row[6]), "created_at": row[7]}

    async def quality_findings(self, run_id: str) -> list[dict[str, Any]]:
        rows = await self._all(
            f"SELECT {self._QFINDING_COLS} FROM video_quality_findings WHERE run_id = ? "
            "ORDER BY CASE severity WHEN 'fail' THEN 0 ELSE 1 END, at_ms, id", (run_id,))
        return [self._qfinding_row(r) for r in rows]

    async def get_quality_finding(self, pid: str, fid: str) -> dict[str, Any] | None:
        row = await self._one(
            f"SELECT {self._QFINDING_COLS} FROM video_quality_findings WHERE video_project_id = ? AND id = ?", (pid, fid))
        return self._qfinding_row(row) if row else None

    async def quality_dismissals(self, pid: str) -> dict[tuple[str, str], dict[str, Any]]:
        rows = await self._all(
            "SELECT rule, spec_hash, reason, created_at FROM video_quality_dismissals WHERE video_project_id = ?", (pid,))
        return {(r[0], r[1]): {"reason": r[2], "created_at": r[3]} for r in rows}

    async def dismiss_quality(self, pid: str, rule: str, spec_hash: str, reason: str) -> None:
        await self._exec(
            "INSERT INTO video_quality_dismissals (video_project_id, rule, spec_hash, reason, created_at) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT (video_project_id, rule, spec_hash) "
            "DO UPDATE SET reason = excluded.reason, created_at = excluded.created_at",
            (pid, rule, spec_hash, reason, _now()))

    async def restore_quality(self, pid: str, rule: str, spec_hash: str) -> None:
        await self._exec("DELETE FROM video_quality_dismissals WHERE video_project_id = ? AND rule = ? AND spec_hash = ?",
                         (pid, rule, spec_hash))

    # ── renders (VID1-02 spec 5.1) ────────────────────────────────────

    _RENDER_COLS = ("id, video_project_id, revision, job_id, logical_path, duration_ms, verification, status, created_at, "
                    "options")
    _RENDER_FIELDS = frozenset({  # arch:deterministic — the render columns update_render may write (SQL allowlist)
                                "logical_path", "duration_ms", "verification", "status"})

    @staticmethod
    def _render_row(r: Any) -> dict[str, Any]:
        verification = None
        if r[6]:
            try:
                verification = json.loads(r[6])
            except (ValueError, TypeError):
                verification = None
        try:
            options = json.loads(r[9]) if r[9] else {}
        except (ValueError, TypeError):
            options = {}
        return {"id": r[0], "video_project_id": r[1], "revision": r[2], "job_id": r[3], "logical_path": r[4],
                "duration_ms": r[5], "verification": verification, "status": r[7], "created_at": r[8],
                "options": options}

    async def create_render(self, *, pid: str, revision: int, job_id: str,
                            options: dict[str, Any] | None = None) -> dict[str, Any]:
        rid = f"vren-{secrets.token_hex(6)}"
        await self._exec(
            f"INSERT INTO video_renders ({self._RENDER_COLS}) VALUES (?, ?, ?, ?, NULL, NULL, NULL, 'rendering', ?, ?)",  # noqa: S608
            (rid, pid, int(revision), job_id, _now(), json.dumps(options or {})),
        )
        return await self.get_render(rid)  # type: ignore[return-value]

    async def get_render(self, rid: str) -> dict[str, Any] | None:
        row = await self._one(f"SELECT {self._RENDER_COLS} FROM video_renders WHERE id = ?", (rid,))  # noqa: S608
        return self._render_row(row) if row else None

    async def render_for_job(self, job_id: str) -> dict[str, Any] | None:
        row = await self._one(f"SELECT {self._RENDER_COLS} FROM video_renders WHERE job_id = ?", (job_id,))  # noqa: S608
        return self._render_row(row) if row else None

    async def list_renders(self, pid: str, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        total_row = await self._one("SELECT COUNT(*) FROM video_renders WHERE video_project_id = ?", (pid,))
        total = int(total_row[0]) if total_row else 0
        rows = await self._all(
            f"SELECT {self._RENDER_COLS} FROM video_renders WHERE video_project_id = ? "  # noqa: S608
            "ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?",
            (pid, int(limit), int(offset)),
        )
        items = [self._render_row(r) for r in rows]
        return {"items": items, "total": total, "has_more": offset + len(items) < total}

    async def update_render(self, rid: str, **fields: Any) -> None:
        bad = set(fields) - self._RENDER_FIELDS
        if bad:
            raise ValueError(f"unknown render fields: {sorted(bad)}")
        if "verification" in fields and fields["verification"] is not None and not isinstance(fields["verification"], str):
            fields["verification"] = json.dumps(fields["verification"])
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields)
        await self._exec(f"UPDATE video_renders SET {cols} WHERE id = ?", (*fields.values(), rid))  # noqa: S608 — keys checked

    async def delete_render(self, rid: str) -> None:
        await self._exec("DELETE FROM video_renders WHERE id = ?", (rid,))
