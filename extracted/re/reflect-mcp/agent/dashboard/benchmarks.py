# @scry.entry
# id: code.reflect-dashboard-benchmarks~94ea3f11
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "scope:substrate"
#   - "S-BMK7"
# summary: >
#   Benchmarks data module for the reflect dashboard (S-BMK7). Reads
#   deliverable and task records from the benchmark ledgers through
#   agent/runtime/benchmark/records.py (no SQL); provides four
#   data surfaces: active_deliverables (in-progress with ETA),
#   closed_deliverables (history with all required columns),
#   calibration_points (estimate vs actual scatter),
#   benchmarks_matrix (version comparison). Implements FR2–FR7 data
#   layer for spec.benchmark-dashboard-tab~b5cdd668. Also:
#   S-BMK7, dashboard benchmarks data, deliverable query, task query,
#   ETA countdown, calibration scatter, version comparison matrix,
#   benchmark_id, mixed_versions, wake_ids, transcript path,
#   benchmarks_data interface. Active rows carry land_queue_s,
#   land_queue_lands and land_queue_open_since (time their wakes queued
#   for the land lock, from .git/reflect-land). Also: Wait land queue.
# rationale: >
#   Keeps the reading of records separate from app.py so the data
#   source can be tested and swapped independently.
# applies: >
#   reading benchmarks data for the dashboard, debugging empty
#   Active view, understanding calibration data shape, checking
#   version comparison matrix data
# seeded_questions:
#   - "benchmarks_data() interface shape"
#   - "how are active deliverables read for the dashboard"
#   - "Where does the Benchmarks page get its records?"
#   - "calibration scatter data deliverable estimate vs actual"
#   - "benchmarks version comparison matrix data"
#   - "wake_ids task records dashboard link"
# @scry.entry.end
"""Benchmarks data module for the reflect dashboard (S-BMK7).

Interface: benchmarks_data() → dict with four keys:
  active      — list of in-progress deliverable dicts
  history     — list of closed deliverable dicts
  calibration — {deliverable: [...], task: [...]} for scatter plots
  benchmarks  — version comparison matrix data
  error       — str | None

Each deliverable dict carries all spec FR2/FR3 fields.
Each task dict carries spec FR3 task-drill-in fields plus wake_ids.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path
from typing import Any

from agent.dashboard.core.paths import PATHS
from agent.lib.scry_path import resolve_project_db as _resolve_project_db
from agent.runtime.benchmark.records import Records

# (read at, stamp, result). The stamp makes a changed record miss the
# cache, so an API reader whose ETag moved never gets old data.
_CACHE: tuple[float, str, dict] | None = None
_CACHE_TTL = 10  # seconds — short because Active view has live ETAs


def _scry_db() -> Path:
    return _resolve_project_db(PATHS.root)


def records() -> Records:
    """The deliverable and task records, folded from the ledgers of the
    project whose scry database this page's writers use."""
    return Records.for_db(_scry_db())


def _records_file() -> Path:
    from agent.runtime.benchmark.run_records import records_path
    return records_path(PATHS.root)


def _land_dir() -> Path:
    """bin/reflect-land's state folder: land.log and queue/."""
    from agent.lib.land_state import state_dir
    return state_dir(PATHS.root)


def db_stamp() -> str:
    """The records' stamp (the benchmark ledgers), whether the scry
    database is there, and the mtime and size of the benchmark run
    records file, the land log and the land queue folder (Wait counts
    time queued for the land lock).

    Cheap, and it changes whenever a record is written: the ETag of
    GET /api/v1/benchmarks and the cache key of benchmarks_data().
    """
    db = _scry_db()
    parts = [str(db), "db" if db.exists() else "-", records().stamp()]
    land = _land_dir()
    for p in (_records_file(), land / "land.log", land / "queue"):
        try:
            st = p.stat()
            parts.append(f"{st.st_mtime_ns}:{st.st_size}")
        except OSError:
            parts.append("-")
    parts.append(_live_stamp())
    return "|".join(parts)


