"""Schedule inspection subcommands for the reflect CLI.

Read-only surface over `agent/runtime/tracks/<track>/schedule/<id>.yaml`.
Phase 1 implements list, show, next — see
[agent/cli/ops/schedule.py](/agent/cli/ops/schedule.py) for the core
logic. A write surface (set/delete) is deferred per the Phase 1
directive.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

from .output import OutputMode
from .ops.schedule import (
    check_schedule,
    list_schedules,
    next_schedules,
    show_schedule,
)


# ── Human-mode rendering ──────────────────────────────────────────────────────


_LIST_HEADER = (
    "TRACK                          SCHEDULE-ID                    "
    "CRON/INTERVAL    LAST FIRED           NEXT FIRE"
)
_LIST_SEP = "─" * 110


def _fmt_short(s: Optional[str], width: int) -> str:
    """Truncate-or-pad a string to exactly `width` chars."""
    if s is None:
        return "—".ljust(width)
    s = str(s)
    if len(s) > width:
        return s[: width - 1] + "…"
    return s.ljust(width)


_INVALID = "INVALID"


def _is_invalid(rec: dict) -> bool:
    """True for a record of a file the scheduler refuses."""
    return rec.get("valid") is False


def _file_label(rec: dict) -> str:
    """`<track>/schedule/<file name>` of a record, for a reason line."""
    name = Path(str(rec.get("path") or "")).name or f"{rec.get('id')}.yaml"
    return f"{rec.get('track')}/schedule/{name}"


def _fmt_row(rec: dict) -> str:
    spec = rec.get("cron") or rec.get("interval") or "?"
    last = rec.get("last_fired_at") or "—"
    nxt = _INVALID if _is_invalid(rec) else (rec.get("next_fire") or "—")
    return (
        f"{_fmt_short(rec.get('track'), 30)} "
        f"{_fmt_short(rec.get('id'), 30)} "
        f"{_fmt_short(spec, 16)} "
        f"{_fmt_short(last, 20)} "
        f"{_fmt_short(nxt, 20)}"
    )


def _last_check(rec: dict) -> str:
    """The last result of a record's check, with its time and reason."""
    result = rec.get("last_check_result")
    if not result:
        text = "not checked yet"
    else:
        text = f"{result} at {rec.get('last_check_at')}"
        if rec.get("last_check_reason"):
            text += f" ({rec['last_check_reason']})"
    if rec.get("runner_alive"):
        text += "; running now"
    if rec.get("check_mode") == "dry_run":
        text += "; dry run"
    return text


def _print_list_table(records: list[dict], no_schedule_count: int) -> None:
    if not records:
        print("(no schedules found)")
    else:
        print(_LIST_HEADER)
        print(_LIST_SEP)
        for rec in records:
            line = _fmt_row(rec)
            if not rec.get("enabled", True):
                line = f"{line}  [disabled]"
            print(line)
            if rec.get("check_sentence"):
                print(f"    {rec['check_sentence']}. Last: {_last_check(rec)}")
        refused = [rec for rec in records if _is_invalid(rec)]
        if refused:
            print(
                f"\n{_INVALID}: the scheduler refuses "
                f"{len(refused)} schedule file(s) and will not fire them:"
            )
            for rec in refused:
                print(f"  {_file_label(rec)}: {rec.get('invalid_reason')}")
    if no_schedule_count:
        print(f"\n({no_schedule_count} tracks have no schedule)")


