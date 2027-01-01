#!/usr/bin/env python3
# @scry.entry
# id: code.scry-index-lag~ab7fdf4b
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:scry", "scry", "topic:indexing-lag", "indexing-lag",
#        "topic:benchmark", "benchmark", "scope:runtime", "runtime",
#        "indexing-time", "health-probe"]
# summary: >
#   scry indexing-lag benchmark (originator q1157, 2026-12-27): for each
#   marked file indexed in a window, new-file lag = scry__doc.created_at
#   minus the file's birth time, edit lag = updated_at minus mtime (only
#   when updated_at > created_at). Appends one JSON summary row per
#   window to agent/runtime/state/scry-index-lag.jsonl with p50/p90/p99/
#   max, negative and unresolvable counts and the slowest paths, by area
#   (core, track folders, linked projects) and overall. Read-only DB
#   (mode=ro). Run hourly by the scry-health-monitor wake, after the
#   health probe, as the message template of the scry-health-monitor-hourly
#   schedule says (check_scry_health.py does not call it); --backfill-from
#   makes hourly windows from a past date. Also: indexing lag, index time,
#   created_at birth time, updated_at mtime, scry-index-lag.jsonl,
#   backfill, percentile, stat %W, area breakdown.
# rationale: >
#   The canary probe times one file; this measures every marked file from
#   data scry already holds, so indexing speed is benchmarked continuously.
# applies: >
#   measuring scry indexing lag, reading scry-index-lag.jsonl, backfilling
#   lag history, changing the hourly lag step
#   in the scry-health-monitor-hourly schedule
# seeded_questions:
#   - "How is scry indexing lag measured?"
#   - "Where is the indexing-lag log?"
#   - "scry index lag created_at birth time benchmark"
#   - "how to backfill indexing lag"
# @scry.entry.end
"""scry indexing-lag benchmark: index timestamps minus file times.

For each marked file scry indexed in a time window:
  new files: lag = scry__doc.created_at - the file's birth time;
  edits:     lag = scry__doc.updated_at - the file's mtime, only when
             updated_at is after created_at.
Negative lags (the file was recreated or edited again after that index
write) are excluded and counted. Missing files and unknown birth times
are counted as unresolvable. One JSON summary row per window is appended
to agent/runtime/state/scry-index-lag.jsonl, broken down by area:
reflection core, track folders, linked projects.

The database is opened read-only (file:...?mode=ro): a read-write
connection can unlink the daemon's WAL (lesson.sqlite-wal-deleted-by-rw-
connection~16c9e9aa).

Usage:
  python3 agent/runtime/scry_index_lag.py                 # one run, continues the log
  python3 agent/runtime/scry_index_lag.py --backfill-from 2026-12-14T00:00:00Z
  python3 agent/runtime/scry_index_lag.py --dry-run
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sqlite3
import subprocess
import sys
from pathlib import Path

AREAS = ("core", "tracks", "projects")
STAT_BATCH = 400


def parse_ts(s: str) -> int | None:
    """Epoch seconds of a scry timestamp (UTC, one-second resolution)."""
    try:
        return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
    except (ValueError, AttributeError, TypeError):
        return None


def iso(epoch: int) -> str:
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def area_of(rel_path: str) -> str:
    if rel_path.startswith("agent/runtime/tracks/"):
        return "tracks"
    if rel_path.startswith("agent/projects/"):
        return "projects"
    return "core"


def percentile(values: list[int], q: float) -> int | None:
    """Nearest-rank percentile of an unsorted list; None when empty."""
    if not values:
        return None
    s = sorted(values)
    rank = max(1, math.ceil(q * len(s)))
    return s[min(rank, len(s)) - 1]


def stat_times(root: Path, rel_paths: list[str]) -> dict[str, tuple[int, int]]:
    """rel path -> (birth epoch, mtime epoch); birth 0 when unknown.

    One batched `stat` call per STAT_BATCH paths. Missing files are simply
    absent from the result (stat prints the ones it can read).
    """
    out: dict[str, tuple[int, int]] = {}
    uniq = sorted(set(rel_paths))
    for i in range(0, len(uniq), STAT_BATCH):
        batch = uniq[i:i + STAT_BATCH]
        r = subprocess.run(
            ["stat", "--printf", r"%W\t%Y\t%n\0", *batch],
            cwd=root, capture_output=True, text=True, timeout=120)
        for rec in r.stdout.split("\0"):
            if not rec.strip():
                continue
            parts = rec.split("\t", 2)
            if len(parts) != 3:
                continue
            try:
                out[parts[2]] = (int(parts[0]), int(parts[1]))
            except ValueError:
                continue
    return out


def fetch_docs(db: Path, since_epoch: int) -> list[dict]:
    """Docs created or updated at/after the span start. Read-only."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=30)
    try:
        con.execute("PRAGMA busy_timeout=30000")
        rows = con.execute(
            "SELECT current_path, created_at, updated_at FROM scry__doc "
            "WHERE created_at >= ? OR updated_at >= ?",
            (iso(since_epoch), iso(since_epoch))).fetchall()
    finally:
        con.close()
    docs = []
    for path, created, updated in rows:
        c, u = parse_ts(created), parse_ts(updated)
        if c is None or u is None:
            continue
        docs.append({"path": path, "created": c, "updated": u})
    return docs


