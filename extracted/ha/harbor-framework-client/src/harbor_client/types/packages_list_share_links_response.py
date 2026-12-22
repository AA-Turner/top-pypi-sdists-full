from __future__ import annotations
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class PackagesListShareLinksResponseLinksItem(BaseModel):
    """PackagesListShareLinksResponseLinksItem

    :param id: id
    :type id: str
    :param name: name
    :type name: str
    :param expires_at: expires_at
    :type expires_at: str
    :param created_at: created_at
    :type created_at: str
    :param view_count: view_count
    :type view_count: int
    :param last_viewed_at: last_viewed_at
    :type last_viewed_at: str
    """

    id: str
    name: str
    expires_at: Optional[str]
    created_at: str
    view_count: int
    last_viewed_at: Optional[str]


class PackagesListShareLinksResponse(BaseModel):
    """PackagesListShareLinksResponse

    :param links: links
    :type links: List[PackagesListShareLinksResponseLinksItem]
    """

    links: List[PackagesListShareLinksResponseLinksItem]
