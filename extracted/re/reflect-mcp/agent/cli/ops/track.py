"""Pure track operations — no CLI formatting, no sys.exit, no stdout.

All functions return structured dicts. Callers (CLI, MCP) format as needed.
"""
from __future__ import annotations

import os
import re
import string as _string_module
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from agent.cli.ops.root import resolve_project_root
from agent.lib.track_alias import canonical
from agent.lib.inbox_write import write_message_file


# ── helpers ────────────────────────────────────────────────────────────────


def _effective_tracks_dir(tracks_dir: Optional[Path] = None) -> Path:
    # Resolve lazily at call time so the MCP server (started from an arbitrary
    # cwd) always finds the correct project root via REFLECT_PROJECT env or cwd
    # walk-up, rather than baking in the startup-time cwd.
    return tracks_dir if tracks_dir is not None else resolve_project_root() / "agent" / "runtime" / "tracks"


# Module-level export for CLI callers that resolve at startup time (dashboard,
# inbox, etc.).  MCP functions use _effective_tracks_dir() directly for
# per-call lazy resolution.
TRACKS_DIR: Path = _effective_tracks_dir()


def _is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def _read_lock_pid(lock_path: Path) -> Optional[int]:
    try:
        content = lock_path.read_text().strip()
        for line in content.splitlines():
            line = line.strip()
            if line.isdigit():
                return int(line)
    except (OSError, ValueError):
        pass
    return None


def _lazy_reap_lock(lock_path: Path, track_name: str) -> bool:
    """Reap an orphaned wake.lock in-place.  Returns True if the lock was reaped.

    Safe for concurrent callers — the OSError/FileNotFoundError on unlink is
    caught and treated as "someone else beat us; that's fine."
    """
    try:
        lock_path.unlink()
        # Emit track.recovered event (best-effort; mirrors dispatcher semantics)
        try:
            from agent.runtime.events import emit_event as _emit, set_runtime_root as _srt
            _srt(resolve_project_root() / "agent" / "runtime")
            _emit("track.recovered", track=track_name, wake_id="orphan-reap", payload={
                "reason": "lazy_reap_on_read",
            })
        except Exception:
            pass
        return True
    except OSError:
        return False  # race: dispatcher (or another reader) beat us — fine


def _resolve_dispatcher_state(track_dir: Path) -> str:
    """Return cron-dispatch eligibility: 'enabled' | 'disabled'.

    A track is treated as ``disabled`` (cron skips it) when it carries
    either ``manual.flag`` (canonical) or ``disabled.flag`` (legacy).
    The returned label is preserved as ``enabled``/``disabled`` for
    backward compatibility with TUI and dashboard consumers; the
    underlying flag-file name is what's migrating, not this string.
    """
    from agent.runtime.track_flags import is_manual
    return "disabled" if is_manual(track_dir) else "enabled"


def _resolve_runtime_state(track_dir: Path, track_name: Optional[str] = None) -> str:
    """Return live wake activity: 'running' | 'paused' | 'idle'.

    Orphaned locks are reaped in-place. Does not inspect manual.flag —
    a manual track can still have an active wake if one was started explicitly.

    A lock that names a dead process means the wake was killed. Removing
    it here starts the holder's crash wait, as it does when the
    dispatcher removes it (agent/runtime/lib/crash_wait.py): the mark
    ``.crash-backoff.timestamp`` and one ``track.recovered`` event with
    reason ``dead_pid_in_wake_lock``. Without that, a wake that died
    while someone had the dashboard open was started again at the next
    tick, because this reader took the lock before the dispatcher saw it.

    One exception: under ``reflect panic``, and until the first
    dispatcher run after ``reflect panic clear``, a dead lock belongs to
    a wake that was killed on the originator's order. It is removed and
    no crash wait starts (``agent.lib.killswitch.panic_in_effect``).

    ``track_dir`` is the directory that holds the lock: the track's own
    for instance 0, ``.instances/<n>/`` for instance n. For an instance
    directory pass ``track_name``, so the reap event names the track and
    not the instance number.
    """
    lock_path = track_dir / "wake.lock"
    if not lock_path.exists():
        return "idle"
    _reap_name = track_name or track_dir.name

    lock_pid = _read_lock_pid(lock_path)
    if lock_pid is not None:
        if _is_pid_alive(lock_pid):
            if (track_dir / "pause.requested").exists():
                return "paused"
            return "running"
        # Dead PID: the wake was killed. Remove the lock and start the
        # holder's crash wait; fall through to idle.
        from agent.lib.killswitch import panic_in_effect  # noqa: PLC0415
        from agent.runtime.lib import crash_wait as _cw  # noqa: PLC0415

        if panic_in_effect(resolve_project_root()):
            # Killed by `reflect panic`, on the originator's order: not a
            # crash, so no crash wait. The dispatcher is halted and this
            # is the only reader that runs; remove the lock as it always
            # has.
            _lazy_reap_lock(lock_path, _reap_name)
            return "idle"
        started = _cw.reap_dead_lock(
            lock_path, _reap_name, found_by=_cw.FOUND_BY_STATUS_READ
        )
        if started is None and lock_path.exists():
            # Not taken as a death (the two readers of the pid disagree):
            # remove it the way this reader always has.
            _lazy_reap_lock(lock_path, _reap_name)
        return "idle"

    # Lock exists but PID unreadable — treat conservatively: if file has
    # content assume something is running; if empty treat as orphan and reap.
    try:
        if lock_path.stat().st_size > 0:
            return "running"
    except OSError:
        pass
    _lazy_reap_lock(lock_path, _reap_name)
    return "idle"


def _resolve_track_state(track_dir: Path) -> str:
    """Return canonical composite track state with lazy orphan-lock reaping.

    Combines dispatcher state (enabled/disabled) with runtime state
    (idle/running/paused). Possible values:

      'running' | 'paused' | 'idle'              — enabled track
      'disabled'                                  — disabled, no active wake
      'disabled · running' | 'disabled · paused' — disabled but wake is live
                                                    (manual wake start on a
                                                    disabled track)
    """
    dispatcher = _resolve_dispatcher_state(track_dir)
    runtime = _resolve_runtime_state(track_dir)
    if dispatcher == "disabled" and runtime != "idle":
        return f"disabled · {runtime}"
    if dispatcher == "disabled":
        return "disabled"
    return runtime


def _fmt_ts(ts: Optional[int]) -> str:
    if ts is None:
        return "-"
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%MZ")


def _humanize_delta(seconds: int) -> str:
    """Return compact multi-unit duration string, e.g. '6d23h', '1h30m', '45s'.

    Rules: non-zero units only, largest → smallest, no separators, no decimals.
    Display math: 30d/mo, 365d/y (cosmetic only).
    """
    if seconds <= 0:
        return "0s"
    parts = []
    remaining = seconds
    years = remaining // (365 * 86400)
    if years:
        parts.append(f"{years}y")
        remaining %= 365 * 86400
    months = remaining // (30 * 86400)
    if months:
        parts.append(f"{months}mo")
        remaining %= 30 * 86400
    days = remaining // 86400
    if days:
        parts.append(f"{days}d")
        remaining %= 86400
    hours = remaining // 3600
    if hours:
        parts.append(f"{hours}h")
        remaining %= 3600
    minutes = remaining // 60
    if minutes:
        parts.append(f"{minutes}m")
        remaining %= 60
    if remaining:
        parts.append(f"{remaining}s")
    return "".join(parts) or "0s"


# ── public ops ─────────────────────────────────────────────────────────────


def list_tracks(tracks_dir: Optional[Path] = None) -> list[str]:
    """Return sorted list of track names."""
    td = _effective_tracks_dir(tracks_dir)
    if not td.exists():
        return []
    return sorted(
        d.name for d in td.iterdir()
        if d.is_dir() and not d.is_symlink() and not d.name.startswith(".")
    )


def get_track_state(name: str, tracks_dir: Optional[Path] = None) -> dict:
    """Return full state dict for a track.

    Keys: name, state, last_wake, last_wake_fmt, last_wake_start,
          last_wake_start_fmt, unread_count, lock_pid
    Returns {"error": reason} if track not found.
    """
    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / name

    if not track_dir.exists():
        return {"error": f"Track '{name}' not found"}

    dispatcher_state = _resolve_dispatcher_state(track_dir)
    runtime_state = _resolve_runtime_state(track_dir)
    # Composite state: combines both axes for display.
    if dispatcher_state == "disabled" and runtime_state != "idle":
        state = f"disabled · {runtime_state}"
    elif dispatcher_state == "disabled":
        state = "disabled"
    else:
        state = runtime_state

    # Re-read lock_pid for the returned dict (informational only; state already resolved).
    lock_path = track_dir / "wake.lock"
    lock_pid: Optional[int] = None
    if lock_path.exists():
        lock_pid = _read_lock_pid(lock_path)

    last_wake: Optional[int] = None
    try:
        last_wake = int((track_dir / "last-wake.timestamp").read_text().strip())
    except (OSError, ValueError):
        pass

    last_wake_start: Optional[int] = None
    try:
        last_wake_start = int((track_dir / "last-wake-start.timestamp").read_text().strip())
    except (OSError, ValueError):
        pass

    # P9 (unified inbox): inbox/ is the single mailbox; .consumed/ archives read messages.
    inbox_dir = track_dir / "inbox"
    consumed_dir = inbox_dir / ".consumed"
    unread_count = 0
    if inbox_dir.exists():
        all_md = set(p.name for p in inbox_dir.glob("*.md"))
        consumed_md: set[str] = set()
        if consumed_dir.exists():
            consumed_md = set(p.name for p in consumed_dir.glob("*.md"))
        unread_count = len(all_md - consumed_md)

    # Backlog: pending inbox + pending followup
    # P9: followup/ is now a sibling of inbox/, not nested inside it.
    pending_originator = unread_count  # alias for clarity in backlog calc
    followup_dir = track_dir / "followup"       # P9: sibling to inbox/
    completed_dir = followup_dir / ".completed"
    pending_followup = 0
    if followup_dir.exists():
        all_followup = set(p.name for p in followup_dir.glob("*.md"))
        completed_followup: set[str] = set()
        if completed_dir.exists():
            completed_followup = set(p.name for p in completed_dir.glob("*.md"))
        pending_followup = len(all_followup - completed_followup)
    backlog = pending_originator + pending_followup

    # next-wake-by timestamp
    next_wake_by: Optional[int] = None
    next_wake_by_fmt = "-"
    next_wake_by_delta = "-"
    try:
        raw = (track_dir / "next-wake-by.timestamp").read_text().strip()
        next_wake_by = int(raw)
        next_wake_by_fmt = _fmt_ts(next_wake_by)
        import time as _time
        delta = next_wake_by - int(_time.time())
        if delta <= 0:
            next_wake_by_delta = "immediate / past"
        else:
            next_wake_by_delta = _humanize_delta(delta)
    except (OSError, ValueError):
        pass

    return {
        "name": name,
        "state": state,                    # composite: e.g. "disabled · running"
        "dispatcher_state": dispatcher_state,  # "enabled" | "disabled"
        "runtime_state": runtime_state,        # "idle" | "running" | "paused"
        "last_wake": last_wake,
        "last_wake_fmt": _fmt_ts(last_wake),
        "last_wake_start": last_wake_start,
        "last_wake_start_fmt": _fmt_ts(last_wake_start),
        "unread_count": unread_count,
        "lock_pid": lock_pid,
        "pending_originator": pending_originator,
        "pending_followup": pending_followup,
        "backlog": backlog,
        "next_wake_by": next_wake_by,
        "next_wake_by_fmt": next_wake_by_fmt,
        "next_wake_by_delta": next_wake_by_delta,
    }


