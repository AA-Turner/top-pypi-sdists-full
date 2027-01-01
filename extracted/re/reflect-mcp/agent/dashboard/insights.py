"""Data module for the /insights dashboard page.

Queries proc_samples / proc_samples_minute / proc_samples_hour from
agent/runtime/state.db and returns JSON-serialisable dicts for the
swimlane and health tabs.

Range keys accepted (matching the analytics range-scale widget):
  1h, 3h, 24h          — 10-second detail (proc_samples)
  7d, 30d,             — minute averages  (proc_samples_minute)
  this-month,
  last-month
  all-time, custom     — hour averages    (proc_samples_hour)

A read by the minute or by the hour also averages the finer rows the
coarser table does not hold yet (see _series_sql), so every range
reaches the newest sample.

Custom range: range_from / range_to are YYYY-MM-DD strings (whole day).
"""
from __future__ import annotations

import csv
import datetime as dt
import logging
import sqlite3
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from agent.lib import display_zone
from agent.dashboard import insights_disk
from agent.dashboard.insights_sampler import (
    HEALTH_FORMULA, compute_health, _COLS, _DETAIL_WINDOW_S,
)

_log = logging.getLogger(__name__)

# The zone days and months are cut in when a request names none.
_DEFAULT_ZONE = "America/Phoenix"


def _midnight(day: dt.date, zone: ZoneInfo) -> int:
    """The Unix time day starts at in zone."""
    return int(dt.datetime(day.year, day.month, day.day, tzinfo=zone).timestamp())

# Valid range keys — mirrors analytics VALID_RANGES.
VALID_RANGES = frozenset({
    "1h", "3h", "24h", "7d", "30d",
    "this-month", "last-month", "all-time", "custom",
})
# The page opens on the last hour (originator, 2026-12-18: "set default
# insights to 1 hr").
DEFAULT_RANGE = "1h"

# Short-range keys: use proc_samples (10-second detail).
_SHORT_RANGES = frozenset({"1h", "3h", "24h"})
# Medium-range keys: use proc_samples_minute.
_MEDIUM_RANGES = frozenset({"7d", "30d", "this-month", "last-month"})
# Long-range keys: use proc_samples_hour.
_LONG_RANGES = frozenset({"all-time", "custom"})


