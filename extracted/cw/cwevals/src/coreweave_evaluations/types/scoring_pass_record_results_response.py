# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List

from .._models import BaseModel

__all__ = ["ScoringPassRecordResultsResponse", "Score"]


class Score(BaseModel):
    case_id: str

    score_id: str


class ScoringPassRecordResultsResponse(BaseModel):
    commit_id: int

    scores: List[Score]
    """Scores recorded by this write, one entry per scored outcome in Case ID order."""

    scoring_pass_id: str
