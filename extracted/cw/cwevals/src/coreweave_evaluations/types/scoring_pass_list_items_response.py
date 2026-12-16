# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["ScoringPassListItemsResponse", "Result"]


class Result(BaseModel):
    attributes: Dict[str, object]

    case_id: str

    context_state: Literal["available", "unavailable", "presence_unknown"]

    missing_paths: List[Optional[List[str]]]

    ordinal: int

    state: Literal["pending", "publishing", "scored", "skipped", "errored"]

    unknown_paths: List[Optional[List[str]]]

    commit_id: Optional[int] = None

    input: Optional[object] = None

    output: Optional[object] = None

    reason_code: Optional[str] = None

    reason_detail: Optional[str] = None

    reported_by: Optional[str] = None

    score_attributes: Optional[Dict[str, object]] = None

    score_id: Optional[str] = None

    score_value: Optional[object] = None


class ScoringPassListItemsResponse(BaseModel):
    results: List[Result]

    next_cursor: Optional[str] = None
