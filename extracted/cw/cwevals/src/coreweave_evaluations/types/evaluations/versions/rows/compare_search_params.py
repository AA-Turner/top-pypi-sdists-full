# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

from ....._types import SequenceNotStr

__all__ = ["CompareSearchParams"]


class CompareSearchParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    compare_to: Required[SequenceNotStr[str]]
    """EvaluationVersion IDs to compare with the reference, in result order."""

    columns: str
    """
    Comma-separated i.<name>, o.<name>, or s.<name> selectors with
    input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
    leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
    duplicate selectors after alias normalization, and lists combining selectors
    with _ or none are rejected.
    """

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    delta_change: Literal["improved", "regressed", "unchanged"]
    """Selects a change classification before pagination.

    Requires delta_score and delta_higher_is_better. Rows or scores missing from
    either version do not pass.
    """

    delta_compare_to: str
    """Version from compare_to to compare with the reference.

    Required for deltas with multiple compared versions.
    """

    delta_higher_is_better: bool
    """Whether higher scores are better.

    Set to false when lower scores are better. Requires delta_score.
    """

    delta_score: str
    """Score column name for a row delta.

    Requires delta_higher_is_better and one selected compared version. The score
    must be numeric or boolean, with the same type wherever present. A score absent
    from one version is uncomparable.
    """

    field: str
    """Top-level key, required only for input or metadata grouping."""

    filter: str
    """Selects rows using column comparisons joined with AND, OR, and NOT.

    Parentheses group expressions. NOT and - bind tighter than AND and OR, and
    mixing AND and OR at one level needs parentheses. Parentheses nest at most 32
    deep. A number compares numerically with an integer input, output, or score
    column.

    For string comparisons with = or !=, use these patterns:

        *    matches zero or more characters

    - matches a literal asterisk \\ matches a literal backslash

    When rows are cases, the predicate tags:"<name>" matches a case that has that
    tag.

    A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
    literals in total.

    Example:

        variant = "model-a" AND i.split = "test"
    """

    group_by: Literal["input", "metadata", "variant"]
    """Order by the first present row's group before order_by.

    Missing and null values sort together last.
    """

    include_score_attributes: bool
    """Include each score's attributes object in the response, such as judge
    rationales.

    Omit or set to false to leave score attributes out.
    """

    limit: int
    """Maximum number of results to return in one page."""

    order_by: str
    """Column to sort by, optionally followed by desc for descending order.

    Without desc, sorting is ascending. Rows cannot be sorted by tags. Omit to use
    the operation's standard order.
    """