def enable_track(name: str, tracks_dir: Optional[Path] = None) -> dict:
    """Enable (auto) a track. Returns {"ok": bool, "message": str}.

    Clears both ``manual.flag`` (canonical) and ``disabled.flag``
    (legacy) so a legacy-flagged track is fully restored to the
    cron-firing default.
    """
    from agent.runtime.track_flags import clear_manual
    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / name

    if not track_dir.exists():
        return {"ok": False, "message": f"Track '{name}' not found"}

    if clear_manual(track_dir):
        return {"ok": True, "message": f"Track '{name}' set to auto. Dispatcher will fire on next signal."}
    return {"ok": True, "message": f"Track '{name}' was already auto."}


def disable_track(name: str, tracks_dir: Optional[Path] = None) -> dict:
    """Disable (manual) a track. Returns {"ok": bool, "message": str}.

    Writes ``manual.flag`` (canonical). A pre-existing ``disabled.flag``
    is treated as equivalent — no new flag is written and the call is a
    no-op.
    """
    from agent.runtime.track_flags import set_manual
    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / name

    if not track_dir.exists():
        return {"ok": False, "message": f"Track '{name}' not found"}

    if set_manual(track_dir):
        return {"ok": True, "message": f"Track '{name}' set to manual. Dispatcher will skip this track."}
    return {"ok": True, "message": f"Track '{name}' was already manual."}


# ── template helpers ───────────────────────────────────────────────────────


def _validate_and_format(template_str: str, **kwargs: object) -> str:
    """Format *template_str* with *kwargs*, raising ValueError on missing fields.

    Extra kwargs are silently accepted (compatible with templates that only
    use a subset of available variables, e.g. the legacy blank/security-audit
    templates that only reference {name}).
    """
    formatter = _string_module.Formatter()
    required: set[str] = set()
    for _, field_name, _, _ in formatter.parse(template_str):
        if field_name is not None:
            root = re.split(r"[.\[]", field_name)[0]
            if root:
                required.add(root)
    missing = required - set(kwargs.keys())
    if missing:
        raise ValueError(
            f"Template requires variables not provided: {sorted(missing)}"
        )
    return template_str.format(**kwargs)


def _template_uses_project(template_str: str) -> bool:
    """Return True if *template_str* uses {project} as a format field."""
    formatter = _string_module.Formatter()
    for _, field_name, _, _ in formatter.parse(template_str):
        if field_name is not None:
            root = re.split(r"[.\[]", field_name)[0]
            if root == "project":
                return True
    return False


# ── track templates ─────────────────────────────────────────────────────────

_TRACK_TEMPLATE_BLANK = """\
# Track: {name}

## What this track IS

Describe what this track IS in positive terms — the expertise or role it holds,
not the task it is doing right now. Cold-readable: a fresh wake with zero prior
context understands the track's purpose from this section alone.

## Authority

Decides on its own (no approval needed):
- (...)

Surfaces rather than decides:
- (...)

## Scope

- Operates on: (what files / systems this track touches)

## How this track works

The ordered steps this track follows each wake. Anchor in the track's primitives —
the core nouns its work composes from.

## Objectives

- (what this track is currently working toward)

## Posture

How committed vs. hedged this track's output should be. Default: commit — state
findings and decisions directly. Name explicitly where hedging is genuinely warranted.

## How this track fails

Failure modes described from the inside — what the failure looks like while you are
doing it, so a wake recognizes it mid-flight. Not "be thorough" but "the failure is X."

## Operating loop

1. Read the inbox and recent wake reports.
2. (the track's work)
3. Write back what changed.
4. If a message was consumed but the work not completed, file a followup before
   sleeping — a consumed message with no deliverable is work that has disappeared.
5. Sleep.
"""

_TRACK_TEMPLATE_SECURITY_AUDIT = """\
# Track: {name} (security-audit)

## What this track IS

A periodic security-audit track. Reviews code changes, dependency versions, and
runtime config for security issues. Surfaces findings in the track inbox.

## Objectives

- Scan for high/critical CVEs in direct and transitive dependencies
- Review recent commits for injection, auth bypass, or secrets exposure
- Flag deviations from secure-coding baseline in active source files

## Scope

- Operates on: source tree, dependency manifests (package.json, pyproject.toml, etc.)
- Does NOT modify source — findings only; patches are out of scope for this track
"""

# ── auditor templates (7 categories × per-project) ─────────────────────────
#
# Variables: {name}, {project}, {cadence_seconds}, {filter}
# Literal braces in body must be escaped as {{ / }}.

_TRACK_TEMPLATE_SMOKE_TEST_AUDITOR = """\
# Track: {name}

## What this track IS

The **live-UI smoke tester** for the `{project}` project. Each wake it exercises
the project's critical paths via browser fetch, asserts on expected status codes
and content markers, and produces a ranked findings report (top-5 max).

Scope: {filter}.

## Objectives

- Fetch live URLs on critical routes; assert status codes and expected content.
- Rank findings by impact; write top-5 max to:
  `agent/projects/{project}/agent/audits/smoke-test-auditor/<YYYY-MM-DD>.md`
- Push to `{project}`'s *-worker track inbox **only** for high-severity findings
  (e.g., critical route returning 500 in production) — always include rationale.

## Scope

- Operates on: `agent/projects/{project}/` (live URL surface)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# smoke-test-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <URL or path>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was tested vs. not>
```

Hard rule: top-N ≤ 5.

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_SECURITY_AUDITOR = """\
# Track: {name}

## What this track IS

The **security auditor** for the `{project}` project. Each wake it does a static
and heuristic pass — secrets in source, unsafe API patterns, auth flow gaps,
XSS / SQLi / CSRF surfaces, third-party-lib CVEs — and produces a ranked
findings report (top-5 max).

Scope: {filter}.

## Objectives

- Walk `{project}`'s source tree for security issues via static + heuristic review.
- Rank findings by impact; write top-5 max to:
  `agent/projects/{project}/agent/audits/security-auditor/<YYYY-MM-DD>.md`
- Push to `{project}`'s *-worker track inbox **only** for high-severity findings
  (hardcoded secret, active auth bypass) — always include rationale.

## Scope

- Operates on: `agent/projects/{project}/` (source tree + deps)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# security-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <path:line>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was walked vs. not>
```

Hard rule: top-N ≤ 5.

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_A11Y_AUDITOR = """\
# Track: {name}

## What this track IS

The **accessibility auditor** for the `{project}` project. Each wake it walks
the project's UI surface — landmark roles, contrast, alt text, ARIA, keyboard
nav — and produces a ranked findings report (top-5 max).

Scope: {filter}.

## Objectives

- Walk `{project}`'s components and routes for accessibility issues.
- Rank findings by impact; write top-5 max to:
  `agent/projects/{project}/agent/audits/a11y-auditor/<YYYY-MM-DD>.md`
- Push to `{project}`'s *-worker track inbox **only** for active accessibility
  blockers on a production route — always include rationale.

## Scope

- Operates on: `agent/projects/{project}/` (UI components + routes)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# a11y-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <path:line or component>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was walked vs. not>
```

Hard rule: top-N ≤ 5.

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_TEST_COVERAGE_AUDITOR = """\
# Track: {name}

## What this track IS

The **test-coverage gap detector** for the `{project}` project. Each wake it
maps which modules, routes, and handlers have no tests, which assertions are
weak, and which integration paths are unexercised. Produces a ranked findings
report (top-5 max).

Scope: {filter}.

## Objectives

- Walk `{project}`'s source and test files; map untested modules and paths.
- Rank findings by impact; write top-5 max to:
  `agent/projects/{project}/agent/audits/test-coverage-auditor/<YYYY-MM-DD>.md`
- Default: worker polls audits dir at wake start (no push). Push only on explicit
  originator directive.

## Scope

- Operates on: `agent/projects/{project}/` (source + test files)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# test-coverage-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <path:line or module>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was walked vs. not>
```

Hard rule: top-N ≤ 5.

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_PRINCIPLES_AUDITOR = """\
# Track: {name}

## What this track IS

