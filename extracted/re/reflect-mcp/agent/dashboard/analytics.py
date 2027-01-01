# @scry.entry
# id: code.reflect-dashboard-analytics~a7f3b291
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:analytics"
#   - "analytics"
#   - "scope:control-layer"
#   - "S-BMK10"
# summary: >
#   Analytics data module for the reflect dashboard (S-BMK10 upgrade +
#   date-range control + live cost for running wakes). Reads wake_cost
#   table from agent/runtime/state.db and computes per-track cost/wakes/
#   turns totals, null_pct (fraction of rows with NULL cost), partial
#   flag (null_pct > 20%), rolling bucket window, and range totals
#   (total_spend, total_wakes, share_pct per track). For short ranges
#   (1h, 3h, 24h), per-turn cost attribution distributes each wake's
#   cost across time by linear interpolation between started_at and
#   ended_at, avoiding the "pile at ended_at" artifact. Running wakes
#   are included via live_cost module (incremental transcript reads).
#   Accepts range_key (1h 3h 24h 7d 30d this-month last-month
#   all-time custom) with optional range_from/range_to as local times in
#   the reader's zone (YYYY-MM-DD or YYYY-MM-DDTHH:MM for minute-precise
#   custom ranges). Days, months and buckets are cut in the reader's zone
#   (display_zone, else America/Phoenix). Cache keyed per range and zone.
#   Also: wakes analytics, efficiency scatter
#   data, week-over-week cost, wake_cost authoritative, null cost unknown
#   model, partial badge, analytics_data interface, S-BMK10, date range,
#   1h 3h 24h 7d 30d this-month last-month all-time custom, bucket_type,
#   minute5 minute15 hourly daily weekly buckets, total_spend total_wakes
#   share_pct, reader time zone, America/Phoenix, per-range cache, datetime-local custom range,
#   INV-BMK10-COST-SOURCE, INV-BMK10-NULL-EXCLUDED, live_cost_usd,
#   live_wake_count, running wakes, per-turn attribution.
# rationale: >
#   Separated from app.py so the data source can be swapped when needed.
#   Range support added 2026-12-13 so cost can be inspected by recency.
#   Live cost and per-turn attribution added 2026-12-14 so 1h/3h views
#   show running wakes and distribute completed wakes' cost accurately.
# applies: >
#   reading analytics data for the dashboard, understanding null_pct/partial,
#   computing track efficiency metrics, debugging analytics empty state,
#   implementing date range filter for /analytics, live cost from running wakes
# seeded_questions:
#   - "analytics_data() interface shape"
#   - "how is null_pct computed for a track"
#   - "partial badge threshold for tracks"
#   - "weekly cost from wake_cost ended_at"
#   - "analytics date range presets"
#   - "which time zone are analytics days and months cut in"
#   - "per-range cache analytics"
#   - "live cost from running wakes analytics"
#   - "per-turn cost attribution analytics"
# @scry.entry.end
"""Analytics data module for the reflect dashboard.

Interface contract — analytics_data(range_key, range_from, range_to) returns:

    {
      "source":           str,       # "wake_cost"
      "generated_at":     str,       # ISO 8601
      "range_key":        str,       # the range used
      "bucket_type":      str,       # "hour" | "day" | "week"
      "weeks":            list[str], # bucket labels oldest->newest
      "total_spend":      float,     # sum across all tracks in range (incl. live)
      "total_wakes":      int,       # count across all tracks in range
      "live_cost_usd":    float,     # cost from currently running wakes
      "live_wake_count":  int,       # number of running wakes contributing
      "tracks": [
        {
          "name":        str,
          "total_cost":  float,      # range-scoped sum of non-NULL cost_usd
          "wakes":       int,        # range-scoped wakes with non-NULL cost
          "turns":       int,        # range-scoped turns from non-NULL rows
          "null_pct":    float,      # fraction 0.0-1.0 rows with NULL cost
          "partial":     bool,       # True when null_pct > 0.20
          "share_pct":   float,      # share of range total_spend (0-100)
          "weekly_cost": dict[str, float]   # bucket_label -> cost_usd
        }
      ],
      "error":         str | None    # set when state.db is unavailable
    }

INV-BMK10-COST-SOURCE: wake_cost.cost_usd is authoritative.
INV-BMK10-NULL-EXCLUDED: NULL cost rows excluded from computations.

Live cost:
  Running wakes contribute to live_cost_usd and live_wake_count. Their
  partial transcript cost is included in total_spend and distributed
  across time buckets from started_at to now. They are NEVER double-
  counted: when a running wake ends and its wake_cost row is written,
  it moves to the completed set and is excluded from live scanning.

Per-turn attribution:
  For 1h, 3h, 24h ranges (minute5, minute15, hour bucket types), each
  completed wake's cost is distributed linearly across its turns from
  started_at to ended_at, rather than piling at ended_at. For longer
  ranges (day, week) the SQL GROUP BY approach is used for efficiency.

Range presets:
  1h         — last 1 hour
  3h         — last 3 hours
  24h        — last 24 hours
  7d         — last 7 calendar days
  30d        — last 30 calendar days (default)
  this-month — current calendar month in the reader's zone
  last-month — previous calendar month in the reader's zone
  all-time   — no date filter
  custom     — range_from and range_to as local times in the reader's zone:
               'YYYY-MM-DD' (whole day) or 'YYYY-MM-DDTHH:MM' (minute-precise)

The reader's zone is the request's (display_zone), else America/Phoenix.

Bucket granularity:
  1h         — 5-minute  (%Y-%m-%d %H:MM, capped at 24 buckets)
  3h         — 15-minute (%Y-%m-%d %H:MM, capped at 16 buckets)
  24h        — hourly    (%Y-%m-%dT%H)
  7d, 30d, this-month, last-month, custom <=60d — daily (%Y-%m-%d)
  all-time, custom >60d — weekly (%Y-W%W)
  custom <=2h  → 5-minute; <=4h → 15-minute; <=48h → hourly; else by days
"""
from __future__ import annotations

