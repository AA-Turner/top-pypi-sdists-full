"""Keep a bounded, restartable terminal-results index outside the queue."""

import json
import sqlite3
import time
from contextlib import closing
from functools import lru_cache

from ..history import RETENTION_SECONDS, completed_page, extend_backfill
from .evidence import fact, run_provenance

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS cursors (
    lane TEXT PRIMARY KEY, stamp REAL, run TEXT, job TEXT
);
CREATE TABLE IF NOT EXISTS evidence (
    run TEXT, job TEXT, owner TEXT, task TEXT, version REAL, gate TEXT,
    started REAL, finished REAL, body TEXT, PRIMARY KEY(run,job)
);
CREATE INDEX IF NOT EXISTS evidence_finished ON evidence(finished);
"""


def initialize(path, now):
    with closing(sqlite3.connect(path, timeout=3)) as db, db:
        db.executescript(SCHEMA)
        extend_backfill(db, now, "UPDATE cursors SET stamp=?,run='',job='' WHERE lane='backfill'")
        db.executemany("INSERT OR IGNORE INTO cursors VALUES (?,?,'','')",
                       [(lane, now - 3600) for lane in ("tail", "backfill")])


class Collector:
    def __init__(self, dsn, root, path, stop):
        self.dsn, self.root, self.path, self.stop = dsn, root, path, stop
        self.provenance = lru_cache(maxsize=32)(self._provenance)
        self.pruned_at = 0

    def _provenance(self, run, _mtime):
        return run_provenance(self.root, run)

    def collect(self, now, *, backwards):
        lane = "backfill" if backwards else "tail"
        with closing(sqlite3.connect(self.path, timeout=3)) as db:
            cursor = db.execute("SELECT stamp,run,job FROM cursors WHERE lane=?", (lane,)).fetchone()
            page = completed_page(self.dsn, cursor, now, backwards=backwards, limit=350, results=True)
            if page is None:
                return False
            cutoff, rows = page
            batch = []
            deadline = time.monotonic() + 2
            next_cursor = (cutoff, "", "")
            for index, row in enumerate(rows):
                run, job, finished = row["run_id"], row["task_id"], row["finished_at"].timestamp()
                known = db.execute("SELECT finished FROM evidence WHERE run=? AND job=?", (run, job)).fetchone()
                if (not known or known[0] < finished) and (row["kind"] == "rollout" or row["has_rubrics"] is not False):
                    try:
                        mtime = (self.root / run / "meta.json").stat().st_mtime_ns
                    except OSError:
                        mtime = None
                    if mtime is not None:
                        extracted = fact(self.root, row, self.provenance(run, mtime))
                        if extracted:
                            batch.append((*extracted[:-1], json.dumps(extracted[-1], separators=(",", ":"))))
                if self.stop.is_set():
                    return False
                if time.monotonic() >= deadline or index == 349:
                    next_cursor = finished, run, job
                    break
            with db:
                db.executemany("""INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(run,job) DO UPDATE SET finished=excluded.finished, body=excluded.body
                    WHERE excluded.finished >= evidence.finished""", batch)
                db.execute("UPDATE cursors SET stamp=?,run=?,job=? WHERE lane=?", (*next_cursor, lane))
                if not backwards and now - self.pruned_at > 3600:
                    db.execute("DELETE FROM evidence WHERE finished < ?", (now - RETENTION_SECONDS,))
                    self.pruned_at = now
        return bool(rows)

    def sample(self):
        now = time.time()
        initialize(self.path, now)
        self.collect(now, backwards=False)
        self.collect(now, backwards=True)
        return {}
