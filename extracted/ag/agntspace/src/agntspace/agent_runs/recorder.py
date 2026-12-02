"""In-process reporting: AgntSpace's own agent runs and this PC as a worker.

External agents report through ``POST /api/agent-runs/events``. Work that
AgntSpace runs itself — a skill run through ``Agent.invoke_skill`` (watcher,
cron, heartbeat, channels, the Run button) and a background delegation —
reports through this module instead, straight into the same
:class:`AgentRunService`, in whichever process runs it (web, worker,
scheduler all write the one automation.db).

* :func:`track_run` wraps one unit of agent work: ``run.started`` on entry,
  ``run.finished`` passed / failed on exit. Nested work (a skill inside a
  delegation) is recorded as a step of the outer run, not a second run.
* :func:`track_tool_step` wraps one tool call inside a tracked run; the tool
  name is the step, an ``{"error": …}`` result fails it. Outside a tracked
  run (an ordinary chat turn) it does nothing.
* :func:`local_worker_loop` heartbeats this machine's CPU and memory so the
  Workers panel shows it; only the web process runs it.

Recording is observability, so it is fail-open: a recorder error is logged
and the agent's work carries on unchanged. Nothing here calls an LLM.
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import functools
import itertools
import logging
import socket
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

# arch:deterministic — heartbeat cadence for the local worker card
LOCAL_HEARTBEAT_S = 15
# arch:deterministic — bounds for one recorded log line / summary
_LINE_CHARS = 300

_service: Any = None
_worker_id = ""


@dataclass
class _RunContext:
    run_id: str
    steps: itertools.count = field(default_factory=lambda: itertools.count(1))


_current: contextvars.ContextVar[_RunContext | None] = contextvars.ContextVar("agent_run", default=None)


def local_worker_id() -> str:
    """This machine's worker id: its host name, lower-case, id-safe."""
    raw = socket.gethostname().strip().lower() or "this-pc"
    safe = "".join(ch if ch.isalnum() or ch in "._-" else "-" for ch in raw).strip("-.")
    return (safe or "this-pc")[:100]


def set_recorder(service: Any, *, worker_id: str | None = None) -> None:
    """Wire the process's AgentRunService (main.py lifespan)."""
    global _service, _worker_id  # noqa: PLW0603 — one recorder per process
    _service = service
    _worker_id = worker_id if worker_id is not None else local_worker_id()


def current_run_id() -> str | None:
    ctx = _current.get()
    return ctx.run_id if ctx else None


async def _send(events: list[dict]) -> dict | None:
    if _service is None:
        return None
    try:
        return await _service.ingest(events)
    except Exception:  # noqa: BLE001 — observability never breaks the work
        log.warning("agent_runs recorder: could not record %s", [e.get("type") for e in events], exc_info=True)
        return None


def _short(text: Any) -> str:
    return " ".join(str(text or "").split())[:_LINE_CHARS]


@contextlib.asynccontextmanager
async def track_run(
    *, title: str, agent: str, started_by: str, kind: str, step_name: str = "",
) -> AsyncIterator[_RunContext | None]:
    """Record one unit of agent work as a run (or as a step when nested).

    The body's exception fails the run with the exception's message as the
    summary and is re-raised unchanged; a normal exit passes it.
    """
    outer = _current.get()
    if _service is None:
        yield None
        return
    if outer is not None:
        # A skill inside a delegation, a skill inside a skill: one run, many steps.
        # The step name never quotes the title (a task text may come from a gated folder).
        async with track_tool_step(step_name or f"{kind} {_short(agent)}".strip(), kind="nested"):
            yield outer
        return

    run_id = f"{kind}-{uuid.uuid4().hex[:12]}"
    started = await _send([{
        "type": "run.started", "run_id": run_id, "worker_id": _worker_id,
        "title": _short(title) or kind, "agent": _short(agent), "started_by": _short(started_by),
    }])
    if started is None:
        yield None
        return
    ctx = _RunContext(run_id=run_id)
    token = _current.set(ctx)
    try:
        yield ctx
    except BaseException as exc:
        cancelled = isinstance(exc, asyncio.CancelledError)
        status = "cancelled" if cancelled else "failed"
        summary = "Cancelled" if cancelled else (_short(exc) or type(exc).__name__)
        _current.reset(token)
        await asyncio.shield(_send([{"type": "run.finished", "run_id": run_id, "status": status, "summary": summary}]))
        raise
    else:
        _current.reset(token)
        await _send([{"type": "run.finished", "run_id": run_id, "status": "passed", "summary": ""}])