import datetime as dt
import sqlite3
import time
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Callable

from agent.lib import display_zone
from agent.lib.root import resolve_project_root

_ROOT = resolve_project_root()

# The zone days, months and buckets are cut in when a request names none.
_DEFAULT_ZONE = "America/Phoenix"


def _zone() -> str:
    """The reader's zone for this request (the rtz cookie), else Phoenix."""
    return display_zone.zone() or _DEFAULT_ZONE


def _local_time(value: str | None, zone: str) -> str | None:
    """A stored UTC time, or 'now', as 'YYYY-MM-DD HH:MM:SS' in zone."""
    if value == "now":
        when = dt.datetime.now(dt.timezone.utc)
    else:
        try:
            when = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
    return when.astimezone(ZoneInfo(zone)).strftime("%Y-%m-%d %H:%M:%S")


def _add_local_time(conn: sqlite3.Connection) -> None:
    """The SQL function local_time(ts) that ranges and buckets use."""
    zone = _zone()
    conn.create_function("local_time", 1, lambda v: _local_time(v, zone))

# Bucket types that use per-turn attribution instead of SQL GROUP BY
_SHORT_RANGE_BTYPES = frozenset({"minute5", "minute15", "hour"})

VALID_RANGES = frozenset(
    {"1h", "3h", "24h", "7d", "30d", "this-month", "last-month", "all-time", "custom"}
)
DEFAULT_RANGE = "30d"

# Cache keyed by (range_key, range_from, range_to) → (timestamp, data)
_CACHE_BY_RANGE: dict[tuple, tuple[float, dict]] = {}
_CACHE_TTL = 120  # seconds

# Legacy scalar cache alias for backward compat (tests monkeypatch _CACHE)
_CACHE: tuple | None = None


def _state_db_path() -> Path:
    return _ROOT / "agent" / "runtime" / "state.db"


def _live_roots() -> tuple[Path, Path]:
    """(tracks_dir, wakes_root) scanned for running wakes' live cost.

    A seam like _state_db_path: tests point it at tmp_path so the
    running wakes of the checkout they run in never reach the result.
    """
    runtime = _ROOT / "agent" / "runtime"
    return runtime / "tracks", runtime / "wakes"


def _normalize_custom_dt(val: str, *, end_of_day: bool = False) -> str:
    """Return a 'YYYY-MM-DD HH:MM' string in the reader's local time.

    Accepts:
      'YYYY-MM-DD'      — expanded to 00:00 (from) or 23:59 (to)
      'YYYY-MM-DDTHH:MM' — minute-precise datetime-local input

    The result is compared against local_time(ended_at) in SQL, which
    shifts UTC ended_at values into the reader's zone.
    """
    val = val.strip()
    if "T" in val:
        return val[:16].replace("T", " ")
    if end_of_day:
        return val[:10] + " 23:59:59"
    return val[:10] + " 00:00:00"


