# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List

from ..._models import BaseModel

__all__ = ["TupleCreateResponse", "Comparison"]


class Comparison(BaseModel):
    case_ids: List[str]
    """Member IDs sorted by UUID bytes."""

    comparison_id: str
    """Deterministic comparison ID for this unordered case tuple."""


class TupleCreateResponse(BaseModel):
    commit_id: int

    comparisons: List[Comparison]

    publish_operation_id: str
