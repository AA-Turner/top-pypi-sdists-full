"""Schedule inspection operations — list, show, next, check.

A record of a schedule with a `check` also holds the check, its
sentence and kinds, the last result with its time and reason, whether a
runner is alive, the error count and the next check time.
`check_schedule` evaluates a check now and writes nothing.

Read-only surface over `agent/runtime/tracks/<track>/schedule/<id>.yaml`
files. Mirrors the firing logic in [agent/lib/tick.py](/agent/lib/tick.py)
for next-fire calculation, but does NOT fire or modify any schedule.

Whether a file is valid is not decided here. Every record asks the
scheduler's own function, `agent.lib.tick._load_and_validate_schedule`,
so this surface and the scheduler cannot disagree: a file the scheduler
refuses on every tick is a record with `valid: false`, the function's
message in `invalid_reason`, and no next fire time.

Phase 1 ships read-only: a write surface (set/delete) is a separate
future directive once demand emerges. Schedule YAML files stay
hand-edited or maintained by the YAML emitter in
[agent/lib/yaml_io.py](/agent/lib/yaml_io.py).

CLI surface lives in [agent/cli/schedule.py](/agent/cli/schedule.py);
the MCP surface mirrors the same shape in
[agent/mcp/server.py](/agent/mcp/server.py).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import yaml

from agent.cli.ops.root import resolve_project_root
from agent.lib import tick as _tick


# ── Path helpers ──────────────────────────────────────────────────────────────


def _tracks_dir(tracks_dir: Optional[Path] = None) -> Path:
    """Resolve the tracks directory (override-friendly for tests)."""
    if tracks_dir is not None:
        return tracks_dir
    return resolve_project_root() / "agent" / "runtime" / "tracks"


# ── Interval parsing (mirrors tick.py for cross-process consistency) ─────────


def _parse_interval(s: str) -> timedelta:
    """Parse interval strings like '7d', '24h', '15m', '600s'.

    Mirrors `agent.lib.tick._parse_interval` semantics. Local copy keeps
    this module independent of tick.py for use in environments where
    croniter (a tick.py transitive dep) isn't installed.
    """
    s = s.strip().lower()
    if not s:
        raise ValueError("empty interval string")
    unit = s[-1]
    try:
        value = int(s[:-1])
    except ValueError as e:
        raise ValueError(f"invalid interval '{s}'") from e
    if unit == "s":
        return timedelta(seconds=value)
    if unit == "m":
        return timedelta(minutes=value)
    if unit == "h":
        return timedelta(hours=value)
    if unit == "d":
        return timedelta(days=value)
    raise ValueError(f"unknown interval unit '{unit}' in '{s}'")


def _humanize_delta(seconds: int) -> str:
    """Human-friendly delta. Negative = past, positive = future."""
    abs_s = abs(seconds)
    if abs_s < 60:
        body = f"{abs_s}s"
    elif abs_s < 3600:
        body = f"{abs_s // 60}m"
    elif abs_s < 86400:
        h = abs_s // 3600
        m = (abs_s % 3600) // 60
        body = f"{h}h {m}m" if m else f"{h}h"
    else:
        d = abs_s // 86400
        h = (abs_s % 86400) // 3600
        body = f"{d}d {h}h" if h else f"{d}d"
    return f"{body} ago" if seconds < 0 else f"in {body}"


# ── Core: load + enrich one schedule ──────────────────────────────────────────


def _parse_iso(s: str) -> Optional[datetime]:
    """Parse ISO 8601 timestamp; return None on failure."""
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).rstrip("Z").replace("+00:00", ""))
    except (ValueError, TypeError):
        return None


def _compute_next_fire(schedule: dict, *, now: Optional[datetime] = None) -> Optional[datetime]:
    """Compute the next scheduled fire time (naive UTC) or None if unknown."""
    if now is None:
        now = datetime.utcnow()

    last_dt = _parse_iso(schedule.get("last_fired_at", ""))

    if "cron" in schedule:
        try:
            from croniter import croniter
        except ImportError:
            return None
        anchor = last_dt or now
        try:
            cron = croniter(str(schedule["cron"]), anchor)
            return cron.get_next(datetime)
        except (ValueError, KeyError):
            return None

    if "interval" in schedule:
        try:
            delta = _parse_interval(str(schedule["interval"]))
        except ValueError:
            return None
        if last_dt is None:
            return now  # never fired → due now
        return last_dt + delta

    return None


def _scheduler_verdict(schedule_file: Path) -> tuple[Optional[dict], Optional[str]]:
    """Ask the scheduler whether it accepts this file.

    Returns ``(data, None)`` for a file the scheduler loads, and
    ``(None, reason)`` for one it refuses, where ``reason`` is the
    message of the ``ScheduleError`` it raises. The function is looked
    up on the module at each call, so a rule added to
    ``agent.lib.tick._load_and_validate_schedule`` changes the records
    here with no other change. No rule is repeated in this module.
    """
    try:
        return _tick._load_and_validate_schedule(schedule_file), None
    except _tick.ScheduleError as e:
        return None, str(e)


def _load_schedule_file(schedule_file: Path) -> Optional[dict]:
    """Load a schedule YAML file, returning None if unparseable.

    Checks nothing. It only reads the fields shown for a file the
    scheduler refuses (its id, spec and last fire time).
    """
    try:
        data = yaml.safe_load(schedule_file.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def _enrich(track: str, schedule_file: Path, *, now: Optional[datetime] = None) -> dict:
    """Build the structured schedule record (raw fields + computed fields).

    Every file gets a record. A file the scheduler refuses (see
    ``_scheduler_verdict``) has ``valid: false``, the scheduler's message
    in ``invalid_reason``, and null ``next_fire`` and
    ``time_until_next_fire``: the scheduler will not fire it, so it has
    no next fire time. Its other fields are read from the file where the
    file can be read as a mapping; a file that cannot (not YAML, or not
    a mapping) has its file name's stem as ``id``.
    """
    data, invalid_reason = _scheduler_verdict(schedule_file)
    valid = invalid_reason is None
    if data is None:
        data = _load_schedule_file(schedule_file) or {}

    if now is None:
        now = datetime.utcnow()

    last_dt = _parse_iso(data.get("last_fired_at", ""))
    # A checked schedule is due from its last check, not only its last
    # message (design.schedule-checks~0a841a52, section 7).
    seen = data
    if valid and "check" in data:
        from agent.lib.schedule_check_run import effective_last_run

        seen = {**data, "last_fired_at": effective_last_run(schedule_file, data)}
    next_dt = _compute_next_fire(seen, now=now) if valid else None

    desc_full = str(data.get("description", "") or "").strip()
    desc_short = desc_full.split("\n")[0]
    if len(desc_short) > 80:
        desc_short = desc_short[:77] + "..."

    record: dict = {
        "track": track,
        "id": data.get("id", schedule_file.stem),
        "path": str(schedule_file),
        "recipient": data.get("recipient", track),
        "enabled": bool(data.get("enabled", True)),
        "cron": data.get("cron"),
        "interval": data.get("interval"),
        "last_fired_at": data.get("last_fired_at"),
        "description": desc_short,
        "description_full": desc_full,
        "valid": valid,
        "invalid_reason": invalid_reason,
        "next_fire": (
            next_dt.strftime("%Y-%m-%dT%H:%M:%SZ") if next_dt else None
        ),
        "time_since_last_fire": (
            _humanize_delta(int((last_dt - now).total_seconds()))
            if last_dt is not None else None
        ),
        "time_until_next_fire": (
            _humanize_delta(int((next_dt - now).total_seconds()))
            if next_dt is not None else None
        ),
    }
    if "check" in data:
        record.update(_check_fields(data, schedule_file, record))
    return record


# ── Checks (design.schedule-checks~0a841a52, section 10) ─────────────────────


def _check_fields(data: dict, schedule_file: Path, record: dict) -> dict:
    """What a record of a schedule with a check also holds. Read from the
    file and its state file; nothing is run or written."""
    from agent.lib import schedule_check as sc
    from agent.lib import schedule_check_run as runner

    try:
        check = sc.parse(data["check"])
        sentence = sc.describe(check, recipient=record["recipient"])
        kinds = sorted(check.kinds())
    except sc.CheckError:
        sentence, kinds = None, []  # invalid_reason says why
    if sentence and data.get("notify") == "originator":
        sentence += "; a pass sends the originator a push and an email, no wake"
    try:
        state = runner.read_state(schedule_file)
        alive = runner.runner_alive(schedule_file)
    except IndexError:  # not in a project's tracks folder: no state
        state, alive = {}, False
    return {
        "check": data["check"],
        "check_sentence": sentence,
        "check_kinds": kinds,
        "check_mode": data.get("check_mode", "enforce"),
        "once": data.get("once", False),
        "fire_on": data.get("fire_on", "pass"),
        "last_check_result": state.get("last_result"),
        "last_check_at": state.get("last_checked_at"),
        "last_check_reason": state.get("last_reason"),
        "check_errors": state.get("errors_in_a_row", 0),
        "runner_alive": alive,
        "next_check": record["next_fire"],
        "failing_since": (state.get("errors_began")
                          if state.get("errors_in_a_row") else None),
        "waiting_since": (data.get("last_fired_at")
                          or _first_checked_at(schedule_file)),
        "disabled_reason": data.get("disabled_reason"),
    }


def _first_checked_at(schedule_file: Path) -> Optional[str]:
    """The time of the first recorded run; None when there is none."""
    from agent.lib import schedule_check_run as runner

    try:
        path = runner.state_file(schedule_file, ".runs.jsonl")
        with path.open(encoding="utf-8") as fh:
            return str(json.loads(fh.readline())["at"])
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def check_schedule(
    track: str,
    schedule_id: Optional[str] = None,
    *,
    tracks_dir: Optional[Path] = None,
) -> dict:
    """Run one schedule's check now, in the foreground.

    Writes no state, moves no cursor and sends nothing. Returns
    ``{"check": {...}}`` with ``result`` pass, skip or error, or
    ``{"error": str}`` when there is no such schedule or it has no check.
    A file the scheduler refuses is a result of ``error``.
    """
    found = show_schedule(track, schedule_id, tracks_dir=tracks_dir)
    if "error" in found:
        return found
    record = found["schedule"]
    if "check" not in record:
        if record["valid"]:
            return {"error": f"schedule '{record['id']}' of track '{track}' "
                             "has no check"}
    base = {
        "track": track,
        "id": record["id"],
        "path": record["path"],
        "sentence": record.get("check_sentence"),
    }
    if not record["valid"]:
        return {"check": {**base, "result": "error",
                          "reason": record["invalid_reason"],
                          "duration_s": None, "matched": [],
                          "script_errors": []}}
    from agent.lib.schedule_check_run import evaluate_now

    return {"check": {**base, **evaluate_now(Path(record["path"]))}}


# ── Public surface ────────────────────────────────────────────────────────────


def list_schedules(
    *,
    track: Optional[str] = None,
    tracks_dir: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> dict:
    """Enumerate all schedules across tracks (or filtered to one track).

    Returns:
      {
        "schedules": [record, ...],
        "tracks_without_schedule": [name, ...],
        "tracks_scanned": int,
      }
    """
    td = _tracks_dir(tracks_dir)
    if not td.exists():
        return {"schedules": [], "tracks_without_schedule": [], "tracks_scanned": 0}

    if track is not None:
        track_dirs = [td / track]
        if not track_dirs[0].exists():
            return {
                "schedules": [],
                "tracks_without_schedule": [],
                "tracks_scanned": 0,
                "error": f"track '{track}' not found",
            }
    else:
        track_dirs = sorted(
            (p for p in td.iterdir() if p.is_dir() and not p.name.startswith(".")),
            key=lambda p: p.name,
        )

    schedules: list[dict] = []
    no_schedule: list[str] = []
    scanned = 0

    for tdir in track_dirs:
        scanned += 1
        sdir = tdir / "schedule"
        if not sdir.is_dir():
            no_schedule.append(tdir.name)
            continue
        files = sorted(sdir.glob("*.yaml"))
        if not files:
            no_schedule.append(tdir.name)
            continue
        for sf in files:
            schedules.append(_enrich(tdir.name, sf, now=now))

    return {
        "schedules": schedules,
        "tracks_without_schedule": no_schedule,
        "tracks_scanned": scanned,
    }


def show_schedule(
    track: str,
    schedule_id: Optional[str] = None,
    *,
    tracks_dir: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> dict:
    """Show a single schedule's detail record.

    If schedule_id is omitted and the track has exactly one schedule,
    return that one. If multiple, return an error with the available IDs.

    ``schedule_id`` names the file (``<schedule_id>.yaml``). When no file
    has that name, it is matched against the ``id`` written inside the
    track's files, and taken when exactly one file holds it. That is the
    id ``list_schedules`` shows for a file refused because its id and its
    file name differ, so the id read from the list finds the file.

    A file the scheduler refuses is returned as a record with
    ``valid: false`` and ``invalid_reason``; it is not an error.

    Returns:
      {"schedule": record}  on success
      {"error": str, ...}   on failure
    """
    td = _tracks_dir(tracks_dir)
    tdir = td / track
    if not tdir.exists():
        return {"error": f"track '{track}' not found"}
    sdir = tdir / "schedule"
    if not sdir.is_dir():
        return {"error": f"track '{track}' has no schedule directory"}

    files = sorted(sdir.glob("*.yaml"))
    if not files:
        return {"error": f"track '{track}' has no schedule files"}

    if schedule_id is None:
        if len(files) == 1:
            sf = files[0]
        else:
            ids = [f.stem for f in files]
            return {
                "error": f"track '{track}' has {len(files)} schedules; specify one of: {', '.join(ids)}",
                "available": ids,
            }
    else:
        sf = sdir / f"{schedule_id}.yaml"
        if not sf.exists():
            by_inner_id = [
                f for f in files
                if (_load_schedule_file(f) or {}).get("id") == schedule_id
            ]
            if len(by_inner_id) == 1:
                sf = by_inner_id[0]
            else:
                ids = [f.stem for f in files]
                return {
                    "error": f"schedule '{schedule_id}' not found for track '{track}'",
                    "available": ids,
                }

    rec = _enrich(track, sf, now=now)

    # Include raw YAML text for --yaml mode callers
    try:
        rec["raw_yaml"] = sf.read_text(encoding="utf-8")
    except OSError:
        rec["raw_yaml"] = None
    return {"schedule": rec}


def next_schedules(
    *,
    track: Optional[str] = None,
    limit: int = 5,
    tracks_dir: Optional[Path] = None,
    now: Optional[datetime] = None,
) -> dict:
    """Return the top-N schedules sorted by next-fire ascending.

    Schedules with no computable next_fire (a file the scheduler refuses,
    cron when croniter is missing) are excluded from the sort but counted
    in the `skipped` field of the response.

    Returns:
      {
        "schedules": [record, ...],  # at most `limit` entries
        "skipped": int,              # count of un-rankable schedules
      }
    """
    listing = list_schedules(track=track, tracks_dir=tracks_dir, now=now)
    if "error" in listing:
        return listing
    rankable = [s for s in listing["schedules"] if s.get("next_fire")]
    skipped = len(listing["schedules"]) - len(rankable)
    rankable.sort(key=lambda s: s["next_fire"])
    return {
        "schedules": rankable[:limit],
        "skipped": skipped,
        "tracks_scanned": listing.get("tracks_scanned", 0),
    }
