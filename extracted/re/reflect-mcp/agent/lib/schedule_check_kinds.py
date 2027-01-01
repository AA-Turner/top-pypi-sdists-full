# @scry.entry
# id: code.schedule-check-kinds~dd555125
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:scheduler"
#   - "scheduler"
#   - "topic:schedule-checks"
#   - "schedule-checks"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The evaluators of the five config check kinds of a schedule's `check`
#   (design design.schedule-checks~0a841a52, section 4.2): path_exists,
#   path_exists_glob, new_files, http_status and no_report_within. Each
#   takes a Check and a Context, reads the box without changing it and
#   returns a Result whose `matched` holds what the message shows.
#   Importing agent.lib.schedule_check registers them. new_files returns
#   the cursor it would store on Result.cursor; cursors_of() collects the
#   cursors of a whole result tree. Context also carries what a `script`
#   check is given (holding track, schedule id and file, last checked and
#   fired times, on_process). Also: evaluator, Context, deadline,
#   cursor, glob, one GET, no redirect, newest report, min_age_s.
# rationale: >
#   A schedule's condition has to be asked of the box in bounded time and
#   without side effects, the same way for the runner and for a manual
#   check.
# applies: >
#   changing what a config check kind passes on, building the check
#   context in a runner or a command, storing a new_files cursor, showing
#   what a check matched
# seeded_questions:
#   - "What does a schedule check's evaluator get and return?"
#   - "How does new_files decide which files are new?"
#   - "schedule check http_status path_exists evaluator"
#   - "new_files cursor mtime_ns paths"
# @scry.entry.end
"""Evaluators for the config kinds of a schedule check.

A path is relative to the project root, or absolute, or starts with ~.
A path check asks the file system whether the path is there; it reads no
content. No evaluator writes anything.
"""

from __future__ import annotations

import glob
import os
import stat
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

from agent.lib.schedule_check import ERROR, PASS, SKIP, Check, Result, register

MAX_MATCHES = 10_000
SHOWN_PATHS = 20
HTTP_TIMEOUT_S = 10.0


@dataclass
class Context:
    """What an evaluator may know about the run.

    `cursors` maps a new_files pattern to the cursor stored for it.
    `now` is the time in seconds since the epoch. `deadline` is a
    time.monotonic() value, or None for no limit. The fields from
    `track` on are what a `script` is given; `on_process` is told the
    process group of each script that starts.
    """

    root: Path
    recipient: str | None = None
    cursors: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    now: float = field(default_factory=time.time)
    deadline: float | None = None
    track: str | None = None  # the track that holds the schedule
    schedule_id: str = ""
    schedule_file: str = ""
    last_checked_at: str = ""
    last_fired_at: str = ""
    on_process: Callable[[int], None] | None = None

    def time_left(self) -> float | None:
        """Seconds before the deadline, or None when there is none."""
        return None if self.deadline is None else self.deadline - time.monotonic()


def cursors_of(result: Result) -> dict[str, Any]:
    """Every new_files cursor in a result and its parts, by pattern."""
    found = dict(result.cursor or {})
    for part in result.parts:
        found.update(cursors_of(part))
    return found


