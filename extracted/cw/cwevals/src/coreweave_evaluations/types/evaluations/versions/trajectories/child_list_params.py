# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Required, TypedDict

__all__ = ["ChildListParams"]


class ChildListParams(TypedDict, total=False):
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

    limit: int
    """Maximum number of results to return in one page."""

    root_case_id: str
    """
    Optional turn case ID to restrict results to direct child trajectories started
    from that turn.
    """
