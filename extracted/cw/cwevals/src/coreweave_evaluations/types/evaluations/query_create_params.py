# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Union, Iterable, Optional
from typing_extensions import Literal, Required, TypeAlias, TypedDict

__all__ = [
    "QueryCreateParams",
    "Definition",
    "DefinitionMetric",
    "DefinitionMetricPer",
    "DefinitionMetricPerVariantEvaluationColumn",
    "DefinitionMetricPerExampleKeyEvaluationColumn",
    "DefinitionMetricPerDatasetFieldEvaluationColumn",
    "DefinitionMetricPerScoreEvaluationColumn",
    "DefinitionMetricPerDepthEvaluationColumn",
    "DefinitionMetricPerParentTrajectoryIDEvaluationColumn",
    "DefinitionMetricPerTagsEvaluationColumn",
    "DefinitionMetricPerTrajectoryVariantEvaluationColumn",
    "DefinitionGroupBy",
    "DefinitionGroupByVariantEvaluationColumn",
    "DefinitionGroupByExampleKeyEvaluationColumn",
    "DefinitionGroupByDatasetFieldEvaluationColumn",
    "DefinitionGroupByScoreEvaluationColumn",
    "DefinitionGroupByDepthEvaluationColumn",
    "DefinitionGroupByParentTrajectoryIDEvaluationColumn",
    "DefinitionGroupByTagsEvaluationColumn",
    "DefinitionGroupByTrajectoryVariantEvaluationColumn",
]


class QueryCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    definition: Required[Definition]

    name: Required[str]


class DefinitionMetricPerVariantEvaluationColumn(TypedDict, total=False):
    kind: Required[Literal["variant"]]


class DefinitionMetricPerExampleKeyEvaluationColumn(TypedDict, total=False):
    """Case queries only. Uses the case's example key."""

    kind: Required[Literal["example_key"]]


class DefinitionMetricPerDatasetFieldEvaluationColumn(TypedDict, total=False):
    kind: Required[Literal["dataset_field"]]

    name: Required[str]
    """Name of the input or output field to use as a column."""

    source: Required[Literal["input", "output"]]
    """Whether the field belongs to the case's input or output."""


class DefinitionMetricPerScoreEvaluationColumn(TypedDict, total=False):
    kind: Required[Literal["score"]]

    name: Required[str]
    """Name of the scorer whose score supplies this column."""


class DefinitionMetricPerDepthEvaluationColumn(TypedDict, total=False):
    """Trajectory queries only.

    Groups by depth, an integer that is 0 for a top-level trajectory.
    """

    kind: Required[Literal["depth"]]


class DefinitionMetricPerParentTrajectoryIDEvaluationColumn(TypedDict, total=False):
    """Trajectory queries only.

    Groups by the parent trajectory's ID. Top-level trajectories form the null group.
    """

    kind: Required[Literal["parent_trajectory_id"]]


class DefinitionMetricPerTagsEvaluationColumn(TypedDict, total=False):
    """Case queries only. Groups by tag name."""

    kind: Required[Literal["tags"]]


class DefinitionMetricPerTrajectoryVariantEvaluationColumn(TypedDict, total=False):
    """Trajectory queries only.

    Groups by the trajectory attempt variant, independently of its root case.
    """

    kind: Required[Literal["trajectory_variant"]]


DefinitionMetricPer: TypeAlias = Union[
    DefinitionMetricPerVariantEvaluationColumn,
    DefinitionMetricPerExampleKeyEvaluationColumn,
    DefinitionMetricPerDatasetFieldEvaluationColumn,
    DefinitionMetricPerScoreEvaluationColumn,
    DefinitionMetricPerDepthEvaluationColumn,
    DefinitionMetricPerParentTrajectoryIDEvaluationColumn,
    DefinitionMetricPerTagsEvaluationColumn,
    DefinitionMetricPerTrajectoryVariantEvaluationColumn,
]


