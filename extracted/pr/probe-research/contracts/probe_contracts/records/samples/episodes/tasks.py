"""The step breakdown and one page of task headers, independent of episode list pages; one part's tasks run-wide."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, SerializerFunctionWrapHandler, model_serializer

from ....compat import StrEnum
from ...field_facts import FieldFacts, ValueType
from ..result import BreakCode


class EpisodeStepSummary(BaseModel):
    states: dict[str, int] = Field(default_factory=dict)
    outcomes: dict[str, int] = Field(default_factory=dict)
    mean_reward: float | None = None


class EpisodeStepCount(BaseModel):
    """Another step where a search's terms match a task name or key. `count` is that step's matching episodes; None
    when the filter (a state) is not in the run-wide read, so only presence is known."""

    step: int
    count: int | None = None


class MatchedWords(BaseModel):
    """A row's search hit through its task name's stored search words: those words, as written, for "matches:
    employees". Omitted when a search matched no stored word, so the row reads as before."""

    matched_words: Annotated[list[str], FieldFacts("Matched by", ValueType.TEXT, is_public=True, is_list=True)] = Field(
        default_factory=list)

    @model_serializer(mode="wrap")
    def _omit_no_words(self, handler: SerializerFunctionWrapHandler):
        body = handler(self)
        if not self.matched_words:
            body.pop("matched_words", None)
        return body


class EpisodeTaskHeader(MatchedWords):
    key: str
    name: str
    count: int = 0
    passed: int = 0
    failed: int = 0
    unknown: int = 0
    states: dict[str, int] = Field(default_factory=dict)
    outcomes: dict[str, int] = Field(default_factory=dict)


class EpisodeTaskPage(BaseModel):
    step: int | None
    steps: list[int]
    latest_step: int | None
    evidence_snapshot: str
    is_truncated: bool
    summary: EpisodeStepSummary
    tasks: list[EpisodeTaskHeader]
    selected_task: EpisodeTaskHeader | None = None
    total_tasks: int
    mixed_tasks: int
    matching_tasks: int
    matching_episodes: int
    has_sft: bool
    next_cursor: str | None
    #: Set only when a search matches nothing at this step: the other steps where it matches a task name or key.
    other_steps: list[EpisodeStepCount] | None = None
    #: Each scored step of this page's tasks and `selected_task`, as `episode-task-coverage` answers for them (a task
    #: left out scored at none), so opening the tab skips that read. None when no built coverage was at hand: ask it.
    scored_steps: dict[str, list[int]] | None = None


class EpisodeTaskPart(StrEnum):
    """Which pass a run-wide task read counts: training rollouts or eval (validation) episodes."""

    TRAIN = "train"
    EVAL = "eval"


class EpisodeTaskSort(StrEnum):
    """A run-wide task list's order. `worst` (default): train by learning signal, lowest first, then most
    episodes; eval failed first (last validation failed, then most failed validations, then lowest pass rate).
    `signal_steps`: train by how many steps had a learning signal, fewest first; ties run `worst` descending both ways.
    `newly_passing`: improved tasks, then first passes, each by its gain, biggest first; then the rest as
    their part opens (train `signal_steps` descending, eval `worst`), an order that descending leaves alone."""

    WORST = "worst"
    NAME = "name"
    EPISODES = "episodes"
    RATE = "rate"
    SCORED_STEPS = "scored_steps"
    SIGNAL_STEPS = "signal_steps"
    NEWLY_PASSING = "newly_passing"


class EpisodeTrendAxis(StrEnum):
    """What a trend point's `at` counts: the trainer's 0-based data pass, or the lineage step."""

    EPOCH = "epoch"
    STEP = "step"


class EpisodeOutcome(StrEnum):
    """Whether an episode passed. The last two neither passed nor failed: one has a score, the other has none."""

    PASSED = "passed"
    FAILED = "failed"
    NO_VERDICT = "no_verdict"
    NO_SCORE = "no_score"


#: The one name of each, on every page. Of an episode, a task or a filter that holds either of the last two: "No pass/fail".
EPISODE_OUTCOME_WORDS = {
    EpisodeOutcome.PASSED: "Passed",
    EpisodeOutcome.FAILED: "Failed",
    EpisodeOutcome.NO_VERDICT: "No pass/fail",
    EpisodeOutcome.NO_SCORE: "No score",
}


class EpisodeOutcomeCounts(BaseModel):
    """Episodes by outcome, as a step's task headers count them (`EpisodeOutcome`)."""

    episodes: int = 0
    passed: int = 0
    failed: int = 0
    no_verdict: int = 0
    no_score: int = 0


class EpisodeTaskLast(EpisodeOutcomeCounts):
    """A task's newest step in the part: its episodes, every writing counted."""

    step: int
    #: The newest data pass among the step's episodes; None when the trainer did not say.
    data_epoch: int | None = None


class EpisodeTrendPoint(BaseModel):
    """One mini-graph point: an epoch's or a step's episodes of the task (`at` per the list's `trend_axis`)."""

    at: int
    episodes: int
    passed: int
    failed: int


