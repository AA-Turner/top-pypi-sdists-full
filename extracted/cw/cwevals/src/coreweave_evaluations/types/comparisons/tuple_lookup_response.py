# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["TupleLookupResponse", "Comparison", "ComparisonScore"]


class ComparisonScore(BaseModel):
    score_id: str

    scorer_id: str

    scorer_version_id: str

    value: object

    attributes: Optional[Dict[str, object]] = None
    """
    Canonical JSON object of score attributes, present when include_score_attributes
    is true.
    """


class Comparison(BaseModel):
    case_ids: List[str]
    """Member IDs sorted by UUID bytes."""

    comparison_id: str
    """Deterministic comparison ID for this unordered case tuple."""

    exists: bool
    """Whether the canonical tuple comparison has been published in this scope."""

    scores: List[ComparisonScore]
    """
    Latest visible scores for the requested scorer_version_ids on this comparison,
    in request order.
    """


class TupleLookupResponse(BaseModel):
    comparisons: List[Comparison]

    namespace: Literal["wandb"]
    """Namespace that assigned the scope reference."""

    scope_ref: str