class DefinitionMetric(TypedDict, total=False):
    aggregation: Required[
        Literal[
            "mean",
            "sum",
            "min",
            "max",
            "count",
            "stddev",
            "pass_at_k",
            "equality_rate",
            "mean_absolute_error",
            "cohen_kappa",
        ]
    ]
    """
    Calculation to apply to the latest visible score for each case, or for each
    trajectory in a trajectory query.

    - **mean**: Average of integer or number scores, or the fraction of true boolean
      scores.
    - **sum**: Sum of integer or number scores, or the number of true boolean
      scores.
    - **min / max**: Smallest or largest integer, number, boolean, or string score.
      Strings compare lexicographically.
    - **count**: Number of non-null integer, number, boolean, or string scores. Zero
      and false are counted.
    - **stddev**: Sample standard deviation of integer or number scores, or of
      boolean scores with true as 1 and false as 0. Returns null when fewer than two
      targets are included.
    - **pass_at_k**: Estimated probability that at least one of k attempts at a task
      succeeds. Requires boolean scores, k, and per. It counts true scores as
      successes, so it rejects a scorer version whose higher_is_better is false,
      where true is the bad outcome.
    - **equality_rate**: Fraction of paired targets whose candidate and reference
      scores are equal. Boolean, integer, or string scores of one type.
    - **mean_absolute_error**: Mean of the absolute difference between the candidate
      and reference scores over paired targets. Integer or number scores, which may
      mix.
    - **cohen_kappa**: Cohen's kappa between the candidate and reference scores over
      paired targets, which corrects agreement for chance. Boolean, integer, or
      string scores of one type, with at most 64 distinct values on each side of a
      group. Null when chance agreement is 1.

    For pass_at_k, per identifies each task. A task with n attempts and c true
    scores contributes 1 - C(n-c, k) / C(n, k), and the result averages the tasks.
    The result is null when a task has fewer than k attempts.

    equality_rate, mean_absolute_error, and cohen_kappa compare scorer_version_id,
    the candidate, with reference_scorer_version_id. A target is paired when both
    have a non-null latest visible score.
    """

    name: Required[str]
    """Unique name for this metric within the query. Result cells use this name."""

    scorer_version_id: Required[str]
    """Version of the scorer whose values this metric aggregates.

    It must be registered on the evaluation.
    """

    k: int
    """Number of attempts per task for pass_at_k.

    Required for pass_at_k and rejected for other aggregations.
    """

    missing: Literal["skip", "zero"]
    """How to handle a target with no non-null latest visible score.

    A target is a case, or a trajectory in a trajectory query.

    - **skip**: Exclude the target. A mean or stddev uses only scored targets, and
      pass_at_k does not count it as an attempt. This also applies when missing is
      omitted.
    - **zero**: Include the target as 0, or false for boolean scores. A mean or
      stddev includes every target in the group, and pass_at_k counts it as a failed
      attempt.

    Only mean, sum, stddev, and pass_at_k support zero. min, max, and count accept
    only skip.
    """

    per: DefinitionMetricPer
    """
    Column that identifies the task for each case, or for each trajectory in a
    trajectory query, such as an input task field or, in a case query, example_key.

    - Required for pass_at_k and rejected for other aggregations.
    - Must not also appear in group_by, and must not be depth, parent_trajectory_id,
      tags, or trajectory_variant.
    - Targets with no value in this column form one task.
    - A page returns 400 if the number of groups multiplied by their tasks exceeds
      the result row limit.
    """

    reference_scorer_version_id: str
    """
    Version of the scorer whose values a paired aggregation compares with
    scorer_version_id, such as human labels. Required for equality_rate,
    mean_absolute_error, and cohen_kappa, and rejected for other aggregations.
    """

    weight: Literal["case", "example_key"]
    """Omit or use case to give each case equal weight.

    example_key gives each task equal weight by averaging the means for its example
    keys. Each case without an example key counts as its own task. Only means on
    cases support example_key weighting. missing must be skip or omitted. The query
    cannot also have min, max, stddev, or a paired metric. Results are recomputed on
    every read.
    """


class DefinitionGroupByVariantEvaluationColumn(TypedDict, total=False):
    kind: Required[Literal["variant"]]


class DefinitionGroupByExampleKeyEvaluationColumn(TypedDict, total=False):
    """Case queries only. Uses the case's example key."""

    kind: Required[Literal["example_key"]]


