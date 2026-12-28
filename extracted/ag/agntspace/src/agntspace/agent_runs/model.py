"""Agent-run event model — the pure half of coding-agent observability.

A coding agent (a Claude- or Cursor-style worker running on a machine the
platform knows about) reports its work as a stream of small typed events.
This module owns the vocabulary and the transition rules; it touches no
database, so every rule here is unit-testable without I/O. The service
(``service.py``) applies validated events to SQLite.

Vocabulary, modelled on a CI run view:

* a **run** is one task an agent works on (task title, repo, branch, who
  started it), executed on one **worker**;
* a run has ordered **steps** (``clone``, ``plan``, ``edit``, ``test`` …);
* **log** lines belong to a run and optionally to one step;
* a **worker** is a machine or slot that heartbeats its load.

Statuses are the five a person reads at a glance — ``waiting``,
``running``, ``passed``, ``failed``, ``cancelled`` — plus ``skipped`` for a
step that never ran because its run ended first. Terminal states are final:
a late or replayed event can never resurrect a finished run or step, which
is what makes the ingest endpoint safe to retry.

All timestamps are SERVER receive time. Workers on other machines have
skewed clocks; one clock keeps durations and live timers consistent.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from agntspace.agent_runs.form import clean_form
from agntspace.agent_runs.gpu import clean_gpus

RUN_STATUSES = ("waiting", "running", "passed", "failed", "cancelled")
STEP_STATUSES = ("waiting", "running", "passed", "failed", "cancelled", "skipped")
TERMINAL_RUN = frozenset({"passed", "failed", "cancelled"})
TERMINAL_STEP = frozenset({"passed", "failed", "cancelled", "skipped"})
LOG_LEVELS = ("debug", "info", "warning", "error")

EVENT_TYPES = (
    "worker.heartbeat",
    "run.queued",
    "run.started",
    "step.started",
    "step.finished",
    "log",
    "run.finished",
)

# arch:deterministic — schema-level input bounds, not strategy
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,119}$")
_MAX_TEXT = 500
_MAX_SUMMARY = 4000
MAX_LINE_CHARS = 4000
MAX_LINES_PER_EVENT = 500
MAX_EVENTS_PER_BATCH = 1000


# Run ids AgntSpace gives its own in-process runs (agent_runs/recorder.py).
# Those runs never read ``cancel_requested``, so they are not cancellable
# from the dashboard; the UI says so instead of showing "Stopping…" forever.
# arch:deterministic — id vocabulary shared by recorder and service
# "workflow-": a stored workflow run's step (workflow_runs/engine.py), whose own
# Cancel is on the run, not on this record.
IN_PROCESS_RUN_PREFIXES = ("skill-", "delegation-", "workflow-")


def run_is_cancellable(run_id: str) -> bool:
    return not run_id.startswith(IN_PROCESS_RUN_PREFIXES)


class EventError(ValueError):
    """An event that cannot be applied. ``code`` is stable for clients."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Event:
    """One validated, normalized event."""

    type: str
    run_id: str = ""
    step_id: str = ""
    worker_id: str = ""
    status: str = ""
    name: str = ""
    summary: str = ""
    level: str = "info"
    lines: tuple[str, ...] = ()
    run_meta: dict[str, str] = field(default_factory=dict)
    worker_meta: dict[str, Any] = field(default_factory=dict)


def _clean_id(value: Any, what: str, *, required: bool) -> str:
    text = str(value or "").strip()
    if not text:
        if required:
            raise EventError("missing_field", f"{what} is required")
        return ""
    if not _ID_RE.match(text):
        raise EventError(
            "invalid_id",
            f"{what} {text[:40]!r} must be 1-120 characters of letters, digits and . _ : @ / -",
        )
    return text


def _clean_text(value: Any, limit: int = _MAX_TEXT) -> str:
    return str(value or "").strip()[:limit]


def _clean_number(value: Any, *, lo: float, hi: float) -> float | None:
    if value is None or value == "":
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num != num:  # NaN
        return None
    return max(lo, min(hi, num))


_RUN_META_KEYS = ("title", "agent", "repo", "branch", "started_by", "url")  # arch:deterministic — the run row's column names


