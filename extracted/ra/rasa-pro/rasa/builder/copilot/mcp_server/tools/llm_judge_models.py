import math
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Tuple, Union, get_args

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

# Built-in scale_metrics produced by the bundled metrics judge prompt. These are
# the only metrics that feed ``bot_quality``: customers can add their own scale
# metrics via the prompt + JSON schema, but those custom metrics are reported
# individually and intentionally excluded from the headline quality number so a
# customer-defined metric cannot silently move it.
DEFAULT_SCALE_METRIC_KEYS = (
    "helpfulness",
    "repair_quality",
    "coherence",
    "tone",
)

# Built-in binary_metrics produced by the bundled metrics judge prompt.
DEFAULT_BINARY_METRIC_KEYS = ("task_completion",)


CriterionVerdict = Literal["passed", "failed", "not_reached"]
CRITERION_VERDICTS = get_args(CriterionVerdict)


class CriterionResult(BaseModel):
    """Result of a single LLM-evaluated success criterion."""

    criterion: str = Field(description="The criterion that was evaluated")
    passed: bool = Field(description="Whether the criterion was met")
    verdict: CriterionVerdict = Field(
        default="failed",
        description=(
            "'passed', 'failed', or 'not_reached' when the conversation never got "
            "to the point the criterion is about. Derived from ``passed`` when "
            "omitted."
        ),
    )
    reasoning: str = Field(description="LLM reasoning for the verdict")

    @model_validator(mode="before")
    @classmethod
    def _sync_verdict_and_passed(cls, data: Any) -> Any:
        """Make ``verdict`` win over ``passed``; derive ``verdict`` when absent.

        ``not_reached`` counts as not passed, so ``passed`` stays false for it.
        """
        if not isinstance(data, dict):
            return data
        verdict = data.get("verdict")
        if verdict is None:
            return {**data, "verdict": "passed" if data.get("passed") else "failed"}
        return {**data, "passed": verdict == "passed"}


class ScaleMetricResult(BaseModel):
    """Score (1–5) and reasoning for a graded quality metric."""

    score: int = Field(description="Score on a 1–5 scale (5 = excellent)")
    reasoning: str = Field(description="One-line reasoning for the score")


class BinaryMetricResult(BaseModel):
    """Pass/fail verdict and reasoning for a binary metric."""

    passed: bool = Field(description="True for pass, false for fail")
    reasoning: str = Field(description="One-line reasoning for the verdict")


class CriteriaJudgeCall(BaseModel):
    """Results from the success-criteria judge call (Call 1)."""

    results: List[CriterionResult] = Field(
        default_factory=list,
        description="Results for each success criterion",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error from the criteria judge when it failed independently",
    )


class ConversationMetrics(BaseModel):
    """Results from the conversation-metrics judge call (Call 2).

    Splits into two metric groups so customers can add metrics by editing
    only the prompt and its JSON schema — the validator/parser handles them
    generically (it enforces shape, not membership):

    * ``scale_metrics`` — graded 1–5 quality dimensions (e.g. helpfulness).
    * ``binary_metrics`` — pass/fail verdicts (e.g. task_completion).
    """

    scale_metrics: Dict[str, ScaleMetricResult] = Field(
        default_factory=dict,
        description="1–5 scored metrics keyed by metric name",
    )
    binary_metrics: Dict[str, BinaryMetricResult] = Field(
        default_factory=dict,
        description="Pass/fail metrics keyed by metric name",
    )
    summary: Optional[str] = Field(
        default=None,
        description="Overall summary from the metrics judge",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error from the metrics judge when it failed independently",
    )