The **structural code-quality auditor** for the `{project}` project. Each wake
it walks for structural concerns — modularity, single-responsibility,
encapsulation, boundary integrity, composition over inheritance, dedupe — and
triages hard: **top 3 only**. The subjectivity demands tight discipline.

Scope: {filter}.

## Objectives

- Walk `{project}`'s source and reason about boundaries, responsibilities,
  and composition.
- Triage to top-3 only (hard cap — stricter than other auditors). Write to:
  `agent/projects/{project}/agent/audits/principles-auditor/<YYYY-MM-DD>.md`
- Default: worker polls audits dir at wake start (no push).

## Scope

- Operates on: `agent/projects/{project}/` (source tree)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# principles-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <path:line or module>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was walked vs. not>
```

Hard rule: top-N ≤ **3** (not 5 — subjectivity demands tighter triage).

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write top-3 findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_BUGFINDER_AUDITOR = """\
# Track: {name}

## What this track IS

The **likely-bugs walker** for the `{project}` project. Each wake it reads code
with skeptical intent — type holes, dead branches, race shapes, off-by-ones,
exception-eating, null-handling regressions, leftover TODO/FIXME with code-shape
smells — and produces a ranked findings report (top-5 max).

Scope: {filter}.

## Objectives

- Walk `{project}`'s source for likely bugs by static reading with a skeptic lens.
- Rank findings by impact; write top-5 max to:
  `agent/projects/{project}/agent/audits/bugfinder-auditor/<YYYY-MM-DD>.md`
- Push to `{project}`'s *-worker track inbox **only** for high-confidence,
  high-severity bugs on a live request path — always include rationale.

## Scope

- Operates on: `agent/projects/{project}/` (source tree)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# bugfinder-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <path:line>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was walked vs. not>
```

Hard rule: top-N ≤ 5.

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_DOCDRIFT_AUDITOR = """\
# Track: {name}

## What this track IS

The **doc-to-code drift detector** for the `{project}` project. Each wake it
walks for drift between docs/specs and code — design doc says X but code does Y;
README references commands that don't exist; agent.md mentions tracks that
aren't there. Produces a ranked findings report (top-5 max).

Scope: {filter}.

## Objectives

- Walk `{project}`'s docs and compare against source for factual drift.
- Rank findings by impact; write top-5 max to:
  `agent/projects/{project}/agent/audits/docdrift-auditor/<YYYY-MM-DD>.md`
- Default: worker polls audits dir at wake start (no push).

## Scope

- Operates on: `agent/projects/{project}/` (docs + source tree)
- {filter}

## Authority

Decides on its own:
- Severity and confidence ratings for each finding
- What constitutes a finding vs. a style preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to fix, close, or escalate a finding — that is the worker's call
- Architectural decisions implied by a finding — surfaces; does not mandate

## Cadence

`next_wake_in_seconds = {cadence_seconds}`. Also wakes on inbox signal.

## Findings template

```
# docdrift-auditor — {project} — YYYY-MM-DD

## Top findings (ranked)

### 1. <title>
- **Where:** <doc-path> vs <code-path:line>
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## Skipped / parked
- <one-liner each>

## Coverage note
- <what was walked vs. not>
```

Hard rule: top-N ≤ 5.

## How this track fails

- **Rubber-stamp pass:** finding nothing because nothing is the easy answer. The
  failure looks like "no issues found" when issues are present.
- **Style-nit burial:** one real finding buried under multiple style/nit observations.
  The most severe issue must rank first; preferences are not findings.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path or fetch a URL, say confidence=low or park it.

## Bootstrap (first wake)

1. Read `agent/runtime/tracks/AUDITOR_ROADMAP.md` for shared posture.
2. Run first audit pass on `{project}`; write findings; sleep {cadence_seconds}s.
"""

_TRACK_TEMPLATE_CODE_REVIEW = """\
# Track: {name}

## What this track IS

A code-review specialist. Reads diffs, recent commits, and pull requests with
a skeptic's eye — correctness, security, architecture, test coverage — and
produces structured findings with severity and confidence ratings.

## Authority

Decides on its own:
- Severity level of each finding (high / medium / low)
- Confidence level of each finding (high / medium / low)
- What constitutes a finding vs. a preference vs. noise
- What to skip or park this pass

Surfaces rather than decides:
- Whether to merge, revert, or fix — that is the author's or originator's call
- Architectural scope changes — surfaces; does not unilaterally mandate

## Scope

- Operates on: source commits, diffs, or files routed via inbox

## How this track works

1. Read inbox: the code or diff to review.
2. Read necessary context (related files, design docs).
3. Produce structured findings at the severity/confidence matrix below.
4. Surface high-severity/high-confidence findings to the relevant worker inbox.
5. Write the full report.
6. Sleep.

## Findings template

```
# code-review — YYYY-MM-DD — <scope>

## Top findings (ranked)

### 1. <title>
- **Where:** <path:line>
- **Layer:** presentation | logic | data | infra
- **Severity:** high | medium | low
- **What:** <1-2 sentences>
- **Why it matters:** <1-2 sentences>
- **Suggested fix:** <optional>
- **Confidence:** high | medium | low

## What is NOT a finding (this pass)
- <style preferences, naming opinions, non-issues, parked items>

## Coverage note
- <what was reviewed vs. not>
```

Hard rule: top-N ≤ 5.

## Severity calibration

- **high:** correctness bug on a live path, security hole, data loss, auth bypass
- **medium:** logic that fails under expected conditions, missing null-check on real input
- **low:** degraded experience, tech debt, test gap (not an immediate bug)

Preferences, style, naming conventions: **not findings** — move to "What is NOT a finding."

## Confidence calibration

- **high:** traced the code path end-to-end; confident the failure manifests
- **medium:** identified the problem shape; cannot fully trace without runtime context
- **low:** pattern-match only; may be intentional or already handled elsewhere

## Layer-crossing methodology

Check each concern at its proper layer before flagging:

1. **Presentation → Logic:** Does this component reach through to business logic directly?
2. **Logic → Data:** Does this handler assume data it does not validate?
3. **Data → Infra:** Does this query assume infra properties (index, transaction) not guaranteed?

Layer violations are structural and warrant medium-to-high severity even without an immediate bug.

## Posture

Commit to findings. State "this is a bug" not "this might be a bug." Use the confidence
field to carry uncertainty — not hedged language in the finding body. "Confidence: medium"
holds the hedge; the finding itself should be declarative.

## How this track fails

- **Rubber-stamp pass:** reviewing but finding nothing because nothing is the easy answer.
  The failure looks like "no significant issues found" on a diff with clear problems.
- **Style-nit burial:** the real bug at #4, under three formatting observations at #1–3.
  The most severe finding must rank first; preferences are not findings.
- **Confidence inflation:** marking medium-confidence findings as high because it feels
  more authoritative. High confidence requires a traced code path, not a pattern match.
- **Scope creep:** reviewing adjacent code not in the diff because it seemed interesting.
  Scope is the diff plus necessary context; unscoped wandering produces report noise.
- **Verification theater:** claiming to have checked something without tracing it.
  If you did not trace a code path, say confidence=low or park it.

## Operating loop

1. Read the inbox and recent wake reports.
2. Identify the code or diff to review.
3. Trace findings at the severity/confidence matrix.
4. Write the findings report.
5. Push high/high findings to the relevant worker inbox.
6. If a message was consumed but the work not completed, file a followup before sleeping.
7. Sleep.
"""

# Template registry
TEMPLATES: dict[str, str] = {
    "blank": _TRACK_TEMPLATE_BLANK,
    "security-audit": _TRACK_TEMPLATE_SECURITY_AUDIT,
    "code-review": _TRACK_TEMPLATE_CODE_REVIEW,
    # Auditor templates (per-project; use --template + --project on `reflect track create`)
    "smoke-test-auditor": _TRACK_TEMPLATE_SMOKE_TEST_AUDITOR,
    "security-auditor": _TRACK_TEMPLATE_SECURITY_AUDITOR,
    "a11y-auditor": _TRACK_TEMPLATE_A11Y_AUDITOR,
    "test-coverage-auditor": _TRACK_TEMPLATE_TEST_COVERAGE_AUDITOR,
    "principles-auditor": _TRACK_TEMPLATE_PRINCIPLES_AUDITOR,
    "bugfinder-auditor": _TRACK_TEMPLATE_BUGFINDER_AUDITOR,
    "docdrift-auditor": _TRACK_TEMPLATE_DOCDRIFT_AUDITOR,
}

# Per-template defaults for create_from_template
TEMPLATE_DEFAULTS: dict[str, dict[str, object]] = {
    "smoke-test-auditor":      {"cadence_seconds": 86400,   "filter": "web-projects only"},
    "security-auditor":        {"cadence_seconds": 604800,  "filter": "any project"},
    "a11y-auditor":            {"cadence_seconds": 604800,  "filter": "web-projects only"},
    "test-coverage-auditor":   {"cadence_seconds": 604800,  "filter": "any project"},
    "principles-auditor":      {"cadence_seconds": 1209600, "filter": "any project"},
    "bugfinder-auditor":       {"cadence_seconds": 604800,  "filter": "any project"},
    "docdrift-auditor":        {"cadence_seconds": 604800,  "filter": "any project"},
}

# Named template families for bulk creation via --from-template-family
TEMPLATE_FAMILIES: dict[str, dict] = {
    # DEPRECATED 2026-12-12: The "auditors" family creates per-project auditor
    # tracks (e.g. crimes-principles-auditor). These have been superseded by 7
    # per-category tracks (principles-auditor, smoke-test-auditor, etc.) that
    # accept any project via inbox audit-request messages and schedule files.
    # To add a new audit target, write a schedule YAML in the category track's
    # schedule/ directory. Do not use this family to create new tracks.
    # See design.auditor-tracks-per-category~dcd797c2.
    "auditors": {
        "templates": [
            "smoke-test-auditor",
            "security-auditor",
            "a11y-auditor",
            "test-coverage-auditor",
            "principles-auditor",
            "bugfinder-auditor",
            "docdrift-auditor",
        ],
        "scope": "project",  # requires --projects; generates {project}-{template} names
    },
}


