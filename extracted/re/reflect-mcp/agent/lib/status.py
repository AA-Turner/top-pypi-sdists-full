"""Agent-to-Orchestrator Status Channel — shared write helper.

DR7 from agent/design/design.orchestrator-status-channel~edc8302c.md.

Implements:
- spec.track-status-surface~3f9fe56b (FR1-FR7, INV-CLEAR-ON-BOOT,
  INV-CLEAR-ON-EXIT, INV-ATOMIC-WITH-STATE, INV-WRITER-SINGLE-PATH)
- spec.wake-initiating-message-record~f636f2ed FR1 (schema_version=3
  emitted; initiating_messages populated from the wake-loop's BOOT
  sweep return value via mark_running(track, wake_id, initiating_messages=...)); working_on starts
  as those messages and set_working_on changes it (threads read it)

State serialization: YAML (per memory yaml-for-state-not-json). The
on-disk file is ``status.yaml`` per track; the sidecar lock is
``status.yaml.lock``. Substrate ``.jsonl`` event logs stay JSON.

Usage:
    from agent.lib.status import (
        mark_running, mark_idle, mark_unhealthy, mark_paused,
        mark_resumed,
        update_progress, set_focus, set_plan, set_blocked_on,
        clear_focus, clear_plan, clear_blocked_on, clear_track_status,
    )

Called by:
    - agent/runtime/wake.py: mark_running at wake start; mark_paused and
      mark_resumed around a pause; mark_idle / mark_unhealthy in
      supervisor finally.
    - Agent wakes (optionally): update_progress, set_focus, set_plan,
      set_blocked_on for mid-wake declarations.
    - reflect track status CLI / mcp__reflect__track(action="status_set"):
      route through set_focus / set_plan / set_blocked_on.

All writes are atomic via temp+rename. Concurrent writers serialize
on a per-track fcntl.flock so read-modify-write never races.
"""
import fcntl
import os
import pathlib
import sys
from datetime import datetime, timezone
from typing import TypedDict

import yaml

from agent.lib.root import resolve_project_root
from agent.lib.yaml_io import safe_dump  # noqa: F401 (registers representer)

TRACKS_ROOT = resolve_project_root() / "agent" / "runtime" / "tracks"

# Spec FR2: writers under this contract emit schema_version 3.
SCHEMA_VERSION = 3

# Per-field codepoint caps for track-declared status fields.
#
# v0.4.85 (originator directive 2026-05-20T12:49Z item 36) widened the
# `plan` cap from 200 → 4000 codepoints. The 200-char cap (spec.track-
# status-surface FR1) chopped multi-step plans mid-word — surfaced as
# the "reflect session view — plan field truncated" complaint after
# operators observed plans cut off at exactly 200 chars (e.g. "5. Commit
# + wake repor"). `focus` and `blocked_on` are intentionally short-form
# fields (one-liner declarations) and keep the 200-char cap; only
# `plan` ("a brief multi-line description of the planned steps for
# this wake" per the set_plan tool description) widens.
#
# Spec amendment routed to spec-writer 2026-05-20T12:49Z (amend
# spec.track-status-surface~3f9fe56b FR1 to per-field caps).
FIELD_MAX_LENS = {
    "focus": 200,
    "plan": 4000,
    "blocked_on": 200,
}

# Back-compat alias — other modules / external callers may reference
# FIELD_MAX_LEN. Set to the per-field default (focus's 200) so existing
# imports keep observing the conservative legacy bound.
FIELD_MAX_LEN = FIELD_MAX_LENS["focus"]

# Spec FR1: which fields the cap and validation apply to.
TRACK_DECLARED_FIELDS = ("focus", "plan", "blocked_on")


# spec.reflect-track-status-cli FR1: sentinel distinguishing "argument omitted"
# from "argument passed as None". `None` clears; the empty string `""` also
# clears (normalized); `_UNSET` means leave the field as-is.
class _UnsetType:
    """Sentinel type for set_status omitted-arg semantics."""

    _instance: "_UnsetType | None" = None

    def __new__(cls) -> "_UnsetType":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "_UNSET"

    def __bool__(self) -> bool:
        return False


