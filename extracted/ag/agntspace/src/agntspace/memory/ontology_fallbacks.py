"""Durable, cross-process ontology-fallback counts (2026-07-25).

When the extractor produces a predicate the ontology doesn't define,
``ontology.validate_triple`` degrades it to ``related_to`` and bumps an
in-memory counter. That counter is the signal for "the ontology is missing
a concept" — the input Rule 21 needs to propose a new predicate.

**Why this module exists.** The counter was a plain module-level dict, and
that made every consumer of the signal blind:

* it is wiped on every restart, so a count never accumulates across the
  days it takes a pattern to emerge;
* it is PER-PROCESS, and in the multiplexed deployment the writers and the
  readers are different processes — extraction runs in the worker (KB
  ingest) and the scheduler (dream phases), while the read paths
  (``GET /api/graph/ontology/fallbacks`` and the ``update_ontology`` agent
  tool) run in the web process. Live-verified before this module existed:
  the route reported ``{"fallbacks": [], "count": 0}`` on a vault with
  19k+ indexed documents.

The table lives in ``automation.db`` for the same reason ``process_registry``
does: it is cross-process bookkeeping, and all three processes already share
that file's writer-lock domain (sibling to the work queue they coordinate on).

**Hot path is unchanged.** ``validate_triple`` stays synchronous and
in-memory — no DB write per rejected predicate. Counts are DRAINED and
flushed at extraction-batch boundaries (KB ingest, dream phases, chat
extraction), where an async context and a DB handle already exist. The
flush is delta-based (``count = count + excluded.count``) so three
processes accumulate into one true total instead of overwriting each other.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import aiosqlite

log = logging.getLogger(__name__)

_TABLE_DDL: str = """
CREATE TABLE IF NOT EXISTS ontology_fallbacks (
    predicate   TEXT PRIMARY KEY,
    count       INTEGER NOT NULL DEFAULT 0,
    first_seen  TEXT NOT NULL,
    last_seen   TEXT NOT NULL
)
""".strip()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


async def init_schema(db: aiosqlite.Connection) -> None:
    """Create the table if absent. Idempotent; safe on every boot."""
    await db.execute(_TABLE_DDL)
    await db.commit()


async def flush_fallback_counts(
    db: aiosqlite.Connection, counts: dict[str, int] | None = None,
) -> int:
    """Merge this process's accumulated fallback deltas into the durable table.

    ``counts`` defaults to draining the in-memory counter
    (``ontology.drain_fallback_counts``). Returns the number of distinct
    predicates merged.

    Delta semantics are load-bearing: each process contributes what it has
    seen SINCE ITS LAST FLUSH, and the upsert ADDS. A last-writer-wins
    ``SET count = excluded.count`` would make three processes overwrite one
    another and under-report the truth (Rule 20).

    Never raises. On a write failure the drained deltas are merged BACK into
    the in-memory counter so the signal is deferred, not lost — the next
    flush retries it.
    """
    from agntspace.memory import ontology

    if counts is None:
        # Another process may have defined a predicate this one still counts
        # as a gap. Picking the file up first drops those counts; flushing
        # them would bring a closed signal back with this process's tally.
        ontology.refresh_if_changed(force=True)
        counts = ontology.drain_fallback_counts()
    if not counts:
        return 0

    now = _now_iso()
    try:
        for predicate, delta in counts.items():
            if not predicate or delta <= 0:
                continue
            await db.execute(
                """INSERT INTO ontology_fallbacks (predicate, count, first_seen, last_seen)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(predicate) DO UPDATE SET
                       count = count + excluded.count,
                       last_seen = excluded.last_seen""",
                (predicate, int(delta), now, now),
            )
        await db.commit()
    except Exception:
        # Put the deltas back — a failed flush must not silently eat the
        # signal it exists to preserve.
        ontology.merge_fallback_counts(counts)
        log.debug("ontology fallback flush failed (deltas restored)", exc_info=True)
        return 0
    return len(counts)


async def get_fallback_report(
    db: aiosqlite.Connection, min_count: int = 1, limit: int = 100,
) -> list[dict]:
    """Durable fallback candidates, most frequent first.

    The cross-process, restart-surviving replacement for
    ``ontology.get_fallback_report``. Returns
    ``[{predicate, count, first_seen, last_seen}, ...]``.
    """
    try:
        async with db.execute(
            """SELECT predicate, count, first_seen, last_seen
                 FROM ontology_fallbacks
                WHERE count >= ?
             ORDER BY count DESC, predicate ASC
                LIMIT ?""",
            (int(min_count), int(limit)),
        ) as cur:
            rows = await cur.fetchall()
    except Exception:
        log.debug("ontology fallback report failed (non-fatal)", exc_info=True)
        return []
    return [dict(r) for r in rows]


async def merged_fallback_report(
    db: aiosqlite.Connection | None, min_count: int = 1, limit: int = 100,
) -> list[dict]:
    """The ONE fallback report every surface reads (Rule 25 shared-path).

    Durable cross-process totals PLUS this process's not-yet-flushed deltas,
    so a fallback that happened seconds ago isn't missing for up to one flush
    window. The in-memory side is READ, never drained — draining here would
    steal deltas from the flush loop that owns the durable write.

    The HTTP route and the ``update_ontology`` agent tool both call this, so
    the number the agent quotes and the number the UI shows cannot disagree.
    """
    from agntspace.memory import ontology

    merged: dict[str, dict] = {}
    if db is not None:
        for row in await get_fallback_report(db, min_count=1, limit=limit):
            merged[row["predicate"]] = dict(row)
    for row in ontology.get_fallback_report(min_count=1):
        entry = merged.setdefault(
            row["predicate"], {"predicate": row["predicate"], "count": 0},
        )
        entry["count"] = entry.get("count", 0) + row["count"]
    return sorted(
        (r for r in merged.values() if r.get("count", 0) >= min_count),
        key=lambda r: (-r.get("count", 0), r.get("predicate", "")),
    )


async def count_fallbacks(db: aiosqlite.Connection, min_count: int = 1) -> int:
    """True COUNT of distinct predicates at or above ``min_count`` — a real
    pre-limit total, never ``len(report)`` after slicing (Rule 20)."""
    try:
        async with db.execute(
            "SELECT COUNT(*) AS n FROM ontology_fallbacks WHERE count >= ?",
            (int(min_count),),
        ) as cur:
            row = await cur.fetchone()
        return int(row["n"] if row is not None else 0)
    except Exception:
        log.debug("ontology fallback count failed (non-fatal)", exc_info=True)
        return 0


async def resolve_predicates(
    db: aiosqlite.Connection, predicates: list[str],
) -> int:
    """Drop rows for predicates the ontology now DEFINES — they are no longer
    gaps. Mirrors what ``ontology.reload_ontology`` does to the in-memory
    counter, so the durable store can't keep proposing a predicate that was
    already adopted. Returns rows removed."""
    if not predicates:
        return 0
    try:
        placeholders = ",".join("?" * len(predicates))
        cur = await db.execute(
            f"DELETE FROM ontology_fallbacks WHERE predicate IN ({placeholders})",
            list(predicates),
        )
        await db.commit()
        return cur.rowcount or 0
    except Exception:
        log.debug("ontology fallback resolve failed (non-fatal)", exc_info=True)
        return 0