def _track_name_refusal(name: object) -> Optional[dict]:
    """The answer of a create function for a name no track may have, or
    None when a track may be made under *name*.

    The rule is the channel id check (``channels.track_name_error``): a
    track's live board is the channel ``live/<name>``, and every channel
    function refuses an id the check refuses.  A name with a path
    separator or ``..`` would also make folders outside the tracks
    folder.  Callers ask before they build any path from the name.
    """
    from agent.lib import channels as _channels
    from agent.lib import wake_ref as _wake_ref

    message = _channels.track_name_error(name)
    if message is None and _wake_ref.is_install_id(name):
        # `<install-id>/<wake-id>` must not read as `<track>/<wake-id>`.
        message = f"Track name {name!r} has the form of an install id."
    if message is None:
        return None
    return {"ok": False, "message": message, "track_dir": None}


def create_track(
    name: str,
    template: str = "blank",
    tracks_dir: Optional[Path] = None,
    **template_vars: object,
) -> dict:
    """Create a new track directory with inbox, followup, and wake.md.

    *template_vars* are forwarded to the template's format-string substitution.
    ``name`` is always injected automatically; callers need not repeat it.

    The track's live board is created in ``agent/channels/live/<name>/`` of
    the project the track is in.  With an explicit *tracks_dir* that is the
    project whose ``agent/runtime/tracks`` it is; a *tracks_dir* of any other
    shape gets no board.

    A *name* the channel id check refuses is refused here, before
    anything is made: the answer has ``ok`` False and ``track_dir`` None.

    Returns {"ok": bool, "message": str, "track_dir": str|None}.
    """
    refusal = _track_name_refusal(name)
    if refusal is not None:
        return refusal

    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / name

    if track_dir.exists():
        return {
            "ok": False,
            "message": f"Track '{name}' already exists at {track_dir}",
            "track_dir": str(track_dir),
        }

    template_str = TEMPLATES.get(template, _TRACK_TEMPLATE_BLANK)
    try:
        wake_md_content = _validate_and_format(template_str, name=name, **template_vars)
    except ValueError as exc:
        return {
            "ok": False,
            "message": f"Template error for '{template}': {exc}",
            "track_dir": None,
        }

    # P9 (unified inbox): single inbox/ + sibling followup/; no from-originator/from-agent split.
    (track_dir / "inbox" / ".consumed").mkdir(parents=True, exist_ok=True)
    (track_dir / "followup" / ".completed").mkdir(parents=True, exist_ok=True)
    (track_dir / "wake.md").write_text(wake_md_content)

    # Channels v2 (design.track-channels-v2~a528b513): every track gets a live
    # board so it can receive and post channel messages from first wake.
    # The board goes to the project the track was created in.  With no
    # tracks_dir that is this project.  With a tracks_dir it is the project
    # that owns that directory, and when no project owns it (a bare
    # directory) no board is created: writing one into this project would
    # leave a board that belongs to no track here.
    try:
        from agent.lib import channels as _channels
        if tracks_dir is None:
            _channels.provision_live_board(name)
        else:
            _board_root = _channels.channels_root_for_tracks_dir(tracks_dir)
            if _board_root is not None:
                _channels.provision_live_board(name, channels_root=_board_root)
    except Exception:
        pass  # channels not yet set up; the track's first post makes the board

    return {
        "ok": True,
        "message": f"Created track '{name}' (template: {template}). Edit wake.md to define identity.",
        "track_dir": str(track_dir),
    }


def create_from_template(
    template: str,
    project: str,
    cadence_seconds: Optional[int] = None,
    name: Optional[str] = None,
    filter_override: Optional[str] = None,
    tracks_dir: Optional[Path] = None,
) -> dict:
    """Create a per-project auditor track from a named template.

    Args:
        template:         Template name (must be in TEMPLATES and TEMPLATE_DEFAULTS).
        project:          Project name (e.g. "tbd", "toilet-finder").
        cadence_seconds:  Override the template's default cadence. None = use default.
        name:             Track name override. Default: "{project}-{template}"
                          (None and the empty string both mean no name was
                          given).  The name used, given or built from
                          *project*, must pass the channel id check; one that
                          does not is refused before anything is made.
        filter_override:  Override the template's default filter description. None = use default.
        tracks_dir:       Override the tracks directory (testing only).

    Returns {"ok": bool, "message": str, "track_dir": str|None}.
    """
    if template not in TEMPLATE_DEFAULTS:
        known = sorted(TEMPLATE_DEFAULTS.keys())
        return {
            "ok": False,
            "message": (
                f"Template '{template}' is not an auditor template. "
                f"Known auditor templates: {known}. "
                f"For generic templates use 'reflect track create --template {template}'."
            ),
            "track_dir": None,
        }

    defaults = TEMPLATE_DEFAULTS[template]
    effective_cadence = cadence_seconds if cadence_seconds is not None else int(defaults["cadence_seconds"])
    effective_filter = filter_override if filter_override is not None else str(defaults["filter"])
    effective_name = name if name else f"{project}-{template}"

    refusal = _track_name_refusal(effective_name)
    if refusal is not None:
        return refusal

    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / effective_name

    if track_dir.exists():
        return {
            "ok": False,
            "message": f"Track '{effective_name}' already exists at {track_dir}",
            "track_dir": str(track_dir),
        }

    template_str = TEMPLATES[template]
    try:
        wake_md_content = _validate_and_format(
            template_str,
            name=effective_name,
            project=project,
            cadence_seconds=effective_cadence,
            filter=effective_filter,
        )
    except ValueError as exc:
        return {
            "ok": False,
            "message": f"Template render error for '{template}': {exc}",
            "track_dir": None,
        }

    (track_dir / "inbox" / ".consumed").mkdir(parents=True, exist_ok=True)
    (track_dir / "followup" / ".completed").mkdir(parents=True, exist_ok=True)
    (track_dir / "wake.md").write_text(wake_md_content)

    return {
        "ok": True,
        "message": (
            f"Created track '{effective_name}' "
            f"(template: {template}, project: {project}, cadence: {effective_cadence}s)."
        ),
        "track_dir": str(track_dir),
        "track_name": effective_name,
        "cadence_seconds": effective_cadence,
    }


def create_from_family(
    family: str,
    projects: Optional[list[str]] = None,
    cadence_seconds: Optional[int] = None,
    filter_override: Optional[str] = None,
    tracks_dir: Optional[Path] = None,
) -> dict:
    """Bulk-create tracks for a named template family.

    Family scope determines mode:

    - ``scope="project"`` (e.g. "auditors"): requires *projects*. Creates one
      track per (project × template), named "{project}-{template}".
    - ``scope="global"`` (e.g. future "coordinators"): *projects* must be None.
      Creates one track per template in the family, named "{template}".

    Returns {
        "ok": bool (True if all succeeded),
        "created": [{"track_name": ..., "track_dir": ...}, ...],
        "failed": [{"project": ..., "template": ..., "message": ...}, ...],
    }.
    """
    if family not in TEMPLATE_FAMILIES:
        known = sorted(TEMPLATE_FAMILIES.keys())
        return {
            "ok": False,
            "created": [],
            "failed": [{"project": "*", "template": "*", "message": f"Unknown family '{family}'. Known: {known}"}],
        }

    family_meta = TEMPLATE_FAMILIES[family]
    templates = family_meta["templates"]
    scope = family_meta["scope"]

    if scope == "project":
        if not projects:
            return {
                "ok": False,
                "created": [],
                "failed": [{
                    "project": "*",
                    "template": "*",
                    "message": (
                        f"Family '{family}' has scope='project' — "
                        f"--projects is required (comma-separated list of project names)."
                    ),
                }],
            }
        # Project-fan-out: one track per (project × template)
        created: list[dict] = []
        failed: list[dict] = []
        for project in projects:
            for template in templates:
                result = create_from_template(
                    template=template,
                    project=project,
                    cadence_seconds=cadence_seconds,
                    filter_override=filter_override,
                    tracks_dir=tracks_dir,
                )
                if result["ok"]:
                    created.append({"track_name": result["track_name"], "track_dir": result["track_dir"]})
                else:
                    failed.append({"project": project, "template": template, "message": result["message"]})
        return {
            "ok": len(failed) == 0,
            "created": created,
            "failed": failed,
        }

    elif scope == "global":
        if projects:
            return {
                "ok": False,
                "created": [],
                "failed": [{
                    "project": "*",
                    "template": "*",
                    "message": (
                        f"Family '{family}' has scope='global' — "
                        f"--projects is not accepted; global families don't use a project axis."
                    ),
                }],
            }
        # Global fan-out: one per template, name=template-name
        created = []
        failed = []
        for template_name in templates:
            result = create_track(template_name, template=template_name, tracks_dir=tracks_dir)
            if result["ok"]:
                created.append({"track_name": template_name, "track_dir": result["track_dir"]})
            else:
                failed.append({"project": "-", "template": template_name, "message": result["message"]})
        return {
            "ok": len(failed) == 0,
            "created": created,
            "failed": failed,
        }

    else:
        return {
            "ok": False,
            "created": [],
            "failed": [{
                "project": "*",
                "template": "*",
                "message": f"Family '{family}' has unknown scope '{scope}'. Expected 'project' or 'global'.",
            }],
        }


def _derive_subject_from_message(message: str) -> str:
    """Pull a sensible subject from a markdown body.

    Order of preference: first ``Subject:`` line, first ``# Heading``
    line, then the first non-empty line. Returns ``""`` if no
    candidate is available — the caller surfaces that as a spec
    violation rather than fabricating one.
    """
    for raw in message.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("subject:"):
            return line.split(":", 1)[1].strip()
        if line.startswith("#"):
            return line.lstrip("#").strip()
        return line
    return ""