def _get_conn(db_path: Path) -> sqlite3.Connection | None:
    if not db_path.exists():
        return None
    conn = sqlite3.connect(str(db_path), timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _pick_table(range_key: str, range_from: str | None = None,
                range_to: str | None = None) -> str:
    """Choose the right resolution table for the range.

    10-second detail for <=24 h; minute averages for <=30 d;
    hour averages for longer spans.
    """
    if range_key in _SHORT_RANGES:
        return "proc_samples"       # 10-second detail
    if range_key in _MEDIUM_RANGES:
        return "proc_samples_minute"
    if range_key == "custom" and range_from and range_to:
        # Determine custom range span
        try:
            d0 = dt.date.fromisoformat(range_from[:10])
            d1 = dt.date.fromisoformat(range_to[:10])
            days = (d1 - d0).days + 1
            if days <= 1:
                # The 10-second table holds the newest 24 hours only. A
                # single day that starts before that is read by the minute.
                start_utc = _midnight(
                    d0, ZoneInfo(display_zone.zone() or _DEFAULT_ZONE))
                if start_utc >= int(time.time()) - _DETAIL_WINDOW_S:
                    return "proc_samples"
                return "proc_samples_minute"
            if days <= 30:
                return "proc_samples_minute"
        except ValueError:
            pass
        return "proc_samples_hour"
    return "proc_samples_hour"


def _build_where(
    range_key: str,
    range_from: str | None = None,
    range_to: str | None = None,
) -> tuple[str, list]:
    """Return (WHERE clause fragment, params) for the ts column.

    proc_samples* store ts as a Unix epoch integer.
    """
    now = int(time.time())
    if range_key == "1h":
        return "ts >= ?", [now - 3600]
    if range_key == "3h":
        return "ts >= ?", [now - 3 * 3600]
    if range_key == "24h":
        return "ts >= ?", [now - 86400]
    if range_key == "7d":
        return "ts >= ?", [now - 7 * 86400]
    if range_key == "30d":
        return "ts >= ?", [now - 30 * 86400]
    zone = ZoneInfo(display_zone.zone() or _DEFAULT_ZONE)
    if range_key == "this-month":
        first = dt.datetime.fromtimestamp(now, zone).date().replace(day=1)
        return "ts >= ?", [_midnight(first, zone)]
    if range_key == "last-month":
        first = dt.datetime.fromtimestamp(now, zone).date().replace(day=1)
        prev = (first - dt.timedelta(days=1)).replace(day=1)
        return "ts >= ? AND ts < ?", [_midnight(prev, zone), _midnight(first, zone)]
    if range_key == "custom" and range_from and range_to:
        try:
            d0 = dt.date.fromisoformat(range_from[:10])
            d1 = dt.date.fromisoformat(range_to[:10])
            return "ts >= ? AND ts <= ?", [
                _midnight(d0, zone),
                _midnight(d1 + dt.timedelta(days=1), zone) - 1]
        except ValueError:
            pass
    # all-time (or fallthrough)
    return "1=1", []


def _fetch_rows(conn: sqlite3.Connection, range_key: str,
                range_from: str | None = None,
                range_to: str | None = None) -> list[sqlite3.Row]:
    """Fetch time-ordered sample rows for the given range."""
    table = _pick_table(range_key, range_from, range_to)
    where, params = _build_where(range_key, range_from, range_to)
    have = {
        r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN (?,?,?)",
            _TABLES,
        )
    }
    series = _series_sql(table, have)
    if series is None:
        return []
    rows = conn.execute(
        f"SELECT ts, {','.join(_COLS)} FROM ({series}) WHERE {where} ORDER BY ts",
        params,
    ).fetchall()
    return rows


_TABLES = ("proc_samples", "proc_samples_minute", "proc_samples_hour")
_DETAIL_STEP_S = 10            # the sampler's interval: resolution_s of the 10-second read


def _series_sql(table: str, have: set[str]) -> str | None:
    """SQL for every sample at `table`'s resolution, up to the newest one.

    The sampler moves a 10-second row into the minute table only once it
    is 24 hours old, and a minute row into the hour table only once it is
    30 days old. So the minute table never holds the newest 24 hours and
    the hour table never holds the newest 30 days. A read by the minute
    is the minute table plus minute averages of the 10-second rows it
    does not hold yet. A read by the hour is the hour table plus hour
    averages of that minute series. A bucket a coarser table already
    holds is not built again, so no sample time appears twice. The
    newest bucket is the average of the samples it has so far.

    `have` is the set of the three tables that exist; one that does not
    exist counts as empty. Returns None when nothing can be read.
    """
    cols = ",".join(_COLS)
    avgs = ",".join(f"AVG({c}) AS {c}" for c in _COLS)

    def rolled(source: str, width: int, held_by: str) -> str:
        skip = f"WHERE b NOT IN (SELECT ts FROM {held_by})" if held_by in have else ""
        return (f"SELECT b AS ts, {avgs} FROM "
                f"(SELECT (ts / {width}) * {width} AS b, {cols} FROM ({source})) "
                f"{skip} GROUP BY b")

    # One row for each 10 seconds. A single sampler writes at most one, so
    # this returns its rows as they are. When several samplers wrote to
    # the table (dashboard processes started before the sampler lock
    # existed), their rows of the same 10 seconds become one average, at
    # the mean of their times.
    detail = (f"SELECT CAST(AVG(t) AS INTEGER) AS ts, {avgs} FROM "
              f"(SELECT ts / {_DETAIL_STEP_S} AS b, ts AS t, {cols} FROM proc_samples) "
              f"GROUP BY b") if "proc_samples" in have else None
    if table == "proc_samples":
        return detail

    parts = []
    if "proc_samples_minute" in have:
        parts.append(f"SELECT ts, {cols} FROM proc_samples_minute")
    if detail:
        parts.append(rolled(detail, 60, "proc_samples_minute"))
    minute = " UNION ALL ".join(parts) if parts else None
    if table == "proc_samples_minute":
        return minute

    parts = []
    if "proc_samples_hour" in have:
        parts.append(f"SELECT ts, {cols} FROM proc_samples_hour")
    if minute:
        parts.append(rolled(minute, 3600, "proc_samples_hour"))
    return " UNION ALL ".join(parts) if parts else None


