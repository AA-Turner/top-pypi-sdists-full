# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ..._utils import PropertyInfo
from ..._models import BaseModel

__all__ = [
    "QueryListResponse",
    "EvaluationQuery",
    "EvaluationQueryDefinition",
    "EvaluationQueryDefinitionMetric",
    "EvaluationQueryDefinitionMetricPer",
    "EvaluationQueryDefinitionMetricPerVariantEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerExampleKeyEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerDatasetFieldEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerScoreEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerDepthEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerParentTrajectoryIDEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerTagsEvaluationColumn",
    "EvaluationQueryDefinitionMetricPerTrajectoryVariantEvaluationColumn",
    "EvaluationQueryDefinitionGroupBy",
    "EvaluationQueryDefinitionGroupByVariantEvaluationColumn",
    "EvaluationQueryDefinitionGroupByExampleKeyEvaluationColumn",
    "EvaluationQueryDefinitionGroupByDatasetFieldEvaluationColumn",
    "EvaluationQueryDefinitionGroupByScoreEvaluationColumn",
    "EvaluationQueryDefinitionGroupByDepthEvaluationColumn",
    "EvaluationQueryDefinitionGroupByParentTrajectoryIDEvaluationColumn",
    "EvaluationQueryDefinitionGroupByTagsEvaluationColumn",
    "EvaluationQueryDefinitionGroupByTrajectoryVariantEvaluationColumn",
]


class EvaluationQueryDefinitionMetricPerVariantEvaluationColumn(BaseModel):
    kind: Literal["variant"]


class EvaluationQueryDefinitionMetricPerExampleKeyEvaluationColumn(BaseModel):
    """Case queries only. Uses the case's example key."""

    kind: Literal["example_key"]


class EvaluationQueryDefinitionMetricPerDatasetFieldEvaluationColumn(BaseModel):
    kind: Literal["dataset_field"]

    name: str
    """Name of the input or output field to use as a column."""

    source: Literal["input", "output"]
    """Whether the field belongs to the case's input or output."""


class EvaluationQueryDefinitionMetricPerScoreEvaluationColumn(BaseModel):
    kind: Literal["score"]

    name: str
    """Name of the scorer whose score supplies this column."""


class EvaluationQueryDefinitionMetricPerDepthEvaluationColumn(BaseModel):
    """Trajectory queries only.

    Groups by depth, an integer that is 0 for a top-level trajectory.
    """

    kind: Literal["depth"]


class EvaluationQueryDefinitionMetricPerParentTrajectoryIDEvaluationColumn(BaseModel):
    """Trajectory queries only.

    Groups by the parent trajectory's ID. Top-level trajectories form the null group.
    """

    kind: Literal["parent_trajectory_id"]


class EvaluationQueryDefinitionMetricPerTagsEvaluationColumn(BaseModel):
    """Case queries only. Groups by tag name."""

    kind: Literal["tags"]


class EvaluationQueryDefinitionMetricPerTrajectoryVariantEvaluationColumn(BaseModel):
    """Trajectory queries only.

    Groups by the trajectory attempt variant, independently of its root case.
    """

    kind: Literal["trajectory_variant"]


EvaluationQueryDefinitionMetricPer: TypeAlias = Annotated[
    Union[
        EvaluationQueryDefinitionMetricPerVariantEvaluationColumn,
        EvaluationQueryDefinitionMetricPerExampleKeyEvaluationColumn,
        EvaluationQueryDefinitionMetricPerDatasetFieldEvaluationColumn,
        EvaluationQueryDefinitionMetricPerScoreEvaluationColumn,
        EvaluationQueryDefinitionMetricPerDepthEvaluationColumn,
        EvaluationQueryDefinitionMetricPerParentTrajectoryIDEvaluationColumn,
        EvaluationQueryDefinitionMetricPerTagsEvaluationColumn,
        EvaluationQueryDefinitionMetricPerTrajectoryVariantEvaluationColumn,
    ],
    PropertyInfo(discriminator="kind"),
]