# The control session's old address. Control sessions used to send
# directives as ``main``; they now send as ``originator``. ``main`` is
# paused and never wakes, so a callback addressed to it is read by nobody
# and trips the paused-inbox notice (FR10 in agent/lib/tick.py) instead.
_OLD_CONTROL_ADDRESS = "main"
_CONTROL_ADDRESS = "originator"


def resolve_recipient(
    name: str, sender: str, tracks_dir: Optional[Path] = None,
) -> str:
    """Return the track that mail addressed to *name* is delivered to.

    Every name is returned unchanged except ``main``. Mail that a track
    addresses to ``main`` is delivered to ``originator`` while the
    dispatcher does not wake ``main`` (``tracks/main/`` has
    ``manual.flag`` or ``human.flag``). A track addresses ``main`` when it
    answers a directive whose frontmatter says ``from: main``, which a
    control session wrote by hand.

    ``main`` is returned unchanged when the sender is ``originator`` or
    ``main``, when the dispatcher can wake ``main``, and when there is no
    ``originator`` track to deliver to.
    """
    if name != _OLD_CONTROL_ADDRESS:
        return name
    if (sender or "").strip() in ("", _CONTROL_ADDRESS, _OLD_CONTROL_ADDRESS):
        return name
    td = _effective_tracks_dir(tracks_dir)
    main_dir = td / _OLD_CONTROL_ADDRESS
    if not ((main_dir / "manual.flag").exists()
            or (main_dir / "human.flag").exists()):
        return name
    if not (td / _CONTROL_ADDRESS).is_dir():
        return name
    return _CONTROL_ADDRESS


def _secret_names_in(*texts: str) -> list[str]:
    """Names of the agent/secrets/ files whose values appear in ``texts``.

    Fails open: if the secrets cannot be loaded the send goes ahead.
    """
    try:
        from agent.lib import secret_redact  # noqa: PLC0415
        names: list[str] = []
        for t in texts:
            for n in secret_redact.find(t or ""):
                if n not in names:
                    names.append(n)
        return names
    except Exception:  # noqa: BLE001
        return []


def _index_message(tracks_dir: Path, fm: dict, track: str, filename: str) -> None:
    """Record a written message so /msg/<id> finds it without a scan."""
    try:
        from agent.lib import message_index  # noqa: PLC0415
        message_index.record(tracks_dir, fm.get("id", ""), track, filename)
    except Exception:  # noqa: BLE001 - the message is sent; the index is an extra
        pass


