# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List, Optional

from ....._models import BaseModel

__all__ = ["TagListResponse", "Tag"]


class Tag(BaseModel):
    count: int
    """Number of cases in this dataset version that have this tag."""

    name: str


class TagListResponse(BaseModel):
    tags: List[Tag]

    next_cursor: Optional[str] = None