def _custom_range_hours(
    range_from: str | None,
    range_to: str | None,
) -> float | None:
    """Return the custom range duration in hours, or None on parse error."""
    if not range_from or not range_to:
        return None
    try:
        def _parse(s: str) -> dt.datetime:
            s = s.strip()
            if "T" in s:
                return dt.datetime.fromisoformat(s[:16])
            d = dt.date.fromisoformat(s[:10])
            return dt.datetime(d.year, d.month, d.day)

        d0 = _parse(range_from)
        d1 = _parse(range_to)
        return max((d1 - d0).total_seconds() / 3600, 0.0)
    except Exception:
        return None


def _range_where(
    range_key: str,
    range_from: str | None,
    range_to: str | None,
) -> tuple[str, list]:
    """Return (WHERE predicate, params) for the given range.

    Day and month presets are cut in the reader's zone through the SQL
    function local_time (_add_local_time). Custom range endpoints are
    local times in that zone and may be 'YYYY-MM-DD' (whole day) or
    'YYYY-MM-DDTHH:MM' (minute-precise).
    """
    if range_key == "1h":
        return "datetime(ended_at) >= datetime('now', '-1 hours')", []
    if range_key == "3h":
        return "datetime(ended_at) >= datetime('now', '-3 hours')", []
    if range_key == "24h":
        return "datetime(ended_at) >= datetime('now', '-24 hours')", []
    if range_key == "7d":
        return "local_time(ended_at) >= date(local_time('now'), '-7 days')", []
    if range_key == "this-month":
        return (
            "strftime('%Y-%m', local_time(ended_at)) = "
            "strftime('%Y-%m', local_time('now'))",
            [],
        )
    if range_key == "last-month":
        return (
            "strftime('%Y-%m', local_time(ended_at)) = "
            "strftime('%Y-%m', local_time('now'), 'start of month', '-1 month')",
            [],
        )
    if range_key == "all-time":
        return "1=1", []
    if range_key == "custom" and range_from and range_to:
        _from_norm = _normalize_custom_dt(range_from, end_of_day=False)
        _to_norm = _normalize_custom_dt(range_to, end_of_day=True)
        return (
            "local_time(ended_at) >= ? AND local_time(ended_at) <= ?",
            [_from_norm, _to_norm],
        )
    return "local_time(ended_at) >= date(local_time('now'), '-30 days')", []


def _get_bucket_type(
    range_key: str,
    range_from: str | None,
    range_to: str | None,
) -> str:
    if range_key == "1h":
        return "minute5"
    if range_key == "3h":
        return "minute15"
    if range_key == "24h":
        return "hour"
    if range_key == "all-time":
        return "week"
    if range_key == "custom" and range_from and range_to:
        hours = _custom_range_hours(range_from, range_to)
        if hours is None:
            return "day"
        if hours <= 2:
            return "minute5"
        if hours <= 4:
            return "minute15"
        if hours <= 48:
            return "hour"
        days = hours / 24
        return "week" if days > 60 else "day"
    return "day"


def _bucket_sql_expr(btype: str) -> str:
    """Return a SQLite expression that groups ended_at into time buckets.

    Every bucket is a time in the reader's zone (local_time).
    """
    if btype in ("minute5", "minute15"):
        n = 5 if btype == "minute5" else 15
        return (
            "strftime('%Y-%m-%d %H:', local_time(ended_at))"
            " || printf('%02d', (CAST(strftime('%M', local_time(ended_at))"
            f" AS INTEGER) / {n}) * {n})"
        )
    if btype == "hour":
        return "strftime('%Y-%m-%dT%H', local_time(ended_at))"
    if btype == "week":
        return "strftime('%Y-W%W', local_time(ended_at))"
    return "date(local_time(ended_at))"


def _make_bucket_fn(btype: str) -> Callable[[dt.datetime], str]:
    """Return a Python function that maps a UTC datetime to a bucket label.

    Produces labels matching ``_bucket_sql_expr`` for the same btype so
    SQL-computed and Python-computed buckets can be merged directly.
    """
    zone = ZoneInfo(_zone())

    def bucket(ts: dt.datetime) -> str:
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=dt.timezone.utc)
        local = ts.astimezone(zone)
        if btype in ("minute5", "minute15"):
            n = 5 if btype == "minute5" else 15
            return local.strftime(f"%Y-%m-%d %H:{(local.minute // n) * n:02d}")
        if btype == "hour":
            return local.strftime("%Y-%m-%dT%H")
        if btype == "week":
            return local.strftime("%Y-W%W")
        return local.strftime("%Y-%m-%d")

    return bucket


