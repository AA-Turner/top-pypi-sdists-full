"""Signal check + lock acquisition for wake dispatch.

Used by both bin/reflect-tick (single-track legacy path) and
bin/reflect-dispatch (multi-track Phase 2 path). Same logic, different
scope (one track vs all tracks).

CLI usage:
    python -m agent.lib.tick fire-if-signal <track>

Exits 0 always (silence means no signal or lock already held). If signal is
positive and the lock is acquired, exec's reflect-wake with REFLECT_TRACK set;
that process inherits the lock and it releases on exit.
"""
from __future__ import annotations

import fcntl
import logging
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

from agent.lib.root import resolve_project_root as _resolve_project_root
from agent.lib.scry_path import resolve_heartbeat_log as _resolve_heartbeat_log

PROJECT_ROOT = _resolve_project_root()


def _exec_reflect_wake() -> None:
    """exec() into reflect-wake, replacing the current process.

    Prefers the ``reflect-wake`` console script installed beside
    ``sys.executable`` — this works when reflect-mcp was installed with
    ``uv tool install`` and there is no pyproject.toml in the user's project
    (so ``uv run reflect-wake`` would fail with "no project found").

    Falls back to ``uv run reflect-wake`` for source-checkout development
    environments where the editable install is managed by uv.
    """
    # Marks a wake the dispatcher started: the load pause stops only
    # those (code.dispatch-load-pause~8288430c).  exec keeps the pid, so
    # an inherited value never matches a wake started another way.
    os.environ["REFLECT_DISPATCHED_PID"] = str(os.getpid())
    sibling = Path(sys.executable).parent / "reflect-wake"
    if sibling.is_file():
        os.execvp(str(sibling), [str(sibling)])
    else:
        os.execvp("uv", ["uv", "run", "reflect-wake"])


def _effective_project_root() -> Path:
    """Return the project root, honouring REFLECT_PROJECT_ROOT env override.

    When the dispatcher fires a project-nested track (a track that lives inside
    a linked project's agent/runtime/tracks/), it exports REFLECT_PROJECT_ROOT
    pointing at that project's root directory. This allows tick.py to find the
    track directory, lock file, and timestamps in the correct project root rather
    than the orchestrator root. (DR18.1)
    """
    env_root = os.environ.get("REFLECT_PROJECT_ROOT")
    if env_root:
        return Path(env_root).resolve()
    return PROJECT_ROOT


@dataclass
class TrackSignal:
    track: str
    should_fire: bool
    reason: str  # human-readable; empty if should_fire is False
    next_wake_by: int | None  # unix ts, if set


def check_track_signal(track: str = "main") -> TrackSignal:
    """Determine whether the given track should fire a wake right now.

    Replicates the existing reflect-dispatch bash logic but parameterized
    by track:
    - Track's own next-wake-by timestamp elapsed
    - Track's per-track inbox: count + newest-mtime vs last-wake-START
    - Track's sibling followup/ dir: pending followup files (P9)
    - For main only: dialogue.md / wake.md mtime > last-wake (end),
      agent/inbox/from-originator: count + newest-mtime vs last-wake-START
      (legacy inbound surface; root-level .md files are reserved for
      outbound drafts and do NOT fire — narrowed 2026-05-20 to stop
      outbound-drift noop-loops)

    Uses last-wake-start.timestamp (written at the top of _run_wake) for
    inbox checks rather than last-wake.timestamp (written at the end).
    This prevents messages dropped mid-wake from being silently missed:
    their mtime > wake-start time, so the next signal check fires. The
    mtime-only approach compared against wake-end, which was always >=
    the dropped file's mtime, so the signal returned false.

    Returns a TrackSignal with should_fire=True and a reason string when
    the track should wake, or should_fire=False otherwise.
    """
    root = _effective_project_root()
    track_dir = root / "agent" / "runtime" / "tracks" / track
    last_wake_path = track_dir / "last-wake.timestamp"
    last_wake_start_path = track_dir / "last-wake-start.timestamp"
    next_wake_path = track_dir / "next-wake-by.timestamp"

    last_wake = _read_int(last_wake_path, default=0)
    # Default 0: if no start timestamp exists yet, treat all unread files as new.
    last_wake_start = _read_int(last_wake_start_path, default=0)
    now = int(time.time())

    # Self-scheduled next-wake-by signal
    next_wake = _read_int(next_wake_path)
    if next_wake is not None and next_wake > 0 and now >= next_wake:
        return TrackSignal(
            track, True,
            f"self-scheduled (next-wake-by @ {next_wake})",
            next_wake,
        )

    # Per-track inbox: count + newest-mtime vs last-wake-START (P9: unified inbox)
    track_inbox = track_dir / "inbox"
    sig = _inbox_signal(track_inbox, last_wake_start)
    if sig:
        return TrackSignal(track, True, sig, next_wake)

    # P9: sibling followup/ directory (tracks/{track}/followup/)
    followup_dir = track_dir / "followup"
    if followup_dir.is_dir():
        pending = [
            f for f in followup_dir.iterdir()
            if f.is_file() and f.suffix == ".md" and not f.name.startswith(".")
        ]
        # Exclude .completed/ entries
        completed_dir = followup_dir / ".completed"
        if completed_dir.is_dir():
            completed_names = {p.name for p in completed_dir.glob("*.md") if p.is_file()}
            pending = [f for f in pending if f.name not in completed_names]
        if pending:
            newest_mtime = max(int(f.stat().st_mtime) for f in pending)
            if newest_mtime > last_wake_start:
                return TrackSignal(
                    track, True,
                    f"{len(pending)} pending followup(s) (newest @ {newest_mtime})",
                    next_wake,
                )

    # Identity-router signals — main only
    if track == "main":
        # dialogue.md / wake.md: mtime-only (not inbox files, no count semantic)
        for shared in ("dialogue.md", "wake.md"):
            p = root / shared
            if p.is_file() and _mtime(p) > last_wake:
                return TrackSignal(
                    track, True,
                    f"{shared} newer than last wake",
                    next_wake,
                )
        # Legacy inbound surface: agent/inbox/from-originator/ only.
        # Root-level .md is reserved for outbound drafts (`from: main,
        # to: originator`) and must NOT fire main — that caused a
        # noop-loop when outbound drifted to root. P9 inbound canonical
        # path is tracks/main/inbox/; this narrow check preserves the
        # pre-P9 from-originator/ legacy path that briefing.py still
        # surfaces.
        legacy_originator_inbox = root / "agent" / "inbox" / "from-originator"
        sig = _inbox_signal(legacy_originator_inbox, last_wake_start)
        if sig:
            return TrackSignal(track, True, sig, next_wake)

    return TrackSignal(track, False, "", next_wake)


def _inbox_signal(inbox: Path, last_wake_start: int) -> str:
    """Check for unread inbox files newer than last_wake_start.

    Returns a human-readable reason string if signal is positive, or
    empty string if no signal.

    Scans:
      inbox/*.md — P9 unified mailbox (direct files only, not subdirs)

    Robust against two failure modes:
    - Mid-wake drop: file mtime > last_wake_start → fires next tick.
    - Persistent unconsumed file: file mtime < last_wake_start → no loop.
    """
    if not inbox.is_dir():
        return ""

    # P9 unified: .md files directly in inbox/ (not in subdirs). An
    # unfinished file (empty, or a frontmatter block still open) is not a
    # message yet and is no signal: code.inbox-ready~0ddd71d9.
    from agent.runtime.inbox_ready import is_unfinished as _is_unfinished
    unread: list[Path] = [
        p for p in inbox.iterdir()
        if p.suffix == ".md" and p.is_file() and not _is_unfinished(p)
    ]

    if not unread:
        return ""
    newest_mtime = max(int(p.stat().st_mtime) for p in unread)
    if newest_mtime > last_wake_start:
        return f"{len(unread)} unread inbox file(s) (newest @ {newest_mtime})"
    return ""


def _read_int(p: Path, default=None) -> int | None:
    """Read an integer from a file, returning default if absent or unparseable."""
    if not p.exists():
        return default
    try:
        return int(p.read_text().strip())
    except ValueError:
        return default


def _mtime(p: Path) -> int:
    """Return the mtime of a path in seconds, or 0 if not found."""
    try:
        return int(p.stat().st_mtime)
    except FileNotFoundError:
        return 0


def _is_pid_alive(pid: int) -> bool:
    """Return True if the process with `pid` is currently running.

    To ask if something is alive is to ask if it still
    changes the world by being in it. Signal zero changes
    nothing — it only asks. The asking is enough.
    """
    try:
        os.kill(pid, 0)  # signal 0 = check only
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists but owned by different user
    except Exception:
        return False


def _instance_lock_path(root: Path, track: str, instance_n: int = 0) -> Path:
    """Return the wake.lock path for a track + instance combination.

    n=0: tracks/{track}/wake.lock (unchanged, backward-compatible)
    n>=1: tracks/{track}/.instances/{n}/wake.lock
    (design.synthetic-track-instances~e05399ab §Q1)
    """
    track_dir = root / "agent" / "runtime" / "tracks" / track
    if instance_n >= 1:
        return track_dir / ".instances" / str(instance_n) / "wake.lock"
    return track_dir / "wake.lock"


