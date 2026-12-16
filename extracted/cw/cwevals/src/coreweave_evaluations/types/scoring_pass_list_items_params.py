# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Literal, TypedDict

__all__ = ["ScoringPassListItemsParams"]


class ScoringPassListItemsParams(TypedDict, total=False):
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

    state: Literal["pending", "publishing", "scored", "skipped", "errored"]
    """Restrict the page to this item state."""
