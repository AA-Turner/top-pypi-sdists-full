# @scry.entry
# id: internal.m001-compound-pk~7c8d9e0f
# kind: internal
# status: active
# weight: 0.55
# tags: ["scope:cost-aggregator", "cost-aggregator", "topic:wake-cost", "wake-cost", "topic:db-migration", "db-migration", "compound-pk", "m001"]
# summary: >
#   Migration m001 — wake_cost PK upgrade from ``wake_id`` alone
#   to compound ``(wake_id, track)``. Rebuilds the table (drop
#   PK constraint requires a recreate in sqlite), re-runs the
#   backfill from raw transcripts, and verifies the row count
#   rises from ~6,646 (collision-collapsed) to ~12,153 (full
#   per-track coverage). Idempotent: re-running over a DB
#   already on the compound PK skips the rebuild but still
#   re-backfills (use --skip-backfill to bypass that step).
#   Also: m001, compound-pk migration, wake_cost rebuild,
#   schema version upgrade, transcript re-backfill, ledger
#   collision recovery.
# rationale: >
#   Without this migration there is no path from a pre-fix
#   wake_cost.db to the new compound-PK schema; a future wake
#   landing on an old DB would either crash on UPSERT (conflict
#   clause mismatches the PK) or silently overwrite the wrong
#   row. The migration is the bridge.
# applies: deploying the compound-PK ledger fix, upgrading an
#   existing wake_cost.db, recovering from collision-dropped
#   substrate cost data, re-running the backfill after a
#   schema fix
# seeded_questions:
#   - "How do I migrate wake_cost to compound PK?"
#   - "m001 compound pk migration"
#   - "wake_cost rebuild after schema fix"
#   - "ledger collision recovery"
# @scry.entry.end
"""m001 — wake_cost PK upgrade ``wake_id`` → ``(wake_id, track)``.

Run::

    python -m agent.runtime.cost_aggregator.migrations.m001_compound_pk \
        --db agent/runtime/state.db

What the migration does:

  1. Inspect the live ``wake_cost`` schema. If already on the
     compound PK, skip the rebuild.
  2. Otherwise rename the existing table to ``wake_cost__pre_m001``
     (preserves a backup in-place; the runner is idempotent —
     re-runs leave one backup in place and proceed).
  3. Create the new ``wake_cost`` table with the new schema
     (driven by ``ledger.SCHEMA_DDL``).
  4. Optionally re-run the full transcript backfill from
     ``agent/runtime/wakes/`` so rows previously collapsed by
     same-second collisions land in the new table.
  5. Report row count + cost-sum deltas vs the backup table.

Why a rebuild and not ``ALTER TABLE … DROP CONSTRAINT``: sqlite
has no direct way to change a PRIMARY KEY; the canonical recipe
is rename → re-create → re-insert. Re-inserting from the backup
would re-produce the collision losses, so we instead re-run the
backfill from raw transcripts — that's what actually recovers
the dropped rows.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Optional

from agent.runtime.cost_aggregator.aggregator import backfill
from agent.runtime.cost_aggregator.ledger import SCHEMA_DDL, SqliteLedger


BACKUP_TABLE = "wake_cost__pre_m001"


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    cur = conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' AND name=?",
        (name,),
    )
    return cur.fetchone() is not None


def _detect_pk_columns(
    conn: sqlite3.Connection, table: str
) -> list[str]:
    """Return the list of column names that participate in the PK.

    Uses ``PRAGMA table_info`` — the ``pk`` column is non-zero (and
    indicates ordinal position) for PK members.
    """
    cur = conn.execute(f"PRAGMA table_info({table})")
    rows = cur.fetchall()
    # Each row: (cid, name, type, notnull, dflt_value, pk)
    pk_members = [
        (r[5], r[1]) for r in rows if r[5] > 0
    ]
    pk_members.sort(key=lambda t: t[0])
    return [name for _, name in pk_members]


def _row_count(conn: sqlite3.Connection, table: str) -> int:
    cur = conn.execute(f"SELECT COUNT(*) FROM {table}")
    return int(cur.fetchone()[0])


def _cost_sum(conn: sqlite3.Connection, table: str) -> float:
    cur = conn.execute(
        f"SELECT COALESCE(SUM(cost_usd), 0.0) FROM {table}"
    )
    return float(cur.fetchone()[0])


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="m001_compound_pk",
        description=(
            "Migrate wake_cost from wake_id PK to "
            "(wake_id, track) compound PK; re-run backfill to "
            "recover collision-dropped rows."
        ),
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("agent/runtime/state.db"),
        help="Path to the ledger sqlite DB.",
    )
    parser.add_argument(
        "--wakes-root",
        type=Path,
        default=Path("agent/runtime/wakes"),
        help="Backfill root; default agent/runtime/wakes.",
    )
    parser.add_argument(
        "--skip-backfill",
        action="store_true",
        help="Skip the re-backfill step (rebuild table only).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print intended actions but do not modify the DB.",
    )
    args = parser.parse_args(argv)

    db_path: Path = args.db
    if not db_path.exists():
        print(f"m001: {db_path} does not exist; creating fresh DB "
              f"with the target schema.", file=sys.stderr)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")

    # ----------------------------------------------------------------
    # 1. Detect current schema state.
    # ----------------------------------------------------------------
    pre_exists = _table_exists(conn, "wake_cost")
    if pre_exists:
        pk_cols = _detect_pk_columns(conn, "wake_cost")
        pre_count = _row_count(conn, "wake_cost")
        pre_cost = _cost_sum(conn, "wake_cost")
    else:
        pk_cols = []
        pre_count = 0
        pre_cost = 0.0

    print(
        f"m001: pre-state — table_exists={pre_exists} "
        f"pk_columns={pk_cols} "
        f"row_count={pre_count} "
        f"cost_sum_usd={pre_cost:.4f}",
        file=sys.stderr,
    )

    needs_rebuild = pre_exists and pk_cols != ["wake_id", "track"]

    if args.dry_run:
        print(
            f"m001: dry-run — needs_rebuild={needs_rebuild} "
            f"skip_backfill={args.skip_backfill}",
            file=sys.stderr,
        )
        conn.close()
        return 0

    # ----------------------------------------------------------------
    # 2. Rebuild table if needed.
    # ----------------------------------------------------------------
    if needs_rebuild:
        # Drop any prior backup (idempotent re-run).
        if _table_exists(conn, BACKUP_TABLE):
            print(
                f"m001: dropping prior backup {BACKUP_TABLE!r}",
                file=sys.stderr,
            )
            conn.execute(f"DROP TABLE {BACKUP_TABLE}")
        print(
            f"m001: rebuild — renaming wake_cost → {BACKUP_TABLE}",
            file=sys.stderr,
        )
        conn.execute(f"ALTER TABLE wake_cost RENAME TO {BACKUP_TABLE}")
        conn.commit()
        # Drop indexes that referenced the old table (sqlite carries
        # them with the rename); the new table re-creates them via
        # SCHEMA_DDL.
        for idx in (
            "wake_cost__deliverable_id",
            "wake_cost__track_started_at",
        ):
            try:
                conn.execute(f"DROP INDEX IF EXISTS {idx}")
            except sqlite3.OperationalError:
                pass
        conn.commit()

    # SCHEMA_DDL is idempotent (CREATE IF NOT EXISTS).
    conn.executescript(SCHEMA_DDL)
    conn.commit()

    post_pk = _detect_pk_columns(conn, "wake_cost")
    assert post_pk == ["wake_id", "track"], (
        f"m001: post-rebuild PK is {post_pk}; expected "
        f"['wake_id', 'track']"
    )
    print(
        f"m001: schema now at compound PK {post_pk}",
        file=sys.stderr,
    )

    conn.close()

    # ----------------------------------------------------------------
    # 3. Re-run backfill so collision-dropped rows land.
    # ----------------------------------------------------------------
    if args.skip_backfill:
        print(
            "m001: --skip-backfill set; not re-running backfill",
            file=sys.stderr,
        )
        return 0

    print(
        f"m001: re-running backfill against {args.wakes_root} …",
        file=sys.stderr,
    )
    ledger = SqliteLedger(db_path)
    try:
        ok = err = 0
        total_cost = 0.0
        for row in backfill(args.wakes_root, ledger=ledger):
            if row.status == "ok":
                ok += 1
                total_cost += row.cost_usd
            elif row.status == "error":
                err += 1
    finally:
        ledger.close()

    # ----------------------------------------------------------------
    # 4. Verify row-count and cost-sum delta.
    # ----------------------------------------------------------------
    conn = sqlite3.connect(str(db_path))
    post_count = _row_count(conn, "wake_cost")
    post_cost = _cost_sum(conn, "wake_cost")
    backup_count = (
        _row_count(conn, BACKUP_TABLE)
        if _table_exists(conn, BACKUP_TABLE) else 0
    )
    backup_cost = (
        _cost_sum(conn, BACKUP_TABLE)
        if _table_exists(conn, BACKUP_TABLE) else 0.0
    )
    conn.close()

    print(
        f"m001: backfill — ok={ok} error={err} "
        f"total_cost_usd={total_cost:.4f}",
        file=sys.stderr,
    )
    print(
        f"m001: post-state — row_count={post_count} "
        f"cost_sum_usd={post_cost:.4f}",
        file=sys.stderr,
    )
    if backup_count:
        delta_rows = post_count - backup_count
        delta_cost = post_cost - backup_cost
        print(
            f"m001: backup table {BACKUP_TABLE} retained — "
            f"row_count={backup_count} cost_sum_usd={backup_cost:.4f} "
            f"(Δ rows={delta_rows:+d}, Δ cost=${delta_cost:+.4f})",
            file=sys.stderr,
        )
    print(
        "m001: migration complete; "
        f"drop {BACKUP_TABLE} when confident the new ledger is sound.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