def measure(docs: list[dict], times: dict[str, tuple[int, int]],
            start: int, end: int) -> dict:
    """One window's summary, by area and overall.

    A doc contributes a new-file sample when created_at falls in
    [start, end), and an edit sample when updated_at falls in the window
    and is after created_at. Only the doc's current updated_at is known,
    so a file edited several times in a window yields one edit sample
    (the latest), and an edit followed by a later edit reads negative.
    """
    buckets: dict[str, dict[str, list]] = {
        a: {"new": [], "edit": [], "new_negative": 0, "edit_negative": 0,
            "new_unresolvable": 0, "edit_unresolvable": 0,
            "new_slowest": [], "edit_slowest": []}
        for a in (*AREAS, "all")}

    def add(area: str, kind: str, lag: int | None, path: str | None) -> None:
        for a in (area, "all"):
            b = buckets[a]
            if lag is None:
                b[f"{kind}_unresolvable"] += 1
            elif lag < 0:
                b[f"{kind}_negative"] += 1
            else:
                b[kind].append(lag)
                b[f"{kind}_slowest"].append((lag, path or "?"))

    for d in docs:
        path = d["path"]
        area = area_of(path) if path else "core"
        t = times.get(path) if path else None
        if start <= d["created"] < end:
            if t is None or t[0] <= 0:
                add(area, "new", None, path)
            else:
                add(area, "new", d["created"] - t[0], path)
        if start <= d["updated"] < end and d["updated"] > d["created"]:
            if t is None:
                add(area, "edit", None, path)
            else:
                add(area, "edit", d["updated"] - t[1], path)

    areas = {}
    for a, b in buckets.items():
        entry = {}
        for kind in ("new", "edit"):
            vals = b[kind]
            slowest = sorted(b[f"{kind}_slowest"], reverse=True)[:3]
            entry[kind] = {
                "n": len(vals),
                "p50": percentile(vals, 0.50),
                "p90": percentile(vals, 0.90),
                "p99": percentile(vals, 0.99),
                "max": max(vals) if vals else None,
                "negative": b[f"{kind}_negative"],
                "unresolvable": b[f"{kind}_unresolvable"],
                "slowest": [{"path": p, "lag_s": lag} for lag, p in slowest],
            }
        areas[a] = entry
    return areas


def last_window_end(out: Path) -> int | None:
    """The newest window_end in the log, so a run continues where it left off."""
    if not out.exists():
        return None
    last = None
    try:
        with out.open() as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    e = parse_ts(rec.get("window_end", ""))
                    if e is not None and (last is None or e > last):
                        last = e
                except (ValueError, AttributeError):
                    continue
    except OSError:
        return None
    return last


def run(project: Path, out: Path, windows: list[tuple[int, int, str]],
        dry_run: bool = False) -> list[dict]:
    db = project / ".scry" / "data" / "project.db"
    since = min(w[0] for w in windows)
    docs = fetch_docs(db, since)
    times = stat_times(project, [d["path"] for d in docs if d["path"]])
    rows = []
    for start, end, kind in windows:
        rows.append({
            "ts": iso(int(dt.datetime.now(dt.timezone.utc).timestamp())),
            "kind": kind, "window_start": iso(start), "window_end": iso(end),
            "areas": measure(docs, times, start, end),
        })
    if not dry_run:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("a") as f:
            for rec in rows:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", default="/mnt/ext/reflection")
    ap.add_argument("--out", default=None)
    ap.add_argument("--backfill-from", default=None,
                    help="ISO UTC time; hourly windows from then to now")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    project = Path(args.project)
    out = Path(args.out) if args.out else project / "agent" / "runtime" / "state" / "scry-index-lag.jsonl"
    now = int(dt.datetime.now(dt.timezone.utc).timestamp())
    if args.backfill_from:
        start = parse_ts(args.backfill_from)
        if start is None:
            print(f"bad --backfill-from: {args.backfill_from}", file=sys.stderr)
            return 2
        start -= start % 3600
        windows = [(t, min(t + 3600, now), "backfill")
                   for t in range(start, now, 3600)]
    else:
        start = last_window_end(out)
        if start is None or start >= now:
            start = now - 3600
        windows = [(start, now, "run")]
    rows = run(project, out, windows, dry_run=args.dry_run)
    for rec in rows:
        a = rec["areas"]["all"]
        print(f"{rec['kind']} {rec['window_start']}..{rec['window_end']} "
              f"new n={a['new']['n']} p50={a['new']['p50']} p90={a['new']['p90']} "
              f"p99={a['new']['p99']} | edit n={a['edit']['n']} p50={a['edit']['p50']} "
              f"p90={a['edit']['p90']} p99={a['edit']['p99']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())