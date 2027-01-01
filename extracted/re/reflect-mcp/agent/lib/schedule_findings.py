# @scry.entry
# id: code.schedule-findings~fc76671d
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:scheduler"
#   - "scheduler"
#   - "topic:doctor"
#   - "doctor"
#   - "topic:schedule-files"
#   - "schedule-files"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The one function that finds schedule files the scheduler will not
#   fire (design design.scheduled-recurring-tasks~664ac68f, DR12 and
#   DR12.1). collect(tracks_dir) loads every <track>/schedule/*.yaml
#   with the scheduler's own loader and returns a Scan: one Finding per
#   problem, with the track, the file, the doctor row
#   (schedule-files, schedule-files-disabled, schedule-recipient,
#   schedule-template, schedule-due-error, schedule-overdue,
#   schedule-check-error for an enabled schedule whose check's last run
#   was an error, read from its schedule-checks state file), FAIL or
#   WARN, the reason in the loader's or the check's words, and whether
#   the dispatcher evaluates the track. reflect doctor's six schedule
#   rows and the dispatcher's schedule message
#   (agent/runtime/schedule_alert.py) are both built from it, so they
#   cannot disagree. Also: schedule findings, refused schedule file,
#   schedule check shared function, _check_schedules, Finding, Scan,
#   SCHEDULE_OVERDUE_SECS, recipient not a track folder, template fails
#   P9 frontmatter, due time error, overdue schedule, CheckFailure,
#   failing schedule check.
# rationale: >
#   Architect request 5c13cf9f (DR12.1) moved the collecting out of
#   doctor's _check_schedules so the dispatcher's per-tick step reads
#   the same rules; a second copy of any rule was ruled out.
# applies: changing a schedule check rule, adding a schedule finding,
#   debugging a doctor schedule row, debugging the dispatcher's
#   schedule message
# seeded_questions:
#   - "Where are the schedule checks of reflect doctor computed?"
#   - "What function do doctor and the dispatcher share for schedule files?"
#   - "schedule findings collect Finding row status"
#   - "SCHEDULE_OVERDUE_SECS"
# @scry.entry.end
"""Find the schedule files the scheduler will not fire, and the checks
that are failing.

``collect(tracks_dir)`` is the one place the rules live.
``agent.cli.doctor._check_schedules`` joins its findings into rows of
text; ``agent.runtime.schedule_alert`` sends the FAIL ones to the track
that holds the file.  Both call ``schedule_findings.collect`` through
the module, so a change here reaches both.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

# A schedule due this long that has not fired is reported, and a file
# must have been as it is for this long before the dispatcher sends a
# message about it.
SCHEDULE_OVERDUE_SECS = 600

FAIL = "FAIL"
WARN = "WARN"

# The row of a schedule whose check could not find out on its last run.
CHECK_ERROR_ROW = "schedule-check-error"

# Rows whose FAIL findings the dispatcher sends to the holding track. In
# all but the last the scheduler skips the file on every tick (or every
# time it is due).
FAIL_ROWS = (
    "schedule-files",
    "schedule-recipient",
    "schedule-template",
    "schedule-due-error",
    CHECK_ERROR_ROW,
)


@dataclass(frozen=True)
class CheckFailure:
    """The record of a check's run of errors, from its state file."""

    since: str         # when the unbroken run of errors began
    checked_at: str    # the last run
    count: int         # errors in a row
    # (script, exit code, captured standard error) of each script part
    scripts: tuple[tuple[str, int | None, str], ...] = ()


@dataclass(frozen=True)
class Finding:
    """One problem with one schedule file."""

    tracks_dir: Path
    track: str
    file: str          # the file's name, e.g. "daily.yaml"
    row: str           # the doctor row it belongs to
    status: str        # FAIL or WARN
    reason: str        # the loader's or the check's own words
    evaluated: bool    # the dispatcher evaluates the track's schedules
    enabled: bool
    last_fired_at: str | None = None
    check_failure: CheckFailure | None = None  # CHECK_ERROR_ROW only

    @property
    def path(self) -> Path:
        return self.tracks_dir / self.track / "schedule" / self.file

    @property
    def shown(self) -> str:
        return f"{self.track}/schedule/{self.file}"


@dataclass
class Scan:
    """What one pass over a tracks folder found."""

    findings: list[Finding] = field(default_factory=list)
    files: int = 0
    tracks_with_files: int = 0


