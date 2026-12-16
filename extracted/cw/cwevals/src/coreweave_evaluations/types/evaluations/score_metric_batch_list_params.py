# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing_extensions import Required, TypedDict

from ..._types import SequenceNotStr

__all__ = ["ScoreMetricBatchListParams"]


class ScoreMetricBatchListParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    evaluation_ids: Required[SequenceNotStr[str]]
    """Unique evaluation IDs in response order."""

    metrics: SequenceNotStr[str]
    """Score metric names to return.

    A name the evaluation has no Score metric of is not returned for it. Omit to
    return every Score metric of each evaluation.
    """
