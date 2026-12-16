# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Iterable, Optional
from typing_extensions import Required, TypedDict

from .._types import SequenceNotStr

__all__ = ["ScoringPassCreateParams"]


class ScoringPassCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    case_ids: Required[SequenceNotStr[str]]
    """Explicit Case membership at the source Dataset version. Each ID must be unique."""

    scorer_id: Required[str]

    scorer_version_id: Required[str]

    executor: Dict[str, object]
    """Caller-supplied, non-secret execution provenance.

    CES does not execute it. At most 4096 bytes as canonical JSON.
    """

    required_context: Optional[Iterable[Optional[SequenceNotStr[str]]]]
    """
    Each path starts with input, output, or attributes, followed by literal object
    keys. At most 16 segments per path.
    """
