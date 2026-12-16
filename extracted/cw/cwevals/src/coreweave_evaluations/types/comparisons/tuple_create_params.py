# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable
from typing_extensions import Required, TypedDict

from ..._types import SequenceNotStr

__all__ = ["TupleCreateParams", "Tuple"]


class TupleCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    tuples: Required[Iterable[Tuple]]
    """Unordered tuples of published cases to resolve to canonical comparisons."""


class Tuple(TypedDict, total=False):
    case_ids: Required[SequenceNotStr[str]]
    """Distinct case IDs in any order."""
