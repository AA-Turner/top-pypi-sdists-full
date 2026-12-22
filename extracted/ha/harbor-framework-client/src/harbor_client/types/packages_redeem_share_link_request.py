from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class PackagesRedeemShareLinkRequest(BaseModel):
    """PackagesRedeemShareLinkRequest

    :param password: password, defaults to None
    :type password: str, optional
    :param organization_id: organization_id, defaults to None
    :type organization_id: str, optional
    :param session: session, defaults to None
    :type session: str, optional
    """

    password: Optional[str] = Field(default=None)
    organization_id: Optional[str] = Field(default=None)
    session: Optional[str] = Field(default=None)