def _disk_space(conn: sqlite3.Connection, range_key: str, range_from: str | None,
                range_to: str | None, times: list[int], resolution_s: int) -> dict:
    """Disk space of the range (insights_disk.range_data), for these sample times."""
    where, params = _build_where(range_key, range_from, range_to)
    return insights_disk.range_data(conn, where, params, times, resolution_s)


def _scores(rows, max_pct: list) -> list[int]:
    """The health score of each row, with the fullest filesystem at its time."""
    out = []
    for row, disk_max in zip(rows, max_pct):
        row_d = {col: row[col] for col in _COLS}
        row_d["disk_max_pct"] = disk_max
        out.append(compute_health(row_d))
    return out


def swimlane_data(db_path: Path, range_key: str = DEFAULT_RANGE,
                  range_from: str | None = None,
                  range_to: str | None = None) -> dict:
    """Return data for the Swimlane tab.

    Shape:
      {
        "range_key": str,
        "ts": [int, ...],                # unix timestamps
        "cpu_pct": [float, ...],
        "load1": [float, ...],
        "load5": [float, ...],
        "load15": [float, ...],
        "mem_used_pct": [float, ...],
        "mem_cache_pct": [float, ...],
        "swap_used_pct": [float, ...],
        "disk_root_pct": [float, ...],
        "disk_mnt_pct": [float, ...],
        "disk_reads_kb": [float, ...],
        "disk_writes_kb": [float, ...],
        "net_rx_kb": [float, ...],
        "net_tx_kb": [float, ...],
        "latest": {col: val},            # most-recent row
        "wakes": [{"ts": int, "track": str}, ...],  # wakes in range
        "error": str | None,
      }
    """
    result: dict = {
        "range_key": range_key,
        "ts": [],
        "wakes": [],
        "error": None,
    }
    for col in _COLS:
        result[col] = []
    result["latest"] = {}

    conn = _get_conn(db_path)
    if conn is None:
        result["error"] = "state.db not found"
        return result

    try:
        rows = _fetch_rows(conn, range_key, range_from, range_to)
        for row in rows:
            result["ts"].append(row["ts"])
            for col in _COLS:
                result[col].append(row[col])
        if rows:
            last = rows[-1]
            result["latest"] = {col: last[col] for col in _COLS}

        # Wakes in range
        result["wakes"] = _wakes_in_range(db_path, range_key, range_from, range_to)
    except Exception as exc:
        _log.exception("swimlane_data error")
        result["error"] = str(exc)
    finally:
        conn.close()

    return result