def acquire_track_lock(track: str, instance_n: int = 0):
    """Return an open file descriptor with flock held, or None if held elsewhere.

    Two-layer check:
    1. PID file (wake.lock): written by wake.py at startup. If it names a
       live process, the holder is running. If it names a dead process,
       the wake was killed: the lock is removed, the holder's crash wait
       starts (agent/runtime/lib/crash_wait.py) and None is returned, so
       the run that removes a dead lock starts no wake.  A lock that
       names no process (empty, unreadable) is not a death: it is
       removed and the call goes on.
    2. flock: race-window guard for concurrent tick.py instances.

    fire_if_signal_cli looks at the lock itself before it gets here
    (_crash_wait_skip), so layer 1 meets a dead lock only when the wake
    died between that look and this call.  If another reader (the
    routing pass, a track listing) removed that dead lock in between,
    there is no lock left and only the mark tells: layer 1 asks for the
    wait in that case too and returns None inside it.

    For synthetic instances (n>=1), the lock lives at
    tracks/{track}/.instances/{n}/wake.lock.
    """
    root = _effective_project_root()
    lockfile = _instance_lock_path(root, track, instance_n)
    lockfile.parent.mkdir(parents=True, exist_ok=True)

    # Layer 1: PID file check
    had_lock = lockfile.exists()
    if had_lock:
        from agent.runtime.lib import crash_wait as _cw  # noqa: PLC0415

        pid = _cw.lock_pid(lockfile)
        if pid is not None and _is_pid_alive(pid):
            return None  # live process holds the lock
    # A dead lock (the wake was killed and left it), or no lock and a
    # mark: another reader removed the dead lock since
    # fire_if_signal_cli looked.  Either way the holder is in its wait.
    track_dir = root / "agent" / "runtime" / "tracks" / track
    if _crash_wait_skip(track, instance_n, track_dir, int(time.time())):
        return None
    if had_lock:
        # Names no process, or not removable and no wait on record: go
        # on as before.
        try:
            lockfile.unlink(missing_ok=True)
        except Exception:
            pass

    # Layer 2: flock for race-window (concurrent tick.py instances)
    # Note: open() uses O_CLOEXEC by default in Python 3, so this flock is
    # released when tick.py exec's into uv. The PID file (layer 1) handles
    # the long-lived lock across exec boundaries.
    try:
        fd = open(lockfile, "w")
        fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fd
    except BlockingIOError:
        try:
            fd.close()
        except Exception:
            pass
        return None
    except Exception:
        return None


def _record_round_robin(track: str, project: str, status: str, error: str = "") -> None:
    """Upsert a row in track__round_robin to record this track firing. (DR8)

    Records last_swept_at + increments swept_count so the dispatcher can
    implement oldest-wins selection across projects. Silent on failure —
    round-robin state is informational; a missing record never blocks a wake.
    """
    try:
        import sqlite3
        db_path = PROJECT_ROOT / "agent" / "runtime" / "state.db"
        if not db_path.exists():
            return
        now = int(time.time())
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute(
                """
                INSERT INTO track__round_robin (track, project, last_swept_at, swept_count, last_status, last_error)
                VALUES (?, ?, ?, 1, ?, ?)
                ON CONFLICT(track, project) DO UPDATE SET
                    last_swept_at = excluded.last_swept_at,
                    swept_count   = track__round_robin.swept_count + 1,
                    last_status   = excluded.last_status,
                    last_error    = excluded.last_error
                """,
                (track, project, now, status, error),
            )
    except Exception:
        pass  # round-robin state is informational; never block a wake


# ---------------------------------------------------------------------------
# Scheduled-task firing (DR1–DR14 of design.scheduled-recurring-tasks)
# ---------------------------------------------------------------------------

class ScheduleError(ValueError):
    """Raised when a schedule file is malformed or invalid."""


def _parse_interval(interval: str) -> timedelta:
    """Parse a simple interval string (Nd / Nh / Nm) into a timedelta.

    Raises ScheduleError on invalid input.
    """
    m = re.fullmatch(r"(\d+)([dhm])", interval.strip())
    if not m:
        raise ScheduleError(f"invalid interval '{interval}'; expected Nd, Nh, or Nm")
    value, unit = int(m.group(1)), m.group(2)
    if value == 0:
        raise ScheduleError(f"invalid interval '{interval}'; value must be > 0")
    if unit == "d":
        return timedelta(days=value)
    if unit == "h":
        return timedelta(hours=value)
    return timedelta(minutes=value)


def _load_and_validate_schedule(schedule_file: Path) -> dict:
    """Load and validate a schedule YAML file.

    Raises ScheduleError if the file is malformed or violates the schema.
    Returns the parsed dict on success.
    """
    try:
        data = yaml.safe_load(schedule_file.read_text(encoding="utf-8"))
    except Exception as e:
        raise ScheduleError(f"YAML parse error: {e}") from e

    if not isinstance(data, dict):
        raise ScheduleError("top-level YAML must be a mapping")

    for field in ("id", "recipient", "template"):
        if field not in data:
            raise ScheduleError(f"missing required field '{field}'")

    # id must match the filename stem
    if data["id"] != schedule_file.stem:
        raise ScheduleError(
            f"id '{data['id']}' does not match filename stem '{schedule_file.stem}'"
        )

    # exactly one of cron / interval
    has_cron = "cron" in data
    has_interval = "interval" in data
    if has_cron and has_interval:
        raise ScheduleError("both 'cron' and 'interval' present; exactly one required")
    if not has_cron and not has_interval:
        raise ScheduleError("neither 'cron' nor 'interval' present; exactly one required")

    if has_cron:
        try:
            from croniter import croniter
            if not croniter.is_valid(str(data["cron"])):
                raise ScheduleError(f"invalid cron expression '{data['cron']}'")
        except ImportError:
            # croniter not installed; we'll handle gracefully in _is_due
            pass

    if has_interval:
        _parse_interval(str(data["interval"]))  # validates; raises on error

    _validate_check(data, schedule_file)

    return data


def _validate_check(data: dict, schedule_file: Path) -> None:
    """Refuse a `check`, or one of its options, that cannot be run
    (design.schedule-checks~0a841a52). A file with none is untouched."""
    if "check" not in data and not any(
        name in data
        for name in ("check_timeout_s", "fire_on", "once", "check_mode",
                     "notify")
    ):
        return
    from agent.lib import schedule_check as sc

    try:
        options = sc.validate_options(data)
        if options.check is None:
            return
        kinds = options.check.kinds()
        for kind in sorted(kinds - {"all", "any", "not"}):
            if kind not in sc.EVALUATORS:
                raise ScheduleError(f"check kind `{kind}` is not available")
        # A policy file that cannot be read refuses every checked file.
        policy = sc.load_policy()
        if "script" in kinds:
            from agent.lib import schedule_check_script

            schedule_check_script.refuse_scripts(
                options.check, schedule_file, policy
            )
    except sc.CheckError as e:
        raise ScheduleError(str(e)) from e
    if "http_status" in kinds and not policy.http_checks:
        raise ScheduleError(
            f"`http_status` checks are off on this box ({sc.POLICY_PATH})"
        )


def _is_due(schedule: dict, now: datetime, *, created_at: datetime | None = None) -> bool:
    """Return True if the schedule should fire at `now`.

    `now` must be a naive UTC datetime. `created_at` (naive UTC) is the
    anchor for a cron schedule that has never fired: it fires at the
    first cron match after `created_at` (the dispatcher passes the
    schedule file's mtime). Without an anchor, a never-fired cron
    schedule fires only if a match fell in the last minute. An interval
    schedule that has never fired is due immediately.
    """
    last_str = schedule.get("last_fired_at")

    if "cron" in schedule:
        try:
            from croniter import croniter
        except ImportError:
            logger.warning("[scheduler] croniter not installed; skipping cron-type schedule '%s'", schedule.get("id"))
            return False
        if last_str is None:
            # Never fired: wait for the cron's own time. A cron names a
            # time, not "now" (a one-shot `15 2 18 12 *` written on
            # Dec 17 fired 24h early when this returned True).
            base = created_at if created_at is not None else now - timedelta(minutes=1)
        else:
            base = datetime.fromisoformat(str(last_str).rstrip("Z").replace("+00:00", ""))
        next_fire = croniter(str(schedule["cron"]), base).get_next(datetime)
        return now >= next_fire

    if last_str is None:
        return True  # interval schedule, never fired; fire immediately

    # Parse ISO 8601 — strip Z suffix, treat as UTC naive
    last_dt = datetime.fromisoformat(str(last_str).rstrip("Z").replace("+00:00", ""))

    if "interval" in schedule:
        delta = _parse_interval(str(schedule["interval"]))
        return now >= last_dt + delta

    return False  # malformed; caught earlier but defensive


def _instantiate_template(schedule: dict, now: datetime) -> str:
    """Substitute {fired_at} in the template with the ISO 8601 UTC fire timestamp."""
    fired_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(schedule["template"]).replace("{fired_at}", fired_at)


def _is_valid_p9_frontmatter(message_body: str) -> bool:
    """Return True if message_body starts with valid P9 YAML frontmatter.

    P9 requires: from, to, at, kind fields present in the frontmatter block.
    """
    if not message_body.strip().startswith("---"):
        return False
    # Extract frontmatter block
    rest = message_body.strip().lstrip("-").lstrip("\n")
    end = rest.find("---")
    if end == -1:
        return False
    fm_block = rest[:end]
    try:
        fm = yaml.safe_load(fm_block)
    except Exception:
        return False
    if not isinstance(fm, dict):
        return False
    return all(k in fm for k in ("from", "to", "at", "kind"))


def _inject_required_inbox_fields(message_body: str) -> str:
    """Ensure scheduled-task template output carries v1 spec required
    fields: schema_version + id (UUID v4) + subject.

    Scheduled-task templates are author-written YAML+body strings that
    historically only included P9 minimum fields (from/to/at/kind). The
    v1 inbox-protocol spec.inbox-protocol~0171a19a §3.1 makes
    schema_version, id (UUID v4), and subject required at send-time.
    Templates can't carry a fresh id (template is reused per fire), so
    the writer mints one at fire time and injects it.

    Idempotent: if a field is already present, it is preserved. If the
    body is malformed, returns it unchanged (the caller's validator
    will reject downstream).
    """
    from agent.lib import inbox_protocol as ip
    fm, body = ip.parse_frontmatter_block(message_body)
    if not fm:
        return message_body
    if "schema_version" not in fm:
        fm["schema_version"] = ip.SCHEMA_VERSION
    if "id" not in fm:
        fm["id"] = ip.mint_uuid_v4()
    if "subject" not in fm or not str(fm.get("subject", "")).strip():
        # Derive a subject from the body's first heading or non-empty line.
        subj = ""
        for line in body.splitlines():
            s = line.strip()
            if not s:
                continue
            if s.startswith("#"):
                subj = s.lstrip("#").strip()
            else:
                subj = s
            break
        fm["subject"] = subj or "scheduled task"
    return ip.render_frontmatter(fm) + body