_UNSET = _UnsetType()


class StatusSnapshot(TypedDict, total=False):
    """spec.reflect-track-status-cli FR1: shape returned by set_status / get_status.

    Mirrors the on-disk status.yaml subset that the CLI/MCP surfaces care
    about. Extra keys present on disk are NOT included; callers wanting the
    full payload should read the file directly.
    """

    track: str
    focus: str | None
    plan: str | None
    blocked_on: str | None
    schema_version: int
    state: str | None
    updated_at: str | None


class TrackNotFoundError(LookupError):
    """spec.reflect-track-status-cli FR7: raised on get_status when the
    track directory exists but status.yaml does not, or on set_status when
    neither exists. Surfaces as CLI exit 3 / MCP error category
    'track_not_found'."""


class InvalidStatusValueError(TypeError):
    """spec.reflect-track-status-cli FR7: caller passed a non-string non-None
    value at the Python boundary. Surfaces as MCP error category
    'validation_error'."""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _status_path(track: str) -> pathlib.Path:
    """Return the status.yaml path for a track, honoring REFLECT_INSTANCE.

    When REFLECT_INSTANCE is set to N>=1 (synthetic track instances,
    design.synthetic-track-instances~e05399ab), the status file lives at
    tracks/{track}/.instances/{n}/status.yaml so each parallel wake has its
    own status surface. Instance n=0 uses the legacy path unchanged.
    """
    n = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")
    if n >= 1:
        return TRACKS_ROOT / track / ".instances" / str(n) / "status.yaml"
    return TRACKS_ROOT / track / "status.yaml"


def _lock_path(track: str) -> pathlib.Path:
    n = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")
    if n >= 1:
        return TRACKS_ROOT / track / ".instances" / str(n) / "status.yaml.lock"
    return TRACKS_ROOT / track / "status.yaml.lock"


class _FileLock:
    """fcntl.flock-based exclusive lock around a sidecar .lock file.

    Sidecar (not the target file itself) so the temp+rename atomic
    write pattern doesn't disrupt the lock. flock is per-process; the
    same process re-entering serializes (LOCK_EX) but never deadlocks
    because each call opens its own fd.
    """

    def __init__(self, path: pathlib.Path):
        self.path = path
        self._fd: int | None = None

    def __enter__(self) -> "_FileLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fd = os.open(str(self.path), os.O_CREAT | os.O_RDWR, 0o644)
        fcntl.flock(self._fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc) -> None:
        if self._fd is not None:
            try:
                fcntl.flock(self._fd, fcntl.LOCK_UN)
            finally:
                os.close(self._fd)
                self._fd = None


def _write_atomic(target: pathlib.Path, payload: dict) -> None:
    """Atomic write via temp+rename. Readers never see a partial file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".yaml.tmp")
    try:
        tmp.write_text(safe_dump(payload))
        os.replace(str(tmp), str(target))
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def _coerce_track_field(name: str, value) -> str | None:
    """Validate and truncate a track-declared status field per FR1.

    Returns the storable value (str or None). Raises
    InvalidStatusValueError on non-string-non-None inputs. Emits a
    stderr warning + truncates on values exceeding the per-field cap
    (see FIELD_MAX_LENS).
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise InvalidStatusValueError(
            f"track_status: {name} must be str or None, got "
            f"{type(value).__name__}"
        )
    cap = FIELD_MAX_LENS.get(name, FIELD_MAX_LEN)
    if len(value) > cap:
        print(
            f"track_status: {name} truncated from {len(value)} to "
            f"{cap} codepoints",
            file=sys.stderr,
        )
        return value[:cap]
    return value


def _snapshot_from_payload(track: str, payload: dict) -> StatusSnapshot:
    """Project a status.yaml dict into the StatusSnapshot shape."""
    snap: StatusSnapshot = {
        "track": payload.get("track", track),
        "focus": payload.get("focus"),
        "plan": payload.get("plan"),
        "blocked_on": payload.get("blocked_on"),
        "schema_version": int(payload.get("schema_version", SCHEMA_VERSION)),
        "state": payload.get("state"),
        "updated_at": payload.get("updated_at"),
    }
    return snap


