"""Workflow Supervisor — adaptive multi-agent workflow execution.

The supervisor sits between workflow definitions and the orchestrator.
It decides what to do next based on results, not a hardcoded sequence.

Architecture:
    Workflow definition (declarative steps)
      → Supervisor (LLM-powered coordinator)
        → Orchestrator (execution engine: dispatch, tools, contract)

The supervisor can:
- Execute steps sequentially or in parallel
- Loop back when quality is insufficient
- Skip steps that aren't needed
- Abort early on blocking issues
- Dynamically insert steps based on results
"""

from __future__ import annotations

import inspect
import logging
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from agntspace.agent.step_handoff import (
    HandoffLimits,
    earlier_results_block,
    load_limits,
    own_draft_block,
    step_failed,
)
from agntspace.llm.base import Message

if TYPE_CHECKING:
    from agntspace.agent.orchestrator import Orchestrator
    from agntspace.llm.base import LLMProvider
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)

# Maximum supervisor iterations to prevent runaway loops
MAX_ITERATIONS = 15

# Times the supervisor may start one step in a run. The prompt asks it to stop
# earlier; this is the engine's own bound.
MAX_STEP_ATTEMPTS = 3

# Per-step timeout (seconds). Prevents a stuck agent (hung LLM call,
# slow scrape, etc.) from blocking the whole workflow indefinitely.
# Surfaced as a ``[TIMEOUT]`` step result so the supervisor can loop
# with feedback or abort — same surface as any other step error.
# Deliberately generous (240s = 4min) so legitimate long work
# (multi-URL scrapes, reasoning-tier LLM calls) can complete.
STEP_TIMEOUT_SECONDS = 240.0

# The local twin, sized the same way as its HTTP counterpart: strictly greater
# than LOCAL_HTTP_TIMEOUT_SECONDS (600) plus room for the retry the provider is
# allowed, so a stalled local call still fails at the LLM layer with a clean
# retryable error rather than as an opaque step-level [TIMEOUT].
LOCAL_STEP_TIMEOUT_SECONDS = 900.0


def step_timeout_for(model: str | None) -> float:
    """The step budget for a dispatch that will run on ``model``.

    ``None`` means "not resolvable here" and takes the cloud number — the
    conservative choice, because that is what the supervisor did for every
    step before this existed.
    """
    return (
        LOCAL_STEP_TIMEOUT_SECONDS
        if str(model or "").startswith("ollama/")
        else STEP_TIMEOUT_SECONDS
    )

# Supervisor decision LLM timeout (seconds). The _decide() call chooses
# the next action (dispatch / loop / skip / done / abort) via an LLM
# request — if that call hangs, the whole workflow freezes silently
# (no dispatch fires, no timeout, no activity event). Short ceiling
# because _decide prompts are small (~300 output tokens) and always use
# the reasoning tier; a call that runs >60s is stuck, not slow.
# On timeout we abort the workflow with a clear reason.
DECIDE_TIMEOUT_SECONDS = 60.0

# Retry pacing for re-dispatched steps (G4, 2026-07-20). A step retry used
# to fire immediately, hammering an agent/LLM that just failed. Exponential
# backoff with jitter: base·2^(attempt-2), capped, ±25% jitter so parallel
# workflows don't synchronize their retries. arch:deterministic — structural
# retry pacing (Rule 12's "structural safety nets" class), not strategy.
STEP_RETRY_BASE_SECONDS = 2.0
STEP_RETRY_CAP_SECONDS = 30.0

# What ``on_step`` is told about a step. One vocabulary, owned here: the chat's
# team job used to count two words of its own ("done" / "failed") that the
# supervisor never said, and so reported every run as having done nothing.
STEP_RUNNING = "running"
STEP_COMPLETED = "completed"
STEP_FAILED = "failed"
STEP_SKIPPED = "skipped"


# arch:deterministic — the grammar of a decision line, not a judgement about it.
_QUOTES = "\"“”„«»"
_AROUND_AN_ID = "`*<>[](),;:'." + _QUOTES


def _split_step_args(args: str) -> tuple[list[str], str]:
    """The step ids of a decision line, and the quoted words after them.

    ``tell "the code word"`` names the step ``tell``. Models add a note where
    the format has none, and dress an id up as code or in bold; read as one
    string that was a step nobody had defined.
    """
    cut = next((i for i, ch in enumerate(args) if ch in _QUOTES), len(args))
    ids = [t for t in (raw.strip(_AROUND_AN_ID) for raw in args[:cut].replace(",", " ").split()) if t]
    note = args[cut:].strip()
    return ids, note[1:].rstrip().rstrip(_QUOTES).strip() if note else ""


async def notify_step(on_step: Any | None, step_id: str, status: str, result: str | None = None) -> None:
    """Tell a listener about a step. The callback may be plain or async.

    Progress is a courtesy to whoever is watching, so a listener that breaks
    is logged and never ends the run it was only observing.
    """
    if on_step is None:
        return
    try:
        outcome = on_step(step_id, status, result)
        if inspect.isawaitable(outcome):
            await outcome
    except Exception:
        log.warning("step listener failed for %s (%s)", step_id, status, exc_info=True)


@dataclass
class CritiqueSpec:
    """Declarative critique configuration on a workflow step.

    When present, after the primary specialist produces output, the
    supervisor dispatches ``agent`` with the ``skill`` (defaults to
    ``critique-protocol``) to rate the output. If the parsed score is
    below ``threshold``, the primary is dispatched again with the
    critique feedback — up to ``max_revisions`` times. The rubric
    override is appended to the default rubric from the skill's YAML.

    This is opt-in per step: workflows without a ``critique`` block on
    a step behave exactly as before (no new dispatches, no regressions).
    Step-level defaults for threshold/max_revisions are filled in from
    ``critique-protocol/config/critique.yaml`` at resolution time.
    """

    agent: str                                      # agent_key of the critic
    skill: str = "critique-protocol"                # skill the critic runs
    threshold: float | None = None                  # override for YAML default
    max_revisions: int | None = None                # override for YAML default
    rubric: list[str] = field(default_factory=list)  # extra dimensions beyond default


# WFL1-02: what kind of work a step is. Only ``agent`` and ``link`` can be
# carried out by a stored run today; the other three are accepted in a file so
# a workflow can be written before the package that moves such a step ships.
# arch:deterministic — schema vocabulary, not strategy.
STEP_KINDS = ("agent", "person", "approval", "automatic", "link")
RUNNABLE_STEP_KINDS = frozenset({"agent", "link"})


@dataclass
class WorkflowStep:
    """A step in a workflow definition."""

    id: str
    agent_key: str
    label: str
    description: str
    skills: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    critique: CritiqueSpec | None = None  # optional review loop (opt-in per step)
    model: str | None = None  # per-step model override (workflow author pins this step's model)
    # WFL1-02. ``needs`` and ``optional`` are None when the file does not
    # declare them: a declared ``optional: false`` still ends today's freedom.
    phase: str = ""
    kind: str = "agent"
    produces: str = ""
    needs: list[str] | None = None
    optional: bool | None = None

    @property
    def output_name(self) -> str:
        """The name the step's result is known by: ``produces``, else its id."""
        return self.produces or self.id


@dataclass
class WorkflowPhase:
    """A named stage of a workflow; its steps stand together, in phase order."""

    id: str
    label: str


