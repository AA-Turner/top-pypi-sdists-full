# @scry.entry
# id: code.dashboard-api-track-schedules~510c8e44
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:schedule-checks", "schedule-checks", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/tracks/{track}/schedules (schedule checks C7,
#   design.schedule-checks~0a841a52 section 10): one row per file in the
#   track's schedule/ folder with its cadence, the sentence of its check,
#   a link per custom script, the last check with its reason as HTML,
#   failing_since, waiting_since, dry run, once and next fire. Built from
#   the records of agent/cli/ops/schedule.py; signed-in users only. Also:
#   schedules api, track schedules section, check state, failing since.
# rationale: >
#   The dashboard had no view of schedules; the originator wants to see
#   what each one waits for.
# applies: >
#   changing what the dashboard shows of a schedule, adding a field to the
#   Schedules section
# seeded_questions:
#   - "Which endpoint gives a track's schedules and their checks?"
#   - "schedules api failing since waiting since"
# implements: ["design.schedule-checks~0a841a52"]
# @scry.entry.end
"""/api/v1/tracks/{track}/schedules."""
from __future__ import annotations

import time
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request
from markdown_it import MarkdownIt
from pydantic import BaseModel

from agent.cli.ops.schedule import _parse_interval, list_schedules
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint
from agent.dashboard.core import tracks as core
from agent.dashboard.core.paths import PATHS
from agent.lib import schedule_check as sc
from agent.lib import schedule_check_run as runner


class ScheduleScript(BaseModel):
    path: str
    href: str | None = None


class ScheduleRow(BaseModel):
    id: str
    href: str | None = None
    recipient: str
    cadence: str
    enabled: bool
    disabled_reason: str | None = None
    once: bool = False
    dry_run: bool = False
    invalid_reason: str | None = None
    sentence: str | None = None
    scripts: list[ScheduleScript] = []
    last_check_at: str | None = None
    last_check_result: str | None = None
    reason_html: str | None = None
    failing_since: str | None = None
    waiting_since: str | None = None
    running: bool = False
    last_fired_at: str | None = None
    next_fire: str | None = None


class ScheduleList(BaseModel):
    items: list[ScheduleRow]


_UNITS = {86400: "day", 3600: "hour", 60: "minute", 1: "second"}


# Inline only, raw HTML and links off: what a check or its script printed.
_INLINE = MarkdownIt("commonmark", {"html": False}).disable(["link", "autolink", "image"])


def cadence(record: dict) -> str:
    """"every 10 minutes" for an interval; a cron line is shown as written."""
    if record.get("cron"):
        return f"cron {record['cron']} (UTC)"
    try:
        secs = int(_parse_interval(str(record.get("interval") or "")).total_seconds())
    except ValueError:
        return str(record.get("interval") or "no cadence")
    for size, name in _UNITS.items():
        if secs and secs % size == 0:
            n = secs // size
            return f"every {name}" if n == 1 else f"every {n} {name}s"
    return f"every {secs} seconds"


def _href(root: Path, path: str) -> str | None:
    """The file page of a path inside the project; None when there is none."""
    try:
        real = (root / path).resolve()
        rel = real.relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return f"/fs/{quote(rel.as_posix())}" if real.is_file() else None


def _script_paths(check: sc.Check) -> list[str]:
    if check.kind == "script":
        return [check.params["path"]]
    return [p for part in check.parts for p in _script_paths(part)]


def _scripts(root: Path, raw: object) -> list[ScheduleScript]:
    if raw is None:
        return []
    try:
        paths = _script_paths(sc.parse(raw))
    except sc.CheckError:
        return []
    return [ScheduleScript(path=p, href=_href(root, p)) for p in dict.fromkeys(paths)]


def row(root: Path, record: dict) -> ScheduleRow:
    reason = record.get("last_check_reason")
    return ScheduleRow(
        id=str(record["id"]),
        href=_href(root, record["path"]),
        recipient=str(record["recipient"]),
        cadence=cadence(record),
        enabled=record["enabled"],
        disabled_reason=_text(record.get("disabled_reason")),
        once=bool(record.get("once")),
        dry_run=record.get("check_mode") == "dry_run",
        invalid_reason=record.get("invalid_reason"),
        sentence=record.get("check_sentence"),
        scripts=_scripts(root, record.get("check")),
        last_check_at=_text(record.get("last_check_at")),
        last_check_result=record.get("last_check_result"),
        reason_html=_INLINE.renderInline(str(reason)) if reason else None,
        failing_since=_text(record.get("failing_since")),
        waiting_since=_text(record.get("waiting_since")),
        running=bool(record.get("runner_alive")),
        last_fired_at=_text(record.get("last_fired_at")),
        # A time of "now" (never fired) is left out: it would move on every read.
        next_fire=record.get("next_fire") if record.get("last_fired_at")
        or record.get("last_check_at") else None,
    )


def _text(value: object) -> str | None:
    """YAML reads an unquoted time as a datetime; the answer holds text."""
    if value is None:
        return None
    iso = getattr(value, "isoformat", None)
    return iso() if iso else str(value)


def _paths(track_dir: Path) -> list[Path]:
    files = sorted((track_dir / "schedule").glob("*.yaml"))
    out = [track_dir / "schedule", *files]
    for f in files:
        try:
            out += [runner.state_file(f, s) for s in (".json", ".claim")]
        except IndexError:  # not in a project's tracks folder: no state
            pass
    return out


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/tracks/{track}/schedules", response_model=ScheduleList,
                operation_id="list_track_schedules",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such track"}})
    def list_track_schedules(request: Request, track: str, _email: str = Depends(require_user)):
        model = core.Tracks(PATHS.root)
        d = model.dirs.get(track)
        if d is None:
            raise ApiError(404, "not_found", "No such track.")

        def read() -> ScheduleList:
            found = list_schedules(track=track, tracks_dir=d.parent)
            return ScheduleList(items=[row(model.root, r) for r in found["schedules"]])

        # The minute bucket: a running check ends with no file change.
        parts = ["track-schedules", track, file_fingerprint(_paths(d)), str(int(time.time() // 60))]
        return conditional_json(request, parts, read)

    return router
