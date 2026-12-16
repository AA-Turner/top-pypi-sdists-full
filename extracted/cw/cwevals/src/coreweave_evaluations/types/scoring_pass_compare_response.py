# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["ScoringPassCompareResponse", "Left", "LeftCounts", "Right", "RightCounts", "Row", "RowLeft", "RowRight"]


class LeftCounts(BaseModel):
    errored: int

    no_score: int

    not_selected: int

    scored: int

    skipped: int


class Left(BaseModel):
    contributing_count: int

    counts: LeftCounts

    cutoff_commit_id: int

    mean: Optional[float] = None

    scorer_id: str

    scorer_version_id: str

    scoring_pass_id: Optional[str] = None

    true_rate: Optional[float] = None

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]


class RightCounts(BaseModel):
    errored: int

    no_score: int

    not_selected: int

    scored: int

    skipped: int


class Right(BaseModel):
    contributing_count: int

    counts: RightCounts

    cutoff_commit_id: int

    mean: Optional[float] = None

    scorer_id: str

    scorer_version_id: str

    scoring_pass_id: Optional[str] = None

    true_rate: Optional[float] = None

    value_type: Literal["null", "boolean", "integer", "number", "string", "json"]


class RowLeft(BaseModel):
    status: Literal["scored", "skipped", "errored", "not_selected", "no_score"]

    score_id: Optional[str] = None

    value: Optional[object] = None


class RowRight(BaseModel):
    status: Literal["scored", "skipped", "errored", "not_selected", "no_score"]

    score_id: Optional[str] = None

    value: Optional[object] = None


class Row(BaseModel):
    case_id: str

    left: RowLeft

    right: RowRight


class ScoringPassCompareResponse(BaseModel):
    left: Left

    right: Right

    rows: List[Row]

    next_cursor: Optional[str] = None