def _iso(mtime: float) -> str:
    return datetime.fromtimestamp(mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _out_of_time(context: Context) -> bool:
    left = context.time_left()
    return left is not None and left <= 0


def _stat(context: Context, path: str) -> os.stat_result | None:
    """The stat of a path, links followed; None when it does not exist."""
    try:
        return os.stat(os.path.join(context.root, os.path.expanduser(path)))
    except (FileNotFoundError, NotADirectoryError):
        return None


def _old_enough(context: Context, info: os.stat_result, min_age_s: int) -> bool:
    return not min_age_s or context.now - info.st_mtime >= min_age_s


def path_exists(check: Check, context: Context) -> Result:
    path = check.params["path"]
    info = _stat(context, path)
    if info is None:
        return Result(SKIP, f"{path} does not exist")
    matched = {"path": path, "mtime": _iso(info.st_mtime)}
    if not _old_enough(context, info, check.params["min_age_s"]):
        return Result(SKIP, f"{path} was modified too recently", matched)
    return Result(PASS, f"{path} exists", matched)


def _matches(context: Context, check: Check) -> list[tuple[str, os.stat_result]]:
    """(path, stat) of every match of the check's pattern that is old enough."""
    pattern = os.path.expanduser(check.params["pattern"])
    seen: set[str] = set()
    found = []
    for path in glob.iglob(pattern, root_dir=context.root, recursive=True):
        if path in seen:
            continue
        seen.add(path)
        if len(seen) > MAX_MATCHES:
            raise ValueError(f"the pattern matches more than {MAX_MATCHES:,} paths")
        if _out_of_time(context):
            raise TimeoutError("the check's time ran out while matching")
        info = _stat(context, path)  # None for a broken link
        if info is not None and _old_enough(context, info, check.params["min_age_s"]):
            found.append((path, info))
    return found


def _listed(paths: list[str]) -> dict[str, Any]:
    return {"paths": paths[:SHOWN_PATHS], "count": len(paths)}


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def path_exists_glob(check: Check, context: Context) -> Result:
    paths = sorted(path for path, _ in _matches(context, check))
    if not paths:
        return Result(SKIP, "no path matches", _listed(paths))
    reason = _count(len(paths), "path matches", "paths match")
    return Result(PASS, reason, _listed(paths))


def new_files(check: Check, context: Context) -> Result:
    """Files newer than the cursor, or as new and not listed in it."""
    pattern = check.params["pattern"]
    cursor = context.cursors.get(pattern) or {}
    last = cursor.get("mtime_ns")
    reported = set(cursor.get("paths") or ())
    new = sorted(
        (info.st_mtime_ns, path)
        for path, info in _matches(context, check)
        if stat.S_ISREG(info.st_mode)
        and (
            last is None
            or info.st_mtime_ns > last
            or (info.st_mtime_ns == last and path not in reported)
        )
    )
    if not new:
        return Result(SKIP, "no new file matches", _listed([]))
    newest = new[-1][0]
    at_newest = {path for mtime, path in new if mtime == newest}
    if newest == last:
        at_newest |= reported
    paths = [path for _, path in new]
    return Result(
        PASS,
        _count(len(paths), "new file matches", "new files match"),
        _listed(paths),
        cursor={pattern: {"mtime_ns": newest, "paths": sorted(at_newest)}},
    )


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None  # the 3xx answer is then raised as it came


def _get(url: str, limit: float) -> tuple[int | None, str]:
    """One GET: (status, "") or (None, why no answer came).

    The request runs in its own thread, so that a slow name lookup or a
    server that trickles its headers cannot hold the caller past `limit`.
    """
    answer: list[tuple[int | None, str]] = []

    def ask() -> None:
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(url, timeout=limit) as response:
                answer.append((response.status, ""))
        except urllib.error.HTTPError as e:
            answer.append((e.code, ""))
            e.close()
        except urllib.error.URLError as e:
            answer.append((None, type(e.reason).__name__))
        except Exception as e:  # a reset, a timeout, a broken status line
            answer.append((None, type(e).__name__))

    thread = threading.Thread(target=ask, daemon=True)
    thread.start()
    thread.join(limit)
    return answer[0] if answer else (None, "TimeoutError")


def http_status(check: Check, context: Context) -> Result:
    expect = check.params["expect"]
    left = context.time_left()
    if left is not None and left <= 0:
        return Result(ERROR, "the check's time ran out before the request")
    limit = HTTP_TIMEOUT_S if left is None else min(HTTP_TIMEOUT_S, left)
    status, why = _get(check.params["url"], limit)
    matched = {"status": status}
    if status is None:
        passed = "none" in expect
        return Result(PASS if passed else SKIP, f"no answer ({why})", matched)
    passed = str(status) in expect or f"{status // 100}xx" in expect
    return Result(PASS if passed else SKIP, f"answered {status}", matched)


_UNITS = {"m": 60, "h": 3600, "d": 86400}


def no_report_within(check: Check, context: Context) -> Result:
    track = check.params["track"] or context.recipient
    if not track:
        return Result(ERROR, "no track to watch: the schedule has no recipient")
    within = check.params["within"]
    reports = context.root / "agent" / "runtime" / "tracks" / track / "reports"
    newest: tuple[float, str] | None = None
    try:
        for entry in os.scandir(reports):
            if entry.name.endswith(".md") and entry.is_file():
                found = (entry.stat().st_mtime, entry.name)
                newest = found if newest is None else max(newest, found)
    except FileNotFoundError:
        pass
    if newest is None:
        return Result(PASS, f"{track} has no report", {"report": None})
    age = context.now - newest[0]
    matched = {"report": newest[1], "age_s": int(age)}
    if age > int(within[:-1]) * _UNITS[within[-1]]:
        return Result(PASS, f"{track} has had no report for {within}", matched)
    return Result(SKIP, f"{track} reported within {within}", matched)


for _evaluator in (path_exists, path_exists_glob, new_files, http_status, no_report_within):
    register(_evaluator.__name__, _evaluator)
