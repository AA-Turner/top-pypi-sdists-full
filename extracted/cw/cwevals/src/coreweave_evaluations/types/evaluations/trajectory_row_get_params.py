# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Required, TypedDict

__all__ = ["TrajectoryRowGetParams"]


class TrajectoryRowGetParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    evaluation_id: Required[str]

    include_score_attributes: bool
    """Include each score's attributes object in the response, such as judge
    rationales.

    Omit or set to false to leave score attributes out.
    """
