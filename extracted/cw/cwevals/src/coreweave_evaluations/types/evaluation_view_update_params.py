# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Union, Iterable, Optional
from datetime import datetime
from typing_extensions import Literal, Required, Annotated, TypedDict

from .._types import SequenceNotStr
from .._utils import PropertyInfo

__all__ = [
    "EvaluationViewUpdateParams",
    "Definition",
    "DefinitionColumns",
    "DefinitionFilters",
    "DefinitionFiltersAttributeFilter",
    "DefinitionFiltersMetricFilter",
    "DefinitionGrouping",
    "DefinitionMetrics",
    "DefinitionMetricsSetting",
    "DefinitionSort",
]


class EvaluationViewUpdateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    attributes: Dict[str, object]
    """Replaces the saved view attributes as a whole object. Omit to keep them."""

    definition: Definition
    """Replaces the saved view definition as a whole object. Omit to keep it."""

    name: str
    """Replaces the saved view name. Omit to keep it."""


class DefinitionColumns(TypedDict, total=False):
    """Column visibility, order, and pinning configuration."""

    hidden: Optional[SequenceNotStr[str]]
    """Column identifiers hidden from display."""

    order: Optional[SequenceNotStr[str]]
    """Ordered list of column identifiers."""

    pinned: Optional[SequenceNotStr[str]]
    """Column identifiers pinned in place."""


class DefinitionFiltersAttributeFilter(TypedDict, total=False):
    field: Required[str]
    """Evaluation attribute key to match, such as model or harness."""

    values: Required[SequenceNotStr[str]]
    """Allowed values for this attribute.

    Matches strings, booleans, JSON numbers (exact literal match, or 64-bit float
    comparison below 2^53), and any matching scalar element inside an array. While
    attribute index reads are on, an attribute that holds an array of more than
    1,000 elements matches no value.
    """


class DefinitionFiltersMetricFilter(TypedDict, total=False):
    metric: Required[str]
    """Metric name to constrain."""

    max: float
    """Inclusive upper bound for the metric value."""

    min: float
    """Inclusive lower bound for the metric value."""


class DefinitionFilters(TypedDict, total=False):
    """Dynamic run filters applied to evaluations in this scope."""

    attribute_filters: Optional[Iterable[DefinitionFiltersAttributeFilter]]
    """Structured attribute filters combined with logical AND across fields."""

    created_after: Annotated[Union[str, datetime], PropertyInfo(format="iso8601")]
    """Keep only evaluations created after this UTC timestamp."""

    created_before: Annotated[Union[str, datetime], PropertyInfo(format="iso8601")]
    """Keep only evaluations created before this UTC timestamp."""

    created_within: str
    """
    Keep only evaluations created within this ISO 8601 day duration before the first
    page's request time, from P1D to P366D, such as P7D. The view stores the
    duration, not a timestamp.
    """

    dataset_ids: Optional[SequenceNotStr[str]]
    """Keep only evaluations whose source dataset is in this list.

    Omit or leave empty to include every dataset.
    """

    filter: str
    """
    Attribute filter with the grammar of the list-evaluations filter parameter, such
    as a.harness = "codex" AND a.tools:"web_search". It applies together with tags
    and attribute_filters. An invalid filter returns 400 when the view is saved.
    """

    metric_filters: Optional[Iterable[DefinitionFiltersMetricFilter]]
    """Numeric metric range filters retained in the saved view configuration."""

    name_contains: str
    """Case-insensitive substring matched against evaluation names."""

    own_only: bool
    """Keep only evaluations created by the calling user."""

    tags: Optional[SequenceNotStr[str]]
    """Keep only evaluations whose tags attribute contains at least one matching tag.

    Shorthand for an attribute filter on the tags key.
    """


class DefinitionGrouping(TypedDict, total=False):
    """Row and column grouping configuration."""

    column_group_by: Optional[str]
    """Optional field used to split experiment columns into groups."""

    row_group_by: Optional[SequenceNotStr[str]]
    """Ordered fields used to group experiment rows."""


class DefinitionMetricsSetting(TypedDict, total=False):
    name: Required[str]
    """Metric name configured by this entry."""

    aggregation: Literal["mean", "sum", "min", "max", "count", "stddev"]
    """Aggregation mode for this metric.

    Views do not support pass_at_k. Report pass@k as a metric instead.
    """

    higher_is_better: bool
    """Override whether higher values are better for this metric."""

    missing_scores: Literal["skip", "zero"]
    """How missing scores contribute to this metric's aggregation."""


class DefinitionMetrics(TypedDict, total=False):
    """Default and per-metric display and aggregation settings."""

    default_aggregation: Literal["mean", "sum", "min", "max", "count", "stddev"]
    """Default aggregation mode for metrics without an explicit setting.

    Views do not support pass_at_k. Report pass@k as a metric instead.
    """

    settings: Optional[Iterable[DefinitionMetricsSetting]]
    """Per-metric aggregation, direction, and missing-score settings."""


class DefinitionSort(TypedDict, total=False):
    column: Required[str]
    """Column identifier to sort by."""

    direction: Required[Literal["asc", "desc"]]
    """Sort direction."""


class Definition(TypedDict, total=False):
    """Replaces the saved view definition as a whole object. Omit to keep it."""

    columns: DefinitionColumns
    """Column visibility, order, and pinning configuration."""

    filters: DefinitionFilters
    """Dynamic run filters applied to evaluations in this scope."""

    grouping: DefinitionGrouping
    """Row and column grouping configuration."""

    metrics: DefinitionMetrics
    """Default and per-metric display and aggregation settings."""

    sort: Optional[Iterable[DefinitionSort]]
    """Ordered sort criteria for the experiments table."""
