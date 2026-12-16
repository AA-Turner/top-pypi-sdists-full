# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional

from ...._models import BaseModel

__all__ = ["RowSearchResponse", "Row", "RowScore"]


class RowScore(BaseModel):
    score_id: str

    scorer_id: str

    scorer_version_id: str

    value: object

    attributes: Optional[Dict[str, object]] = None
    """
    Canonical JSON object of score attributes, present when include_score_attributes
    is true.
    """


class Row(BaseModel):
    attributes: Dict[str, object]

    case_id: str

    example_key: Optional[str] = None

    input: object

    output: object

    scores: List[RowScore]

    tags: List[str]
    """Tag names on this case, sorted."""

    variant: Optional[str] = None


class RowSearchResponse(BaseModel):
    rows: List[Row]

    next_cursor: Optional[str] = None
