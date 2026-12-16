# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from datetime import datetime
from typing_extensions import Literal

from .._models import BaseModel

__all__ = [
    "EvaluationViewListResponse",
    "EvaluationView",
    "EvaluationViewDefinition",
    "EvaluationViewDefinitionColumns",
    "EvaluationViewDefinitionFilters",
    "EvaluationViewDefinitionFiltersAttributeFilter",
    "EvaluationViewDefinitionFiltersMetricFilter",
    "EvaluationViewDefinitionGrouping",
    "EvaluationViewDefinitionMetrics",
    "EvaluationViewDefinitionMetricsSetting",
    "EvaluationViewDefinitionSort",
]


class EvaluationViewDefinitionColumns(BaseModel):
    """Column visibility, order, and pinning configuration."""

    hidden: Optional[List[str]] = None
    """Column identifiers hidden from display."""

    order: Optional[List[str]] = None
    """Ordered list of column identifiers."""

    pinned: Optional[List[str]] = None
    """Column identifiers pinned in place."""


class EvaluationViewDefinitionFiltersAttributeFilter(BaseModel):
    field: str
    """Evaluation attribute key to match, such as model or harness."""

    values: List[str]
    """Allowed values for this attribute.

    Matches strings, booleans, JSON numbers (exact literal match, or 64-bit float
    comparison below 2^53), and any matching scalar element inside an array. While
    attribute index reads are on, an attribute that holds an array of more than
    1,000 elements matches no value.
    """


class EvaluationViewDefinitionFiltersMetricFilter(BaseModel):
    metric: str
    """Metric name to constrain."""

    max: Optional[float] = None
    """Inclusive upper bound for the metric value."""

    min: Optional[float] = None
    """Inclusive lower bound for the metric value."""


class EvaluationViewDefinitionFilters(BaseModel):
    """Dynamic run filters applied to evaluations in this scope."""

    attribute_filters: Optional[List[EvaluationViewDefinitionFiltersAttributeFilter]] = None
    """Structured attribute filters combined with logical AND across fields."""

    created_after: Optional[datetime] = None
    """Keep only evaluations created after this UTC timestamp."""

    created_before: Optional[datetime] = None
    """Keep only evaluations created before this UTC timestamp."""

    created_within: Optional[str] = None
    """
    Keep only evaluations created within this ISO 8601 day duration before the first
    page's request time, from P1D to P366D, such as P7D. The view stores the
    duration, not a timestamp.
    """

    dataset_ids: Optional[List[str]] = None
    """Keep only evaluations whose source dataset is in this list.

    Omit or leave empty to include every dataset.
    """

    filter: Optional[str] = None
    """
    Attribute filter with the grammar of the list-evaluations filter parameter, such
    as a.harness = "codex" AND a.tools:"web_search". It applies together with tags
    and attribute_filters. An invalid filter returns 400 when the view is saved.
    """

    metric_filters: Optional[List[EvaluationViewDefinitionFiltersMetricFilter]] = None
    """Numeric metric range filters retained in the saved view configuration."""

    name_contains: Optional[str] = None
    """Case-insensitive substring matched against evaluation names."""

    own_only: Optional[bool] = None
    """Keep only evaluations created by the calling user."""

    tags: Optional[List[str]] = None
    """Keep only evaluations whose tags attribute contains at least one matching tag.

    Shorthand for an attribute filter on the tags key.
    """


class EvaluationViewDefinitionGrouping(BaseModel):
    """Row and column grouping configuration."""

    column_group_by: Optional[str] = None
    """Optional field used to split experiment columns into groups."""

    row_group_by: Optional[List[str]] = None
    """Ordered fields used to group experiment rows."""


class EvaluationViewDefinitionMetricsSetting(BaseModel):
    name: str
    """Metric name configured by this entry."""

    aggregation: Optional[Literal["mean", "sum", "min", "max", "count", "stddev"]] = None
    """Aggregation mode for this metric.

    Views do not support pass_at_k. Report pass@k as a metric instead.
    """

    higher_is_better: Optional[bool] = None
    """Override whether higher values are better for this metric."""

    missing_scores: Optional[Literal["skip", "zero"]] = None
    """How missing scores contribute to this metric's aggregation."""


class EvaluationViewDefinitionMetrics(BaseModel):
    """Default and per-metric display and aggregation settings."""

    default_aggregation: Optional[Literal["mean", "sum", "min", "max", "count", "stddev"]] = None
    """Default aggregation mode for metrics without an explicit setting.

    Views do not support pass_at_k. Report pass@k as a metric instead.
    """

    settings: Optional[List[EvaluationViewDefinitionMetricsSetting]] = None
    """Per-metric aggregation, direction, and missing-score settings."""


class EvaluationViewDefinitionSort(BaseModel):
    column: str
    """Column identifier to sort by."""

    direction: Literal["asc", "desc"]
    """Sort direction."""


class EvaluationViewDefinition(BaseModel):
    columns: Optional[EvaluationViewDefinitionColumns] = None
    """Column visibility, order, and pinning configuration."""

    filters: Optional[EvaluationViewDefinitionFilters] = None
    """Dynamic run filters applied to evaluations in this scope."""

    grouping: Optional[EvaluationViewDefinitionGrouping] = None
    """Row and column grouping configuration."""

    metrics: Optional[EvaluationViewDefinitionMetrics] = None
    """Default and per-metric display and aggregation settings."""

    sort: Optional[List[EvaluationViewDefinitionSort]] = None
    """Ordered sort criteria for the experiments table."""


class EvaluationView(BaseModel):
    attributes: Dict[str, object]

    created_at: datetime

    definition: EvaluationViewDefinition

    evaluation_view_id: str

    name: str

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    scope_ref: str

    updated_at: datetime

    last_used_at: Optional[datetime] = None
    """Most recent time the calling user opened, created, or saved this view.

    Populated when listing by recent usage.
    """


class EvaluationViewListResponse(BaseModel):
    evaluation_views: List[EvaluationView]

    next_cursor: Optional[str] = None