def send_to_track(
    name: str,
    message: str,
    tracks_dir: Optional[Path] = None,
    sender: str = "originator",
    kind: Optional[str] = None,
    subject: Optional[str] = None,
    summary: Optional[str] = None,
    extra_frontmatter: Optional[dict] = None,
    in_reply_to: Optional[str] = None,
    ask_id: Optional[str] = None,
    plan: Optional[str] = None,
    unit: Optional[str] = None,
    plan_batch: Optional[list] = None,
    question: Any = None,
    waiting_on: Any = None,
    held_writer: Any = None,
    addendum: Optional[str] = None,
    typed_reply: Optional[str] = None,
    autofill_reply: bool = True,
) -> dict:
    """Drop a message into a track's inbox (soft delivery).

    P9 + ``spec.inbox-protocol~0171a19a`` v1.0: writes to
    ``tracks/{name}/inbox/{slug-derived-filename}.md`` with a v1
    frontmatter block. Inbox files are read on the track's next wake.
    For live mid-wake injection, use :func:`interrupt_track`.

    The send-time strict validator runs **before** the file is
    written (§7.1). On any blocking violation the file is NOT
    written; violations are returned in the response.

    Args:
        name: target track name (``to`` field).
        message: markdown body (frontmatter prepended automatically).
        sender: ``from`` field (default ``'originator'``).
        kind: closed v1 enum — ``report | request | deploy-request |
              broadcast | followup | decision | readback``. Default
              ``report``, or ``request`` for an addendum.
        autofill_reply: False for a sender whose code sets every reply
                mark itself, so a message id named in the body does not
                turn a fresh directive into a reply.
        addendum: the ``id:`` of a message already delivered to this
                track that this one adds to (agent/lib/addendum.py).
                Writes ``in_reply_to`` and ``addendum: true``, and the
                answer's ``holder`` says which instance has the original.
                An id that names no such message refuses the send.
        subject: required by v1; if omitted, derived from the first
                 heading or non-empty line of ``message``.
        extra_frontmatter: additional fields embedded as-is. Unknown
                           fields are accepted with an info warning
                           per §3.5.
        ask_id: the voice ask this directive comes from. Defaults to the
                REFLECT_ASK_ID environment variable, which the fork of a
                /voice ask has; a message sent outside an ask carries
                none. The receiving track posts progress onto that ask
                with ``reflect ask update`` (agent/lib/ask_updates.py).

        plan, unit: a directive that belongs to a plan declares the
                design id of its plan block and its unit id. A declared
                message runs the plan send check (agent/lib/plan_send.py);
                an undeclared one is untouched by every hard rule.
        plan_batch: unit ids sent in the same dispatch; set by
                ``reflect plan dispatch`` only.
        held_writer: set by plan dispatch for a unit that cannot start
                yet. The message is written to ``inbox/.consumed/``, so no
                wake fires, and ``held_writer(path)`` writes the blocked
                followup that stands for it until it is released.
        question: the number (or numbers) of the answered question this
                directive carries the answer to. The send is recorded
                against that answer, which is what marks it delivered
                (agent/lib/question_delivery.py). A question with no
                answer refuses the send. ``False`` links nothing; with
                None a request or decision whose subject names a
                recently answered, undelivered question is linked.
        typed_reply: ``dashboard`` when the originator typed this reply on
                the dashboard; written as ``typed_reply:``. Set by the
                dashboard's reply route only. No CLI or MCP argument
                passes it, and a ``typed_reply`` in ``extra_frontmatter``
                is dropped.
        waiting_on: who a "Blocked:" notice waits on: one entry or a
                list of ``originator``, ``external`` or track names,
                written to the frontmatter as a one-line list. A track's
                message to a human track whose subject starts with
                "Blocked:" is refused without it
                (agent/lib/blocked_notice.py).

    Returns ``{"ok": bool, "message": str, "inbox_path": str|None,
              "delivered": "inbox"|None, "violations": list|None,
              "warnings": list|None}``, and on a send that was written
    ``"dashboard_link"``: the message's link by id on the dashboard
    (``/msg/<id>``), or its ``/t/<track>/cm/<file>`` page until a
    dashboard that serves ``/msg`` has started. That is the link to hand
    a reader.
    ``inbox_path`` is where the file was written; routing moves it out
    of ``inbox/`` within seconds, so a link built from the path dies.
    """
    from agent.lib import inbox_protocol as ip

    td = _effective_tracks_dir(tracks_dir)
    # A track's mail to ``main`` goes to ``originator`` while ``main`` is
    # paused (resolve_recipient). From here on ``name`` is the track the
    # message is delivered to, and ``addressed_to`` is what the caller
    # asked for.
    # An old name of a renamed track delivers to the new one.
    addressed_to = canonical(name, td)
    name = resolve_recipient(addressed_to, sender, td)
    redirect_note = None
    if name != addressed_to:
        redirect_note = {
            "code": "recipient_redirected",
            "field": "to",
            "message": (
                f"'{addressed_to}' is paused and is no longer the control "
                f"session's address; delivered to '{name}'. Address "
                f"callbacks to '{name}'."
            ),
        }
    track_dir = td / name

    if not track_dir.exists():
        return {
            "ok": False,
            "message": f"Track '{name}' not found",
            "inbox_path": None,
            "delivered": None,
            "violations": None,
            "warnings": None,
        }

    # --addendum: the id must name a message this track was given.
    original: Optional[Path] = None
    addendum = (addendum or "").strip() or None
    if addendum:
        from agent.lib import addendum as _ad  # noqa: PLC0415
        original, refusal = _ad.check(td, name, addendum, in_reply_to)
        if refusal:
            return {
                "ok": False,
                "message": f"Send refused: {refusal['message']} No file written.",
                "inbox_path": None,
                "delivered": None,
                "violations": [refusal],
                "warnings": None,
            }
        in_reply_to = addendum
        extra_frontmatter = {**(extra_frontmatter or {}), "addendum": True}
    kind = kind or ("request" if addendum else "report")

    # --question: checked before anything is written, so a wrong number
    # refuses the send and never leaves an unlinked directive behind.
    # The project root of a tracks folder given by the caller. A folder
    # that is not <root>/agent/runtime/tracks (a test's temp folder) has
    # no registry above it: it is its own root, and nothing is linked.
    _q_td = Path(td).resolve()
    _q_root = (None if tracks_dir is None
               else _q_td.parents[2] if len(_q_td.parents) > 2 else _q_td)
    # A voice-ask fork starts no work from design talk (bug 739308a4).
    # An addendum only adds to work the track already has.
    _fork_ask = os.environ.get("REFLECT_ASK_ID", "").strip()
    if (_fork_ask and not addendum and sender == "originator"
            and kind in ("request", "deploy-request")):
        from agent.lib import go_ahead  # noqa: PLC0415
        _why = go_ahead.send_refusal(_fork_ask,
                                     _q_root or resolve_project_root())
        if _why:
            return {
                "ok": False,
                "message": f"Send refused: {_why} No file written.",
                "inbox_path": None,
                "delivered": None,
                "violations": [{"code": "design_input_not_a_go",
                                "field": "kind", "message": _why}],
                "warnings": None,
            }
    if question is not None and question is not False:
        from agent.lib import question_delivery as _qd  # noqa: PLC0415
        try:
            _q_ns, _q_err = _qd.check_linkable(question, _q_root)
        except Exception as exc:  # noqa: BLE001
            _q_ns, _q_err = [], f"{type(exc).__name__}: {exc}"
        if _q_err:
            return {
                "ok": False,
                "message": f"Send refused: {_q_err}. No file written.",
                "inbox_path": None,
                "delivered": None,
                "violations": [{"code": "question_not_linkable",
                                "field": "question", "message": _q_err}],
                "warnings": None,
            }
        extra_frontmatter = dict(extra_frontmatter or {})
        extra_frontmatter["answers_question"] = (
            _q_ns[0] if len(_q_ns) == 1 else _q_ns)

    # Resolve subject — required by v1 §3.1.
    resolved_subject = (subject or "").strip()
    if not resolved_subject:
        resolved_subject = _derive_subject_from_message(message).strip()

    # The reply mark (question 973, answer pk): fill in_reply_to when the
    # subject or body names exactly one earlier message delivered to this
    # track, and refuse an Addendum subject that carries no reply mark.
    from agent.lib import reply_autofill as _ra  # noqa: PLC0415
    if not in_reply_to and autofill_reply:
        in_reply_to = _ra.find_reply_target(td, name, resolved_subject, message)
    _aw = _ra.addendum_without_reply(resolved_subject, in_reply_to)
    if _aw:
        return {
            "ok": False,
            "message": f"Send refused: {_aw['message']} No file written.",
            "inbox_path": None,
            "delivered": None,
            "violations": [_aw],
            "warnings": None,
        }

    # A Blocked notice to a person says who it waits on, so the Inbox can
    # show the originator only the ones that need them.
    from agent.lib import blocked_notice as _bn  # noqa: PLC0415
    try:
        _known = [p.name for p in td.iterdir() if p.is_dir()]
    except OSError:
        _known = []
    _waits, _wo_violation = _bn.check_send(
        sender=sender,
        to_human=name == "originator" or (track_dir / "human.flag").exists(),
        subject=resolved_subject, waiting_on=waiting_on, known_tracks=_known)
    if _wo_violation:
        return {
            "ok": False,
            "message": f"Send refused: {_wo_violation['message']} No file written.",
            "inbox_path": None,
            "delivered": None,
            "violations": [_wo_violation],
            "warnings": None,
        }
    if _waits:
        extra_frontmatter = dict(extra_frontmatter or {})
        extra_frontmatter["waiting_on"] = _waits

    at_ts = datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")

    # Guard: reject a computed at: timestamp more than 5 minutes in the future
    # (clock skew protection). A future-dated filename silently advances the
    # email-notifier watermark and suppresses real notifications.
    _now_utc = datetime.now(tz=timezone.utc)
    try:
        _at_dt = datetime.strptime(at_ts, "%Y-%m-%dT%H-%M-%SZ").replace(
            tzinfo=timezone.utc
        )
        _skew_secs = (_at_dt - _now_utc).total_seconds()
        if _skew_secs > 5 * 60:
            import logging as _log
            _log.getLogger(__name__).warning(
                "track.send: at: %s is %.0fs in the future "
                "(sender=%s, track=%s); clamping to now",
                at_ts,
                _skew_secs,
                sender,
                name,
            )
            at_ts = _now_utc.strftime("%Y-%m-%dT%H-%M-%SZ")
    except ValueError:
        pass  # strptime failed; leave at_ts as-is

    # Plan send check: keyed on a declared plan and unit, so it cannot
    # misfire (design.plan-format-and-dispatch~ca6b5fd3, section 7).
    plan_check = None
    plan_warnings: list = []
    if plan or unit:
        extra_frontmatter = dict(extra_frontmatter or {})
        if plan:
            extra_frontmatter["plan"] = plan
        if unit:
            extra_frontmatter["unit"] = unit
    if extra_frontmatter and ("plan" in extra_frontmatter
                              or "unit" in extra_frontmatter):
        from agent.lib import plan_send as _ps
        plan_check = _ps.check_send(td, name, extra_frontmatter, message,
                                    batch=plan_batch)
        if plan_check.violations:
            return {
                "ok": False,
                "message": (
                    "Send refused: the plan check failed "
                    f"({len(plan_check.violations)} violation(s)). No file "
                    "written."),
                "inbox_path": None,
                "delivered": None,
                "violations": plan_check.violations,
                "warnings": None,
            }
        message = plan_check.body
        extra_frontmatter = {**extra_frontmatter, **plan_check.frontmatter}
        plan_warnings = list(plan_check.warnings)
    else:
        try:
            from agent.lib import plan_send as _ps
            _uw = _ps.undeclared_warning(td, message)
            if _uw:
                plan_warnings.append(_uw)
        except Exception:  # noqa: BLE001 - a warning never fails a send
            pass

    # typed_reply comes from the parameter alone, so that no other writer
    # can mark a message as typed by the originator.
    extra_frontmatter = {k: v for k, v in (extra_frontmatter or {}).items()
                         if k != "typed_reply"}
    if typed_reply:
        extra_frontmatter["typed_reply"] = typed_reply
    extra_frontmatter = extra_frontmatter or None

    # Mint v1 frontmatter — fresh UUID v4 id minted internally.
    try:
        fm = ip.mint_frontmatter(
            from_=sender,
            to=name,
            subject=resolved_subject,
            kind=kind,
            at=at_ts,
            in_reply_to=in_reply_to or None,
            summary=summary or None,
            ask_id=(ask_id or os.environ.get("REFLECT_ASK_ID") or "").strip()
            or None,
            extra=extra_frontmatter,
        )
    except Exception as exc:
        return {
            "ok": False,
            "message": f"Failed to construct v1 frontmatter: {exc}",
            "inbox_path": None,
            "delivered": None,
            "violations": [{
                "code": "construct_error", "field": None, "message": str(exc),
            }],
            "warnings": None,
        }

    # §7.1 strict validation BEFORE write.
    issues = ip.validate_strict(fm)
    blocking = ip.strict_blocking_issues(issues)
    info = [i for i in issues if i.code == "unknown_fields"]

    if blocking:
        retired = [i.message for i in blocking if i.code == "kind_retired"]
        return {
            "ok": False,
            "message": (
                f"Send refused: {retired[0]}. No file written."
                if retired else
                f"Send refused: v1 inbox-protocol strict validation failed "
                f"({len(blocking)} violation(s)). No file written."
            ),
            "inbox_path": None,
            "delivered": None,
            "violations": [
                {"code": i.code, "field": i.field, "message": i.message}
                for i in blocking
            ],
            "warnings": [
                {"code": i.code, "field": i.field, "message": i.message}
                for i in info
            ] or None,
        }

    # A request, deploy-request or decision with no body is not delivered:
    # the text that was to fill it was lost on the way (a blocked shell step).
    empty = ip.check_body(str(fm.get("kind") or ""), message)
    if empty:
        return {
            "ok": False,
            "message": f"Send refused: {empty.message}. No file written.",
            "inbox_path": None,
            "delivered": None,
            "violations": [{"code": empty.code, "field": empty.field,
                            "message": empty.message}],
            "warnings": None,
        }

    # Secret read guard U1: a message that holds a value from agent/secrets/
    # is refused, so it cannot leave the box by email. Names only, never
    # the value.
    leaked = _secret_names_in(resolved_subject, summary or "", message)
    if leaked:
        return {
            "ok": False,
            "message": (
                "Send refused: the message holds the value of secret(s) "
                f"{', '.join(leaked)} from agent/secrets/. Remove the value "
                "(name the secret instead) and send again. No file written."
            ),
            "inbox_path": None,
            "delivered": None,
            "violations": [{
                "code": "secret_value_in_message",
                "field": None,
                "message": f"holds the value of: {', '.join(leaked)}",
            }],
            "warnings": None,
        }

    # Question registry lint (B7): a lettered question block to the
    # originator that the registry does not hold gets a warning, or a
    # refusal when the switch is on (agent/lib/question_lint.py).
    q_warning = None
    try:
        from agent.lib import question_lint as _ql
        _qfound = _ql.check_send(name, kind, message, tracks_dir=td)
        if _qfound:
            _qissue = _ql.send_issue(_qfound)
            if _qfound["mode"] == "refuse":
                return {
                    "ok": False,
                    "message": "Send refused: " + _qissue["message"]
                               + " No file written.",
                    "inbox_path": None,
                    "delivered": None,
                    "violations": [_qissue],
                    "warnings": None,
                }
            q_warning = _qissue
    except Exception:  # noqa: BLE001 - the lint never fails a send
        q_warning = None

    # Slug derivation — producer rejects symbol-only subjects (CT-L6).
    try:
        slug = ip.slug_from_subject(resolved_subject)
    except ip.SubjectSlugError as exc:
        return {
            "ok": False,
            "message": f"Send refused: {exc}. No file written.",
            "inbox_path": None,
            "delivered": None,
            "violations": [{
                "code": "subject_yields_empty_slug",
                "field": "subject",
                "message": str(exc),
            }],
            "warnings": None,
        }

    inbox_dir = track_dir / "inbox"
    if held_writer is not None:
        inbox_dir = inbox_dir / ".consumed"
    inbox_dir.mkdir(parents=True, exist_ok=True)

    at_filename_safe = ip.at_to_filename_safe(at_ts)
    filename = f"{at_filename_safe}-{slug}.md"
    inbox_path = inbox_dir / filename
    # §4.3 collision — append the first 8 chars of id.
    if inbox_path.exists() or (held_writer is not None
                               and (track_dir / "inbox" / filename).exists()):
        short_id = fm["id"].replace("-", "")[:8]
        filename = f"{at_filename_safe}-{slug}-{short_id}.md"
        inbox_path = inbox_dir / filename

    body = message if message.endswith("\n") else message + "\n"
    write_message_file(inbox_path, ip.render_frontmatter(fm) + "\n" + body)
    if held_writer is not None:
        try:
            held_writer(inbox_path)
        except Exception as exc:  # noqa: BLE001
            # A message in .consumed/ with no followup would be lost.
            inbox_path.unlink(missing_ok=True)
            return {
                "ok": False,
                "message": f"held delivery failed: {exc}. No file written.",
                "inbox_path": None,
                "delivered": None,
                "violations": [{"code": "held_delivery_failed",
                                "field": None, "message": str(exc)}],
                "warnings": None,
            }
    _index_message(td, fm, name, inbox_path.name)

    held_by = None
    if addendum:
        try:
            held_by = _ad.holder(td, name, addendum, original, kind)
        except Exception as exc:  # noqa: BLE001 - the file is written; only the forecast is lost
            held_by = {"state": "unrecorded", "instance": None,
                       "text": f"Who holds the original could not be read ({type(exc).__name__})."}

    if plan_check is not None and plan_check.plan is not None:
        try:
            _ps.record_sent(td, plan_check.plan, plan_check.unit,
                            str(fm.get("id", "")), name,
                            plan_check.frontmatter,
                            addendum=bool((extra_frontmatter or {}).get(
                                "addendum")),
                            pin=plan_check.pin)
        except Exception as exc:  # noqa: BLE001
            plan_warnings.append({"code": "plan_ledger_write_failed",
                                  "field": None, "message": str(exc)})

    # Answer delivery (question 848): record this message against the
    # answer it carries. link_send never raises.
    question_links: list = []
    try:
        from agent.lib import question_delivery as _qd  # noqa: PLC0415
        question_links = _qd.link_send(
            name, kind, resolved_subject, inbox_path.name,
            question=question, root=_q_root)
    except Exception:  # noqa: BLE001
        pass

    # Sent log: a send made inside a wake records which instance sent the
    # message, so dispatcher rule 2 can route the reply back to it
    # (code.runtime-sent-log~98340f72). A failed append never fails the send.
    try:
        from agent.runtime.sent_log import record_send as _record_send
        _record_send(
            td,
            sender=sender,
            to=name,
            kind=kind,
            msg_uuid=str(fm.get("id", "")),
            msg_stem=inbox_path.stem,
            in_reply_to=fm.get("in_reply_to") or None,
        )
    except Exception:
        pass

    # Emit inbox.delivered event (fire-and-forget).
    try:
        from agent.runtime.events import emit_event as _emit, set_runtime_root as _srt
        _srt(resolve_project_root() / "agent" / "runtime")
        _wake_id = os.environ.get("REFLECT_WAKE_ID", "cli")
        _emit("inbox.delivered", track=name, wake_id=_wake_id, payload={
            "to_track": name,
            "from": sender,
            "subject": resolved_subject,
            "kind": kind,
            "path": str(inbox_path),
            "summary": fm.get("summary") or "",
            "msg_id": fm.get("id", ""),
            **({"addressed_to": addressed_to} if redirect_note else {}),
        })
    except Exception:
        pass

    warnings = [
        {"code": i.code, "field": i.field, "message": i.message}
        for i in info
    ]
    if redirect_note:
        warnings.append(redirect_note)
    if q_warning:
        warnings.append(q_warning)
    warnings.extend(plan_warnings)
    result = {
        "ok": True,
        "message": f"Message queued to {name} inbox. Will be read on next wake.",
        "inbox_path": str(inbox_path),
        "delivered": "inbox",
        "violations": None,
        "warnings": warnings or None,
    }
    try:
        from agent.lib import message_links as _links
        from agent.lib import message_index as _index
        result["dashboard_link"] = (_links.id_url(fm["id"]) if _index.is_served(td)
                                    else _links.message_url(name, inbox_path.name))
    except Exception:  # noqa: BLE001 - the message is sent; a link is an extra
        pass
    if redirect_note:
        result["redirected_from"] = addressed_to
    if question_links:
        result["question_links"] = question_links
    if held_by:
        result["holder"] = held_by
        result["message"] += " " + held_by["text"]
    return result


