# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from typing_extensions import Literal

from .._models import BaseModel

__all__ = [
    "EvaluationGroupResponse",
    "Group",
    "GroupMember",
    "GroupMemberMetrics",
    "GroupMetrics",
    "GroupMetricsUnscoredReason",
    "GroupMetricsVersion",
]


class GroupMemberMetrics(BaseModel):
    scored: int
    """The run's targets with a non-null newest Score."""

    total: int
    """The run's targets, scored or not."""

    value: Optional[float] = None
    """
    The mean of the run's targets' newest Scores, with true as 1 and false as 0, or
    null when none is scored.
    """


class GroupMember(BaseModel):
    evaluation_id: str

    metrics: Dict[str, GroupMemberMetrics]
    """
    The run's value and target counts of each Score metric of the response that it
    has, by name. Reported metrics are not repeated here. Under pooled weighting, a
    run that scorer_versions leaves out of a metric, counted in left_out_runs, has
    no entry for it.
    """


class GroupMetricsUnscoredReason(BaseModel):
    count: int
    """Unscored targets with this value."""

    value: object
    """
    The reason field's value: a string, number, or boolean, or null for a target
    without one.
    """


class GroupMetricsVersion(BaseModel):
    run_count: int
    """Runs in the group that select this scorer version for the metric."""

    scorer_version_id: str


class GroupMetrics(BaseModel):
    max: Optional[float] = None
    """Largest run value, or null when the group has none.

    Under pooled weighting, only the pooled runs count.
    """

    method: Literal["equal", "pooled", "mixed_value_types", "not_poolable"]
    """How the value weights runs.

    equal counts each run once. pooled weights the group's distinct Scores, so a run
    with more scored targets weighs more and a Score several runs share counts once.
    mixed_value_types and not_poolable give no value. Under pooled weighting, min,
    max, and stddev of a Score metric stay equal over the pooled runs, because a
    run's Score state holds its scored count and Score sum, not the spread of its
    Scores.
    """

    min: Optional[float] = None
    """Smallest run value, or null when the group has none.

    Under pooled weighting, only the pooled runs count.
    """

    run_count: int
    """Runs in the group that have a value of the metric.

    Under pooled weighting, only the pooled runs of a Score metric count, and a
    not_poolable metric counts the runs that report a number for it.
    """

    stddev: Optional[float] = None
    """Sample standard deviation of the run values, or null for fewer than two.

    Under pooled weighting, only the pooled runs count.
    """

    value: Optional[float] = None
    """The group's aggregation of its runs' values, or null when it has none.

    A count is 0 then. A run's value of a Score metric is the mean of its targets'
    newest Scores, with true as 1 and false as 0. A pooled value is the mean or sum
    of the pooled runs' scored targets, or for count the number of those targets. It
    is null for mixed_value_types and not_poolable.
    """

    left_out_runs: Optional[int] = None
    """
    For a Score metric under pooled weighting, runs that select its Scorer with
    another scorer version than the one scorer_versions chooses, or 0 when none is
    chosen. Absent for mixed_value_types, for reported metrics, and under equal
    weighting.
    """

    max_scored: Optional[int] = None
    """For a Score metric, the largest number of scored targets in one of those runs."""

    min_scored: Optional[int] = None
    """For a Score metric, the smallest number of scored targets in one of those runs.

    It differs from max_scored when the runs are uneven.
    """

    scored: Optional[int] = None
    """
    For a Score metric, the targets with a non-null newest Score across the group's
    runs that select its Scorer. Under pooled weighting, only the pooled runs count,
    unless the method is mixed_value_types.
    """

    total: Optional[int] = None
    """
    For a Score metric, the targets of the group's runs that select its Scorer,
    scored or not: the Cases of a run on Cases and the Trajectories of a run on
    Trajectories, children included. A group with both kinds of run adds them
    together. Under pooled weighting, only the pooled runs count, unless the method
    is mixed_value_types.
    """

    unscored_reasons: Optional[List[GroupMetricsUnscoredReason]] = None
    """
    For a Score metric when the request names unscored_reason_field, the unscored
    targets counted by that field's value, most first.
    """

    versions: Optional[List[GroupMetricsVersion]] = None
    """
    Under pooled weighting, the scorer versions a Score metric's runs in the group
    select, with the runs on each, most runs first, when they select more than one.
    Without a chosen scorer version, these are the versions the value combines.
    """


class Group(BaseModel):
    dataset_ids: List[str]
    """Source Datasets of the group's runs, in ascending ID order.

    More than one means the group mixes benchmarks.
    """

    key: object
    """The group's value: a string, number, or boolean, or null for the No value group.

    model groups by subject name, and dataset groups by Dataset ID.
    """

    member_evaluation_ids: List[str]
    """The group's first 100 runs in sort order. run_count counts them all."""

    members: List[GroupMember]
    """
    The runs of member_evaluation_ids, in the same order, with each run's own values
    of the response's Score metrics.
    """

    metrics: Dict[str, GroupMetrics]
    """Aggregated Score and reported metrics by name.

    A run's value of a Score metric is the mean of its targets' newest Scores, with
    true as 1 and false as 0. Its value of a reported metric is its number value
    without a subject, or else its value for its first subject in name order, or,
    when grouping by model, its value for the group's subject.
    """

    run_count: int
    """Runs in the group."""


class EvaluationGroupResponse(BaseModel):
    group_count: int
    """Groups across every page."""

    groups: List[Group]

    membership_count: int
    """Sum of every group's run_count.

    It exceeds run_count when runs join several groups.
    """

    omitted_metric_count: int
    """How many metric names a request without metrics leaves out.

    It exceeds the length of omitted_metrics when more than 1,000 are left out. 0
    when the request names metrics.
    """

    omitted_metrics: List[str]
    """
    The first 1,000 metric names that a request without metrics leaves out, in
    ascending order. Empty when the request names metrics.
    """

    published_commit_id: int
    """Publication cutoff of the metric values.

    Later pages of one read keep the first page's.
    """

    run_count: int
    """Runs that match the filters."""

    next_cursor: Optional[str] = None
