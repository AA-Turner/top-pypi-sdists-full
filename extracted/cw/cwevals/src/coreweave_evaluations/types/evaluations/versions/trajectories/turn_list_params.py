# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Optional
from typing_extensions import Required, TypedDict

from ....._types import SequenceNotStr

__all__ = ["TurnListParams"]


class TurnListParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    evaluation_version_id: Required[str]

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    include_children: bool
    """Include direct child trajectory IDs started from each turn case."""

    limit: int
    """Maximum number of results to return in one page."""

    scorer_version_ids: Optional[SequenceNotStr[str]]
    """
    Optional comma-separated case-target scorer version IDs whose newest scores at
    the evaluation version's score cutoff are returned for each turn.
    """
