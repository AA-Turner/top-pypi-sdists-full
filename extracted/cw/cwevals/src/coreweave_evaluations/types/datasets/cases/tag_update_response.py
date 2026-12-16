# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List

from ...._models import BaseModel

__all__ = ["TagUpdateResponse", "Case"]


class Case(BaseModel):
    case_id: str

    tags: List[str]


class TagUpdateResponse(BaseModel):
    cases: List[Case]

    commit_id: int

    publish_operation_id: str
