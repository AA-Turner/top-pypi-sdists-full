from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class PackagesRedeemShareLinkResponse(BaseModel):
    """PackagesRedeemShareLinkResponse

    :param organization: organization
    :type organization: str
    :param name: name
    :type name: str
    :param session: session
    :type session: str
    """

    organization: str
    name: str
    session: Optional[str]
