# @scry.entry
# id: internal.m002-nullable-cost-usd~a1b2c3d4
# kind: internal
# status: active
# weight: 0.7
# tags: ["scope:cost-aggregator", "cost-aggregator", "topic:wake-cost",
#         "wake-cost", "topic:db-migration", "db-migration", "m002",
#         "nullable-cost", "pricing-fix", "recompute"]
# summary: >
#   Migration m002 — make wake_cost.cost_usd nullable and recompute
#   all rows from stored token counts. Prior to this migration every
#   row had cost_usd = 0 because pricing.py only listed 4-7 models;
#   claude-sonnet-4-6, claude-sonnet-5-5 and claude-opus-5-5 were
#   not priced. The fix: (1) recreate wake_cost with cost_usd REAL
#   (nullable), (2) recompute each row using the corrected price
#   table — known models get their real cost, unknown models
#   (<synthetic>, unknown) get NULL. Also: m002, nullable cost_usd,
#   zero-cost rows, pricing recompute, schema migration, cost NULL.
# rationale: >
#   Without this migration all 12,841 claude-sonnet-4-6 rows stay
#   at $0 even after the pricing.py fix, because UPSERT only updates
#   rows written after the fix. The recompute is cheap (uses stored
#   token counts, no transcript re-parse) and idempotent.
# applies: deploying m002, recovering from zero-cost wake_cost rows,
#   recomputing cost from token counts after pricing table update
# seeded_questions:
#   - "How do I fix zero cost_usd in wake_cost?"
#   - "Recompute wake_cost from token counts"
#   - "Make cost_usd nullable in wake_cost"
# @scry.entry.end
"""Migration m002: nullable cost_usd + full recompute from token counts.

Usage:
    python -m agent.runtime.cost_aggregator.migrations.m002_nullable_cost_usd_recompute \\
        [--db agent/runtime/state.db] [--dry-run] [--backup]

Steps:
1. Optionally back up state.db to state.db.m002.bak
2. Recreate wake_cost with cost_usd REAL (drop NOT NULL).
3. Recompute cost_usd for every row using stored token counts
   and the updated price table.
4. Rows whose model is not in the price table → NULL (not 0).
5. Print per-model summary before and after.

Idempotent: re-running over an already-migrated DB just
recomputes costs again (safe, same results).
"""

from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# New DDL (cost_usd REAL, not REAL NOT NULL).
_NEW_SCHEMA = """
CREATE TABLE wake_cost_new (
    wake_id                   TEXT NOT NULL,
    track                     TEXT NOT NULL,
    tenant_id                 TEXT NOT NULL DEFAULT 'internal',
    deliverable_id            TEXT,
    started_at                TEXT NOT NULL,
    ended_at                  TEXT NOT NULL,
    primary_model             TEXT NOT NULL,
    input_tokens              INTEGER NOT NULL,
    cache_creation_5m_tokens  INTEGER NOT NULL,
    cache_creation_1h_tokens  INTEGER NOT NULL,
    cache_read_tokens         INTEGER NOT NULL,
    output_tokens             INTEGER NOT NULL,
    assistant_turns           INTEGER NOT NULL,
    peak_context_tokens       INTEGER NOT NULL,
    cost_usd                  REAL,
    computed_at               TEXT NOT NULL,
    transcript_present        INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (wake_id, track)
);
"""

_INDEX_DDL = """
CREATE INDEX IF NOT EXISTS wake_cost__deliverable_id
    ON wake_cost (deliverable_id);

CREATE INDEX IF NOT EXISTS wake_cost__track_started_at
    ON wake_cost (track, started_at);
"""


def _compute_cost(
    model: str,
    input_tokens: int,
    cache_5m: int,
    cache_1h: int,
    cache_read: int,
    output_tokens: int,
) -> float | None:
    """Recompute cost for one row using the updated price table."""
    # Import here so the module is importable without package context
    # for the standalone --dry-run path.
    from agent.runtime.cost_aggregator.pricing import compute_cost_usd
    return compute_cost_usd(
        model=model,
        input_tokens=input_tokens,
        cache_creation_5m_tokens=cache_5m,
        cache_creation_1h_tokens=cache_1h,
        cache_read_tokens=cache_read,
        output_tokens=output_tokens,
    )


def _per_model_summary(conn: sqlite3.Connection) -> dict:
    cur = conn.execute(
        """
        SELECT primary_model,
               COUNT(*) AS rows,
               SUM(CASE WHEN cost_usd IS NULL THEN 1 ELSE 0 END) AS null_rows,
               SUM(CASE WHEN cost_usd = 0.0 THEN 1 ELSE 0 END) AS zero_rows,
               COALESCE(SUM(cost_usd), 0.0) AS total_cost
        FROM wake_cost
        GROUP BY primary_model
        ORDER BY rows DESC
        """
    )
    rows = cur.fetchall()
    return {
        r[0]: {
            "rows": r[1],
            "null_rows": r[2],
            "zero_rows": r[3],
            "total_cost": round(r[4], 4),
        }
        for r in rows
    }


