"""CI KPI trends for the Agent runs page: per repository, one point per day.

"Pass rate today" counts every workflow run since midnight, reruns and runs GitHub refused included, so one bad
hour moves it by tens of points and a rerun until green raises it. These KPIs separate what it mixes:

1. **First-try pass rate** of the gating jobs: each run's first attempt only, jobs refused or broken by the
   machine left out, and so are summary jobs that failed only because a newer push cancelled the jobs
   before them (``repeats.consequence``). Gating jobs are the repository's required checks, else the jobs its release waits for
   (``release.needs`` in ``.github/workflows/ci.yml``), else every job; the page says which.
2. **Infrastructure failures**, counted on their own: jobs GitHub refused before they started (billing or
   spending limit) and jobs the machine broke (runner lost, disk full, artifact storage quota).
3. **Flake rate**: of the gating jobs that failed on a run's first attempt, the share that passed when the
   run was rerun.
4. **Hours the default branch was red**: from a push run whose gating jobs failed to the next push run of
   the same workflow whose gating jobs passed, all workflows together. Scheduled runs are left out.
5. **Learning**: repeat failures with no lesson, lesson classes at the bar without a guard, guards that did
   not hold, from one snapshot of the Repeat mistakes panel per day.

Rates come from summed counts, never from averaged daily rates. Pure functions only (unit-tested): no
network, no writes.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from agntspace.agent_runs.repeats import AFTER_CANCEL, consequence, job_base, summary_names

TREND_DAYS = 14  # arch:deterministic — days drawn in each trend
WEEK_DAYS = 7  # arch:deterministic — the value shown is the last week against the week before
# arch:deterministic — GitHub's text for a job it refused or a machine broke (a job never given a runner counts too)
_INFRASTRUCTURE = re.compile(
    r"job was not started|spending limit|payments have failed|lost communication with the server"
    r"|artifact storage quota|no space left on device",
    re.IGNORECASE,
)
_PASSED = ("success",)  # arch:deterministic — GitHub conclusion vocabulary
# arch:deterministic — runs that test a change to the default branch; scheduled audits check environments, not the branch
_BRANCH_EVENTS = ("push", "merge_group")
_FAILED = ("failure", "timed_out", "startup_failure")  # arch:deterministic — GitHub conclusion vocabulary


def is_infrastructure(job: dict) -> bool:
    """A failed job GitHub refused before it started, or one the machine broke."""
    if job.get("conclusion") not in _FAILED:
        return False
    if not job.get("runner") and not job.get("failed_step"):
        return True  # never given a runner: refused before it started
    return bool(_INFRASTRUCTURE.search(str(job.get("error") or "")))


def gating_of(job_name: Any, workflow: Any, gating: dict | None) -> bool:
    """Does this job gate merging (or releasing)? Without a readable gate every job counts."""
    if not gating or not gating.get("jobs"):
        return True
    if gating.get("workflow") and workflow != gating["workflow"]:
        return False
    names = set(gating["jobs"])
    return str(job_name or "") in names or job_base(job_name) in names


def _counted(jobs: list[dict], workflow: Any, gating: dict | None, summary: dict[str, list[str]] | None = None) -> list[dict]:
    """The gating jobs whose result says something about the change: not refused or broken by the machine, and
    not a summary job that failed only because the jobs before it were cancelled (a newer push superseded the
    run, so nothing was tried)."""
    return [j for j in jobs if gating_of(j.get("name"), workflow, gating) and not is_infrastructure(j)
            and consequence(j, jobs, summary_names(summary, workflow)) != AFTER_CANCEL]


def _first_attempt(run: dict) -> list[dict] | None:
    """The jobs of the run's first attempt, or None when the attempt is not known yet."""
    attempt = run.get("attempt")
    if attempt == 1:
        return run.get("jobs") or []
    if isinstance(attempt, int) and attempt > 1:
        return run.get("first_attempt")
    return None


def _red(run: dict, gating: dict | None, summary: dict[str, list[str]] | None = None) -> bool | None:
    """True when a gating job failed, False when they passed, None when the run holds no gating job."""
    jobs = _counted(run.get("jobs") or [], run.get("name"), gating, summary)
    decided = [j for j in jobs if j.get("conclusion") in _PASSED + _FAILED]
    if not decided:
        return None
    return any(j.get("conclusion") in _FAILED for j in decided)


def _parse(iso: str | None) -> datetime | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None


