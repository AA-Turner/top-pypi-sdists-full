"""Post-mortem log analysis — surfaces WHY the server is down.

Closes chunk 5 of the 2026-05-05 reliability session. Chunks 1-4
recorded WHY each death happened; this chunk surfaces that record to
the user via ``agntspace why-down``.

Reads three independent log streams and synthesizes a narrative:

* ``supervisor.log`` (chunk 2) — JSONL events from the launcher:
  spawn / clean / crash / give-up / interrupted. Tells us what the
  launcher saw: how many times the server crashed, when it gave up.

* ``agntspace.log`` — the server's structured log. The chunk-1
  atexit hook writes a final ``Process <pid> exiting: <reason>``
  line on EVERY interpreter exit. We grep the most recent one to
  recover the last clean-shutdown reason.

* ``crash.log`` (chunk 1) — faulthandler dumps. Each session that
  exits via fatal signal leaves a traceback chunk. Latest section
  is the most recent native crash.

* lock file (process_lock.py) — current PID + heartbeat age. Tells
  us whether the server is RUNNING NOW vs DOWN.

The analyzer is a pure function for unit testability. The CLI
command ``agntspace why-down`` (in cli.py) calls it and pretty-prints.

Design choices:

* **all log reads are best-effort** — missing / unreadable / huge
  files all degrade to None, never raise. The tool's job is to be
  USEFUL on the user's worst day; refusing to run because one log
  is corrupt would be the opposite of helpful.

* **bounded reads** — we tail the last N KB of each file rather
  than reading the whole thing. Production logs grow; reading 100MB
  of agntspace.log to find the last "exiting" line is silly.

* **JSONL parsing is per-line resilient** — one corrupt line doesn't
  abort the whole supervisor.log scan.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger(__name__)

# arch:deterministic — bound the tail size we read from each log.
# 256 KB is comfortably more than a day's worth of typical heartbeat
# log lines and faulthandler dumps; adjust upward if a future log
# format becomes denser.
_TAIL_BYTES_DEFAULT = 256 * 1024

# arch:deterministic — every lock filename any deployment mode writes,
# in PRIORITY order (first fresh match wins). Mirrors
# ``process_lock._VALID_KINDS`` (each kind locks at ``.lock-<kind>``)
# plus the legacy pre-split ``.lock`` name. Supervisor locks come
# first: one fresh supervisor heartbeat proves the whole supervised
# group is alive, which is the highest-leverage liveness signal.
# Drift guard: tests/unit/infra/test_postmortem.py asserts this tuple
# covers every kind in ``process_lock._VALID_KINDS`` AND every name in
# ``cli._SUPERVISOR_LOCK_PRIORITY``.
#
# Bug history (CLAUDE.md session 2026-06-10): ``agntspace why-down``
# previously checked ONLY the legacy ``<vault>/agntspace/.lock`` name.
# Multiplexed mode (``start-all``) writes ``.lock-supervisor-multiplexed``
# + per-kind child locks, so a healthy multiplexed group was always
# classified "down" and the verdict fell through to historic
# supervisor.log events ("crash-loop break") — a confident lie.
_KNOWN_LOCK_NAMES: tuple[str, ...] = (  # arch:deterministic — closed lock-name enum mirroring process_lock._VALID_KINDS + cli._SUPERVISOR_LOCK_PRIORITY (drift-guard-tested), not strategy
    ".lock-supervisor-multiplexed",
    ".lock-supervisor",
    ".lock-supervisor-singleton",
    ".lock-supervisor-web",
    ".lock-supervisor-worker",
    ".lock-supervisor-scheduler",
    ".lock-singleton",
    ".lock-web",
    ".lock-worker",
    ".lock-scheduler",
    ".lock",  # legacy pre-split singleton name
)


def _tail_bytes(path: Path | None, max_bytes: int = _TAIL_BYTES_DEFAULT) -> str:
    """Return the last ``max_bytes`` of ``path`` as a UTF-8 string.

    Empty string on any failure (missing file, permission denied,
    huge-then-truncated read). Pure read; never raises.
    """
    if path is None or not isinstance(path, Path):
        return ""
    try:
        if not path.is_file():
            return ""
        size = path.stat().st_size
        with open(path, "rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
            data = fh.read()
        return data.decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return ""


# Match the chunk-1 atexit hook's exit line:
#   "[agntspace] Process <pid> exiting: <reason> (at <iso>)"
# OR the structured log line:
#   "Process exiting: <reason>"
_EXIT_LINE_RE = re.compile(
    r"Process(?:\s+\d+)?\s+exiting:\s*(?P<reason>[^\(]+?)(?:\s+\(at\s+(?P<ts>[^\)]+)\))?\s*$",
    re.MULTILINE,
)


def find_last_exit_record(log_text: str) -> dict | None:
    """Find the most recent ``Process exiting: <reason>`` line.

    Returns ``{"reason": str, "ts": str | None}`` or None.
    Pure function — no I/O.
    """
    if not log_text:
        return None
    last: dict | None = None
    for m in _EXIT_LINE_RE.finditer(log_text):
        reason = (m.group("reason") or "").strip()
        ts = (m.group("ts") or "").strip() or None
        if reason:
            last = {"reason": reason, "ts": ts}
    return last


def parse_supervisor_jsonl(text: str) -> list[dict]:
    """Parse a JSONL string into a list of event dicts.

    Per-line resilient: a corrupt line is skipped, not fatal. Lines
    without a recognized ``kind`` are kept verbatim — the caller
    can decide what to do with them.
    """
    events: list[dict] = []
    if not text:
        return events
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(obj, dict):
            events.append(obj)
    return events


def summarize_supervisor_events(
    events: list[dict],
    *,
    since_iso: str | None = None,
) -> dict:
    """Aggregate supervisor events into a summary dict.

    Returns counts by kind, the last event of each interesting kind,
    and a "recent" slice (newest 10) for printing.

    Optional ``since_iso``: if provided, only events with ``ts`` (epoch
    float) > parsed since are counted. Used to scope to "this session"
    or "today".
    """
    cutoff: float | None = None
    if since_iso:
        try:
            cutoff = datetime.fromisoformat(since_iso).timestamp()
        except Exception:  # noqa: BLE001
            cutoff = None

    counts: dict[str, int] = {}
    last_by_kind: dict[str, dict] = {}

    for ev in events:
        ts = ev.get("ts")
        if cutoff is not None and isinstance(ts, (int, float)) and ts < cutoff:
            continue
        kind = ev.get("kind", "")
        if not isinstance(kind, str) or not kind:
            continue
        counts[kind] = counts.get(kind, 0) + 1
        last_by_kind[kind] = ev

    # Latest-run scoping (2026-06-10): the verdict must reflect the most
    # recent supervisor RUN, not lifetime totals from the log tail. A
    # ``supervisor_crash_loop_break`` from last week must not poison the
    # verdict for a launcher that has since restarted cleanly. The run
    # boundary is the last ``supervisor_start`` event; when no start
    # marker exists in the tail (pre-marker logs, truncated tail), the
    # whole event list counts as one run — the legacy behavior.
    # Deliberately NOT filtered by ``since_iso``: latest-run is its own
    # scoping mechanism, orthogonal to the caller's time cutoff.
    run_start_idx = 0
    for i in range(len(events) - 1, -1, -1):
        if events[i].get("kind") == "supervisor_start":
            run_start_idx = i
            break
    latest_run_counts: dict[str, int] = {}
    for ev in events[run_start_idx:]:
        kind = ev.get("kind", "")
        if not isinstance(kind, str) or not kind:
            continue
        latest_run_counts[kind] = latest_run_counts.get(kind, 0) + 1

    return {
        "counts": counts,
        "last_by_kind": last_by_kind,
        "latest_run_counts": latest_run_counts,
        "recent": events[-10:],
        "total_events": len(events),
    }


def parse_lock_state(lock_path: Path | None, *, now: datetime | None = None) -> dict:
    """Read the vault process lock file and report state.

    Returns:
        ``{"present": bool, "pid": int | None, "started_at": str | None,
           "heartbeat_at": str | None, "heartbeat_age_seconds": float | None,
           "stale": bool}``

    "stale" means the heartbeat age exceeds a typical liveness threshold
    (60 seconds — the lock heartbeat fires every 10s, so 60s is 6
    missed beats). The actual ProcessLock's stale-reclaim threshold is
    30s but we use 60s here for "is the server even alive right now"
    leniency.
    """
    if lock_path is None or not lock_path.is_file():
        return {
            "present": False,
            "pid": None,
            "started_at": None,
            "heartbeat_at": None,
            "heartbeat_age_seconds": None,
            "stale": False,
        }

    try:
        text = lock_path.read_text(encoding="utf-8")
        data = json.loads(text)
    except Exception:  # noqa: BLE001
        return {
            "present": True,
            "pid": None,
            "started_at": None,
            "heartbeat_at": None,
            "heartbeat_age_seconds": None,
            "stale": True,
            "error": "lock_unreadable",
        }

    if not isinstance(data, dict):
        return {
            "present": True,
            "pid": None,
            "started_at": None,
            "heartbeat_at": None,
            "heartbeat_age_seconds": None,
            "stale": True,
            "error": "lock_malformed",
        }

    heartbeat_at = data.get("heartbeat_at")
    age_seconds: float | None = None
    stale = False
    try:
        if heartbeat_at:
            hb_dt = datetime.fromisoformat(heartbeat_at)
            now_dt = now or datetime.now(UTC)
            # Normalize to aware datetime — the lock writes ISO with
            # tzinfo. now defaults to UTC so subtraction works.
            if hb_dt.tzinfo is None:
                hb_dt = hb_dt.replace(tzinfo=UTC)
            age_seconds = (now_dt - hb_dt).total_seconds()
            stale = age_seconds > 60.0
    except Exception:  # noqa: BLE001
        age_seconds = None
        stale = True

    return {
        "present": True,
        "pid": data.get("pid"),
        "started_at": data.get("started_at"),
        "heartbeat_at": heartbeat_at,
        "heartbeat_age_seconds": age_seconds,
        "stale": stale,
    }


def resolve_lock_state(
    *,
    lock_file: Path | None = None,
    vault_dir: Path | None = None,
    now: datetime | None = None,
) -> dict:
    """Resolve the BEST lock state across every known lock filename.

    Candidates, in order: the explicit ``lock_file`` (back-compat /
    test override) followed by ``vault_dir / <name>`` for every name in
    ``_KNOWN_LOCK_NAMES``. Selection:

      1. The first FRESH lock (present, heartbeat within the liveness
         window) wins — priority order puts supervisor locks first.
      2. No fresh lock → the stale lock with the YOUNGEST heartbeat
         (most informative corpse for the report).
      3. Nothing present → the canonical not-present shape.

    The returned dict is ``parse_lock_state``'s shape plus a
    ``lock_name`` key (filename of the chosen lock, or None) so the
    report can say WHICH lock proved liveness. Pure reads; never raises.
    """
    candidates: list[Path] = []
    if lock_file is not None:
        candidates.append(lock_file)
    if vault_dir is not None and isinstance(vault_dir, Path):
        candidates.extend(vault_dir / name for name in _KNOWN_LOCK_NAMES)

    best_stale: dict | None = None
    for path in candidates:
        state = parse_lock_state(path, now=now)
        if not state.get("present"):
            continue
        state["lock_name"] = path.name
        if not state.get("stale"):
            return state  # first fresh candidate in priority order wins
        age = state.get("heartbeat_age_seconds")
        best_age = (best_stale or {}).get("heartbeat_age_seconds")
        # Younger heartbeat = more informative. None age (unreadable /
        # malformed lock) loses to any numeric age.
        if best_stale is None or (
            isinstance(age, (int, float))
            and (not isinstance(best_age, (int, float)) or age < best_age)
        ):
            best_stale = state

    if best_stale is not None:
        return best_stale

    empty = parse_lock_state(None, now=now)
    empty["lock_name"] = None
    return empty


def find_latest_faulthandler_section(crash_text: str) -> str | None:
    """Return the most recent faulthandler dump section, or None.

    Sections are delimited by lines like:
        ``=== faulthandler armed at 2026-05-05T08:25:06+00:00 pid=12345 ===``

    The marker line itself signals "faulthandler was installed during this
    process boot" — it is NOT a crash. A real crash leaves a traceback
    AFTER the marker. So the function returns the content STRICTLY AFTER
    the last marker, stripped. ``None`` when:
      - the input is empty,
      - no marker is found,
      - the latest marker has no content after it (clean shutdown — the
        canonical false-positive class this defends against).

    Bug history (CLAUDE.md session 2026-05-05): the original implementation
    returned ``crash_text[last.start():]``, which includes the marker
    line. A bare marker (clean shutdown) was therefore non-empty and the
    function returned the marker as if a crash had occurred — every clean
    shutdown was reported as "Native crash recorded in crash.log" by
    ``agntspace why-down``. Fixed 2026-05-11 night-3.
    """
    if not crash_text:
        return None
    marker_re = re.compile(r"^===\s+faulthandler armed at .+\s+===\s*$", re.MULTILINE)
    matches = list(marker_re.finditer(crash_text))
    if not matches:
        return None
    last = matches[-1]
    # Skip past the marker line itself. ``last.end()`` lands just before
    # the trailing ``\n`` of the marker line in MULTILINE mode; the
    # ``.strip()`` below removes that newline plus any whitespace either
    # side, so we read PURELY the post-marker content.
    section = crash_text[last.end() :].strip()
    return section if section else None


def analyze_post_mortem(
    *,
    supervisor_log: Path | None = None,
    agntspace_log: Path | None = None,
    crash_log: Path | None = None,
    lock_file: Path | None = None,
    vault_dir: Path | None = None,
    health_ok: bool | None = None,
    now: datetime | None = None,
) -> dict:
    """Synthesize a structured post-mortem report.

    All inputs are paths the caller resolves; this function does the
    bounded reads + parsing. Returns a dict suitable for both
    machine-readable consumption (e.g. ``/api/health/why-down``) and
    pretty-printing by the CLI command.

    Liveness inputs (strongest signal wins):

    * ``health_ok`` — caller-provided result of a live ``/api/health``
      probe. ``True`` = server definitively running (overrides every
      log-derived signal). ``False`` = connection refused (nothing
      listening — but a fresh lock heartbeat still wins, because the
      event loop can wedge for minutes during graph builds while the
      process is alive). ``None`` = not probed / inconclusive.
      The analyzer stays a pure function — the caller does the probe.

    * ``vault_dir`` — when given, EVERY known lock name
      (``_KNOWN_LOCK_NAMES``: multiplexed/singleton supervisors,
      per-kind children, legacy ``.lock``) is checked and the freshest
      wins. ``lock_file`` remains as a single-path explicit override
      for back-compat; both may be passed (the explicit path is
      checked first).

    Shape::

        {
            "lock_state": {present, pid, lock_name, ...},
            "health_ok": bool | None,
            "last_exit": {"reason": str, "ts": str | None} | None,
            "supervisor": {counts, latest_run_counts, last_by_kind,
                           recent, total_events},
            "crash": {"present": bool, "section": str | None},
            "verdict": str,  # one-line human summary
            "verdict_kind": str,  # machine-friendly: "running_clean" |
                                  # "running_unhealthy" | "down_clean" |
                                  # "down_crash" | "down_unknown" |
                                  # "down_crash_loop_break"
        }
    """
    now_dt = now or datetime.now(UTC)

    sup_text = _tail_bytes(supervisor_log)
    sup_events = parse_supervisor_jsonl(sup_text)
    sup_summary = summarize_supervisor_events(sup_events)

    agnt_text = _tail_bytes(agntspace_log)
    last_exit = find_last_exit_record(agnt_text)

    crash_text = _tail_bytes(crash_log)
    crash_section = find_latest_faulthandler_section(crash_text)

    lock_state = resolve_lock_state(
        lock_file=lock_file, vault_dir=vault_dir, now=now_dt,
    )

    verdict, verdict_kind = _build_verdict(
        lock_state=lock_state,
        last_exit=last_exit,
        supervisor=sup_summary,
        crash_present=crash_section is not None,
        health_ok=health_ok,
    )

    return {
        "lock_state": lock_state,
        "health_ok": health_ok,
        "last_exit": last_exit,
        "supervisor": sup_summary,
        "crash": {
            "present": crash_section is not None,
            "section": crash_section,
        },
        "verdict": verdict,
        "verdict_kind": verdict_kind,
    }


def _build_verdict(
    *,
    lock_state: dict,
    last_exit: dict | None,
    supervisor: dict,
    crash_present: bool,
    health_ok: bool | None = None,
) -> tuple[str, str]:
    """Render a one-line verdict + machine-friendly kind. Pure helper.

    Liveness precedence (2026-06-10): a live ``/api/health`` 2xx OR a
    fresh lock heartbeat means RUNNING — historic supervisor.log events
    never override a live signal. Crash decisions use the LATEST
    supervisor run's counts (events since the last ``supervisor_start``),
    not lifetime totals from the log tail; falls back to lifetime
    ``counts`` for pre-latest_run_counts callers.
    """
    sup_counts: dict[str, int] = supervisor.get("counts", {})  # type: ignore[assignment]
    latest_counts: dict[str, int] = supervisor.get(  # type: ignore[assignment]
        "latest_run_counts", sup_counts,
    )

    # Currently running? Live health probe is the strongest signal; a
    # fresh lock heartbeat is next (the health endpoint can time out for
    # minutes while the event loop is wedged on a graph build, so
    # ``health_ok is False`` must NOT override a fresh heartbeat).
    lock_fresh = bool(lock_state.get("present")) and not lock_state.get("stale")
    running = health_ok is True or lock_fresh

    if running:
        pid = lock_state.get("pid")
        pid_str = f"pid={pid}" if pid is not None else "pid unknown"
        # Live process — verdict reflects health. Only THIS run's
        # crashes count; a crash from a prior launcher run is history.
        crashes = latest_counts.get("child_crashed", 0)
        if health_ok is False and lock_fresh:
            return (
                f"Server is running ({pid_str}, lock heartbeat fresh) but "
                f"/api/health refused the connection. The process is alive; "
                f"the web listener may still be booting or has died.",
                "running_unhealthy",
            )
        if crashes > 0:
            return (
                f"Server is running ({pid_str}) but the "
                f"launcher has logged {crashes} child crash(es) this run. "
                f"Check 'agntspace why-down' history.",
                "running_unhealthy",
            )
        if not lock_fresh:
            # Running proven by the health probe alone — no lock found
            # (e.g. lock files live in a different vault than configured).
            return (
                "Server is running cleanly (/api/health responded; no "
                "fresh lock file found — check vault configuration).",
                "running_clean",
            )
        age = lock_state.get("heartbeat_age_seconds")
        age_str = f"{age:.0f}s" if isinstance(age, (int, float)) else "?"
        lock_name = lock_state.get("lock_name")
        via = f", via {lock_name}" if lock_name else ""
        return (
            f"Server is running cleanly ({pid_str}, "
            f"heartbeat {age_str} ago{via}).",
            "running_clean",
        )

    # Server is down. Pick the most informative reason — scoped to the
    # LATEST supervisor run so a crash-loop break from a previous run
    # (since restarted) doesn't masquerade as the current state.
    if "supervisor_crash_loop_break" in latest_counts:
        return (
            "Server is down. The launcher hit its crash-loop break — "
            "5+ unclean exits in 5 minutes. Manual intervention required.",
            "down_crash_loop_break",
        )

    if crash_present:
        return (
            "Server is down. A native crash was recorded (see crash.log "
            "for the faulthandler traceback).",
            "down_crash",
        )

    if last_exit and last_exit.get("reason"):
        reason = last_exit["reason"]
        if "lifespan_clean_shutdown" in reason or "no_reason_recorded" in reason:
            return (
                f"Server is down. Last exit was clean: {reason}.",
                "down_clean",
            )
        if "memory_ceiling_exceeded" in reason:
            return (
                f"Server is down. Last exit: {reason}. Restart to recover.",
                "down_crash",
            )
        return (
            f"Server is down. Last recorded reason: {reason}.",
            "down_crash",
        )

    return (
        "Server is down. No exit reason was recorded — likely a hard "
        "kill (SIGKILL, OOM, Task Manager, power loss). External "
        "supervisor (Task Scheduler / systemd / launchd) should restart "
        "it on the next trigger.",
        "down_unknown",
    )


def format_human_report(analysis: dict) -> str:
    """Pretty-print an analyze_post_mortem result for the CLI.

    Returns a multi-line string suitable for ``console.print`` / stdout.
    No color codes — caller can apply Rich markup if desired.
    """
    lines: list[str] = []
    lines.append(analysis.get("verdict", "(no verdict)"))
    lines.append("")

    lock = analysis.get("lock_state") or {}
    if lock.get("present"):
        age = lock.get("heartbeat_age_seconds")
        age_str = f"{age:.0f}s ago" if age is not None else "?"
        stale_str = " [STALE]" if lock.get("stale") else ""
        name_str = f" ({lock.get('lock_name')})" if lock.get("lock_name") else ""
        lines.append(
            f"  Lock file:     pid={lock.get('pid')} "
            f"started_at={lock.get('started_at') or '?'} "
            f"heartbeat={age_str}{stale_str}{name_str}"
        )
    else:
        lines.append("  Lock file:     not present (server hasn't been started recently)")

    if "health_ok" in analysis:
        health_ok = analysis.get("health_ok")
        if health_ok is True:
            lines.append("  Health probe:  /api/health responded (2xx)")
        elif health_ok is False:
            lines.append("  Health probe:  connection refused (nothing listening)")
        else:
            lines.append("  Health probe:  inconclusive (timeout or not probed)")

    last_exit = analysis.get("last_exit")
    if last_exit:
        reason = last_exit.get("reason") or "?"
        ts = last_exit.get("ts") or "?"
        lines.append(f"  Last exit:     {reason} (at {ts})")
    else:
        lines.append("  Last exit:     no exit line found in agntspace.log")

    sup = analysis.get("supervisor") or {}
    counts: dict[str, int] = sup.get("counts") or {}  # type: ignore[assignment]
    if counts:
        crash_count = counts.get("child_crashed", 0)
        clean_count = counts.get("child_exited_clean", 0)
        spawn_count = counts.get("child_spawned", 0)
        loop_break = counts.get("supervisor_crash_loop_break", 0)
        lines.append(
            f"  Supervisor:    {spawn_count} spawn(s), {clean_count} clean exit(s), "
            f"{crash_count} crash(es), {loop_break} crash-loop break(s)"
        )
    else:
        lines.append("  Supervisor:    no events logged (launcher hasn't run, or log is empty)")

    crash = analysis.get("crash") or {}
    if crash.get("present"):
        lines.append("  Native crash:  recorded in crash.log (see file for traceback)")
    else:
        lines.append("  Native crash:  none recorded")

    # Recent supervisor events
    recent = sup.get("recent") or []
    if recent:
        lines.append("")
        lines.append("  Recent launcher events (newest last):")
        for ev in recent[-5:]:  # last 5 for compact output
            kind = ev.get("kind", "?")
            ts = ev.get("ts")
            ts_str = ""
            if isinstance(ts, (int, float)):
                try:
                    ts_str = datetime.fromtimestamp(ts, tz=UTC).strftime("%H:%M:%S")
                except Exception:  # noqa: BLE001
                    ts_str = "?"
            lines.append(f"    {ts_str:>8s}  {kind}")

    return "\n".join(lines)