def enabled_on_disk(schedule_file: Path) -> bool:
    """Read ``enabled`` from a schedule file the loader refused.

    The scheduler reads the field as ``schedule.get("enabled", True)``.
    A file with no such field, or one that cannot be read as a mapping,
    counts as enabled.
    """
    try:
        import yaml

        data = yaml.safe_load(schedule_file.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return True
    if not isinstance(data, dict):
        return True
    return bool(data.get("enabled", True))


def _raw_last_fired(schedule_file: Path) -> str | None:
    """``last_fired_at`` of a file the loader refused, read as plain
    YAML, or None when the file has none or cannot be read."""
    try:
        import yaml

        data = yaml.safe_load(schedule_file.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(data, dict) or data.get("last_fired_at") is None:
        return None
    return str(data["last_fired_at"])


def _check_failure(schedule_file: Path) -> tuple[str, CheckFailure] | None:
    """The reason and record of a check whose last run was an error."""
    from agent.lib.schedule_check_run import read_state

    state = read_state(schedule_file)
    if state.get("last_result") != "error":
        return None
    checked = str(state.get("last_checked_at") or "")
    scripts = tuple(
        (str(e.get("script")), e.get("exit_code"), str(e.get("stderr") or ""))
        for e in state.get("last_error") or ()
        if isinstance(e, dict)
    )
    return str(state.get("last_reason") or "no reason was recorded"), CheckFailure(
        since=str(state.get("errors_began") or checked),
        checked_at=checked,
        count=int(state.get("errors_in_a_row") or 1),
        scripts=scripts,
    )


def collect(tracks_dir: Path, *, now: datetime | None = None) -> Scan:
    """Load every ``<track>/schedule/*.yaml`` under ``tracks_dir`` with
    the scheduler's own functions and return what will not fire.

    ``now`` is a naive UTC datetime (default: the clock).  Findings come
    in the order tracks and files sort.  Raises what the folder walk
    raises; callers keep that from stopping them.
    """
    from agent.lib import tick as _tick

    tracks_dir = Path(tracks_dir)
    if now is None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
    cutoff = now - timedelta(seconds=SCHEDULE_OVERDUE_SECS)
    scan = Scan()

    track_dirs = []
    if tracks_dir.is_dir():
        track_dirs = [
            td for td in sorted(tracks_dir.iterdir())
            if td.is_dir() and not td.is_symlink() and not td.name.startswith(".")
        ]
    for td in track_dirs:
        schedule_files = sorted((td / "schedule").glob("*.yaml"))
        if schedule_files:
            scan.tracks_with_files += 1
        evaluated = _tick._schedules_evaluated(td)
        for sf in schedule_files:
            scan.files += 1

            def add(row, status, reason, enabled, last=None, _sf=sf,
                    failure=None):
                scan.findings.append(Finding(
                    tracks_dir=tracks_dir, track=td.name, file=_sf.name,
                    row=row, status=status, reason=reason,
                    evaluated=evaluated, enabled=enabled, last_fired_at=last,
                    check_failure=failure,
                ))

            try:
                schedule = _tick._load_and_validate_schedule(sf)
            except _tick.ScheduleError as exc:
                last = _raw_last_fired(sf)
                if enabled_on_disk(sf):
                    add("schedule-files", FAIL, str(exc), True, last)
                else:
                    add("schedule-files-disabled", WARN, str(exc), False, last)
                continue

            enabled = bool(schedule.get("enabled", True))
            last = schedule.get("last_fired_at")
            last = None if last is None else str(last)
            on_off = FAIL if enabled else WARN
            recipient = schedule.get("recipient")
            try:
                recipient_ok = (tracks_dir / str(recipient)).is_dir()
            except (OSError, ValueError):
                recipient_ok = False
            if not recipient_ok:
                add("schedule-recipient", on_off,
                    f"recipient '{recipient}' is not a track folder",
                    enabled, last)

            # The message, made the way the scheduler makes it at fire
            # time.  None: it fails the frontmatter validation.
            try:
                template_ok = _tick._scheduled_message(schedule, now) is not None
                why = "the message fails the P9 frontmatter validation"
            except Exception as exc:  # noqa: BLE001
                template_ok = False
                why = f"the message cannot be made: {exc}"
            if not template_ok:
                add("schedule-template", on_off, why, enabled, last)

            if not enabled:
                continue  # the scheduler does not look further either

            if "check" in schedule:
                failed = _check_failure(sf)
                if failed is not None:
                    add(CHECK_ERROR_ROW, FAIL, failed[0], True, last,
                        failure=failed[1])

            try:
                written = datetime.fromtimestamp(
                    sf.stat().st_mtime, timezone.utc
                ).replace(tzinfo=None)
                # Same anchor as _fire_scheduled_tasks: a schedule that
                # has never fired counts from the file's last write.
                seen = schedule
                if "check" in schedule:
                    from agent.lib.schedule_check_run import effective_last_run

                    seen = {**schedule, "last_fired_at":
                            effective_last_run(sf, schedule)}
                created_at = written if seen.get("last_fired_at") is None else None
                was_due = _tick._is_due(seen, cutoff, created_at=created_at)
            except Exception as exc:  # noqa: BLE001
                add("schedule-due-error", FAIL, str(exc), True, last)
                continue
            # "written <= cutoff": the file has been as it is for the
            # whole time, so a schedule switched on or written a minute
            # ago is not reported.  A schedule already listed for its
            # recipient or its template is not listed a second time.
            if (was_due and written <= cutoff and evaluated
                    and recipient_ok and template_ok):
                fired = f"last fired {last}" if last is not None else "never fired"
                add("schedule-overdue", WARN, fired, True, last)
    return scan
