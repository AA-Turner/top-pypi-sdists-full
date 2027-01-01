# <!-- @scry.entry
# id: code.benchmark-reestimate~b006249d
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:estimation"
#   - "estimation"
#   - "topic:backfill"
#   - "backfill"
# summary: >
#   Two one-time repairs of deliverable records, run by hand:
#   python -m agent.runtime.benchmark.bmk8_reestimate [--dry-run].
#   (1) backfill_models writes on each deliverable the model and reflect
#   version that did its work (actual_model, actual_models,
#   actual_reflect_version, actual_reflect_versions, actual_model_source).
#   It reads the record's own wake entries, fills a wake entry's missing
#   model or version from wakes.tsv, and for a started record with no
#   wake entry uses the wake that consumed its message. What cannot be
#   recovered is written as "unknown", never guessed from the planner's
#   estimate_model stamp. (2) reestimate_active gives every active
#   deliverable with no estimate one, from finished records of the same
#   category and model, leaving the record itself out of its analogs and
#   marking the estimate estimate_source "re-estimate". Fewer than three
#   analogs leaves it blank. A finished deliverable gets cost, turns and
#   minutes but no ETA. Both steps write nothing on a second run. Also:
#   bmk8_reestimate, re-estimate active deliverables, backfill actual
#   model, model unknown, estimate_work_model, estimate_analogs, version
#   from reflect_commit, consumed-wake, Benchmarks tab estimates blank.
# rationale: >
#   Records declared before the estimator could see accepted work have
#   no estimate, and records attributed before attribution wrote the
#   model carry only the planner's model. Without this the Benchmarks
#   tab fills only for new declarations.
# applies: >
#   filling estimates on existing deliverables, backfilling the model on
#   deliverable records, re-running after a scry database restore,
#   reading estimate_source or actual_model_source on a record
# seeded_questions:
#   - "How do I re-estimate the active deliverables?"
#   - "How was actual_model backfilled on old deliverables?"
#   - "What does estimate_source re-estimate mean?"
#   - "bmk8_reestimate backfill_models reestimate_active"
# @scry.entry.end -->
"""Backfill of the model that did the work, and a one-time re-estimate.

See the marker above for what each step does. Rules both steps keep:

- Each row is read and written inside one BEGIN IMMEDIATE transaction
  (rule L9), and only the fields named here change.
- An ``estimate_*`` field is only ever written from null to a value
  (INV-BMK1-ESTIMATE-IMMUTABLE). ``estimate_model`` and
  ``estimate_reflect_version`` are never touched.
- A row is written only when something changed, so a second run writes
  nothing.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from contextlib import nullcontext
from pathlib import Path
from typing import Any, Callable

from agent.lib import wake_id as wake_ids
from agent.lib.wake_model import track_work_model
from agent.runtime.benchmark.bmk5_attribution import UNKNOWN, actual_versions
from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.bmk8_estimation import (
    MIN_ANALOGS,
    enough_analogs,
    query_analogs,
)

_BARE_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
_INSTANCE = re.compile(r"/\.instances/(\d+)/")
# BOOT consumes a message about a second after its wake starts
# (lesson.join-deliverable-to-wake-and-report~8ab87d07).
_CONSUME_WINDOW_S = 60.0
# Where the S-BMK4 columns are in a wakes.tsv row (WAKES_TSV_HEADER in
# agent/runtime/wake.py).
_VERSION_COLUMNS = {"model": 9, "reflect_commit": 10, "reflect_version_tag": 11}
MODEL_FIELDS = (
    "actual_model", "actual_models", "actual_reflect_version",
    "actual_reflect_versions", "actual_model_source",
)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _known(v: Any) -> str | None:
    return v.strip() if isinstance(v, str) and v.strip() and v.strip() != UNKNOWN else None


def _epoch(ts: Any) -> float | None:
    """A record timestamp (2026-12-17T09:37:20Z or with dashes) as epoch."""
    if not isinstance(ts, str) or len(ts) < 19:
        return None
    text = ts[:10] + "T" + ts[11:19].replace("-", ":")
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


# ------------------------------------------------------------------
# wakes.tsv
# ------------------------------------------------------------------


def git_version_of(root: Path) -> Callable[[str], str | None]:
    """A function giving the reflect version of a commit, from the
    pyproject.toml of that commit. Results are kept per commit."""
    seen: dict[str, str | None] = {}

    def lookup(commit: str) -> str | None:
        if commit not in seen:
            seen[commit] = None
            try:
                out = subprocess.run(
                    ["git", "-C", str(root), "show", f"{commit}:pyproject.toml"],
                    capture_output=True, text=True, timeout=20,
                )
                m = re.search(r'(?m)^version\s*=\s*"(\d+\.\d+\.\d+)"', out.stdout)
                if out.returncode == 0 and m:
                    seen[commit] = m.group(1)
            except Exception:  # noqa: BLE001 - no git, bad commit
                pass
        return seen[commit]

    return lookup


class WakeTable:
    """wakes.tsv by (track, wake id), with each wake's model and version.

    The version column is trusted only as a bare X.Y.Z. Before reflect
    0.10.77 it held the last git tag (``v0.9.33``), which was stale, so
    for those rows the version is read from the wake's commit.
    """

    def __init__(self, tsv: Path, version_of: Callable[[str], str | None]) -> None:
        self._version_of = version_of
        self.rows: dict[tuple[str, str], dict[str, Any]] = {}
        self._by_holder: dict[tuple[str, int], list[tuple[float, str]]] = {}
        if not tsv.exists():
            return
        with tsv.open(encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh, delimiter="\t")
            # The file's header line names the first ten columns only;
            # rows written since S-BMK4 have four more, found by place.
            col = dict(_VERSION_COLUMNS)
            col.update({name: i for i, name in enumerate(next(reader, []))})
            for row in reader:
                def cell(name: str) -> str:
                    i = col.get(name)
                    return row[i].strip() if i is not None and i < len(row) else ""
                wid, track = cell("wake_id"), cell("track")
                if not wid or not track:
                    continue
                try:
                    started = float(cell("started_at"))
                except ValueError:
                    continue
                self.rows[(track, wid)] = {
                    "model": cell("model"), "commit": cell("reflect_commit"),
                    "tag": cell("reflect_version_tag"),
                }
                self._by_holder.setdefault(
                    (track, wake_ids.instance_of(wid)), []).append((started, wid))
        for starts in self._by_holder.values():
            starts.sort()

    def model(self, track: str, wid: str) -> str | None:
        return _known((self.rows.get((track, wid)) or {}).get("model"))

    def version(self, track: str, wid: str) -> str | None:
        row = self.rows.get((track, wid))
        if not row:
            return None
        if _BARE_VERSION.match(row["tag"]):
            return row["tag"]
        commit = _known(row["commit"])
        return self._version_of(commit) if commit else None

    def consuming_wake(self, track: str, instance: int, consumed: float) -> str | None:
        """The latest wake of the holder that started up to 60 s before."""
        best = None
        for started, wid in self._by_holder.get((track, instance), []):
            if started > consumed:
                break
            if consumed - started <= _CONSUME_WINDOW_S:
                best = wid
        return best


# ------------------------------------------------------------------
# Step 1: the model that did the work
# ------------------------------------------------------------------


def model_fields(extras: dict[str, Any], table: WakeTable) -> dict[str, Any] | None:
    """New extras with the model fields set, or None when there is nothing
    to record yet: no work started, or work in progress whose wake has
    not ended.

    A wake entry keeps every field it has and only gains a ``model`` or
    ``reflect_version`` it lacks.
    """
    track = str(extras.get("owning_track") or "")
    wakes = [dict(w) for w in (extras.get("wakes") or []) if isinstance(w, dict)]
    out = dict(extras)
    if wakes:
        for w in wakes:
            wid = str(w.get("wake_id") or "")
            if _known(w.get("model")) is None and table.model(track, wid):
                w["model"] = table.model(track, wid)
            if _known(w.get("reflect_version")) is None and table.version(track, wid):
                w["reflect_version"] = table.version(track, wid)
        out["wakes"] = wakes
        out.update(actual_versions(wakes))
        out["actual_model_source"] = "wakes"
    elif extras.get("lifecycle_status") in ("accepted", "in-progress"):
        found: list[dict[str, Any]] = []
        for m in extras.get("inbox_messages") or []:
            if not isinstance(m, dict) or m.get("foreign"):
                continue
            consumed = _epoch(m.get("consumed_at"))
            inst = _INSTANCE.search(str(m.get("msg_path") or ""))
            if consumed is None:
                continue
            wid = table.consuming_wake(track, int(inst.group(1)) if inst else 0, consumed)
            if wid and all(f["wake_id"] != wid for f in found):
                found.append({"wake_id": wid, "model": table.model(track, wid),
                              "reflect_version": table.version(track, wid)})
        out.update(actual_versions(found))
        if _known(out["actual_model"]):
            out["actual_model_source"] = "consumed-wake"
        elif extras.get("lifecycle_status") == "accepted":
            out["actual_model_source"] = UNKNOWN
        else:
            # In progress with no ended wake: wakes.tsv gets a wake's row
            # when the wake ends, so the wake doing this work may still
            # be running. Attribution writes the model when it ends.
            return None
    else:
        return None
    return out


def _update_rows(
    db_path: Path, only: Callable[[dict[str, Any]], bool],
    change: Callable[[str, dict[str, Any]], dict[str, Any] | None],
    dry_run: bool,
) -> int:
    """Apply ``change`` to each deliverable ``only`` keeps; rows written."""
    records = Records.for_db(db_path)
    written = 0
    ids = [r["id"] for r in records.deliverables() if r["extras"] is not None and only(r)]
    for did in ids:
        # One lock per record, so a long run never holds other writers up.
        with nullcontext() if dry_run else records.write() as w:
            current = records.extras(did)
            new = change(did, current) if current is not None else None
            if new is None or new == current:
                continue
            if not dry_run:
                w.update(did, new, "reestimate", "reestimate")
            written += 1
    return written


def backfill_models(db_path: Path, table: WakeTable, dry_run: bool = False) -> dict[str, Any]:
    """Write the model fields on every deliverable whose work has started."""
    sources: Counter[str] = Counter()
    models: Counter[str] = Counter()
    versions: Counter[str] = Counter()

    def change(did: str, extras: dict[str, Any]) -> dict[str, Any] | None:
        new = model_fields(extras, table)
        if new is None:
            sources["in-progress-no-ended-wake"
                    if extras.get("lifecycle_status") == "in-progress"
                    and not extras.get("wakes") else "not-started"] += 1
            return None
        sources[new["actual_model_source"]
                if _known(new["actual_model"]) else UNKNOWN] += 1
        models[new["actual_model"]] += 1
        versions["known" if _known(new["actual_reflect_version"]) else UNKNOWN] += 1
        return new

    written = _update_rows(db_path, lambda r: True, change, dry_run)
    return {"written": written, "by_source": dict(sources),
            "by_model": dict(models), "version": dict(versions)}


# ------------------------------------------------------------------
# Step 2: one estimate for each active deliverable that has none
# ------------------------------------------------------------------


def reestimate_active(db_path: Path, tracks_dir: Path, dry_run: bool = False) -> dict[str, Any]:
    """Estimate every scry-active deliverable whose estimate is empty."""
    blank: Counter[str] = Counter()
    filled: Counter[str] = Counter()

    def change(did: str, extras: dict[str, Any]) -> dict[str, Any] | None:
        if extras.get("estimate_cost_usd") is not None:
            return None
        category = extras.get("category")
        track = str(extras.get("owning_track") or "")
        model = _known(extras.get("actual_model")) or track_work_model(tracks_dir / track)
        if not category:
            blank["no category"] += 1
            return None
        analog = query_analogs(category=category, model=model, kind="deliverable",
                               db_path=db_path, exclude_id=did)
        if not enough_analogs(analog):
            blank[f"{category} on {model}: {analog.matches} analog(s), "
                  f"fewer than {MIN_ANALOGS}"] += 1
            return None
        state = str(extras.get("lifecycle_status") or "declared")
        new = dict(extras)
        new.update({
            "estimate_cost_usd": analog.median_cost_usd,
            "estimate_turns": analog.median_turns,
            "estimate_wall_clock_min": analog.median_wall_clock_min,
            "estimate_work_model": model,
            "estimate_analogs": analog.matches,
            "estimate_source": "re-estimate",
            "estimate_reestimated_at": _now(),
        })
        # Finished work gets no ETA: a finish time forecast for work that
        # is already accepted would show on the tab as overdue.
        start = _epoch(extras.get("started_at")) or _epoch(extras.get("estimate_declared_at"))
        if state != "accepted" and start is not None and extras.get("estimate_eta") is None:
            begin = datetime.fromtimestamp(start, tz=timezone.utc)
            fmt = "%Y-%m-%dT%H:%M:%SZ"
            new["estimate_expected_start"] = begin.strftime(fmt)
            new["estimate_eta"] = (
                begin + timedelta(minutes=analog.median_wall_clock_min)).strftime(fmt)
        filled[state] += 1
        return new

    written = _update_rows(db_path, lambda r: r["status"] == "active", change, dry_run)
    return {"written": written, "filled_by_state": dict(filled),
            "blank": dict(sorted(blank.items())), "blank_total": sum(blank.values())}


def main(argv: list[str] | None = None) -> int:
    from agent.lib.root import resolve_project_root
    from agent.lib.scry_path import resolve_project_db

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="count, write nothing")
    ap.add_argument("--root", type=Path, default=None, help="project root")
    ap.add_argument("--db", type=Path, default=None,
                    help="scry project.db to change (default: the project's)")
    ap.add_argument("--only", choices=("models", "estimates"), default=None)
    args = ap.parse_args(argv)
    root = args.root or resolve_project_root()
    db_path = args.db or resolve_project_db(root)
    runtime = root / "agent" / "runtime"
    out: dict[str, Any] = {"db": str(db_path), "dry_run": args.dry_run}
    if args.only != "estimates":
        table = WakeTable(runtime / "wakes.tsv", git_version_of(root))
        out["models"] = backfill_models(db_path, table, args.dry_run)
    if args.only != "models":
        out["estimates"] = reestimate_active(db_path, runtime / "tracks", args.dry_run)
    json.dump(out, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