def analytics_data(
    range_key: str = DEFAULT_RANGE,
    range_from: str | None = None,
    range_to: str | None = None,
) -> dict:
    """Compute analytics data from wake_cost in state.db for the given range.

    Parameters
    ----------
    range_key:
        One of VALID_RANGES; unknown values fall back to DEFAULT_RANGE.
    range_from, range_to:
        Times in the reader's zone; only used when range_key='custom'.
        Accepts 'YYYY-MM-DD' (whole day) or 'YYYY-MM-DDTHH:MM' (minute-precise).

    For short ranges (1h, 3h, 24h), per-turn cost attribution distributes
    each wake's cost linearly between started_at and ended_at instead of
    piling it at ended_at.  Running wakes are included via live_cost module.

    Results are cached per (range_key, range_from, range_to) for _CACHE_TTL.
    Short-range results use a shorter TTL (10s) to stay near-real-time.
    """
    # Normalise — unknown range_key → default; non-custom → clear dates
    if range_key not in VALID_RANGES:
        range_key = DEFAULT_RANGE
    if range_key != "custom":
        range_from = range_to = None

    cache_key = (range_key, range_from, range_to, _zone())
    now = time.time()
    # Also honour the legacy _CACHE monkeypatch in older tests
    global _CACHE
    if _CACHE is None:
        _CACHE_BY_RANGE.pop(cache_key, None)
    cached = _CACHE_BY_RANGE.get(cache_key)

    # Short ranges need a tighter TTL so live data stays fresh
    btype = _get_bucket_type(range_key, range_from, range_to)
    ttl = 10.0 if btype in _SHORT_RANGE_BTYPES else _CACHE_TTL

    if cached and now - cached[0] < ttl:
        return cached[1]

    bucket_expr = _bucket_sql_expr(btype)
    where_pred, params = _range_where(range_key, range_from, range_to)
    use_per_turn = btype in _SHORT_RANGE_BTYPES

    state_db = _state_db_path()
    if not state_db.exists():
        result: dict = {
            "source": "wake_cost",
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "range_key": range_key,
            "bucket_type": btype,
            "weeks": [],
            "total_spend": 0.0,
            "total_wakes": 0,
            "live_cost_usd": 0.0,
            "live_wake_count": 0,
            "tracks": [],
            "error": "state.db not found",
        }
        _CACHE_BY_RANGE[cache_key] = (now, result)
        return result

    try:
        conn = sqlite3.connect(str(state_db))
        conn.row_factory = sqlite3.Row
        _add_local_time(conn)

        # --- Per-track totals (unchanged) ---
        agg_rows = conn.execute(
            f"""
            SELECT
                track,
                SUM(CASE WHEN cost_usd IS NOT NULL THEN 1 ELSE 0 END) AS wake_count,
                SUM(cost_usd)                                          AS total_cost,
                SUM(CASE WHEN cost_usd IS NOT NULL
                         THEN assistant_turns ELSE 0 END)             AS total_turns,
                SUM(CASE WHEN cost_usd IS NULL THEN 1 ELSE 0 END)     AS null_count,
                COUNT(*)                                               AS total_count
            FROM wake_cost
            WHERE {where_pred}
            GROUP BY track
            """,
            params,
        ).fetchall()

        per_track: dict[str, dict] = {}
        range_total_cost = 0.0
        range_total_wakes = 0

        for row in agg_rows:
            track = row["track"]
            wake_count = row["wake_count"] or 0
            total_cost = row["total_cost"] or 0.0
            total_turns = row["total_turns"] or 0
            null_count = row["null_count"] or 0
            total_count = row["total_count"] or 0

            if not track or wake_count == 0:
                continue

            null_pct = null_count / total_count if total_count > 0 else 0.0
            per_track[track] = {
                "name": track,
                "total_cost": total_cost,
                "wakes": wake_count,
                "turns": total_turns,
                "null_pct": null_pct,
                "partial": null_pct > 0.20,
                "share_pct": 0.0,
                "weekly_cost": {},
            }
            range_total_cost += total_cost
            range_total_wakes += wake_count

        # --- Bucket series ---
        if use_per_turn:
            # Per-turn attribution for short ranges: load raw rows and distribute
            # in Python using linear interpolation between started_at and ended_at.
            raw_rows = conn.execute(
                f"""
                SELECT track, started_at, ended_at, assistant_turns, cost_usd
                FROM wake_cost
                WHERE cost_usd IS NOT NULL
                  AND {where_pred}
                """,
                params,
            ).fetchall()
            conn.close()

            bucket_fn = _make_bucket_fn(btype)
            from agent.runtime.live_cost import distribute_completed_buckets
            completed_bkts = distribute_completed_buckets(
                [dict(r) for r in raw_rows], bucket_fn
            )
            for track, bkt_dict in completed_bkts.items():
                if track in per_track:
                    per_track[track]["weekly_cost"] = bkt_dict
        else:
            # Long ranges: SQL GROUP BY on ended_at (efficient, good enough)
            bucket_rows = conn.execute(
                f"""
                SELECT
                    track,
                    {bucket_expr} AS bucket,
                    SUM(cost_usd) AS bucket_cost
                FROM wake_cost
                WHERE cost_usd IS NOT NULL
                  AND {where_pred}
                GROUP BY track, bucket
                ORDER BY track, bucket
                """,
                params,
            ).fetchall()
            conn.close()

            for row in bucket_rows:
                track = row["track"]
                bucket = row["bucket"]
                cost = row["bucket_cost"]
                if track in per_track and bucket and cost is not None:
                    per_track[track]["weekly_cost"][bucket] = cost

        # --- Live cost from running wakes ---
        live_cost_usd = 0.0
        live_wake_count = 0
        try:
            from agent.runtime.live_cost import get_running_wake_costs
            now_dt = dt.datetime.now(dt.timezone.utc)
            bucket_fn_for_live = _make_bucket_fn(btype)
            live_tracks_dir, live_wakes_root = _live_roots()
            live = get_running_wake_costs(
                tracks_dir=live_tracks_dir,
                wakes_root=live_wakes_root,
                now_utc=now_dt,
                bucket_fn=bucket_fn_for_live,
            )
            live_cost_usd = live.get("live_cost_usd", 0.0)
            live_wake_count = live.get("live_wake_count", 0)

            # Merge live totals into per-track
            for track, ldata in live.get("by_track", {}).items():
                lc = ldata.get("cost_usd") or 0.0
                lt = ldata.get("turns", 0)
                if track in per_track:
                    per_track[track]["total_cost"] += lc
                    per_track[track]["turns"] += lt
                    # Mark partial if live (cost not settled)
                elif lc > 0:
                    per_track[track] = {
                        "name": track,
                        "total_cost": lc,
                        "wakes": 0,  # not counted in wake_count until ended
                        "turns": lt,
                        "null_pct": 0.0,
                        "partial": True,  # live = partial by definition
                        "share_pct": 0.0,
                        "weekly_cost": {},
                    }
                range_total_cost += lc

            # Merge live buckets into per-track weekly_cost
            for bucket, bucket_cost in live.get("buckets", {}).items():
                # live buckets are fleet-wide; distribute proportionally to live spend
                # Keep it simple: add to a synthetic "_live" track bucket for now,
                # but merge into individual tracks if we have per-track live data.
                total_live = live_cost_usd
                if total_live > 0:
                    for track, ldata in live.get("by_track", {}).items():
                        lc = ldata.get("cost_usd") or 0.0
                        if lc > 0 and track in per_track:
                            # live.buckets is fleet-aggregated; we need per-track
                            # We can't split further here without per-track live bucket
                            # data. The get_running_wake_costs call already distributes
                            # by track in its internals — but we merged it fleet-wide.
                            # Leave the weekly_cost from completed-wakes path; live
                            # adds to total_cost/total_spend but bucket chart stays
                            # from completed data for now.
                            pass
        except Exception as exc:
            import logging as _logging
            _logging.getLogger(__name__).debug(
                "analytics_data: live_cost unavailable: %s", exc
            )

        # Share of total spend (using updated range_total_cost with live)
        for td in per_track.values():
            if range_total_cost > 0:
                td["share_pct"] = td["total_cost"] / range_total_cost * 100.0

        # Collect bucket labels, cap sensibly
        all_buckets_set: set[str] = set()
        for td in per_track.values():
            all_buckets_set.update(td["weekly_cost"].keys())
        _cap_map = {
            "minute5": 24,   # up to 2 h in 5-min slots
            "minute15": 16,  # up to 4 h in 15-min slots
            "hour": 24,
            "day": 60,
            "week": 26,
        }
        cap = _cap_map.get(btype, 60)
        weeks = sorted(all_buckets_set)[-cap:]

        tracks = sorted(
            list(per_track.values()),
            key=lambda t: t["total_cost"],
            reverse=True,
        )

    except Exception as exc:
        result = {
            "source": "wake_cost",
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "range_key": range_key,
            "bucket_type": btype,
            "weeks": [],
            "total_spend": 0.0,
            "total_wakes": 0,
            "live_cost_usd": 0.0,
            "live_wake_count": 0,
            "tracks": [],
            "error": str(exc),
        }
        _CACHE_BY_RANGE[cache_key] = (now, result)
        return result

    result = {
        "source": "wake_cost",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "range_key": range_key,
        "bucket_type": btype,
        "weeks": weeks,
        "total_spend": range_total_cost,
        "total_wakes": range_total_wakes,
        "live_cost_usd": live_cost_usd,
        "live_wake_count": live_wake_count,
        "tracks": tracks,
        "error": None,
    }
    _CACHE_BY_RANGE[cache_key] = (now, result)
    return result


