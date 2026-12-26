"""The step breakdown and one page of task headers, independent of episode list pages; one part's tasks run-wide."""

from pydantic import BaseModel, Field, SerializerFunctionWrapHandler, model_serializer

from ....compat import StrEnum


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

    matched_words: list[str] = Field(default_factory=list)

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
    `signal_steps`: train by how many steps had a learning signal, fewest first; ties run `worst` descending both ways."""

    WORST = "worst"
    NAME = "name"
    EPISODES = "episodes"
    RATE = "rate"
    SCORED_STEPS = "scored_steps"
    SIGNAL_STEPS = "signal_steps"


class EpisodeTrendAxis(StrEnum):
    """What a trend point's `at` counts: the trainer's 0-based data pass, or the lineage step."""

    EPOCH = "epoch"
    STEP = "step"


class EpisodeOutcomeCounts(BaseModel):
    """Episodes by outcome, as a step's task headers count them (`selection.OUTCOMES`)."""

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


class EpisodeTaskTotal(EpisodeOutcomeCounts):
    """One task over the whole run, one part: what its row shows."""

    key: str
    name: str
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