def parse_event(raw: Any) -> Event:
    """Validate one raw event dict into an :class:`Event`.

    Raises :class:`EventError` with a stable code on anything malformed, so
    a client can tell "my payload is wrong" from "the server is down".
    """
    if not isinstance(raw, dict):
        raise EventError("invalid_event", "each event must be an object")
    etype = str(raw.get("type") or "").strip()
    if etype not in EVENT_TYPES:
        raise EventError("unknown_type", f"unknown event type {etype!r}; expected one of {', '.join(EVENT_TYPES)}")

    if etype == "worker.heartbeat":
        worker = raw.get("worker") if isinstance(raw.get("worker"), dict) else raw
        worker_id = _clean_id(worker.get("id") or raw.get("worker_id"), "worker.id", required=True)
        meta: dict[str, Any] = {
            "host": _clean_text(worker.get("host")),
            "label": _clean_text(worker.get("label")),
            "platform": _clean_text(worker.get("platform")),
            "form": clean_form(worker.get("form")),
            "cpu_percent": _clean_number(worker.get("cpu_percent"), lo=0, hi=100),
            "memory_used_mb": _clean_number(worker.get("memory_used_mb"), lo=0, hi=1e9),
            "memory_total_mb": _clean_number(worker.get("memory_total_mb"), lo=0, hi=1e9),
            "load_avg": _clean_number(worker.get("load_avg"), lo=0, hi=1e6),
            # None = this worker sent no GPU field (an older version): keep
            # what is stored. A list (even empty) is a fresh reading.
            "gpus": clean_gpus(worker["gpus"]) if isinstance(worker.get("gpus"), list) else None,
        }
        return Event(type=etype, worker_id=worker_id, worker_meta=meta)

    run_id = _clean_id(raw.get("run_id"), "run_id", required=etype not in ("run.queued", "run.started"))
    worker_id = _clean_id(raw.get("worker_id"), "worker_id", required=False)

    if etype in ("run.queued", "run.started"):
        meta_src = raw.get("run") if isinstance(raw.get("run"), dict) else raw
        run_meta = {k: _clean_text(meta_src.get(k), 1000 if k == "url" else _MAX_TEXT) for k in _RUN_META_KEYS}
        run_meta = {k: v for k, v in run_meta.items() if v}
        if etype == "run.queued" and not run_meta.get("title"):
            raise EventError("missing_field", "run.queued needs a title (the task the agent will work on)")
        return Event(type=etype, run_id=run_id, worker_id=worker_id, run_meta=run_meta)

    if etype == "step.started":
        step_id = _clean_id(raw.get("step_id"), "step_id", required=True)
        name = _clean_text(raw.get("name")) or step_id
        return Event(type=etype, run_id=run_id, step_id=step_id, name=name, worker_id=worker_id)

    if etype == "step.finished":
        step_id = _clean_id(raw.get("step_id"), "step_id", required=True)
        status = str(raw.get("status") or "").strip()
        if status not in TERMINAL_STEP:
            raise EventError("invalid_status", f"step.finished status must be one of {', '.join(sorted(TERMINAL_STEP))}")
        return Event(
            type=etype, run_id=run_id, step_id=step_id, status=status,
            summary=_clean_text(raw.get("summary"), _MAX_SUMMARY), worker_id=worker_id,
        )

    if etype == "log":
        step_id = _clean_id(raw.get("step_id"), "step_id", required=False)
        level = str(raw.get("level") or "info").strip().lower()
        if level not in LOG_LEVELS:
            level = "info"
        raw_lines = raw.get("lines")
        if raw_lines is None:
            raw_lines = [raw.get("line")] if raw.get("line") is not None else []
        if isinstance(raw_lines, str):
            raw_lines = raw_lines.splitlines()
        if not isinstance(raw_lines, list):
            raise EventError("invalid_event", "log.lines must be a list of strings")
        if len(raw_lines) > MAX_LINES_PER_EVENT:
            raise EventError("too_many_lines", f"a log event carries at most {MAX_LINES_PER_EVENT} lines; split it")
        lines = tuple(str(line).rstrip("\r\n")[:MAX_LINE_CHARS] for line in raw_lines)
        if not lines:
            raise EventError("missing_field", "log needs line or lines")
        return Event(type=etype, run_id=run_id, step_id=step_id, level=level, lines=lines, worker_id=worker_id)

    # run.finished
    status = str(raw.get("status") or "").strip()
    if status not in TERMINAL_RUN:
        raise EventError("invalid_status", f"run.finished status must be one of {', '.join(sorted(TERMINAL_RUN))}")
    return Event(
        type=etype, run_id=run_id, status=status,
        summary=_clean_text(raw.get("summary"), _MAX_SUMMARY), worker_id=worker_id,
    )


def run_accepts(current: str) -> bool:
    """A run takes new steps / logs / transitions only while not terminal."""
    return current not in TERMINAL_RUN


def step_status_when_run_ends(step_status: str, run_status: str) -> str:
    """What an unfinished step becomes when its run reaches ``run_status``.

    A step still ``running`` shares its run's fate (a run cancelled mid-step
    cancels that step; a run that passed while a step never reported its end
    passed that step too). A step still ``waiting`` never ran: ``skipped``.
    Finished steps keep their status.
    """
    if step_status in TERMINAL_STEP:
        return step_status
    if step_status == "waiting":
        return "skipped"
    return run_status


def worker_state(*, seconds_since_seen: float | None, current_run_id: str, offline_after: float) -> str:
    """``offline`` / ``busy`` / ``idle`` derived from heartbeat age + work."""
    if seconds_since_seen is None or seconds_since_seen > offline_after:
        return "offline"
    return "busy" if current_run_id else "idle"
