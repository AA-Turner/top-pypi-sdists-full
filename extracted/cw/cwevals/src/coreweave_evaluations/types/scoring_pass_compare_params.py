# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Required, TypedDict

__all__ = ["ScoringPassCompareParams", "Left", "Right"]


class ScoringPassCompareParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    left: Required[Left]
    """A scoring_pass_id, or a scorer_version_id selected on this Evaluation version."""

    right: Required[Right]
    """A scoring_pass_id, or a scorer_version_id selected on this Evaluation version."""

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    limit: int
    """Maximum number of results to return in one page."""


class Left(TypedDict, total=False):
    """A scoring_pass_id, or a scorer_version_id selected on this Evaluation version."""

    scorer_version_id: str

    scoring_pass_id: str


class Right(TypedDict, total=False):
    """A scoring_pass_id, or a scorer_version_id selected on this Evaluation version."""

    scorer_version_id: str

    scoring_pass_id: str