class DefinitionGroupByDatasetFieldEvaluationColumn(TypedDict, total=False):
    kind: Required[Literal["dataset_field"]]

    name: Required[str]
    """Name of the input or output field to use as a column."""

    source: Required[Literal["input", "output"]]
    """Whether the field belongs to the case's input or output."""


class DefinitionGroupByScoreEvaluationColumn(TypedDict, total=False):
    kind: Required[Literal["score"]]

    name: Required[str]
    """Name of the scorer whose score supplies this column."""


class DefinitionGroupByDepthEvaluationColumn(TypedDict, total=False):
    """Trajectory queries only.

    Groups by depth, an integer that is 0 for a top-level trajectory.
    """

    kind: Required[Literal["depth"]]


class DefinitionGroupByParentTrajectoryIDEvaluationColumn(TypedDict, total=False):
    """Trajectory queries only.

    Groups by the parent trajectory's ID. Top-level trajectories form the null group.
    """

    kind: Required[Literal["parent_trajectory_id"]]


class DefinitionGroupByTagsEvaluationColumn(TypedDict, total=False):
    """Case queries only. Groups by tag name."""

    kind: Required[Literal["tags"]]


class DefinitionGroupByTrajectoryVariantEvaluationColumn(TypedDict, total=False):
    """Trajectory queries only.

    Groups by the trajectory attempt variant, independently of its root case.
    """

    kind: Required[Literal["trajectory_variant"]]


DefinitionGroupBy: TypeAlias = Union[
    DefinitionGroupByVariantEvaluationColumn,
    DefinitionGroupByExampleKeyEvaluationColumn,
    DefinitionGroupByDatasetFieldEvaluationColumn,
    DefinitionGroupByScoreEvaluationColumn,
    DefinitionGroupByDepthEvaluationColumn,
    DefinitionGroupByParentTrajectoryIDEvaluationColumn,
    DefinitionGroupByTagsEvaluationColumn,
    DefinitionGroupByTrajectoryVariantEvaluationColumn,
]


class Definition(TypedDict, total=False):
    metrics: Required[Iterable[DefinitionMetric]]
    """Calculations to run for each group.

    Metric names must be unique, and scorer versions must be registered on the
    evaluation.
    """

    filter: str
    """Keeps only targets that match column comparisons joined with AND, OR, and NOT.

    Parentheses group expressions and are required to mix AND and OR at one level.
    Parentheses nest at most 32 deep. A filter can contain at most 100 predicates.
    For cases, use variant, example_key, or a dataset field such as i.model for an
    input or o.label for an output. For trajectories, use depth,
    parent_trajectory_id, or trajectory_variant. Compare parent_trajectory_id with
    null or a whole trajectory ID in either letter case. Any other string, including
    a wildcard pattern, returns 400. In other string comparisons with = or !=, such
    as on variant, example_key, a string dataset field, or trajectory_variant, \\**
    matches zero or more characters. Scores and tags are not supported. Omit to
    aggregate every target.
    """

    group_by: Optional[Iterable[DefinitionGroupBy]]
    """Columns whose distinct value combinations form result groups.

    Choose variant, dataset fields, or score columns. Result group values follow
    this column order. Omit, send null, or use an empty list to calculate metrics
    across all targets. A trajectory query reads dataset fields from each
    trajectory's root case and scores from the trajectory, and can also group by the
    trajectory's depth, parent_trajectory_id, and trajectory_variant. A case query
    can also group by example_key or tags. Cases with no example key form the null
    example-key group. Each tag name forms a group, a case with several tags counts
    in each of them, and cases with no tags form the null group.
    """

    target_kind: Literal["case", "trajectory"]
    """Targets whose scores the query aggregates.

    Omit or use case to aggregate the dataset's cases. trajectory aggregates scores
    on the dataset's trajectories and groups each trajectory by its root case's
    variant and fields. It does not have to match the evaluation's
    primary_target_kind.
    """

    v: int
    """The stored version follows the features used.

    Version 7 uses trajectory filters or grouping by trajectory_variant. Version 6
    uses stddev. Version 5 uses example-key weighting. Version 4 uses a case filter
    without weighting. Version 3 otherwise uses example_key in group_by or as the
    per column for pass_at_k. Other definitions stay at version 2.
    """
