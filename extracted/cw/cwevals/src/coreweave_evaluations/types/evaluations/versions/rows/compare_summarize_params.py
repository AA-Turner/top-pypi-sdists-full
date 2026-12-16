# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable, Optional
from typing_extensions import Required, TypedDict

__all__ = ["CompareSummarizeParams", "Score"]


class CompareSummarizeParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    compare_to: Required[str]
    """EvaluationVersion ID to compare with the reference version."""

    scores: Required[Iterable[Score]]
    """Numeric or boolean score columns to summarize. Names must be unique."""

    filter: str
    """Selects rows using column comparisons joined with AND, OR, and NOT.

    Parentheses group expressions and are required to mix AND and OR at one level.
    Parentheses nest at most 32 deep. NOT and - bind tighter than AND and OR. A
    filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
    literals in total. In string comparisons with = or !=, \\** matches zero or more
    characters. Each version's row is tested on its own, and a matched row is kept
    when either version passes.
    """


class Score(TypedDict, total=False):
    name: Required[str]
    """Score column name to summarize across matched rows.

    Must be numeric or boolean with the same type wherever present.
    """

    higher_is_better: Optional[bool]
    """
    Overrides the compared scorer versions' direction when classifying improved and
    regressed counts. When omitted, uses the compared scorer versions'
    non-conflicting higher_is_better setting if set.
    """