def red_intervals(runs: list[dict], default_branch: str, gating: dict | None, now: datetime,
                  summary: dict[str, list[str]] | None = None) -> list[tuple[datetime, datetime]]:
    """Periods the default branch was red, merged across workflows.

    Only runs a push (or the merge queue) started count: a scheduled audit that fails on a backend's drift
    says nothing about the branch, and with no push run of its workflow to turn it green it would hold the
    branch red for days (ModelGraphX's nightly Client Compatibility audit, 2026-11-18).
    """
    by_workflow: dict[Any, list[tuple[datetime, datetime, bool]]] = {}
    for run in runs:
        if not default_branch or run.get("branch") != default_branch or run.get("event") not in _BRANCH_EVENTS:
            continue
        red = _red(run, gating, summary)
        finished = _parse(run.get("updated"))
        created = _parse(run.get("created")) or finished
        if red is None or finished is None or created is None:
            continue
        by_workflow.setdefault(run.get("name"), []).append((finished, created, red))
    spans: list[tuple[datetime, datetime]] = []
    for points in by_workflow.values():
        # The branch is what its newest change says: a run of an older commit that finishes late (a rerun of an
        # old failure) does not turn it red again (agntspace, 2026-11-18).
        start: datetime | None = None
        newest: datetime | None = None
        for finished, created, red in sorted(points):
            if newest is not None and created < newest:
                continue
            newest = created
            if red and start is None:
                start = finished
            elif not red and start is not None:
                spans.append((start, finished))
                start = None
        if start is not None:
            spans.append((start, now))
    merged: list[tuple[datetime, datetime]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def _rate(num: int, den: int) -> float | None:
    return num / den if den else None


def compute(
    runs: list[dict],
    *,
    today: date,
    day_of: Callable[[str], str],
    day_bounds: Callable[[str], tuple[datetime, datetime]],
    now: datetime,
    gating: dict | None,
    default_branch: str,
    learning: dict[str, dict] | None = None,
    summary: dict[str, list[str]] | None = None,
    days: int = TREND_DAYS,
) -> dict:
    """One point per local day for the last ``days`` days (oldest first), and last week against the week before.

    ``runs`` are slim runs with ``jobs`` (latest attempt), ``attempt`` and, for reruns, ``first_attempt``.
    ``day_of`` maps an ISO time to the local ``YYYY-MM-DD``; ``day_bounds`` maps a day to its UTC start and end.
    ``learning`` maps a day to that day's Repeat mistakes snapshot.
    ``summary`` maps a workflow name to the summary jobs its file declares (``repeats.summary_jobs_of``), or is
    None when the files were not read and the timing alone decides (``repeats.consequence``).
    """
    window = [(today - timedelta(days=days - 1 - i)).isoformat() for i in range(days)]
    points = {d: {"day": d, "runs": 0, "unknown_attempt": 0, "first_passed": 0, "first_decided": 0,
                  "infrastructure": 0, "failed_first": 0, "flaky": 0, "red_hours": 0.0, "learning": None}
              for d in window}
    covered: list[str] = []
    for run in runs:
        d = day_of(run.get("created") or run.get("updated") or "")
        if d not in points:
            continue
        covered.append(d)
        p = points[d]
        p["runs"] += 1
        workflow = run.get("name")
        seen = list(run.get("jobs") or [])
        if isinstance(run.get("first_attempt"), list):
            seen += run["first_attempt"]
        p["infrastructure"] += sum(1 for j in seen if is_infrastructure(j))
        first = _first_attempt(run)
        if first is None:
            p["unknown_attempt"] += 1
            continue
        counted = _counted(first, workflow, gating, summary)
        p["first_passed"] += sum(1 for j in counted if j.get("conclusion") in _PASSED)
        p["first_decided"] += sum(1 for j in counted if j.get("conclusion") in _PASSED + _FAILED)
        failed = {j.get("name") for j in counted if j.get("conclusion") in _FAILED}
        p["failed_first"] += len(failed)
        if failed and (run.get("attempt") or 1) > 1:
            later = {j.get("name"): j.get("conclusion") for j in run.get("jobs") or []}
            p["flaky"] += sum(1 for name in failed if later.get(name) in _PASSED)
    for a, b in red_intervals(runs, default_branch, gating, now, summary):
        for d in window:
            lo, hi = day_bounds(d)
            overlap = (min(b, hi) - max(a, lo)).total_seconds()
            if overlap > 0:
                points[d]["red_hours"] += overlap / 3600
    for d, snap in (learning or {}).items():
        if d in points:
            points[d]["learning"] = snap
    series = []
    for d in window:
        p = points[d]
        p["red_hours"] = round(min(24.0, p["red_hours"]), 2)
        p["first_try_rate"] = _rate(p["first_passed"], p["first_decided"])
        p["flake_rate"] = _rate(p["flaky"], p["failed_first"])
        series.append(p)

    def week(part: list[dict]) -> dict:
        snaps = [p["learning"] for p in part if p["learning"]]
        last = snaps[-1] if snaps else {}
        return {
            "first_try_rate": _rate(sum(p["first_passed"] for p in part), sum(p["first_decided"] for p in part)),
            "first_decided": sum(p["first_decided"] for p in part),
            "infrastructure": sum(p["infrastructure"] for p in part),
            "flake_rate": _rate(sum(p["flaky"] for p in part), sum(p["failed_first"] for p in part)),
            "failed_first": sum(p["failed_first"] for p in part),
            "red_hours": round(sum(p["red_hours"] for p in part), 1),
            "repeats_without_lesson": last.get("repeats_without_lesson"),
            "classes_without_guard": last.get("classes_without_guard"),
            "guards_not_held": last.get("guards_not_held"),
            "runs": sum(p["runs"] for p in part),
            "unknown_attempt": sum(p["unknown_attempt"] for p in part),
        }

    red_now = any(b >= now for _a, b in red_intervals(runs, default_branch, gating, now, summary))
    return {
        "days": series,
        "week": week(series[-WEEK_DAYS:]),
        "previous_week": week(series[-2 * WEEK_DAYS:-WEEK_DAYS]),
        "covered_from": min(covered) if covered else None,
        "red_now": red_now,
        "gating": {"source": (gating or {}).get("source") or "all jobs",
                   "workflow": (gating or {}).get("workflow"),
                   "jobs": sorted((gating or {}).get("jobs") or [])},
        "default_branch": default_branch,
        "at": now.astimezone(UTC).isoformat(),
    }


def learning_snapshot(repeats: dict | None, lessons: dict | None) -> dict | None:
    """The Repeat mistakes numbers kept once a day for the learning trend (counts only)."""
    if not repeats and not lessons:
        return None
    items = (repeats or {}).get("items") or []
    classes = (lessons or {}).get("classes") or []
    return {
        "repeats": (repeats or {}).get("repeats"),
        # The count over every repeat (``repeats.for_page``); the rows on the page are cut to a dozen.
        "repeats_without_lesson": (
            (repeats or {}).get("without_lesson", sum(1 for i in items if not i.get("recorded"))) if repeats else None
        ),
        # At the bar (three or more lessons) with no guard: nothing named, or only a recorded reason.
        "classes_without_guard": sum(
            1 for c in classes if c.get("status") in ("open", "debt") and (c.get("entries") or 0) >= 3
        ) if lessons else None,
        "guards_not_held": (lessons or {}).get("broken") if lessons else None,
        "tagged": (lessons or {}).get("tagged") if lessons else None,
    }


# The KPIs kept per day (ci_store.ci_kpi_daily) ----------------------------------------------------------

# The counts a stored day holds; every rate is derived from them, never stored on its own.
DAY_COUNTS = ("runs", "unknown_attempt", "first_passed", "first_decided", "infrastructure", "failed_first", "flaky")
DAY_LEARNING = ("repeats_without_lesson", "classes_without_guard", "guards_not_held")


def stored_day(point: dict) -> dict:
    """One computed day (a ``compute`` point) as the flat row that is kept: counts, red hours, learning counts."""
    learning = point.get("learning") or {}
    return {
        "day": point["day"],
        **{k: int(point.get(k) or 0) for k in DAY_COUNTS},
        "red_hours": float(point.get("red_hours") or 0.0),
        **{k: learning.get(k) for k in DAY_LEARNING},
    }


def observed(point: dict, covered_from: str | None) -> bool:
    """Was this day seen? Runs are kept from ``covered_from``; an earlier day with no learning snapshot was
    not observed, and storing its zeros would record a quiet day that never happened."""
    return bool(point.get("learning")) or bool(covered_from and point["day"] >= covered_from)


def history(rows: list[dict]) -> dict:
    """Stored days (oldest first) with their rates, and the whole period from summed counts.

    A day's ``first_try_rate`` or ``flake_rate`` is ``None`` when nothing was decided that day: a gap, not
    0%. The learning numbers of the period are its latest snapshot (they are levels, not flows).
    """
    items = [
        {**r, "first_try_rate": _rate(r["first_passed"], r["first_decided"]),
         "flake_rate": _rate(r["flaky"], r["failed_first"])}
        for r in rows
    ]
    sums = {k: sum(r[k] for r in rows) for k in DAY_COUNTS}
    snaps = [r for r in rows if r.get("repeats_without_lesson") is not None]
    last = snaps[-1] if snaps else {}
    return {
        "items": items,
        "window": {
            "days_recorded": len(rows), **sums,
            "first_try_rate": _rate(sums["first_passed"], sums["first_decided"]),
            "flake_rate": _rate(sums["flaky"], sums["failed_first"]),
            "red_hours": round(sum(r["red_hours"] for r in rows), 1),
            **{k: last.get(k) for k in DAY_LEARNING},
        },
    }