def _atomic_write(target: Path, content: str) -> None:
    """Write content to target atomically via temp+rename (POSIX)."""
    tmp = target.with_suffix(".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.rename(target)


def _with_top_value(text: str, key_name: str, value, literal: str) -> str | None:
    """Return schedule YAML `text` with the top-level `key_name` set to
    `value`, written as `literal`.

    Only the value of that key changes, so comments, the @scry.entry
    block and the key order stay. An absent key is added as one line at
    the end, or above the first key when a line at the end would change
    another value (a block template with no final newline). Returns None
    when no such edit loads as the old mapping with the new value, for
    example a flow mapping with no key.
    """
    line = f"{key_name}: {literal}\n"
    try:
        expected = yaml.safe_load(text)
        expected[key_name] = value
        root = yaml.compose(text, Loader=yaml.SafeLoader)
        candidates = []
        for key, node in root.value:
            if key.value != key_name:
                continue
            start, end = node.start_mark.index, node.end_mark.index
            replacement = literal
            if start == end:
                # An empty value's marks point at the next token.
                start = end = text.index(":", key.end_mark.index) + 1
                replacement = " " + replacement
            # A block scalar's end mark is past its closing newline.
            if text[start:end].endswith("\n"):
                replacement += "\n"
            # The last of two such keys is the one that loads.
            candidates = [text[:start] + replacement + text[end:]]
        if not candidates:
            sep = "" if text.endswith("\n") else "\n"
            top = root.start_mark.index
            candidates = [text + sep + line, text[:top] + line + text[top:]]
        return next((c for c in candidates if yaml.safe_load(c) == expected), None)
    except (yaml.YAMLError, ValueError):
        return None


def _with_last_fired_at(text: str, stamp: str) -> str | None:
    """`text` with `last_fired_at` set to `stamp` (see _with_top_value)."""
    return _with_top_value(text, "last_fired_at", stamp, f"'{stamp}'")


def _atomic_update_fields(schedule_file: Path, values: dict) -> None:
    """Set top-level keys of schedule_file atomically, preserving the
    rest. A str value is single-quoted; a bool is written bare."""
    # newline="" keeps the file's own line endings.
    with schedule_file.open(encoding="utf-8", newline="") as fh:
        text = fh.read()
    new = text
    for key, value in values.items():
        if isinstance(value, bool):
            literal = "true" if value else "false"
        else:
            literal = "'" + str(value).replace("'", "''") + "'"
        edited = _with_top_value(new, key, value, literal)
        if edited is None:
            new = None
            break
        new = edited
    if new is None:
        # A value that is not written fires the schedule again on every
        # tick, so rewrite the whole file and lose its comments.
        logger.warning(
            "[scheduler] %s could not be edited in place; rewriting it without comments",
            schedule_file,
        )
        data = yaml.safe_load(text)
        data.update(values)
        new = yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)
    tmp = schedule_file.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        fh.write(new)
    tmp.rename(schedule_file)


def _atomic_update_last_fired_at(schedule_file: Path, fired_at: datetime) -> None:
    """Update last_fired_at in schedule_file atomically, preserving the rest."""
    stamp = fired_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    _atomic_update_fields(schedule_file, {"last_fired_at": stamp})


def _scheduled_message(schedule: dict, now: datetime) -> str | None:
    """Make the message a schedule sends at `now`, or return None when
    the message fails the P9 frontmatter validation.

    The one place the message is made: ``_fire_scheduled_tasks`` writes
    what this returns, and ``reflect doctor`` calls it to report a
    template the scheduler skips at fire time.
    """
    message_body = _instantiate_template(schedule, now)
    # v1 inbox-protocol: mint schema_version + UUID v4 id + subject
    # at fire time if the template doesn't carry them. Templates are
    # reused across fires; a fresh id MUST be minted per write.
    message_body = _inject_required_inbox_fields(message_body)
    if not _is_valid_p9_frontmatter(message_body):
        return None
    return message_body


def _schedules_evaluated(track_dir: Path) -> bool:
    """Return True if the dispatcher evaluates this track's schedules.

    ``_fire_scheduled_tasks`` is called from one place, the n=0 branch
    of ``fire_if_signal_cli``.  ``agent.runtime.dispatch._fire_tracks``
    starts that check on every tick for a folder that:

      - is a directory whose name does not start with ``.``,
      - holds a file ``wake.md``,
      - has neither ``manual.flag`` nor ``disabled.flag``,
      - has no ``human.flag``.

    A running wake (``wake.lock``) does not stop it: the call comes
    before the lock is taken.  ``reflect doctor`` uses this function to
    leave paused tracks out of its "due and not fired" report;
    tests/test_doctor_schedules.py compares it with what
    ``_fire_tracks`` starts.
    """
    from agent.runtime.track_flags import is_human, is_manual

    if not track_dir.is_dir() or track_dir.name.startswith("."):
        return False
    if not (track_dir / "wake.md").is_file():
        return False
    return not is_manual(track_dir) and not is_human(track_dir)


def _fire_scheduled_tasks(
    track_dir: Path,
    *,
    now: datetime | None = None,
    load_held: bool | None = None,
) -> int:
    """Scan track_dir/schedule/*.yaml and fire any due scheduled tasks.

    For each enabled, due schedule:
      1. Validate schema.
      2. Instantiate template ({fired_at} substitution).
      3. Write message atomically to tracks/{recipient}/inbox/{timestamp}-{id}.md.
      4. Update last_fired_at atomically in the schedule file.

    Ordering (DR6): this function is called BEFORE the signal check in
    fire_if_signal_cli() so that same-tick self-targeting works — the fired
    message lands in inbox before the signal check runs.

    Args:
        track_dir: Path to the track directory.
        now: Reference datetime for "due" checks. Defaults to UTC wall time.
             Pass an explicit value in tests to avoid wall-time dependency.
        load_held: Whether new starts are held for load, from a caller
             that has the reading itself (the dispatcher's precheck).
             None reads the hold the dispatcher passed in the environment.

    Returns: count of tasks fired here; a checked schedule's runner sends
    its own message and is not counted.
    """
    schedule_dir = track_dir / "schedule"
    if not schedule_dir.exists():
        return 0

    if now is None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
    tracks_root = track_dir.parent  # agent/runtime/tracks/
    fired = 0

    for schedule_file in sorted(schedule_dir.glob("*.yaml")):
        try:
            schedule = _load_and_validate_schedule(schedule_file)
        except ScheduleError as e:
            logger.warning("[scheduler] skipping %s: %s", schedule_file.name, e)
            continue

        if not schedule.get("enabled", True):
            continue

        checked = "check" in schedule
        try:
            seen = schedule
            if checked:
                # A skipped check moves no time in the file.
                from agent.lib import schedule_check_run

                seen = {**schedule, "last_fired_at": schedule_check_run
                        .effective_last_run(schedule_file, schedule)}
            created_at = None
            if seen.get("last_fired_at") is None:
                # Never fired: the file's last write is when it was set up.
                created_at = datetime.fromtimestamp(
                    schedule_file.stat().st_mtime, timezone.utc
                ).replace(tzinfo=None)
            due = _is_due(seen, now, created_at=created_at)
        except Exception as e:
            logger.warning("[scheduler] _is_due error for %s: %s", schedule_file.name, e)
            continue

        if not due:
            continue

        if checked:
            # The tick never evaluates a check: a detached runner does,
            # and it sends the message.
            try:
                outcome = schedule_check_run.hand_off(
                    schedule_file, now,
                    load_held=_load_gate_held() if load_held is None else load_held,
                )
                logger.info("[scheduler] check %s: %s", schedule["id"], outcome)
            except Exception as e:
                logger.warning(
                    "[scheduler] check hand-off failed for %s: %s",
                    schedule_file.name, e,
                )
            continue

        recipient = schedule["recipient"]
        recipient_dir = tracks_root / recipient
        if not recipient_dir.is_dir():
            logger.warning(
                "[scheduler] recipient track '%s' not found; skipping %s; last_fired_at NOT updated",
                recipient, schedule_file.name,
            )
            continue

        message_body = _scheduled_message(schedule, now)
        if message_body is None:
            logger.warning(
                "[scheduler] template in %s fails P9 frontmatter validation; skipping; last_fired_at NOT updated",
                schedule_file.name,
            )
            continue

        # Atomic message write
        ts = now.strftime("%Y-%m-%dT%H-%M-%SZ")
        inbox_dir = recipient_dir / "inbox"
        inbox_dir.mkdir(parents=True, exist_ok=True)
        target = inbox_dir / f"{ts}-{schedule['id']}.md"
        try:
            _atomic_write(target, message_body)
        except Exception as e:
            logger.warning("[scheduler] failed to write message for %s: %s", schedule_file.name, e)
            continue

        # Atomic last_fired_at update
        try:
            _atomic_update_last_fired_at(schedule_file, now)
        except Exception as e:
            logger.warning(
                "[scheduler] last_fired_at update failed for %s: %s "
                "(at-least-once: may re-fire next tick)",
                schedule_file.name, e,
            )
            # Don't undo the message — at-least-once semantics

        logger.info(
            "[scheduler] fired %s → %s/inbox/%s",
            schedule["id"], recipient, target.name,
        )
        fired += 1

    return fired


