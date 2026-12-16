# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Iterable
from typing_extensions import Literal, Required, TypedDict

__all__ = ["ScoringPassRecordResultsParams", "Outcome"]


class ScoringPassRecordResultsParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    outcomes: Required[Iterable[Outcome]]


class Outcome(TypedDict, total=False):
    case_id: Required[str]

    state: Required[Literal["scored", "skipped", "errored"]]

    attributes: Dict[str, object]

    reason_code: str

    reason_detail: str
    """Non-secret detail about the skip or error."""

    value: object
    """Required for scored outcomes. The Scorer version's value type is enforced."""
