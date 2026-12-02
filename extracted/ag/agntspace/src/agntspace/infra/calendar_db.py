"""Separate SQLite file for the calendar subsystem (Calendar v2, 2026-07-27).

Calendar v1 (2026-07-21 store, 2026-07-24 view surface) put ``calendar_events``
on the shared ``agntspace.db`` — correct for a read-mostly view cache written
by exactly one background sync. Calendar v2 changes the write profile enough
to warrant its own file, for the same reason audit.db / automation.db /
finance.db were split:

* **Three processes write it.** The Google/Outlook sync cron and the reminder
  dispatcher both run in the *scheduler* process, while HTTP routes and agent
  tools write from *web*. Sibling SQLite files have INDEPENDENT writer locks,
  so a KB-pipeline compile holding the ``agntspace.db`` writer lock can no
  longer stall a reminder firing.

* **The dispatcher is latency-sensitive.** A reminder that misses its minute
  because an unrelated writer held the lock is a user-visible failure, and the
  same 30 s ``busy_timeout`` starvation that silently lost a receipt in the
  2026-04-29 BAUHAUS incident applies here verbatim.

Mirrors ``infra/finance_db.py`` exactly — same PRAGMA discipline, same WAL
checkpoint behaviour, same idempotent INSERT OR IGNORE migration keyed on the
natural primary key. After the first successful migration every subsequent
boot is a fast no-op.

Per Rule 1 ("never delete the old substrate in the same release that flips a
read") the source ``calendar_events`` table on ``agntspace.db`` is left in
place by this migration. Dropping it is a separate, later release.

Foreign-key enforcement stays OFF (matches audit.db / automation.db /
finance.db convention); ``CalendarStore`` does explicit cleanup of dependent
``reminders`` / ``event_links`` rows when an event is hard-deleted.
"""

from __future__ import annotations

import logging
from pathlib import Path

import aiosqlite

from agntspace.infra.database import resilient_connect

log = logging.getLogger(__name__)


async def get_calendar_db(calendar_path: Path) -> aiosqlite.Connection:
    """Open the calendar.db write connection with the shared PRAGMA set.

    Symmetric configuration across the DB split is load-bearing (lesson from
    2026-04-29 morning). Includes WAL auto-checkpoint at 200 pages (~800 KB)
    and a one-time TRUNCATE checkpoint at open to flush any pre-existing WAL.
    """
    calendar_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): rollback-on-failed-statement guard —
    # see ResilientConnection in infra/database.py (wedge incident).
    db = await resilient_connect(calendar_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA busy_timeout=30000")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA wal_autocheckpoint=200")
    try:
        await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.debug("calendar.db wal_checkpoint failed (non-fatal)", exc_info=True)
    await db.commit()
    return db


async def get_calendar_db_read(calendar_path: Path) -> aiosqlite.Connection:
    """Open a READ-ONLY aiosqlite connection on calendar.db.

    Every calendar read path — the ``/calendar`` page's window fetches, the
    ``list_calendar_events`` tool, the morning briefing's snapshot, and the
    reminder dispatcher's occurrence expansion — routes through this
    connection so it never queues behind a sync burst on the writer.
    """
    calendar_path.parent.mkdir(parents=True, exist_ok=True)
    db = await resilient_connect(f"file:{calendar_path}?mode=ro", uri=True)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA busy_timeout=30000")
    return db


# Only ``calendar_events`` pre-exists on agntspace.db (v1). The v2 tables
# (reminders / event_links / sync_map) are created fresh by
# ``CalendarStore.init_schema`` and have nothing to migrate.
_CALENDAR_TABLES: tuple[tuple[str, tuple[str, ...]], ...] = (  # arch:deterministic
    ("calendar_events", ("event_id",)),
)


async def _table_exists(db: aiosqlite.Connection, table_name: str) -> bool:
    """Return True iff ``table_name`` exists in ``db``."""
    try:
        cur = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        )
        row = await cur.fetchone()
        await cur.close()
        return row is not None
    except Exception:  # noqa: BLE001
        log.exception("calendar migration: failed to inspect schema for %s", table_name)
        return False


async def _table_columns(db: aiosqlite.Connection, table_name: str) -> set[str]:
    """Return the column-name set for ``table_name``."""
    try:
        cur = await db.execute(f"PRAGMA table_info({table_name})")
        info_rows = await cur.fetchall()
        await cur.close()
        return {r["name"] if hasattr(r, "keys") else r[1] for r in info_rows}
    except Exception:  # noqa: BLE001
        log.exception("calendar migration: failed to read schema for %s", table_name)
        return set()