# Tracks that owned an active deliverable at the last benchmarks_data()
# read. Only their running wakes feed the live turns and cost, so only
# they are part of the stamp.
_LIVE_TRACKS: set[str] = set()


def _live_stamp() -> str:
    """Each running wake of _LIVE_TRACKS: its id, the size and mtime of
    its transcript and its followup folder. A new turn changes the live
    figures the Active card shows, so it changes the ETag."""
    from agent.runtime.live_cost import running_wakes
    out = []
    for w in running_wakes(PATHS.runtime / "tracks", _LIVE_TRACKS):
        bits = [w["wake_id"]]
        for p in (PATHS.runtime / "wakes" / w["track"] / w["wake_id"] / "transcript.jsonl",
                  w["state_dir"] / "followup", w["state_dir"] / "followup" / ".completed"):
            try:
                st = p.stat()
                bits.append(f"{st.st_mtime_ns}:{st.st_size}")
            except OSError:
                bits.append("-")
        out.append(":".join(bits))
    return ",".join(sorted(out)) or "-"


def live_by_deliverable(delivs_by_track: dict[str, dict[str, dict]]) -> dict[str, dict]:
    """deliverable id -> {"live_turns", "live_cost_usd", "live_wakes"}.

    For each running wake of a track in ``delivs_by_track`` (track ->
    {deliverable id: extras}, deliverables with a linked message), the
    turns and cost so far come from its transcript, and its share of
    each deliverable is worked out as the ledger does when the wake ends
    (bmk5_attribution.compute_shares): the followups open in its folder
    now and those it closed since it started. A followup the wake has
    since moved to blocked-on-trigger/ is not seen, so the live share
    can be larger than the one the ledger later records. The ledger adds
    a wake's figures to actual_turns and actual_cost_usd when it ends,
    and the wake is then no longer running, so nothing is counted twice.
    live_cost_usd is None when a model's price is not known.
    """
    from agent.runtime.benchmark.bmk5_attribution import (
        completed_inside, compute_shares, iso, snapshot_open,
    )
    from agent.runtime.live_cost import running_wakes, transcript_usage
    out: dict[str, dict] = {}
    now_iso = iso(time.time())
    for w in running_wakes(PATHS.runtime / "tracks", set(delivs_by_track)):
        tpath = PATHS.runtime / "wakes" / w["track"] / w["wake_id"] / "transcript.jsonl"
        if not tpath.is_file():
            continue
        fdir = w["state_dir"] / "followup"
        started_iso = iso(w["started_at"].timestamp())
        held = dict(snapshot_open(fdir))
        for name, h in completed_inside(fdir, started_iso, now_iso).items():
            held.setdefault(name, h)
        shares = compute_shares(sorted(held.values(), key=lambda h: h.name),
                                delivs_by_track[w["track"]])
        if not shares.deliverables:
            continue
        turns, cost = transcript_usage(tpath)
        for did, share in shares.deliverables.items():
            e = out.setdefault(did, {"live_turns": 0.0, "live_cost_usd": 0.0, "live_wakes": 0})
            e["live_turns"] = round(e["live_turns"] + turns * share, 2)
            e["live_cost_usd"] = (None if cost is None or e["live_cost_usd"] is None
                                  else round(e["live_cost_usd"] + cost * share, 6))
            e["live_wakes"] += 1
    return out


def _ex(extras: dict | str | None) -> dict:
    """A record's extras as an object; {} when it has none."""
    if isinstance(extras, str):
        try:
            extras = json.loads(extras)
        except ValueError:
            return {}
    return extras if isinstance(extras, dict) else {}


def _xe(extras: dict | str | None, key: str, default: Any = None) -> Any:
    """One field of a record's extras."""
    return _ex(extras).get(key, default)


def _iso_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


