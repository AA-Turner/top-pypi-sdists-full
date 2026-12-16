# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Union, Optional
from typing_extensions import TypeAlias, TypedDict

from ...._types import SequenceNotStr

__all__ = ["RowSearchParams", "Columns", "ColumnsRowColumnSelectionObject"]


class RowSearchParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    columns: Optional[Columns]
    """Input, output, and score field selections.

    Omit for all dynamic columns. An empty object selects none. Omitted categories
    select none. Fixed row fields and attributes remain present.
    """

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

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


class ColumnsRowColumnSelectionObject(TypedDict, total=False):
    input: Optional[SequenceNotStr[str]]
    """Literal input field names to return."""

    output: Optional[SequenceNotStr[str]]
    """Literal output field names to return."""

    score: Optional[SequenceNotStr[str]]
    """Score column names to return."""


Columns: TypeAlias = Union[ColumnsRowColumnSelectionObject, str]