# ---------------------------------------------------------------------------
# Dispatch-precheck (DP) — spec.dispatch-precheck~c8d8dff4
# ---------------------------------------------------------------------------
#
# DP is the cron-tick filter that decides whether to fire a wake for a track
# on a given tick. It owns exactly one decision: fire vs skip. See
# agent/specs/spec.dispatch-precheck~c8d8dff4.md for the normative contract.
#
# Implementation map:
#   - dp_decide(track, now)              → FR1 fire-vs-skip
#   - _dp_inbox_unread(inbox_dir)        → FR2 unread inbox signal
#   - _dp_followup_open(followup_dir)    → FR3 open followup signal
#   - _dp_next_wake_by_elapsed(p, now)   → FR4 elapsed timestamp signal
#   - _dp_read_skip_count(path)          → FR5 counter read
#   - _dp_write_skip_count(path, n)      → FR5 atomic counter write
#   - _dp_counter_failed_path(track_dir) → FR5 counter-write-failure sentinel
#   - _dp_emit_skip_line(log, ts, track) → FR6 skip-line emission

# Hard OS-level timeout for the pre-wake LLM gate call.  asyncio.timeout
# does not reliably interrupt blocking synchronous code or subprocess
# cleanup hangs; a SIGALRM deadline at this value ensures the gate never
# blocks the dispatcher for longer than _GATE_HARD_TIMEOUT_S seconds
# regardless of asyncio state.  Set to 6× the gate's own 5 s LLM timeout
# to allow for subprocess startup + cleanup overhead.
_GATE_HARD_TIMEOUT_S = 30

DP_DORMANCY_THRESHOLD_N = 1440  # FR5: 1440 ticks ≈ 1 day (raised from 60 per Q3 decision)
# Heartbeat log path is resolved at call time via _resolve_heartbeat_log(root)
# in agent/lib/scry_path.py — supports both .scry/ and legacy layouts.
# DP_SKIP_LOG_REL is the preferred (new-layout) relative path, exported for
# test use. The implementation uses _resolve_heartbeat_log(root) directly
# so it handles both layouts; tests that build a tmp_path root with no DB
# use this constant to predict which path dp_apply_decision will write.
DP_SKIP_LOG_REL = ".scry/runtime/heartbeat.log"

# What a DPDecision was made on. Code that needs to know why a decision
# fired reads `DPDecision.kind`, never the reason text. The pre-wake gate
# is asked about DP_KIND_LIVENESS only
# (design.dispatch-and-no-op-wakes~d7b5e1e4, finding F1).
DP_KIND_INBOX = "inbox"                      # FR2: mail in inbox/ or inbox/.routing-n0/
DP_KIND_FOLLOWUP = "followup"                # FR3: an open followup
DP_KIND_NEXT_WAKE_BY = "next-wake-by"        # FR4: the time the track set for itself
DP_KIND_LIVENESS = "liveness"                # FR5: skip counter reached the threshold
DP_KIND_COUNTER_FAILURE = "counter-failure"  # FR5: the last counter write failed
DP_KIND_MAIN_LEGACY = "main-legacy"          # main's legacy signals
DP_KIND_GP_SIGNAL = "gp-signal"              # goal-pursuit bolt-on
DP_KIND_AUTH_BACKOFF = "auth-backoff"        # skip: login-failure backoff
DP_KIND_RATE_LIMIT_HOLD = "rate-limit-hold"  # skip: last wake ended on the model API rate limit
DP_KIND_CRASH_WAIT = "crash-wait"            # skip: the wake's process died less than 300 s ago
DP_KIND_NO_SIGNAL = "no-signal"              # skip: nothing to do


def _crash_wait_skip(
    track: str, instance_n: int, track_dir: Path, now: int
) -> bool:
    """True when this holder is inside its crash wait and must not be
    started by the dispatcher in this tick.

    A wake whose process is killed leaves a wake.lock that names a dead
    process.  This check is where the holder's check process looks at
    its own lock: for a dead lock the mark .crash-backoff.timestamp is
    written beside it, the lock is then removed and one track.recovered
    event is emitted (code.crash-wait~a07c2cfb).  The routing pass
    (agent.runtime.dispatch._is_instance_busy) and a track listing
    (agent.cli.ops.track._resolve_runtime_state) do the same when they
    read the lock first; this check then finds their mark.  For 300
    seconds from the second the mark holds the holder is not started.

    THE WAIT WINS OVER BACKLOG, as the rate-limit hold does: unread
    mail, an open followup, a next-wake-by in the past or a liveness
    fire does not start a holder inside its crash wait.  A holder whose
    wake is killed every time is started about ten times an hour, not
    sixty.

    It is called at every run of the check, also when the holder has no
    signal, so the wait counts from the first tick after the death and
    every death reaches the events log.  The run that removes the dead
    lock starts no wake.

    Only the dispatcher's own start reads the wait.  `reflect wake
    start` and the dashboard's start spawn agent.runtime.wake directly
    and start the holder inside a wait.

    Prints one line per wait to the tick log (stdout of this process),
    whichever reader found the dead lock, and none on the ticks that
    skip the holder after that.  Any error reads as "no wait": a broken
    mark must never keep a holder from starting.
    """
    try:
        from agent.runtime.lib import crash_wait as _cw  # noqa: PLC0415

        holder_dir = _cw.holder_dir(track_dir, instance_n)
        wait = _cw.reap_dead_lock(
            holder_dir / "wake.lock",
            track,
            found_by=_cw.FOUND_BY_CHECK,
            runtime_root=track_dir.parent.parent,
            now=now,
        )
        if wait is None:
            wait = _cw.current(holder_dir, now)
        if wait is None:
            return False
        line = _cw.note_once(
            holder_dir, _cw.holder_name(track, instance_n), wait
        )
        if line:
            print(line, flush=True)
        return True
    except Exception as _cw_err:  # noqa: BLE001
        logger.warning("[crash-wait] check failed (not waiting): %s", _cw_err)
        return False


def _rate_limit_hold_skip(
    track: str, instance_n: int, track_dir: Path, now: int
) -> bool:
    """True when this holder is inside a rate-limit hold and must not be
    started by the dispatcher in this tick.

    A wake whose last SDK result was the model API's rate-limit error
    writes rate-limit-hold.json into its holder's state folder
    (code.rate-limit-hold~694bcb7c): 300 seconds, then 600, then 900 for
    such endings in a row.  Until the hold ends the holder is not
    started.

    THE HOLD WINS OVER BACKLOG.  Unread mail, an open followup or a
    next-wake-by in the past does not start a held holder.  This is the
    opposite of the dormant back-off (_apply_dormant_backoff in
    agent/runtime/wake.py), where backlog wins: there the wake had
    nothing to do, so work arriving is a reason to start; here the wake
    was refused by the model API, and the work it holds is the very
    reason it was started once a minute and refused once a minute
    (2026-12-17: 1,465 wakes that ended in one second).

    Only this check, the dispatcher's own start, reads the hold.
    `reflect wake start` and the dashboard's start spawn
    agent.runtime.wake directly and start the holder inside a hold.

    Prints one line per hold to the tick log (stdout of this process),
    not one per tick.  Any error reads as "no hold": a broken hold file
    must never keep a holder from starting.
    """
    try:
        from agent.runtime.lib import rate_limit_hold as _rlh  # noqa: PLC0415

        state_dir = _rlh.state_dir_for(track_dir, instance_n)
        hold = _rlh.active(state_dir, now)
        if hold is None:
            return False
        holder = f"{track}/n{instance_n}" if instance_n >= 1 else track
        line = _rlh.note_once(state_dir, holder, hold)
        if line:
            print(line, flush=True)
        return True
    except Exception as _rlh_err:  # noqa: BLE001
        logger.warning("[rate-limit-hold] check failed (not held): %s", _rlh_err)
        return False


def _load_gate_held() -> bool:
    """True when the dispatcher held new wakes on this tick for load.

    The dispatcher sets REFLECT_DISPATCH_LOAD_HOLD when the 1-minute
    load is above its threshold (code.dispatch-load-gate~3c93af1a).
    Any error reads as "not held".
    """
    try:
        from agent.runtime.lib import load_gate as _lg  # noqa: PLC0415

        return _lg.held_from_env() is not None
    except Exception as _lg_err:  # noqa: BLE001
        logger.warning("[load-gate] check failed (not held): %s", _lg_err)
        return False


def _wake_cap_slot():
    """The box's cap on running wakes, held while the wake lock is taken."""
    from agent.runtime.lib import wake_cap  # noqa: PLC0415

    return wake_cap.slot()


def _drop_wake_cap() -> None:
    """A started wake must not inherit the cap: it is for start checks."""
    os.environ.pop("REFLECT_DISPATCH_WAKE_CAP", None)


# @scry.bind impl.dp~6d6b7c12 spec.dispatch-precheck~c8d8dff4#FR1
@dataclass
class DPDecision:
    """Output of dp_decide. INV-SINGLE-DECISION: fire bool + supporting data only."""
    track: str
    fire: bool
    reason: str          # human-readable; populated whether fire or skip
    now: int             # epoch second at decision time
    counter_before: int  # value read at decision time (for tests/observability)
    kind: str = ""       # one of the DP_KIND_* values; "" when the maker set none


def _dp_inbox_unread(inbox_dir: Path) -> bool:
    """FR2: any direct .md child of inbox/ (not in subdirs, not hidden).

    An unfinished file (empty, or a frontmatter block still open) does not
    count: firing on it would start a wake every tick for a message that
    is not there yet (code.inbox-ready~0ddd71d9).
    """
    if not inbox_dir.is_dir():
        return False
    from agent.runtime.inbox_ready import is_unfinished as _is_unfinished
    try:
        for entry in os.scandir(inbox_dir):
            if not entry.is_file(follow_symlinks=False):
                continue
            name = entry.name
            if name.startswith("."):
                continue
            if not name.endswith(".md"):
                continue
            if _is_unfinished(Path(entry.path)):
                continue
            return True
    except OSError:
        return False
    return False


