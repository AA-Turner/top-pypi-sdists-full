"""The step breakdown and one page of task headers, independent of episode list pages."""

from pydantic import BaseModel, Field, SerializerFunctionWrapHandler, model_serializer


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