class EvaluationQueryDefinitionMetric(BaseModel):
    aggregation: Literal[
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

    name: str
    """Unique name for this metric within the query. Result cells use this name."""

    scorer_version_id: str
    """Version of the scorer whose values this metric aggregates.

    It must be registered on the evaluation.
    """

    k: Optional[int] = None
    """Number of attempts per task for pass_at_k.

    Required for pass_at_k and rejected for other aggregations.
    """

    missing: Optional[Literal["skip", "zero"]] = None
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

    per: Optional[EvaluationQueryDefinitionMetricPer] = None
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

    reference_scorer_version_id: Optional[str] = None
    """
    Version of the scorer whose values a paired aggregation compares with
    scorer_version_id, such as human labels. Required for equality_rate,
    mean_absolute_error, and cohen_kappa, and rejected for other aggregations.
    """

    weight: Optional[Literal["case", "example_key"]] = None
    """Omit or use case to give each case equal weight.

    example_key gives each task equal weight by averaging the means for its example
    keys. Each case without an example key counts as its own task. Only means on
    cases support example_key weighting. missing must be skip or omitted. The query
    cannot also have min, max, stddev, or a paired metric. Results are recomputed on
    every read.
    """


class EvaluationQueryDefinitionGroupByVariantEvaluationColumn(BaseModel):
    kind: Literal["variant"]


class EvaluationQueryDefinitionGroupByExampleKeyEvaluationColumn(BaseModel):
    """Case queries only. Uses the case's example key."""

    kind: Literal["example_key"]


class EvaluationQueryDefinitionGroupByDatasetFieldEvaluationColumn(BaseModel):
    kind: Literal["dataset_field"]

    name: str
    """Name of the input or output field to use as a column."""

    source: Literal["input", "output"]
    """Whether the field belongs to the case's input or output."""


class EvaluationQueryDefinitionGroupByScoreEvaluationColumn(BaseModel):
    kind: Literal["score"]

    name: str
    """Name of the scorer whose score supplies this column."""


class EvaluationQueryDefinitionGroupByDepthEvaluationColumn(BaseModel):
    """Trajectory queries only.

    Groups by depth, an integer that is 0 for a top-level trajectory.
    """

    kind: Literal["depth"]


class EvaluationQueryDefinitionGroupByParentTrajectoryIDEvaluationColumn(BaseModel):
    """Trajectory queries only.

    Groups by the parent trajectory's ID. Top-level trajectories form the null group.
    """

    kind: Literal["parent_trajectory_id"]


class EvaluationQueryDefinitionGroupByTagsEvaluationColumn(BaseModel):
    """Case queries only. Groups by tag name."""

    kind: Literal["tags"]


class EvaluationQueryDefinitionGroupByTrajectoryVariantEvaluationColumn(BaseModel):
    """Trajectory queries only.

    Groups by the trajectory attempt variant, independently of its root case.
    """

    kind: Literal["trajectory_variant"]


EvaluationQueryDefinitionGroupBy: TypeAlias = Annotated[
    Union[
        EvaluationQueryDefinitionGroupByVariantEvaluationColumn,
        EvaluationQueryDefinitionGroupByExampleKeyEvaluationColumn,
        EvaluationQueryDefinitionGroupByDatasetFieldEvaluationColumn,
        EvaluationQueryDefinitionGroupByScoreEvaluationColumn,
        EvaluationQueryDefinitionGroupByDepthEvaluationColumn,
        EvaluationQueryDefinitionGroupByParentTrajectoryIDEvaluationColumn,
        EvaluationQueryDefinitionGroupByTagsEvaluationColumn,
        EvaluationQueryDefinitionGroupByTrajectoryVariantEvaluationColumn,
    ],
    PropertyInfo(discriminator="kind"),
]


class EvaluationQueryDefinition(BaseModel):
    metrics: List[EvaluationQueryDefinitionMetric]

    v: int
    """Stored definition version.

    For new definitions: Version 7 uses trajectory filters or grouping by
    trajectory_variant. Version 6 uses stddev. Version 5 uses example-key weighting.
    Version 4 uses a case filter without weighting. Version 3 otherwise uses
    example_key in group_by or as the per column for pass_at_k. Other definitions
    stay at version 2.
    """

    filter: Optional[str] = None

    group_by: Optional[List[EvaluationQueryDefinitionGroupBy]] = None

    target_kind: Optional[Literal["trajectory"]] = None
    """Absent for a query over cases."""


class EvaluationQuery(BaseModel):
    definition: EvaluationQueryDefinition

    evaluation_id: str

    evaluation_query_id: str

    name: str

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    scope_ref: str


class QueryListResponse(BaseModel):
    evaluation_queries: List[EvaluationQuery]

    next_cursor: Optional[str] = None