async def _migrate_one_table(
    *,
    source_db: aiosqlite.Connection,
    target_db: aiosqlite.Connection,
    table_name: str,
    batch_size: int = 1000,
) -> dict:
    """Idempotently copy one table from source to target.

    Returns ``{copied, already_present, source_total, batches_failed}``.
    Column intersection (so a v1 source missing the v2 columns still copies),
    batched fetch+insert, INSERT OR IGNORE keyed on the natural primary key.
    Per-batch failures are counted, never raised.
    """
    result = {"copied": 0, "already_present": 0, "source_total": 0, "batches_failed": 0}

    if not await _table_exists(source_db, table_name):
        return result
    if not await _table_exists(target_db, table_name):
        log.warning(
            "calendar migration: target calendar.db has no %s table yet; "
            "initialize CalendarStore first, then re-run migration",
            table_name,
        )
        return result

    try:
        cur = await source_db.execute(f"SELECT COUNT(*) FROM {table_name}")
        count_row = await cur.fetchone()
        await cur.close()
        result["source_total"] = int(count_row[0]) if count_row else 0
    except Exception:  # noqa: BLE001
        log.exception("calendar migration: failed to count rows in %s", table_name)
        return result

    if result["source_total"] == 0:
        return result

    # Intersect source + target columns. The v1 source has none of the v2
    # columns (tz / sort_start / rrule / …) — those land at their schema
    # DEFAULT and the store's sort-key backfill fills them on first open.
    src_cols = await _table_columns(source_db, table_name)
    tgt_cols = await _table_columns(target_db, table_name)
    common_cols = sorted(src_cols & tgt_cols)
    if not common_cols:
        log.warning(
            "calendar migration: %s has no overlapping columns between source and target",
            table_name,
        )
        return result

    col_list = ", ".join(common_cols)
    placeholders = ", ".join("?" * len(common_cols))
    insert_sql = f"INSERT OR IGNORE INTO {table_name} ({col_list}) VALUES ({placeholders})"
    select_sql = f"SELECT {col_list} FROM {table_name} LIMIT ? OFFSET ?"

    offset = 0
    while offset < result["source_total"]:
        try:
            cur = await source_db.execute(select_sql, (batch_size, offset))
            batch = await cur.fetchall()
            await cur.close()
            if not batch:
                break
            payload = [tuple(row) for row in batch]
            try:
                changes_before = target_db.total_changes
            except Exception:  # noqa: BLE001
                changes_before = 0
            await target_db.executemany(insert_sql, payload)
            await target_db.commit()
            try:
                changes_after = target_db.total_changes
            except Exception:  # noqa: BLE001
                changes_after = changes_before
            inserted = max(0, changes_after - changes_before)
            result["copied"] += inserted
            result["already_present"] += max(0, len(payload) - inserted)
            offset += batch_size
        except Exception:  # noqa: BLE001
            result["batches_failed"] += 1
            log.exception(
                "calendar migration: batch at offset=%d failed for %s", offset, table_name,
            )
            offset += batch_size  # advance past the bad batch

    return result


async def migrate_calendar_to_calendar_db(
    *,
    source_db: aiosqlite.Connection,
    target_db: aiosqlite.Connection,
    batch_size: int = 1000,
) -> dict:
    """Idempotent one-time copy of calendar rows from agntspace.db to calendar.db.

    Returns an aggregate dict with the per-table breakdown plus totals::

        {
            "tables": {"calendar_events": {copied, already_present, source_total,
                                           batches_failed}},
            "copied": <sum>, "already_present": <sum>,
            "source_total": <sum>, "batches_failed": <sum>,
        }

    Conservative on edge cases:
    - Source table missing (fresh install) → zeros
    - Target schema not yet initialized → skipped with a WARNING log
    - Per-batch failure → counted, partial progress preserved
    """
    aggregate = {
        "tables": {},
        "copied": 0,
        "already_present": 0,
        "source_total": 0,
        "batches_failed": 0,
    }

    for table_name, _pk_cols in _CALENDAR_TABLES:
        per_table = await _migrate_one_table(
            source_db=source_db,
            target_db=target_db,
            table_name=table_name,
            batch_size=batch_size,
        )
        aggregate["tables"][table_name] = per_table
        aggregate["copied"] += per_table["copied"]
        aggregate["already_present"] += per_table["already_present"]
        aggregate["source_total"] += per_table["source_total"]
        aggregate["batches_failed"] += per_table["batches_failed"]

    return aggregate
