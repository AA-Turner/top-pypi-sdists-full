# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List

from .._models import BaseModel

__all__ = ["EvaluationLogResponse"]


class EvaluationLogResponse(BaseModel):
    case_ids: List[str]
    """One case ID per result, in request order.

    Repeated example keys for the same variant within one request reuse the same ID.
    """

    commit_id: int
    """All returned cases and scores are published at or before this commit."""

    score_ids: List[str]
    """
    Score IDs in result order, then lexicographic scorer-name order within each
    result.
    """