def run(
    db_path: Path,
    *,
    dry_run: bool = False,
    backup: bool = True,
) -> dict:
    """Run the migration and return a summary dict.

    Returns::

        {
          "before": {model: {rows, null_rows, zero_rows, total_cost}},
          "after":  {model: {rows, null_rows, zero_rows, total_cost}},
          "recomputed": int,  # rows whose cost_usd changed
          "set_null":   int,  # rows set to NULL (unknown model)
          "dry_run":    bool,
        }
    """
    db_path = Path(db_path)

    if backup and not dry_run:
        bak = db_path.with_suffix(".db.m002.bak")
        shutil.copy2(db_path, bak)
        print(f"[m002] backed up {db_path} → {bak}", file=sys.stderr)

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")

    before = _per_model_summary(conn)

    if dry_run:
        print("[m002] --dry-run: computing new costs, no DB writes",
              file=sys.stderr)
        # Compute in memory only.
        cur = conn.execute(
            """
            SELECT primary_model,
                   input_tokens, cache_creation_5m_tokens,
                   cache_creation_1h_tokens, cache_read_tokens,
                   output_tokens
            FROM wake_cost
            """
        )
        recomputed = set_null = 0
        for row in cur.fetchall():
            cost = _compute_cost(row[0], row[1], row[2], row[3], row[4], row[5])
            if cost is None:
                set_null += 1
            else:
                recomputed += 1
        conn.close()
        return {
            "before": before,
            "after": before,  # unchanged
            "recomputed": recomputed,
            "set_null": set_null,
            "dry_run": True,
        }

    # --- Step 1: Recreate table with nullable cost_usd ---
    # SQLite can't ALTER COLUMN constraints; we rename+recreate+copy.
    conn.executescript(_NEW_SCHEMA)
    conn.execute(
        """
        INSERT INTO wake_cost_new
        SELECT wake_id, track, tenant_id, deliverable_id,
               started_at, ended_at, primary_model,
               input_tokens, cache_creation_5m_tokens,
               cache_creation_1h_tokens, cache_read_tokens,
               output_tokens, assistant_turns, peak_context_tokens,
               cost_usd,
               computed_at, transcript_present
        FROM wake_cost
        """
    )
    conn.execute("DROP TABLE wake_cost")
    conn.execute("ALTER TABLE wake_cost_new RENAME TO wake_cost")
    conn.executescript(_INDEX_DDL)
    conn.commit()

    # --- Step 2: Recompute all costs ---
    now = _now_iso()
    cur = conn.execute(
        """
        SELECT rowid, primary_model,
               input_tokens, cache_creation_5m_tokens,
               cache_creation_1h_tokens, cache_read_tokens,
               output_tokens
        FROM wake_cost
        """
    )
    rows = cur.fetchall()
    recomputed = set_null = 0
    for (rowid, model, inp, c5m, c1h, cr, out) in rows:
        cost = _compute_cost(model, inp, c5m, c1h, cr, out)
        conn.execute(
            "UPDATE wake_cost SET cost_usd = ?, computed_at = ? "
            "WHERE rowid = ?",
            (cost, now, rowid),
        )
        if cost is None:
            set_null += 1
        else:
            recomputed += 1
    conn.commit()

    after = _per_model_summary(conn)
    conn.close()

    return {
        "before": before,
        "after": after,
        "recomputed": recomputed,
        "set_null": set_null,
        "dry_run": False,
    }


def main(argv: list[str] | None = None) -> int:
    import json

    parser = argparse.ArgumentParser(
        prog="m002_nullable_cost_usd_recompute",
        description="Migrate wake_cost: nullable cost_usd + recompute.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("agent/runtime/state.db"),
        help="Path to the sqlite ledger DB.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute only; do not write to the DB.",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Skip the .m002.bak backup (use when DB is already backed up).",
    )
    args = parser.parse_args(argv)

    result = run(
        args.db,
        dry_run=args.dry_run,
        backup=not args.no_backup,
    )

    print(json.dumps(result, indent=2))

    if not args.dry_run:
        after = result["after"]
        total_cost = sum(v["total_cost"] for v in after.values())
        print(
            f"\n[m002] done: recomputed={result['recomputed']} "
            f"set_null={result['set_null']} "
            f"total_cost_usd={total_cost:.4f}",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