# A message time before this is not a real time: the ledger once stored
# 1970-01-01 as msg_at for messages routed through instance 0.
_RECEIVED_FLOOR = "2020-01-01"


def _received_at(messages: Any) -> str | None:
    """When the first message asking for the work reached the inbox.

    The earliest msg_at of the deliverable's linked inbox messages,
    corrections left out; None when no message has a plausible time.
    """
    times = []
    for m in messages if isinstance(messages, list) else []:
        if not isinstance(m, dict) or m.get("is_correction"):
            continue
        at = _utc(m.get("msg_at"))
        if at and at[:10] >= _RECEIVED_FLOOR:
            times.append(at)
    return min(times) if times else None


def _utc(v: Any) -> str | None:
    """A ledger time as "YYYY-MM-DDTHH:MM:SSZ" (file-stem times with dashes too)."""
    if not isinstance(v, str) or not v.strip():
        return None
    t = v.strip()
    if len(t) >= 19 and t[10] == "T" and t[13] == "-" and t[16] == "-":
        t = t[:13] + ":" + t[14:16] + ":" + t[17:]
    try:
        d = dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# The ledger's lifecycle states that put a deliverable on Active. Any
# other lifecycle_status (accepted today) is finished work: History.
_OPEN_LIFECYCLE = frozenset({"declared", "in-progress"})
# The History list holds the newest finished deliverables only.
# Calibration and the matrix still read every finished one.
_HISTORY_LIMIT = 500


def _view_for(status: str, lifecycle: Any) -> str | None:
    """Which view a deliverable belongs on: "active", "history" or None.

    extras.lifecycle_status decides when the record has one. The marker
    status only says whether the document is current, so a finished
    deliverable stays status "active" (marker-lifecycle include). A
    record with no lifecycle_status falls back to the marker status:
    "active" is Active and "closed" is History."""
    if lifecycle:
        return "active" if lifecycle in _OPEN_LIFECYCLE else "history"
    if status == "active":
        return "active"
    if status == "closed":
        return "history"
    return None


# ---- time queued for the land lock, per wake ----------------------------
# bin/reflect-land writes an `acquired` line to land.log when a waiter
# gets the lock (tab-separated: time, event, slug, wake id, pid, then
# "... queued=<UTC> waited=<n>s"), and keeps a ticket file in queue/
# (key=value lines: pid, pid_start, slug, wake_id, queued_at) while a
# waiter has not got it yet.
_WAITED = re.compile(r"\bwaited=(\d+)s\b")
_WAKE_ID = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ)_(.+)_n\d+$")
# A wake's id carries its start time; the ledger's started_at comes from
# the followup that wake's boot wrote, a second or two later.
_PICKUP_SKEW_S = 5


def land_queue_by_wake() -> dict[str, dict]:
    """wake id -> {"waited_s", "lands", "open_since"}.

    waited_s sums the waited= of every `acquired` line of that wake;
    lands counts them. open_since is the queued_at of the oldest ticket
    that wake holds now, whose process still runs (None when it holds
    none). A line or ticket with no wake id ("-") is left out."""
    from agent.runtime.worktree_sweep import _process_is, _read_record
    land = _land_dir()
    out: dict[str, dict] = {}

    def entry(wid: str) -> dict:
        return out.setdefault(wid, {"waited_s": 0, "lands": 0, "open_since": None})

    try:
        lines = (land / "land.log").read_text(errors="replace").splitlines()
    except OSError:
        lines = []
    for line in lines:
        f = line.split("\t")
        if len(f) < 6 or f[1] != "acquired" or f[3] in ("", "-"):
            continue
        m = _WAITED.search(f[5])
        if not m:
            continue
        e = entry(f[3])
        e["waited_s"] += int(m.group(1))
        e["lands"] += 1
    queue = land / "queue"
    for ticket in (sorted(queue.iterdir()) if queue.is_dir() else []):
        if not ticket.is_file() or ticket.name.endswith(".tmp"):
            continue
        rec = _read_record(ticket)
        wid, at = rec.get("wake_id", ""), _utc(rec.get("queued_at"))
        if not wid or not at or not _process_is(rec.get("pid", ""), rec.get("pid_start", "")):
            continue
        e = entry(wid)
        if e["open_since"] is None or at < e["open_since"]:
            e["open_since"] = at
    return out


