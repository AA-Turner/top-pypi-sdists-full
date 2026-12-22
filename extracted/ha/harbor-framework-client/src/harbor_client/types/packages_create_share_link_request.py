from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class PackagesCreateShareLinkRequest(BaseModel):
    """PackagesCreateShareLinkRequest

    :param name: name
    :type name: str
    :param link_password: link_password
    :type link_password: str
    :param expires_in_days: expires_in_days, defaults to None
    :type expires_in_days: int, optional
    """

    name: str
    link_password: str = Field(alias="password", serialization_alias="password")
    expires_in_days: Optional[int] = Field(default=None)