class EpisodeTaskChange(BaseModel):
    """A task's newest trend point against the one before it (a total is passed + failed). None unless both
    have a verdict."""

    #: The first time any try passed: a fact, not a claim that the model got better.
    is_first_pass: bool = False
    #: Luck alone would give a rise this big less than 1 time in 20 (one-sided Fisher).
    is_improved: bool = False
    from_passed: int
    from_total: int
    to_passed: int
    to_total: int


class EpisodeResume(BaseModel):
    """The run was stopped and started again: `step` is the new attempt's first."""

    step: int
    #: `step`'s place on the 1-based epoch axis: its epoch - 0.5 + the share of that epoch's steps already done. A resume
    #: at the first step of epoch 2 is 1.5. A step is in the one epoch most of its tries are in (a tie: the earlier).
    #: None without data passes.
    epoch_position: float | None = None
    #: Tasks first seen from here on; None unless the stored tries prove it.
    new_tasks: int | None = None


class EpisodeTaskTotal(EpisodeOutcomeCounts):
    """One task over the whole run, one part: what its row shows. A task that ran in two datasets is two rows."""

    key: str
    name: str
    #: The same in every run: the hash of `key` alone. A sample's `task_id` also hashes its scenario.
    stable_id: UUID
    #: The dataset its tries named; omitted when none did.
    dataset_name: str | None = None
    #: The group of tasks it belongs to (`Task.family`), when the task named one.
    family: str | None = None
    #: Episodes' mean rewards, summed and counted (a mean is `reward_sum / reward_count`, never a mean of means).
    reward_sum: float = 0.0
    reward_count: int = 0
    #: Steps where an episode passed or failed / steps the task ran at.
    scored_steps: int = 0
    total_steps: int = 0
    #: Train only: steps where its episodes disagreed (some passed and some failed, or rewards differed), the steps
    #: GRPO learns from; out of `total_steps`. None on eval.
    signal_steps: int | None = None
    #: Eval only: validation steps where an episode failed and none passed.
    failed_steps: int | None = None
    last: EpisodeTaskLast | None = None
    #: The newest points, oldest first, at most 32.
    trend: list[EpisodeTrendPoint] = Field(default_factory=list)
    #: Episodes that broke, by `BreakCode`; None: not counted yet, never "none broke".
    breaks: dict[str, int] | None = None
    #: Of the episodes in `breaks`, how many `failed` counts too: wrong answers are `failed - failed_breaks`. None
    #: whenever `breaks` is.
    failed_breaks: int | None = None
    change: EpisodeTaskChange | None = None

    @model_serializer(mode="wrap")
    def _omit_no_dataset(self, handler: SerializerFunctionWrapHandler):
        body = handler(self)
        if self.dataset_name is None:
            body.pop("dataset_name", None)
        return body


class EpisodeLatestOutcomes(BaseModel):
    """A part's tasks by how their episodes went at its newest step or epoch; a task absent there is not counted."""

    #: The step or 0-based data pass.
    at: int
    passed: int = 0
    #: Some of its episodes passed and some failed.
    learnt: int = 0
    failed: int = 0
    #: No episode passed or failed.
    ungraded: int = 0


class EpisodePartFacts(BaseModel):
    """What the whole part says, whatever the list's order, filters and page."""

    latest_step: EpisodeLatestOutcomes | None = None
    #: None when the list's `trend_axis` is not `epoch`.
    latest_epoch: EpisodeLatestOutcomes | None = None
    #: Some task named a `family`.
    has_families: bool = False
    #: Some task has a dataset name.
    has_datasets: bool = False
    #: Some task key is the SDK's hash of its prompt, so editing the prompt starts a new task.
    has_prompt_keys: bool = False
    #: Why its episodes broke, most common first; None: not counted yet.
    break_codes: list[BreakCode] | None = None
    #: Where the run was resumed, oldest first.
    resumes: list[EpisodeResume] = Field(default_factory=list)


class EpisodeTaskTotals(BaseModel):
    """`GET /v1/runs/{id}/episode-task-totals`: one part's tasks over the whole run, sorted and paged on the server."""

    part: EpisodeTaskPart
    sort: EpisodeTaskSort = EpisodeTaskSort.WORST
    #: `epoch` when the run's episodes carry a data pass, else `step` (eval's points are validation steps).
    trend_axis: EpisodeTrendAxis = EpisodeTrendAxis.STEP
    tasks: list[EpisodeTaskTotal] = Field(default_factory=list)
    #: The part's tasks, and those the filters keep.
    total_tasks: int = 0
    matching_tasks: int = 0
    #: How many of the matching tasks come before this page.
    offset: int = 0
    #: How many come before the asked `task_key`; None when it is not among them, or none was asked.
    task_position: int | None = None
    #: With `facts`: the part's facts, and this page's tasks whose name another task of either part has too. None when
    #: not asked, or when captured and archived steps are joined.
    facts: EpisodePartFacts | None = None
    shared_name_keys: list[str] | None = None
    #: False when some steps are not counted (an archived step cut short or past the archive's bound).
    is_complete: bool = True
    next_cursor: str | None = None
    evidence_snapshot: str