@contextlib.asynccontextmanager
async def track_tool_step(name: str, *, kind: str = "tool") -> AsyncIterator[dict]:
    """Record one step of the current run; a no-op outside a tracked run.

    The yielded dict is the step's outcome: set ``status`` to ``failed`` and
    ``summary`` to say why (``run_tool`` does this for an ``error`` result).
    """
    ctx = _current.get()
    outcome: dict = {"status": "passed", "summary": ""}
    if ctx is None or _service is None:
        yield outcome
        return
    step_id = f"s{next(ctx.steps)}"
    await _send([{"type": "step.started", "run_id": ctx.run_id, "step_id": step_id, "name": _short(name) or kind}])
    try:
        yield outcome
    except BaseException as exc:
        cancelled = isinstance(exc, asyncio.CancelledError)
        why = "cancelled" if cancelled else (_short(exc) or type(exc).__name__)
        await asyncio.shield(_send([
            {"type": "log", "run_id": ctx.run_id, "step_id": step_id, "level": "error", "line": f"{_short(name)}: {why}"},
            {"type": "step.finished", "run_id": ctx.run_id, "step_id": step_id,
             "status": "cancelled" if cancelled else "failed", "summary": why},
        ]))
        raise
    status = outcome.get("status") or "passed"
    summary = _short(outcome.get("summary"))
    await _send([
        {"type": "log", "run_id": ctx.run_id, "step_id": step_id, "level": "error" if status == "failed" else "info",
         "line": f"{_short(name)}: {status}{f' - {summary}' if summary else ''}"},
        {"type": "step.finished", "run_id": ctx.run_id, "step_id": step_id, "status": status, "summary": summary},
    ])


def tool_result_failed(result: Any) -> str:
    """The error text of a failed tool result, or '' when it succeeded."""
    if isinstance(result, dict):
        if result.get("error"):
            return _short(result.get("error"))
        if result.get("ok") is False:
            return _short(result.get("reason") or result.get("message") or "ok: false")
    return ""


def record_skill_run(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Decorator for ``Agent.invoke_skill``: each call is an agent run."""

    @functools.wraps(fn)
    async def wrapper(self: Any, skill_name: str, args: dict | None = None, **kwargs: Any) -> Any:
        agent_name = kwargs.get("agent_name", "librarian")
        caller = kwargs.get("caller", "system")
        # The skill's name only: its arguments can name a file or goal in a
        # gated folder, and this title is shown to models (agent_runs_summary).
        title = f"Skill {skill_name}"
        async with track_run(title=title, agent=str(agent_name), started_by=str(caller), kind="skill",
                             step_name=f"skill {skill_name}"):
            return await fn(self, skill_name, args, **kwargs)

    return wrapper


async def local_worker_loop(service: Any, *, interval: float = LOCAL_HEARTBEAT_S, stop: asyncio.Event | None = None) -> None:
    """Heartbeat this machine as a worker until cancelled (web process only)."""
    from agntspace.agent_runs.machine import MachineProbe  # noqa: PLC0415

    probe = MachineProbe()
    probe.cpu_percent()  # prime the CPU delta; the first heartbeat follows in a second
    worker_id = local_worker_id()
    delay = 1.0
    while stop is None or not stop.is_set():
        await asyncio.sleep(delay)
        delay = interval
        sample = await asyncio.to_thread(probe.sample)
        sample["label"] = f"This PC ({sample.get('host') or worker_id})"
        try:
            await service.ingest([{"type": "worker.heartbeat", "worker": {"id": worker_id, **sample}}])
        except Exception:  # noqa: BLE001 — a missed heartbeat only ages the card
            log.debug("agent_runs: local worker heartbeat failed", exc_info=True)
