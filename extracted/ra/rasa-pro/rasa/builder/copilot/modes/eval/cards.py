"""The cards of eval mode, which Studio shows in the chat."""

from __future__ import annotations

from typing import ClassVar, Optional

from pydantic import BaseModel, ConfigDict, Field

from rasa.builder.copilot.mcp_server.models import EvaluateAgentResponse
from rasa.builder.copilot.modes.eval.models import EVAL_JOB_STARTED_EVENT
from rasa.builder.copilot.pydantic_ai.custom_events import CustomEventOutput
from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan

EVAL_OFFER_TEXT = (
    "Your agent is built. Should I run evaluations and fix whatever fails?"
)
EVAL_STARTED_TEXT = (
    "Got it. Running test conversations and fixing the agent in case anything fails."
)
EVAL_RERUN_OFFER_TEXT = "Should I re-run evaluations and fix whatever fails?"
EVAL_RERUN_SELECTED_OFFER_TEXT = (
    "Should I re-run the selected {scenarios} and fix whatever fails?"
)
TEST_AGENT_OFFER_TEXT = (
    "Want to speak with your agent now to test the experience from the end "
    "user perspective?"
)
# Share of scenarios whose runs all passed, from which Copilot stops offering
# to re-run evaluations and only offers to test the agent.
EVAL_PASS_THRESHOLD = 0.8


class OfferedSkill(BaseModel):
    """A skill of the built agent that the generated scenarios are to cover."""

    model_config = ConfigDict(frozen=True)

    id: str
    name: str


class EvalOffer(CustomEventOutput):
    """The offer to run evaluations and fix what fails.

    Studio shows it with the button "Yes, run evaluations". ``commit_sha`` is
    the commit the offer is about, and ``skills`` are the agent's skills. A
    ``rerun`` offer follows an evaluation below the pass threshold, to run
    evaluations again once Studio has trained the fixes; Studio shows it with
    "Yes, re-run evaluations" and "Test the agent". After a run of selected
    scenarios, ``scenario_paths`` holds them and Studio sends them back with
    the click, so the re-run runs the same ones.
    """

    event_name: ClassVar[str] = "eval_offer"

    commit_sha: str
    skills: list[OfferedSkill]
    rerun: bool = False
    scenario_paths: Optional[list[str]] = None

    @classmethod
    def for_build(cls, commit_sha: str, plan: AgentBuildPlan) -> EvalOffer:
        """Return the offer for the agent that *plan* was built into."""
        return cls(
            commit_sha=commit_sha,
            skills=[
                OfferedSkill(id=skill.id, name=skill.name or skill.id)
                for skill in plan.skills
            ],
        )

    @classmethod
    def for_rerun(
        cls,
        commit_sha: str,
        skills: list[OfferedSkill],
        scenario_paths: Optional[list[str]] = None,
    ) -> EvalOffer:
        """Return the offer to run the same scenarios again, after an evaluation."""
        return cls(
            commit_sha=commit_sha,
            skills=skills,
            rerun=True,
            scenario_paths=scenario_paths,
        )

    def text(self) -> str:
        """Return the question the offer asks."""
        if not self.rerun:
            return EVAL_OFFER_TEXT
        if self.scenario_paths is None:
            return EVAL_RERUN_OFFER_TEXT
        count = len(self.scenario_paths)
        scenarios = "scenario" if count == 1 else f"{count} scenarios"
        return EVAL_RERUN_SELECTED_OFFER_TEXT.format(scenarios=scenarios)


class ScenarioOutcome(BaseModel):
    """How the runs of one scenario went."""

    model_config = ConfigDict(frozen=True)

    name: str
    runs_passed: int
    runs_total: int

    @property
    def passed(self) -> bool:
        """Return whether every run of the scenario passed."""
        return self.runs_passed == self.runs_total


class EvalDone(CustomEventOutput):
    """The "evaluated" row: the batch's outcome, and what the evaluator changed.

    ``commit_sha`` is the commit that holds the scenarios and fixes, so Studio
    trains it; it is absent when the evaluation changed no file. ``run_id`` is
    the batch's ``experiment_timestamp``, which names its run in Studio's
    Evaluations pages. ``scenarios`` is empty and ``run_id`` absent when no
    batch completed, and ``summary`` then says why.
    """

    event_name: ClassVar[str] = "eval_done"

    commit_sha: Optional[str] = None
    deployment_id: Optional[str] = None
    run_id: Optional[str] = None
    scenarios: list[ScenarioOutcome] = Field(default_factory=list)
    summary: str

    @classmethod
    def from_batch(
        cls,
        summary: str,
        batch: Optional[EvaluateAgentResponse],
        commit_sha: Optional[str],
    ) -> EvalDone:
        """Return the row for *batch*, read from the evaluation tools' result."""
        return cls(
            commit_sha=commit_sha,
            deployment_id=batch.deployment_id if batch else None,
            run_id=batch.experiment_timestamp if batch else None,
            scenarios=[
                ScenarioOutcome(
                    name=result.scenario_name,
                    runs_passed=result.runs_passed,
                    runs_total=result.runs_total,
                )
                for result in ((batch.scenario_results if batch else None) or [])
            ],
            summary=summary,
        )

    @property
    def meets_threshold(self) -> bool:
        """Return whether a batch ran and enough scenarios passed every run.

        A scenario counts as passed only when all its runs passed, and the
        share of passed scenarios must reach :data:`EVAL_PASS_THRESHOLD`.
        """
        if not self.scenarios:
            return False
        return self._passed_count() / len(self.scenarios) >= EVAL_PASS_THRESHOLD

    def text(self) -> str:
        """Return the passed scenarios, then the evaluator's report."""
        if not self.scenarios:
            return self.summary
        return (
            f"{self._passed_count()} of {len(self.scenarios)} scenarios passed."
            f"\n\n{self.summary}"
        )

    def _passed_count(self) -> int:
        return sum(scenario.passed for scenario in self.scenarios)


class TestAgentOffer(CustomEventOutput):
    """The offer, after an evaluation that met the threshold, to test the agent.

    Studio shows it with "Yes, test the agent", which opens Agent Preview. The
    builder has nothing to do for the click.
    """

    event_name: ClassVar[str] = "test_agent_offer"
    # Its name starts with "Test", so pytest would try to collect it.
    __test__: ClassVar[bool] = False

    def text(self) -> str:
        """Return the question the offer asks."""
        return TEST_AGENT_OFFER_TEXT


class EvalJobStarted(CustomEventOutput):
    """The row of an evaluation that the chat model started for a typed request.

    It carries the same ``eval_job_started`` event as the click's answer, so
    Studio follows the job and shows its progress and "Evaluation completed"
    cards the same way. ``note`` says which earlier evaluation a run of the
    failed scenarios took them from, since the turn ends before the model can.
    """

    event_name: ClassVar[str] = EVAL_JOB_STARTED_EVENT

    job_id: str
    kind: str
    branch: str
    note: Optional[str] = None

    def text(self) -> str:
        """Return what the job does."""
        if self.note is None:
            return EVAL_STARTED_TEXT
        return f"{EVAL_STARTED_TEXT} {self.note}"
