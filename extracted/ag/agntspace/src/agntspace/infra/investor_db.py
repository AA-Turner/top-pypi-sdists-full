"""Separate SQLite file for the Investor subsystem.

Mirrors ``infra/finance_db.py`` exactly — same PRAGMA discipline, same WAL
checkpoint behaviour, same read-replica factory. Two differences, both because
Investor is a NEW subsystem rather than a table that moved:

* **No migration function.** finance.db, audit.db and automation.db each ship a
  ``migrate_*`` helper because their tables previously lived on agntspace.db.
  Nothing has ever written an ``investor_*`` table, so there is nothing to move
  and no legacy copy to retain. If a table is ever relocated INTO this file,
  add the idempotent ``INSERT OR IGNORE`` migration here following the
  finance_db.py shape, and update ``tests/arch/test_db_table_isolation.py``.

* **Foreign keys stay OFF**, matching the audit.db / automation.db / finance.db
  convention. The ledger does explicit manual cleanup on cascading deletes.

Why a sibling file rather than more tables on agntspace.db — the same argument
that drove the finance split, one step sharper:

* Price and FX ingestion is the burstiest writer the product will have. A daily
  bar append across a few dozen instruments, or a 30-year backfill on a newly
  added symbol, is thousands of rows in one pass. On agntspace.db that would sit
  behind the KB pipeline's writer lock exactly as the ledger commit used to
  (the 2026-04-29 BAUHAUS incident).

* The write pattern is *append-mostly timeseries*, which is the opposite of
  agntspace.db's read-modify-write state. Mixing them wastes the WAL.

* Three processes touch it: the scheduler (refresh crons), the worker (backfill
  jobs via the work queue), and web (routes + agent tools). An independent
  writer lock is what keeps a backfill from stalling a portfolio page load.
"""

from __future__ import annotations

import logging
from pathlib import Path

import aiosqlite

from agntspace.infra.database import resilient_connect

log = logging.getLogger(__name__)


async def get_investor_db(investor_path: Path) -> aiosqlite.Connection:
    """Open the investor.db write connection with the finance.db PRAGMA set.

    Symmetric configuration across the split is load-bearing (lesson from
    2026-04-29 morning): a file with different busy_timeout or synchronous
    settings fails differently under contention, and the difference only shows
    up in production.
    """
    investor_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): rollback-on-failed-statement guard —
    # see ResilientConnection in infra/database.py (wedge incident). Required
    # by tests/arch/test_resilient_db_connections.py; never bare aiosqlite.connect.
    db = await resilient_connect(investor_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA busy_timeout=30000")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA wal_autocheckpoint=200")
    try:
        await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.debug("investor.db wal_checkpoint failed (non-fatal)", exc_info=True)
    await db.commit()
    return db


async def get_investor_db_read(investor_path: Path) -> aiosqlite.Connection:
    """Open a READ-ONLY connection on investor.db.

    See :func:`agntspace.infra.database.get_db_read` for the full rationale.
    The read/write split matters more here than anywhere else in the product:
    every portfolio read is a fan-out over positions × prices × FX, and it must
    not queue behind a running backfill. Discipline: writes through the write
    connection, reads through this one.
    """
    investor_path.parent.mkdir(parents=True, exist_ok=True)
    db = await resilient_connect(f"file:{investor_path}?mode=ro", uri=True)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA busy_timeout=30000")
    return db