def _print_show_detail(rec: dict, *, raw_yaml: bool = False) -> None:
    if raw_yaml:
        print((rec.get("raw_yaml") or "(no raw YAML available)").rstrip())
        if _is_invalid(rec):
            # stdout stays the file's text; the reason goes to stderr.
            print(
                f"{_INVALID}: {_file_label(rec)}: {rec.get('invalid_reason')}",
                file=sys.stderr,
            )
        return

    spec = rec.get("cron") or rec.get("interval") or "(missing)"
    spec_kind = "cron" if rec.get("cron") else "interval" if rec.get("interval") else "?"
    print(f"track:          {rec.get('track')}")
    print(f"id:             {rec.get('id')}")
    print(f"recipient:      {rec.get('recipient')}")
    print(f"enabled:        {rec.get('enabled')}")
    print(f"{spec_kind}:           {spec}")
    print(f"last_fired_at:  {rec.get('last_fired_at') or '—'}")
    if rec.get("time_since_last_fire"):
        print(f"  (since:       {rec['time_since_last_fire']})")
    if _is_invalid(rec):
        print(f"next_fire:      {_INVALID}")
        print(f"invalid_reason: {rec.get('invalid_reason')}")
        print("  (the scheduler refuses this file and will not fire it)")
    else:
        print(f"next_fire:      {rec.get('next_fire') or '—'}")
        if rec.get("time_until_next_fire"):
            print(f"  (in:          {rec['time_until_next_fire']})")
    if "check" in rec:
        print(f"check:          {rec.get('check_sentence') or _INVALID}")
        print(f"last check:     {_last_check(rec)}")
        print(f"errors in a row: {rec.get('check_errors', 0)}")
        print(f"next check:     {rec.get('next_check') or '—'}")
    desc = rec.get("description") or ""
    if desc:
        print(f"description:    {desc}")
    print(f"path:           {rec.get('path')}")


# ── Command handlers ──────────────────────────────────────────────────────────


def _emit_json(payload: dict) -> int:
    print(json.dumps(payload, indent=2, default=str))
    return 0 if "error" not in payload else 4


def cmd_schedule_list(args) -> None:
    mode = OutputMode(args.output)
    result = list_schedules(track=getattr(args, "track", None))
    if mode == OutputMode.JSON:
        sys.exit(_emit_json(result))
    if "error" in result:
        print(f"error: {result['error']}", file=sys.stderr)
        sys.exit(3)
    _print_list_table(
        result["schedules"],
        len(result.get("tracks_without_schedule", [])),
    )
    sys.exit(0)


def cmd_schedule_show(args) -> None:
    mode = OutputMode(args.output)
    track = args.track
    schedule_id = getattr(args, "schedule_id", None)
    yaml_mode = bool(getattr(args, "yaml", False))
    result = show_schedule(track, schedule_id)
    if mode == OutputMode.JSON:
        sys.exit(_emit_json(result))
    if "error" in result:
        print(f"error: {result['error']}", file=sys.stderr)
        if result.get("available"):
            print(
                "available schedules: " + ", ".join(result["available"]),
                file=sys.stderr,
            )
        sys.exit(3)
    _print_show_detail(result["schedule"], raw_yaml=yaml_mode)
    sys.exit(0)


def cmd_schedule_next(args) -> None:
    mode = OutputMode(args.output)
    limit = getattr(args, "limit", 5) or 5
    result = next_schedules(track=getattr(args, "track", None), limit=limit)
    if mode == OutputMode.JSON:
        sys.exit(_emit_json(result))
    if "error" in result:
        print(f"error: {result['error']}", file=sys.stderr)
        sys.exit(3)
    _print_list_table(result["schedules"], 0)
    if result.get("skipped"):
        print(
            f"\n({result['skipped']} schedules excluded — no computable next-fire)"
        )
    sys.exit(0)


# The exit code of each result of `schedule check`.
_CHECK_EXIT = {"pass": 0, "skip": 99, "error": 1}


def cmd_schedule_check(args) -> None:
    mode = OutputMode(args.output)
    result = check_schedule(args.track, getattr(args, "schedule_id", None))
    if "error" in result:
        if mode == OutputMode.JSON:
            print(json.dumps(result, indent=2))
        else:
            print(f"error: {result['error']}", file=sys.stderr)
        sys.exit(3)
    found = result["check"]
    if mode == OutputMode.JSON:
        print(json.dumps(found, indent=2, default=str))
        sys.exit(_CHECK_EXIT[found["result"]])
    took = found.get("duration_s")
    print(f"check:   {found.get('sentence') or _INVALID}")
    print(f"result:  {found['result']}" + (f" ({took} s)" if took is not None else ""))
    if found.get("reason"):
        print(f"reason:  {found['reason']}")
    if found["matched"]:
        print("matched:")
        for line in found["matched"]:
            print(f"  {line}")
    for failed in found.get("script_errors") or []:
        if str(failed.get("stderr") or "").strip():
            print(f"standard error of {failed.get('script')}:")
            for line in failed["stderr"].rstrip("\n").split("\n"):
                print(f"  {line}")
    sys.exit(_CHECK_EXIT[found["result"]])