class AcknowledgementIssue(str, Enum):
    """An issue the acknowledgement judge looks for in one acknowledgement."""

    # A later message in the same bot turn contradicts it outright.
    HARD_CONTRADICTION = "hard_contradiction"
    # It announces an action as happening now, then the follow-up asks
    # permission for that same action.
    SOFT_CONTRADICTION = "soft_contradiction"
    # It states or assumes the tool's result before the tool has run.
    COMMITS_TO_TOOL_OUTCOME = "commits_to_tool_outcome"
    # A follow-up message in the same bot turn repeats it.
    REPEATED_IN_SAME_BOT_TURN = "repeated_in_same_bot_turn"
    # It is close overall to an acknowledgement from an earlier turn.
    SIMILAR_TO_EARLIER_ACKNOWLEDGEMENT = "similar_to_earlier_acknowledgement"
    # It opens with a stock phrase ("Sure", "Absolutely") or says the
    # assistant can help.
    STOCK_OPENER = "stock_opener"


# Share of the issue score each issue takes away, from 0 (harmless) to 1
# (worst). Every issue present counts: each one keeps ``1 - weight`` of what is
# left. A single issue of weight 0.25 / 0.5 / 0.75 / 1 scores 4 / 3 / 2 / 1.
ACKNOWLEDGEMENT_ISSUE_WEIGHTS: Dict[AcknowledgementIssue, float] = {
    AcknowledgementIssue.HARD_CONTRADICTION: 1.0,
    AcknowledgementIssue.SOFT_CONTRADICTION: 0.75,
    AcknowledgementIssue.COMMITS_TO_TOOL_OUTCOME: 0.5,
    AcknowledgementIssue.REPEATED_IN_SAME_BOT_TURN: 0.5,
    AcknowledgementIssue.SIMILAR_TO_EARLIER_ACKNOWLEDGEMENT: 0.5,
    AcknowledgementIssue.STOCK_OPENER: 0.25,
}


class ToolTurn(BaseModel):
    """One user turn in which the agent ran at least one announced tool.

    Built from tracker events, without an LLM. Engine bookkeeping such as
    ``set_memory`` or ``listen`` doesn't count as a tool here. The
    acknowledgement is the first agent message before the first announced
    tool; ``None`` means one ran before the agent said anything.
    """

    model_config = ConfigDict(frozen=True)

    turn_number: int = Field(
        description="User turn number, matching [Tn] in the ledger"
    )
    tools: List[str] = Field(
        description="Names of the announced tools that ran, in order"
    )
    acknowledgement: Optional[str] = Field(
        description="First agent message before the first announced tool"
    )
    follow_up: List[str] = Field(
        description="The turn's other agent messages, in order"
    )


class AcknowledgementVerdict(BaseModel):
    """Judge verdict on the acknowledgement of one turn."""

    model_config = ConfigDict(frozen=True)

    turn_number: int = Field(description="Turn number of the judged acknowledgement")
    issues: Dict[AcknowledgementIssue, Union[bool, int, None]] = Field(
        description=(
            "Whether the acknowledgement has each issue, as the judge returned "
            "it: a bool, except SIMILAR_TO_EARLIER_ACKNOWLEDGEMENT, which is the "
            "earlier turn it resembles or None"
        )
    )
    naturalness_score: int = Field(description="1–5, how natural it sounds")
    reasoning: str = Field(description="One-line judge reasoning")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def issue_score(self) -> float:
        """1–5 score from its issues, to two decimals: 5 with no issue.

        ``1 + 4 × Π(1 - weight)`` over the issues it has, with weights from
        ``ACKNOWLEDGEMENT_ISSUE_WEIGHTS``. Naturalness is not part of it.
        """
        remaining = math.prod(
            (
                1 - ACKNOWLEDGEMENT_ISSUE_WEIGHTS[issue]
                for issue, value in self.issues.items()
                if value
            ),
            start=1.0,
        )
        return round(1 + 4 * remaining, 2)