def _wake_start(wid: str) -> tuple[dt.datetime, str] | None:
    """(start time, track) from a wake id such as
    2026-12-19T05-11-27Z_reflect-worker_n009."""
    m = _WAKE_ID.match(wid)
    if not m:
        return None
    t = _utc(m.group(1))
    return (dt.datetime.fromisoformat(t.replace("Z", "+00:00")), m.group(2)) if t else None


def _land_queue(ex_d: dict, lands: dict[str, dict]) -> dict:
    """The deliverable's time queued for the land lock.

    Its wakes are the ledger's wakes[] (ended wakes) and the wake that
    picked it up: the owning track's wake that started up to
    _PICKUP_SKEW_S before started_at. That second rule finds the running
    wake, which the ledger adds only when it ends. The whole wait of
    each wake counts: a deliverable waits while its wake waits, even
    when the wake lands other work in the same hold."""
    wids = {w.get("wake_id") for w in ex_d.get("wakes") or [] if isinstance(w, dict)}
    started, track = _utc(ex_d.get("started_at")), ex_d.get("owning_track") or ""
    if started and track:
        s = dt.datetime.fromisoformat(started.replace("Z", "+00:00"))
        for wid in lands:
            ws = _wake_start(wid)
            if ws and ws[1] == track and 0 <= (s - ws[0]).total_seconds() <= _PICKUP_SKEW_S:
                wids.add(wid)
    mine = [lands[w] for w in wids if w in lands]
    opens = [e["open_since"] for e in mine if e["open_since"]]
    return {
        "land_queue_s": sum(e["waited_s"] for e in mine) if mine else None,
        "land_queue_lands": sum(e["lands"] for e in mine),
        "land_queue_open_since": min(opens) if opens else None,
    }


_NO_LIVE = {"live_turns": None, "live_cost_usd": None, "live_wakes": 0}


def _deliverable_row(row: dict, lands: dict[str, dict] | None = None,
                     live: dict[str, dict] | None = None) -> dict:
    """Convert a deliverable record into a dashboard dict.

    With ``lands`` (land_queue_by_wake()), the row also carries its
    time queued for the land lock."""
    ex_d = _ex(row["extras"])

    lq = _land_queue(ex_d, lands) if lands is not None else {
        "land_queue_s": None, "land_queue_lands": 0, "land_queue_open_since": None}
    return {
        **lq,
        **((live or {}).get(row["id"]) or _NO_LIVE),
        "id": row["id"],
        "summary": row["summary"] or "",
        "status": row["status"] or "",
        "lifecycle_status": ex_d.get("lifecycle_status") or "",
        "category": ex_d.get("category") or "",
        "owning_track": ex_d.get("owning_track") or "",
        "estimate_cost_usd": ex_d.get("estimate_cost_usd"),
        "estimate_turns": ex_d.get("estimate_turns"),
        "estimate_wall_clock_min": ex_d.get("estimate_wall_clock_min"),
        "estimate_declared_at": ex_d.get("estimate_declared_at"),
        "estimate_expected_start": ex_d.get("estimate_expected_start"),
        "estimate_eta": ex_d.get("estimate_eta"),
        "actual_cost_usd": ex_d.get("actual_cost_usd"),
        "actual_turns": ex_d.get("actual_turns"),
        "verified_done": ex_d.get("verified_done"),
        "reopen_count": ex_d.get("reopen_count", 0) or 0,
        "rework_count": ex_d.get("rework_count", 0) or 0,
        "closed_at": ex_d.get("closed_at"),
        "mixed_versions": ex_d.get("mixed_versions", False),
        "benchmark_id": ex_d.get("benchmark_id"),
        "benchmark_run_id": ex_d.get("benchmark_run_id"),
        # The model and version that did the work (attribution writes
        # actual_model, "unknown" included), then the model the estimate
        # was looked up for. estimate_model is the planner's own model
        # and comes last: it says nothing about who did the work.
        "model": (
            ex_d.get("actual_model")
            or ex_d.get("model")
            or ex_d.get("estimate_work_model")
            or ex_d.get("estimate_model")
            or ""
        ),
        "reflect_version": (
            ex_d.get("actual_reflect_version")
            or ex_d.get("reflect_version_tag")
            or ex_d.get("estimate_reflect_version")
            or ""
        ),
        "planning_cost_usd": ex_d.get("planning_cost_usd"),
        "received_at": _received_at(ex_d.get("inbox_messages")),
        "started_at": ex_d.get("started_at"),
        "actual_wall_clock_min": ex_d.get("actual_wall_clock_min"),
        "actual_wakes": ex_d.get("actual_wakes") or len(ex_d.get("wakes") or []),
    }