@dataclass
class WorkflowInput:
    """A value a person gives when starting a run."""

    id: str
    label: str
    type: str
    required: bool = False
    options: list[str] = field(default_factory=list)
    default: Any = None
    description: str = ""


@dataclass
class WayBack:
    """A declared return to an earlier step, read by the supervisor."""

    from_step: str
    to_step: str
    label: str
    when: str


@dataclass
class WorkflowDef:
    """Declarative workflow definition."""

    id: str
    name: str
    description: str
    supervisor: str = ""  # agent key of the supervisor for this workflow
    steps: list[WorkflowStep] = field(default_factory=list)
    # B4 (2026-09-06): where the definition came from — "shipped" (the
    # _meta/workflow-catalog files) or "user" (agntspace/system/workflows) —
    # stamped by the loader, never written in the file; and the icon the
    # Agents page shows (was a field only the TypeScript copy had).
    origin: str = "shipped"
    icon: str = ""
    phases: list[WorkflowPhase] = field(default_factory=list)
    inputs: list[WorkflowInput] = field(default_factory=list)
    ways_back: list[WayBack] = field(default_factory=list)

    @property
    def keeps_freedom(self) -> bool:
        """True when the file declares none of the keys that fix the order.

        Such a workflow keeps the judgment it had before stored runs: the
        supervisor may skip any coming step and return to any finished one.
        Without this the shipped workflows would lose skipping the day they
        became runs.
        """
        return not (
            self.phases or self.ways_back
            or any(s.optional is not None or s.needs is not None for s in self.steps)
        )


@dataclass
class StepResult:
    """Result from executing a single workflow step."""

    step_id: str
    agent_key: str
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    duration_ms: int = 0
    iteration: int = 1  # which attempt (1 = first, 2+ = feedback loop)
    # Critique-loop fields: populated when the step has a CritiqueSpec
    # and a review has been run against this output. None means either
    # the step has no critique configured, or the critique dispatch
    # itself failed (falls open — primary output is accepted).
    critique_score: float | None = None
    critique_feedback: str = ""
    critique_agent: str = ""
    critique_passed: bool | None = None  # True = above threshold, False = revision requested


@dataclass
class CritiqueResult:
    """Parsed output of one critique dispatch."""

    score: float
    justification: str
    concerns: list[str] = field(default_factory=list)
    raw_content: str = ""
    critic_agent: str = ""
    parse_ok: bool = True  # False when score couldn't be parsed (fails open)


@dataclass
class SupervisorDecision:
    """Parsed decision from the supervisor LLM."""

    # "dispatch", "parallel", "loop", "skip", "done", "abort" — plus the
    # parser-internal "unparseable", which _decide converts to retry/abort
    # and which never reaches the execution loop.
    action: str
    steps: list[str] = field(default_factory=list)  # step IDs to dispatch
    feedback: str = ""  # feedback context for loop actions
    reason: str = ""  # why this decision


@dataclass
class WorkflowExecution:
    """Full execution record for a workflow run."""

    workflow_id: str
    started_at: str = ""
    completed_at: str = ""
    # running, completed, aborted, incomplete (hit MAX_ITERATIONS without a
    # `done` decision — G2, 2026-07-20: recording that as "completed" was a
    # Rule 20 lie distinguishable only by a WARNING log line).
    status: str = "running"
    step_results: list[StepResult] = field(default_factory=list)
    supervisor_log: list[dict[str, Any]] = field(default_factory=list)
    total_iterations: int = 0


_SUPERVISOR_PROMPT = """You are {supervisor_name}, a {supervisor_role}.

{supervisor_personality}

{supervisor_expertise}

## Workflow: {workflow_name}
{workflow_description}

## Your Team
{team_description}

## Available Steps
{steps_description}

## Execution History
{execution_history}

## Actions
Based on the results so far and your domain expertise, decide what to do next:

- **dispatch <step_id>** — run a specific step next
- **parallel <step_id_1> <step_id_2>** — run multiple independent steps concurrently
- **loop <step_id> "<feedback>"** — re-run a step with feedback (quality was insufficient)
- **skip <step_id> "<reason>"** — skip a step that isn't needed based on results
- **done "<summary>"** — workflow is complete
- **abort "<reason>"** — stop early due to a blocking issue

## Rules
- You are the TEAM LEAD. Decide what your team does next — don't do the work yourself.
- Use your domain expertise to judge result quality — a generic "completed" is not enough.
- Don't loop more than 2 times on the same step — if it's still failing, move on and report.
- Parallelise when steps are genuinely independent.
- Skip steps when results make them unnecessary.
- Be efficient — don't run steps that won't add value.

## Output Format
Respond with EXACTLY ONE decision line, then a brief reason:

```decision
<action> <args>
```
reason: <why you chose this>"""


