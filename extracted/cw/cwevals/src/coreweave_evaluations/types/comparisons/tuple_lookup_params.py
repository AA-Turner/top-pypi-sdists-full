# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable, Optional
from typing_extensions import Required, TypedDict

from ..._types import SequenceNotStr

__all__ = ["TupleLookupParams", "Tuple"]


class TupleLookupParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    tuples: Required[Iterable[Tuple]]
    """Unordered tuples of cases to resolve and look up."""

    include_score_attributes: bool
    """
    Include each score's attributes object in the response, such as rationales or
    blind presentation metadata. Omit or set to false to leave score attributes out.
    """

    scorer_version_ids: Optional[SequenceNotStr[str]]
    """
    Optional scorer version IDs whose latest scores on each existing canonical tuple
    comparison should be returned.
    """


class Tuple(TypedDict, total=False):
    case_ids: Required[SequenceNotStr[str]]
    """Distinct case IDs in any order."""