def _linked_by_track(del_rows: list) -> dict[str, dict[str, dict]]:
    """track -> {deliverable id: extras} for deliverables with a linked
    message: the set bmk5_attribution.load_track_deliverables reads."""
    from agent.runtime.benchmark.bmk5_attribution import linked_stems
    out: dict[str, dict[str, dict]] = {}
    for r in del_rows:
        ex = _ex(r["extras"])
        t = ex.get("owning_track") or ""
        if t and linked_stems(ex):
            out.setdefault(t, {})[r["id"]] = ex
    return out


def _task_row(row: dict) -> dict:
    """Convert a task record into a dashboard dict."""
    ex_d = _ex(row["extras"])

    return {
        "id": row["id"],
        "summary": row["summary"] or "",
        "status": row["status"] or "",
        "deliverable_id": ex_d.get("deliverable_id") or "",
        "category": ex_d.get("category") or "",
        "track": ex_d.get("track") or ex_d.get("owning_track") or "",
        "estimate_cost_usd": ex_d.get("estimate_cost_usd"),
        "estimate_turns": ex_d.get("estimate_turns"),
        "estimate_eta": ex_d.get("estimate_eta"),
        "actual_cost_usd": ex_d.get("actual_cost_usd"),
        "actual_turns": ex_d.get("actual_turns"),
        "verified_done": ex_d.get("verified_done"),
        "closed_at": ex_d.get("closed_at"),
        "wake_ids": ex_d.get("wake_ids") or [],
    }


def run_records_data() -> list[dict]:
    """The benchmark run records (agent/runtime/benchmark-runs/
    run-records.jsonl), newest first. An unreadable file gives []."""
    from agent.runtime.benchmark.run_records import read_records
    try:
        return read_records(PATHS.root)
    except OSError:
        return []


def _matrix_from_runs(runs: list[dict]) -> list[dict]:
    """Run records as benchmark matrix rows: one per (item, version, model)
    run, shaped like the deliverable rows the matrix already takes."""
    out = []
    for r in runs:
        out.append({
            "benchmark_id": str(r.get("item_spec_id") or r.get("item")),
            "summary": str(r.get("item")),
            "reflect_version": str(r.get("reflect_version") or ""),
            "model": str(r.get("model") or ""),
            "actual_cost_usd": r.get("cost_usd"),
            "actual_turns": r.get("turns"),
            "verified_done": bool(r.get("passed")),
            "reopen_count": 0,
        })
    return out


def _is_advanced(r: dict) -> bool:
    return r.get("suite") == "advanced"


def _newest(recs: list[dict]) -> str:
    return max(f"{r.get('recorded_at') or r.get('date') or ''}|{r.get('run_id') or ''}" for r in recs)


