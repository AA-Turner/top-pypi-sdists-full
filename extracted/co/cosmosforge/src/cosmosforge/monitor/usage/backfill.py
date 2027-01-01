"""Recover missing rollout costs from retained per-attempt reports."""

import argparse
import sqlite3
from collections import defaultdict
from pathlib import Path

from ..artifacts import _archive_index, attempt_usage, read_json, token
from .pricing import cost


def recover(db, root):
    pending = defaultdict(dict)
    for identity, run, stamp, model in db.execute(
        "SELECT id,run_id,stamp,model FROM facts WHERE kind='rollout' AND cost IS NULL"
    ):
        pending[run][identity] = stamp, model
    for run, missing in pending.items():
        folder = root / run
        if folder.parent != root or folder.is_symlink():
            continue
        archive = folder / "core/trial-records.json"
        archived = None
        for report in (folder / "reports").glob("*.json"):
            data = read_json(report, folder, 2 * 1024 * 1024)
            for trial, usage in attempt_usage(data).items():
                path = trial / "result.json"
                if not path.is_relative_to(folder / "harbor") or ".." in path.parts:
                    continue
                result = read_json(path, folder)
                if not result and archive.is_file() and archive.resolve().is_relative_to(folder):
                    if archived is None:
                        index = _archive_index(archive, archive.stat().st_mtime_ns)
                        archived = {folder / p: v for group in index.values() for p, v in group}
                    result = archived.get(path, {})
                identity = "trial:" + str(result.get("id"))
                if identity not in missing:
                    continue
                stamp, model = missing[identity]
                counts = {key: token(usage.get(key)) for key in
                          ("input_tokens", "cached_input_tokens", "output_tokens")}
                amount = cost(dict(counts, model=model, finished_at=stamp))
                if amount is not None:
                    del missing[identity]
                    yield (*counts.values(), amount, identity, run, stamp)


def backfill(db, root, *, apply=False):
    updates = list(recover(db, root))
    if apply:
        with db:
            cursor = db.executemany(
                """UPDATE facts SET input=?,cached=?,output=?,cost=?
                   WHERE id=? AND run_id=? AND stamp=? AND kind='rollout' AND cost IS NULL""",
                updates,
            )
            if cursor.rowcount != len(updates):
                raise RuntimeError("History changed during scan. Retry the backfill.")
    return len(updates), sum(row[3] for row in updates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    mode = "rw" if args.apply else "ro"
    with sqlite3.connect(f"{args.database.resolve().as_uri()}?mode={mode}", uri=True, timeout=10) as db:
        count, total = backfill(db, args.runs.resolve(), apply=args.apply)
        print("Applied" if args.apply else "Preview", count, f"CNY {total:.2f}")
