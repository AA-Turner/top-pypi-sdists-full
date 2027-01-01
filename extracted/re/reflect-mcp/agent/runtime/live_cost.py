# @scry.entry
# id: code.reflect-live-cost~ae3b92f1
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:analytics"
#   - "analytics"
#   - "topic:live-cost"
#   - "live-cost"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Live wake cost attribution module. Two roles: (1) scan all running
#   wakes, parse their transcripts incrementally with a byte-offset
#   cache, return per-track live cost and per-bucket distribution;
#   (2) for completed wakes, distribute their total cost across time
#   buckets using started_at/ended_at linear interpolation instead of
#   piling the entire cost at ended_at. Feeds analytics.py so the 1h,
#   3h, and 24h analytics views show cost where it was actually spent,
#   including wakes still running. Each API call is priced once: the
#   last transcript record per message id wins, so a call that arrives
#   as several content-block records is not counted per record.
#   Records with no message id count per record, keyed by the line's
#   byte offset so they stay distinct across incremental reads. No
#   wake_cost_turn table needed.
#   Also: live cost, running wake, transcript offset cache, per-turn
#   attribution, time bucket, linear interpolation, partial transcript,
#   incremental read, no-double-count, once per API message id, dedupe
#   by message id, last record per id, wake cost overcount, no-id key,
#   noid byte offset, cross-chunk collision.
# rationale: >
#   Without this, analytics 1h/3h views show $0 for running wakes
#   and pile a long wake's whole cost into the last bucket, making
#   short-range views useless for diagnosing live spend.
# applies: >
#   analytics data module, understanding live cost, debugging running
#   wake cost visibility, adding new time-attribution strategies
# seeded_questions:
#   - "how does analytics show running wake cost"
#   - "live cost from running transcripts"
#   - "per-turn time attribution without timestamps"
#   - "transcript incremental read byte offset cache"
#   - "no double counting completed vs running wakes"
# @scry.entry.end
"""Live wake cost attribution for the analytics module.

Two roles:

1. **Running wakes**: Scan all track directories for running wakes
   (via status.yaml ``state: running``), read their transcript.jsonl
   files incrementally with a byte-offset cache so each call only
   parses new bytes, compute cost so far, and distribute it across
   time buckets using linear interpolation between ``started_at`` and
   ``now``.

2. **Completed wakes**: Given a list of raw wake_cost rows (started_at,
   ended_at, assistant_turns, cost_usd, track), distribute each wake's
   cost across time buckets by linear interpolation across its duration.
   This avoids the "pile all cost at ended_at" artifact that makes
   short-range (1h/3h) views misleading.

Neither role requires a ``wake_cost_turn`` table. The in-process offset
cache is ``_OFFSET_CACHE``, keyed by transcript path string.

Usage::

    from agent.runtime.live_cost import (
        get_running_wake_costs,
        distribute_completed_buckets,
        RUNS_CACHE_TTL,
    )

    live = get_running_wake_costs(
        tracks_dir=ROOT / "agent/runtime/tracks",
        wakes_root=ROOT / "agent/runtime/wakes",
        now_utc=datetime.now(timezone.utc),
        bucket_fn=lambda dt: strftime('%Y-%m-%d %H:MM', dt),
    )

    completed_buckets = distribute_completed_buckets(
        rows=[...],  # list of dicts from wake_cost
        bucket_fn=lambda dt: ...,
    )
"""

from __future__ import annotations

import json
import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import yaml  # type: ignore[import]