def write_status(track: str, **fields) -> dict:
    """Merge ``fields`` into the track's status.yaml and write atomically.

    Holds the per-track flock for the full read-modify-write cycle
    (spec FR7). Preserves existing fields not mentioned in ``fields``.
    Always stamps ``updated_at`` and ``schema_version``.

    Returns the final payload dict (handy for tests / callers that
    want to see what got written).
    """
    target = _status_path(track)
    lock = _lock_path(track)

    # Validate / truncate any track-declared fields the caller passed.
    for name in TRACK_DECLARED_FIELDS:
        if name in fields:
            fields[name] = _coerce_track_field(name, fields[name])

    with _FileLock(lock):
        existing: dict = {}
        if target.exists():
            try:
                loaded = yaml.safe_load(target.read_text())
                if isinstance(loaded, dict):
                    existing = loaded
            except Exception:
                pass  # malformed → rebuild from scratch

        # Merge: explicit None in `fields` is kept as YAML null (cleared).
        existing.update(fields)
        existing["updated_at"] = _now()
        existing["schema_version"] = SCHEMA_VERSION
        existing.setdefault("track", track)

        _write_atomic(target, existing)
        return existing


# ─── State transition writers (existing public API) ────────────────────────


def mark_running(
    track: str,
    wake_id: str,
    initiating_messages: list[str] | None = None,
) -> None:
    """Write state=running at wake start.

    Spec FR3 / INV-CLEAR-ON-BOOT: clears focus/plan/blocked_on in the
    same atomic write that flips state to running.

    ``initiating_messages``: list of consumed inbox basenames (no .md)
    per spec.wake-initiating-message-record FR1. When None, the prior
    value is preserved (back-compat with the wake-loop call site that
    has not yet been restructured to pass the sweep result).
    """
    fields: dict = {
        "state": "running",
        "wake_id": wake_id,
        "started_at": _now(),
        "progress": None,
        "last_exit": None,
        "last_error": None,
        "last_summary": None,
        # FR3: BOOT clears all three track-declared fields atomically.
        "focus": None,
        "plan": None,
        "goal": None,
        "acceptance": None,
        "blocked_on": None,
    }
    if initiating_messages is not None:
        fields["initiating_messages"] = list(initiating_messages)
        # What the wake is working on starts as the mail it read (question
        # 1037); the wake changes it with set_working_on.
        fields["working_on"] = list(initiating_messages)
    write_status(track, **fields)


def mark_idle(track: str, summary: str) -> None:
    """Write state=idle after a clean sleep.

    Spec FR4 / INV-CLEAR-ON-EXIT: clears focus/plan/blocked_on in the
    same atomic write that flips state to idle.

    ``previous_sleep_at`` is set to the current UTC timestamp.  The
    briefing's channel catch-up does not read it: what an instance is
    shown is decided by its shown marks (agent/lib/channels.py).
    """
    write_status(
        track,
        state="idle",
        last_exit="sleep",
        last_summary=(summary or "")[:200],
        previous_sleep_at=_now(),
        wake_id=None,
        progress=None,
        # FR4: exit clears all three track-declared fields atomically.
        focus=None,
        plan=None,
        goal=None,
        acceptance=None,
        blocked_on=None,
    )


def mark_paused(track: str, wake_id: str | None = None) -> None:
    """Write state=paused when the wake enters the pause poll-loop.

    Pause is not exit — focus/plan/blocked_on are preserved (the wake
    is still running, just waiting).
    """
    fields: dict = {"state": "paused", "last_exit": None}
    if wake_id is not None:
        fields["wake_id"] = wake_id
    write_status(track, **fields)


def mark_resumed(track: str) -> None:
    """Write state=running when a paused wake goes on.

    The wake is the one that was paused, so this writes the state and
    nothing else: started_at, focus, plan, blocked_on, progress,
    initiating_messages and wake_id stay as they were before the pause.
    ``mark_running`` is the writer for the start of a wake; it gives a
    new started_at and clears those fields, which is wrong for a resume
    (architect request 564db8b2, 2026-12-17).
    """
    write_status(track, state="running")