class WorkflowSupervisor:
    """LLM-powered workflow coordinator.

    Reads a workflow definition, dispatches steps through the orchestrator,
    and uses an LLM to decide what to do next based on results.
    """

    def __init__(
        self,
        orchestrator: Orchestrator,
        llm: LLMProvider,
        skill_loader: SkillLoader | None = None,
        *,
        decisions: Any = None,
        activity: Any = None,
    ) -> None:
        self._orchestrator = orchestrator
        self._llm = llm
        self._skill_loader = skill_loader
        # G2 (2026-07-20): executions used to live ONLY in the returned
        # in-memory dataclass — 0 workflow_run/critique rows in 83 days of
        # decision history. When wired (main.py passes both), every run
        # persists a `workflow_run` decision row and every critique a
        # `critique` row; critique failures emit an activity event.
        self._decisions = decisions
        self._activity = activity
        # Cached critique config so we don't re-read the skill YAML on every
        # step. Loaded lazily from `critique-protocol/config/critique.yaml`.
        self._critique_config: dict[str, Any] | None = None
        # Reflexion: bounded per-(agent, step) self-correction buffer, used
        # between critique-driven revisions. Scope is per `execute()` call
        # — see `_reset_reflexion` at the top of execute(). Config lives in
        # `_meta/reflexion-protocol/config/reflexion.yaml`.
        self._reflexion_buffer: Any | None = None
        self._reflexion_config: dict[str, Any] | None = None

    async def execute(
        self,
        workflow: WorkflowDef,
        context: str = "",
        on_step: Any | None = None,  # callback(step_id, STEP_*, result), plain or async
    ) -> WorkflowExecution:
        """Execute a workflow adaptively under supervisor control.

        Opens a ``workflow-<id>-*`` correlation scope for the whole run so
        every sub-dispatch, tool call, and decision rooted in this
        workflow shares one correlation id — distinguishable in
        ``/decisions`` from HTTP-originated calls (``http-*``), heartbeat
        pursuit (``goal-pursuit-*``), and watcher ingest (``watcher-*``).

        Args:
            workflow: The workflow definition to execute.
            context: Additional context to provide to each step.
            on_step: Optional callback for real-time progress updates.

        Returns:
            WorkflowExecution with all step results and supervisor decisions.
        """
        from agntspace.activity.decisions import (
            correlation_scope,
            new_correlation_id,
        )

        # Reset per-execution reflexion buffer so reflections from a prior
        # `execute()` call never bleed into this workflow's revisions.
        self._reset_reflexion()

        with correlation_scope(new_correlation_id(f"workflow-{workflow.id}")):
            return await self._execute_inner(workflow, context, on_step)

    async def _execute_inner(
        self,
        workflow: WorkflowDef,
        context: str,
        on_step: Any | None,
    ) -> WorkflowExecution:
        execution = WorkflowExecution(
            workflow_id=workflow.id,
            started_at=datetime.now(UTC).isoformat(),
        )

        # Track which steps have been executed and how many times
        step_attempts: dict[str, int] = {s.id: 0 for s in workflow.steps}
        step_map = {s.id: s for s in workflow.steps}

        for iteration in range(MAX_ITERATIONS):
            execution.total_iterations = iteration + 1

            # Ask the supervisor what to do next
            decision = await self._decide(workflow, execution)
            execution.supervisor_log.append({
                "iteration": iteration + 1,
                "action": decision.action,
                "steps": decision.steps,
                "feedback": decision.feedback,
                "reason": decision.reason,
                "timestamp": datetime.now(UTC).isoformat(),
            })

            log.info(
                "Supervisor [%s] iter %d: %s %s — %s",
                workflow.id, iteration + 1, decision.action,
                " ".join(decision.steps), decision.reason,
            )

            if decision.action == "done":
                execution.status = "completed"
                execution.completed_at = datetime.now(UTC).isoformat()
                break

            if decision.action == "abort":
                execution.status = "aborted"
                execution.completed_at = datetime.now(UTC).isoformat()
                log.warning("Supervisor aborted workflow %s: %s", workflow.id, decision.reason)
                break

            if decision.action == "skip":
                for sid in decision.steps:
                    step_attempts[sid] = -1  # mark as skipped
                    await notify_step(on_step, sid, STEP_SKIPPED, decision.reason)
                continue

            if decision.action in ("dispatch", "loop"):
                for sid in decision.steps:
                    step = step_map.get(sid)
                    if not step:
                        self._not_carried_out(execution, sid, "there is no step with that id")
                        continue

                    step_attempts[sid] = step_attempts.get(sid, 0) + 1
                    if step_attempts[sid] > MAX_STEP_ATTEMPTS:
                        self._not_carried_out(
                            execution, sid, f"it has already run {MAX_STEP_ATTEMPTS} times, which is the limit",
                        )
                        continue

                    # G4: pace retries — a re-dispatch of a step that already
                    # ran fires after exponential backoff + jitter instead of
                    # immediately hammering the agent/LLM that just failed.
                    if step_attempts[sid] >= 2:
                        await self._retry_backoff(step_attempts[sid], sid, workflow.id)

                    await notify_step(on_step, sid, STEP_RUNNING)

                    # Revision feedback is layered on top of the step's task
                    # when the supervisor chose ``loop``; the agent also gets
                    # its own draft back, since "improve it" needs the "it".
                    task = self._step_task(workflow, step, context, execution)
                    if decision.action == "loop" and decision.feedback:
                        original = task
                        draft = self._own_draft(workflow, step, execution)
                        task = (
                            f"REVISION REQUESTED — previous output was insufficient.\n\n"
                            f"Feedback: {decision.feedback}\n\n"
                            + (f"{draft}\n\n" if draft else "")
                            + f"Original task: {original}\n\n"
                            f"Please address the feedback and produce an improved result."
                        )

                    # Critique-driven dispatch when the step has a CritiqueSpec;
                    # otherwise single dispatch. Either way we get a list of
                    # StepResults (one when no critique/no revisions, multiple
                    # when critique forced revisions). The LAST entry is the
                    # accepted output; earlier entries are the rejected drafts
                    # kept for audit.
                    results = await self._dispatch_step_with_critique(
                        step=step,
                        task=task,
                        context=context,
                        first_attempt=step_attempts[sid],
                        execution=execution,
                        workflow_id=workflow.id,
                    )
                    for r in results:
                        execution.step_results.append(r)

                    if results:
                        await self._notify_result(on_step, results[-1])

            elif decision.action == "parallel":
                # Dispatch multiple steps concurrently
                import asyncio

                tasks = []
                for sid in decision.steps:
                    step = step_map.get(sid)
                    if not step:
                        self._not_carried_out(execution, sid, "there is no step with that id")
                        continue
                    step_attempts[sid] = step_attempts.get(sid, 0) + 1
                    await notify_step(on_step, sid, STEP_RUNNING)
                    tasks.append(self._dispatch_step(
                        step, self._step_task(workflow, step, context, execution),
                        context, step_attempts[sid], workflow_id=workflow.id,
                    ))

                if tasks:
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    for r in results:
                        if isinstance(r, StepResult):
                            execution.step_results.append(r)
                            await self._notify_result(on_step, r)
                        elif isinstance(r, Exception):
                            log.exception("Parallel step failed: %s", r)
        else:
            # Hit MAX_ITERATIONS without a `done`/`abort` decision. G2:
            # this used to record status="completed" — indistinguishable
            # from real completion except by a WARNING log line (Rule 20).
            execution.status = "incomplete"
            execution.completed_at = datetime.now(UTC).isoformat()
            log.warning("Supervisor hit max iterations for workflow %s", workflow.id)

        await self._record_execution(workflow, execution)
        return execution

    @staticmethod
    def _not_carried_out(execution: WorkflowExecution, step_id: str, why: str) -> None:
        """Keep, on the decision itself, why the engine did not act on it.

        ``_decide`` shows it to the supervisor. Without that the supervisor saw
        an unchanged history, made the same choice again, and used up its turns
        without one step running.
        """
        log.warning("Supervisor decision not carried out: step %r, %s", step_id, why)
        if execution.supervisor_log:
            execution.supervisor_log[-1].setdefault("not_carried_out", []).append({"step": step_id, "why": why})

    async def _notify_result(self, on_step: Any | None, result: StepResult) -> None:
        """Report a finished step as what it was: a failure is not "completed"."""
        status = STEP_FAILED if step_failed(result.content) else STEP_COMPLETED
        await notify_step(on_step, result.step_id, status, result.content[:200])

    def _handoff_limits(self, step: WorkflowStep, workflow_id: str) -> HandoffLimits:
        """How much earlier material fits the model this step will run on."""
        local = str(self._step_model(step, workflow_id) or "").startswith("ollama/")
        return load_limits(self._skill_loader, local=local)

    def _step_task(
        self, workflow: WorkflowDef, step: WorkflowStep, context: str, execution: WorkflowExecution,
    ) -> str:
        """Everything a step is asked with, for every way a step can be started.

        The workflow-level ``context`` (``goal:<slug>``, an ad-hoc question)
        comes first so the agent knows the target; without it the planner asked
        "what's the target?" (live autoresearch run 6). Then what the other
        steps produced, then the step's own instruction last, where a model
        reads it best.
        """
        parts: list[str] = []
        if context and context.strip():
            parts.append(f"Workflow target:\n{context.strip()}")
        earlier = earlier_results_block(
            execution.step_results, {s.id: s.label for s in workflow.steps},
            step_id=step.id, limits=self._handoff_limits(step, workflow.id),
        )
        if earlier:
            parts.append(earlier)
        parts.append(step.description)
        return "\n\n".join(parts)

    def _own_draft(self, workflow: WorkflowDef, step: WorkflowStep, execution: WorkflowExecution) -> str:
        """The step's own last result, or "" when it has none worth improving."""
        mine = [r for r in execution.step_results if r.step_id == step.id]
        return own_draft_block(mine[-1].content, self._handoff_limits(step, workflow.id)) if mine else ""

    async def _retry_backoff(self, attempt: int, step_id: str, workflow_id: str) -> None:
        """Sleep before re-dispatching a step (G4). Exponential with ±25%
        jitter; attempt 2 → ~2s, attempt 3 → ~4s, capped at 30s."""
        import asyncio
        import random

        delay = min(
            STEP_RETRY_BASE_SECONDS * (2 ** (attempt - 2)),
            STEP_RETRY_CAP_SECONDS,
        )
        delay *= 1.0 + random.uniform(-0.25, 0.25)
        log.info(
            "Supervisor backing off %.1fs before retry %d of step %s (%s)",
            delay, attempt, step_id, workflow_id,
        )
        await asyncio.sleep(delay)

    async def _record_execution(
        self, workflow: WorkflowDef, execution: WorkflowExecution,
    ) -> None:
        """Persist the finished run as a `workflow_run` decision row (G2).

        Executions used to exist only as the returned in-memory dataclass —
        the decision log had ZERO workflow_run rows ever, so /decisions
        could not show whether the supervision layer ran at all. Never
        raises; no logger wired (tests, minimal callers) → no-op.
        """
        if self._decisions is None:
            return
        ok = execution.status == "completed"
        critiques = [
            e for e in execution.supervisor_log
            if str(e.get("action", "")).startswith("critique")
        ]
        try:
            await self._decisions.record(
                actor=workflow.supervisor or "supervisor",
                action_type="workflow_run",
                action_target=workflow.id,
                contract_action="delegate_task",
                contract_result="allowed" if ok else "failed",
                triggered_by="workflow_supervisor",
                rationale=(
                    f"Workflow {workflow.id} {execution.status} after "
                    f"{execution.total_iterations} iteration(s), "
                    f"{len(execution.step_results)} step result(s)"
                ),
                result_status=execution.status,
                details={
                    "status": execution.status,
                    "iterations": execution.total_iterations,
                    "steps_executed": [r.step_id for r in execution.step_results],
                    "critiques_run": len(critiques),
                    "started_at": execution.started_at,
                    "completed_at": execution.completed_at,
                },
            )
        except Exception:
            log.debug("workflow_run decision record failed", exc_info=True)

    # ─── Critique protocol ────────────────────────────────────────────
    #
    # When a WorkflowStep has a CritiqueSpec, the supervisor dispatches
    # a critic agent after the primary's output and parses a structured
    # score. Below the threshold, the primary is re-dispatched with the
    # critique feedback — up to `max_revisions` times. All revisions
    # land in `execution.step_results` with `iteration` incrementing;
    # the last one is the accepted output. Critique dispatch events are
    # logged to `execution.supervisor_log` so the decision trail shows
    # both the work AND the review.
    #
    # The protocol is STRATEGY (rubric text, score format, thresholds)
    # living in `_meta/critique-protocol/config/critique.yaml`, loaded
    # via `_get_critique_config()`. The engine only decides WHEN to
    # fire and HOW to parse the score line — Rule 12 substrate.

    def _get_critique_config(self) -> dict[str, Any]:
        """Load the critique config from the skill YAML (cached)."""
        if self._critique_config is not None:
            return self._critique_config
        config: dict[str, Any] = {}
        if self._skill_loader is not None:
            try:
                loaded = self._skill_loader.load_skill_config_file(
                    "critique-protocol", "critique.yaml"
                )
                if isinstance(loaded, dict):
                    config = loaded
            except Exception:
                log.debug("critique config load failed; using fallback", exc_info=True)
        # arch:deterministic — fallback when critique-protocol skill YAML
        # is missing or malformed. Preserves the engine's ability to gate
        # on threshold and cap revisions without relying on the vault.
        self._critique_config = {
            "default_threshold": config.get("default_threshold", 0.70),
            "default_max_revisions": config.get("default_max_revisions", 2),
            "default_rubric": config.get("default_rubric") or [],
            "output_format": config.get("output_format") or {},
        }
        return self._critique_config

    def _resolve_threshold(self, spec: CritiqueSpec) -> float:
        """Step-level override wins; otherwise fall back to YAML default."""
        if spec.threshold is not None:
            return float(spec.threshold)
        return float(self._get_critique_config()["default_threshold"])

    def _resolve_max_revisions(self, spec: CritiqueSpec) -> int:
        if spec.max_revisions is not None:
            return max(0, int(spec.max_revisions))
        return max(0, int(self._get_critique_config()["default_max_revisions"]))

    def _build_critique_task(
        self,
        *,
        step: WorkflowStep,
        primary_agent: str,
        primary_output: str,
        original_task: str,
        rubric_override: list[str],
    ) -> str:
        """Assemble the review task for the critic.

        The critic's system prompt comes from the `critique-protocol`
        skill (loaded automatically when its skill name is in the
        agent's skills list). The task body gives the critic the
        primary's output and any step-specific rubric additions.
        """
        cfg = self._get_critique_config()
        rubric_lines: list[str] = []
        for dim in cfg.get("default_rubric") or []:
            if isinstance(dim, dict):
                name = dim.get("name", "")
                question = dim.get("question", "")
                if name and question:
                    rubric_lines.append(f"- **{name}**: {question}")
        # Filter falsy/whitespace overrides so YAML typos like
        # `rubric: ["brand-voice", "", null]` don't produce stray
        # `- ** **` / `**None**` bullets in the critic's prompt.
        for extra in rubric_override or []:
            if not extra:
                continue
            text = str(extra).strip()
            if not text:
                continue
            rubric_lines.append(f"- **{text}** (step-specific dimension)")
        rubric_block = "\n".join(rubric_lines) if rubric_lines else "- accuracy, groundedness, completeness, clarity, safety"

        # Bound the primary output so a 500KB draft doesn't blow past
        # small critics' context windows. At truncation we append a clear
        # marker so the critic knows it only saw a prefix and can rate
        # what it has rather than trying to guess the missing tail.
        _MAX_PRIMARY_CHARS = 40_000
        primary_body = primary_output or ""
        if len(primary_body) > _MAX_PRIMARY_CHARS:
            primary_body = (
                primary_body[:_MAX_PRIMARY_CHARS]
                + f"\n\n[... truncated — original output was {len(primary_output)} chars, "
                f"review based on first {_MAX_PRIMARY_CHARS} only]"
            )

        return (
            f"Review the output produced by **{primary_agent}** in response to the "
            f"task below. Score it on the rubric and list specific concerns.\n\n"
            f"## Rubric\n{rubric_block}\n\n"
            f"## Original task\n{original_task}\n\n"
            f"## Output to review\n{primary_body}\n\n"
            f"Follow the critique-protocol skill's output format exactly. "
            f"The supervisor's parser reads the first `SCORE:` line."
        )

    @staticmethod
    def _parse_critique(text: str) -> CritiqueResult:
        """Extract score, justification, and concerns from critic output.

        Tolerant parser: if `SCORE:` is missing or malformed, returns
        `parse_ok=False` with `score=1.0` so the supervisor falls OPEN —
        accepts the primary's output rather than looping forever on a
        broken review. A genuinely bad review should produce `SCORE: 0.0`;
        a missing review shouldn't block the workflow.
        """
        import re as _re

        if not text:
            return CritiqueResult(
                score=1.0, justification="Empty critique response",
                raw_content="", parse_ok=False,
            )

        score_match = _re.search(
            r"(?im)^\s*SCORE\s*:\s*(-?[0-9]*\.?[0-9]+)", text
        )
        if not score_match:
            return CritiqueResult(
                score=1.0,
                justification="Could not parse SCORE line — accepting primary output",
                raw_content=text,
                parse_ok=False,
            )
        try:
            raw_score = float(score_match.group(1))
        except ValueError:
            return CritiqueResult(
                score=1.0,
                justification="SCORE value not numeric",
                raw_content=text,
                parse_ok=False,
            )
        score = max(0.0, min(1.0, raw_score))

        # Justification — one paragraph after "JUSTIFICATION:" up to
        # the CONCERNS header or end of text.
        just_match = _re.search(
            r"(?is)JUSTIFICATION\s*:\s*(.+?)(?=\n\s*CONCERNS\s*:|\Z)", text
        )
        justification = just_match.group(1).strip() if just_match else ""

        # Concerns — bullet lines after "CONCERNS:" header.
        concerns: list[str] = []
        concerns_match = _re.search(
            r"(?is)CONCERNS\s*:\s*(.+?)\Z", text
        )
        if concerns_match:
            for line in concerns_match.group(1).splitlines():
                stripped = line.strip()
                if stripped.startswith(("-", "*")):
                    body = stripped.lstrip("-* ").strip()
                    if body:
                        concerns.append(body)

        return CritiqueResult(
            score=score,
            justification=justification,
            concerns=concerns,
            raw_content=text,
            parse_ok=True,
        )

    def _format_revision_feedback(self, critique: CritiqueResult) -> str:
        """Compose the feedback block the primary sees on a revision pass."""
        lines = [f"A reviewer scored this output {critique.score:.2f} and requested revision."]
        if critique.justification:
            lines.append(f"\nReviewer justification:\n{critique.justification}")
        if critique.concerns:
            lines.append("\nSpecific concerns to address:")
            for c in critique.concerns:
                lines.append(f"- {c}")
        return "\n".join(lines)

    # ─── Reflexion between retries (Shinn et al. 2023, re-implemented) ───

    def _reset_reflexion(self) -> None:
        """Wipe the per-execution reflexion buffer. Called at `execute()` start."""
        from agntspace.agent.reflexion import ReflectionBuffer, load_reflexion_config

        if self._reflexion_config is None:
            self._reflexion_config = load_reflexion_config(self._skill_loader)
        cfg = self._reflexion_config
        self._reflexion_buffer = ReflectionBuffer(
            max_per_step=int(cfg.get("max_reflections_per_step", 3)),
        )

    def _reflexion_enabled(self) -> bool:
        cfg = self._reflexion_config
        return bool(cfg and cfg.get("enabled", True) and self._reflexion_buffer is not None)

    async def _reflect_after_failure(
        self,
        *,
        step: WorkflowStep,
        task: str,
        result: StepResult,
        critique: CritiqueResult,
        execution: WorkflowExecution,
    ) -> None:
        """After a below-threshold critique, produce + store a reflection.

        Fail-open: any error in the reflection pipeline logs at DEBUG and
        returns silently. The caller's revision loop continues unchanged.
        Successful reflections append a ``reflexion`` entry to
        ``execution.supervisor_log`` for audit.
        """
        if not self._reflexion_enabled():
            return
        from agntspace.agent.reflexion import generate_reflection

        cfg = self._reflexion_config or {}
        try:
            reflection = await generate_reflection(
                llm=self._llm,
                config=cfg,
                task=task,
                output=result.content,
                critique=critique.justification,
                score=critique.score,
                model_router=getattr(self, "_model_router", None),
            )
        except Exception:
            log.debug("reflexion: reflect_after_failure raised", exc_info=True)
            return
        if reflection is None:
            return

        buf = self._reflexion_buffer
        if buf is not None:
            buf.append(result.agent_key, step.id, reflection)

        execution.supervisor_log.append({
            "action": "reflexion",
            "step": step.id,
            "agent": result.agent_key,
            "score_before": critique.score,
            "reflection": reflection.text,
            "timestamp": datetime.now(UTC).isoformat(),
        })

    def _reflexion_block_for(self, step: WorkflowStep, agent_key: str) -> str:
        """Return the reflections block to prepend to the next revision task,
        or empty string when disabled / no reflections."""
        if not self._reflexion_enabled():
            return ""
        from agntspace.agent.reflexion import format_reflections_block

        buf = self._reflexion_buffer
        if buf is None:
            return ""
        refs = buf.get(agent_key, step.id)
        return format_reflections_block(refs)

    async def _run_critique(
        self,
        *,
        step: WorkflowStep,
        primary_result: StepResult,
        original_task: str,
        context: str,
        execution: WorkflowExecution,
    ) -> CritiqueResult | None:
        """Dispatch the critique agent against the primary output.

        Returns None when critique can't run (no spec, error) — caller
        treats that as "fall open, accept primary". Logs the critique
        dispatch into `execution.supervisor_log`.
        """
        spec = step.critique
        if spec is None:
            return None

        if primary_result.content.startswith(("[ERROR]", "[TIMEOUT]")):
            # Primary itself failed (either raw error or per-step timeout);
            # no point dispatching a critic against an error string. Caller
            # will see `critique_passed=None` and skip revision — the
            # primary error surfaces unchanged so the supervisor can
            # loop-with-feedback or abort on it.
            return None

        task = self._build_critique_task(
            step=step,
            primary_agent=primary_result.agent_key,
            primary_output=primary_result.content,
            original_task=original_task,
            rubric_override=spec.rubric or [],
        )

        t0 = time.monotonic()
        response = None
        last_exc: Exception | None = None
        # G4: one retry before falling open — a transient dispatch failure
        # used to silently disable the quality gate for that step.
        for attempt in (1, 2):
            try:
                response = await self._orchestrator.dispatch(
                    agent_name=spec.agent,
                    task=task,
                    context=context,
                )
                break
            except Exception as exc:
                last_exc = exc
                log.exception(
                    "Critique dispatch failed (attempt %d/2): %s", attempt, exc,
                )
        if response is None:
            execution.supervisor_log.append({
                "action": "critique_failed",
                "step": step.id,
                "critic": spec.agent,
                "error": str(last_exc),
                "attempts": 2,
                "timestamp": datetime.now(UTC).isoformat(),
            })
            # G4: the fall-open used to be invisible outside the in-memory
            # supervisor_log — emit a real activity event so a dead quality
            # gate is observable, and persist the failure as a decision row.
            if self._activity is not None:
                try:
                    self._activity.log(
                        "workflow", "workflow_critique_failed",
                        f"Critique by '{spec.agent}' failed twice for step "
                        f"'{step.id}' — accepting primary output unreviewed",
                        {"step": step.id, "critic": spec.agent,
                         "error": str(last_exc)[:300]},
                        importance="medium",
                    )
                except Exception:
                    log.debug("critique-failed activity emit failed", exc_info=True)
            await self._record_critique(
                step=step, spec=spec, execution=execution,
                score=None, passed=None, error=str(last_exc),
            )
            return None

        duration_ms = int((time.monotonic() - t0) * 1000)
        critique = self._parse_critique(response.content)
        critique.critic_agent = spec.agent

        execution.supervisor_log.append({
            "action": "critique",
            "step": step.id,
            "critic": spec.agent,
            "score": critique.score,
            "justification": critique.justification[:500],
            "concerns": critique.concerns,
            "parse_ok": critique.parse_ok,
            "duration_ms": duration_ms,
            "timestamp": datetime.now(UTC).isoformat(),
        })
        await self._record_critique(
            step=step, spec=spec, execution=execution,
            score=critique.score, passed=critique.score >= self._resolve_threshold(spec),
            parse_ok=critique.parse_ok, duration_ms=duration_ms,
        )
        return critique

    async def _record_critique(
        self,
        *,
        step: WorkflowStep,
        spec: CritiqueSpec,
        execution: WorkflowExecution,
        score: float | None,
        passed: bool | None,
        parse_ok: bool = True,
        duration_ms: int = 0,
        error: str = "",
    ) -> None:
        """Persist one critique run as a `critique` decision row (G2).

        Zero critique rows existed in 83 days of decision history — the
        quality gate left no queryable trace. Never raises; unwired → no-op.
        """
        if self._decisions is None:
            return
        # The one that decided: the step's own, or the skill's default. Reading
        # ``spec.threshold`` here formatted None as a number whenever a step
        # used the default, and the row was lost in the except below.
        threshold = self._resolve_threshold(spec)
        try:
            await self._decisions.record(
                actor=spec.agent,
                action_type="critique",
                action_target=f"{execution.workflow_id}:{step.id}",
                contract_action="delegate_task",
                contract_result="failed" if error else "allowed",
                triggered_by="workflow_supervisor",
                rationale=(
                    f"Critique of step '{step.id}' "
                    + (f"failed: {error[:120]}" if error
                       else f"scored {score:.2f} (threshold {threshold:.2f}, "
                            f"{'pass' if passed else 'revise'})")
                ),
                result_status="failed" if error else ("pass" if passed else "revise"),
                duration_ms=duration_ms,
                error_type="critique_dispatch_failed" if error else "",
                details={
                    "workflow": execution.workflow_id,
                    "step": step.id,
                    "critic": spec.agent,
                    "score": score,
                    "threshold": threshold,
                    "parse_ok": parse_ok,
                    "error": error[:300] if error else "",
                },
            )
        except Exception:
            log.debug("critique decision record failed", exc_info=True)

    async def _dispatch_step_with_critique(
        self,
        *,
        step: WorkflowStep,
        task: str,
        context: str,
        first_attempt: int,
        execution: WorkflowExecution,
        workflow_id: str = "",
    ) -> list[StepResult]:
        """Run a step dispatch plus the optional critique/revision loop.

        Contract:
            - No CritiqueSpec → single dispatch, return ``[primary_result]``.
            - With CritiqueSpec → dispatch primary, run critic; if score
              below threshold AND revisions remain, re-dispatch primary
              with critique feedback. Cap at ``max_revisions`` rounds.
            - Primary error output (``[ERROR] ...``) → skip critique and
              return the error result so the caller / supervisor can
              decide whether to loop or abort.

        Every StepResult in the returned list carries the critique fields
        (score, feedback, agent, passed) for the critique that evaluated
        it — so the audit trail shows both the work and its review. The
        last entry is the accepted output; earlier entries are rejected
        drafts preserved for inspection.

        Returned list is never empty. Critique-driven revisions do NOT
        count against the supervisor's manual 3-attempt cap — they are a
        separately bounded, workflow-declared loop.
        """
        results: list[StepResult] = []
        spec = step.critique

        # Fast path: no critique spec, single dispatch.
        if spec is None:
            result = await self._dispatch_step(step, task, context, first_attempt, workflow_id=workflow_id)
            results.append(result)
            return results

        threshold = self._resolve_threshold(spec)
        max_revisions = self._resolve_max_revisions(spec)

        current_task = task
        attempt = first_attempt

        # revision_round = 0 is the primary; 1..max_revisions are re-runs
        # following a below-threshold critique. The loop always exits with
        # at least one result in the list.
        for revision_round in range(max_revisions + 1):
            result = await self._dispatch_step(step, current_task, context, attempt, workflow_id=workflow_id)

            # Errors from the primary dispatch bypass critique — a critic
            # scoring an error message is nonsense. Return the error and
            # let the supervisor handle it via its normal error path.
            if result.content.startswith("[ERROR]"):
                results.append(result)
                return results

            critique = await self._run_critique(
                step=step,
                primary_result=result,
                original_task=task,
                context=context,
                execution=execution,
            )

            if critique is None:
                # Critique dispatch failed — fall OPEN (accept primary).
                # critique_passed stays None so the downstream trail
                # distinguishes "critique unavailable" from "critique ran".
                results.append(result)
                return results

            # Attach critique metadata to the primary's StepResult.
            result.critique_score = critique.score
            result.critique_feedback = critique.justification
            result.critique_agent = critique.critic_agent
            result.critique_passed = critique.score >= threshold
            results.append(result)

            if result.critique_passed:
                return results

            # Below threshold — revision planning. Stop if out of budget.
            if revision_round >= max_revisions:
                log.info(
                    "Step %s exhausted critique revisions (%d) with score %.2f below threshold %.2f",
                    step.id, max_revisions, critique.score, threshold,
                )
                return results

            # Reflexion: produce a self-correction BEFORE building the next
            # revision task. The reflection goes into a bounded buffer
            # keyed by (agent_key, step_id) and is injected into the task
            # below alongside the critique feedback. Fail-open: any
            # failure in the reflection pipeline is a silent no-op.
            await self._reflect_after_failure(
                step=step,
                task=current_task,
                result=result,
                critique=critique,
                execution=execution,
            )

            # Prepare the next revision pass. Primary sees the critique
            # feedback prepended to the original task so it knows what to
            # improve, PLUS any accumulated reflections for this step.
            # Iteration count bumps so StepResults distinguish drafts in
            # the UI + decision log.
            attempt += 1
            reflections_block = self._reflexion_block_for(step, result.agent_key)
            reflections_suffix = f"\n\n{reflections_block}" if reflections_block else ""
            draft = own_draft_block(result.content, self._handoff_limits(step, workflow_id))
            draft_suffix = f"\n\n{draft}" if draft else ""
            current_task = (
                f"REVISION REQUESTED — a reviewer scored your previous output "
                f"{critique.score:.2f}, below the threshold of {threshold:.2f}.\n\n"
                f"{self._format_revision_feedback(critique)}"
                f"{reflections_suffix}{draft_suffix}\n\n"
                f"Original task: {task}\n\n"
                f"Produce an improved version addressing the concerns above."
            )

        return results

    def _step_timeout(self, step: WorkflowStep, workflow_id: str = "") -> float:
        """Seconds this step may take, chosen from the model it will run on.

        Fail-open to the cloud number: an orchestrator that cannot answer
        leaves the behaviour exactly as it was before this existed.
        """
        return step_timeout_for(self._step_model(step, workflow_id))

    def _step_model(self, step: WorkflowStep, workflow_id: str = "") -> str | None:
        """The model this step will run on, by the orchestrator's own resolver.
        None when it cannot say; callers then take the cloud numbers."""
        resolve = getattr(self._orchestrator, "resolve_model_for_agent", None)
        if not callable(resolve):
            return None
        try:
            return resolve(
                step.agent_key, workflow=workflow_id or None,
                model_override=step.model,
            )
        except Exception:
            log.debug("model unresolvable for %s", step.agent_key, exc_info=True)
            return None

    async def _dispatch_step(
        self,
        step: WorkflowStep,
        task: str,
        context: str,
        attempt: int,
        workflow_id: str = "",
    ) -> StepResult:
        """Dispatch a single step through the orchestrator with a timeout.

        Wraps the underlying ``orchestrator.dispatch`` in
        ``asyncio.wait_for(STEP_TIMEOUT_SECONDS)`` so a stuck agent (hung
        LLM call, slow multi-URL scrape, unresponsive sub-loop) surfaces
        as a ``[TIMEOUT]`` step result rather than blocking the whole
        workflow. The supervisor's decision loop handles ``[TIMEOUT]``
        the same way it handles ``[ERROR]`` — loop-with-feedback or
        abort — so no new surface area for the LLM side.
        """
        import asyncio as _asyncio

        t0 = time.monotonic()
        # Size the budget from the model this step will ACTUALLY run on — the
        # orchestrator's own resolver, not a guess from step.model (which is
        # only the override and is usually None). A local step needs minutes,
        # a cloud step needs seconds, and the old single number meant a local
        # workflow step was cut off mid-answer and reported as [TIMEOUT].
        step_timeout = self._step_timeout(step, workflow_id)
        try:
            result = await _asyncio.wait_for(
                self._orchestrator.dispatch(
                    agent_name=step.agent_key,
                    task=task,
                    context=context,
                    workflow=workflow_id,
                    model_override=step.model,
                ),
                timeout=step_timeout,
            )
            duration_ms = int((time.monotonic() - t0) * 1000)
            return StepResult(
                step_id=step.id,
                agent_key=step.agent_key,
                content=result.content,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                duration_ms=duration_ms,
                iteration=attempt,
            )
        except TimeoutError:
            duration_ms = int((time.monotonic() - t0) * 1000)
            log.warning(
                "Step %s timed out after %.0fs (agent=%s)",
                step.id, step_timeout, step.agent_key,
            )
            return StepResult(
                step_id=step.id,
                agent_key=step.agent_key,
                content=(
                    f"[TIMEOUT] Step '{step.id}' exceeded "
                    f"{int(step_timeout)}s while agent "
                    f"'{step.agent_key}' was executing. No artifact produced."
                ),
                duration_ms=duration_ms,
                iteration=attempt,
            )
        except Exception as exc:
            duration_ms = int((time.monotonic() - t0) * 1000)
            log.exception("Step %s dispatch failed", step.id)
            return StepResult(
                step_id=step.id,
                agent_key=step.agent_key,
                content=f"[ERROR] Step failed: {exc}",
                duration_ms=duration_ms,
                iteration=attempt,
            )

    # ─── Stored runs (WFL1-02) ────────────────────────────────────────
    #
    # A stored run (workflow_runs/engine.py) carries a workflow out one step
    # per work-queue job, with the order fixed by the definition. It needs
    # three things from the supervisor: who it is, one bounded question, and
    # one step with its critique and revisions. ``execute`` stays for the
    # chat's team job until WFL1-03 makes that a run too.

    def persona(self, workflow: WorkflowDef) -> dict[str, Any]:
        """The supervisor's name, role, character, expertise and team, as the
        prompts present it. ``installed`` is False when the workflow names a
        supervisor that is not an installed agent (the generic coordinator
        stands in)."""
        sup_agent = self._orchestrator.agents.get(workflow.supervisor) if workflow.supervisor else None
        if sup_agent:
            team = "\n".join(
                f"- **{self._orchestrator.agents[k].name}** ({k})" if k in self._orchestrator.agents
                else f"- {k} (not loaded)"
                for k in sup_agent.team
            ) or "No team defined."
            return {
                "installed": True, "name": sup_agent.name, "role": sup_agent.role,
                "personality": sup_agent.personality, "expertise": sup_agent.capabilities, "team": team,
            }
        return {
            "installed": False, "name": "Workflow Supervisor", "role": "workflow coordinator",
            "personality": "Efficient and adaptive. Makes routing decisions based on results.",
            "expertise": "", "team": "Team members defined per workflow step.",
        }

    def report_missing_supervisor(self, workflow: WorkflowDef) -> None:
        """B4: a workflow naming a supervisor that is not installed used to run
        under the generic persona with no trace — a user-authored workflow with
        a typo produced a plausible-looking run. Say so, once per run."""
        log.warning(
            "workflow %s names supervisor %r, which is not an installed agent; using the generic coordinator",
            workflow.id, workflow.supervisor,
        )
        if self._activity is not None:
            try:
                self._activity.log(
                    category="agent", action="workflow_supervisor_missing",
                    summary=f"Workflow {workflow.id} names supervisor {workflow.supervisor!r}, which is not installed — ran with the generic coordinator",
                    details={"workflow": workflow.id, "supervisor": workflow.supervisor}, importance="medium",
                )
            except Exception:  # noqa: BLE001
                log.debug("workflow_supervisor_missing event failed", exc_info=True)

    async def ask(self, system: str, question: str, *, timeout: float, max_tokens: int = 300) -> str | None:
        """One bounded question to the supervisor's model.

        None when it does not answer in time or fails: the caller has an order
        to fall back on and records that it did (no silent default).
        """
        import asyncio as _asyncio

        try:
            response = await _asyncio.wait_for(
                self._llm.complete(
                    messages=[Message(role="user", content=question)],
                    system=system, max_tokens=max_tokens, temperature=0.1,
                ),
                timeout=timeout,
            )
        except TimeoutError:
            log.warning("supervisor question timed out after %.0fs", timeout)
            return None
        except Exception:
            log.warning("supervisor question failed", exc_info=True)
            return None
        return str(getattr(response, "content", "") or "")

    def step_model(self, step: WorkflowStep, workflow_id: str = "") -> str | None:
        """The model a step will run on, by the orchestrator's resolver."""
        return self._step_model(step, workflow_id)

    async def run_step(
        self,
        workflow: WorkflowDef,
        step: WorkflowStep,
        *,
        context: str,
        earlier: list[StepResult],
        note: str = "",
        own_draft: str = "",
        attempt: int = 1,
    ) -> tuple[list[StepResult], list[dict[str, Any]]]:
        """Carry out one step of a stored run, with its critique and revisions.

        ``earlier`` holds the results the step is handed (already chosen by
        the run: only the current turn, only what the step ``needs``).
        ``note`` is the reason it is done again (a way back or a retry), and
        ``own_draft`` its last result. Returns the results — the last is the
        accepted one — and the critique entries the review loop logged.
        """
        self._reset_reflexion()
        execution = WorkflowExecution(
            workflow_id=workflow.id, started_at=datetime.now(UTC).isoformat(), step_results=list(earlier),
        )
        task = self._step_task(workflow, step, context, execution)
        if note:
            draft = own_draft_block(own_draft, self._handoff_limits(step, workflow.id)) if own_draft else ""
            task = (
                f"REVISION REQUESTED — previous output was insufficient.\n\n"
                f"Feedback: {note}\n\n"
                + (f"{draft}\n\n" if draft else "")
                + f"Original task: {task}\n\n"
                f"Please address the feedback and produce an improved result."
            )
        results = await self._dispatch_step_with_critique(
            step=step, task=task, context=context, first_attempt=attempt,
            execution=execution, workflow_id=workflow.id,
        )
        return results, list(execution.supervisor_log)

    async def _decide(
        self,
        workflow: WorkflowDef,
        execution: WorkflowExecution,
    ) -> SupervisorDecision:
        """Ask the supervisor LLM what to do next."""
        # Build step descriptions
        steps_desc = []
        for s in workflow.steps:
            agent = self._orchestrator.agents.get(s.agent_key)
            agent_name = agent.name if agent else s.agent_key
            status = "available"
            # Check execution history
            attempts = sum(1 for r in execution.step_results if r.step_id == s.id)
            if attempts > 0:
                last = next(r for r in reversed(execution.step_results) if r.step_id == s.id)
                _failed = "[ERROR]" in last.content or "[TIMEOUT]" in last.content
                status = f"failed ({attempts}x)" if _failed else f"completed ({attempts}x)"
            # Check if skipped
            for log_entry in execution.supervisor_log:
                if log_entry["action"] == "skip" and s.id in log_entry["steps"]:
                    status = "skipped"
            steps_desc.append(
                f"- **{s.id}**: {s.label} (agent: {agent_name}) — {s.description}\n"
                f"  Status: {status}"
            )

        # Build execution history
        history_parts = []
        if not execution.step_results:
            history_parts.append("No steps executed yet. This is the beginning of the workflow.")
        else:
            for r in execution.step_results:
                step = next((s for s in workflow.steps if s.id == r.step_id), None)
                label = step.label if step else r.step_id
                # Truncate content for supervisor context
                content_preview = r.content[:500] if len(r.content) > 500 else r.content
                history_parts.append(
                    f"### Step: {label} ({r.step_id}) — attempt {r.iteration}\n"
                    f"Agent: {r.agent_key} | Duration: {r.duration_ms}ms | "
                    f"Tokens: {r.input_tokens}→{r.output_tokens}\n"
                    f"Result:\n{content_preview}"
                )

        refused = [
            f"- {entry.get('action')} {item['step']}: {item['why']}."
            for entry in execution.supervisor_log for item in entry.get("not_carried_out") or []
        ]
        if refused:
            ids = ", ".join(s.id for s in workflow.steps)
            history_parts.append(
                "### Decisions that were NOT carried out\n" + "\n".join(refused)
                + f"\nDo not repeat them. The step ids are: {ids}."
            )

        persona = self.persona(workflow)
        if not persona["installed"] and workflow.supervisor and not execution.supervisor_log:
            self.report_missing_supervisor(workflow)

        prompt = _SUPERVISOR_PROMPT.format(
            supervisor_name=persona["name"],
            supervisor_role=persona["role"],
            supervisor_personality=persona["personality"],
            supervisor_expertise=persona["expertise"],
            workflow_name=workflow.name,
            workflow_description=workflow.description,
            team_description=persona["team"],
            steps_description="\n".join(steps_desc),
            execution_history="\n\n".join(history_parts),
        )

        # Wrap the supervisor LLM call in a timeout. Without this, a stuck
        # provider call (GPT-5 reasoning-tier hangs, network drop mid-stream,
        # etc) freezes the whole workflow silently — no dispatch, no
        # timeout, no activity event. On hit, return a synthesized abort
        # decision so the caller ends the run cleanly with a reason.
        import asyncio as _asyncio

        async def _ask() -> str | None:
            try:
                response = await _asyncio.wait_for(
                    self._llm.complete(
                        messages=[Message(role="user", content="Decide the next action for this workflow.")],
                        system=prompt,
                        max_tokens=300,
                        temperature=0.1,
                    ),
                    timeout=DECIDE_TIMEOUT_SECONDS,
                )
            except TimeoutError:
                log.warning(
                    "Supervisor _decide() timed out after %.0fs for workflow %s",
                    DECIDE_TIMEOUT_SECONDS, workflow.id,
                )
                return None
            return response.content

        timeout_abort = SupervisorDecision(
            action="abort",
            steps=[],
            feedback="",
            reason=(
                f"Supervisor decision LLM call exceeded "
                f"{int(DECIDE_TIMEOUT_SECONDS)}s. Aborting workflow to "
                f"avoid a silent hang — inspect LLM provider health."
            ),
        )

        content = await _ask()
        if content is None:
            return timeout_abort
        decision = self._parse_decision(content)
        if decision.action != "unparseable":
            return decision

        # G4: an unparseable decision used to be treated as a dispatch of
        # its first token — a fabricated step id. Retry the decision ONCE
        # (transient formatting slips are common), then abort with the raw
        # output in the reason instead of dispatching garbage.
        log.warning(
            "Supervisor decision unparseable for workflow %s — retrying once: %.120s",
            workflow.id, decision.reason,
        )
        content = await _ask()
        if content is None:
            return timeout_abort
        decision = self._parse_decision(content)
        if decision.action != "unparseable":
            return decision
        return SupervisorDecision(
            action="abort",
            steps=[],
            feedback="",
            reason=(
                "Supervisor decision was unparseable twice in a row — "
                f"aborting instead of fabricating a dispatch. Raw: {decision.reason[:200]}"
            ),
        )

    @staticmethod
    def _parse_decision(text: str) -> SupervisorDecision:
        """Parse the supervisor's decision from LLM output."""
        import re

        # Extract the decision block
        decision_match = re.search(r"```decision\s*\n(.+?)\n```", text, re.DOTALL)
        decision_line = decision_match.group(1).strip() if decision_match else text.strip()

        # Also try without code block — supervisor might just write the action
        if not decision_match:
            # Look for action keywords at start of any line
            for line in text.split("\n"):
                line = line.strip()
                if line.startswith(("dispatch ", "parallel ", "loop ", "skip ", "done ", "abort ")):
                    decision_line = line
                    break

        # Extract reason
        reason = ""
        reason_match = re.search(r"reason:\s*(.+)", text, re.IGNORECASE)
        if reason_match:
            reason = reason_match.group(1).strip()

        # Parse action
        parts = decision_line.split(maxsplit=1)
        action = parts[0].lower() if parts else "done"
        args = parts[1] if len(parts) > 1 else ""

        if action == "done":
            return SupervisorDecision(action="done", reason=reason or args.strip('" '))

        if action == "abort":
            return SupervisorDecision(action="abort", reason=reason or args.strip('" '))

        if action in ("dispatch", "parallel", "loop", "skip"):
            steps, note = _split_step_args(args)
            return SupervisorDecision(
                action=action, steps=steps, feedback=note,
                reason=reason or (note if action == "skip" else ""),
            )

        # G4 (2026-07-20): the fallback used to treat any unrecognized output
        # as `dispatch <first-token>` — fabricating a step id from garbage.
        # Surface it as unparseable instead; _decide retries once, then
        # aborts with the raw line preserved in the reason.
        return SupervisorDecision(
            action="unparseable", steps=[], reason=reason or decision_line[:200],
        )