def health_data(db_path: Path, range_key: str = DEFAULT_RANGE,
                range_from: str | None = None,
                range_to: str | None = None) -> dict:
    """Return data for the Health tab.

    Shape:
      {
        "range_key": str,
        "score": int,            # 0-100 current health
        "formula": str,          # one-line formula description
        "status_label": str,     # "Good" / "Fair" / "Poor" / "Critical"
        "cpu_pct": float,
        "mem_used_pct": float,
        "load1": float,
        "swap_used_pct": float,
        "disk_root_pct": float,
        "disk_mnt_pct": float,
        "disk": [...],           # filesystems, as insights_disk.range_data
        "ts_history": [int, ...],
        "score_history": [int, ...],
        "incidents": [{"ts": int, "title": str, "sub": str}, ...],
        "wakes": [{"ts": int, "track": str}, ...],
        "error": str | None,
      }
    """
    result: dict = {
        "range_key": range_key,
        "score": 100,
        "formula": HEALTH_FORMULA,
        "status_label": "Good",
        "cpu_pct": 0.0,
        "mem_used_pct": 0.0,
        "load1": 0.0,
        "swap_used_pct": 0.0,
        "disk_root_pct": 0.0,
        "disk_mnt_pct": 0.0,
        "disk": [],
        "ts_history": [],
        "score_history": [],
        "incidents": [],
        "wakes": [],
        "error": None,
    }

    conn = _get_conn(db_path)
    if conn is None:
        result["error"] = "state.db not found"
        return result

    try:
        rows = _fetch_rows(conn, range_key, range_from, range_to)
        table = _pick_table(range_key, range_from, range_to)
        disk = _disk_space(conn, range_key, range_from, range_to,
                           [r["ts"] for r in rows], _RESOLUTION_S[table])
        result["disk"] = disk["filesystems"]
        if rows:
            last = rows[-1]
            current = {col: last[col] for col in _COLS}
            scores = _scores(rows, disk["max_pct_series"])
            result["score"] = scores[-1]
            result["cpu_pct"] = current.get("cpu_pct") or 0.0
            result["mem_used_pct"] = current.get("mem_used_pct") or 0.0
            result["load1"] = current.get("load1") or 0.0
            result["swap_used_pct"] = current.get("swap_used_pct") or 0.0
            result["disk_root_pct"] = current.get("disk_root_pct") or 0.0
            result["disk_mnt_pct"] = current.get("disk_mnt_pct") or 0.0

            result["ts_history"] = [row["ts"] for row in rows]
            result["score_history"] = scores

            # Simple anomaly detection: CPU spikes > 70%
            incidents = _detect_incidents(rows)
            result["incidents"] = incidents

        result["status_label"] = _status_label(result["score"])
        result["wakes"] = _wakes_in_range(db_path, range_key, range_from, range_to)
    except Exception as exc:
        _log.exception("health_data error")
        result["error"] = str(exc)
    finally:
        conn.close()

    return result


_RESOLUTION_S = {"proc_samples": 10, "proc_samples_minute": 60, "proc_samples_hour": 3600}


def page_data(db_path: Path, range_key: str = DEFAULT_RANGE,
              range_from: str | None = None,
              range_to: str | None = None) -> dict:
    """One read for both views of the React page (GET /api/v1/insights).

    The same rows, wakes, score and incidents that swimlane_data and
    health_data return, from one query:

      {
        "range_key": str,
        "resolution_s": int,          # 10, 60 or 3600: the table read
        "ts": [int, ...],
        <each of _COLS>: [float | None, ...],
        "score": int,                 # of the newest row; 100 with no rows
        "status_label": str,
        "formula": str,
        "score_history": [int, ...],  # one per row
        "incidents": [...],           # as _detect_incidents
        "wakes": [{"ts": int, "track": str}, ...],
        "disk": [...],                # filesystems, as insights_disk.range_data
        "error": str | None,
      }
    """
    table = _pick_table(range_key, range_from, range_to)
    result: dict = {
        "range_key": range_key,
        "resolution_s": _RESOLUTION_S[table],
        "ts": [],
        "score": 100,
        "formula": HEALTH_FORMULA,
        "score_history": [],
        "incidents": [],
        "wakes": [],
        "disk": [],
        "error": None,
    }
    for col in _COLS:
        result[col] = []

    conn = _get_conn(db_path)
    if conn is None:
        result["error"] = "state.db not found"
        result["status_label"] = _status_label(result["score"])
        return result
    try:
        rows = _fetch_rows(conn, range_key, range_from, range_to)
        for row in rows:
            row_d = {col: row[col] for col in _COLS}
            result["ts"].append(row["ts"])
            for col in _COLS:
                result[col].append(row_d[col])
        disk = _disk_space(conn, range_key, range_from, range_to, result["ts"], result["resolution_s"])
        result["disk"] = disk["filesystems"]
        result["score_history"] = _scores(rows, disk["max_pct_series"])
        if rows:
            result["score"] = result["score_history"][-1]
            result["incidents"] = _detect_incidents(rows)
        result["wakes"] = _wakes_in_range(db_path, range_key, range_from, range_to)
    except Exception as exc:
        _log.exception("page_data error")
        result["error"] = str(exc)
    finally:
        conn.close()
    result["status_label"] = _status_label(result["score"])
    return result


