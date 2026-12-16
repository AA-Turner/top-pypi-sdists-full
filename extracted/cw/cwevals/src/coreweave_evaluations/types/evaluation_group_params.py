# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Union
from datetime import datetime
from typing_extensions import Literal, Required, Annotated, TypedDict

from .._types import SequenceNotStr
from .._utils import PropertyInfo

__all__ = ["EvaluationGroupParams", "Filters", "Sort"]


class EvaluationGroupParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    group_by: Required[str]
    """
    Field to group by: dataset for the source Dataset, model for the reported metric
    subject, tag for each element of the tags attribute, or a.<key> for a run
    attribute, with attributes.<key> as an alias and JSON-quoted keys such as
    a."prompt version". A list attribute puts a run in one group per distinct
    element. A run without the attribute, with null, or with a value the attribute
    index does not hold, which is an object, a string longer than 1,024 characters,
    an empty list, a list of more than 1,000 elements, or a list without a string,
    number, or boolean element, joins the No value group, whose key is null. Object
    and list elements of a list are ignored.
    """

    aggregation: Literal["mean", "sum", "min", "max", "count", "stddev"]
    """How each group combines its runs' values of a metric.

    count counts the runs that report a number for it, and stddev is the sample
    standard deviation. Under pooled weighting, count of a Score metric adds the
    scored targets of the pooled runs.
    """

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    filters: Filters
    """
    Run filters, matched as list-evaluations matches its parameters of the same
    names.
    """

    limit: int
    """Maximum number of results to return in one page."""

    metrics: SequenceNotStr[str]
    """Metric names to aggregate.

    A name is a Score metric when a run selects an integer, number, or boolean
    Scorer of that name that accepts the run's primary target kind, and a Score
    metric wins over a reported metric of the same name. Otherwise it names a
    reported metric. Omit to aggregate the first 10 of the Score metrics and then
    the metrics reported as a number, each in ascending name order, and the sort
    metric and the scorer_versions names when they are among the others.
    omitted_metrics and omitted_metric_count then list and count the rest. A sort
    column other than key must be one of these names.
    """

    scorer_versions: Dict[str, str]
    """
    Scorer version to pool, by Score metric name, which narrows the metric to the
    runs that select it and counts the others in left_out_runs. Requires pooled
    weighting. A name that is not a Score metric of the matching runs returns 400. A
    version that no matching run selects leaves each group with no value for the
    metric, or 0 with the count aggregation, and counts the group's runs that select
    a Scorer of that name in left_out_runs. When metrics is set, each name must be
    one of them.
    """

    sort: Sort
    """Orders groups by key, their key value, or by a metric's aggregated value.

    Members of each group follow the same metric. Groups and members without a value
    of the metric come after those with one. Omit to order groups by key ascending.
    """

    unscored_reason_field: str
    """
    Case output field, written o.<name>, whose value says why a target is unscored,
    such as o.exception_type. Each Score metric then breaks its unscored targets
    down by that field's value, read from the Case of a run on Cases or from the
    root Case of a Trajectory. A run whose Dataset has no such field counts them
    under null.
    """

    weighting: Literal["equal", "pooled"]
    """How a group weights its runs.

    equal counts each run once. pooled adds up the scored targets of a Score
    metric's runs, so a run with more scored targets weighs more, and returns no
    value for a reported metric, whose method is not_poolable. A pooled Score metric
    pools every run whose Scorer of that name has the same value type, whatever its
    scorer version, with integer and number as one type, so runs that each register
    their own Scorer by name pool together. When its runs select both a numeric and
    a boolean Scorer of that name and scorer_versions chooses none, its method is
    mixed_value_types. Scores belong to a target and a scorer version, so a group
    counts each such Score once, even when several of its runs select that scorer
    version on the same Dataset: count, sum, scored, total, unscored_reasons, and
    the mean read as if one run had scored those targets.
    """


class Filters(TypedDict, total=False):
    """
    Run filters, matched as list-evaluations matches its parameters of the same names.
    """

    created_after: Annotated[Union[str, datetime], PropertyInfo(format="iso8601")]
    """
    Keep evaluations created strictly after this timestamp, whose UTC year must be
    between 1000 and 9999.
    """

    created_before: Annotated[Union[str, datetime], PropertyInfo(format="iso8601")]
    """
    Keep evaluations created strictly before this timestamp, whose UTC year must be
    between 1000 and 9999. Must be later than created_after.
    """

    created_within: str
    """
    Keep evaluations created within this ISO 8601 day duration before the first
    page's request time, from P1D to P366D, such as P7D. Cannot be combined with
    created_after or created_before.
    """

    dataset_ids: SequenceNotStr[str]
    """
    Keep evaluations sourced from any of these Datasets, including live sources and
    fixed versions. An ID that names no Dataset in the scope returns 404.
    """

    filter: str
    """
    Attribute filter with the grammar of the list-evaluations filter parameter, such
    as a.harness = "codex" or a.tools:"web_search". Requires attribute index reads.
    """

    name_contains: str
    """Keep evaluations whose name contains this text, ignoring case."""

    own_only: bool
    """Keep only evaluations created by the authenticated user.

    Evaluations without recorded creator attribution do not match. Requires the
    creator metadata schema and credentials that identify a W&B user.
    """

    tags: SequenceNotStr[str]
    """
    Keep evaluations whose tags attribute equals or contains at least one of these
    tags.
    """


class Sort(TypedDict, total=False):
    """Orders groups by key, their key value, or by a metric's aggregated value.

    Members of each group follow the same metric. Groups and members without a value of the metric come after those with one. Omit to order groups by key ascending.
    """

    column: Required[str]
    """Column identifier to sort by."""

    direction: Required[Literal["asc", "desc"]]
    """Sort direction."""