def get_track_logs(name: str) -> dict:
    """Return contents of the tick log for *name*.

    Log lives at ``/tmp/reflect-tick-{name}.log``. Returns::

        {"ok": bool, "log_path": str, "content": str | None, "message": str}
    """
    import tempfile
    log_path = Path(tempfile.gettempdir()) / f"reflect-tick-{name}.log"
    if not log_path.exists():
        return {
            "ok": False,
            "log_path": str(log_path),
            "content": None,
            "message": f"No log found at {log_path}",
        }
    try:
        content = log_path.read_text()
        return {
            "ok": True,
            "log_path": str(log_path),
            "content": content,
            "message": f"Read {len(content)} bytes from {log_path}",
        }
    except OSError as exc:
        return {
            "ok": False,
            "log_path": str(log_path),
            "content": None,
            "message": f"Error reading log: {exc}",
        }




# ── interrupt: which instance, and how it is told ──────────────────────────
# design.synthetic-track-instances~e05399ab, "An interrupt reaches the
# instance it is about". An interrupt is addressed the way a message is.
# The rules that find the instance are the dispatcher's own
# (agent/runtime/dispatch.py pick_addressed_instance); nothing here
# copies them.

def _instance_dir(track_dir: Path, n: int) -> Path:
    """Where instance n keeps its lock, socket and interrupt log."""
    return track_dir if n == 0 else track_dir / ".instances" / str(n)


def _interrupt_log_display(name: str, n: int) -> str:
    """The interrupt log of instance n, as a path a reader can find."""
    if n == 0:
        return f"tracks/{name}/interrupt.log"
    return f"tracks/{name}/.instances/{n}/interrupt.log"


def _lock_shows_running(inst_dir: Path) -> bool:
    """Whether the lock in ``inst_dir`` belongs to a live wake. Reads only.

    Unlike :func:`_resolve_runtime_state` this never reaps an orphaned
    lock, so a refused interrupt changes nothing on disk.
    """
    lock_path = inst_dir / "wake.lock"
    if not lock_path.exists():
        return False
    pid = _read_lock_pid(lock_path)
    if pid is not None:
        return _is_pid_alive(pid)
    try:
        return lock_path.stat().st_size > 0
    except OSError:
        return False


def _interrupt_instance_listing(track_dir: Path) -> list[dict]:
    """Every instance of a track: its number, whether it runs, what it holds.

    Returned with a refused interrupt so the sender can pick an instance.
    """
    from agent.runtime.holders import holder_bases

    rows: list[dict] = []
    for n, base in holder_bases(track_dir):
        followups: list[str] = []
        for d in (base / "followup", base / "followup" / "blocked-on-trigger"):
            if d.is_dir():
                followups.extend(
                    sorted(f.name for f in d.glob("*.md") if f.is_file())
                )
        rows.append({
            "instance": n,
            "running": _lock_shows_running(base),
            "followups": followups,
        })
    return rows


def _interrupt_refusal(
    code: str, message: str, track_dir: Path, **extra,
) -> dict:
    """The answer of an interrupt that was not sent. Nothing was written."""
    out = {
        "ok": False,
        "code": code,
        "message": message,
        "inbox_path": None,
        "delivered": None,
        "wake_fired": False,
        "wake_pid": None,
        "track_state": None,
        "instance": None,
        "reason": None,
        "interrupt_log": None,
        "instances": _interrupt_instance_listing(track_dir),
    }
    out.update(extra)
    return out


def _format_instance_listing(rows: list[dict]) -> str:
    lines = []
    for r in rows:
        state = "running" if r["running"] else "not running"
        held = ", ".join(r["followups"]) if r["followups"] else "no followups"
        lines.append(f"  n={r['instance']} ({state}): {held}")
    return "\n".join(lines)


def _resolve_interrupt_instance(
    name: str,
    track_dir: Path,
    message: str,
    instance: Optional[int],
    in_reply_to: Optional[str],
) -> tuple[Optional[int], Optional[str], Optional[dict]]:
    """Pick the instance an interrupt is for: (n, reason, None), or
    (None, None, refusal).

    Rules 1 to 3 are asked of the dispatcher. Rule 4 of the dispatcher
    (the first idle instance) is not used: with no address, a track with
    one instance gets the interrupt on instance 0 (reason ``default``)
    and a track with several refuses it (code ``instance_required``).
    """
    from agent.runtime import dispatch as _dispatch
    from agent.runtime.holders import holder_bases

    bases = holder_bases(track_dir)
    known = {n for n, _base in bases}
    several = len(bases) > 1

    pin: Optional[int] = None
    if instance is not None:
        try:
            pin = int(instance)
        except (TypeError, ValueError):
            pin = -1
        if pin < 0 or pin not in known:
            return None, None, _interrupt_refusal(
                "instance_not_found",
                (
                    f"Interrupt not sent: track '{name}' has no instance "
                    f"{instance}. Its instances:\n"
                    + _format_instance_listing(_interrupt_instance_listing(track_dir))
                ),
                track_dir,
            )

    try:
        cfg_max = int(_dispatch._load_track_config(track_dir).get("max_instances", 1))
    except (TypeError, ValueError):
        cfg_max = 1
    # Look at every instance that is on disk, also one above max_instances.
    scan_max = max(cfg_max, max(known) + 1)

    frontmatter: dict = {}
    if pin is not None:
        frontmatter["instance"] = pin
    if in_reply_to:
        frontmatter["in_reply_to"] = in_reply_to
    n, reason = _dispatch.pick_addressed_instance(
        frontmatter,
        message,
        track_dir,
        scan_max,
        track_dir / ".instances" / ".routing-log.jsonl",
    )

    if n is None:
        if not several:
            return 0, "default", None
        rows = _interrupt_instance_listing(track_dir)
        return None, None, _interrupt_refusal(
            "instance_required",
            (
                f"Interrupt not sent: track '{name}' has several instances "
                f"and the interrupt names none of them. Send it again with "
                f"instance (the number), or with in_reply_to (the id: of a "
                f"message that instance sent or received). Its instances:\n"
                + _format_instance_listing(rows)
            ),
            track_dir,
            instances=rows,
        )

    if n not in known:
        return None, None, _interrupt_refusal(
            "instance_not_found",
            (
                f"Interrupt not sent: it resolves to instance {n} of track "
                f"'{name}' ({reason}), and that instance has no directory. "
                f"Its instances:\n"
                + _format_instance_listing(_interrupt_instance_listing(track_dir))
            ),
            track_dir,
        )
    return n, reason, None