def _status_label(score: int) -> str:
    if score >= 85:
        return "Good"
    elif score >= 65:
        return "Fair"
    elif score >= 40:
        return "Poor"
    return "Critical"


def _detect_incidents(rows) -> list[dict]:
    """Detect CPU spikes (>70% for ≥60s) in the row sequence."""
    incidents = []
    in_spike = False
    spike_start = 0
    spike_peak = 0.0
    MIN_SPIKE_DURATION_S = 60

    for row in rows:
        cpu = row["cpu_pct"] or 0
        ts = row["ts"]
        if cpu > 70 and not in_spike:
            in_spike = True
            spike_start = ts
            spike_peak = cpu
        elif cpu > 70 and in_spike:
            spike_peak = max(spike_peak, cpu)
        elif cpu <= 70 and in_spike:
            in_spike = False
            duration = ts - spike_start
            if duration >= MIN_SPIKE_DURATION_S:
                incidents.append({
                    "ts": spike_start,
                    "title": f"CPU spike",
                    "sub": f"Peak {spike_peak:.0f}% · {duration // 60} min",
                    "peak_pct": spike_peak, "duration_s": duration, "ongoing": False,
                })

    # Open spike at end of range
    if in_spike:
        last_ts = rows[-1]["ts"]
        duration = last_ts - spike_start
        if duration >= MIN_SPIKE_DURATION_S:
            incidents.append({
                "ts": spike_start,
                "title": "CPU spike (ongoing)",
                "sub": f"Peak {spike_peak:.0f}% · {duration // 60}+ min",
                "peak_pct": spike_peak, "duration_s": duration, "ongoing": True,
            })

    return incidents[-3:]  # Return up to 3 most recent


def _wakes_in_range(db_path: Path, range_key: str,
                    range_from: str | None = None,
                    range_to: str | None = None) -> list[dict]:
    """Return wake start events (track + ts) from wakes.tsv in range.

    Uses _build_where to get (cutoff_ts, end_ts) bounds for the wake filter.
    """
    # Derive cutoff and optional end from the WHERE clause params
    where, params = _build_where(range_key, range_from, range_to)
    if where == "1=1":
        cutoff = 0
        end_ts = None
    elif len(params) == 1:
        cutoff = params[0]
        end_ts = None
    elif len(params) == 2:
        cutoff = params[0]
        end_ts = params[1]
    else:
        cutoff = 0
        end_ts = None

    wakes_tsv = db_path.parent / "wakes.tsv"
    if not wakes_tsv.exists():
        return []

    result = []
    try:
        with open(wakes_tsv, newline="") as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                try:
                    started = int(row.get("started_at", "0"))
                except ValueError:
                    continue
                if started < cutoff:
                    continue
                if end_ts is not None and started > end_ts:
                    continue
                result.append({
                    "ts": started,
                    "track": row.get("track", "?"),
                })
    except OSError:
        pass

    return sorted(result, key=lambda r: r["ts"])
