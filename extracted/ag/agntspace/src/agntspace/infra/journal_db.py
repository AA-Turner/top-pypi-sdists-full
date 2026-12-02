"""Separate SQLite file for journal + memory prose (SQL-primary storage, Phase 4).

Phase 4 of the SQL-primary storage restructure (see
``tasks/plan-sql-primary-storage.md`` + ``tasks/plan-phase4-journal-memory.md``).
Journal and memory are markdown files under ``agntspace-journal/`` and
``agntspace/memory/``; this substrate mirrors them into queryable tables so the
journal/memory API and (load-bearing) the system-prompt injection stop paying a
per-read markdown walk.

SCOPE — the two halves of the substrate (different loop-sensitivity, see plan):
  * AGENT-authored (file is already a generated artifact): agent journal files
    (observations / briefing / eod / reflection / weekly-reflection), daily
    memory, summary layers (+ archives), pending memory updates.
  * USER-authored (loop-sensitive, needs import-sync at retire): the user
    journal + per-note rich files.

EXCLUDED from this substrate (deliberately, documented — NOT in the plan's table
set, and each is its own concern):
  * ``memory/MEMORY.md`` — ALREADY a derived/assembled view ("do not edit
    directly — Source: memory/summaries/"). Post-migration it is a SELECT over
    ``memory_summaries``, not a table of its own. We never mirror it.
  * ``memory/conversations/*`` — conversation-arc prose; the conversation BUFFER
    is already its own SQLite db (memory/conversation.py). Out of scope.
  * ``memory/dreams/{deep,light,rem}/*`` — dream reports; the dream OUTPUT
    (triples) already lives in graph.db (Phase 1). Out of scope.
  * ``memory/graph/*`` — the SPO graph JSON (Phase 1, graph.db). Out of scope.
  * ``memory/pending/<*-proposals>/*`` — capability-gap proposals (Rule 21), a
    different substrate. Current ``pending/memory-updates_*.md`` and legacy
    ``pending/memory_*.md`` review files are mirrored here.

Six tables live here:

    journal_entries   -- one row per journal file (user + agent), sections + body
    journal_notes     -- per-note rich files (journal/user/notes/{date}/{slug}.md)
    memory_daily      -- daily memory consolidation (ground truth, never deleted)
    memory_summaries  -- rolling layers (period='') + dated archives (period=stem)
    memory_pending    -- pending/approved memory updates
    journal_meta      -- schema_version + the recreate guard

Why a separate ``journal.db`` file (per the DB-split convention — same as
``graph.db`` / ``vault_search.db`` / ``articles.db``): sibling SQLite files have
INDEPENDENT writer locks, so the tight daily-cycle read-write loop over
journal+memory can't be starved by an unrelated heavy writer on ``agntspace.db``.

DESIGN — "document + extracted columns" (identical to ``articles_db.py`` /
``graph_db.py``): each row carries the FULL frontmatter dict verbatim in a
lossless ``frontmatter_json`` TEXT column (no field ever dropped; a future
frontmatter field lands there without an ALTER) PLUS typed columns extracted for
the query-load-bearing fields, and the markdown body in its own column.
Reconstructing the original file is lossless from ``frontmatter_json`` + body.

PHASE STATUS (this module = Phase 4, slice 4.1 — additive, zero behavior change):
  * ``init_journal_schema`` + ``backfill_journal_to_sqlite`` ship here.
  * Backfill is TRUNCATE-then-load: MATERIALIZES the current markdown into
    SQLite. Idempotent, converges to (SQLite == files). Correct while the
    markdown files are still the source of truth (dual-write soak before reads
    flip).
  * NOT in this slice: dual-write from the write sites (slice 4.2), the read-flip
    behind ``[storage] journal_backend`` (slice 4.3), ``export_to_markdown``
    (4.4), and import-sync + retirement (4.5). See the plan doc.

PHASE-3 LESSONS APPLIED UP FRONT (the articles.db slice 3.1 caught these the hard
way on a real vault; we encode them from the start here):
  * ``default=str`` on every ``json.dumps`` of frontmatter — note files carry an
    UNQUOTED ``date:`` which the frontmatter lib parses to a ``datetime.date``;
    ``json.dumps`` on it raises "Object of type date is not JSON serializable",
    which rolls back the WHOLE backfill and leaves the db empty.
  * PK = the true file identity, never a derived label. For ``memory_summaries``
    the path-derived ``period`` slot ('' current / stem archive) is load-bearing:
    the current ``summaries/week.md`` and its archive ``summaries/week/2026-W25.md``
    carry the SAME frontmatter ``period: 2026-W25`` — keying on the frontmatter
    value would collapse the two files to one row (the Phase-3 slug-collapse bug).
  * The loader exclusion mirrors the read path EXACTLY (dot-prefixed segments /
    ``_``-prefixed basenames) so the substrate never ingests files the API skips.
  * ``schema_version`` recreate guard — the substrate is a rebuildable projection,
    so a version bump just DROPs + recreates the data tables.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

import aiosqlite

from agntspace.infra.database import resilient_connect
from agntspace.memory.pending import pending_memory_date

if TYPE_CHECKING:
    from agntspace.vault.reader import VaultReader

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────────────────────────────────────

SCHEMA_DDL: tuple[str, ...] = (  # arch:deterministic
    # One row per journal file. PK = (date, kind, author): each (kind, date) maps
    # to exactly one file (one user-journal per day, one eod per day, …), and
    # author is determined by kind (user-journal → user, agnt/* → agent) so the
    # triple is 1:1 with the file. ``path`` (the logical file identity) is also
    # stored — it is what the slice-4.2 dual-write hook + the reconcile key on.
    # For weekly_reflection, ``date`` is the ISO-week label (2026-W18), not a
    # calendar date — it is still the file's identity component.
    """
    CREATE TABLE IF NOT EXISTS journal_entries (
        date              TEXT NOT NULL DEFAULT '',
        kind              TEXT NOT NULL DEFAULT '',
        author            TEXT NOT NULL DEFAULT '',
        agent_name        TEXT NOT NULL DEFAULT '',
        title             TEXT NOT NULL DEFAULT '',
        path              TEXT NOT NULL DEFAULT '',
        sections_json     TEXT NOT NULL DEFAULT '{}',
        body              TEXT NOT NULL DEFAULT '',
        frontmatter_json  TEXT NOT NULL,
        created_at        TEXT NOT NULL DEFAULT '',
        updated_at        TEXT NOT NULL DEFAULT '',
        mtime             REAL NOT NULL DEFAULT 0.0,
        has_blockers      INTEGER NOT NULL DEFAULT 0,
        has_questions     INTEGER NOT NULL DEFAULT 0,
        reflection_status TEXT NOT NULL DEFAULT '',
        quiet_day         INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (date, kind, author)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_journal_entries_date ON journal_entries(date)",
    "CREATE INDEX IF NOT EXISTS idx_journal_entries_kind ON journal_entries(kind)",
    "CREATE INDEX IF NOT EXISTS idx_journal_entries_author ON journal_entries(author)",
    "CREATE INDEX IF NOT EXISTS idx_journal_entries_path ON journal_entries(path)",
    # Per-note rich files. (date, slug) is 1:1 with the file — the slug is
    # collision-resolved within a date by the journal service. ``path`` stored
    # for the dual-write/reconcile key.
    """
    CREATE TABLE IF NOT EXISTS journal_notes (
        date              TEXT NOT NULL DEFAULT '',
        slug              TEXT NOT NULL DEFAULT '',
        title             TEXT NOT NULL DEFAULT '',
        path              TEXT NOT NULL DEFAULT '',
        body              TEXT NOT NULL DEFAULT '',
        timestamp         TEXT NOT NULL DEFAULT '',
        body_chars        INTEGER NOT NULL DEFAULT 0,
        has_images        INTEGER NOT NULL DEFAULT 0,
        frontmatter_json  TEXT NOT NULL,
        mtime             REAL NOT NULL DEFAULT 0.0,
        PRIMARY KEY (date, slug)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_journal_notes_date ON journal_notes(date)",
    "CREATE INDEX IF NOT EXISTS idx_journal_notes_path ON journal_notes(path)",
    # Daily memory consolidation — ground truth, one file per calendar day. PK =
    # date. ``year`` / ``month`` are derived from the date for partition queries.
    """
    CREATE TABLE IF NOT EXISTS memory_daily (
        date              TEXT NOT NULL DEFAULT '',
        year              TEXT NOT NULL DEFAULT '',
        month             TEXT NOT NULL DEFAULT '',
        path              TEXT NOT NULL DEFAULT '',
        content           TEXT NOT NULL DEFAULT '',
        frontmatter_json  TEXT NOT NULL,
        created_at        TEXT NOT NULL DEFAULT '',
        updated_at        TEXT NOT NULL DEFAULT '',
        mtime             REAL NOT NULL DEFAULT 0.0,
        PRIMARY KEY (date)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_memory_daily_yearmonth ON memory_daily(year, month)",
    # Rolling summary layers + dated archives. PK = (layer, period) where
    # ``period`` is the PATH-derived slot: '' for the current rolling file
    # (summaries/{layer}.md), else the archive stem (summaries/{layer}/{stem}.md).
    # CRITICAL: must NOT key on the frontmatter ``period`` field — the current
    # week.md and its archive week/2026-W25.md carry the SAME frontmatter period
    # (2026-W25), so keying on it collapses both files to one row (the Phase-3
    # slug-collapse bug). The frontmatter period is preserved in frontmatter_json.
    """
    CREATE TABLE IF NOT EXISTS memory_summaries (
        layer             TEXT NOT NULL DEFAULT '',
        period            TEXT NOT NULL DEFAULT '',
        path              TEXT NOT NULL DEFAULT '',
        content           TEXT NOT NULL DEFAULT '',
        frontmatter_json  TEXT NOT NULL,
        size_bytes        INTEGER NOT NULL DEFAULT 0,
        updated_at        TEXT NOT NULL DEFAULT '',
        mtime             REAL NOT NULL DEFAULT 0.0,
        PRIMARY KEY (layer, period)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_memory_summaries_layer ON memory_summaries(layer)",
    # Pending/approved memory updates. One current or legacy review file per
    # date; the status flips pending→approved IN PLACE (same file) so the file
    # identity is the date, NOT (date, status) — keying on status would orphan a
    # stale (date, pending) row when it flips. PK = date; status is a column.
    """
    CREATE TABLE IF NOT EXISTS memory_pending (
        date              TEXT NOT NULL DEFAULT '',
        status            TEXT NOT NULL DEFAULT '',
        path              TEXT NOT NULL DEFAULT '',
        content           TEXT NOT NULL DEFAULT '',
        source            TEXT NOT NULL DEFAULT '',
        source_date       TEXT NOT NULL DEFAULT '',
        correlation_id    TEXT NOT NULL DEFAULT '',
        frontmatter_json  TEXT NOT NULL,
        mtime             REAL NOT NULL DEFAULT 0.0,
        PRIMARY KEY (date)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_memory_pending_status ON memory_pending(status)",
    """
    CREATE TABLE IF NOT EXISTS journal_meta (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
)

# The data tables (everything except journal_meta) — DROPped + recreated on a
# stale schema version. Order matters only for readability.
_DATA_TABLES = (  # arch:deterministic — SQL table names (schema identity, not strategy)
    "journal_entries",
    "journal_notes",
    "memory_daily",
    "memory_summaries",
    "memory_pending",
)


# ─────────────────────────────────────────────────────────────────────────────
# Connection factories (mirror infra/articles_db.py PRAGMA discipline)
# ─────────────────────────────────────────────────────────────────────────────


async def get_journal_db(journal_path: Path) -> aiosqlite.Connection:
    """Open journal.db with the standard PRAGMA discipline (mirrors
    get_articles_db): WAL + busy_timeout=30000 + synchronous=NORMAL +
    wal_autocheckpoint=200, with a one-time TRUNCATE checkpoint at open."""
    journal_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): rollback-on-failed-statement guard —
    # see ResilientConnection in infra/database.py (wedge incident).
    db = await resilient_connect(journal_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA busy_timeout=30000")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA wal_autocheckpoint=200")
    try:
        await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.debug("journal.db wal_checkpoint failed (non-fatal)", exc_info=True)
    await db.commit()
    return db


async def get_journal_db_read(journal_path: Path) -> aiosqlite.Connection:
    """Open a READ-ONLY aiosqlite connection on journal.db (for the read paths
    once reads flip in slice 4.3). Harmless to ship now — no readers yet."""
    journal_path.parent.mkdir(parents=True, exist_ok=True)
    db = await resilient_connect(f"file:{journal_path}?mode=ro", uri=True)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA busy_timeout=30000")
    return db


# Bump when any data-table shape changes. The substrate is a rebuildable
# projection (boot TRUNCATE-then-load), so a version bump just DROPs the stale
# data tables and recreates them — the next backfill repopulates from the
# markdown source of truth. No data loss.
#   v1: initial (journal_entries / journal_notes / memory_daily /
#       memory_summaries / memory_pending)
SCHEMA_VERSION = 1


async def _read_schema_version(db: aiosqlite.Connection) -> int:
    try:
        cur = await db.execute(
            "SELECT value FROM journal_meta WHERE key = 'schema_version'"
        )
        row = await cur.fetchone()
        await cur.close()
        return int(row[0]) if row and row[0] is not None else 0
    except Exception:
        return 0  # journal_meta absent (fresh db) or unreadable → pre-versioning


async def init_journal_schema(db: aiosqlite.Connection) -> None:
    """Create the journal.db tables + indexes (idempotent). On a stale schema
    version, DROP + recreate the data tables first — safe because the substrate
    is a rebuildable projection of the markdown source."""
    if await _read_schema_version(db) < SCHEMA_VERSION:
        for tbl in _DATA_TABLES:
            await db.execute(f"DROP TABLE IF EXISTS {tbl}")
        await db.commit()
    for stmt in SCHEMA_DDL:
        await db.execute(stmt)
    await db.execute(
        "INSERT OR REPLACE INTO journal_meta(key, value) VALUES ('schema_version', ?)",
        (str(SCHEMA_VERSION),),
    )
    await db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Path classification — route a logical path to its (table, kind) or skip
# ─────────────────────────────────────────────────────────────────────────────

# Agent-journal filename prefix → kind. The journal service writes exactly these
# (defaults/skills/_meta/journal-template) — an unrecognized agnt file is skipped
# (we never guess a kind).
_AGNT_PREFIX_KIND: dict[str, str] = {  # arch:deterministic
    "agent-observations_": "observations",
    "morning-briefing_": "briefing",
    "eod-report_": "eod",
    "daily-reflection_": "reflection",
    "weekly-reflection_": "weekly_reflection",
}
# The on-disk memory/summaries/ layer layout (structural identifiers fixed by
# the file convention, not a tunable content strategy).
_SUMMARY_LAYERS = frozenset({"week", "month", "quarter", "year", "longterm"})  # arch:deterministic
# Layers that have a dated-archive subdir (longterm is a single evolving file).
_ARCHIVE_LAYERS = frozenset({"week", "month", "quarter", "year"})  # arch:deterministic
_YEAR_RE = re.compile(r"^\d{4}$")
_MONTH_RE = re.compile(r"^\d{2}$")


def _excluded_segment(norm: str, base: str) -> bool:
    """Mirror the read-path exclusion EXACTLY: ``_``/``.``-prefixed basenames and
    ANY dot-prefixed path segment (.history / .archives / .obsidian / .trash …).
    Without this the substrate would ingest files the API skips and every count
    would diverge from the file path."""
    if base.startswith(("_", ".")):
        return True
    return any(seg.startswith(".") for seg in norm.split("/") if seg)


def classify_journal_path(logical_path: str) -> tuple[str, str] | None:
    """Route a logical journal/memory path to ``(table, kind)`` or ``None`` (skip).

    The SINGLE source of truth for what this substrate mirrors — SHARED by the
    boot loader AND (slice 4.2) the dual-write hook, so both agree on scope. Pure,
    never raises. Returns ``None`` for any path outside the mirrored set (the
    excluded substrates documented at module top, dotfiles, unknown shapes).
    """
    if not logical_path:
        return None
    norm = logical_path.replace("\\", "/").strip("/")
    parts = [p for p in norm.split("/") if p]
    if len(parts) < 2:
        return None
    base = parts[-1]
    if not base.endswith(".md"):
        return None
    if _excluded_segment(norm, base):
        return None

    root = parts[0]
    if root == "journal":
        sub = parts[1]
        if sub == "user":
            # notes/{date}/{slug}.md  vs  user-journal_{date}.md
            if len(parts) >= 4 and parts[2] == "notes":
                return ("journal_notes", "note")
            if len(parts) == 3 and base.startswith("user-journal_"):
                return ("journal_entries", "journal")
            return None
        if sub == "agnt" and len(parts) == 3:
            for prefix, kind in _AGNT_PREFIX_KIND.items():
                if base.startswith(prefix):
                    return ("journal_entries", kind)
            return None
        return None

    if root == "memory":
        # MEMORY.md is a derived/assembled view — never mirrored (it's a SELECT
        # over memory_summaries post-migration).
        if len(parts) == 2 and base == "MEMORY.md":
            return None
        sub = parts[1]
        if sub == "summaries":
            stem = base[:-3]  # strip .md
            if len(parts) == 3 and stem in _SUMMARY_LAYERS:
                return ("memory_summaries", "current")
            if len(parts) == 4 and parts[2] in _ARCHIVE_LAYERS:
                return ("memory_summaries", "archive")
            return None
        if sub == "pending":
            # Current and legacy pending-memory filenames — proposal subdirs
            # (pending/<*-proposals>/) are a different substrate (Rule 21).
            if len(parts) == 3 and pending_memory_date(base) is not None:
                return ("memory_pending", "pending")
            return None
        # Daily memory: memory/{YYYY}/{MM}/memory_{date}.md
        if (
            len(parts) == 4
            and _YEAR_RE.match(parts[1])
            and _MONTH_RE.match(parts[2])
            and base.startswith("memory_")
        ):
            return ("memory_daily", "daily")
        # conversations/, dreams/, graph/ → out of scope (documented at top).
        return None

    return None


# ─────────────────────────────────────────────────────────────────────────────
# Body / section helpers
# ─────────────────────────────────────────────────────────────────────────────

_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
_DATE_IN_NAME_RE = re.compile(r"(\d{4}-(?:W\d{2}|\d{2}-\d{2}|Q\d|\d{2}))")


def split_sections(body: str) -> dict[str, list[str]]:
    """Split a journal body into ``{heading: [non-empty content lines]}`` by
    ``## `` headers (generic — captures custom sections too). A derived
    convenience for the sidebar / get_section query surface; the lossless store
    is the ``body`` column. Order-preserving over Python 3.7+ dict insertion."""
    out: dict[str, list[str]] = {}
    current: str | None = None
    for line in (body or "").splitlines():
        m = _H2_RE.match(line)
        if m:
            current = m.group(1).strip()
            out.setdefault(current, [])
            continue
        if current is not None:
            stripped = line.strip()
            if stripped:
                out[current].append(stripped)
    return out


_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_HINT_LINE_RE = re.compile(r"^\*[^*]+\*$", re.MULTILINE)


def _section_has_content(lines: list[str] | None) -> bool:
    """Whether a journal section has REAL user content — matches
    ``JournalService.get_section`` truthiness EXACTLY: strip HTML comments + whole
    italic-hint lines (``*…*``, the template placeholders every section ships
    with), then check if anything remains. The has_blockers/has_questions flags
    MUST use this (not a bare "section non-empty") or every templated journal
    falsely flags blockers/questions (the hint line counts as content)."""
    if not lines:
        return False
    content = "\n".join(lines)
    content = _HTML_COMMENT_RE.sub("", content)
    content = _HINT_LINE_RE.sub("", content)
    return bool(content.strip())


def _date_from_name(stem: str) -> str:
    """Pull the date/period token out of a filename stem (``user-journal_2026-06-22``
    → ``2026-06-22``; ``weekly-reflection_2026-W18`` → ``2026-W18``). Falls back
    to the trailing ``_``-suffix token, else ''."""
    m = _DATE_IN_NAME_RE.search(stem)
    if m:
        return m.group(1)
    if "_" in stem:
        return stem.rsplit("_", 1)[-1]
    return ""


def _dumps(data: dict) -> str:
    """``json.dumps`` of a frontmatter dict with the Phase-3 guard: ``default=str``
    so YAML date/datetime values (note files carry an UNQUOTED ``date:``)
    serialize as ISO strings instead of raising and rolling back the backfill."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False, default=str)


# ─────────────────────────────────────────────────────────────────────────────
# Per-file parsers — each returns a row dict keyed by column name (or None)
# ─────────────────────────────────────────────────────────────────────────────


def _read_doc(vault: VaultReader, logical_path: str):
    """Return ``(frontmatter_dict, body, stem, mtime)`` for a logical path, or
    ``None`` when unreadable. Shared spine of every parser. Never raises."""
    paths = getattr(vault, "paths", None)
    if paths is None:
        return None
    try:
        doc = vault.read(logical_path)
    except Exception:
        return None
    fm = doc.metadata if isinstance(doc.metadata, dict) else {}
    body = doc.content or ""
    stem = logical_path.replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".md")
    mtime = 0.0
    try:
        physical = paths.resolve(logical_path)
        stem = physical.stem
        mtime = physical.stat().st_mtime
    except Exception:
        pass
    return fm, body, stem, mtime


def parse_journal_entry(vault: VaultReader, logical_path: str, kind: str) -> dict | None:
    """Parse a journal file (user or agent) into a ``journal_entries`` row dict."""
    read = _read_doc(vault, logical_path)
    if read is None:
        return None
    fm, body, stem, mtime = read
    date = str(fm.get("date") or _date_from_name(stem) or "")
    if not date:
        return None
    author = str(fm.get("author") or ("user" if kind == "journal" else "agent"))
    sections = split_sections(body)
    return {
        "date": date,
        "kind": kind,
        "author": author,
        "agent_name": str(fm.get("agent") or ""),
        "title": str(fm.get("title") or stem),
        "path": logical_path,
        "sections_json": json.dumps(sections, ensure_ascii=False),
        "body": body,
        "frontmatter_json": _dumps(fm),
        "created_at": str(fm.get("date") or ""),
        "updated_at": str(fm.get("generated_at") or fm.get("updated") or ""),
        "mtime": mtime,
        "has_blockers": 1 if _section_has_content(sections.get("Blockers")) else 0,
        "has_questions": 1 if _section_has_content(sections.get("Questions")) else 0,
        "reflection_status": (
            str(fm.get("status") or "")
            if kind in ("reflection", "weekly_reflection")
            else ""
        ),
        "quiet_day": 1 if fm.get("quiet_day") else 0,
    }


def parse_journal_note(vault: VaultReader, logical_path: str) -> dict | None:
    """Parse a per-note rich file (journal/user/notes/{date}/{slug}.md)."""
    read = _read_doc(vault, logical_path)
    if read is None:
        return None
    fm, body, stem, mtime = read
    norm = logical_path.replace("\\", "/").strip("/")
    parts = norm.split("/")
    # .../notes/{date}/{slug}.md — date is the parent dir, slug the stem.
    date = str(fm.get("date") or (parts[-2] if len(parts) >= 2 else "") or "")
    slug = str(fm.get("slug") or stem)
    if not (date and slug):
        return None
    return {
        "date": date,
        "slug": slug,
        "title": str(fm.get("title") or ""),
        "path": logical_path,
        "body": body,
        "timestamp": str(fm.get("timestamp") or ""),
        "body_chars": len(body),
        "has_images": 1 if "![" in body else 0,
        "frontmatter_json": _dumps(fm),
        "mtime": mtime,
    }


def parse_memory_daily(vault: VaultReader, logical_path: str) -> dict | None:
    """Parse a daily-memory file (memory/{YYYY}/{MM}/memory_{date}.md)."""
    read = _read_doc(vault, logical_path)
    if read is None:
        return None
    fm, body, stem, mtime = read
    norm = logical_path.replace("\\", "/").strip("/")
    parts = norm.split("/")
    date = str(fm.get("date") or _date_from_name(stem) or "")
    if not date:
        return None
    # Prefer the path partition (memory/{YYYY}/{MM}/…), else derive from the date.
    year = parts[1] if len(parts) >= 3 and _YEAR_RE.match(parts[1]) else date[:4]
    month = parts[2] if len(parts) >= 3 and _MONTH_RE.match(parts[2]) else date[5:7]
    return {
        "date": date,
        "year": year,
        "month": month,
        "path": logical_path,
        "content": body,
        "frontmatter_json": _dumps(fm),
        "created_at": str(fm.get("date") or ""),
        "updated_at": str(fm.get("generated_at") or fm.get("updated") or ""),
        "mtime": mtime,
    }


def parse_memory_summary(vault: VaultReader, logical_path: str, kind: str) -> dict | None:
    """Parse a summary file. ``kind`` from the classifier: ``current`` →
    summaries/{layer}.md (period slot ''), ``archive`` →
    summaries/{layer}/{stem}.md (period slot = stem). The period SLOT is
    path-derived (NOT the frontmatter ``period``) to keep current+archive of the
    same period distinct (the collision lesson)."""
    read = _read_doc(vault, logical_path)
    if read is None:
        return None
    fm, body, stem, mtime = read
    norm = logical_path.replace("\\", "/").strip("/")
    parts = norm.split("/")
    if kind == "current":
        layer = stem  # summaries/{layer}.md
        period = ""
    else:
        layer = parts[2] if len(parts) >= 3 else str(fm.get("layer") or "")
        period = stem  # archive period from the filename
    if not layer:
        return None
    return {
        "layer": layer,
        "period": period,
        "path": logical_path,
        "content": body,
        "frontmatter_json": _dumps(fm),
        "size_bytes": len(body.encode("utf-8")),
        "updated_at": str(fm.get("updated") or fm.get("generated_at") or ""),
        "mtime": mtime,
    }


def parse_memory_pending(vault: VaultReader, logical_path: str) -> dict | None:
    """Parse a current or legacy pending-memory review file."""
    read = _read_doc(vault, logical_path)
    if read is None:
        return None
    fm, body, stem, mtime = read
    date = str(fm.get("date") or _date_from_name(stem) or "")
    if not date:
        return None
    source = str(fm.get("source") or "")
    source_date = source[len("memory_"):] if source.startswith("memory_") else source
    return {
        "date": date,
        "status": str(fm.get("status") or "pending"),
        "path": logical_path,
        "content": body,
        "source": source,
        "source_date": source_date,
        "correlation_id": str(fm.get("correlation_id") or ""),
        "frontmatter_json": _dumps(fm),
        "mtime": mtime,
    }


def parse_journal_file(vault: VaultReader, logical_path: str) -> tuple[str, dict] | None:
    """Classify + parse a single journal/memory file into ``(table, row_dict)``,
    or ``None`` (off-scope / unreadable). The SINGLE choke point shared by the
    boot loader and (slice 4.2) the dual-write hook — so the mirror always agrees
    with the backfill on what a file becomes. Never raises."""
    classified = classify_journal_path(logical_path)
    if classified is None:
        return None
    table, kind = classified
    try:
        if table == "journal_entries":
            row = parse_journal_entry(vault, logical_path, kind)
        elif table == "journal_notes":
            row = parse_journal_note(vault, logical_path)
        elif table == "memory_daily":
            row = parse_memory_daily(vault, logical_path)
        elif table == "memory_summaries":
            row = parse_memory_summary(vault, logical_path, kind)
        elif table == "memory_pending":
            row = parse_memory_pending(vault, logical_path)
        else:
            return None
    except Exception:
        log.debug("parse_journal_file failed for %s (non-fatal)", logical_path, exc_info=True)
        return None
    return (table, row) if row is not None else None


# ─────────────────────────────────────────────────────────────────────────────
# Row builders + INSERT SQL (column order is the contract between the two)
# ─────────────────────────────────────────────────────────────────────────────

_COLUMNS: dict[str, tuple[str, ...]] = {
    "journal_entries": (
        "date", "kind", "author", "agent_name", "title", "path", "sections_json",
        "body", "frontmatter_json", "created_at", "updated_at", "mtime",
        "has_blockers", "has_questions", "reflection_status", "quiet_day",
    ),
    "journal_notes": (
        "date", "slug", "title", "path", "body", "timestamp", "body_chars",
        "has_images", "frontmatter_json", "mtime",
    ),
    "memory_daily": (
        "date", "year", "month", "path", "content", "frontmatter_json",
        "created_at", "updated_at", "mtime",
    ),
    "memory_summaries": (
        "layer", "period", "path", "content", "frontmatter_json", "size_bytes",
        "updated_at", "mtime",
    ),
    "memory_pending": (
        "date", "status", "path", "content", "source", "source_date",
        "correlation_id", "frontmatter_json", "mtime",
    ),
}


def insert_sql(table: str) -> str:
    """``INSERT OR REPLACE`` for one table, columns in ``_COLUMNS`` order."""
    cols = _COLUMNS[table]
    placeholders = ", ".join("?" * len(cols))
    return f"INSERT OR REPLACE INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"


def row_tuple(table: str, row: dict) -> tuple:
    """Project a parser's row dict to the positional tuple for ``insert_sql``."""
    return tuple(row.get(c) for c in _COLUMNS[table])


# ─────────────────────────────────────────────────────────────────────────────
# Loader — walk the journal + memory markdown into parsed rows-per-table
# ─────────────────────────────────────────────────────────────────────────────


def load_journal_from_vault(vault: VaultReader) -> dict[str, list[dict]]:
    """Walk ``journal/**/*.md`` + ``memory/**/*.md`` into ``{table: [row_dict]}``
    ready for ``backfill_journal_to_sqlite`` (via the shared ``parse_journal_file``).
    Classification + exclusions are owned by ``classify_journal_path``. Fail-soft:
    a file that won't parse is skipped, never raised. Requires ``vault.paths`` —
    returns empty tables when absent."""
    tables: dict[str, list[dict]] = {t: [] for t in _COLUMNS}
    paths = getattr(vault, "paths", None)
    if paths is None:
        return tables
    for prefix in ("journal", "memory"):
        try:
            root = paths.resolve(prefix)
            files = vault.list_files(prefix, "**/*.md")
        except Exception:
            log.debug("journal loader: list_files(%s) failed (non-fatal)", prefix, exc_info=True)
            continue
        for f in files:
            try:
                rel = f.relative_to(root).as_posix()
            except Exception:
                continue
            parsed = parse_journal_file(vault, f"{prefix}/{rel}")
            if parsed is None:
                continue
            table, row = parsed
            tables[table].append(row)
    return tables


# ─────────────────────────────────────────────────────────────────────────────
# SQL read helpers (slice 4.3 read-flip) — byte-faithful to the file-path reads
# ─────────────────────────────────────────────────────────────────────────────
#
# Contract (mirrors the articles.db read helpers): each returns the file
# endpoint's EXACT shape on success — a list (possibly empty) or an
# exists-bearing dict — and ``None`` ONLY on a DB error, so the caller falls back
# to the file path. An empty list / ``exists=False`` dict is a VALID authoritative
# answer, never a fallback signal. ``read_daily_memory`` (a bare ``str | None``)
# is deliberately NOT flipped here — its ``None`` conflates "absent" and "error";
# it lands in slice 4.3b with the journal reads + the system-prompt injection.


def _fm_json(raw: str | None) -> dict:
    """Parse a stored ``frontmatter_json`` column safely. Empty/invalid → {}."""
    try:
        d = json.loads(raw or "{}")
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


# The summary layers in MEMORY.md / list_summaries order (the file path iterates
# this exact tuple — load-bearing for list ordering + MEMORY.md section order).
_MEMORY_LAYERS: tuple[tuple[str, str], ...] = (  # arch:deterministic
    ("week", "This Week"),
    ("month", "This Month"),
    ("quarter", "This Quarter"),
    ("year", "This Year"),
    ("longterm", "Long-term"),
)


async def sql_read_summary(db: aiosqlite.Connection | None, layer: str) -> dict | None:
    """One current-rolling summary layer (period='') — shape-identical to
    ``MemoryEngine.read_summary``: ``{layer, content, updated, exists, size}``
    (absent → ``content=None, updated=None, exists=False, size=0``). ``None`` on
    DB error → caller falls back."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT content, frontmatter_json FROM memory_summaries "
            "WHERE layer = ? AND period = ''",
            (layer,),
        )
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_read_summary failed (non-fatal; caller falls back)", exc_info=True)
        return None
    if row is None:
        return {"layer": layer, "content": None, "updated": None, "model": "",
                "generated_at": "", "agent": "", "exists": False, "size": 0}
    content = row["content"] or ""
    fm = _fm_json(row["frontmatter_json"])
    return {
        "layer": layer,
        "content": content,
        "updated": fm.get("updated", ""),
        # Provenance stamps (mirror of MemoryEngine.read_summary) — the
        # frontmatter already carries them; dropping them here would hide
        # the model whenever the SQL mirror is live.
        "model": fm.get("model", ""),
        "generated_at": fm.get("generated_at", ""),
        "agent": fm.get("agent", ""),
        "exists": True,
        "size": len(content.encode("utf-8")) if content else 0,
    }


async def sql_list_summaries(db: aiosqlite.Connection | None) -> list[dict] | None:
    """All five summary layers (week/month/quarter/year/longterm), in the file
    path's fixed order — each item the ``sql_read_summary`` shape. ``None`` on DB
    error → caller falls back."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT layer, content, frontmatter_json FROM memory_summaries WHERE period = ''"
        )
        rows = {r["layer"]: r for r in await cur.fetchall()}
        await cur.close()
    except Exception:
        log.debug("sql_list_summaries failed (non-fatal; caller falls back)", exc_info=True)
        return None
    out: list[dict] = []
    for layer, _heading in _MEMORY_LAYERS:
        r = rows.get(layer)
        if r is None:
            out.append({"layer": layer, "content": None, "updated": None,
                        "model": "", "generated_at": "", "agent": "",
                        "exists": False, "size": 0})
        else:
            content = r["content"] or ""
            fm = _fm_json(r["frontmatter_json"])
            out.append({
                "layer": layer, "content": content,
                "updated": fm.get("updated", ""),
                "model": fm.get("model", ""),
                "generated_at": fm.get("generated_at", ""),
                "agent": fm.get("agent", ""),
                "exists": True,
                "size": len(content.encode("utf-8")) if content else 0,
            })
    return out


async def sql_list_archives(
    db: aiosqlite.Connection | None, layer: str,
) -> list[dict] | None:
    """Dated archives for a layer, newest first — shape-identical to
    ``MemoryEngine.list_archives``: ``[{period, path, date, size}]`` ordered by
    period DESC (matches the file path's ``sorted(files, reverse=True)``).
    ``None`` on DB error → caller falls back."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT period, path, content, frontmatter_json FROM memory_summaries "
            "WHERE layer = ? AND period != '' ORDER BY period DESC",
            (layer,),
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_list_archives failed (non-fatal; caller falls back)", exc_info=True)
        return None
    out: list[dict] = []
    for r in rows:
        content = r["content"] or ""
        out.append({
            "period": r["period"], "path": r["path"],
            "date": _fm_json(r["frontmatter_json"]).get("date", ""),
            "size": len(content.encode("utf-8")) if content else 0,
        })
    return out


async def sql_read_archive(
    db: aiosqlite.Connection | None, layer: str, period: str,
) -> dict | None:
    """One dated archive — shape-identical to ``MemoryEngine.read_archive``:
    ``{layer, period, content, date, model, exists}`` (absent → ``{layer, period,
    content: None, exists: False}`` with NO date/model keys). ``None`` on DB error
    → caller falls back."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT content, frontmatter_json FROM memory_summaries "
            "WHERE layer = ? AND period = ?",
            (layer, period),
        )
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_read_archive failed (non-fatal; caller falls back)", exc_info=True)
        return None
    if row is None:
        return {"layer": layer, "period": period, "content": None, "exists": False}
    fm = _fm_json(row["frontmatter_json"])
    return {
        "layer": layer, "period": period, "content": row["content"],
        "date": fm.get("date", ""), "model": fm.get("model", ""), "exists": True,
    }