def mark_unhealthy(
    track: str,
    exit_reason: str,
    error: str = None,
    wake_id: str | None = None,
) -> None:
    """Write state=unhealthy on budget exhaustion, uncaught error, or signal.

    Treated as an exit per INV-CLEAR-ON-EXIT — clears the three
    track-declared fields atomically. Preserves wake_id so postmortem
    readers can locate the transcript.
    """
    fields: dict = {
        "state": "unhealthy",
        "last_exit": exit_reason,
        "last_error": error,
        # Exit path: clear track-declared fields per INV-CLEAR-ON-EXIT.
        "focus": None,
        "plan": None,
        "goal": None,
        "acceptance": None,
        "blocked_on": None,
    }
    if wake_id is not None:
        fields["wake_id"] = wake_id
    write_status(track, **fields)


#: ``last_error`` values written when the originator asked a wake to stop.
#: These exits are deliberate, not failures (wake.py sets them when it sees
#: the originator's stop request). OS signals (``signal:15``) are not in this
#: set: nothing records who sent them, so they stay failures.
DELIBERATE_STOP_ERRORS = frozenset({
    "stop requested by originator",
    "stop requested while paused",
})

_UNCLEAN_EXIT_MAX = 500


def is_deliberate_stop(last_error: str | None) -> bool:
    """True when an unhealthy exit was a stop the originator asked for."""
    return (last_error or "").strip() in DELIBERATE_STOP_ERRORS


def unclean_exit_error(final_result=None, exc: BaseException | None = None,
                       signum: int | None = None) -> str:
    """Error text for a wake that ended without a sleep call or a reason.

    Before this, such an exit wrote ``last_error: null`` and the cause was
    lost (reflect-worker 2026-12-17T00-37-10Z: the SDK result was the error
    "API Error: Usage credits ran out before the response was finished.").
    Order: a signal, then an error result from the SDK, then an exception
    in flight, then a plain statement that the wake ended without sleeping.
    """
    def _clip(s: str) -> str:
        s = " ".join(s.split())
        return s if len(s) <= _UNCLEAN_EXIT_MAX else s[:_UNCLEAN_EXIT_MAX - 1] + "…"

    if signum is not None:
        return f"signal:{signum}"
    if final_result is not None and getattr(final_result, "is_error", False):
        text = str(getattr(final_result, "result", "") or "").strip()
        if text:
            return _clip(text)
        sub = getattr(final_result, "subtype", "") or "error"
        return _clip(f"SDK result was an error ({sub}) with no message")
    if exc is not None:
        msg = str(exc).strip()
        return _clip(f"{type(exc).__name__}: {msg}" if msg else type(exc).__name__)
    if final_result is None:
        return "wake ended with no result and no sleep call"
    return "wake ended without calling sleep"


def ledger_exit_reason(reason: str | None, slept: bool, final_result=None,
                       signum: int | None = None) -> str:
    """The ``early_break_reason`` of a wake's wakes.tsv row.

    A reason the wake loop set is kept. A wake that did not sleep and has
    none gets one, so a blank reason means the wake slept:
    ``signal:<n>``; ``api-error: <status>`` when the SDK result ended on an
    API error (402 credits, 429 rate limit), or the first line of the
    result text when it carries no status; else ``no sleep call``.
    ``status.yaml``'s last_error is separate and keeps the full result text.
    """
    if reason:
        return reason
    if slept:
        return ""
    if signum is not None:
        return f"signal:{signum}"
    status = getattr(final_result, "api_error_status", None)
    if (getattr(final_result, "terminal_reason", None) == "api_error"
            or (status and getattr(final_result, "is_error", False))):
        if not status:
            text = str(getattr(final_result, "result", "") or "").strip()
            first = text.splitlines()[0] if text else "unknown"
            status = " ".join(first.split())[:120]
        return f"api-error: {status}"
    return "no sleep call"


def update_progress(
    track: str,
    current: int,
    total: int = None,
    label: str = None,
) -> None:
    """Update progress fields mid-wake (agent-callable). State stays 'running'."""
    write_status(
        track,
        progress={"current": current, "total": total, "label": label},
    )