class AcknowledgementMetrics(BaseModel):
    """Acknowledgement results for one conversation.

    ``turns`` comes from the tracker events and ``verdicts`` from the
    acknowledgement judge; neither is changed after it is built. A verdict
    links to its turn through ``turn_number``.
    """

    model_config = ConfigDict(frozen=True)

    turns: List[ToolTurn] = Field(
        default_factory=list,
        description="Every user turn in which the agent called a tool",
    )
    verdicts: List[AcknowledgementVerdict] = Field(
        default_factory=list,
        description="One verdict per turn with an acknowledgement",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error from the acknowledgement judge when it failed",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def coverage(self) -> Tuple[float, int, int]:
        """Share of tool turns with an acknowledgement: ``(rate, covered, total)``.

        Counted from the tracker events, so it is reported even when the
        judge failed. ``(0.0, 0, 0)`` when no turn called a tool.
        """
        total = len(self.turns)
        covered = sum(turn.acknowledgement is not None for turn in self.turns)
        return (covered / total if total else 0.0, covered, total)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def issue_counts(self) -> Optional[Dict[AcknowledgementIssue, int]]:
        """Number of verdicts that have each issue.

        ``None`` when the judge failed, so a failed call is never reported as
        an acknowledgement with no problems.
        """
        if self.error is not None:
            return None
        return {
            issue: sum(bool(verdict.issues.get(issue)) for verdict in self.verdicts)
            for issue in AcknowledgementIssue
        }

    @computed_field  # type: ignore[prop-decorator]
    @property
    def mean_issue_score(self) -> Optional[float]:
        """Mean issue score of the verdicts, to two decimals."""
        if not self.verdicts:
            return None
        scores = [verdict.issue_score for verdict in self.verdicts]
        return round(sum(scores) / len(scores), 2)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def mean_naturalness_score(self) -> Optional[float]:
        """Mean naturalness score of the verdicts, to two decimals."""
        if not self.verdicts:
            return None
        scores = [verdict.naturalness_score for verdict in self.verdicts]
        return round(sum(scores) / len(scores), 2)


class JudgeMetrics(BaseModel):
    """Informational metrics; unlike criteria, they never decide a run's pass."""

    conversation: ConversationMetrics = Field(
        default_factory=ConversationMetrics,
        description="Conversation-metrics judge output (Call 2)",
    )
    acknowledgements: Optional[AcknowledgementMetrics] = Field(
        default=None,
        description="Acknowledgement judge output; None when it did not run",
    )


class LlmJudgeResults(BaseModel):
    """Combined results from the LLM judge (criteria + metrics)."""

    criteria: CriteriaJudgeCall = Field(
        default_factory=CriteriaJudgeCall,
        description="Success-criteria judge output (Call 1)",
    )
    metrics: JudgeMetrics = Field(
        default_factory=JudgeMetrics,
        description="Conversation and acknowledgement metrics",
    )

    def scale_metric_scores(self) -> Dict[str, int]:
        """Per-scale-metric scores keyed by metric name."""
        return {k: v.score for k, v in self.metrics.conversation.scale_metrics.items()}

    def binary_metric_verdicts(self) -> Dict[str, bool]:
        """Per-binary-metric verdicts keyed by metric name."""
        return {
            k: v.passed for k, v in self.metrics.conversation.binary_metrics.items()
        }

    @computed_field  # type: ignore[prop-decorator]
    @property
    def bot_quality(self) -> Optional[float]:
        """Mean of the built-in ``scale_metrics`` scores (1–5), to two decimals.

        This is the recommended customer-facing headline for "is my bot
        doing well?". Only the built-in metrics in ``DEFAULT_SCALE_METRIC_KEYS``
        contribute: customer-added scale metrics are reported individually but
        excluded here, so a custom metric cannot silently move the headline.
        Returns ``None`` when none of the built-in scale metrics are present.

        Binary outcome verdicts (e.g. ``task_completion``) are tracked
        separately via ``binary_metric_verdicts`` and intentionally excluded
        here, so outcome failures the bot did not cause (system blockers,
        user pause, voluntary dropoff) do not drag this number down.
        """
        scores = [
            metric.score
            for key, metric in self.metrics.conversation.scale_metrics.items()
            if key in DEFAULT_SCALE_METRIC_KEYS
        ]
        if not scores:
            return None
        return round(sum(scores) / len(scores), 2)
