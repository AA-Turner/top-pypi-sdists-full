"""`GET /v1/runs/{id}/episode-dataset-scores`: one part's scores at each step, per dataset and over all of them."""

from pydantic import BaseModel, Field

from .tasks import EpisodeResume, EpisodeTaskPart


class DatasetPoint(BaseModel):
    """One step's (for eval: one validation's) episodes of a dataset. A pass rate is `passed / (passed + failed)`."""

    step: int
    tasks: int
    passed: int = 0
    failed: int = 0
    #: Episodes' mean rewards, summed and counted, each within 0 to 1 when the answer's `can_average`.
    reward_sum: float = 0.0
    reward_count: int = 0
    #: The newest point only: it holds fewer tasks than the one before it (still running, or cut short).
    is_partial: bool = False


class ScoreChange(BaseModel):
    """The last full point against the first one."""

    #: The later score minus the earlier one, 0 to 1.
    by: float
    #: Luck alone would give a change this big less than 1 time in 20, over the tasks at both points.
    is_real: bool = False
    #: Pass rate only: the tasks that did better and worse than at the first point.
    won: int | None = None
    lost: int | None = None


class DatasetScores(BaseModel):
    #: None: the tasks with no dataset name.
    name: str | None = None
    tasks: int
    #: Oldest first.
    points: list[DatasetPoint] = Field(default_factory=list)
    pass_change: ScoreChange | None = None
    average_change: ScoreChange | None = None


class EpisodeDatasetScores(BaseModel):
    part: EpisodeTaskPart
    #: Every task of the part; one that ran in two datasets counts once in each.
    total: DatasetScores
    #: Biggest first, at most 200 and 20,000 points over them; empty when no task has a dataset name.
    datasets: list[DatasetScores] = Field(default_factory=list)
    #: How many were left out.
    more_datasets: int = 0
    #: Every score is within 0 to 1, or the run states its maximum (then each is divided by it).
    can_average: bool = False
    resumes: list[EpisodeResume] = Field(default_factory=list)
    #: False when some steps are not counted (an archived step cut short or past the archive's bound).
    is_complete: bool = True
    evidence_snapshot: str