# ─── Track-declared status fields (FR5 single-path writers) ────────────────


def _emit_status_field_event(
    track: str, field: str, value, wake_id: str | None
) -> None:
    """Fire-and-forget event for a track-declared field change.

    Lazy-imports agent.runtime.events so agent/lib/ does not hard-depend
    on agent/runtime/. Silently drops on ImportError (tests, CLI contexts
    that don't boot the full runtime) or any other failure — event emission
    is never load-bearing.

    Entry 0018 (The Preserved Record): focus/plan/blocked_on changes are
    ephemeral in status.yaml (cleared at every wake exit) and were never
    reliably in git history. Emitting them to events.jsonl gives a durable
    within-machine record of what each wake declared at each step, so the
    reasoning survives the removal of status.yaml from git tracking.
    """
    try:
        from agent.runtime.events import emit_event  # lazy — never hard dep
        emit_event(
            f"track.{field}.changed",
            track=track,
            wake_id=wake_id or "",
            payload={"field": field, "value": value},
        )
    except Exception:
        pass  # never raises; drop silently


def set_focus(track: str, focus: str) -> None:
    """Set the track's currently-declared focus (spec FR1)."""
    payload = write_status(track, focus=focus)
    _emit_status_field_event(track, "focus", focus, payload.get("wake_id"))


def clear_focus(track: str) -> None:
    """Clear the track's focus field to null."""
    payload = write_status(track, focus=None)
    _emit_status_field_event(track, "focus", None, payload.get("wake_id"))


def set_working_on(track: str, names: list[str]) -> None:
    """Record which commitments the running wake is working on: followup
    file names or message ids. A thread shows the wake as running only
    for one of these (question 1037)."""
    write_status(track, working_on=[n.strip()[:200] for n in names if n.strip()][:20])


def set_goal(track: str, goal: str | None = None, acceptance: list | None = None) -> None:
    """Record what the wake is trying to do (agent/lib/wake_goal.py). An
    argument left None is not touched; an empty one clears its field."""
    fields: dict = {}
    if goal is not None:
        fields["goal"] = goal.strip()[:400] or None
    if acceptance is not None:
        fields["acceptance"] = [str(a).strip()[:300] for a in acceptance if str(a).strip()][:12] or None
    if fields:
        write_status(track, **fields)


def set_plan(track: str, plan: str) -> None:
    """Set the track's currently-declared plan (spec FR1)."""
    payload = write_status(track, plan=plan)
    _emit_status_field_event(track, "plan", plan, payload.get("wake_id"))


def clear_plan(track: str) -> None:
    """Clear the track's plan field to null."""
    payload = write_status(track, plan=None)
    _emit_status_field_event(track, "plan", None, payload.get("wake_id"))


def set_blocked_on(track: str, blocked_on: str) -> None:
    """Set the track's currently-declared blocker (spec FR1)."""
    payload = write_status(track, blocked_on=blocked_on)
    _emit_status_field_event(track, "blocked_on", blocked_on, payload.get("wake_id"))


def clear_blocked_on(track: str) -> None:
    """Clear the track's blocked_on field to null."""
    payload = write_status(track, blocked_on=None)
    _emit_status_field_event(track, "blocked_on", None, payload.get("wake_id"))