def invalidate_cache() -> None:
    """Force a re-read on the next analytics_data() call. For testing."""
    global _CACHE_BY_RANGE, _CACHE, _TRACK_SERIES_CACHE
    _CACHE_BY_RANGE = {}
    _CACHE = None
    _TRACK_SERIES_CACHE = {}
    _CUMULATIVE_CACHE.clear()


# Cache for track series data
_TRACK_SERIES_CACHE: dict[tuple, tuple[float, dict]] = {}

_TOP_N_TRACKS = 8  # top tracks shown individually; rest collapsed into "Other"


def analytics_track_series_data(
    range_key: str = DEFAULT_RANGE,
    range_from: str | None = None,
    range_to: str | None = None,
) -> dict:
    """Per-track, per-bucket cost data for the cumulative line chart.

    Returns the top ``_TOP_N_TRACKS`` tracks (by total cost in range), plus
    an "Other" aggregate for all remaining tracks.  Each track entry carries
    per-bucket costs; cumulative calculation is left to the caller.

    Interface
    ---------
    {
      "source":        str,          # "wake_cost"
      "generated_at":  str,          # ISO 8601
      "range_key":     str,
      "bucket_type":   str,
      "buckets":       list[str],    # all bucket labels, sorted oldest->newest
      "tracks": [
        {
          "name":        str,
          "total":       float,
          "color_idx":   int,        # 0-7 for named tracks, 8 for Other
          "bucket_cost": dict[str, float],  # bucket_label -> cost in that bucket
        }
      ],
      "all_tracks":    [             # every track with spend, by total
        {"name": str, "total": float, "rank": int,  # 0 = highest total
         "bucket_cost": dict[str, float]}
      ],
      "error":         str | None,
    }

    Results are cached for _CACHE_TTL seconds per (range_key, range_from, range_to).
    """
    if range_key not in VALID_RANGES:
        range_key = DEFAULT_RANGE
    if range_key != "custom":
        range_from = range_to = None

    cache_key = (range_key, range_from, range_to, _zone())
    now = time.time()
    cached = _TRACK_SERIES_CACHE.get(cache_key)
    if cached and now - cached[0] < _CACHE_TTL:
        return cached[1]

    btype = _get_bucket_type(range_key, range_from, range_to)
    bucket_expr = _bucket_sql_expr(btype)
    where_pred, params = _range_where(range_key, range_from, range_to)

    _empty: dict = {
        "source": "wake_cost",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "range_key": range_key,
        "bucket_type": btype,
        "buckets": [],
        "tracks": [],
        "all_tracks": [],
        "error": None,
    }

    state_db = _state_db_path()
    if not state_db.exists():
        _empty["error"] = "state.db not found"
        _TRACK_SERIES_CACHE[cache_key] = (now, _empty)
        return _empty

    try:
        conn = sqlite3.connect(str(state_db))
        conn.row_factory = sqlite3.Row
        _add_local_time(conn)

        # --- Per-track totals (to pick top N) ---
        total_rows = conn.execute(
            f"""
            SELECT track, SUM(cost_usd) AS total_cost
            FROM wake_cost
            WHERE cost_usd IS NOT NULL
              AND {where_pred}
            GROUP BY track
            ORDER BY total_cost DESC
            """,
            params,
        ).fetchall()

        if not total_rows:
            conn.close()
            _TRACK_SERIES_CACHE[cache_key] = (now, _empty)
            return _empty

        # Split into top-N and "other" tracks
        top_tracks = [r["track"] for r in total_rows[:_TOP_N_TRACKS]]
        other_tracks = {r["track"] for r in total_rows[_TOP_N_TRACKS:]}

        # --- Per-track, per-bucket costs ---
        bucket_rows = conn.execute(
            f"""
            SELECT
                track,
                {bucket_expr} AS bucket,
                SUM(cost_usd) AS bucket_cost
            FROM wake_cost
            WHERE cost_usd IS NOT NULL
              AND {where_pred}
            GROUP BY track, bucket
            ORDER BY bucket
            """,
            params,
        ).fetchall()
        conn.close()

        # Build per-track bucket maps
        track_buckets: dict[str, dict[str, float]] = {}
        other_bucket_map: dict[str, float] = {}
        # Every track's buckets, for the By track picker (all_tracks).
        every_bucket: dict[str, dict[str, float]] = {}

        for row in bucket_rows:
            trk = row["track"]
            bkt = row["bucket"]
            cst = row["bucket_cost"] or 0.0
            if not trk or not bkt:
                continue
            every_bucket.setdefault(trk, {})
            every_bucket[trk][bkt] = every_bucket[trk].get(bkt, 0.0) + cst
            if trk in top_tracks:
                if trk not in track_buckets:
                    track_buckets[trk] = {}
                track_buckets[trk][bkt] = track_buckets[trk].get(bkt, 0.0) + cst
            elif trk in other_tracks:
                other_bucket_map[bkt] = other_bucket_map.get(bkt, 0.0) + cst

        # Collect all buckets
        all_buckets: set[str] = set()
        for td in track_buckets.values():
            all_buckets.update(td.keys())
        all_buckets.update(other_bucket_map.keys())

        _cap_map = {
            "minute5": 24,
            "minute15": 16,
            "hour": 24,
            "day": 60,
            "week": 26,
        }
        cap = _cap_map.get(btype, 60)
        sorted_buckets = sorted(all_buckets)[-cap:]
        # Prune per-track data to the capped bucket set
        bucket_set = set(sorted_buckets)

        tracks_out = []
        for color_idx, trk in enumerate(top_tracks):
            bc = {b: v for b, v in track_buckets.get(trk, {}).items() if b in bucket_set}
            total = sum(bc.values())
            if total > 0:
                tracks_out.append({
                    "name": trk,
                    "total": total,
                    "color_idx": color_idx,
                    "bucket_cost": bc,
                })

        # "Other" aggregate
        other_bc = {b: v for b, v in other_bucket_map.items() if b in bucket_set}
        other_total = sum(other_bc.values())
        if other_total > 0:
            tracks_out.append({
                "name": "Other",
                "total": other_total,
                "color_idx": _TOP_N_TRACKS,  # index 8 = gray
                "bucket_cost": other_bc,
            })

        # Sort by total descending
        tracks_out.sort(key=lambda t: t["total"], reverse=True)
        # Re-assign color_idx for named (non-Other) tracks using their own
        # sequential counter, so Other appearing mid-list doesn't shift indices.
        _named_i = 0
        for t in tracks_out:
            if t["name"] != "Other":
                t["color_idx"] = _named_i
                _named_i += 1
        # Always put Other at color_idx == _TOP_N_TRACKS (8)
        for t in tracks_out:
            if t["name"] == "Other":
                t["color_idx"] = _TOP_N_TRACKS

        # Every track with spend in the shown buckets, highest total
        # first (name breaks a tie), each with its rank. The React By
        # track chart draws any picked set of these and colours a track
        # by its rank, so a track keeps its colour whatever is picked.
        all_out = []
        for trk, bmap in every_bucket.items():
            bc = {b: v for b, v in bmap.items() if b in bucket_set}
            total = sum(bc.values())
            if total > 0:
                all_out.append({"name": trk, "total": total, "bucket_cost": bc})
        all_out.sort(key=lambda t: (-t["total"], t["name"]))
        for rank, t in enumerate(all_out):
            t["rank"] = rank

    except Exception as exc:
        err: dict = {**_empty, "error": str(exc)}
        _TRACK_SERIES_CACHE[cache_key] = (now, err)
        return err

    result: dict = {
        "source": "wake_cost",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "range_key": range_key,
        "bucket_type": btype,
        "buckets": sorted_buckets,
        "tracks": tracks_out,
        "all_tracks": all_out,
        "error": None,
    }
    _TRACK_SERIES_CACHE[cache_key] = (now, result)
    return result