def _dp_routing_pass_owns_inbox(track_dir: Path) -> bool:
    """True when the dispatcher's routing pass moves this track's mail.

    The test is the dispatcher's own (_routing_applies). On such a track
    instance 0's signal is inbox/.routing-n0/ alone. If it cannot be read,
    the answer is False and inbox/ counts, as on a one-instance track.
    """
    try:
        from agent.runtime.dispatch import (  # noqa: PLC0415
            _load_track_config,
            _routing_applies,
        )

        config = _load_track_config(track_dir)
        try:
            max_instances = int(config.get("max_instances", 1))
        except (TypeError, ValueError):
            max_instances = 1
        return _routing_applies(track_dir, max_instances)
    except Exception as err:  # noqa: BLE001
        logger.warning("[dp] routing test failed for %s: %s", track_dir.name, err)
        return False


def _dp_followup_open(followup_dir: Path) -> bool:
    """FR3: any direct .md child of followup/ (not in subdirs, not hidden)."""
    if not followup_dir.is_dir():
        return False
    try:
        for entry in os.scandir(followup_dir):
            if not entry.is_file(follow_symlinks=False):
                continue
            name = entry.name
            if name.startswith("."):
                continue
            if not name.endswith(".md"):
                continue
            return True
    except OSError:
        return False
    return False


def _dp_next_wake_by_elapsed(ts_path: Path, now: int) -> bool:
    """FR4: scheduled <= now. Missing file → False. Corrupt → True (defensive)."""
    if not ts_path.exists():
        return False
    try:
        scheduled = int(ts_path.read_text().strip())
    except (ValueError, OSError):
        return True  # corrupt counter is treated as elapsed (FR4 defensive clause)
    return scheduled <= now


def _dp_read_skip_count(counter_path: Path) -> int:
    """FR5: read counter; missing/empty/non-integer all → 0."""
    if not counter_path.exists():
        return 0
    try:
        s = counter_path.read_text().strip()
        if not s:
            return 0
        return int(s)
    except (ValueError, OSError):
        return 0


def _dp_write_skip_count(counter_path: Path, n: int) -> bool:
    """FR5: atomic write via temp+os.replace. Returns False on I/O failure."""
    try:
        counter_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = counter_path.with_suffix(counter_path.suffix + ".tmp")
        tmp.write_text(f"{n}\n", encoding="utf-8")
        os.replace(str(tmp), str(counter_path))
        return True
    except Exception as e:
        logger.warning("[dp] counter write failed for %s: %s", counter_path, e)
        try:
            # cleanup temp if it still exists
            tmp = counter_path.with_suffix(counter_path.suffix + ".tmp")
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        return False


def _dp_counter_failed_path(track_dir: Path) -> Path:
    """Sentinel file path indicating the prior tick's counter write failed.

    Used by FR5 counter-write-failure semantics — INV-COUNTER-FAILURE-LIVENESS.
    """
    return track_dir / "dispatch-counter-write-failed.flag"


def _dp_emit_skip_line(log_path: Path, ts: int, track: str) -> bool:
    """FR6: append a single TSV skip line to heartbeat.log.

    Format: `{ISO8601_UTC_TS}\\t{track}\\tskip\\t-\\n`
    Atomic via POSIX O_APPEND for writes ≤ PIPE_BUF.
    """
    iso = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    line = f"{iso}\t{track}\tskip\t-\n"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        # O_APPEND mode "a" is POSIX-atomic for single writes ≤ PIPE_BUF
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
        return True
    except Exception as e:
        logger.warning("[dp] skip-line append failed for %s: %s", log_path, e)
        return False