from agent.runtime.cost_aggregator.pricing import (
    compute_cost_usd,
    long_context_extra_usd,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-process offset cache for incremental transcript reads.
# key  = transcript path as string
# val  = (file_size_at_last_read, {model: {call_key: usage_buckets}}, turns_seen)
# ---------------------------------------------------------------------------
_OFFSET_CACHE: dict[str, tuple[int, dict, int]] = {}
_OFFSET_CACHE_LOCK = threading.Lock()

# Cache for the full running-wake scan result (avoids re-walking every 2s)
_RUNS_RESULT: Optional[dict] = None
_RUNS_RESULT_AT: float = 0.0
RUNS_CACHE_TTL = 10.0  # seconds — fast enough for a live view

# Track-root status.yaml "state: running" indicator
_RUNNING_STATE = "running"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_iso_utc(ts: str) -> Optional[datetime]:
    """Parse an ISO 8601 UTC string to timezone-aware datetime, or None."""
    if not ts:
        return None
    try:
        raw = ts.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _read_status(state_dir: Path) -> dict:
    try:
        return yaml.safe_load((state_dir / "status.yaml").read_text()) or {}
    except Exception:
        return {}


def _derive_wake_id(st: dict, state_dir: Path) -> Optional[str]:
    """Derive a wake id from a status.yaml dict (mirrors app.py _derive_wid)."""
    if st.get("state") != _RUNNING_STATE:
        return None
    wid = str(st.get("wake_id") or "").strip()
    if wid:
        return wid
    # No epoch rebuild: an id carries track and instance, so it cannot be
    # guessed from a timestamp (design.report-back~4b66cf36).
    return None


def _transcript_path(wakes_root: Path, track: str, wake_id: str) -> Optional[Path]:
    """Return path to transcript.jsonl or None if not found."""
    p = wakes_root / track / wake_id / "transcript.jsonl"
    return p if p.is_file() else None


def _normalize_usage(usage: dict) -> dict:
    """Normalize raw usage dict to canonical token bucket keys."""
    cc = int(usage.get("cache_creation_input_tokens") or 0)
    em5 = int(usage.get("ephemeral_5m_input_tokens") or 0)
    em1 = int(usage.get("ephemeral_1h_input_tokens") or 0)
    if not em5 and not em1:
        em5 = cc
    return {
        "input_tokens": int(usage.get("input_tokens") or 0),
        "output_tokens": int(usage.get("output_tokens") or 0),
        "cache_creation_5m_tokens": em5,
        "cache_creation_1h_tokens": em1,
        "cache_read_tokens": int(usage.get("cache_read_input_tokens") or 0),
    }


def _extract_usage_and_model(
    msg: dict,
) -> tuple[Optional[dict], Optional[str], Optional[str]]:
    """Return (usage_dict, model, message_id) from an AssistantMessage line."""
    for key in ("data", "message", None):
        if key is None:
            inner = msg
        else:
            inner = msg.get(key)
            if not isinstance(inner, dict):
                continue
        usage = inner.get("usage")
        model = inner.get("model")
        if isinstance(usage, dict):
            mid = inner.get("message_id") or inner.get("id")
            return (
                usage,
                (model if isinstance(model, str) else None),
                (mid if isinstance(mid, str) and mid else None),
            )
    return None, None, None


def _parse_transcript_from_offset(
    transcript_path: Path,
    start_offset: int,
) -> tuple[int, dict, int]:
    """Parse new bytes from offset; return (new_offset, by_model, new_turns).

    ``by_model`` is ``{model: {call_key: usage_buckets}}`` for the NEW
    lines only; call_key is the API message id (last record per id wins)
    or a unique no-id key. Caller merges with prior cached state.
    """
    by_model: dict = {}
    turns = 0
    new_offset = start_offset

    try:
        file_size = transcript_path.stat().st_size
        if file_size <= start_offset:
            return start_offset, {}, 0

        with transcript_path.open("rb") as fh:
            fh.seek(start_offset)
            for raw in fh:
                new_offset += len(raw)
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except Exception:
                    continue
                if not isinstance(msg, dict):
                    continue
                msg_type = msg.get("type", "")
                if msg_type not in ("AssistantMessage", "assistant"):
                    continue
                usage, model, mid = _extract_usage_and_model(msg)
                if not usage:
                    continue
                model = model or "unknown"
                buckets = _normalize_usage(usage)
                buckets["long_context_extra_usd"] = long_context_extra_usd(
                    model, buckets
                )
                # One API call arrives as several records; price it once,
                # by its last record. Records with no id count per record:
                # their key is the line's byte offset in the file, unique
                # across incremental reads (a per-chunk counter would
                # collide and overwrite the prior chunk's no-id call).
                calls = by_model.setdefault(model, {})
                calls[mid or f"noid-{new_offset - len(raw)}"] = buckets
                turns += 1
    except Exception as exc:
        logger.debug("live_cost: transcript read error %s: %s", transcript_path, exc)

    return new_offset, by_model, turns


def _compute_cost_from_model_usage(by_model: dict) -> Optional[float]:
    """Sum cost across all models and calls; None if any model is unknown.

    ``by_model`` is ``{model: {call_key: usage_buckets}}``; each API call
    is priced once, by its last record's usage.
    """
    total: Optional[float] = 0.0
    for model, calls in by_model.items():
        for usage in calls.values():
            cost = compute_cost_usd(
                model=model,
                input_tokens=usage.get("input_tokens", 0),
                cache_creation_5m_tokens=usage.get("cache_creation_5m_tokens", 0),
                cache_creation_1h_tokens=usage.get("cache_creation_1h_tokens", 0),
                cache_read_tokens=usage.get("cache_read_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            )
            if cost is None:
                total = None
            elif total is not None:
                total += cost + usage.get("long_context_extra_usd", 0.0)
    return total



def transcript_usage(tpath: Path) -> tuple[int, Optional[float]]:
    """(turns, cost in USD so far) of one transcript, read incrementally.

    The byte-offset cache means a later call parses only the lines added
    since the last one. Cost is None when a model's price is not known.
    A wake's transcript holds its last attempt only
    (lesson.wake-transcript-holds-only-the-last-attempt~bc58dfa5).
    """
    cache_key = str(tpath)
    with _OFFSET_CACHE_LOCK:
        cached_offset, cached_by_model, cached_turns = (
            _OFFSET_CACHE.get(cache_key, (0, {}, 0))
        )
    try:
        if tpath.stat().st_size < cached_offset:
            # Rewritten from the start (a new attempt opens it with "w").
            cached_offset, cached_by_model, cached_turns = 0, {}, 0
    except OSError:
        pass
    new_offset, new_by_model, new_turns = _parse_transcript_from_offset(
        tpath, cached_offset
    )
    merged_by_model: dict = {m: dict(c) for m, c in cached_by_model.items()}
    for m, calls in new_by_model.items():
        # A new record for an API id replaces its prior usage (last wins).
        merged_by_model.setdefault(m, {}).update(calls)
    merged_turns = cached_turns + new_turns
    with _OFFSET_CACHE_LOCK:
        _OFFSET_CACHE[cache_key] = (new_offset, merged_by_model, merged_turns)
    return merged_turns, _compute_cost_from_model_usage(merged_by_model)


def running_wakes(tracks_dir: Path, tracks: Optional[set[str]] = None) -> list[dict]:
    """Every running wake: {track, instance, state_dir, wake_id, started_at}.

    Read from each instance's status.yaml (state: running and a wake_id).
    ``tracks`` limits the scan to those track names.
    """
    out: list[dict] = []
    if not tracks_dir.is_dir():
        return out
    names = sorted(tracks) if tracks is not None else sorted(
        p.name for p in tracks_dir.iterdir()
        if p.is_dir() and not p.is_symlink() and not p.name.startswith("."))
    for track in names:
        track_dir = tracks_dir / track
        if not track_dir.is_dir() or (track_dir / "human.flag").exists():
            continue
        state_dirs = [(0, track_dir)]
        inst_root = track_dir / ".instances"
        if inst_root.is_dir():
            state_dirs += [(int(e.name), e) for e in sorted(inst_root.iterdir())
                           if e.is_dir() and e.name.isdigit()]
        for n, state_dir in state_dirs:
            st = _read_status(state_dir)
            wake_id = _derive_wake_id(st, state_dir)
            started = _parse_iso_utc(str(st.get("started_at") or ""))
            if wake_id and started:
                out.append({"track": track, "instance": n, "state_dir": state_dir,
                            "wake_id": wake_id, "started_at": started})
    return out


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_running_wake_costs(
    tracks_dir: Path,
    wakes_root: Path,
    now_utc: Optional[datetime] = None,
    bucket_fn: Optional[Callable[[datetime], str]] = None,
) -> dict:
    """Scan running wakes and return their accumulated cost so far.

    Uses an in-process cache (RUNS_CACHE_TTL = 10s) so callers that
    poll every few seconds don't re-walk the filesystem every time.

    Returns::

        {
          "live_cost_usd": float,     # sum of known live costs
          "live_wake_count": int,     # number of running wakes found
          "by_track": {               # per-track rollup
            "<track>": {
              "cost_usd": float | None,
              "turns": int,
              "started_at": str,      # ISO 8601
            }
          },
          "buckets": {                # bucket -> live cost (if bucket_fn given)
            "<bucket>": float,
          },
          "refresh_ms": float,        # time taken for this call in ms
        }
    """
    global _RUNS_RESULT, _RUNS_RESULT_AT

    now = now_utc or datetime.now(timezone.utc)
    t0 = time.perf_counter()

    # Return cached result if fresh
    with _OFFSET_CACHE_LOCK:
        if _RUNS_RESULT is not None and (time.time() - _RUNS_RESULT_AT) < RUNS_CACHE_TTL:
            return _RUNS_RESULT

    total_live_cost = 0.0
    live_count = 0
    by_track: dict = {}
    all_buckets: dict = {}

    if not tracks_dir.is_dir():
        result = {
            "live_cost_usd": 0.0,
            "live_wake_count": 0,
            "by_track": {},
            "buckets": {},
            "refresh_ms": (time.perf_counter() - t0) * 1000,
        }
        with _OFFSET_CACHE_LOCK:
            _RUNS_RESULT = result
            _RUNS_RESULT_AT = time.time()
        return result

    for track_dir in sorted(tracks_dir.iterdir()):
        if (not track_dir.is_dir() or track_dir.is_symlink()
                or track_dir.name.startswith(".")):
            continue
        track = track_dir.name

        # Skip human tracks
        if (track_dir / "human.flag").exists():
            continue

        # Collect running instances: root + .instances/N
        state_dirs = [track_dir]
        inst_root = track_dir / ".instances"
        if inst_root.is_dir():
            for entry in sorted(inst_root.iterdir()):
                if entry.is_dir() and entry.name.isdigit():
                    state_dirs.append(entry)

        for state_dir in state_dirs:
            st = _read_status(state_dir)
            if st.get("state") != _RUNNING_STATE:
                continue
            wake_id = _derive_wake_id(st, state_dir)
            if not wake_id:
                continue

            started_at_str = str(st.get("started_at") or "")
            started_dt = _parse_iso_utc(started_at_str)
            if not started_dt:
                continue

            tpath = _transcript_path(wakes_root, track, wake_id)
            if tpath is None:
                continue

            merged_turns, cost = transcript_usage(tpath)
            if cost is not None:
                total_live_cost += cost

            live_count += 1
            # Accumulate per-track (may have multiple instances)
            existing = by_track.get(track, {
                "cost_usd": 0.0, "turns": 0, "started_at": started_at_str
            })
            ec = existing["cost_usd"]
            by_track[track] = {
                "cost_usd": (ec + (cost or 0.0)) if (ec is not None and cost is not None) else None,
                "turns": existing["turns"] + merged_turns,
                "started_at": existing["started_at"],
            }

            # Distribute cost across buckets if bucket_fn given
            if bucket_fn is not None and cost is not None and merged_turns > 0:
                elapsed = max((now - started_dt).total_seconds(), 1.0)
                cost_per_turn = cost / merged_turns
                for i in range(merged_turns):
                    frac = (i + 0.5) / merged_turns
                    turn_dt = datetime.fromtimestamp(
                        started_dt.timestamp() + frac * elapsed,
                        tz=timezone.utc,
                    )
                    bucket = bucket_fn(turn_dt)
                    all_buckets[bucket] = all_buckets.get(bucket, 0.0) + cost_per_turn

    refresh_ms = (time.perf_counter() - t0) * 1000
    result = {
        "live_cost_usd": total_live_cost,
        "live_wake_count": live_count,
        "by_track": by_track,
        "buckets": all_buckets,
        "refresh_ms": refresh_ms,
    }
    with _OFFSET_CACHE_LOCK:
        _RUNS_RESULT = result
        _RUNS_RESULT_AT = time.time()
    return result


def distribute_completed_buckets(
    rows: list[dict],
    bucket_fn: Callable[[datetime], str],
) -> dict[str, dict[str, float]]:
    """Distribute completed-wake cost across time buckets by linear interpolation.

    For each row, the wake's cost is distributed evenly across its
    ``assistant_turns``, each attributed to::

        started_at + (i + 0.5) / turns * (ended_at - started_at)

    This avoids piling the entire cost into the ``ended_at`` bucket.

    Args:
        rows: list of dicts with keys:
              ``track``, ``started_at``, ``ended_at``,
              ``assistant_turns``, ``cost_usd``
              (cost_usd=None rows are skipped — unknown model).
        bucket_fn: maps a datetime to a bucket-label string.

    Returns:
        ``{track: {bucket_label: cost_usd}}`` ready to merge into
        per-track ``weekly_cost``.
    """
    result: dict[str, dict[str, float]] = {}

    for row in rows:
        cost = row.get("cost_usd")
        if cost is None:
            continue
        turns = int(row.get("assistant_turns") or 0)
        if turns == 0:
            # No turns: attribute all cost to ended_at bucket
            ended_dt = _parse_iso_utc(str(row.get("ended_at") or ""))
            if ended_dt is None:
                continue
            track = str(row.get("track") or "")
            bucket = bucket_fn(ended_dt)
            result.setdefault(track, {})[bucket] = (
                result.get(track, {}).get(bucket, 0.0) + cost
            )
            continue

        started_dt = _parse_iso_utc(str(row.get("started_at") or ""))
        ended_dt = _parse_iso_utc(str(row.get("ended_at") or ""))
        if started_dt is None or ended_dt is None:
            continue

        track = str(row.get("track") or "")
        duration = max((ended_dt - started_dt).total_seconds(), 1.0)
        cost_per_turn = cost / turns

        track_buckets = result.setdefault(track, {})
        for i in range(turns):
            frac = (i + 0.5) / turns
            turn_dt = datetime.fromtimestamp(
                started_dt.timestamp() + frac * duration,
                tz=timezone.utc,
            )
            bucket = bucket_fn(turn_dt)
            track_buckets[bucket] = track_buckets.get(bucket, 0.0) + cost_per_turn

    return result


def clear_offset_cache() -> None:
    """Evict the in-process offset cache (for testing or after a wake ends)."""
    global _RUNS_RESULT, _RUNS_RESULT_AT
    with _OFFSET_CACHE_LOCK:
        _OFFSET_CACHE.clear()
        _RUNS_RESULT = None
        _RUNS_RESULT_AT = 0.0


__all__ = [
    "RUNS_CACHE_TTL",
    "clear_offset_cache",
    "distribute_completed_buckets",
    "get_running_wake_costs",
]
