# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional

from ...._models import BaseModel

__all__ = ["CaseSearchResponse", "Case"]


class Case(BaseModel):
    attributes: Dict[str, object]

    case_id: str

    commit_id: int

    example_key: Optional[str] = None

    input: object

    output: object

    tags: List[str]
    """Tag names on this case, sorted."""

    variant: Optional[str] = None


class CaseSearchResponse(BaseModel):
    cases: List[Case]

    next_cursor: Optional[str] = None
