from __future__ import annotations
import typing
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel

CollectionsUpdateAccessRequestVisibility = typing.Union[
    typing.Literal["public", "private"], typing.Any
]


class CollectionsUpdateAccessRequest(BaseModel):
    """CollectionsUpdateAccessRequest

    :param visibility: visibility, defaults to None
    :type visibility: CollectionsUpdateAccessRequestVisibility, optional
    :param add_organization_ids: add_organization_ids, defaults to None
    :type add_organization_ids: List[str], optional
    :param remove_organization_ids: remove_organization_ids, defaults to None
    :type remove_organization_ids: List[str], optional
    """

    visibility: Optional[CollectionsUpdateAccessRequestVisibility] = Field(default=None)
    add_organization_ids: Optional[List[str]] = Field(default=None)
    remove_organization_ids: Optional[List[str]] = Field(default=None)
