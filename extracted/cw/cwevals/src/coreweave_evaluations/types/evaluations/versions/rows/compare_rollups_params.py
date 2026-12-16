# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from ....._types import SequenceNotStr

__all__ = ["CompareRollupsParams"]


class CompareRollupsParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    compare_to: Required[SequenceNotStr[str]]
    """Other evaluation versions in comparison order."""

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

    excluded_examples: Optional[SequenceNotStr[str]]
    """Exclude matching rows from all statistics.

    Use example:<example_key>#<zero-based occurrence>, case:<case_id> without an
    example key, or legacy:<evaluation_version_id>:<case_id> for rows without a
    match hash.
    """

    field: str
    """Top-level key, required only for input or metadata grouping."""

    filter: str
    """Selects rows using column comparisons joined with AND, OR, and NOT.

    Parentheses group expressions and are required to mix AND and OR at one level.
    Parentheses nest at most 32 deep. NOT and - bind tighter than AND and OR. A
    filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
    literals in total. In string comparisons with = or !=, \\** matches zero or more
    characters. Each version's row is tested on its own, and a matched row is kept
    when any version passes.
    """

    group_by: Literal["input", "metadata", "variant"]
    """
    Also summarize by the first available row's input field, metadata field, or
    variant. Missing and null values share a group.
    """