def _advanced_cell(recs: list[dict]) -> dict:
    """One matrix cell for an advanced item (design 6.3): the median score
    and median cost of the newest (spec_hash, grader_version, web_policy)
    group. Groups are never merged; older_spec says others exist. A record
    with no grader_version (stage 2 never ran) joins the newest group of
    its spec hash and web policy. Records with an error, no score, or a
    grader_drift or uncalibrated flag count in n but not in the score."""
    import statistics
    from agent.runtime.benchmark.run_records import comparable
    groups: dict[tuple, list[dict]] = {}
    loose: list[dict] = []
    for r in recs:
        if r.get("grader_version"):
            groups.setdefault((r.get("spec_hash") or "", r["grader_version"],
                               r.get("web_policy") or "open"), []).append(r)
        else:
            loose.append(r)
    for r in loose:
        same = [k for k in groups if k[0] == (r.get("spec_hash") or "")
                and k[2] == (r.get("web_policy") or "open")]
        key = max(same, key=lambda k: _newest(groups[k])) if same else (
            r.get("spec_hash") or "", "", r.get("web_policy") or "open")
        groups.setdefault(key, []).append(r)
    key = max(groups, key=lambda k: _newest(groups[k]))
    cur = groups[key]
    scores = [float(r["score"]) for r in cur if comparable(r)]
    costs = [float(r["cost_usd"]) for r in cur if r.get("cost_usd") is not None]
    turns = [float(r["turns"]) for r in cur if r.get("turns") is not None]
    return {
        "n": len(cur),
        "median_score": statistics.median(scores) if scores else None,
        "median_cost": statistics.median(costs) if costs else None,
        "median_turns": statistics.median(turns) if turns else None,
        "success_rate": sum(bool(r.get("passed")) for r in cur) / len(cur),
        "older_spec": len(groups) > 1,
        "spec_hash": key[0] or None, "grader_version": key[1] or None, "web_policy": key[2],
        "excluded": len(cur) - len(scores),
    }


def _advanced_rows(runs: list[dict], columns: list[dict]) -> list[dict]:
    """Matrix rows for advanced items, one per item, group "advanced"."""
    by_item: dict[str, list[dict]] = {}
    for r in runs:
        by_item.setdefault(str(r.get("item")), []).append(r)
    rows = []
    for item, recs in sorted(by_item.items()):
        cells = {}
        for col in columns:
            mine = [r for r in recs if str(r.get("reflect_version") or "") == col["reflect_version"]
                    and str(r.get("model") or "") == col["model"]]
            cells[col["label"]] = _advanced_cell(mine) if mine else {"n": 0}
        spec_id = next((r.get("item_spec_id") for r in recs if r.get("item_spec_id")), None)
        rows.append({"benchmark_id": str(spec_id or item), "summary": item,
                     "group": "advanced", "cells": cells})
    return rows