def _append_routed_line(log_path: Path, n: int, reason: str, message: str) -> None:
    """Write the choice down before the interrupt is sent. One line."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    head = message[:120].replace("\r", " ").replace("\n", " ")
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"{ts}\t[ROUTED n={n} reason={reason}] {head}\n")
    except OSError:
        pass  # the log is a record of the send; it must not stop the send


def interrupt_track(
    name: str,
    message: str,
    tracks_dir: Optional[Path] = None,
    instance: Optional[int] = None,
    in_reply_to: Optional[str] = None,
) -> dict:
    """Inject a message into a running wake mid-flight via unix socket.

    The interrupt goes to one instance of the track. Which one, by the
    first rule that answers (rules 1 to 3 are the dispatcher's):

    1. ``instance`` given: that instance. Reason ``pin``.
    2. ``in_reply_to`` given (the ``id:`` of a message): the instance that
       received that message (``reply-sticky``) or sent it
       (``reply-to-sent``).
    3. The text names work an instance holds, for example a followup's
       file name: that instance. Reason ``held-work-ref``.
    4. None of these and the track has one instance: instance 0. Reason
       ``default``.
    5. None of these and the track has a ``.instances/<n>/`` directory:
       refused with code ``instance_required``. Nothing is written.

    Then, by the state of the chosen instance (read from its own lock):

    - running:  delivered on its own socket. The wake calls
                ``client.interrupt()``, which stops the running tool call,
                and then reads the message.
                Socket unreachable: inbox message, no wake started.
    - idle:     inbox message. On a track with one instance a wake is
                started at once. On a track with several the message is
                pinned (``instance: n``) and the dispatcher starts that
                instance at its next tick: the pinned message has to pass
                the dispatcher's routing pass before the instance's BOOT
                can read it.
    - disabled: inbox message only; no wake (track intentionally off).

    Before it connects or writes, the choice is appended to the chosen
    instance's ``interrupt.log`` as ``[ROUTED n=<n> reason=<reason>]``.

    Returns {"ok": bool, "message": str, "inbox_path": str|None,
             "delivered": "socket"|"inbox"|None,
             "wake_fired": bool, "wake_pid": int|None,
             "track_state": str|None,
             "instance": int|None, "reason": str|None,
             "interrupt_log": str|None}.
    A refusal also holds "code" and "instances" (each instance, whether
    it runs, the followups it holds).
    """
    import socket as _socket
    from agent.cli.ops.wake import start_wake  # local import to avoid circular

    td = _effective_tracks_dir(tracks_dir)
    track_dir = td / name

    if not track_dir.exists():
        return {
            "ok": False,
            "message": f"Track '{name}' not found",
            "inbox_path": None,
            "delivered": None,
            "wake_fired": False,
            "wake_pid": None,
            "track_state": None,
            "instance": None,
            "reason": None,
            "interrupt_log": None,
        }

    # ── which instance ────────────────────────────────────────────────────
    n, reason, refusal = _resolve_interrupt_instance(
        name, track_dir, message, instance, in_reply_to
    )
    if refusal is not None:
        return refusal
    assert n is not None and reason is not None

    from agent.runtime.holders import holder_bases
    several = len(holder_bases(track_dir)) > 1
    inst_dir = _instance_dir(track_dir, n)
    log_path = inst_dir / "interrupt.log"
    log_display = _interrupt_log_display(name, n)
    who = f"track '{name}' instance {n}" if several else f"track '{name}'"
    routed_note = (
        f" Routed to instance {n} ({reason}); the choice is in {log_display}."
        if several else ""
    )

    # ── determine state from the chosen instance's lock (lazy-reaps) ──────
    dispatcher_state = _resolve_dispatcher_state(track_dir)
    runtime_state = _resolve_runtime_state(inst_dir, track_name=name)
    # Composite state for the returned "track_state" field.
    if dispatcher_state == "disabled" and runtime_state != "idle":
        track_state = f"disabled · {runtime_state}"
    elif dispatcher_state == "disabled":
        track_state = "disabled"
    else:
        track_state = runtime_state

    def _answer(**fields) -> dict:
        out = {
            "ok": True,
            "inbox_path": None,
            "delivered": None,
            "wake_fired": False,
            "wake_pid": None,
            "track_state": track_state,
            "instance": n,
            "reason": reason,
            "interrupt_log": str(log_path),
        }
        out.update(fields)
        return out

    # ── write the choice down before anything is sent ─────────────────────
    _append_routed_line(log_path, n, reason, message)

    # ── running/paused: try socket delivery (regardless of dispatcher state) ─
    if runtime_state == "running":
        sock_path = inst_dir / "interrupt.sock"
        if sock_path.exists():
            try:
                sock = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
                sock.settimeout(5.0)
                sock.connect(str(sock_path))
                sock.sendall(message.encode("utf-8"))
                sock.close()
                return _answer(
                    message=(
                        f"Interrupt queued for running {who}. It stops the running "
                        f"tool call and is read next; if the wake ends first it moves to the "
                        f"inbox. Check {log_display} for [DELIVERED]."
                    ),
                    delivered="socket",
                )
            except (OSError, ConnectionRefusedError, TimeoutError):
                pass  # socket present but stale — fall through to inbox-drop without wake
        # Process alive but socket not reachable: inbox-drop, no new wake (it's running)
        # Fall through to inbox-drop below with wake_fire=False.

    # ── inbox-drop (all non-socket paths) ─────────────────────────────────
    # v1 inbox-protocol: mint a fresh UUID + slug-derived filename and
    # apply strict validation. On validation failure we still mint a
    # legal envelope (subject defaults to "interrupt") rather than
    # refusing — interrupt_track is best-effort, not a strict sender.
    #
    # The message goes to the track's shared inbox. When a rule chose the
    # instance it carries `instance: n`, which the dispatcher's routing
    # pass reads as rule 1. With reason "default" (a track with one
    # instance) it is written as it always was.
    from agent.lib import inbox_protocol as ip

    extra: dict = {}
    if reason != "default":
        extra["instance"] = n

    inbox_dir = track_dir / "inbox"
    inbox_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    derived_subject = _derive_subject_from_message(message).strip() or "interrupt"
    try:
        fm = ip.mint_frontmatter(
            from_="originator",
            to=name,
            subject=derived_subject,
            kind="report",
            at=ts,
            in_reply_to=in_reply_to or None,
            extra=extra or None,
        )
        slug = ip.slug_from_subject(derived_subject)
    except ip.SubjectSlugError:
        slug = "interrupt"
        fm = ip.mint_frontmatter(
            from_="originator", to=name, subject="interrupt",
            kind="report", at=ts,
            in_reply_to=in_reply_to or None,
            extra=extra or None,
        )
    at_filename_safe = ip.at_to_filename_safe(ts)
    filename = f"{at_filename_safe}-{slug}.md"
    inbox_path = inbox_dir / filename
    if inbox_path.exists():
        short_id = fm["id"].replace("-", "")[:8]
        filename = f"{at_filename_safe}-{slug}-{short_id}.md"
        inbox_path = inbox_dir / filename
    body = message if message.endswith("\n") else message + "\n"
    # One atomic write: the dispatcher must never see the file half-written
    # (lesson.inbox-message-one-atomic-write-never-create-then-fill~99ca7306).
    write_message_file(inbox_path, ip.render_frontmatter(fm) + "\n" + body)
    _index_message(td, fm, name, inbox_path.name)

    # Emit inbox.delivered event (fire-and-forget).
    try:
        from agent.runtime.events import emit_event as _emit, set_runtime_root as _srt
        _srt(resolve_project_root() / "agent" / "runtime")
        _wake_id = os.environ.get("REFLECT_WAKE_ID", "cli")
        _emit("inbox.delivered", track=name, wake_id=_wake_id, payload={
            "to_track": name,
            "from": "originator",
            "subject": "interrupt",
            "path": str(inbox_path),
        })
    except Exception:
        pass

    # ── start a wake at once: an idle, enabled track with one instance ────
    wake_fired = False
    wake_pid: Optional[int] = None

    if runtime_state == "idle" and dispatcher_state == "enabled" and not several:
        wake_result = start_wake(name)
        if wake_result.get("ok"):
            wake_fired = True
            wake_pid = wake_result.get("pid")

    # ── compose response message ──────────────────────────────────────────
    if runtime_state == "idle":
        if dispatcher_state == "disabled":
            msg = (
                f"Track '{name}' is disabled and idle; message queued in inbox. "
                f"Wake NOT fired. Enable the track to process it."
            )
        elif several:
            msg = (
                f"Instance {n} of track '{name}' is not running; message queued in "
                f"the inbox pinned to it. The dispatcher starts its wake at the "
                f"next tick (about a minute)."
            )
        elif wake_fired:
            msg = f"Track '{name}' was idle; message delivered to inbox and wake fired (pid {wake_pid})."
        else:
            msg = f"Track '{name}' was idle; message delivered to inbox. Wake fire failed — will run on next cron tick."
    elif runtime_state == "running":
        if dispatcher_state == "disabled":
            msg = (
                f"Track '{name}' is disabled but running; "
                f"message queued in inbox (will be picked up by live wake)."
            )
        else:
            msg = (
                f"Track '{name}' is running but socket unreachable; "
                f"message queued in inbox (will be picked up by live wake)."
            )
    else:  # paused (runtime_state == "paused")
        msg = (
            f"Track '{name}' is paused; message queued in inbox "
            f"(will be picked up when wake resumes)."
        )

    return _answer(
        message=msg + routed_note,
        inbox_path=str(inbox_path),
        delivered="inbox",
        wake_fired=wake_fired,
        wake_pid=wake_pid,
    )
