from __future__ import annotations
import typing
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel

CollectionsShareRequestVisibility = typing.Union[
    typing.Literal["public", "private"], typing.Any
]


class CollectionsShareRequest(BaseModel):
    """CollectionsShareRequest

    :param visibility: visibility
    :type visibility: CollectionsShareRequestVisibility
    :param organization_ids: organization_ids, defaults to None
    :type organization_ids: List[str], optional
    """

    visibility: CollectionsShareRequestVisibility
    organization_ids: Optional[List[str]] = Field(default=None)
