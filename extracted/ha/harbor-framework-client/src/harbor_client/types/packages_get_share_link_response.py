from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class PackagesGetShareLinkResponse(BaseModel):
    """PackagesGetShareLinkResponse

    :param organization: organization
    :type organization: str
    :param name: name
    :type name: str
    """

    organization: str
    name: str