def _dp_manual_escalation(track: str, track_dir: Path, root: Path) -> None:
    """FR10 (FR-MANUAL-ESCALATION): Post-skip probe for manual.flag
    inbox deadlocks.

    Fires when DP decides skip for a track with manual.flag set.
    Emits one escalation to the originator inbox when unread inbox
    messages arrived after the flag was set, with per-batch
    idempotency via manual-flag-escalated.sentinel.

    The body gives the number of unread messages and how many of them
    arrived after the pause, lists those first and the older unread
    ones after them (a count only when there are more than 20). It is
    read by the originator as an email, so it says "paused" and names
    no rule ids.

    INV-MFE-NO-AUTO-UNBLOCK: does NOT modify manual.flag.
    INV-MFE-ONE-ESCALATION-PER-BATCH: sentinel is per-batch key.
    INV-MFE-NO-FLOOD: sentinel is per-batch, not all-time.
    """
    # Step 1: collect timestamps
    manual_flag_path = track_dir / "manual.flag"
    if not manual_flag_path.exists():
        return  # defensive — caller verified
    try:
        flag_mtime = int(manual_flag_path.stat().st_mtime)
    except OSError:
        return

    # Scan inbox: same exclusion rules as FR2 (direct .md children,
    # not hidden, not in subdirs).
    inbox_dir = track_dir / "inbox"
    inbox_files: list[Path] = []
    if inbox_dir.is_dir():
        try:
            for entry in os.scandir(inbox_dir):
                if not entry.is_file(follow_symlinks=False):
                    continue
                name = entry.name
                if name.startswith("."):
                    continue
                if not name.endswith(".md"):
                    continue
                inbox_files.append(Path(entry.path))
        except OSError:
            return

    # Step 2: determine whether escalation is due
    if not inbox_files:
        return  # inbox empty → no action
    try:
        newest_inbox = max(int(f.stat().st_mtime) for f in inbox_files)
    except (OSError, ValueError):
        return
    if newest_inbox <= flag_mtime:
        return  # all messages predate the flag → no action

    sentinel_path = track_dir / "manual-flag-escalated.sentinel"
    if sentinel_path.exists():
        try:
            sentinel_mtime = int(sentinel_path.stat().st_mtime)
            if sentinel_mtime >= newest_inbox:
                return  # already escalated for this batch
        except OSError:
            pass  # treat as absent → escalate

    # Step 3: emit escalation to originator inbox
    n_files = len(inbox_files)
    subject = (
        f"[ACTION NEEDED] {track} has {n_files} unread "
        f"message(s) but manual.flag is set — inbox deadlock "
        f"detected"
    )
    now_dt = datetime.now(timezone.utc)
    ts_str = now_dt.strftime("%Y-%m-%dT%H-%M-%SZ")

    # Build body (wording of 2026-12-17, architect request 6a5bcf46):
    # two numbers, then the messages that arrived after the pause,
    # then the older unread ones (a count only when there are more
    # than _OLDER_LISTED_MAX of them). "After the pause" is decided
    # per message: its mtime is later than manual.flag's mtime. A
    # message whose mtime cannot be read is put with the older ones.
    _OLDER_LISTED_MAX = 20
    try:
        flag_mtime_exact = manual_flag_path.stat().st_mtime
    except OSError:
        flag_mtime_exact = float(flag_mtime)
    stamped: list[tuple[float | None, Path]] = []
    for f in inbox_files:
        try:
            stamped.append((f.stat().st_mtime, f))
        except OSError:
            stamped.append((None, f))
    stamped.sort(key=lambda p: (p[0] is None, p[0] or 0.0, p[1].name))

    def _line(mt: float | None, f: Path) -> str:
        arr = "unknown" if mt is None else datetime.fromtimestamp(
            mt, tz=timezone.utc
        ).strftime("%Y-%m-%dT%H-%M-%SZ")
        return f"- `{f.name}` (arrived {arr})"

    after_lines = [
        _line(mt, f) for mt, f in stamped
        if mt is not None and mt > flag_mtime_exact
    ]
    older_lines = [
        _line(mt, f) for mt, f in stamped
        if mt is None or mt <= flag_mtime_exact
    ]
    n_after, n_older = len(after_lines), len(older_lines)
    body = (
        f"# {track} is paused and has unread mail\n\n"
        f"Track `{track}` is paused.\n\n"
        f"- Unread messages in its inbox: {n_files}\n"
        f"- Of those, arrived after the track was paused: "
        f"{n_after}\n\n"
        f"Arrived after the track was paused ({n_after}):\n\n"
        f"{chr(10).join(after_lines)}\n\n"
    )
    if n_older > _OLDER_LISTED_MAX:
        body += (
            f"Arrived before the track was paused: {n_older} "
            f"messages. They are not listed here because there are "
            f"more than {_OLDER_LISTED_MAX}.\n\n"
        )
    elif n_older:
        body += (
            f"Arrived before the track was paused ({n_older}):\n\n"
            f"{chr(10).join(older_lines)}\n\n"
        )
    body += (
        f"The dispatcher starts no wake for a paused track and "
        f"never unpauses one. This alert changed nothing: the "
        f"track is still paused and the messages are still "
        f"unread.\n\n"
    )
    read_yourself = (
        f"- Leave the track paused and read the messages yourself. "
        f"They are in the track's `inbox/` folder, which the "
        f"dashboard shows on the track's Inbox tab.\n"
    )
    # A track that also has human.flag gets its own closing text
    # (architect request 9729e543, 2026-12-17): unpausing it starts
    # no wake, because the dispatcher skips a track with human.flag
    # whether it is paused or not, and no reflect command removes
    # that file.
    from agent.runtime.track_flags import is_human as _is_human
    if _is_human(track_dir):
        body += (
            f"This track also has the file `human.flag`. The "
            f"dispatcher starts no wake for a track that has that "
            f"file, whether the track is paused or not.\n\n"
            f"You can do one of two things:\n\n"
            f"{read_yourself}"
            f"- Let the dispatcher start wakes for this track, so "
            f"that a wake reads the messages. That takes two steps. "
            f"Delete the file "
            f"`agent/runtime/tracks/{track}/human.flag`; no "
            f"`reflect` command removes it. Then unpause the track: "
            f"`reflect track enable {track}`. After both steps the "
            f"dispatcher starts wakes for this track as it does for "
            f"any track that is not paused and has no `human.flag`.\n"
        )
    else:
        body += (
            f"You can do one of two things:\n\n"
            f"- Unpause the track: `reflect track enable {track}`. "
            f"That removes the pause. The dispatcher then starts "
            f"wakes for this track as it does for any track that is "
            f"not paused.\n"
            f"{read_yourself}"
        )

    import uuid as _uuid
    msg_id = str(_uuid.uuid4())
    escalation = (
        f"---\n"
        f"from: supervisor\n"
        f"to: originator\n"
        f"at: {ts_str}\n"
        f"kind: report\n"
        f"schema_version: 1\n"
        f"id: {msg_id}\n"
        f'subject: "{subject}"\n'
        f'summary: "The dispatcher cannot start a wake for track {track}, '
        f'which has unread mail; the body says what you can do."\n'
        f"---\n\n"
        f"{body}"
    )

    originator_inbox = (
        root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    )
    originator_inbox.mkdir(parents=True, exist_ok=True)
    target = originator_inbox / f"{ts_str}-{track}-manual-flag-deadlock-{msg_id[:8]}.md"
    try:
        _atomic_write(target, escalation)
        logger.info(
            "[dp] FR10: escalation emitted → %s", target.name
        )
    except Exception as e:
        logger.warning("[dp] FR10: escalation write failed: %s", e)
        return  # don't write sentinel if escalation failed

    # Step 4: write sentinel (idempotency key = newest_inbox mtime)
    newest_iso = datetime.fromtimestamp(
        newest_inbox, tz=timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        sentinel_path.parent.mkdir(parents=True, exist_ok=True)
        sentinel_path.write_text(newest_iso + "\n", encoding="utf-8")
        logger.info(
            "[dp] FR10: sentinel written for %s (%s)", track, newest_iso
        )
    except Exception as e:
        logger.warning("[dp] FR10: sentinel write failed: %s", e)


# @scry.bind impl.dp_decide~91ec4b7c spec.dispatch-precheck~c8d8dff4#FR1
def dp_decide(track: str, now: int, *, root: Path | None = None) -> DPDecision:
    """FR1: compute fire-vs-skip decision from FR2/FR3/FR4/FR5 signals.

    Pure read: inspects filesystem only, does NOT mutate any state. Counter
    mutation and skip-line emission are dp_apply_decision's responsibility.

    INV-SINGLE-DECISION: returns DPDecision and nothing else.
    INV-ACYCLIC-WITH-S2-S3: no reference to S2/S3 specs or modules.
    """
    if root is None:
        root = _effective_project_root()
    track_dir = root / "agent" / "runtime" / "tracks" / track

    counter_path = track_dir / "dispatch-skip-count.txt"
    failed_flag = _dp_counter_failed_path(track_dir)
    counter_before = _dp_read_skip_count(counter_path)

    # FR5 counter-write-failure clause: prior tick's write failed → force fire
    # (INV-COUNTER-FAILURE-LIVENESS).
    if failed_flag.exists():
        return DPDecision(
            track=track,
            fire=True,
            reason="counter-write-failure liveness fallback (FR5)",
            now=now,
            counter_before=counter_before,
            kind=DP_KIND_COUNTER_FAILURE,
        )

    # FR-AF: auth-failed backoff — gate all automatic dispatch signals
    # when the track is in a login-failure spell and the 1-hour retry
    # window has not yet elapsed.  Manual wakes bypass dp_decide entirely
    # so this only blocks the dispatcher.  INV-AF-ONE-RETRY: once retry_at
    # elapses, should_fire_despite_auth_failed returns True for exactly one
    # tick; if that wake also fails, record_auth_failure resets retry_at.
    try:
        from agent.lib.auth_failed import (  # noqa: PLC0415
            read_auth_failed_state as _af_read,
            should_fire_despite_auth_failed as _af_ok,
        )
        _af_flag = _af_read(track_dir)
        if _af_flag is not None and not _af_ok(track_dir, now):
            import datetime as _dt  # noqa: PLC0415
            _af_retry_iso = _dt.datetime.fromtimestamp(
                int(_af_flag.get("retry_at") or 0),
                tz=_dt.timezone.utc,
            ).strftime("%Y-%m-%dT%H:%M:%SZ")
            return DPDecision(
                track=track,
                fire=False,
                reason=(
                    f"auth-failed backoff: retry at {_af_retry_iso} "
                    f"(since {_af_flag.get('first_failed_at')}, "
                    f"{_af_flag.get('consecutive_count')}x)"
                ),
                now=now,
                counter_before=counter_before,
                kind=DP_KIND_AUTH_BACKOFF,
            )
    except Exception as _af_check_err:
        logger.warning(
            "[dp] FR-AF: auth_failed check error (skipped): %s", _af_check_err
        )

    # FR2: inbox unread (direct messages). On a track with a routing pass,
    # inbox/ holds mail that is not routed yet and instance 0 does not read
    # it; firing on it starts an empty wake, and the pass then sees n=0 busy
    # and gives the message to a second one.
    if (not _dp_routing_pass_owns_inbox(track_dir)
            and _dp_inbox_unread(track_dir / "inbox")):
        return DPDecision(track, True, "unread inbox (FR2)", now, counter_before, DP_KIND_INBOX)
    # FR2: inbox/.routing-n0/ unread (n=0 staging for multi-instance tracks; v0.9.58+)
    if _dp_inbox_unread(track_dir / "inbox" / ".routing-n0"):
        return DPDecision(
            track, True, "unread inbox .routing-n0 (FR2)", now, counter_before, DP_KIND_INBOX
        )

    # FR3: followup open
    if _dp_followup_open(track_dir / "followup"):
        return DPDecision(track, True, "open followup (FR3)", now, counter_before, DP_KIND_FOLLOWUP)

    # FR4: next-wake-by elapsed
    if _dp_next_wake_by_elapsed(track_dir / "next-wake-by.timestamp", now):
        return DPDecision(
            track, True, "next-wake-by elapsed (FR4)", now, counter_before, DP_KIND_NEXT_WAKE_BY
        )

    # FR5: dormancy override at N consecutive skips.
    # CT-6 codifies: counter reaches N (prior tick wrote N) → next tick fires.
    if counter_before >= DP_DORMANCY_THRESHOLD_N:
        return DPDecision(
            track=track,
            fire=True,
            reason=f"dormancy override (FR5, counter={counter_before}>=N={DP_DORMANCY_THRESHOLD_N})",
            now=now,
            counter_before=counter_before,
            kind=DP_KIND_LIVENESS,
        )

    return DPDecision(
        track=track,
        fire=False,
        reason=f"no signal (counter={counter_before})",
        now=now,
        counter_before=counter_before,
        kind=DP_KIND_NO_SIGNAL,
    )


def dp_apply_decision(decision: DPDecision, *, root: Path | None = None) -> None:
    """Apply DP's decision: mutate counter and emit skip-line per FR5/FR6.

    On fire: reset counter to 0 (write 0\\n atomically). Clears counter-failed flag.
    On skip: emit skip-line, then increment counter by 1.

    Counter-write failure on skip path sets the failed-flag for next tick.
    Counter-write failure on fire path leaves the flag in current state
    (next tick will force fire again per FR5).
    """
    if root is None:
        root = _effective_project_root()
    track_dir = root / "agent" / "runtime" / "tracks" / decision.track
    counter_path = track_dir / "dispatch-skip-count.txt"
    failed_flag = _dp_counter_failed_path(track_dir)

    if decision.fire:
        # FR5: reset counter on any fire (signal or dormancy or counter-failure recovery)
        ok = _dp_write_skip_count(counter_path, 0)
        if ok:
            # Clear the counter-failed flag — write succeeded, normal state restored
            try:
                failed_flag.unlink(missing_ok=True)
            except Exception:
                pass
        # If reset failed, flag stays. Next tick will force-fire again.
        return

    # Skip path: emit skip-line first (FR6), then increment counter (FR5).
    # Order per implementer note: log first so the originator sees the skip
    # even if the counter write fails.
    log_path = _resolve_heartbeat_log(root)
    _dp_emit_skip_line(log_path, decision.now, decision.track)

    new_count = decision.counter_before + 1
    ok = _dp_write_skip_count(counter_path, new_count)
    if not ok:
        # FR5 counter-write-failure clause: set sentinel so next tick force-fires.
        try:
            failed_flag.parent.mkdir(parents=True, exist_ok=True)
            failed_flag.write_text(f"{decision.now}\n", encoding="utf-8")
        except Exception as e:
            logger.warning("[dp] counter-failed sentinel write failed: %s", e)


# The kicker's miss rate (reflect-kicker, design in
# agent/runtime/tracks/architect/reports/opinion-event-driven-wake~52065923.md).
# Every wake fire for mail adds one line here.  trigger=kick is a wake
# that reflect-dispatch --track started; trigger=cron is one that the
# once-a-minute tick started, so the mail was not kicked, or the kick
# found the track busy, under its floor or halted.  The miss rate is
# cron lines over all lines.
KICK_MISS_LOG_ENV = "REFLECT_KICK_MISS_LOG"
KICK_MISS_LOG_DEFAULT = "/tmp/reflect-kick-miss.log"


def _log_mail_fire(track: str, instance_n: int, mail_dirs: list[Path]) -> None:
    """Append one wake-trigger line for a wake fired for unread mail.

    Never raises: a failed log line must not stop a wake.
    """
    try:
        from agent.runtime.inbox_ready import ready_md_files

        now = time.time()
        oldest = None
        count = 0
        for d in mail_dirs:
            for f in ready_md_files(d, now):
                count += 1
                try:
                    m = f.stat().st_mtime
                except OSError:
                    continue
                if oldest is None or m < oldest:
                    oldest = m
        age = f"{now - oldest:.1f}" if oldest is not None else "?"
        trigger = os.environ.get("REFLECT_WAKE_TRIGGER", "cron")
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
        line = (
            f"{ts} wake-trigger track={track} n={instance_n} "
            f"trigger={trigger} kind=inbox mail={count} mail_age_s={age}\n"
        )
        path = os.environ.get(KICK_MISS_LOG_ENV, KICK_MISS_LOG_DEFAULT)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:  # noqa: BLE001
        pass


def fire_if_signal_cli(track: str, instance_n: int = 0) -> int:
    """CLI: DP-gated wake fire for `track`.

    Pipeline (matches FR7/FR8/FR9 sequencing):
      0. manual.flag gate (defense-in-depth): refuse to fire any track whose
         track_dir carries manual.flag / disabled.flag. Dispatch already
         filters at the iteration layer; this is the boundary gate so any
         caller of fire-if-signal (current or future) gets the same gate.
         Explicit manual fires (`reflect wake start`) spawn
         `agent.runtime.wake` directly and do NOT go through this path,
         so this gate does not break the manual override.
      1. fire_scheduled_tasks (may write inbox files for same-tick targeting)
      2. dp_decide → fire or skip (per spec.dispatch-precheck~c8d8dff4 FR1)
      3. legacy main signals (dialogue.md / wake.md / agent/inbox) can promote
         a skip to a fire — preserved as a backward-compat additional signal
         source layered ON TOP of DP. See callback to architect noting this
         interpretation.
      4. If skip: emit skip-line, increment counter, exit
      5. If fire: reset counter, acquire lock; on lock-contention exit
         silently; otherwise os.execvp to reflect-wake.

    For synthetic instances (instance_n>=1), the lock and inbox paths are
    instance-specific (design.synthetic-track-instances~e05399ab §Q2).
    Scheduled tasks and DP signals use the per-instance inbox / followup dirs.
    FR5 liveness (dormancy override) only fires for instance n=0.

    Run as: python -m agent.lib.tick fire-if-signal <track> [--instance N]
    """
    root = _effective_project_root()
    track_dir = root / "agent" / "runtime" / "tracks" / track

    # Step 0: manual.flag gate. Defense-in-depth — dispatch.py also filters,
    # but this is the boundary gate that catches any unanticipated caller
    # (stale cron entry, manual subprocess invocation, future code paths).
    # Only applies to n=0 (instances n>=1 are explicitly spawned by dispatcher).
    if instance_n == 0:
        from agent.runtime.track_flags import is_manual as _is_manual
        if _is_manual(track_dir):
            print(f"[{track}] skip: manual.flag present (cron-fire gated)", flush=True)
            # FR10: probe for inbox-deadlock and escalate if due
            _dp_manual_escalation(track, track_dir, root)
            return 0

    # For instance n>=1, the inbox and followup dirs are under .instances/{n}/
    if instance_n >= 1:
        instance_dir = track_dir / ".instances" / str(instance_n)
        instance_dir.mkdir(parents=True, exist_ok=True)
        # Crash wait: look at this instance's lock before anything else,
        # signal or not, so a dead lock starts the wait at the first
        # tick after the death (see _crash_wait_skip).
        in_crash_wait = _crash_wait_skip(
            track, instance_n, track_dir, int(time.time())
        )
        # Check for instance-specific inbox or followup signals directly
        inbox_unread = _dp_inbox_unread(instance_dir / "inbox")
        followup_open = _dp_followup_open(instance_dir / "followup")
        next_wake_elapsed = _dp_next_wake_by_elapsed(
            instance_dir / "next-wake-by.timestamp", int(time.time())
        )
        if not (inbox_unread or followup_open or next_wake_elapsed):
            return 0  # No signal for this instance
        # Crash wait: wins over the backlog found above.
        if in_crash_wait:
            return 0
        # Rate-limit hold: wins over the backlog found above (see
        # _rate_limit_hold_skip for why this is the opposite of the
        # dormant back-off).
        if _rate_limit_hold_skip(track, instance_n, track_dir, int(time.time())):
            return 0
        # Load gate: the dispatcher found the load above its threshold
        # on this tick.  No new wake starts, whatever the signal (mail,
        # a pin, a reply, a followup).  Like the holds above it returns
        # before the lock; unlike a skip it leaves the skip counter and
        # the heartbeat alone (the dispatcher logs one line per tick).
        if _load_gate_held():
            return 0
        # Wake cap (code.dispatch-wake-cap~b12652c1): the count and the
        # PID write are one step under the box lock.  At the cap it
        # leaves like the load gate does.
        with _wake_cap_slot() as free:
            if not free:
                return 0
            # Acquire instance lock
            fd = acquire_track_lock(track, instance_n)
            if fd is None:
                return 0  # Already running
            # Write PID before exec
            try:
                fd.write(f"{os.getpid()}\n")
                fd.flush()
            except Exception as _pid_write_err:
                logger.warning(
                    "[lock] pre-exec PID write failed: %s", _pid_write_err)
        _drop_wake_cap()
        if inbox_unread:
            _log_mail_fire(track, instance_n, [instance_dir / "inbox"])
        print(f"[{track}/n{instance_n}] firing: instance inbox/followup signal", flush=True)
        os.environ["REFLECT_TRACK"] = track
        os.environ["REFLECT_INSTANCE"] = str(instance_n)
        _exec_reflect_wake()
        return 0  # unreachable

    # Step 1 (n=0 only): fire due scheduled tasks. May write to track inboxes
    # (incl. this track's own) so DP sees a fresh signal. Preserves DR6.
    _fire_scheduled_tasks(track_dir)

    # Step 2: DP decision (no lock yet — FR9 explicitly forbids DP touching lock)
    now = int(time.time())
    decision = dp_decide(track, now, root=root)

    # Step 2.5: S2gp probe phase — runs every tick, before any FR1b
    # bolt-on, regardless of dp_decide verdict and regardless of
    # enabled flag. Per spec.goal-pursuit-signal~b867a66b FR0 +
    # DR2-PROBE-PHASE-ENABLED-AGNOSTIC. The phase populates a
    # tick-local probe cache that the FR1b bolt-on phase below
    # consults.
    #
    # We catch any exception to keep dispatch resilient — a probe
    # bug must not stall the dispatcher. INV-DP-PURE is preserved:
    # dp_decide above is already complete; this phase only writes
    # observational heartbeat lines + S1gp marker state, never
    # touches dp_decide.
    gp_cache = None
    try:
        from agent.lib.gp_signal import (
            TickLocalProbeCache,
            gp_probe_phase,
            gp_bolt_on_emit_fire,
        )

        gp_cache = TickLocalProbeCache()
        gp_probe_phase(track, gp_cache, root=root, now=now)
    except Exception as _gp_err:  # pragma: no cover — defensive
        logger.warning("[gp_signal] probe phase failed: %s", _gp_err)
        gp_cache = None

    # Step 3: main's legacy non-DP signals layer in as fire override
    if not decision.fire and track == "main":
        legacy_reason = _check_main_legacy_signals(root)
        if legacy_reason:
            decision = DPDecision(
                track=track,
                fire=True,
                reason=f"main-legacy: {legacy_reason}",
                now=now,
                counter_before=decision.counter_before,
                kind=DP_KIND_MAIN_LEGACY,
            )

    # Step 3b: S2gp bolt-on phase — runs only when dp_decide returned
    # skip AND the track is enabled (per FR1b sequencing step 3 +
    # FR7). The phase is a pure cache-read; it returns True iff the
    # tick-local cache contains an unmet-with-progress (or
    # unmet-no-progress-below-threshold) verdict for an active
    # deliverable on the track. Per spec.goal-pursuit-signal~b867a66b
    # FR1 / FR6 / INV-2.
    if not decision.fire and gp_cache is not None:
        from agent.runtime.track_flags import is_manual as _is_manual_bolt
        if not _is_manual_bolt(track_dir):
            try:
                if gp_bolt_on_emit_fire(track, gp_cache, root=root):
                    decision = DPDecision(
                        track=track,
                        fire=True,
                        reason="gp-signal: unmet-with-progress deliverable",
                        now=now,
                        counter_before=decision.counter_before,
                        kind=DP_KIND_GP_SIGNAL,
                    )
            except Exception as _gp_bolt_err:  # pragma: no cover
                logger.warning(
                    "[gp_signal] bolt-on phase failed: %s", _gp_bolt_err
                )

    # Step 4: S3gp generator phase — health-probe-generator. Runs after
    # both S2gp phases per spec.health-probe-generator~1f7aeba2 DR2 +
    # INV-3. INV-2: this phase emits NO fire signals; its only output is
    # opened deliverables (which subsequent ticks' S2gp probe phase
    # iterates). We invoke it regardless of dp_decide verdict — the
    # generator's job is observation-to-deliverable, not fire-vs-skip.
    # Per FR3, the phase scopes to the current track (only catalog
    # entries with owning_track == track are processed during this
    # track's tick).
    try:
        from agent.lib import hp_generator as _hp

        _hp_catalog = _hp.get_catalog_for_tick(root)
        if _hp_catalog is not None and _hp_catalog.entries:
            _hp.hp_generator_phase(track, _hp_catalog, root=root, now=now)
    except Exception as _hp_err:  # pragma: no cover — defensive
        logger.warning("[hp_generator] phase failed: %s", _hp_err)

    # Crash wait: the check looks at instance 0's lock at every run,
    # whatever the decision, so a dead lock starts the wait at the first
    # tick after the death (see _crash_wait_skip).  Inside the wait a
    # decision to fire, whatever made it, becomes a skip.  Like the
    # rate-limit hold below it is applied after every phase that can
    # turn a skip into a fire, and the skip is recorded like any other
    # (skip line, skip counter).  The two are separate files and both
    # are obeyed: a holder under both is started when both have ended.
    in_crash_wait = _crash_wait_skip(track, 0, track_dir, int(time.time()))
    if decision.fire and in_crash_wait:
        decision = DPDecision(
            track=track,
            fire=False,
            reason=f"crash wait (would have fired: {decision.reason})",
            now=now,
            counter_before=decision.counter_before,
            kind=DP_KIND_CRASH_WAIT,
        )

    # Rate-limit hold: a decision to fire, whatever made it (mail, an
    # open followup, a next-wake-by in the past, liveness, a legacy or
    # goal-pursuit signal), becomes a skip while the holder is inside a
    # hold.  The hold wins over backlog, the opposite of the dormant
    # back-off; see _rate_limit_hold_skip.  It is checked here, after
    # every phase that can turn a skip into a fire, so none of them can
    # start a held holder.  The skip is recorded like any other (skip
    # line, skip counter).
    if decision.fire and _rate_limit_hold_skip(track, 0, track_dir, now):
        decision = DPDecision(
            track=track,
            fire=False,
            reason=f"rate-limit hold (would have fired: {decision.reason})",
            now=now,
            counter_before=decision.counter_before,
            kind=DP_KIND_RATE_LIMIT_HOLD,
        )

    # Load gate (see the instance path above): a decision to fire is
    # dropped without a skip line or a counter change.
    if decision.fire and _load_gate_held():
        return 0

    if not decision.fire:
        # Step 5: skip path. Apply decision (emit skip-line + bump counter), exit.
        dp_apply_decision(decision, root=root)
        return 0

    # FR4 (spec.pre-wake-llm-gate~48e30afb): pre-wake LLM gate hook.
    # Gate runs BEFORE dp_apply_decision so that in enforce mode a veto
    # does not reset the FR5 skip counter — the counter keeps accumulating
    # and FR5 liveness cannot be permanently suppressed.  Every exception
    # path is fail-open (FR10); the outer try/except is a belt-and-braces
    # guarantee that a gate bug cannot drop a fire.
    #
    # Hard timeout: the gate makes an LLM call which may block longer
    # than its asyncio-level timeout due to subprocess cleanup or event-
    # loop blocking on the _client_call path.  A SIGALRM deadline at
    # _GATE_HARD_TIMEOUT_S enforces an OS-level ceiling regardless of
    # asyncio, threading, or subprocess state, keeping the dispatcher
    # tick responsive.  Gate defaults to fail-open on timeout (FR10).
    #
    # Since 2026-12-17 the gate is asked about one kind of fire only: the
    # liveness fire (DP_KIND_LIVENESS).  Mail, an open followup and a time
    # the track set for itself are statements that work exists, and the
    # gate is not called for them in either mode.  Before this, the gate
    # listed inbox/ while mail for instance 0 sat in inbox/.routing-n0/,
    # read the inbox as empty and vetoed the wake every minute
    # (design.dispatch-and-no-op-wakes~d7b5e1e4, finding F1).
    _gate_veto = False
    _gate_asked = decision.kind == DP_KIND_LIVENESS
    try:
        import signal as _signal

        class _GateTimedOut(Exception):
            pass

        def _gate_alarm_handler(signum: int, frame: object) -> None:
            raise _GateTimedOut()

        from agent.lib.gate import gate_decide, load_gate_config

        _gate_cfg = load_gate_config(track, root) if _gate_asked else None
        if _gate_cfg is not None and _gate_cfg.enabled:
            _enforce = (_gate_cfg.mode == "enforce")
            _prev_handler = _signal.signal(
                _signal.SIGALRM, _gate_alarm_handler
            )
            _signal.alarm(_GATE_HARD_TIMEOUT_S)
            try:
                _gd = gate_decide(
                    track,
                    upstream_reason=decision.reason,
                    root=root,
                    dry_run=not _enforce,
                )
                if _enforce and not _gd.start:
                    _gate_veto = True
            except _GateTimedOut:
                logger.warning(
                    "[gate] hard timeout after %ds (firing anyway)",
                    _GATE_HARD_TIMEOUT_S,
                )
            finally:
                _signal.alarm(0)
                _signal.signal(_signal.SIGALRM, _prev_handler)
    except Exception as _gate_err:  # pragma: no cover — defensive
        logger.warning("[gate] hook failed (firing anyway): %s", _gate_err)

    if _gate_veto:
        # Enforce-mode veto: skip fire.  Reset counter to 0 so FR5
        # needs another N consecutive skips before the next liveness
        # probe.  Keeping counter >= N (prior logic: counter_before + 1)
        # caused a gate-evaluation loop — every subsequent tick also
        # fired FR5, costing one gate call per minute indefinitely.
        # The fail-open mechanism (FR10) already guarantees the gate
        # cannot permanently suppress a track: auth failures, timeouts,
        # and rate limits all fall open to fire.  Real-work signals
        # (FR2 inbox, FR3 followup) fire immediately regardless of the
        # counter, so resetting to 0 does not delay work delivery.
        _track_dir = root / "agent" / "runtime" / "tracks" / track
        _counter_path = _track_dir / "dispatch-skip-count.txt"
        _dp_write_skip_count(_counter_path, 0)
        return 0  # skip fire; do NOT proceed to acquire_track_lock

    # Wake cap (see the instance path above): held before the skip
    # counter is reset, and the count and PID write are one step.
    with _wake_cap_slot() as free:
        if not free:
            return 0

        # Step 5: fire path. Apply decision (reset counter), then acquire lock.
        dp_apply_decision(decision, root=root)

        fd = acquire_track_lock(track)
        if fd is None:
            # Lock contention (per FR9, CT-10) — supervisor not invoked but
            # counter already reset above. DP's decision was fire; counter follows
            # DP's decision, not the lock outcome.
            return 0

        # DR8: record round-robin state before exec (exec replaces this process)
        project = os.environ.get("REFLECT_PROJECT_ROOT", str(PROJECT_ROOT))
        _record_round_robin(track, project, "fired")

        # Pre-exec PID write: write our own PID to wake.lock BEFORE exec so that
        # Layer 1 in acquire_track_lock() sees a live PID during the startup window.
        #
        # The race: acquire_track_lock() opens wake.lock with mode "w" (truncating
        # it to 0 bytes) and flocks it. On exec(), O_CLOEXEC releases the flock and
        # leaves wake.lock as an empty file. During the 5–20 s of uv+Python startup
        # before wake.py writes its own PID, a concurrent tick reads the empty file,
        # hits ValueError, reaps the file, acquires a new flock, and fires a second
        # wake — both run concurrently.
        #
        # Fix: write this process's PID to the already-open fd now. After exec(),
        # this process becomes uv (same PID), so os.kill(pid, 0) returns True for
        # the entire startup window. The concurrent tick sees a live PID → blocks.
        # wake.py then overwrites with its own PID once it starts.
        try:
            fd.write(f"{os.getpid()}\n")
            fd.flush()
        except Exception as _pid_write_err:
            logger.warning("[lock] pre-exec PID write failed: %s", _pid_write_err)

    _drop_wake_cap()
    if decision.kind == DP_KIND_INBOX:
        _log_mail_fire(
            track, 0,
            [track_dir / "inbox", track_dir / "inbox" / ".routing-n0"],
        )
    print(f"[{track}] firing: {decision.reason}", flush=True)
    os.environ["REFLECT_TRACK"] = track
    # exec inherits fd; lock releases when reflect-wake exits.
    _exec_reflect_wake()
    # unreachable
    return 0


def _check_main_legacy_signals(root: Path) -> str:
    """Check main-track's legacy non-DP signal sources.

    DP's FR2/FR3/FR4 cover the per-track inbox / followup / next-wake-by.
    Main historically also fires on:
      - dialogue.md / wake.md mtime > last-wake (end timestamp)
      - agent/inbox/from-originator/ presence (legacy inbound surface,
        pre-P9 unification — narrowed 2026-05-20)

    These are layered on top of DP as additional fire sources (not within
    DP's contract, per INV-SINGLE-DECISION). Returns a non-empty reason
    string when one of these signals fires; empty string otherwise.

    The mtime check uses last-wake.timestamp (end), not last-wake-start, to
    preserve existing behavior — a fresh edit during a long-running wake
    will trigger the next wake.

    NOTE: the inbox check is scoped to agent/inbox/from-originator/, NOT
    the agent/inbox/ root. Root-level .md files are reserved for outbound
    drafts (`from: main, to: originator`) which previously caused a
    noop-loop on main. P9 canonical inbound for main lives at
    tracks/main/inbox/ (covered by DP FR2); from-originator/ is preserved
    here as the pre-P9 legacy inbound surface that briefing.py still
    reads.
    """
    main_dir = root / "agent" / "runtime" / "tracks" / "main"
    last_wake = _read_int(main_dir / "last-wake.timestamp", default=0) or 0

    # dialogue.md / wake.md mtime checks
    for shared in ("dialogue.md", "wake.md"):
        p = root / shared
        if p.is_file() and _mtime(p) > last_wake:
            return f"{shared} newer than last wake"

    # Legacy inbound surface at agent/inbox/from-originator/ only.
    legacy_originator_inbox = root / "agent" / "inbox" / "from-originator"
    if _dp_inbox_unread(legacy_originator_inbox):
        return "agent/inbox/from-originator/ has unread .md"

    return ""


if __name__ == "__main__":
    import sys

    if len(sys.argv) >= 3 and sys.argv[1] == "fire-if-signal":
        _track_arg = sys.argv[2]
        # Accept optional --instance N (synthetic instances Phase 1)
        _instance_arg = 0
        _remaining = sys.argv[3:]
        while _remaining:
            if _remaining[0] == "--instance" and len(_remaining) >= 2:
                try:
                    _instance_arg = int(_remaining[1])
                except ValueError:
                    pass
                _remaining = _remaining[2:]
            else:
                _remaining = _remaining[1:]
        sys.exit(fire_if_signal_cli(_track_arg, instance_n=_instance_arg))

    print("usage: python -m agent.lib.tick fire-if-signal <track> [--instance N]",
          file=sys.stderr)
    sys.exit(2)