def set_status(
    track: str,
    focus: str | None | _UnsetType = _UNSET,
    plan: str | None | _UnsetType = _UNSET,
    blocked: str | None | _UnsetType = _UNSET,
) -> StatusSnapshot:
    """Set any combination of focus/plan/blocked in one atomic write.

    spec.reflect-track-status-cli FR1: canonical entry point shared by
    CLI and MCP surfaces. The kwarg name `blocked` matches the CLI flag
    `--blocked`; the on-disk JSON field stays `blocked_on`.

    Argument semantics (FR4):
      - `_UNSET` (default)  → field unchanged
      - `None` (explicit)   → field cleared to null
      - `""` (empty str)    → field cleared to null (normalized to None)
      - non-empty str       → field set to that string (truncated at FIELD_MAX_LEN)

    Returns the post-write StatusSnapshot. Raises TrackNotFoundError if
    no track directory exists. Raises InvalidStatusValueError if a value
    is a non-string non-None type.
    """
    fields: dict = {}
    if not isinstance(focus, _UnsetType):
        fields["focus"] = None if focus == "" else focus
    if not isinstance(plan, _UnsetType):
        fields["plan"] = None if plan == "" else plan
    if not isinstance(blocked, _UnsetType):
        # On-disk field name is `blocked_on`; CLI/Python kwarg is `blocked`.
        fields["blocked_on"] = None if blocked == "" else blocked

    track_dir = TRACKS_ROOT / track
    if not track_dir.is_dir():
        raise TrackNotFoundError(f"track not found: {track}")

    if not fields:
        # No-op set is conformant: read current snapshot and return it.
        return get_status(track)

    payload = write_status(track, **fields)
    return _snapshot_from_payload(track, payload)


def get_status(track: str) -> StatusSnapshot:
    """Read the current StatusSnapshot for a track.

    spec.reflect-track-status-cli FR5: read under the per-track file
    lock (FR6) so a concurrent set_status never delivers a torn view.
    Does NOT mutate updated_at.

    Raises TrackNotFoundError if the track directory or status.yaml
    is missing.
    """
    track_dir = TRACKS_ROOT / track
    if not track_dir.is_dir():
        raise TrackNotFoundError(f"track not found: {track}")
    target = _status_path(track)
    if not target.exists():
        raise TrackNotFoundError(f"track not found: {track}")

    with _FileLock(_lock_path(track)):
        try:
            loaded = yaml.safe_load(target.read_text())
        except (OSError, yaml.YAMLError) as exc:
            # Malformed YAML or read error — surface as write_error-like
            # but at the Python boundary raise OSError-like.
            raise OSError(f"failed to read status.yaml for {track}: {exc}") from exc
        payload = loaded if isinstance(loaded, dict) else {}

    return _snapshot_from_payload(track, payload)


def get_all_statuses(track: str) -> list[dict]:
    """Return status snapshots for all instances of a track.

    Returns one entry per status.yaml that exists and is readable:
      - Root status.yaml  → entry with instance_id=None
      - .instances/N/status.yaml → entry with instance_id=N (int)

    Each entry is a dict with the same keys as StatusSnapshot plus an
    ``instance_id`` key (None or int). Missing, unreadable, or corrupt
    files are silently skipped — callers must tolerate an empty list.

    Does NOT raise TrackNotFoundError; callers that need to distinguish
    "track exists but all files missing" from "track directory absent"
    can check TRACKS_ROOT / track themselves.
    """
    track_dir = TRACKS_ROOT / track

    def _read_safe(path: pathlib.Path) -> dict | None:
        """Read and parse a single status.yaml. Returns None on any error."""
        if not path.exists():
            return None
        try:
            loaded = yaml.safe_load(path.read_text())
            return loaded if isinstance(loaded, dict) else None
        except Exception:
            return None

    results: list[dict] = []

    # Root status (instance 0 / legacy path)
    root_path = track_dir / "status.yaml"
    root_payload = _read_safe(root_path)
    if root_payload is not None:
        snap = dict(_snapshot_from_payload(track, root_payload))
        snap["instance_id"] = None
        results.append(snap)

    # Per-instance statuses (N >= 1)
    inst_root = track_dir / ".instances"
    if inst_root.is_dir():
        for entry in sorted(inst_root.iterdir()):
            if not entry.is_dir() or not entry.name.isdigit():
                continue
            n = int(entry.name)
            inst_path = entry / "status.yaml"
            inst_payload = _read_safe(inst_path)
            if inst_payload is not None:
                snap = dict(_snapshot_from_payload(track, inst_payload))
                snap["instance_id"] = n
                results.append(snap)

    return results


def clear_track_status(track: str) -> None:
    """Clear all three track-declared fields in one atomic write.

    Used by BOOT and exit hooks; equivalent to set_status(track,
    focus=None, plan=None, blocked=None) but explicit at the call site.
    """
    write_status(track, focus=None, plan=None, goal=None, acceptance=None, blocked_on=None)
