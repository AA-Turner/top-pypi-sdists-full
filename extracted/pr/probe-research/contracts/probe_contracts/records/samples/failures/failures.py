"""The Failures reads' answers (`GET /v1/runs/{id}/samples/failures`, `GET /v1/samples/{id}/verdict` and the RL
dashboard's `captured/failures*`), as ~/plans/rl-failures/API.md spells them."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from ..episodes.episodes import VerdictSource
from ..evidence import GradeStatus
from ..result import FailureKind

Trend = Literal["still_failing", "newly_failing", "fixed"]
SiblingPick = Literal["same_step", "earlier_step", "later_step"]


class GradeCount(BaseModel):
    """A reason's rollouts that ended alike: `graded`, their reward is the grader's score; `ungraded`, the grader never
    scored them and a 0 reward is a placeholder; `unknown`, nothing says."""

    grade_status: GradeStatus
    #: Why the rollout stopped (`provider_error`, `max_output_tokens`), as the episode list's `reason`.
    stop_reason: str | None
    count: int


class ReasonCount(BaseModel):
    #: The trainer's own label (kind `sent`), else Probe's from how the rollout ended.
    reason: str
    kind: FailureKind
    count: int
    #: `count` by grade status and stop reason, count desc; the tail folds into stop reason `Other` per grade status,
    #: so it always adds up to `count` (empty from an older server).
    by_grade: list[GradeCount] = Field(default_factory=list)


class TopReason(BaseModel):
    reason: str
    kind: FailureKind
    count: int
    #: The task's failures.
    failed: int


class TaskStepResult(BaseModel):
    step: int
    passed: int
    total: int


class TaskFailures(BaseModel):
    task_id: str
    task_name: str
    #: Every recorded step of the task in the population, ascending.
    steps: list[TaskStepResult]
    trend: Trend | None
    #: Passed / judged over the task's last two recorded steps; None when none of them was judged (no guess).
    recent_pass_rate: float | None
    top_reason: TopReason | None


class RolloutFailure(BaseModel):
    sample_id: str
    reason: str
    kind: FailureKind


class RunFailures(BaseModel):
    failed: int
    total: int
    steps: int
    reasons: list[ReasonCount]
    #: Some failed rollout carries the run's own reason (else the tab says the run sends none).
    has_sent_reasons: bool


class StepFailures(BaseModel):
    step: int
    failed: int
    total: int
    #: This step's, as the run's top 8 + other, count desc, no zero counts.
    reasons: list[ReasonCount]
    run: RunFailures
    tasks: list[TaskFailures]
    rollouts: list[RolloutFailure]


class FailureReasonOut(BaseModel):
    text: str
    kind: FailureKind


class ModelSaid(BaseModel):
    """The model's last message."""

    text: str
    command: str | None = None
    submitted: bool = False


class Check(BaseModel):
    expected: str
    got: str


class TestCounts(BaseModel):
    passed: int
    expected: int


class ContextUse(BaseModel):
    used: int
    limit: int


class ErrorOut(BaseModel):
    type: str
    message: str


class RolloutSibling(BaseModel):
    """The passing rollout to compare with."""

    sample_id: str
    step: int
    task_id: str
    pick: SiblingPick
    response_tokens: int | None
    my_response_tokens: int | None
    #: Passes of the task at the picked step.
    pass_count: int


class RolloutVerdict(BaseModel):
    sample_id: str
    step: int | None
    task_id: str | None
    task_name: str | None
    result: Literal["passed", "failed", "error"] | None
    #: Which decided it, as `EpisodeRollout.verdict_source` (`none`: no check and no pass mark, so no pass/fail).
    verdict_source: VerdictSource = VerdictSource.NONE
    #: The pass mark its score is judged against (the edited mark, else the task's, else the run's); None: none stated.
    pass_mark: float | None = None
    grade_status: GradeStatus | None = None
    stop_reason: str | None = None
    reason: FailureReasonOut | None
    reward: float | None
    #: Sub-scores as numbers only (plan D14).
    reward_parts: dict[str, float] = Field(default_factory=dict)
    turns: int | None
    response_tokens: int | None
    model_said: ModelSaid | None
    #: Up to 4, from `assert X == Y` lines in the checker's output.
    checks: list[Check] = Field(default_factory=list)
    tests: TestCounts | None
    context: ContextUse | None
    error: ErrorOut | None
    #: The checker's last lines when no checks were found.
    log_tail: list[str] | None
    sibling: RolloutSibling | None