async def sql_list_memory_dates(
    db: aiosqlite.Connection | None, limit: int = 30,
) -> list[str] | None:
    """Dates that have a daily-memory file, newest first (``list[str]``,
    YYYY-MM-DD) — shape-identical to ``MemoryEngine.list_memory_dates``. ``None``
    on DB error → caller falls back. The caller applies its own pagination."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT date FROM memory_daily ORDER BY date DESC LIMIT ?", (max(1, limit),)
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_list_memory_dates failed (non-fatal; caller falls back)", exc_info=True)
        return None
    return [r["date"] for r in rows if r["date"]]


async def sql_list_pending_memory(
    db: aiosqlite.Connection | None, status: str = "pending",
) -> list[dict] | None:
    """Pending/approved/rejected memory updates — shape-identical to
    ``MemoryEngine.list_pending_memory``: ``[{path, date, title}]``. ``title``
    falls back to the filename stem (the file path's ``f.stem``) when frontmatter
    has none. ``None`` on DB error → caller falls back."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT path, date, frontmatter_json FROM memory_pending "
            "WHERE status = ? ORDER BY date DESC",
            (status,),
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_list_pending_memory failed (non-fatal; caller falls back)", exc_info=True)
        return None
    out: list[dict] = []
    for r in rows:
        path = r["path"] or ""
        stem = path.rsplit("/", 1)[-1].removesuffix(".md")
        title = _fm_json(r["frontmatter_json"]).get("title") or stem
        out.append({"path": path, "date": r["date"], "title": title})
    return out


async def sql_read_daily_memory(
    db: aiosqlite.Connection | None, date: str,
) -> dict | None:
    """One daily-memory file as ``{content, exists}`` (slice 4.3b). A CLEAN
    two-state contract — unlike ``MemoryEngine.read_daily_memory``'s bare
    ``str | None`` (which conflates "absent" and "error"), this returns the dict
    on a hit/miss and ``None`` ONLY on a DB error. The route maps it to
    ``{date, content, exists}``; the file path's ``exists = content is not None``
    is preserved (absent → ``content=None, exists=False``)."""
    if db is None:
        return None
    try:
        cur = await db.execute("SELECT content FROM memory_daily WHERE date = ?", (date,))
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_read_daily_memory failed (non-fatal; caller falls back)", exc_info=True)
        return None
    if row is None:
        return {"content": None, "exists": False}
    return {"content": row["content"], "exists": True}


async def sql_list_journal_entries(
    db: aiosqlite.Connection | None, limit: int = 30,
) -> list[dict] | None:
    """Recent USER journal entries (newest first) — shape-identical to
    ``JournalService.list_entries``: ``[{date, path}]`` over the ``journal``-kind
    rows, ordered by date DESC (matches the file path's filename-reverse sort,
    since filenames are ``user-journal_{date}.md`` and dates sort lexically).
    ``None`` on DB error → caller falls back. The caller applies its pagination."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT date, path FROM journal_entries WHERE kind = 'journal' "
            "ORDER BY date DESC LIMIT ?",
            (max(1, limit),),
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_list_journal_entries failed (non-fatal; caller falls back)", exc_info=True)
        return None
    return [{"date": r["date"], "path": r["path"]} for r in rows]


# Deterministic display order for the per-date ``types`` list. The file path
# (``list_dates``) builds ``types`` in filesystem-iteration order, which is
# non-deterministic across platforms — so ``types`` is a tab-availability SET,
# not an ordered contract (the parity harness compares it as a set). The SQL path
# returns it in this fixed order for determinism.
_JOURNAL_KIND_ORDER: tuple[str, ...] = (  # arch:deterministic
    "journal", "observations", "briefing", "eod", "reflection", "weekly_reflection",
)


async def sql_list_journal_dates(
    db: aiosqlite.Connection | None, limit: int = 30,
) -> list[dict] | None:
    """Recent journal dates with file types + status flags (newest first) —
    shape-identical to ``JournalService.list_dates``: ``[{date, types, flags}]``.

    ``kind`` == the file_type label, so ``types`` is the set of kinds present on
    a date (returned in ``_JOURNAL_KIND_ORDER`` for determinism — see note).
    ``flags`` reproduces the file path EXACTLY and in the same order:
    ``pending_reflection``/``approved_reflection`` (from the daily-reflection
    row's ``reflection_status`` — NOT weekly), then ``has_blockers``, then
    ``has_questions`` (from the user-journal row's flag columns). The
    weekly-reflection ISO-week→Sunday mapping is already baked into the stored
    ``date`` (the weekly file's frontmatter date IS the Sunday). ``None`` on DB
    error → caller falls back; the caller applies its pagination."""
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT date, kind, has_blockers, has_questions, reflection_status "
            "FROM journal_entries"
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_list_journal_dates failed (non-fatal; caller falls back)", exc_info=True)
        return None
    by_date: dict[str, dict] = {}
    for r in rows:
        date = r["date"]
        if not date:
            continue
        e = by_date.setdefault(date, {"kinds": set(), "rows": {}})
        e["kinds"].add(r["kind"])
        e["rows"][r["kind"]] = r
    out: list[dict] = []
    for date in sorted(by_date, reverse=True)[: max(1, limit)]:
        e = by_date[date]
        flags: list[str] = []
        refl = e["rows"].get("reflection")
        if refl is not None:
            st = refl["reflection_status"]
            if st == "pending":
                flags.append("pending_reflection")
            elif st == "approved":
                flags.append("approved_reflection")
        jr = e["rows"].get("journal")
        if jr is not None:
            if jr["has_blockers"]:
                flags.append("has_blockers")
            if jr["has_questions"]:
                flags.append("has_questions")
        types = [k for k in _JOURNAL_KIND_ORDER if k in e["kinds"]]
        out.append({"date": date, "types": types, "flags": flags})
    return out


async def sql_count_journal_dates(db: aiosqlite.Connection | None) -> int | None:
    """True total of distinct journal dates (Rule 20).

    ``sql_list_journal_dates`` slices to ``limit``, so its length is never the
    real total — the ``/journal/dates`` route needs this to report an honest
    ``total`` instead of the sliced-page length. ``None`` on missing db / query
    error so the caller can fall back to the markdown path's own count.
    """
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT COUNT(DISTINCT date) FROM journal_entries WHERE date IS NOT NULL AND date != ''"
        )
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_count_journal_dates failed (non-fatal)", exc_info=True)
        return None
    return int(row[0] or 0) if row else 0


async def sql_count_journal_entries(db: aiosqlite.Connection | None) -> int | None:
    """True total of USER journal entries (Rule 20).

    Mirror of ``sql_count_journal_dates`` for the ``/journal/entries`` route:
    ``sql_list_journal_entries`` slices to ``limit``, so its length caps at the
    page size — the route needs this ``COUNT(*)`` over the ``kind='journal'``
    rows (same population the list query pages) to report an honest ``total``.
    ``None`` on missing db / query error so the caller falls back to the
    markdown path's own count.
    """
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT COUNT(*) FROM journal_entries WHERE kind = 'journal'"
        )
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_count_journal_entries failed (non-fatal)", exc_info=True)
        return None
    return int(row[0] or 0) if row else 0


# NOTE — MEMORY.md is deliberately NOT given a SQL helper. The real-vault parity
# harness (slice 4.3) proved it is NOT a pure derivation of the summary layers:
# ``approve_memory_updates`` APPENDS user-approved facts directly to MEMORY.md
# beyond what ``_assemble_memory_md`` writes, so a re-assembly from
# ``memory_summaries`` alone is lossy (misses the appended approvals). MEMORY.md
# is a MATERIALIZED artifact (assembly + appends) and a single O(1) file read —
# it stays on the file path (the materialized-export flavor keeps it on disk and
# faithful). The system-prompt injection (slice 4.3b) reads the same materialized
# file, not a re-derivation. Reconstructing MEMORY.md from SQL is a retire-time
# (slice 4.5) concern, not a read-flip one.


# ─────────────────────────────────────────────────────────────────────────────
# Backfill — materialize the markdown source of truth into SQLite
# ─────────────────────────────────────────────────────────────────────────────


async def backfill_journal_to_sqlite(
    db: aiosqlite.Connection,
    *,
    tables: dict[str, list[dict]] | None,
    batch_size: int = 1000,
) -> dict:
    """Materialize parsed journal/memory rows into journal.db.

    TRUNCATE-then-load across all five data tables in ONE transaction —
    idempotent, atomic (a crash mid-load leaves the prior state intact),
    converges to (SQLite == files), the correct semantic while markdown is still
    the source of truth (the slice-4.1 dual-write soak). Pure over parsed data —
    the caller (``load_journal_from_vault``) walks the files. Returns a per-table
    ``{<table>: <loaded_count>}`` report plus ``total``."""
    tables = tables or {}
    report: dict[str, int] = {t: 0 for t in _COLUMNS}
    await db.execute("BEGIN")
    try:
        for table in _COLUMNS:
            await db.execute(f"DELETE FROM {table}")
        for table in _COLUMNS:
            rows = [
                row_tuple(table, r)
                for r in tables.get(table, [])
                if isinstance(r, dict)
            ]
            sql = insert_sql(table)
            for i in range(0, len(rows), batch_size):
                await db.executemany(sql, rows[i : i + batch_size])
            report[table] = len(rows)
        await db.commit()
    except Exception:
        await db.rollback()
        log.exception("journal backfill failed; rolled back, prior state intact")
        raise
    report["total"] = sum(report[t] for t in _COLUMNS)
    return report


# ─────────────────────────────────────────────────────────────────────────────
# Export — regenerate the markdown source from journal.db (no-lock-in escape hatch
# + the retire's materialize primitive)
# ─────────────────────────────────────────────────────────────────────────────

# (table, content_column) — journal_entries/journal_notes carry the markdown in
# ``body``; the memory_* tables carry it in ``content``.
_EXPORT_TABLES: tuple[tuple[str, str], ...] = (  # arch:deterministic
    ("journal_entries", "body"),
    ("journal_notes", "body"),
    ("memory_daily", "content"),
    ("memory_summaries", "content"),
    ("memory_pending", "content"),
)


async def export_journal_to_markdown(
    db: aiosqlite.Connection | None, dest_dir: Path, *, incremental: bool = False,
) -> dict:
    """Regenerate the journal + memory markdown from journal.db (Requirement #1's
    "you own your data" escape hatch + the Phase-4 retire prerequisite — the plan
    ships the file-source RETIRE only after export round-trips).

    Writes each row of all five data tables to ``dest_dir/<logical path>`` (the
    intuitive ``journal/…`` + ``memory/…`` layout, mirroring
    ``export_articles_to_markdown``'s ``knowledge/…``) with frontmatter (from the
    lossless ``frontmatter_json`` column) + body/content, via the SAME
    ``frontmatter`` library the vault writer uses — round-trip faithful (a re-parse
    reconstructs identical body + frontmatter, after the ``default=str`` date
    normalization the backfill already applied).

    **mtime-preserving** (the 2026-06-22 reader-confirmation constraint — three
    readers key off file mtime: search re-index, graph incremental build,
    ``/recent`` sort): each file's mtime is set via ``os.utime()`` to the row's
    stored ``mtime`` (the original file mtime captured at parse), so a dump looks
    like the originals and the retire materialize doesn't spuriously churn mtimes.

    **incremental** (``incremental=True``): write a file ONLY when the
    reconstructed content differs from what's already on disk — the retire's
    materialize mode (avoid rewriting + re-stamping unchanged files). Default
    ``False`` = full dump (the escape hatch).

    NOTE: ``MEMORY.md`` is NOT exported — it is a MATERIALIZED artifact (summary
    assembly + ``approve_memory_updates`` appends), not a journal.db table (the
    slice-4.3 finding). It stays materialized separately.

    Read-only on journal.db; never raises (a bad row is skipped). Returns
    ``{exported, unchanged, skipped}``."""
    report = {"exported": 0, "unchanged": 0, "skipped": 0}
    if db is None:
        return report
    import os

    import frontmatter  # vault/writer.py uses the same lib → faithful round-trip
    for table, content_col in _EXPORT_TABLES:
        try:
            cur = await db.execute(
                f"SELECT path, {content_col} AS content, frontmatter_json, mtime FROM {table}"
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception:
            log.debug("export: read %s failed (non-fatal)", table, exc_info=True)
            continue
        for r in rows:
            rel = (r["path"] or "").strip()
            if not rel:
                report["skipped"] += 1
                continue
            try:
                data = json.loads(r["frontmatter_json"]) if r["frontmatter_json"] else {}
                if not isinstance(data, dict):
                    data = {}
                out = dest_dir / rel
                rendered = frontmatter.dumps(frontmatter.Post(r["content"] or "", **data))
                if incremental and out.is_file():
                    try:
                        if out.read_text(encoding="utf-8") == rendered:
                            report["unchanged"] += 1
                            continue
                    except Exception:
                        pass  # unreadable existing file → fall through and rewrite
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(rendered, encoding="utf-8")
                try:
                    mt = float(r["mtime"] or 0.0)
                    if mt > 0:
                        os.utime(out, (mt, mt))
                except Exception:
                    pass  # mtime preservation is best-effort, not load-bearing
                report["exported"] += 1
            except Exception:
                log.debug("export skipped one row (%s)", rel, exc_info=True)
                report["skipped"] += 1
    return report


# ─────────────────────────────────────────────────────────────────────────────
# Reconcile — detect + repair markdown↔journal.db divergence (import-sync)
# ─────────────────────────────────────────────────────────────────────────────


def _fm_eq(a: str | None, b: str | None) -> bool:
    """Compare two stored ``frontmatter_json`` strings as DICTS (order-independent
    — a manual edit that reorders keys but keeps the data is NOT a divergence).
    Falls back to string equality if either won't parse."""
    try:
        return json.loads(a or "{}") == json.loads(b or "{}")
    except Exception:
        return (a or "") == (b or "")


def scan_journal_divergences(
    file_rows: list[dict] | None, db_rows: list[dict] | None,
) -> dict:
    """Compare parsed on-disk journal/memory files to journal.db rows BY PATH.
    Pure. Generalizes the wiki ``scan_divergences`` to the five-table substrate —
    both ``file_rows`` and ``db_rows`` are flattened to ``{path, content,
    frontmatter_json}`` (content = body or content column) by the caller.

    Returns ``{in_sync, diverged, file_only, db_only}`` (the three lists are
    sorted logical paths):
      * ``file_only`` — on disk, absent from journal.db (a write-mirror miss or a
        file created out-of-band).
      * ``db_only`` — a row whose file is gone (a delete-mirror miss / manual
        delete).
      * ``diverged`` — both present but the content OR frontmatter differs (a
        manual Obsidian edit, or a stale mirror).

    Comparison is on the USER-EDITABLE surface only — the raw content + the
    lossless frontmatter (dict-compared so key order doesn't matter). Derived
    columns (flags, sections_json, the path-derived period, mtime) are NOT
    compared — re-derivation isn't a user edit.
    """
    by_file = {r["path"]: r for r in (file_rows or []) if isinstance(r, dict) and r.get("path")}
    by_db = {r["path"]: r for r in (db_rows or []) if isinstance(r, dict) and r.get("path")}
    file_paths, db_paths = set(by_file), set(by_db)
    diverged: list[str] = []
    in_sync = 0
    for path in file_paths & db_paths:
        a, r = by_file[path], by_db[path]
        if (a.get("content") or "") == (r.get("content") or "") and _fm_eq(
            a.get("frontmatter_json"), r.get("frontmatter_json")
        ):
            in_sync += 1
        else:
            diverged.append(path)
    return {
        "in_sync": in_sync,
        "diverged": sorted(diverged),
        "file_only": sorted(file_paths - db_paths),
        "db_only": sorted(db_paths - file_paths),
    }


async def reconcile_journal(
    db: aiosqlite.Connection | None, vault, *, apply: bool = False,
) -> dict:
    """Detect (and optionally repair) markdown↔journal.db divergence — the
    journal generalization of the wiki ``reconcile_articles`` (import-sync).

    Returns the ``scan_journal_divergences`` report plus ``applied``. With
    ``apply=True`` it brings journal.db into line with the on-disk markdown — the
    CURRENT source of truth pre-retire, so file-wins: ``file_only`` + ``diverged``
    paths are re-parsed and upserted into their table; ``db_only`` rows are
    dropped. (Post-retire this flips to SQL-wins + a reviewed diff for the
    USER-journal half; for now it's a maintenance/repair tool AND a soak-health
    audit — a clean dry-run proves the incremental dual-write is keeping
    journal.db == the markdown.) No-op-safe; never raises on read.
    """
    empty = {"in_sync": 0, "diverged": [], "file_only": [], "db_only": [], "applied": 0}
    if db is None:
        return empty
    parsed = load_journal_from_vault(vault)
    file_rows: list[dict] = []
    file_full: dict[str, tuple[str, dict]] = {}  # path -> (table, full parsed row)
    for table, content_col in _EXPORT_TABLES:
        for r in parsed.get(table, []):
            p = r.get("path")
            if not p:
                continue
            file_rows.append({
                "path": p, "content": r.get(content_col) or "",
                "frontmatter_json": r.get("frontmatter_json"),
            })
            file_full[p] = (table, r)
    db_rows: list[dict] = []
    db_table_of: dict[str, str] = {}  # path -> table (for db_only deletes)
    try:
        for table, content_col in _EXPORT_TABLES:
            cur = await db.execute(
                f"SELECT path, {content_col} AS content, frontmatter_json FROM {table}"
            )
            for row in await cur.fetchall():
                p = row["path"]
                db_rows.append({"path": p, "content": row["content"] or "",
                                "frontmatter_json": row["frontmatter_json"]})
                db_table_of[p] = table
            await cur.close()
    except Exception:
        log.debug("journal reconcile: db read failed (non-fatal)", exc_info=True)
        return empty
    report = scan_journal_divergences(file_rows, db_rows)
    report["applied"] = 0
    if not apply:
        return report

    to_upsert = [p for p in (report["file_only"] + report["diverged"]) if p in file_full]
    await db.execute("BEGIN")
    try:
        for p in to_upsert:
            table, row = file_full[p]
            await db.execute(insert_sql(table), row_tuple(table, row))
        for p in report["db_only"]:
            table = db_table_of.get(p)
            if table:
                await db.execute(f"DELETE FROM {table} WHERE path = ?", (p,))
        await db.commit()
        report["applied"] = len(to_upsert) + len(report["db_only"])
    except Exception:
        await db.rollback()
        log.exception("journal reconcile apply failed; rolled back")
        raise
    return report