# ── Cumulative tab: month-to-date spend vs measured subscription line ────────
# @scry.bind cumulative-data~865a43ea code.subscription-capacity~64e542f2 Cumulative tab reads the latest capacity measurement
_CUMULATIVE_CACHE: dict[str, tuple[float, dict]] = {}


def _month_bounds(
    now: dt.datetime, months_back: int = 0, zone: str = _DEFAULT_ZONE
) -> tuple[dt.datetime, dt.datetime]:
    """UTC [start, end) of a calendar month in zone."""
    tz = ZoneInfo(zone)
    local = now.astimezone(tz)
    y, m = local.year, local.month - months_back
    while m < 1:
        y, m = y - 1, m + 12
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    start = dt.datetime(y, m, 1, tzinfo=tz).astimezone(dt.timezone.utc)
    end = dt.datetime(ny, nm, 1, tzinfo=tz).astimezone(dt.timezone.utc)
    return start, end


def cumulative_points(
    rows: list[tuple[str, float]], start: dt.datetime, stop: dt.datetime
) -> list[list[float]]:
    """Running total per UTC hour.

    rows: (ended_at ISO, cost_usd). Returns [[epoch_ms, cumulative], ...]
    starting at (start, 0) and ending at (stop, total). Each hourly point
    sits at the end of its hour (capped at stop).
    """
    by_hour: dict[int, float] = {}
    start_s, stop_s = start.timestamp(), stop.timestamp()
    for ended_at, cost in rows:
        try:
            t = dt.datetime.fromisoformat(ended_at.replace("Z", "+00:00")).timestamp()
        except (ValueError, AttributeError):
            continue
        if t < start_s or t >= stop_s or not cost:
            continue
        h = int(t // 3600)
        by_hour[h] = by_hour.get(h, 0.0) + float(cost)
    pts = [[start_s * 1000, 0.0]]
    cum = 0.0
    for h in sorted(by_hour):
        cum += by_hour[h]
        pts.append([min((h + 1) * 3600, stop_s) * 1000, round(cum, 4)])
    if pts[-1][0] < stop_s * 1000:
        pts.append([stop_s * 1000, round(cum, 4)])
    return pts


def analytics_cumulative_data(
    range_key: str = DEFAULT_RANGE, now: dt.datetime | None = None
) -> dict:
    """Data for the Cumulative tab.

    Month: the previous calendar month in the reader's zone when range_key
    is "last-month", else the current month to date. A cumulative total only
    compares with a monthly subscription line over a calendar month, so
    other ranges fall back to month-to-date.

    Spend counts claude-* wakes only (the models that go through the
    subscription proxy), at the same wake_cost.cost_usd figures as the
    other tabs, by ended_at.
    """
    from agent.lib import subscription_capacity as _sc

    months_back = 1 if range_key == "last-month" else 0
    zone = _zone()
    cache_key = f"{months_back}:{zone}"
    t_now = time.time()
    if now is None:
        cached = _CUMULATIVE_CACHE.get(cache_key)
        if cached and t_now - cached[0] < _CACHE_TTL:
            return cached[1]
    now_dt = now or dt.datetime.now(dt.timezone.utc)
    start, end = _month_bounds(now_dt, months_back, zone)
    stop = min(now_dt, end)
    local_start = start.astimezone(ZoneInfo(zone))
    out: dict = {
        "month_label": local_start.strftime("%B %Y"),
        "month_start_ms": start.timestamp() * 1000,
        "month_end_ms": end.timestamp() * 1000,
        "now_ms": stop.timestamp() * 1000,
        "points": [],
        "total": 0.0,
        "capacity": None,
        "pending": [],
        "error": None,
    }
    state_db = _state_db_path()
    if not state_db.exists():
        out["error"] = "state.db not found"
        return out
    try:
        conn = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
        try:
            rows = conn.execute(
                "SELECT ended_at, cost_usd FROM wake_cost "
                "WHERE cost_usd IS NOT NULL AND primary_model LIKE 'claude-%' "
                "AND ended_at >= ? AND ended_at < ?",
                (_sc.iso(start), _sc.iso(end)),
            ).fetchall()
        finally:
            conn.close()
        out["points"] = cumulative_points(rows, start, stop)
        out["total"] = out["points"][-1][1] if out["points"] else 0.0
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)
        return out
    try:
        # Measurements use the project root's own state.db, never a test DB.
        state = _sc.measure(_ROOT)
        out["capacity"] = state["latest"]
        out["pending"] = state["pending"]
    except Exception as exc:  # noqa: BLE001
        out["capacity_error"] = str(exc)
    if now is None:
        _CUMULATIVE_CACHE[cache_key] = (t_now, out)
    return out
