# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import List

from .._models import BaseModel

__all__ = ["TagListResponse", "Tag"]


class Tag(BaseModel):
    name: str


class TagListResponse(BaseModel):
    tags: List[Tag]
