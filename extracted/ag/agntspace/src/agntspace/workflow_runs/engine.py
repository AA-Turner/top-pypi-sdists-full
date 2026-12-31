"""Carrying a stored workflow run out, one step per work-queue job (WFL1-02).

Each step is one ``workflow_step`` job: ``{run_id, step_id, turn}``. The job

1. reads the run; a cancelled run or a turn that is over ends the job;
2. when this turn already has a result (the process died after storing it),
   goes straight to 5;
3. opens an attempt and carries the step out through
   ``WorkflowSupervisor.run_step`` — inside the run's correlation scope, an
   ``agent_runs`` record and the cost label of this step — while looking every
   few seconds whether the run was cancelled;
4. stores the result, its files and the state;
5. chooses the next move and stores it, then puts the next step in line or
   ends the run.

A job whose ``step_id`` is empty is the run's start: it only chooses the first
move, and exists only when that is a real choice (a supervisor question never
runs inside the request that started the run).

The order is fixed by the definition (``model.allowed_moves``). The supervisor
is asked only when there is a real choice; an answer that is not one of the
listed moves is told back once, then the run goes on in the definition's order
with an event that says so. Every supervisor choice is an event on the run and
a ``workflow_move`` decision.

**Restart.** A job whose process died is given back by the queue. A step in
line without a job, which a crash between two writes can leave, is found by
:meth:`WorkflowRunEngine.sweep`, run at start and once a minute in the process
that drains the queue.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from agntspace.agent.step_handoff import step_failed
from agntspace.agent.supervisor import StepResult, WorkflowDef, WorkflowStep
from agntspace.automation.work_queue import JobFailed
from agntspace.workflow_runs.inputs import render_inputs
from agntspace.workflow_runs.model import (
    FINISHED_RUN_STATES,
    Move,
    allowed_moves,
    count_steps,
    counted,
    default_move,
    definition_from_dict,
    derive_run_status,
    needs_question,
    parse_move,
    retry_target,
    steps_to_reopen,
    way_key,
)
from agntspace.workflow_runs.store import StaleChange, WorkflowRunStore

log = logging.getLogger(__name__)

JOB_TYPE = "workflow_step"
LANE = "workflow"
_SKILL = "workflow-catalog"
_FILE = "runs.yaml"
_RESULT_PREVIEW = 300  # arch:deterministic — display bound for a result in the supervisor's question
_WRITE_TRIES = 6  # arch:deterministic — re-reads after a stale write before giving up


def _now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class RunConfig:
    """``runs.yaml``. The values below are used only when the skill's file is
    missing or broken, so a run can still be carried out (and says so in the
    log). arch:deterministic — fallback for a missing strategy file."""

    max_ways_back: int = 2
    max_attempts: int = 3
    question_timeout: float = 60.0
    cancel_poll: float = 2.0
    lane_poll: float = 2.0
    sweep_seconds: float = 60.0
    job_wall_clock: int = 3600
    question_system: str = (
        "You are {supervisor_name}, a {supervisor_role}.\n\n## Workflow: {workflow_name}\n{workflow_description}\n\n"
        "## Steps\n{steps}\n\n## Results so far\n{results}\n\n## What can happen next\n{moves}\n\n"
        "Answer with exactly one of the moves listed, on one line."
    )
    question_ask: str = "Choose the next move for this workflow."
    question_refused: str = 'Your answer "{answer}" is not one of the listed moves. Choose one of them.'
    move_lines: Mapping[str, str] = field(default_factory=lambda: {
        "next": "`next {step}`", "skip": '`skip {step} "<reason>"`', "back": '`back {step} "<note>"`{when}',
        "finish": "`finish`", "stop": '`stop "<reason>"`',
    })
    move_when: str = " ({when})"
    messages: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    # WFL1-03: the agent's ambient line lists at most this many runs, and a
    # failed run only while it failed within this many hours.
    ambient_max_runs: int = 5
    ambient_failed_hours: float = 24.0
    source: str = "fallback"


def load_run_config(skill_loader: Any) -> RunConfig:
    raw: Any = None
    if skill_loader is not None:
        try:
            raw = skill_loader.load_skill_config_file(_SKILL, _FILE)
        except Exception:
            log.warning("workflow run settings unreadable; using the built-in ones", exc_info=True)
    if not isinstance(raw, Mapping):
        log.warning("workflow run settings (%s/%s) missing; using the built-in ones", _SKILL, _FILE)
        return RunConfig()
    base = RunConfig()
    limits = raw.get("limits") if isinstance(raw.get("limits"), Mapping) else {}
    question = raw.get("question") if isinstance(raw.get("question"), Mapping) else {}

    def num(key: str, default: float) -> float:
        try:
            value = float(limits.get(key, default))
        except (TypeError, ValueError):
            return default
        return value if value > 0 else default

    moves = question.get("moves") if isinstance(question.get("moves"), Mapping) else {}
    messages = raw.get("messages") if isinstance(raw.get("messages"), Mapping) else {}
    ambient = raw.get("ambient") if isinstance(raw.get("ambient"), Mapping) else {}

    def amb(key: str, default: float) -> float:
        try:
            value = float(ambient.get(key, default))
        except (TypeError, ValueError):
            return default
        return value if value > 0 else default
    return RunConfig(
        max_ways_back=int(num("max_ways_back", base.max_ways_back)),
        max_attempts=int(num("max_attempts", base.max_attempts)),
        question_timeout=num("question_timeout_seconds", base.question_timeout),
        cancel_poll=num("cancel_poll_seconds", base.cancel_poll),
        lane_poll=num("lane_poll_seconds", base.lane_poll),
        sweep_seconds=num("sweep_seconds", base.sweep_seconds),
        job_wall_clock=int(num("job_wall_clock_seconds", base.job_wall_clock)),
        question_system=str(question.get("system") or base.question_system),
        question_ask=str(question.get("ask") or base.question_ask),
        question_refused=str(question.get("refused") or base.question_refused),
        move_lines={**base.move_lines, **{str(k): str(v) for k, v in moves.items()}},
        move_when=str(question.get("when") or base.move_when),
        messages={str(k): dict(v) for k, v in messages.items() if isinstance(v, Mapping)},
        ambient_max_runs=int(amb("max_runs", base.ambient_max_runs)),
        ambient_failed_hours=amb("failed_within_hours", base.ambient_failed_hours),
        source="skill",
    )


class _Blank(dict):
    """``format_map``: an unknown placeholder renders empty (a template is
    user-editable strategy; a typo must not break the run)."""

    def __missing__(self, key: str) -> str:
        return ""


def _fmt(template: str, **values: Any) -> str:
    try:
        return template.format_map(_Blank({k: "" if v is None else v for k, v in values.items()}))
    except (ValueError, IndexError):
        log.warning("workflow run template could not be filled: %.80s", template)
        return template


class _StepEnded(Exception):
    """Raised inside the agent-run record so it is closed as failed; caught
    right outside it. Never leaves the engine."""


def job_payload(run_id: str, step_id: str, turn: int) -> dict[str, Any]:
    return {"run_id": run_id, "step_id": step_id, "turn": int(turn)}


class WorkflowRunEngine:
    """Carries stored runs out. One per process that drains the queue; the
    web process uses the same object to start, cancel and retry."""

    def __init__(
        self,
        *,
        store: WorkflowRunStore,
        queue: Any,
        make_supervisor: Callable[[], Any],
        agent_installed: Callable[[str], bool],
        skill_loader: Any = None,
        decisions: Any = None,
        activity: Any = None,
        notify: Callable[[str, str], Awaitable[None]] | None = None,
        on_end: Callable[[dict[str, Any], list[StepResult]], Awaitable[Any]] | None = None,
        config: RunConfig | None = None,
    ) -> None:
        self._store = store
        self._queue = queue
        self._make_supervisor = make_supervisor
        self._agent_installed = agent_installed
        self._skill_loader = skill_loader
        self._decisions = decisions
        self._activity = activity
        self._notify = notify
        self._on_end = on_end
        self._config = config
        self._sweeper: asyncio.Task | None = None  # type: ignore[type-arg]

    @property
    def config(self) -> RunConfig:
        if self._config is None:
            self._config = load_run_config(self._skill_loader)
        return self._config

    # ── reading ───────────────────────────────────────────────────────

    async def _load(self, run_id: str) -> tuple[dict[str, Any], WorkflowDef] | None:
        run = await self._store.get_run(run_id)
        if run is None:
            return None
        return run, definition_from_dict(run["definition"])

    @staticmethod
    def _states(run: Mapping[str, Any]) -> dict[str, str]:
        return {s["step_id"]: s["state"] for s in run["steps"]}

    @staticmethod
    def _row(run: Mapping[str, Any], step_id: str) -> dict[str, Any] | None:
        return next((s for s in run["steps"] if s["step_id"] == step_id), None)

    async def _write(self, run_id: str, build: Callable[[dict[str, Any], WorkflowDef], dict[str, Any] | None]) -> tuple[dict[str, Any], int | None] | None:
        """Read, build one change from what was read, write it. A change built
        from an old reading is refused by the store; read again and rebuild.
        Returns the run as read and the new attempt id, or None when ``build``
        decided there is nothing to write."""
        for _ in range(_WRITE_TRIES):
            loaded = await self._load(run_id)
            if loaded is None:
                return None
            run, wf = loaded
            change = build(run, wf)
            if change is None:
                return None
            try:
                _, attempt_id = await self._store.change(run_id, run["change"], **change)
            except StaleChange:
                continue
            return run, attempt_id
        raise RuntimeError(f"workflow run {run_id} kept changing under the engine; try again")

    # ── the queue ─────────────────────────────────────────────────────

    async def _enqueue(self, run_id: str, step_id: str, turn: int) -> None:
        await self._queue.enqueue(JOB_TYPE, job_payload(run_id, step_id, turn), max_attempts=0, deduplicate=True)

    # ── starting ──────────────────────────────────────────────────────

    async def start(self, run_id: str) -> None:
        """Put the first step in line, or the start's question when the
        definition leaves a choice before the first step."""
        loaded = await self._load(run_id)
        if loaded is None:
            return
        run, wf = loaded
        moves = allowed_moves(wf, self._states(run), after=None, ways_back_taken=run["ways_back"],
                              max_ways_back=self.config.max_ways_back)
        if needs_question(moves):
            await self._enqueue(run_id, "", 0)
            return
        await self._advance(run_id, after=None, turn=0)

    # ── one job ───────────────────────────────────────────────────────

    async def handle(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """The work queue's handler for ``workflow_step``."""
        run_id = str(payload.get("run_id") or "")
        step_id = str(payload.get("step_id") or "")
        turn = int(payload.get("turn") or 0)
        loaded = await self._load(run_id)
        if loaded is None:
            return {"ok": True, "note": "no such run"}
        run, wf = loaded
        if run["status"] == "failed" and step_id:
            row = self._row(run, step_id)
            if row is not None and row["state"] == "failed" and int(row["turn"]) == turn:
                # The failed step's queue row was run again: a person pressed
                # Retry on the Work Queue page. It does what Retry on the run does.
                outcome = await self.retry(run_id, step_id=step_id, who="person")
                return {"ok": True, "note": "started again from the work queue", **outcome}
        if run["status"] in FINISHED_RUN_STATES:
            return {"ok": True, "note": f"the run is {run['status']}"}
        if run["cancel_requested"]:
            await self._finish_cancel(run_id)
            return {"ok": True, "note": "the run was cancelled"}
        if not step_id:
            await self._advance(run_id, after=None, turn=0)
            return {"ok": True, "note": "started"}
        row = self._row(run, step_id)
        step = next((s for s in wf.steps if s.id == step_id), None)
        if row is None or step is None:
            return {"ok": True, "note": f"no step {step_id!r} in this run"}
        if int(row["turn"]) != turn:
            return {"ok": True, "note": "that turn of the step is over"}
        if row["state"] == "done":
            await self._advance(run_id, after=step_id, turn=turn)
            return {"ok": True, "note": "the result was already stored"}
        if row["state"] not in ("queued", "running"):
            return {"ok": True, "note": f"the step is {row['state']}"}
        if not counted(step):
            await self._pass_link(run_id, step_id)
            await self._advance(run_id, after=step_id, turn=turn)
            return {"ok": True, "note": "link passed"}
        if not self._agent_installed(step.agent_key):
            detail = f'The agent "{step.agent_key}" that carries out "{step.label}" is not installed.'
            await self._fail(run_id, step_id, turn, cause="agent_missing", detail=detail, attempt_id=None)
            raise JobFailed("workflow:agent_missing", detail, report={"run_id": run_id, "step_id": step_id})
        return await self._carry_out(run_id, step, turn)

    async def _pass_link(self, run_id: str, step_id: str) -> None:
        def build(run: dict, wf: WorkflowDef) -> dict | None:
            states = {**self._states(run), step_id: "done"}
            return {"steps": {step_id: {"state": "done", "moved": 0, "ended_at": _now()}},
                    "run": {"status": derive_run_status(wf, states, ended=run["ended"])},
                    "events": [{"what": "link_passed", "step_id": step_id, "who": "engine"}]}
        await self._write(run_id, build)

    async def _carry_out(self, run_id: str, step: WorkflowStep, turn: int) -> dict[str, Any]:
        from agntspace.activity.decisions import correlation_scope
        from agntspace.agent.artifact_sink import ArtifactCollector
        from agntspace.agent_runs.recorder import track_run
        from agntspace.infra.run_step_scope import run_step_label, run_step_scope

        attempts = await self._store.attempts(run_id, step_id=step.id)
        interrupted = [a["id"] for a in attempts if a["turn"] == turn and a["status"] == "running"]
        state: dict[str, Any] = {}

        def opening(run: dict, wf: WorkflowDef) -> dict | None:
            row = self._row(run, step.id)
            if row is None or int(row["turn"]) != turn or row["state"] not in ("queued", "running"):
                return None
            number = int(row["attempts"]) + 1
            state["number"] = number
            states = {**self._states(run), step.id: "running"}
            events = [{"what": "attempt_interrupted", "step_id": step.id, "who": "engine",
                       "reason": "the process carrying it out stopped", "data": {"attempt": a}} for a in interrupted]
            events.append({"what": "step_started", "step_id": step.id, "who": "engine",
                           "data": {"turn": turn, "attempt": number}})
            run_cols: dict[str, Any] = {"status": derive_run_status(wf, states, ended=run["ended"])}
            if not run.get("started_at"):
                run_cols["started_at"] = _now()
            return {
                "run": run_cols,
                "steps": {step.id: {"state": "running", "attempts": number, "started_at": _now()}},
                "attempts": {a: {"status": "interrupted", "ended_at": _now()} for a in interrupted},
                "new_attempt": {"step_id": step.id, "turn": turn, "number": number, "status": "running",
                                "agent": step.agent_key},
                "events": events,
            }

        opened = await self._write(run_id, opening)
        if opened is None:
            return {"ok": True, "note": "the step is no longer in line"}
        run, attempt_id = opened
        wf = definition_from_dict(run["definition"])
        number = state["number"]
        earlier, own_draft = await self._handed_on(run, wf, step)
        row = self._row(run, step.id) or {}
        context = self._context(run, wf)
        supervisor = self._make_supervisor()
        collector = ArtifactCollector()
        cancelled = False
        error: BaseException | None = None
        results: list[StepResult] = []
        critique_log: list[dict] = []
        agent_run_id = ""
        started = datetime.now(UTC)
        cause = detail = ""
        try:
            async with track_run(title=f"{wf.name}: {step.label}", agent=step.agent_key, started_by="workflow run",
                                 kind="workflow", step_name=f"workflow step {step.id}") as rctx:
                agent_run_id = getattr(rctx, "run_id", "") or ""
                with correlation_scope(run["correlation_id"]), run_step_scope(
                    run_step_label(run_id, step.id, turn, number)
                ), collector:
                    task = asyncio.create_task(supervisor.run_step(
                        wf, step, context=context, earlier=earlier, note=str(row.get("note") or ""),
                        own_draft=own_draft, attempt=number,
                    ))
                    try:
                        cancelled = await self._watch(task, run_id)
                        if not cancelled:
                            results, critique_log = task.result()
                    except Exception as exc:  # the step broke rather than ended
                        error = exc
                if cancelled:
                    raise _StepEnded("Cancelled with the run")
                if error is not None or not results:
                    cause = "step_error"
                    detail = f"{type(error).__name__}: {error}" if error is not None else "The step returned nothing."
                elif step_failed(results[-1].content):
                    cause = "step_timeout" if results[-1].content.startswith("[TIMEOUT]") else "step_error"
                    detail = results[-1].content[:600]
                if cause:
                    raise _StepEnded(detail)  # so the agent-run record says the step failed
        except _StepEnded:
            pass
        duration_ms = int((datetime.now(UTC) - started).total_seconds() * 1000)
        if cancelled:
            await self._finish_cancel(run_id, attempt_id=attempt_id, step_id=step.id)
            return {"ok": True, "note": "cancelled while the step was running"}
        if not cause:
            await self._store_result(run_id, step, turn, attempt_id, results, critique_log, collector.artifacts,
                                     model=supervisor.step_model(step, wf.id) or "", agent_run_id=agent_run_id,
                                     duration_ms=duration_ms)
            await self._advance(run_id, after=step.id, turn=turn)
            return {"ok": True, "run_id": run_id, "step_id": step.id, "turn": turn, "attempt": number}
        return await self._attempt_failed(run_id, step, turn, attempt_id, number, cause, detail,
                                          agent_run_id=agent_run_id, duration_ms=duration_ms)

    async def _watch(self, task: asyncio.Task, run_id: str) -> bool:  # type: ignore[type-arg]
        """Wait for the step, looking every few seconds whether the run was
        cancelled. True when it was, and the step was stopped."""
        poll = self.config.cancel_poll
        while True:
            try:
                done, _ = await asyncio.wait({task}, timeout=poll)
            except asyncio.CancelledError:
                # The job itself is being stopped (the queue's wall clock, a
                # shutdown): the step must not run on without it.
                task.cancel()
                raise
            if done:
                return False
            try:
                asked = await self._store.cancel_requested(run_id)
            except Exception:
                log.debug("cancel check failed for %s", run_id, exc_info=True)
                asked = False
            if asked:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
                return True

    async def _handed_on(self, run: dict, wf: WorkflowDef, step: WorkflowStep) -> tuple[list[StepResult], str]:
        """The results this step is given, and its own last result.

        Only each step's CURRENT turn is handed on: a result of an older turn
        is history. A step that declares ``needs`` receives those results only.
        """
        turns = {s["step_id"]: int(s["turn"]) for s in run["steps"]}
        wanted = None
        if step.needs is not None:
            wanted = {s.id for s in wf.steps if s.output_name in set(step.needs)}
        attempts = await self._store.attempts(run["id"])
        latest: dict[str, dict] = {}
        own_draft = ""
        for a in attempts:  # in the order they were written
            if a["status"] != "done":
                continue
            if a["step_id"] == step.id:
                if int(a["turn"]) < turns.get(step.id, 1):
                    own_draft = str(a["result"] or "")
                continue
            if int(a["turn"]) != turns.get(a["step_id"]):
                continue
            if wanted is not None and a["step_id"] not in wanted:
                continue
            latest.pop(a["step_id"], None)
            latest[a["step_id"]] = a
        earlier = [StepResult(step_id=a["step_id"], agent_key=a["agent"], content=str(a["result"] or ""),
                              iteration=int(a["number"])) for a in latest.values()]
        return earlier, own_draft

    @staticmethod
    def _context(run: Mapping[str, Any], wf: WorkflowDef) -> str:
        parts = [render_inputs(wf, run.get("inputs") or {}), str(run.get("context") or "").strip()]
        return "\n\n".join(p for p in parts if p)

    async def _store_result(
        self, run_id: str, step: WorkflowStep, turn: int, attempt_id: int | None, results: list[StepResult],
        critique_log: list[dict], artifacts: list[dict], *, model: str, agent_run_id: str, duration_ms: int,
    ) -> None:
        last = results[-1]
        critique = [
            {"score": r.critique_score, "passed": r.critique_passed, "feedback": r.critique_feedback[:600],
             "agent": r.critique_agent, "draft": r.iteration}
            for r in results if r.critique_score is not None or r.critique_passed is not None
        ]
        files = [
            {"step_id": step.id, "attempt_id": attempt_id, "kind": str(a.get("kind") or ""),
             "title": str(a.get("title") or ""), "path": str(a.get("file_path") or a.get("path") or "")}
            for a in artifacts
        ]

        def build(run: dict, wf: WorkflowDef) -> dict | None:
            row = self._row(run, step.id)
            if row is None or int(row["turn"]) != turn or row["state"] != "running":
                return None
            states = {**self._states(run), step.id: "done"}
            events = [{"what": "step_done", "step_id": step.id, "who": "engine",
                       "data": {"turn": turn, "drafts": len(results), "files": len(files)}}]
            for entry in critique_log:
                events.append({"what": "critique", "step_id": step.id, "who": str(entry.get("agent") or "critic"),
                               "data": {k: v for k, v in entry.items() if k != "timestamp"}})
            return {
                "run": {"status": derive_run_status(wf, states, ended=run["ended"])},
                "steps": {step.id: {"state": "done", "moved": 0, "note": "", "reason": "", "ended_at": _now()}},
                "attempts": {attempt_id: {
                    "status": "done", "result": last.content, "agent": last.agent_key, "model": model,
                    "input_tokens": sum(r.input_tokens for r in results),
                    "output_tokens": sum(r.output_tokens for r in results),
                    "duration_ms": duration_ms, "critique": _json(critique), "agent_run_id": agent_run_id,
                    "ended_at": _now(),
                }} if attempt_id is not None else {},
                "artifacts": files,
                "events": events,
            }

        await self._write(run_id, build)

    async def _attempt_failed(
        self, run_id: str, step: WorkflowStep, turn: int, attempt_id: int | None, number: int, cause: str,
        detail: str, *, agent_run_id: str, duration_ms: int,
    ) -> dict[str, Any]:
        if number >= self.config.max_attempts:
            await self._fail(run_id, step.id, turn, cause=cause, detail=detail, attempt_id=attempt_id,
                             agent_run_id=agent_run_id, duration_ms=duration_ms)
            raise JobFailed(f"workflow:{cause}", detail, report={"run_id": run_id, "step_id": step.id,
                                                                  "turn": turn, "attempts": number})

        def build(run: dict, wf: WorkflowDef) -> dict | None:
            states = {**self._states(run), step.id: "queued"}
            return {
                "run": {"status": derive_run_status(wf, states, ended=run["ended"])},
                "steps": {step.id: {"state": "queued", "reason": cause}},
                "attempts": {attempt_id: {"status": "failed", "cause": cause, "detail": detail,
                                          "agent_run_id": agent_run_id, "duration_ms": duration_ms,
                                          "ended_at": _now()}} if attempt_id is not None else {},
                "events": [{"what": "attempt_failed", "step_id": step.id, "who": "engine", "reason": cause,
                            "data": {"attempt": number, "of": self.config.max_attempts, "detail": detail[:600]}}],
            }

        await self._write(run_id, build)
        # The queue tries again with its own waiting times (Rule 10).
        raise RuntimeError(
            f"workflow step {step.id} failed (attempt {number} of {self.config.max_attempts}): {detail[:300]}"
        )

    async def _fail(
        self, run_id: str, step_id: str, turn: int, *, cause: str, detail: str, attempt_id: int | None,
        agent_run_id: str = "", duration_ms: int = 0,
    ) -> None:
        def build(run: dict, wf: WorkflowDef) -> dict | None:
            if run["status"] in FINISHED_RUN_STATES:
                return None
            states = {**self._states(run), step_id: "failed"}
            return {
                "run": {"status": derive_run_status(wf, states, ended=run["ended"]), "ended_at": _now(),
                        "end_note": detail[:600]},
                "steps": {step_id: {"state": "failed", "reason": cause, "ended_at": _now()}},
                "attempts": {attempt_id: {"status": "failed", "cause": cause, "detail": detail,
                                          "agent_run_id": agent_run_id, "duration_ms": duration_ms,
                                          "ended_at": _now()}} if attempt_id is not None else {},
                "events": [
                    {"what": "step_failed", "step_id": step_id, "who": "engine", "reason": cause,
                     "data": {"turn": turn, "detail": detail[:600]}},
                    {"what": "run_failed", "step_id": step_id, "who": "engine", "reason": cause},
                ],
            }

        if await self._write(run_id, build) is not None:
            await self._end_run(run_id)

    # ── choosing the next move ────────────────────────────────────────

    async def _advance(self, run_id: str, *, after: str | None, turn: int) -> None:
        """Choose the next move after ``after`` (None: the start) and store it."""
        loaded = await self._load(run_id)
        if loaded is None:
            return
        run, wf = loaded
        if run["status"] in FINISHED_RUN_STATES:
            return
        if after is None:
            if any(s["state"] != "todo" for s in run["steps"] if self._counted(wf, s["step_id"])):
                return  # the start was already chosen
        else:
            row = self._row(run, after)
            if row is None or int(row["turn"]) != turn or row["moved"]:
                return  # this turn's move was already chosen
        for _ in range(len(wf.steps) + 2):
            loaded = await self._load(run_id)
            if loaded is None:
                return
            run, wf = loaded
            if run["status"] in FINISHED_RUN_STATES:
                return
            moves = allowed_moves(wf, self._states(run), after=after, ways_back_taken=run["ways_back"],
                                  max_ways_back=self.config.max_ways_back)
            if needs_question(moves):
                move, note, how, raw = await self._ask(run, wf, moves, after)
            else:
                move, note, how, raw = default_move(moves), "", "definition", []
            await self._apply_move(run_id, after=after, turn=turn, move=move, note=note, how=how, raw=raw)
            if move.kind != "skip":
                return

    @staticmethod
    def _counted(wf: WorkflowDef, step_id: str) -> bool:
        step = next((s for s in wf.steps if s.id == step_id), None)
        return step is not None and counted(step)

    async def _ask(
        self, run: dict, wf: WorkflowDef, moves: list[Move], after: str | None,
    ) -> tuple[Move, str, str, list[str]]:
        """Ask the supervisor; returns the move, its note, how it was chosen,
        and the raw answers (for the event)."""
        from agntspace.activity.decisions import correlation_scope
        from agntspace.infra.run_step_scope import run_step_scope

        cfg = self.config
        supervisor = self._make_supervisor()
        persona = supervisor.persona(wf)
        system = _fmt(
            cfg.question_system,
            supervisor_name=persona["name"], supervisor_role=persona["role"],
            supervisor_personality=persona["personality"], supervisor_expertise=persona["expertise"],
            workflow_name=wf.name, workflow_description=wf.description, team=persona["team"],
            steps=self._steps_text(run, wf), results=await self._results_text(run, wf),
            moves=self._moves_text(wf, moves),
        )
        answers: list[str] = []
        with correlation_scope(run["correlation_id"]), run_step_scope(f"{run['id']}/{after or 'start'}/move"):
            answer = await supervisor.ask(system, cfg.question_ask, timeout=cfg.question_timeout)
            if answer is None:
                return default_move(moves), "", "fallback:no_answer", answers
            answers.append(answer[:600])
            parsed = parse_move(answer, moves)
            if parsed is None:
                again = await supervisor.ask(
                    system, _fmt(cfg.question_refused, answer=answer.strip()[:200]), timeout=cfg.question_timeout,
                )
                if again is not None:
                    answers.append(again[:600])
                    parsed = parse_move(again, moves)
                if parsed is None:
                    return default_move(moves), "", "fallback:refused", answers
        move, note = parsed
        return move, note, "supervisor", answers

    def _steps_text(self, run: dict, wf: WorkflowDef) -> str:
        states = self._states(run)
        lines = []
        for step in wf.steps:
            if not counted(step):
                continue
            extra = " (optional)" if step.optional else ""
            lines.append(f"- {step.id}: {step.label}{extra} — {states.get(step.id, 'todo')}")
        return "\n".join(lines)

    async def _results_text(self, run: dict, wf: WorkflowDef) -> str:
        turns = {s["step_id"]: int(s["turn"]) for s in run["steps"]}
        labels = {s.id: s.label for s in wf.steps}
        latest: dict[str, dict] = {}
        for a in await self._store.attempts(run["id"]):
            if a["status"] == "done" and int(a["turn"]) == turns.get(a["step_id"]):
                latest[a["step_id"]] = a
        if not latest:
            return "No step has a result yet."
        return "\n\n".join(
            f"### {labels.get(sid, sid)} ({sid})\n{str(a['result'] or '')[:_RESULT_PREVIEW]}"
            for sid, a in latest.items()
        )

    def _moves_text(self, wf: WorkflowDef, moves: list[Move]) -> str:
        cfg = self.config
        labels = {s.id: s.label for s in wf.steps}
        lines = []
        for move in moves:
            template = cfg.move_lines.get(move.kind, "`{kind} {step}`")
            when = _fmt(cfg.move_when, when=move.when) if move.when else ""
            label = move.label or labels.get(move.step, move.step)
            lines.append("- " + _fmt(template, step=move.step, label=label, when=when, kind=move.kind))
        return "\n".join(lines)

    async def _apply_move(
        self, run_id: str, *, after: str | None, turn: int, move: Move, note: str, how: str, raw: list[str],
    ) -> None:
        enqueue: list[tuple[str, int]] = []
        ended = {"value": False}

        def build(run: dict, wf: WorkflowDef) -> dict | None:
            enqueue.clear()
            ended["value"] = False
            states = self._states(run)
            rows = {s["step_id"]: s for s in run["steps"]}
            step_cols: dict[str, dict[str, Any]] = {}
            run_cols: dict[str, Any] = {}
            event = {"what": "move", "step_id": move.step, "who": "supervisor" if how != "definition" else "engine",
                     "reason": note, "data": {"move": move.kind, "after": after or "", "how": how,
                                              "answers": raw}}
            events = [event]
            if how.startswith("fallback"):
                events.append({"what": "move_fallback", "who": "engine", "reason": how.split(":", 1)[1],
                               "data": {"answers": raw}})
            if after is not None:
                step_cols[after] = {"moved": 1}
            if move.kind == "next":
                step_cols[move.step] = {**step_cols.get(move.step, {}), "state": "queued"}
                states[move.step] = "queued"
                enqueue.append((move.step, int(rows[move.step]["turn"])))
            elif move.kind == "skip":
                step_cols[move.step] = {"state": "skipped", "reason": note or "skipped", "ended_at": _now()}
                states[move.step] = "skipped"
                if after is not None:
                    step_cols[after] = {}  # the run decides again after a skip; the move is not over yet
            elif move.kind == "back":
                for sid in steps_to_reopen(wf, states, move.step):
                    row = rows[sid]
                    again = row["state"] in ("done", "failed", "skipped", "running", "queued")
                    step_cols[sid] = {"state": "todo", "turn": int(row["turn"]) + (1 if again else 0),
                                      "attempts": 0, "note": "", "reason": "", "moved": 0}
                    states[sid] = "todo"
                step_cols[move.step]["state"] = "queued"
                step_cols[move.step]["note"] = note
                states[move.step] = "queued"
                key = way_key(after or "", move.step)
                taken = dict(run["ways_back"])
                taken[key] = int(taken.get(key, 0)) + 1
                run_cols["ways_back"] = taken
                enqueue.append((move.step, int(step_cols[move.step]["turn"])))
            elif move.kind == "finish":
                for step in wf.steps:
                    if not counted(step) and states.get(step.id) == "todo":
                        step_cols[step.id] = {"state": "done", "ended_at": _now()}
                run_cols.update({"ended": "done", "ended_at": _now()})
                ended["value"] = True
                events.append({"what": "run_done", "who": "engine"})
            elif move.kind == "stop":
                run_cols.update({"ended": "stopped", "end_note": note or "stopped by the supervisor",
                                 "ended_at": _now()})
                ended["value"] = True
                events.append({"what": "run_stopped", "who": "supervisor", "reason": note})
            run_cols["status"] = derive_run_status(wf, states, ended=run_cols.get("ended", run["ended"]))
            return {"run": run_cols, "steps": {k: v for k, v in step_cols.items() if v}, "events": events}

        written = await self._write(run_id, build)
        if written is None:
            return
        run, _ = written
        if how != "definition":
            await self._record_move(run, move, note, how, after)
        for step_id, step_turn in enqueue:
            await self._enqueue(run_id, step_id, step_turn)
        if ended["value"]:
            await self._end_run(run_id)

    async def _record_move(self, run: dict, move: Move, note: str, how: str, after: str | None) -> None:
        if self._decisions is None:
            return
        wf_def = run["definition"]
        try:
            from agntspace.activity.decisions import correlation_scope

            with correlation_scope(run["correlation_id"]):
                await self._decisions.record(
                    actor=str(wf_def.get("supervisor") or "supervisor"), action_type="workflow_move",
                    action_target=f"{run['workflow_id']}/{move.step or move.kind}",
                    contract_action="delegate_task",
                    contract_result="allowed" if how == "supervisor" else "fallback",
                    triggered_by="workflow_run",
                    rationale=note or f"{move.kind} {move.step}".strip(),
                    result_status=move.kind,
                    details={"run_id": run["id"], "move": move.kind, "step": move.step, "after": after or "",
                             "how": how},
                )
        except Exception:
            log.debug("workflow_move decision record failed", exc_info=True)

    # ── cancel and retry ──────────────────────────────────────────────

    async def cancel(self, run_id: str, *, who: str) -> dict[str, Any]:
        """Stop a run. A step that is running stops within a few seconds; a run
        whose step is only in line is cancelled at once."""
        result: dict[str, Any] = {}

        def build(run: dict, wf: WorkflowDef) -> dict | None:
            result.clear()
            if run["status"] in FINISHED_RUN_STATES:
                result["refused"] = f"the run is already {run['status']}"
                return None
            running = [s["step_id"] for s in run["steps"] if s["state"] == "running"]
            events = [{"what": "cancel_asked", "who": who}]
            if running:
                result["cancelling"] = True
                return {"run": {"cancel_requested": 1}, "events": events}
            result["cancelled"] = True
            queued = {s["step_id"]: {"state": "todo", "reason": "cancelled"}
                      for s in run["steps"] if s["state"] == "queued"}
            events.append({"what": "run_cancelled", "who": who})
            return {"run": {"cancel_requested": 1, "ended": "cancelled", "status": "cancelled", "ended_at": _now()},
                    "steps": queued, "events": events}

        written = await self._write(run_id, build)
        if written is None:
            return result or {"refused": "no such run"}
        if result.get("cancelled"):
            await self._end_run(run_id)
        return result

    async def _finish_cancel(self, run_id: str, *, attempt_id: int | None = None, step_id: str = "") -> None:
        def build(run: dict, wf: WorkflowDef) -> dict | None:
            if run["status"] in FINISHED_RUN_STATES:
                return None
            steps = {s["step_id"]: {"state": "todo", "reason": "cancelled"}
                     for s in run["steps"] if s["state"] in ("queued", "running")}
            return {
                "run": {"ended": "cancelled", "status": "cancelled", "ended_at": _now()},
                "steps": steps,
                "attempts": {attempt_id: {"status": "cancelled", "ended_at": _now()}} if attempt_id is not None else {},
                "events": [{"what": "run_cancelled", "step_id": step_id, "who": "engine",
                            "reason": "stopped within the running step" if step_id else ""}],
            }

        if await self._write(run_id, build) is not None:
            await self._end_run(run_id)

    async def retry(self, run_id: str, *, step_id: str = "", who: str) -> dict[str, Any]:
        """Start an ended run again from a step: the one that failed or was
        cancelled when none is named. That step and every step after it run
        again; the results before it are kept."""
        result: dict[str, Any] = {}

        def build(run: dict, wf: WorkflowDef) -> dict | None:
            result.clear()
            if run["status"] not in FINISHED_RUN_STATES:
                result["refused"] = "the run is still going; cancel it first or let it end"
                return None
            target = step_id or retry_target(wf, run["steps"], run["status"])
            if not target:
                result["refused"] = "the run finished; name the step to run again from"
                return None
            if not self._counted(wf, target):
                result["refused"] = f"there is no step {target!r} to run again"
                return None
            rows = {s["step_id"]: s for s in run["steps"]}
            states = self._states(run)
            steps: dict[str, dict[str, Any]] = {}
            for sid in steps_to_reopen(wf, states, target):
                row = rows[sid]
                again = row["state"] in ("done", "failed", "skipped") or int(row["attempts"]) > 0
                steps[sid] = {"state": "todo", "turn": int(row["turn"]) + (1 if again else 0), "attempts": 0,
                              "note": "", "reason": "", "moved": 0, "ended_at": None}
                states[sid] = "todo"
            steps[target]["state"] = "queued"
            states[target] = "queued"
            result.update({"retried": True, "step_id": target, "turn": steps[target]["turn"]})
            return {
                "run": {"status": derive_run_status(wf, states), "ended": "", "end_note": "", "cancel_requested": 0,
                        "ended_at": None},
                "steps": steps,
                "events": [{"what": "retried", "step_id": target, "who": who}],
            }

        written = await self._write(run_id, build)
        if written is None:
            return result or {"refused": "no such run"}
        await self._enqueue(run_id, result["step_id"], result["turn"])
        return result

    # ── the end of a run ──────────────────────────────────────────────

    async def _end_run(self, run_id: str) -> None:
        """What an ended run owes: a decision, an activity event, a line in the
        conversation it came from, and its hook (the goal feed). Each is
        best-effort: the run's own state is already stored."""
        loaded = await self._load(run_id)
        if loaded is None:
            return
        run, wf = loaded
        states = self._states(run)
        counts = count_steps(wf, states)
        status = run["status"]
        failed_step = next((s for s in run["steps"] if s["state"] == "failed"), None)
        results = await self._final_results(run)
        if self._decisions is not None:
            try:
                from agntspace.activity.decisions import correlation_scope

                with correlation_scope(run["correlation_id"]):
                    await self._decisions.record(
                        actor=wf.supervisor or "supervisor", action_type="workflow_run", action_target=wf.id,
                        contract_action="delegate_task",
                        contract_result="allowed" if status == "done" else "failed",
                        triggered_by="workflow_run",
                        rationale=f"Workflow {wf.id} {status}: {counts['passed']} of {counts['total']} steps passed",
                        result_status=status,
                        details={"run_id": run_id, "status": status, "counts": counts,
                                 "started_by": run["started_by"], "end_note": run.get("end_note") or ""},
                    )
            except Exception:
                log.debug("workflow_run decision record failed", exc_info=True)
        if self._activity is not None:
            try:
                self._activity.log(
                    category="agent", action=f"workflow_run_{status}",
                    summary=f"Workflow {wf.name} {status} ({counts['passed']} of {counts['total']} steps)",
                    details={"run_id": run_id, "workflow": wf.id, "status": status, "counts": counts,
                             "end_note": run.get("end_note") or ""},
                    importance="high" if status == "failed" else "medium",
                )
            except Exception:
                log.debug("workflow run activity event failed", exc_info=True)
        if self._notify is not None and run.get("conversation_id"):
            text = self._end_message(run, wf, counts, failed_step)
            if text:
                try:
                    await self._notify(run["conversation_id"], text)
                except Exception:
                    log.debug("workflow run end report failed", exc_info=True)
        if self._on_end is not None:
            try:
                outcome = await self._on_end(run, results)
            except Exception:
                log.warning("workflow run end hook failed for %s", run_id, exc_info=True)
                outcome = None
            if isinstance(outcome, dict) and outcome.get("attempted"):
                with contextlib.suppress(Exception):
                    await self._write(run_id, lambda _r, _w: {"events": [
                        {"what": "goal_feed", "who": "engine", "data": outcome},
                    ]})

    def _end_message(self, run: dict, wf: WorkflowDef, counts: dict, failed_step: dict | None) -> str:
        messages = self.config.messages
        lang = str((run.get("inputs") or {}).get("language") or "en")
        table = messages.get(lang) or messages.get("en") or {}
        template = table.get(run["status"]) or ""
        if not template:
            return ""
        label = ""
        if failed_step is not None:
            label = next((s.label for s in wf.steps if s.id == failed_step["step_id"]), failed_step["step_id"])
        return _fmt(template, workflow=wf.name, passed=counts["passed"], total=counts["total"],
                    skipped=counts["skipped"], step=label, detail=run.get("end_note") or "",
                    note=run.get("end_note") or "")

    async def _final_results(self, run: dict) -> list[StepResult]:
        turns = {s["step_id"]: int(s["turn"]) for s in run["steps"]}
        latest: dict[str, dict] = {}
        for a in await self._store.attempts(run["id"]):
            if a["status"] == "done" and int(a["turn"]) == turns.get(a["step_id"]):
                latest.pop(a["step_id"], None)
                latest[a["step_id"]] = a
        return [StepResult(step_id=a["step_id"], agent_key=a["agent"], content=str(a["result"] or ""),
                           iteration=int(a["number"])) for a in latest.values()]

    # ── the sweep ─────────────────────────────────────────────────────

    async def sweep(self) -> dict[str, int]:
        """Put back in line what a crash between two writes left without a job.

        This is what makes "a run continues after a restart" true for the
        steps the queue itself cannot know about.
        """
        fixed = {"queued": 0, "moves": 0, "starts": 0, "cancelled": 0}
        for run in await self._store.live_runs():
            try:
                wf = definition_from_dict(run["definition"])
                if run["cancel_requested"]:
                    live = [s for s in run["steps"] if s["state"] in ("queued", "running")
                            and await self._queue.has_live_job(JOB_TYPE, job_payload(run["id"], s["step_id"], s["turn"]))]
                    if not live:
                        await self._finish_cancel(run["id"])
                        fixed["cancelled"] += 1
                    continue
                active = [s for s in run["steps"] if s["state"] in ("queued", "running")]
                for row in active:
                    if not await self._queue.has_live_job(JOB_TYPE, job_payload(run["id"], row["step_id"], row["turn"])):
                        await self._enqueue(run["id"], row["step_id"], int(row["turn"]))
                        fixed["queued"] += 1
                if active:
                    continue
                pending_move = [s for s in run["steps"] if s["state"] == "done" and not s["moved"]
                                and self._counted(wf, s["step_id"])]
                for row in pending_move:
                    if not await self._queue.has_live_job(JOB_TYPE, job_payload(run["id"], row["step_id"], row["turn"])):
                        await self._enqueue(run["id"], row["step_id"], int(row["turn"]))
                        fixed["moves"] += 1
                untouched = all(s["state"] == "todo" for s in run["steps"] if self._counted(wf, s["step_id"]))
                if untouched and not pending_move and not await self._queue.has_live_job(JOB_TYPE, job_payload(run["id"], "", 0)):
                    await self.start(run["id"])
                    fixed["starts"] += 1
            except Exception:
                log.warning("workflow run sweep failed for %s", run.get("id"), exc_info=True)
        if any(fixed.values()):
            log.info("workflow run sweep: %s", fixed)
        return fixed

    def start_sweeper(self) -> None:
        """Run :meth:`sweep` now and every ``sweep_seconds`` (queue-draining
        process only)."""
        if self._sweeper is not None and not self._sweeper.done():
            return

        async def loop() -> None:
            while True:
                try:
                    await self.sweep()
                except asyncio.CancelledError:
                    raise
                except Exception:
                    log.warning("workflow run sweep failed", exc_info=True)
                await asyncio.sleep(self.config.sweep_seconds)

        self._sweeper = asyncio.create_task(loop())

    def stop_sweeper(self) -> None:
        if self._sweeper is not None:
            self._sweeper.cancel()
            self._sweeper = None


def _json(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)