def benchmarks_data(*, force: bool = False) -> dict:
    """Return benchmarks data for all four dashboard views.

    Cached for _CACHE_TTL seconds (default 10s — short because Active
    view shows live ETA countdown).  Pass force=True to bypass cache.
    """
    global _CACHE
    now = time.time()
    stamp = db_stamp()
    if not force and _CACHE and _CACHE[1] == stamp and now - _CACHE[0] < _CACHE_TTL:
        return _CACHE[2]

    db_path = _scry_db()
    if not db_path.exists():
        result: dict = {
            "active": [],
            "history": [],
            "calibration": {"deliverable": [], "task": []},
            "benchmarks": {"rows": [], "columns": []},
            "runs": run_records_data(),
            "error": "scry project.db not found",
            "generated_at": _iso_now(),
        }
        _CACHE = (now, stamp, result)
        return result

    try:
        held = records()

        # --- Deliverables ---
        # Every deliverable is read, so an old open one still shows on
        # Active; the History list keeps the newest _HISTORY_LIMIT.
        del_rows = held.deliverables()[::-1]  # newest first

        active: list[dict] = []
        history: list[dict] = []
        cal_del: list[dict] = []
        bmk_rows: list[dict] = []

        # Time queued for the land lock, and the turns and cost of
        # running wakes, are read for Active cards only.
        lands = land_queue_by_wake()
        global _LIVE_TRACKS
        delivs_by_track = _linked_by_track(del_rows)
        active_tracks = {
            t for r in del_rows
            if _view_for(r["status"] or "", _xe(r["extras"], "lifecycle_status")) == "active"
            for t in [_xe(r["extras"], "owning_track") or ""] if t
        }
        _LIVE_TRACKS = active_tracks
        try:
            live = live_by_deliverable({t: delivs_by_track.get(t, {}) for t in active_tracks})
        except Exception:  # noqa: BLE001 - live figures never break the page
            live = {}
        for row in del_rows:
            d = _deliverable_row(row)
            view = _view_for(d["status"], d["lifecycle_status"])
            if view == "active":
                active.append(_deliverable_row(row, lands, live))
            elif view == "history":
                if len(history) < _HISTORY_LIMIT:
                    history.append(d)
                # Calibration: need both estimate and actual
                if (
                    d["estimate_cost_usd"] is not None
                    and d["actual_cost_usd"] is not None
                    and d["estimate_cost_usd"] > 0
                    and d["actual_cost_usd"] > 0
                ):
                    cal_del.append({
                        "id": d["id"],
                        "summary": d["summary"],
                        "estimate": d["estimate_cost_usd"],
                        "actual": d["actual_cost_usd"],
                        "closed_at": d["closed_at"] or "",
                        "category": d["category"],
                        "model": d["model"],
                    })
                # Benchmarks matrix: benchmark_id IS NOT NULL AND mixed=false
                if d["benchmark_id"] and not d["mixed_versions"]:
                    bmk_rows.append(d)

        # --- Tasks ---
        task_rows = held.tasks()[::-1][:2000]

        tasks_by_del: dict[str, list[dict]] = {}
        cal_task: list[dict] = []
        for row in task_rows:
            t = _task_row(row)
            did = t["deliverable_id"]
            if did:
                tasks_by_del.setdefault(did, []).append(t)
            if (
                t["estimate_cost_usd"] is not None
                and t["actual_cost_usd"] is not None
                and t["estimate_cost_usd"] > 0
                and t["actual_cost_usd"] > 0
            ):
                cal_task.append({
                    "id": t["id"],
                    "summary": t["summary"],
                    "estimate": t["estimate_cost_usd"],
                    "actual": t["actual_cost_usd"],
                    "closed_at": t.get("closed_at") or "",
                    "category": t["category"],
                })

        # Annotate wake_ids with transcript_available flag
        for t_list in tasks_by_del.values():
            for t in t_list:
                track = t["track"]
                annotated = []
                for w in t["wake_ids"]:
                    wid = w if isinstance(w, str) else w.get("wake_id", "")
                    entry: dict = {"wake_id": wid,
                                   "transcript_available": transcript_exists(PATHS.root, track, wid)}
                    if isinstance(w, dict) and "turn_range" in w:
                        entry["turn_range"] = w["turn_range"]
                    annotated.append(entry)
                t["wake_ids"] = annotated

        # Attach tasks to active/history deliverables
        for d in active + history:
            d["tasks"] = tasks_by_del.get(d["id"], [])

        # --- Benchmarks matrix ---
        # Run records count as benchmark rows alongside stamped deliverables.
        runs = run_records_data()
        adv_runs = [r for r in runs if _is_advanced(r)]
        bmk_rows.extend(_matrix_from_runs([r for r in runs if not _is_advanced(r)]))
        # Columns = distinct (reflect_version, model) pairs
        columns: list[dict] = []
        seen_cols: set[tuple] = set()
        col_src = bmk_rows + [{"reflect_version": str(r.get("reflect_version") or ""),
                               "model": str(r.get("model") or "")} for r in adv_runs]
        for d in col_src:
            key = (d["reflect_version"], d["model"])
            if key not in seen_cols:
                seen_cols.add(key)
                columns.append({
                    "reflect_version": d["reflect_version"],
                    "model": d["model"],
                    "label": f"{d['reflect_version']} / {d['model']}" if d["reflect_version"] else d["model"],
                })

        # Build matrix: rows = benchmark deliverables, cells = per-column stats
        # Group benchmark runs by (benchmark_id, reflect_version, model)
        from collections import defaultdict
        import statistics

        # Map benchmark_id -> benchmark name from first occurrence
        bmk_id_summary: dict[str, str] = {}
        # Collect per (benchmark_id, rv, model) → list of costs/turns/success
        Cell = dict  # {costs: [], turns: [], successes: []}
        matrix: dict[tuple, Cell] = defaultdict(
            lambda: {"costs": [], "turns": [], "successes": []}
        )
        for d in bmk_rows:
            bid = d["benchmark_id"]
            if not bid:
                continue
            if bid not in bmk_id_summary:
                bmk_id_summary[bid] = d["summary"]
            key = (bid, d["reflect_version"], d["model"])
            if d["actual_cost_usd"] is not None:
                matrix[key]["costs"].append(d["actual_cost_usd"])
            if d["actual_turns"] is not None:
                matrix[key]["turns"].append(d["actual_turns"])
            first_attempt = bool(
                d.get("verified_done")
                and (d.get("reopen_count") or 0) == 0
            )
            matrix[key]["successes"].append(first_attempt)

        bm_rows_out: list[dict] = []
        for bid, bsummary in sorted(bmk_id_summary.items()):
            cells: dict[str, dict] = {}
            for col in columns:
                rv = col["reflect_version"]
                mdl = col["model"]
                col_key = (bid, rv, mdl)
                col_lbl = col["label"]
                cell_data = matrix.get(col_key, {"costs": [], "turns": [], "successes": []})
                n = len(cell_data["costs"])
                cells[col_lbl] = {
                    "n": n,
                    "median_cost": (
                        statistics.median(cell_data["costs"]) if cell_data["costs"] else None
                    ),
                    "median_turns": (
                        statistics.median(cell_data["turns"]) if cell_data["turns"] else None
                    ),
                    "success_rate": (
                        sum(cell_data["successes"]) / len(cell_data["successes"])
                        if cell_data["successes"]
                        else None
                    ),
                }
            bm_rows_out.append({
                "benchmark_id": bid,
                "summary": bsummary,
                "group": "standard",
                "cells": cells,
            })
        # Advanced items sit in their own group, after the S-BMK rows (6.3).
        bm_rows_out.extend(_advanced_rows(adv_runs, columns))

        result = {
            "active": active,
            "history": history,
            "calibration": {"deliverable": cal_del, "task": cal_task},
            "benchmarks": {"rows": bm_rows_out, "columns": columns},
            "runs": runs,
            "error": None,
            "generated_at": _iso_now(),
        }

    except Exception as exc:
        result = {
            "active": [],
            "history": [],
            "calibration": {"deliverable": [], "task": []},
            "benchmarks": {"rows": [], "columns": []},
            "runs": [],
            "error": str(exc),
            "generated_at": _iso_now(),
        }

    _CACHE = (now, stamp, result)
    return result


def invalidate_cache() -> None:
    """Force a re-read on the next benchmarks_data() call. For testing."""
    global _CACHE
    _CACHE = None


def transcript_path(root: Path, track: str, wake_id: str) -> str:
    """Return the relative transcript path for a wake (may not exist)."""
    return f"agent/runtime/wakes/{track}/{wake_id}/transcript.jsonl"


def transcript_exists(root: Path, track: str, wake_id: str) -> bool:
    """True if the transcript file exists on disk."""
    p = root / transcript_path(root, track, wake_id)
    return p.is_file()
