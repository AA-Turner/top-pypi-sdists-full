"""Load a complete snapshot of vendor rollout usage into the monitor cache."""

import argparse
import csv
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .pricing import cost

SCHEMA = """
    CREATE TABLE IF NOT EXISTS supplier_rollouts (
        batch TEXT NOT NULL, task TEXT NOT NULL, trial TEXT NOT NULL,
        stamp REAL NOT NULL, model TEXT NOT NULL, input INTEGER, cached INTEGER,
        output INTEGER, cost REAL, PRIMARY KEY (batch, task, trial)
    );
    CREATE INDEX IF NOT EXISTS supplier_rollouts_stamp ON supplier_rollouts(stamp);
    CREATE TABLE IF NOT EXISTS supplier_imports (run_id TEXT PRIMARY KEY);
"""
USAGE = ("input_tokens", "cached_input_tokens", "output_tokens")
FIELDS = {"batch", "task", "trial", "finished_at", "model", *USAGE}


def read_snapshot(path):
    with path.open(newline="", encoding="utf-8") as stream:
        records = csv.DictReader(stream)
        if not FIELDS.issubset(records.fieldnames or ()):
            raise ValueError("Missing required supplier CSV columns")
        for row in records:
            try:
                batch, task, trial, model = (row[key].strip() for key in ("batch", "task", "trial", "model"))
                stamp = datetime.fromisoformat(row["finished_at"].replace("Z", "+00:00"))
                usage = {key: int(row[key]) if row[key] else None for key in USAGE}
                if not all((batch, task, trial, model)) or stamp.utcoffset() is None:
                    raise ValueError("Missing rollout identity or completion time zone")
                if any(value is not None and not 0 <= value < 2**63 for value in usage.values()):
                    raise ValueError("Invalid token count")
                if usage[USAGE[0]] is not None and usage[USAGE[1]] is not None and usage[USAGE[1]] > usage[USAGE[0]]:
                    raise ValueError("Cached input exceeds input")
                stamp = stamp.timestamp()
                yield batch, task, trial, stamp, model, *usage.values(), cost(
                    {**usage, "model": model, "finished_at": stamp},
                )
            except (AttributeError, ValueError) as exc:
                raise ValueError(f"Invalid supplier CSV row {records.line_num}: {exc}") from exc


def replace_snapshot(database, path, imported_runs=()):
    """Keep the existing snapshot intact if a new import fails validation."""
    if any(not re.fullmatch(r"run-[0-9a-f]{12}", run) for run in imported_runs):
        raise ValueError("Expected imported CosmosForge run IDs")
    if not database.is_file():
        raise ValueError("The monitor history database does not exist")
    rows = list(read_snapshot(path))
    if not rows:
        raise ValueError("Supplier snapshot is empty")
    with closing(sqlite3.connect(database, timeout=5)) as db:
        db.executescript(SCHEMA)
        with db:
            db.execute("DELETE FROM supplier_rollouts")
            db.executemany("INSERT INTO supplier_rollouts VALUES (?,?,?,?,?,?,?,?,?)", rows)
            db.execute("DELETE FROM supplier_imports")
            db.executemany("INSERT INTO supplier_imports VALUES (?)", [(run,) for run in set(imported_runs)])
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--imported-run", default=[], action="append")
    args = parser.parse_args()
    try:
        count = replace_snapshot(args.database, args.csv, args.imported_run)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Loaded {count:,} supplier rollouts")


if __name__ == "__main__":
    main()
