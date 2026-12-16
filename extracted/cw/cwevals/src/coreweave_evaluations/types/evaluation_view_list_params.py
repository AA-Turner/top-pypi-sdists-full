# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Literal, TypedDict

__all__ = ["EvaluationViewListParams"]


class EvaluationViewListParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    cursor: str
    """The previous response's next_cursor value. Omit for the first page."""

    limit: int
    """Maximum number of results to return in one page."""

    sort: Literal["created", "recent"]
    """Order of returned views.

    Omit for creation order, or recent usage order when used_only is true. Choosing
    recent requires credentials that identify a W&B user.
    """

    used_only: bool
    """Return only views previously opened, created, or saved by the calling user.

    Requires credentials that identify a W&B user and cannot be combined with
    sort=created.
    """
